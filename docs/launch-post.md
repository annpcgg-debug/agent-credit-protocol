# Launch Post Draft

Title options:

1. Agent Credit Protocol: slash agents that return invalid JSON
2. I built a tiny protocol that makes AI agents lose stake when they break schemas
3. Open-source PoC: economic slashing for verifiable LLM failures

Post:

I open-sourced a minimal protocol-layer PoC for economically accountable AI agents.

It has three primitives:

- Stake()
- Verify()
- Slash_or_Reward()

The first verifier is intentionally boring: JSON schema validation.

Demo flow:

1. Executor stakes 100 credits.
2. Task locks 25 credits as bond.
3. Agent promises valid JSON.
4. Agent returns malformed text.
5. Verify() fails deterministically.
6. Slash_or_Reward() slashes the 25-credit bond to the client.

The goal is not to judge subjective answer quality.
The goal is to create a simple settlement layer for objective agent failures:
invalid JSON, schema mismatch, wrong function args, compile failures, wallet policy violations.

Repo: <insert GitHub link>
