// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

contract ERC3643Style is ERC20, Ownable {
    mapping(address => bool) public approved;
    mapping(address => bool) public revoked;
    mapping(address => uint256) public lockupUntil;

    constructor() ERC20("ERC3643Style", "E3643") Ownable(msg.sender) {}

    function setInvestorStatus(address investor, bool _approved, bool _revoked) external onlyOwner {
        approved[investor] = _approved;
        revoked[investor] = _revoked;
    }

    function setLockup(address investor, uint256 until) external onlyOwner {
        lockupUntil[investor] = until;
    }

    function mint(address to, uint256 amount) external onlyOwner {
        require(approved[to] && !revoked[to], "Recipient not approved");
        _mint(to, amount);
    }

    // OpenZeppelin v5 的钩子函数名为 _update
    function _update(address from, address to, uint256 value) internal override {
        // 只有转账时才检查规则（铸造时 from 为 0 地址，不触发）
        if (from != address(0) && to != address(0)) {
            require(approved[to] && !revoked[to], "Recipient not approved or revoked");
            require(!revoked[from], "Sender revoked");
            require(block.timestamp >= lockupUntil[from], "Sender in lockup");
        }
        super._update(from, to, value);
    }
}