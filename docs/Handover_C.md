# C → 全组 (A & B) 仿真引擎与沙盒交接

## 交付内容

- **`/simulation`**：宏观仿真引擎。包含架构配置（`config.py`）、合约合规逻辑映射（`compliance.py`，含新增的 HYBRID 混合架构）、蒙特卡洛推演核心（`monte_carlo.py`）及敏感性分析脚本（`sensitivity.py`）。
- **`/dashboard`**：交互式决策沙盒（`app.py`）。纯英文 UI，包含动态参数调整、Pre-check 缓解机制、宏观仿真图表及微观实测数据展示。
- **`/simulation/*.csv`**：仿真输出数据集。包含架构宏观汇总（`summary_metrics.csv`）与 1000 次交易明细（`monte_carlo_results.csv`）。
- **`/docs`**：C的工作日志（`Member_C_Work_Log.md`）及最终答辩话术草稿。

## 已完成验收

1. **宏观引擎与微观数据对齐**：仿真引擎中的 Gas 基准参数已完全同步 B 的实测数据（ERC20: 52143, ERC1400: 80368, ERC3643: 61192）。前端已成功读取并渲染 B 的 `policy_metrics.csv`，剔除了 0 测试项，100% 拦截率图表显示正常。
2. **四架构蒙特卡洛运行**：已跑通 ERC20、ERC1400、ERC3643 及创新引入的 HYBRID（混合架构）。核心数据发现：HYBRID 因双重合规限制（分区+白名单），成功率最低（40.9%），证实了合规规则机械叠加的反噬效应。
3. **交互边界与 Pre-check 测试**：左侧滑块在 0% - 100% 极端边界下系统运行稳定，饼图动态响应无报错。勾选 Pre-check（链下预检查）后，失败交易 Gas 成功归零，前端 Total Gas 指标实时暴跌，直观展示了缓解机制的商业价值。
4. **状态一致性**：前端所有读取路径已完成相对路径适配（`os.path.dirname`），确保不同电脑环境直接 clone 即可运行，无绝对路径死锁。

## 全组独立复现步骤

在项目根目录：

```powershell
# 1. 确保安装了 C 的环境依赖
pip install -r requirements.txt

# 2. （可选）重新生成宏观仿真数据
cd simulation
python monte_carlo.py
cd ..

# 3. 启动交互式沙盒前端
streamlit run dashboard/app.py