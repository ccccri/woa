import json
import unittest

from fakes import DEVICE, USER_ID, load_event, make_services

from woa import skill_handler, web_handler
from woa.limits import Limits

OTHER = "amzn1.account.OTHER"


def add_device(svc, token, name, mac):
    event = {"rawPath": "/api/devices", "requestContext": {"http": {"method": "POST"}},
             "headers": {"authorization": f"Bearer {token}"},
             "body": json.dumps({"name": name, "mac": mac})}
    resp = web_handler.lambda_handler(event, None, svc=svc)
    return resp["statusCode"], json.loads(resp["body"])


def with_other_user(svc):
    svc.http.tokens["other-token"] = {"user_id": OTHER, "aud": svc.users.client_id, "exp": 3000}


class LimitsTest(unittest.TestCase):
    def test_owner_is_never_limited(self):
        svc = make_services()
        svc.store.config = {"owners": [USER_ID], "mode": "owner_only", "user_month_wakes": 0,
                            "global_month_wakes": 0}
        for _ in range(5):
            self.assertEqual(svc.limits.allow_wake(USER_ID), (True, None))

    def test_user_monthly_limit(self):
        svc = make_services()
        svc.store.config = {"user_month_wakes": 2}
        self.assertTrue(svc.limits.allow_wake(OTHER)[0])
        self.assertTrue(svc.limits.allow_wake(OTHER)[0])
        self.assertEqual(svc.limits.allow_wake(OTHER), (False, "user_limit"))

    def test_global_monthly_limit(self):
        svc = make_services()
        svc.store.config = {"global_month_wakes": 1}
        self.assertTrue(svc.limits.allow_wake("a")[0])
        self.assertEqual(svc.limits.allow_wake("b"), (False, "global_limit"))

    def test_owner_only_mode_refuses_others(self):
        svc = make_services()
        svc.store.config = {"owners": [USER_ID], "mode": "owner_only"}
        self.assertEqual(svc.limits.allow_wake(OTHER), (False, "paused"))
        self.assertFalse(svc.limits.allow_new_user(OTHER))
        self.assertTrue(svc.limits.allow_new_user(USER_ID))

    def test_config_is_cached(self):
        svc = make_services()
        limits = Limits(svc.store, now=lambda: 1000)
        self.assertFalse(limits.is_owner(USER_ID))
        svc.store.config = {"owners": [USER_ID]}
        self.assertFalse(limits.is_owner(USER_ID))  # still cached within 60 s


class TurnOnLimitTest(unittest.TestCase):
    def test_turn_on_refused_when_limit_reached(self):
        svc = make_services(invoke_async=lambda t: True)
        svc.store.config = {"user_month_wakes": 0}
        resp = skill_handler.lambda_handler(load_event("turn_on.json"), None, svc=svc)
        self.assertEqual(resp["event"]["payload"]["type"], "RATE_LIMIT_EXCEEDED")
        self.assertEqual(resp["event"]["endpoint"]["endpointId"], DEVICE["id"])

    def test_owner_turn_on_works_in_owner_only_mode(self):
        svc = make_services(invoke_async=lambda t: True)
        svc.store.config = {"owners": [USER_ID], "mode": "owner_only"}
        resp = skill_handler.lambda_handler(load_event("turn_on.json"), None, svc=svc)
        self.assertEqual(resp["event"]["header"]["name"], "DeferredResponse")


class UserCapTest(unittest.TestCase):
    def test_new_users_refused_when_full_but_existing_users_can_add(self):
        svc = make_services(with_device=False, with_grant=False)
        with_other_user(svc)
        svc.store.config = {"max_users": 1}
        status, _ = add_device(svc, "user-token", "PC", "00:11:22:33:44:55")
        self.assertEqual(status, 201)
        self.assertEqual(svc.store.get_counter("STATS", "USERS"), 1)
        status, body = add_device(svc, "other-token", "Mine", "00:11:22:33:44:66")
        self.assertEqual((status, body["code"]), (403, "full"))
        status, _ = add_device(svc, "user-token", "Laptop", "00:11:22:33:44:77")
        self.assertEqual(status, 201)
        self.assertEqual(svc.store.get_counter("STATS", "USERS"), 1)

    def test_owner_can_join_even_when_full(self):
        svc = make_services(with_device=False, with_grant=False)
        svc.store.config = {"max_users": 0, "owners": [USER_ID]}
        status, _ = add_device(svc, "user-token", "PC", "00:11:22:33:44:55")
        self.assertEqual(status, 201)

    def test_counter_decreases_when_last_device_removed(self):
        svc = make_services(with_device=False, with_grant=False)
        status, body = add_device(svc, "user-token", "PC", "00:11:22:33:44:55")
        event = {"rawPath": f"/api/devices/{body['device']['id']}",
                 "requestContext": {"http": {"method": "DELETE"}},
                 "headers": {"authorization": "Bearer user-token"}}
        web_handler.lambda_handler(event, None, svc=svc)
        self.assertEqual(svc.store.get_counter("STATS", "USERS"), 0)


if __name__ == "__main__":
    unittest.main()
