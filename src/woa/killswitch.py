"""Two-stage cost kill switch (D-016, D-020).

AWS Budgets publishes to one of two SNS topics:

- "limit" topic (cost > StopAtUsd): WOA switches to owner-only mode. Other users are refused,
  the setup page API is stopped (reserved concurrency 0), the owner keeps waking computers.
- "stop" topic (cost > StopAllUsd): every WOA function is stopped.

To turn WOA back on after checking the bill (see team/ARCHITECTURE.md §6b):
  aws lambda delete-function-concurrency --function-name <stack>-skill
  aws lambda delete-function-concurrency --function-name <stack>-web
  and set CONFIG/SETTINGS mode back to "normal" in DynamoDB.
"""

import logging
import os

log = logging.getLogger()
log.setLevel(logging.INFO)


def stop_functions(client, names):
    stopped = []
    for name in names:
        client.put_function_concurrency(FunctionName=name, ReservedConcurrentExecutions=0)
        stopped.append(name)
        log.warning("cost kill switch: %s stopped (reserved concurrency 0)", name)
    return stopped


def _topic(event):
    try:
        return event["Records"][0]["Sns"]["TopicArn"]
    except (KeyError, IndexError, TypeError):
        return ""


def lambda_handler(event, context, client=None, store=None):
    env = os.environ
    skill, web = env.get("SKILL_FUNCTION", ""), env.get("WEB_FUNCTION", "")
    full_stop = _topic(event) == env.get("STOP_TOPIC_ARN", "-")
    if client is None:
        import boto3
        client = boto3.client("lambda")
    if full_stop:
        return {"stage": "stop", "stopped": stop_functions(client, [n for n in (skill, web) if n])}
    if store is None:
        from .store import DynamoStore
        store = DynamoStore(env["TABLE_NAME"])
    store.set_mode("owner_only")
    log.warning("cost kill switch: owner-only mode")
    return {"stage": "limit", "stopped": stop_functions(client, [n for n in (web,) if n])}
