"""Persistence. One DynamoDB table, single-table design:

  pk = USER#<user_id>   sk = DEVICE#<endpoint_id>  -> name, mac
  pk = USER#<user_id>   sk = GRANT                 -> Alexa Event Gateway tokens
  pk = TOKEN#<sha256>   sk = USER                  -> cached user_id (expires via TTL)
"""

import time


def _user(user_id):
    return f"USER#{user_id}"


class DynamoStore:
    def __init__(self, table_name, resource=None):
        if resource is None:
            import boto3  # available in the Lambda runtime
            resource = boto3.resource("dynamodb")
        self.table = resource.Table(table_name)

    # Devices -----------------------------------------------------------
    def _query_user(self, user_id):
        from boto3.dynamodb.conditions import Key
        items, kwargs = [], {"KeyConditionExpression": Key("pk").eq(_user(user_id))}
        while True:
            page = self.table.query(**kwargs)
            items.extend(page.get("Items", []))
            if "LastEvaluatedKey" not in page:
                return items
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]

    def list_devices(self, user_id):
        devices = [
            {"id": it["sk"][len("DEVICE#"):], "name": it["name"], "mac": it["mac"],
             "created_at": int(it.get("created_at", 0))}
            for it in self._query_user(user_id) if it["sk"].startswith("DEVICE#")
        ]
        return sorted(devices, key=lambda d: d["created_at"])

    def put_device(self, user_id, device):
        self.table.put_item(Item={
            "pk": _user(user_id), "sk": f"DEVICE#{device['id']}",
            "name": device["name"], "mac": device["mac"],
            "created_at": int(device.get("created_at", time.time())),
        })

    def delete_device(self, user_id, device_id):
        resp = self.table.delete_item(
            Key={"pk": _user(user_id), "sk": f"DEVICE#{device_id}"}, ReturnValues="ALL_OLD")
        return "Attributes" in resp

    # Grant -------------------------------------------------------------
    def get_grant(self, user_id):
        item = self.table.get_item(Key={"pk": _user(user_id), "sk": "GRANT"}).get("Item")
        if not item:
            return None
        return {
            "access_token": item["access_token"], "refresh_token": item["refresh_token"],
            "expires_at": int(item["expires_at"]), "region": item.get("region"),
            "linked_at": int(item["linked_at"]) if "linked_at" in item else None,
        }

    def put_grant(self, user_id, grant):
        item = {"pk": _user(user_id), "sk": "GRANT", "access_token": grant["access_token"],
                "refresh_token": grant["refresh_token"], "expires_at": int(grant["expires_at"])}
        if grant.get("region"):
            item["region"] = grant["region"]
        if grant.get("linked_at"):
            item["linked_at"] = int(grant["linked_at"])
        self.table.put_item(Item=item)

    def set_linked_at(self, user_id, when):
        """Start the retention clock of a grant that has none (never creates the item)."""
        from botocore.exceptions import ClientError
        try:
            self.table.update_item(
                Key={"pk": _user(user_id), "sk": "GRANT"},
                UpdateExpression="SET linked_at = :t", ConditionExpression="attribute_exists(pk)",
                ExpressionAttributeValues={":t": int(when)})
        except ClientError as err:
            if err.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise

    def list_accounts(self):
        """Summary of every user, for the retention job: {user_id: {...}} (one table scan)."""
        accounts, kwargs = {}, {"ProjectionExpression": "pk, sk, created_at, linked_at"}
        while True:
            page = self.table.scan(**kwargs)
            for it in page.get("Items", []):
                if not it["pk"].startswith("USER#"):
                    continue
                acc = accounts.setdefault(it["pk"][len("USER#"):], {
                    "devices": 0, "last_device_at": 0, "has_grant": False, "linked_at": None})
                if it["sk"].startswith("DEVICE#"):
                    acc["devices"] += 1
                    acc["last_device_at"] = max(acc["last_device_at"], int(it.get("created_at", 0)))
                elif it["sk"] == "GRANT":
                    acc["has_grant"] = True
                    acc["linked_at"] = int(it["linked_at"]) if "linked_at" in it else None
            if "LastEvaluatedKey" not in page:
                return accounts
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]

    def delete_grant(self, user_id):
        self.table.delete_item(Key={"pk": _user(user_id), "sk": "GRANT"})

    # Whole account -----------------------------------------------------
    def delete_user(self, user_id):
        with self.table.batch_writer() as batch:
            for it in self._query_user(user_id):
                batch.delete_item(Key={"pk": it["pk"], "sk": it["sk"]})

    # Token cache -------------------------------------------------------
    def get_token_user(self, key):
        item = self.table.get_item(Key={"pk": f"TOKEN#{key}", "sk": "USER"}).get("Item")
        if not item:
            return None
        return {"user_id": item["user_id"], "expires_at": int(item["expires_at"])}

    def put_token_user(self, key, user_id, expires_at):
        self.table.put_item(Item={
            "pk": f"TOKEN#{key}", "sk": "USER", "user_id": user_id,
            "expires_at": int(expires_at), "ttl": int(expires_at) + 3600,
        })


    # Config and counters (D-020) -------------------------------------------
    def get_config(self):
        item = self.table.get_item(Key={"pk": "CONFIG", "sk": "SETTINGS"}).get("Item") or {}
        cfg = {}
        if "owners" in item:
            cfg["owners"] = list(item["owners"])
        for key in ("mode",):
            if key in item:
                cfg[key] = item[key]
        for key in ("max_users", "user_month_wakes", "global_month_wakes"):
            if key in item:
                cfg[key] = int(item[key])
        return cfg

    def set_mode(self, mode):
        self.table.update_item(Key={"pk": "CONFIG", "sk": "SETTINGS"},
                               UpdateExpression="SET #m = :m",
                               ExpressionAttributeNames={"#m": "mode"},
                               ExpressionAttributeValues={":m": mode})

    def add_counter(self, pk, sk, amount=1, expires=True):
        """Atomically add to a counter and return the new value.

        Monthly counters expire about 70 days after creation (TTL).
        """
        names = {"#n": "n"}
        values = {":a": amount}
        expr = "ADD #n :a"
        if expires:
            names["#t"] = "ttl"
            values[":t"] = int(time.time()) + 70 * 86400
            expr += " SET #t = if_not_exists(#t, :t)"
        resp = self.table.update_item(Key={"pk": pk, "sk": sk}, UpdateExpression=expr,
                                      ExpressionAttributeNames=names,
                                      ExpressionAttributeValues=values,
                                      ReturnValues="UPDATED_NEW")
        return int(resp["Attributes"]["n"])

    def get_counter(self, pk, sk):
        item = self.table.get_item(Key={"pk": pk, "sk": sk}).get("Item")
        return int(item["n"]) if item else 0


