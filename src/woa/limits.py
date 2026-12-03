"""Usage limits that keep WOA inside the AWS free tier (D-020).

- Owners (the maintainer's own Amazon accounts) are never limited.
- Other users: at most `max_users` registered users, `user_month_wakes` wakes per user per month
  and `global_month_wakes` wakes per month in total.
- When the cost kill switch fires, `mode` becomes "owner_only": only owners can wake computers.

Settings live in DynamoDB (pk CONFIG / sk SETTINGS) so they can change without a redeploy.
"""

import time

DEFAULTS = {
    "owners": [],
    "mode": "normal",            # "normal" or "owner_only"
    "max_users": 500,
    "user_month_wakes": 300,
    "global_month_wakes": 100000,
}
CONFIG_TTL_SECONDS = 60
USERS_COUNTER = ("STATS", "USERS")

# Reasons returned by allow_wake (also used in log lines; no user data).
PAUSED = "paused"
USER_LIMIT = "user_limit"
GLOBAL_LIMIT = "global_limit"


def month_key(epoch):
    return time.strftime("%Y-%m", time.gmtime(epoch))


class Limits:
    def __init__(self, store, now=time.time):
        self.store = store
        self.now = now
        self._config = None
        self._loaded_at = 0.0

    def config(self):
        if self._config is None or self.now() - self._loaded_at > CONFIG_TTL_SECONDS:
            cfg = dict(DEFAULTS)
            cfg.update({k: v for k, v in (self.store.get_config() or {}).items() if v is not None})
            self._config = cfg
            self._loaded_at = self.now()
        return self._config

    def is_owner(self, user_id):
        return user_id in self.config()["owners"]

    def allow_wake(self, user_id):
        """Return (allowed, reason). Counts the wake for non-owners."""
        if self.is_owner(user_id):
            return True, None
        cfg = self.config()
        if cfg["mode"] == "owner_only":
            return False, PAUSED
        month = month_key(self.now())
        if self.store.add_counter("STATS", f"WAKES#{month}") > cfg["global_month_wakes"]:
            return False, GLOBAL_LIMIT
        if self.store.add_counter(f"USER#{user_id}", f"WAKES#{month}") > cfg["user_month_wakes"]:
            return False, USER_LIMIT
        return True, None

    def allow_new_user(self, user_id):
        """May this user (who has no computers yet) register?"""
        if self.is_owner(user_id):
            return True
        cfg = self.config()
        if cfg["mode"] == "owner_only":
            return False
        return self.store.get_counter(*USERS_COUNTER) < cfg["max_users"]

    def user_added(self):
        self.store.add_counter(*USERS_COUNTER, amount=1, expires=False)

    def user_removed(self):
        self.store.add_counter(*USERS_COUNTER, amount=-1, expires=False)
