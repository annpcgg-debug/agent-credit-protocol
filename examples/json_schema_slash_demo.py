from agent_credit_protocol import AgentCreditProtocol


def main() -> None:
    protocol = AgentCreditProtocol()

    schema = {
        "type": "object",
        "required": ["summary", "risk"],
        "properties": {
            "summary": {"type": "string"},
            "risk": {"type": "string", "enum": ["low", "medium", "high"]},
        },
    }

    executor_id = "node_001"
    client_id = "user_001"

    protocol.Stake(executor_id, 100)

    task = protocol.open_task(
        executor_id=executor_id,
        client_id=client_id,
        bond=25,
        reward=5,
        verifier_type="json_schema",
        schema=schema,
    )

    hallucinated_output = """
    The summary is: this API looks fine.
    Risk level is probably medium.
    """

    verification = protocol.Verify(task.task_id, hallucinated_output)
    settlement = protocol.Slash_or_Reward(task.task_id)

    protocol.print_events()

    print("\n--- Final State ---")
    print("verification:", verification)
    print("settlement:", settlement)
    print("executor:", protocol.get_account(executor_id))
    print("client:", protocol.get_client(client_id))


if __name__ == "__main__":
    main()
