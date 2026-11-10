// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

contract ERC1400Style is ERC20, Ownable {
    bytes32 public constant GENERAL = keccak256("GENERAL");
    bytes32 public constant LOCKED = keccak256("LOCKED");

    mapping(bytes32 => mapping(address => uint256)) public balanceOfPartition;

    constructor() ERC20("ERC1400Style", "E14") Ownable(msg.sender) {}

    function mintToPartition(address to, uint256 amount, bytes32 partition) external onlyOwner {
        require(partition == GENERAL || partition == LOCKED, "Invalid partition");
        balanceOfPartition[partition][to] += amount;
        _mint(to, amount); // 维护总供应量
    }

    // 重写 transfer，限制只能从 GENERAL 分区转出
    function transfer(address to, uint256 amount) public override returns (bool) {
        require(balanceOfPartition[GENERAL][msg.sender] >= amount, "Insufficient GENERAL partition balance");
        balanceOfPartition[GENERAL][msg.sender] -= amount;
        balanceOfPartition[GENERAL][to] += amount;
        return super.transfer(to, amount);
    }
}