class MemoryStore:
    """In-memory store with the same API, for tests and local experiments."""

    def __init__(self):
        self.devices = {}  # user_id -> {device_id: device}
        self.grants = {}
        self.tokens = {}
        self.config = {}
        self.counters = {}

    def list_devices(self, user_id):
        return sorted((dict(d) for d in self.devices.get(user_id, {}).values()),
                      key=lambda d: d["created_at"])

    def put_device(self, user_id, device):
        d = dict(device)
        d.setdefault("created_at", int(time.time()))
        self.devices.setdefault(user_id, {})[d["id"]] = d

    def delete_device(self, user_id, device_id):
        return self.devices.get(user_id, {}).pop(device_id, None) is not None

    def get_grant(self, user_id):
        g = self.grants.get(user_id)
        return dict(g) if g else None

    def put_grant(self, user_id, grant):
        self.grants[user_id] = dict(grant)

    def delete_grant(self, user_id):
        self.grants.pop(user_id, None)

    def set_linked_at(self, user_id, when):
        if user_id in self.grants:
            self.grants[user_id]["linked_at"] = int(when)

    def list_accounts(self):
        accounts = {}
        for user_id in set(self.devices) | set(self.grants):
            devs = self.devices.get(user_id, {})
            grant = self.grants.get(user_id)
            if not devs and not grant:
                continue
            accounts[user_id] = {
                "devices": len(devs),
                "last_device_at": max((int(d.get("created_at", 0)) for d in devs.values()), default=0),
                "has_grant": grant is not None,
                "linked_at": grant.get("linked_at") if grant else None,
            }
        return accounts

    def delete_user(self, user_id):
        self.devices.pop(user_id, None)
        self.grants.pop(user_id, None)
        for key in [k for k in self.counters if k[0] == f"USER#{user_id}"]:
            del self.counters[key]

    def get_token_user(self, key):
        t = self.tokens.get(key)
        return dict(t) if t else None

    def put_token_user(self, key, user_id, expires_at):
        self.tokens[key] = {"user_id": user_id, "expires_at": int(expires_at)}

    def get_config(self):
        return dict(self.config)

    def set_mode(self, mode):
        self.config["mode"] = mode

    def add_counter(self, pk, sk, amount=1, expires=True):
        self.counters[(pk, sk)] = self.counters.get((pk, sk), 0) + amount
        return self.counters[(pk, sk)]

    def get_counter(self, pk, sk):
        return self.counters.get((pk, sk), 0)
