import unittest

from fakes import NOW, USER_ID, load_event, make_services

from woa import retention, services as services_module, skill_handler
from woa.limits import Limits

DAY = 86400


def grant(linked_at):
    return {"access_token": "a", "refresh_token": "r", "expires_at": NOW + 3000,
            "region": None, "linked_at": linked_at}


def device(created_at, name="PC", mac="00-11-22-33-44-55"):
    return {"id": "woa-" + name, "name": name, "mac": mac, "created_at": created_at}


class RetentionTest(unittest.TestCase):
    def setUp(self):
        self.svc = make_services(with_device=False, with_grant=False)
        self.store = self.svc.store
        self.limits = Limits(self.store, now=lambda: NOW)

    def run_job(self, **kw):
        return retention.run(self.store, self.limits, lambda: NOW, **kw)

    def test_old_link_without_computer_is_removed(self):
        self.store.put_grant("u1", grant(NOW - 31 * DAY))
        self.store.put_grant("u2", grant(NOW - 29 * DAY))
        counts = self.run_job()
        self.assertEqual(counts["links_removed"], 1)
        self.assertIsNone(self.store.get_grant("u1"))
        self.assertIsNotNone(self.store.get_grant("u2"))

    def test_link_with_a_computer_is_kept(self):
        self.store.put_grant("u1", grant(NOW - 90 * DAY))
        self.store.put_device("u1", device(NOW - 80 * DAY))
        self.assertEqual(self.run_job()["links_removed"], 0)
        self.assertIsNotNone(self.store.get_grant("u1"))

    def test_grant_without_clock_gets_one_and_is_not_removed(self):
        self.store.put_grant("u1", grant(None))
        counts = self.run_job()
        self.assertEqual(counts["clocks_started"], 1)
        self.assertEqual(self.store.get_grant("u1")["linked_at"], NOW)
        self.assertIsNotNone(self.store.get_grant("u1"))

    def test_computers_without_link_removed_after_90_days(self):
        self.store.put_device("old", device(NOW - 91 * DAY))
        self.store.put_device("new", device(NOW - 89 * DAY))
        self.limits.user_added()
        self.limits.user_added()
        counts = self.run_job()
        self.assertEqual(counts["accounts_removed"], 1)
        self.assertEqual(self.store.list_devices("old"), [])
        self.assertEqual(len(self.store.list_devices("new")), 1)
        self.assertEqual(self.store.get_counter("STATS", "USERS"), 1)

    def test_owner_is_never_touched(self):
        self.store.config = {"owners": ["boss"]}
        self.store.put_grant("boss", grant(NOW - 400 * DAY))
        self.store.put_device("boss2", device(NOW - 400 * DAY))
        self.store.config["owners"].append("boss2")
        counts = self.run_job()
        self.assertEqual((counts["links_removed"], counts["accounts_removed"]), (0, 0))

    def test_dry_run_changes_nothing(self):
        self.store.put_grant("u1", grant(NOW - 31 * DAY))
        self.store.put_device("u2", device(NOW - 100 * DAY))
        counts = self.run_job(dry_run=True)
        self.assertEqual((counts["links_removed"], counts["accounts_removed"]), (1, 1))
        self.assertIsNotNone(self.store.get_grant("u1"))
        self.assertEqual(len(self.store.list_devices("u2")), 1)

    def test_lambda_handler_reports_counts(self):
        self.store.put_grant("u1", grant(NOW - 31 * DAY))
        result = retention.lambda_handler({"dry_run": True}, None, store=self.store, now=lambda: NOW)
        self.assertEqual(result["links_removed"], 1)
        self.assertIsNotNone(self.store.get_grant("u1"))


class LinkClockTest(unittest.TestCase):
    def test_accept_grant_starts_the_clock(self):
        svc = make_services(with_grant=False)
        skill_handler.lambda_handler(load_event("accept_grant.json"), None, svc=svc)
        self.assertEqual(svc.store.get_grant(USER_ID)["linked_at"], NOW)

    def test_token_refresh_keeps_the_clock(self):
        svc = make_services()
        g = svc.store.get_grant(USER_ID)
        g["linked_at"], g["expires_at"] = NOW - 5 * DAY, NOW - 1
        svc.store.put_grant(USER_ID, g)
        skill_handler.run_wake(svc, {"user_id": USER_ID, "endpoint_id": "x", "correlation_token": "c"})
        self.assertEqual(svc.store.get_grant(USER_ID)["linked_at"], NOW - 5 * DAY)


class PrimeTest(unittest.TestCase):
    def test_prime_does_nothing_without_lambda_environment(self):
        services_module.prime()
        self.assertIsNone(services_module._cached)


if __name__ == "__main__":
    unittest.main()
