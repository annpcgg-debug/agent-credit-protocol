import unittest

from agent_credit_protocol import AgentCreditProtocol, ProtocolError


class AgentCreditProtocolTest(unittest.TestCase):
    def setUp(self):
        self.protocol = AgentCreditProtocol()
        self.schema = {
            "type": "object",
            "required": ["summary", "risk"],
            "properties": {
                "summary": {"type": "string"},
                "risk": {"type": "string", "enum": ["low", "medium", "high"]},
            },
        }

    def test_invalid_json_slashes_bond(self):
        self.protocol.Stake("node_001", 100)
        task = self.protocol.open_task(
            executor_id="node_001",
            client_id="user_001",
            bond=25,
            reward=5,
            verifier_type="json_schema",
            schema=self.schema,
        )

        result = self.protocol.Verify(task.task_id, "not json")
        settlement = self.protocol.Slash_or_Reward(task.task_id)

        self.assertFalse(result.valid)
        self.assertEqual(settlement.verdict, "SLASHED")
        self.assertEqual(settlement.slashed, 25)
        self.assertEqual(self.protocol.get_client("user_001").credit_balance, 25)
        self.assertEqual(self.protocol.get_account("node_001").slashed_total, 25)

    def test_valid_json_rewards_executor(self):
        self.protocol.Stake("node_001", 100)
        task = self.protocol.open_task(
            executor_id="node_001",
            client_id="user_001",
            bond=25,
            reward=5,
            verifier_type="json_schema",
            schema=self.schema,
        )

        result = self.protocol.Verify(
            task.task_id,
            '{"summary":"ok","risk":"low"}',
        )
        settlement = self.protocol.Slash_or_Reward(task.task_id)

        self.assertTrue(result.valid)
        self.assertEqual(settlement.verdict, "REWARDED")
        self.assertEqual(settlement.rewarded, 5)
        self.assertEqual(self.protocol.get_account("node_001").reward_balance, 5)
        self.assertEqual(self.protocol.get_client("user_001").credit_balance, 0)

    def test_cannot_open_without_stake(self):
        with self.assertRaises(ProtocolError):
            self.protocol.open_task(
                executor_id="node_001",
                client_id="user_001",
                bond=25,
                reward=5,
                verifier_type="json_schema",
                schema=self.schema,
            )

    def test_cannot_settle_twice(self):
        self.protocol.Stake("node_001", 100)
        task = self.protocol.open_task(
            executor_id="node_001",
            client_id="user_001",
            bond=25,
            reward=5,
            verifier_type="json_schema",
            schema=self.schema,
        )

        self.protocol.Verify(task.task_id, "not json")
        self.protocol.Slash_or_Reward(task.task_id)

        with self.assertRaises(ProtocolError):
            self.protocol.Slash_or_Reward(task.task_id)


if __name__ == "__main__":
    unittest.main()
