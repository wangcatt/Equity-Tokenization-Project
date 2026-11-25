# A 部分合约修复与验收记录

修复日期：2026-11-14。基础版本：上传 ZIP，提交 9d72e849fba2cad38870319e7a21507c533bbbb0。

## 已修复：ERC1400 授权转账绕过分区限制

原代码仅重写 transfer。继承的 transferFrom 可以使用总余额，既不检查 GENERAL 余额，也不更新分区账目。持有人授权第三方后，可以转走 LOCKED 持仓；合法授权转账也会造成总余额与分区余额不一致。

修复将分区检查和账目更新移到 OpenZeppelin ERC20 的 _update 钩子。transfer 和 transferFrom 统一执行规则；扣减依据 from（实际持有人），不是 msg.sender（可能为操作员）。mintToPartition 继续负责铸造时的分区入账，避免重复记账。底层转账失败时，分区、余额及 allowance 的修改均回滚。

本次仅修改 contracts/ERC1400Style.sol 的合约逻辑；ERC20Baseline 与 ERC3643Style 保持原实现。

## 回归证据

新增 test/SecurityRegression.test.ts，共 10 项测试。

- 使用原始 ERC1400：6 项通过、4 项失败，复现 LOCKED 绕过及账目不一致。
- 使用修复后版本：新增 10 项全部通过；连同原有 4 项共 14 项通过。
- 覆盖直接/授权转账、混合持仓、返回转账、自转账、失败回滚、allowance、非法分区和管理员权限。
- 验证 ERC3643 的 transferFrom 同样执行接收方白名单、发送方撤销及锁定检查。

验证环境：Node v24.22.1、npm 11.9.0、Hardhat 3.21.2、solc 0.8.34；默认编译配置。

验证命令：

```powershell
npm.cmd ci
npx.cmd hardhat build
npx.cmd tsc --noEmit
npx.cmd hardhat test
npx.cmd hardhat run scripts/measure_gas.ts
```

以上编译、类型检查、14 项测试和 Gas 导出均通过。编译器和依赖可能需要联网下载。无需启动独立节点或设置 Sepolia 私钥。

## Gas 数据版本

results/gas_raw.csv 是修复后重新测量的基准数据：ERC20=52143，ERC1400=80368，ERC3643=61192。results/gas_raw_before_fix.csv 保留原 ZIP 的数据。不要混用两个代码版本；这些是单次正常转账，不是完整七类实验。

## 保留的设计边界

- ERC3643 没有自动授权到期逻辑。取消发送方 approved 但不设置 revoked，仍允许发送；这是待小组确认的政策，未擅自改为双向白名单。要禁止现有持有人发送，请设置 revoked=true。
- ERC1400 仍为简化 GENERAL/LOCKED 模型，没有指定分区转账、自动解锁或规则更新接口。
- 本次是针对已发现漏洞的修复和回归验证，不是完整安全审计或完整 ERC 标准认证。

## B 的接力步骤

在新目录解压项目、安装依赖、重跑以上命令。Test_Cases.xlsx 中的分区回归用例可改为“可执行”，但实际结果需使用本版本重新记录。自动授权过期和未实现的分区接口继续标记不支持；发送方 approved 政策继续等待确认。接下来扩展七类场景与完整 CSV，不把本次回归测试当作已完成全部 Part B。
