// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title AgentCreditProtocol
/// @notice Minimal escrow contract for bonded agent tasks.
/// @dev This contract is a PoC and has not been audited.
contract AgentCreditProtocol {
    enum TaskStatus {
        None,
        Bonded,
        Verified,
        Rewarded,
        Slashed
    }

    struct Account {
        uint256 stakeBalance;
        uint256 rewardBalance;
        uint256 slashedTotal;
    }

    struct Task {
        address executor;
        address client;
        uint256 bond;
        uint256 reward;
        bool verificationValid;
        string verificationReason;
        TaskStatus status;
    }

    mapping(address => Account) public accounts;
    mapping(bytes32 => Task) public tasks;
    mapping(address => uint256) public clientCredits;

    event Staked(address indexed executor, uint256 amount);
    event TaskOpened(bytes32 indexed taskId, address indexed executor, address indexed client, uint256 bond, uint256 reward);
    event Verified(bytes32 indexed taskId, bool valid, string reason);
    event Rewarded(bytes32 indexed taskId, address indexed executor, uint256 releasedBond, uint256 reward);
    event Slashed(bytes32 indexed taskId, address indexed executor, address indexed client, uint256 slashed);

    function stake() external payable {
        require(msg.value > 0, "stake amount must be positive");
        accounts[msg.sender].stakeBalance += msg.value;
        emit Staked(msg.sender, msg.value);
    }

    function openTask(
        bytes32 taskId,
        address executor,
        address client,
        uint256 bond,
        uint256 reward
    ) external {
        require(tasks[taskId].status == TaskStatus.None, "task exists");
        require(bond > 0, "bond must be positive");
        require(accounts[executor].stakeBalance >= bond, "insufficient stake");

        accounts[executor].stakeBalance -= bond;

        tasks[taskId] = Task({
            executor: executor,
            client: client,
            bond: bond,
            reward: reward,
            verificationValid: false,
            verificationReason: "",
            status: TaskStatus.Bonded
        });

        emit TaskOpened(taskId, executor, client, bond, reward);
    }

    /// @notice In production, this should be called by a verifier registry or oracle.
    function reportVerification(
        bytes32 taskId,
        bool valid,
        string calldata reason
    ) external {
        Task storage task = tasks[taskId];
        require(task.status == TaskStatus.Bonded, "task not bonded");

        task.verificationValid = valid;
        task.verificationReason = reason;
        task.status = TaskStatus.Verified;

        emit Verified(taskId, valid, reason);
    }

    function slashOrReward(bytes32 taskId) external {
        Task storage task = tasks[taskId];
        require(task.status == TaskStatus.Verified, "task not verified");

        Account storage executor = accounts[task.executor];

        if (task.verificationValid) {
            executor.stakeBalance += task.bond;
            executor.rewardBalance += task.reward;
            task.status = TaskStatus.Rewarded;

            emit Rewarded(taskId, task.executor, task.bond, task.reward);
        } else {
            executor.slashedTotal += task.bond;
            clientCredits[task.client] += task.bond;
            task.status = TaskStatus.Slashed;

            emit Slashed(taskId, task.executor, task.client, task.bond);
        }
    }
}
