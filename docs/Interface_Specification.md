# 接口规范说明 (Interface Specification)

本项目包含三种架构的简化合约，它们的核心接口如下：

## 通用接口 (三种合约均支持)
- `balanceOf(address account)`: 查询指定地址的代币余额。
- `transfer(address to, uint256 amount)`: 向指定地址转账，返回 bool。

## ERC20Baseline.sol (无额外限制)
- `mint(address to, uint256 amount)`: 仅限 owner 调用。铸造代币用于初始化。

## ERC1400Style.sol (分区限制)
- `mintToPartition(address to, uint256 amount, bytes32 partition)`: 仅限 owner 调用。向指定分区铸造代币。
- 常量：`GENERAL`、`LOCKED`。
- 在 `_update` 中统一检查 `transfer` 和 `transferFrom`，只能从实际持有人的 `GENERAL` 分区转出代币，否则报错 "Insufficient GENERAL partition balance"。两条路径均同步更新总余额与 GENERAL 分区余额。

## ERC3643Style.sol (白名单与锁定)
- `setInvestorStatus(address investor, bool _approved, bool _revoked)`: 仅限 owner 调用。设置投资者状态。
- `setLockup(address investor, uint256 until)`: 仅限 owner 调用。设置投资者的锁定截止时间。
- `mint(address to, uint256 amount)`: 仅限 owner 调用。接收方必须已授权。
- 失败原因：
  - "Recipient not approved or revoked"（接收方未授权或已被撤销）
  - "Sender revoked"（发送方已被撤销资格）
  - "Sender in lockup"（发送方处于锁定期内）
