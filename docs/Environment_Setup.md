# 环境配置说明 (Environment Setup)

本项目使用 Hardhat 3 进行智能合约开发。

## 版本信息
- Node.js: v24.22.1（本次修复与B实验验证版本）
- npm: 10.x 或 11.x
- Hardhat: 3.21.2
- Solidity 编译器: 0.8.34 (由 Hardhat 自动下载)

## 安装步骤
1. 克隆/下载本仓库代码。
2. 在项目根目录执行依赖安装：
   `npm install` (或 `npm.cmd install` 如果你在 Windows PowerShell 下)
3. 安装 OpenZeppelin 合约库：
   `npm install @openzeppelin/contracts`

## 编译与测试
- 编译合约：`npx hardhat compile`
- 运行测试：`npx hardhat test`

**Windows 用户注意**：如果在 PowerShell 中遇到“禁止运行脚本”的错误，请将 `npm` 替换为 `npm.cmd`，`npx` 替换为 `npx.cmd`。