# Part B 测试运行指南（Windows / VS Code）

## 1. 打开项目

将 ZIP 解压到一个新文件夹。在 VS Code 中选择“文件 → 打开文件夹”，打开包含 package.json、contracts 和 experiments 的目录。终端必须位于这一层。不要把新文件夹直接覆盖进旧项目。

先运行 `node --version`。交付验证使用 Node 24.22.1、Hardhat 3.21.2、Solidity 0.8.34。初次安装依赖和编译器需要联网。不需要 MetaMask、真实 ETH、Sepolia 私钥或启动单独节点。

## 2. 安装并检查

VS Code → 终端 → 新建终端，依次执行：

```powershell
npm.cmd ci
npm.cmd run build
npm.cmd run typecheck
npm.cmd test
```

预期：编译成功、类型检查无错误、原有与安全回归共14项测试通过。这14项仅为原有测试层，不是完整B部分。

## 3. 运行53条B部分用例

```powershell
npm.cmd run experiments
```

默认重复3轮。每轮预期：48 PASS、5 N/A。合计159条case-run：144 PASS、15 N/A，0 FAIL、0 BLOCKED；156条操作记录。

G12可执行，但只说明当前实现允许取消approved后继续发送，不代表该政策已经确认。G12不计入政策执行率。

每次运行的完整记录存入 results/runs/<run_id>/。results/ 下同名CSV和JSON为最新运行，会覆盖上次快捷副本；归档保留。

如只想快速跑1轮：

```powershell
$env:EXPERIMENT_REPEATS="1"
npm.cmd run experiments
Remove-Item Env:EXPERIMENT_REPEATS
```

此时预期48 PASS、5 N/A、52条操作。重复数合法范围1–100。回到默认运行要移除环境变量。

## 4. 生成指标、报告和图表

需要Python 3.10或更新版本；验证使用Python3.12.14。先执行：

```powershell
py -m pip install -r experiments/requirements.txt
py experiments/analyze_results.py
```

如果没有py命令，改用python；如果终端找不到Python，先安装Python并重启VS Code。成功后显示“Data validated; metrics, report and four figures regenerated.”

可选一条命令串行检查并运行（已完成Python依赖安装后）：

```powershell
npm.cmd run partb
```

partb使用python命令；如果你的系统只有py，请依次运行前面的独立命令。

## 5. 查看文件

| 文件 | 用途 |
|---|---|
| experiment_design/Test_Cases.xlsx | 原始53条修复版测试计划 |
| experiment_design/test_cases.json | 与Excel对应的机器可读计划，运行时无需安装Excel库 |
| experiments/run_all_experiments.ts | 场景编排、独立初始化、连续用例控制 |
| experiments/scenario_helpers.ts | 通用执行、状态断言、错误解码与CSV写入 |
| results/case_results.csv | 每轮每条用例的结果；优先检查此表 |
| results/raw_experiment_results.csv | 每个操作的完整结果，含状态前后快照 |
| results/processed_results.csv | 适合分析和交给C的数据 |
| results/case_summary.csv | 每条用例跨重复轮次的通过/失败汇总 |
| results/metrics_summary.json | 五类指标的结构化汇总 |
| results/metrics_summary.xlsx | 本次交付结果的Excel快照，重新运行不会自动刷新 |
| results/Test_Cases_Executed.xlsx | 已回填本次执行结果的快照，重新运行不会自动刷新 |
| figures/*.png | 四张由真实数据生成的图表 |
| docs/Experimental_Design_and_Analysis.md | 分析脚本生成的英文方法与结果报告 |
| docs/Data_Schema.md | 字段说明 |
| experiment_design/Evaluation_Metrics.md | 公式、分母和缺失值口径 |

重新运行后，最新CSV/JSON才是权威结果；交付Excel快照仅记录包内run_id。可在Excel通过“数据→从文本/CSV”导入最新CSV。无需逐格手动填写原用例表。

## 6. 如何判断完成

查看 case_results.csv：所有可执行用例应为PASS，5条能力缺口为N/A。若有FAIL，查看raw_experiment_results中的assertion_error、failure_reason和状态快照；BLOCKED代表环境/前置步骤错误，不能当作成功拦截。

预期失败的用例显示 actual=revert、test_passed=true，这是正确结果。它们使用静态预检查，未发送交易，所以Gas与tx_hash为空；这不是遗漏，也不代表0Gas的链上失败交易。

F01→F02→F03有意共享状态；G13分三笔操作记录。其他用例重新部署，避免互相污染。

## 7. 修改实验或交给C

test_cases.json是Excel计划的机器可读副本，函数、金额和初始化实现在run_all_experiments.ts与scenario_helpers.ts中；这不是执行自然语言的引擎。修改用例时必须同时更新计划、代码与指标口径，不能只改Excel文字就期待行为改变。

交给C：raw/processed CSV、manifest.json、test_cases.json、Evaluation_Metrics.md、Data_Schema.md、analyze_results.py和figures。C可以运行Python分析脚本独立复现指标和图表；不需要重新执行Solidity才能分析现有记录。

## 8. 常见问题

- PowerShell禁止执行脚本：使用npm.cmd和npx.cmd。
- Solidity编译器下载失败：检查网络后重跑build；不是合约测试失败。
- Python找不到matplotlib：用同一个解释器执行安装和分析，例如py -m pip与py。
- N/A多于5：查看是否改了用例计划；当前版本不支持自动授权过期、指定分区转账、分区规则更新等。
- Gas与包内数字不同：先核对manifest里的合约/编译配置/依赖版本与初始状态。不要混合修复前后的数据。
- 不要同时运行多个Hardhat编译命令；依次等待上一条完成。
