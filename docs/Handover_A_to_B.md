1. 环境准备
请确保电脑已安装 Node.js。在项目根目录执行以下命令安装依赖：

npm install
npm install @openzeppelin/contracts

注意：Windows PowerShell 用户请将 npm 替换为 npm.cmd，npx 替换为 npx.cmd。

2. 编译与测试
编译合约：npx hardhat compile

运行现有测试：npx hardhat test

运行 Gas 测量脚本：npx hardhat run scripts/measure_gas.ts

3. 运行结果说明
运行 Gas 脚本后，会在 results/gas_raw.csv 生成基础数据。目前测得的场景 A（开放转账）Gas 如下：

ERC20Baseline: 52143

ERC1400Style: 80368（2026-11-14 修复后重测；原始值 80306 保留在 gas_raw_before_fix.csv）

ERC3643Style: 61192

4. 接口调用注意事项
详细接口请见 docs/Interface_Specification.md。在你编写自动化测试脚本时，请注意以下初始化和规则调用差异：

关于 ERC1400Style (分区限制)

初始化铸造时，必须使用 mintToPartition 函数，并传入 GENERAL 分区。

GENERAL 的值为：ethers.keccak256(ethers.toUtf8Bytes("GENERAL"))。

该合约在 _update 中统一限制 transfer 和 transferFrom，只能从实际持有人的 GENERAL 分区转出代币，并同步更新分区账目。如果 GENERAL 余额不足，会触发 Insufficient GENERAL partition balance 的 revert。修复与回归结果见 docs/Security_Fix_Report.md。

关于 ERC3643Style (白名单与锁定)

在调用 mint 给投资者分配代币前，必须先用 setInvestorStatus(地址, true, false) 给该地址授权（approved=True）。

如果在白名单或锁定测试场景中，给发送方设置了 setLockup，必须在测试中模拟时间流逝，否则锁定期检查可能不会按预期生效。

违规转账的 revert 原因字符串包括：Recipient not approved or revoked、Sender revoked、Sender in lockup。

5. 现有测试用例参考
在 test 目录下，已包含：

ERC20Baseline.test.ts：基础合法转账与余额不足拦截。

OtherArchitectures.test.ts：1400 的分区拦截，以及 3643 的白名单授权与锁定拦截。
你可以直接基于这些测试脚本的结构，去扩展七类测试场景。
