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

    // Centralize restrictions in the ERC20 update hook so both transfer and
    // transferFrom enforce the same partition policy. Use from, not msg.sender:
    // an approved operator is not the owner of the transferred tokens.
    function _update(address from, address to, uint256 amount) internal override {
        if (from != address(0)) {
            require(balanceOfPartition[GENERAL][from] >= amount, "Insufficient GENERAL partition balance");
            balanceOfPartition[GENERAL][from] -= amount;
            if (to != address(0)) {
                balanceOfPartition[GENERAL][to] += amount;
            }
        }
        // Mint partition accounting is performed by mintToPartition above.
        // Any failure here reverts partition changes atomically as well.
        super._update(from, to, amount);
    }
}
