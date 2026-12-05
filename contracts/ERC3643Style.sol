// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

contract ERC3643Style is ERC20, Ownable {
    mapping(address => bool) public approved;
    mapping(address => bool) public revoked;
    mapping(address => uint256) public lockupUntil;

    // 【新增】可配置的合规严格程度开关（对应导师反馈）
    bool public isKycEnforced = true; 

    constructor() ERC20("ERC3643Style", "E3643") Ownable(msg.sender) {}

    // 【新增】允许管理员动态调整KYC严格程度
    function setKycEnforcement(bool _enforced) external onlyOwner {
        isKycEnforced = _enforced;
    }

    function setInvestorStatus(address investor, bool _approved, bool _revoked) external onlyOwner {
        approved[investor] = _approved;
        revoked[investor] = _revoked;
    }

    function setLockup(address investor, uint256 until) external onlyOwner {
        lockupUntil[investor] = until;
    }

    function mint(address to, uint256 amount) external onlyOwner {
        // 【修改】根据开关决定是否检查白名单
        if (isKycEnforced) {
            require(approved[to] && !revoked[to], "Recipient not approved");
        }
        _mint(to, amount);
    }

    function _update(address from, address to, uint256 value) internal override {
        if (from != address(0) && to != address(0)) {
            // 【修改】根据开关决定是否强制进行白名单/撤销检查
            if (isKycEnforced) {
                require(approved[to] && !revoked[to], "Recipient not approved or revoked");
                require(!revoked[from], "Sender revoked");
            }
            // 锁定检查依然保留
            require(block.timestamp >= lockupUntil[from], "Sender in lockup");
        }
        super._update(from, to, value);
    }
}