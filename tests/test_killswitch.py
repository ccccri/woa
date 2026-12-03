import os
import unittest
from unittest import mock

import fakes  # noqa: F401 - sets sys.path

from woa import killswitch
from woa.store import MemoryStore

ENV = {"SKILL_FUNCTION": "woa-skill", "WEB_FUNCTION": "woa-web",
       "STOP_TOPIC_ARN": "arn:aws:sns:eu-west-1:1:woa-cost-stop"}


def sns(topic):
    return {"Records": [{"Sns": {"TopicArn": topic, "Message": "budget"}}]}


class FakeLambda:
    def __init__(self):
        self.calls = []

    def put_function_concurrency(self, **kwargs):
        self.calls.append(kwargs)


class KillSwitchTest(unittest.TestCase):
    def test_limit_stage_keeps_skill_for_owner(self):
        client, store = FakeLambda(), MemoryStore()
        with mock.patch.dict(os.environ, ENV):
            result = killswitch.lambda_handler(sns("arn:aws:sns:eu-west-1:1:woa-cost-alerts"),
                                               None, client=client, store=store)
        self.assertEqual(result, {"stage": "limit", "stopped": ["woa-web"]})
        self.assertEqual(store.get_config()["mode"], "owner_only")
        self.assertEqual(client.calls, [{"FunctionName": "woa-web", "ReservedConcurrentExecutions": 0}])

    def test_stop_stage_stops_everything(self):
        client, store = FakeLambda(), MemoryStore()
        with mock.patch.dict(os.environ, ENV):
            result = killswitch.lambda_handler(sns(ENV["STOP_TOPIC_ARN"]), None,
                                               client=client, store=store)
        self.assertEqual(result["stage"], "stop")
        self.assertEqual([c["FunctionName"] for c in client.calls], ["woa-skill", "woa-web"])


if __name__ == "__main__":
    unittest.main()
