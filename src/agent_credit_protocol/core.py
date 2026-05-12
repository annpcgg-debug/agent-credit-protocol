from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List
from uuid import uuid4

from .core_types import VerificationResult
from .verifiers import verify_json_schema


class ProtocolError(Exception):
    """Raised when a protocol invariant is violated."""


class TaskStatus(str, Enum):
    BONDED = "BONDED"
    VERIFIED = "VERIFIED"
    REWARDED = "REWARDED"
    SLASHED = "SLASHED"


@dataclass
class Account:
    executor_id: str
    stake_balance: int = 0
    reward_balance: int = 0
    slashed_total: int = 0


@dataclass
class ClientBalance:
    client_id: str
    credit_balance: int = 0


@dataclass
class Task:
    task_id: str
    executor_id: str
    client_id: str
    bond: int
    reward: int
    verifier_type: str
    schema: Dict[str, Any]
    status: TaskStatus
    output: str | None = None
    verification: VerificationResult | None = None


@dataclass
class Settlement:
    task_id: str
    verdict: str
    slashed: int
    rewarded: int
    released_bond: int
    client_credit: int
    reason: str


class AgentCreditProtocol:
    """
    Minimal in-memory implementation of the Agent Credit Protocol.

    Core primitives:
    - Stake()
    - Verify()
    - Slash_or_Reward()
    """

    def __init__(self) -> None:
        self.accounts: Dict[str, Account] = {}
        self.clients: Dict[str, ClientBalance] = {}
        self.tasks: Dict[str, Task] = {}
        self.events: List[str] = []

    def _emit(self, event: str) -> None:
        self.events.append(event)

    def get_account(self, executor_id: str) -> Account:
        if executor_id not in self.accounts:
            self.accounts[executor_id] = Account(executor_id=executor_id)
        return self.accounts[executor_id]

    def get_client(self, client_id: str) -> ClientBalance:
        if client_id not in self.clients:
            self.clients[client_id] = ClientBalance(client_id=client_id)
        return self.clients[client_id]

    def Stake(self, executor_id: str, amount: int) -> Account:
        """
        Stake collateral for an executor node.

        Preconditions:
        - amount > 0
        """
        if amount <= 0:
            raise ProtocolError("Stake amount must be positive.")

        account = self.get_account(executor_id)
        account.stake_balance += amount
        self._emit(f"[Stake] executor={executor_id} amount={amount}")
        return account

    def stake(self, executor_id: str, amount: int) -> Account:
        return self.Stake(executor_id, amount)

    def open_task(
        self,
        executor_id: str,
        client_id: str,
        bond: int,
        reward: int,
        verifier_type: str,
        schema: Dict[str, Any],
    ) -> Task:
        """
        Open a task and lock executor bond.

        Preconditions:
        - bond > 0
        - reward >= 0
        - executor has enough stake
        - verifier_type is supported
        """
        if bond <= 0:
            raise ProtocolError("Bond must be positive.")
        if reward < 0:
            raise ProtocolError("Reward cannot be negative.")
        if verifier_type != "json_schema":
            raise ProtocolError(f"Unsupported verifier_type: {verifier_type}")

        account = self.get_account(executor_id)
        if account.stake_balance < bond:
            raise ProtocolError("Insufficient executor stake.")

        account.stake_balance -= bond

        task = Task(
            task_id=f"task_{uuid4().hex}",
            executor_id=executor_id,
            client_id=client_id,
            bond=bond,
            reward=reward,
            verifier_type=verifier_type,
            schema=schema,
            status=TaskStatus.BONDED,
        )

        self.tasks[task.task_id] = task
        self._emit(
            f"[OpenTask] task={task.task_id} executor={executor_id} "
            f"client={client_id} bond={bond} verifier={verifier_type}"
        )
        return task

    def get_task(self, task_id: str) -> Task:
        if task_id not in self.tasks:
            raise ProtocolError(f"Task not found: {task_id}")
        return self.tasks[task_id]

    def Verify(self, task_id: str, output: str) -> VerificationResult:
        """
        Verify executor output against the task verifier.

        Preconditions:
        - task exists
        - task status is BONDED
        """
        task = self.get_task(task_id)
        if task.status != TaskStatus.BONDED:
            raise ProtocolError(f"Task cannot be verified from status: {task.status}")

        if task.verifier_type == "json_schema":
            result = verify_json_schema(output, task.schema)
        else:
            raise ProtocolError(f"Unsupported verifier_type: {task.verifier_type}")

        task.output = output
        task.verification = result
        task.status = TaskStatus.VERIFIED

        self._emit(
            f"[Verify] task={task_id} valid={result.valid} reason={result.reason}"
        )
        return result

    def verify(self, task_id: str, output: str) -> VerificationResult:
        return self.Verify(task_id, output)

    def Slash_or_Reward(self, task_id: str) -> Settlement:
        """
        Settle a verified task.

        If valid:
        - release bond
        - issue reward credit to executor

        If invalid:
        - slash bond
        - credit client
        """
        task = self.get_task(task_id)
        if task.status != TaskStatus.VERIFIED:
            raise ProtocolError(f"Task cannot be settled from status: {task.status}")
        if task.verification is None:
            raise ProtocolError("Task has no verification result.")

        account = self.get_account(task.executor_id)
        client = self.get_client(task.client_id)

        if task.verification.valid:
            account.stake_balance += task.bond
            account.reward_balance += task.reward
            task.status = TaskStatus.REWARDED

            settlement = Settlement(
                task_id=task.task_id,
                verdict="REWARDED",
                slashed=0,
                rewarded=task.reward,
                released_bond=task.bond,
                client_credit=0,
                reason=task.verification.reason,
            )

            self._emit(
                f"[Reward] executor={task.executor_id} "
                f"released_bond={task.bond} reward={task.reward}"
            )
            return settlement

        client.credit_balance += task.bond
        account.slashed_total += task.bond
        task.status = TaskStatus.SLASHED

        settlement = Settlement(
            task_id=task.task_id,
            verdict="SLASHED",
            slashed=task.bond,
            rewarded=0,
            released_bond=0,
            client_credit=task.bond,
            reason=task.verification.reason,
        )

        self._emit(
            f"[Slash] executor={task.executor_id} slashed={task.bond} "
            f"client={task.client_id} credited={task.bond}"
        )
        return settlement

    def slash_or_reward(self, task_id: str) -> Settlement:
        return self.Slash_or_Reward(task_id)

    def print_events(self) -> None:
        for event in self.events:
            print(event)
