"""Data retention (D-021): delete what nobody uses. Runs once a day (EventBridge schedule).

- A user who enabled the skill (an Alexa authorization exists) but added no computer within
  LINKED_NO_DEVICE_DAYS loses that authorization. Alexa has no API that lets a skill disable
  itself on a user's account, so the skill stays enabled in their Alexa app but holds no data;
  if they come back, the setup page tells them to disable and enable the skill again.
- A user who has computers but no authorization (never linked, or the skill was disabled) loses
  the whole account after DEVICES_NO_LINK_DAYS.
- Owners are never touched. Grants created before this job existed have no `linked_at`: the
  first run starts their clock, so nobody is purged on day one.

Only counts are logged, never user ids, MAC addresses or tokens.
"""

import logging
import os

from .limits import Limits
from .store import DynamoStore

log = logging.getLogger()
log.setLevel(logging.INFO)

DAY = 86400
LINKED_NO_DEVICE_DAYS = 30
DEVICES_NO_LINK_DAYS = 90


def run(store, limits, now, dry_run=False):
    t = int(now())
    counts = {"clocks_started": 0, "links_removed": 0, "accounts_removed": 0, "checked": 0}
    for user_id, acc in store.list_accounts().items():
        counts["checked"] += 1
        if limits.is_owner(user_id):
            continue
        if acc["has_grant"] and not acc["devices"]:
            if not acc["linked_at"]:
                counts["clocks_started"] += 1
                if not dry_run:
                    store.set_linked_at(user_id, t)
            elif t - acc["linked_at"] > LINKED_NO_DEVICE_DAYS * DAY:
                counts["links_removed"] += 1
                if not dry_run:
                    store.delete_user(user_id)
        elif acc["devices"] and not acc["has_grant"]:
            if t - acc["last_device_at"] > DEVICES_NO_LINK_DAYS * DAY:
                counts["accounts_removed"] += 1
                if not dry_run:
                    store.delete_user(user_id)
                    limits.user_removed()
    return counts


def lambda_handler(event, context, store=None, now=None):
    import time
    store = store or DynamoStore(os.environ["TABLE_NAME"])
    now = now or time.time
    dry_run = bool((event or {}).get("dry_run")) or os.environ.get("RETENTION_DRY_RUN") == "true"
    counts = run(store, Limits(store, now), now, dry_run=dry_run)
    log.info("retention %s: %s", "dry run" if dry_run else "done", counts)
    return counts
