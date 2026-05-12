# Agent Credit Protocol Technical Specification

## 1. Objective

Agent Credit Protocol defines a minimal state machine for economically accountable autonomous agents.

The protocol is designed for cases where the agent output can be checked by objective rules.

Examples:

- JSON parseability
- JSON schema conformance
- Function argument validity
- Static policy checks
- Compile checks
- Budget threshold checks

The protocol should not be used for subjective answer quality in the MVP.

---

## 2. Actors

### Executor Node

The agent or agent operator that produces an output.

Responsibilities:

- Stake collateral
- Accept task rules
- Produce output
- Accept slashing if output violates objective criteria

### Client

The user or system requesting the agent output.

Responsibilities:

- Define success/failure criteria
- Receive compensation if the executor fails verification

### Verifier

A deterministic function that evaluates output against a rule.

Examples:

- JSON schema verifier
- Compiler verifier
- Wallet policy verifier
- Budget rule verifier

### Protocol

The settlement layer that holds stake, records verification, and settles outcomes.

---

## 3. Core Primitives

### 3.1 Stake

```text
Stake(executor_id, amount) -> Account
```

Adds stake to the executor account.

Preconditions:

- amount > 0

Postconditions:

- executor.stake_balance increases by amount

---

### 3.2 Verify

```text
Verify(task_id, output) -> VerificationResult
```

Runs the task verifier against the executor output.

Preconditions:

- task exists
- task status is BONDED
- verifier_type is supported

Postconditions:

- task.output is stored
- task.verification_result is stored
- task status becomes VERIFIED

---

### 3.3 Slash_or_Reward

```text
Slash_or_Reward(task_id) -> Settlement
```

Settles the task based on the stored verification result.

Preconditions:

- task exists
- task status is VERIFIED
- task has not been settled

If verification is valid:

```text
executor.stake_balance += task.bond
executor.reward_balance += task.reward
task.status = REWARDED
```

If verification is invalid:

```text
client.credit_balance += task.bond
executor.slashed_total += task.bond
task.status = SLASHED
```

---

## 4. State Machine

```text
NONE
  |
  | Stake()
  v
STAKED
  |
  | open_task()
  v
BONDED
  |
  | Verify()
  v
VERIFIED
  |
  | Slash_or_Reward()
  +-------------> REWARDED
  |
  +-------------> SLASHED
```

---

## 5. Data Model

### Account

```json
{
  "executor_id": "node_001",
  "stake_balance": 100,
  "reward_balance": 0,
  "slashed_total": 0
}
```

### Task

```json
{
  "task_id": "task_xxx",
  "executor_id": "node_001",
  "client_id": "user_001",
  "bond": 25,
  "reward": 5,
  "verifier_type": "json_schema",
  "schema": {},
  "status": "BONDED"
}
```

### VerificationResult

```json
{
  "valid": false,
  "reason": "Output is not valid JSON",
  "details": {}
}
```

### Settlement

```json
{
  "task_id": "task_xxx",
  "verdict": "SLASHED",
  "slashed": 25,
  "rewarded": 0,
  "client_credit": 25
}
```

---

## 6. Security Constraints

### Determinism

The verifier should be deterministic.  
The same input must produce the same result.

### Bounded Liability

The client cannot receive more than the bonded amount.

### No Subjective Judgement

The MVP must avoid claims like:

- answer was not useful
- answer was low quality
- agent should have known better

Only objective failures are supported.

### No Yield Guarantee

For DeFi use cases, the protocol should only cover agent control errors, not trading losses.

---

## 7. Recommended First Verifier

`json_schema`

Why:

- Easy to understand
- Easy to test
- Common developer pain
- Low regulatory risk
- Strong demo potential

First public claim:

> This protocol slashes agents that promise valid JSON but return invalid output.

---

## 8. Extension Path

### Phase 1

In-memory Python protocol and deterministic JSON schema verifier.

### Phase 2

Solidity escrow contract and off-chain verifier signatures.

### Phase 3

Open verifier registry.

### Phase 4

Agent reputation ledger.

### Phase 5

Integration with Agent frameworks and LLM gateways.
