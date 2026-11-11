# dashboard/app.py
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import sys
import os

# 将 simulation 目录加入路径，以便导入
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'simulation')))
from monte_carlo import run_simulation

st.set_page_config(page_title="股权代币化决策沙盒", layout="wide")

st.title("📊 合规感知型股权代币架构决策沙盒")
st.markdown("""
> **核心洞察**：本沙盒量化分析 ERC20、ERC1400、ERC3643 三种架构在引入合规控制后的 **Gas 成本** 与 **流动性折损**。
""")

# ================= 侧边栏参数设置 =================
st.sidebar.header("🛠️ 仿真参数设置")
architecture = st.sidebar.selectbox("选择代币架构", ["ERC20", "ERC1400", "ERC3643"])
whitelist_ratio = st.sidebar.slider("白名单比例 (Whitelist Ratio)", 0.0, 1.0, 0.7)
lockup_ratio = st.sidebar.slider("锁定期比例 (Lockup Ratio)", 0.0, 1.0, 0.2)
revoked_ratio = st.sidebar.slider("撤销资格比例 (Revoked Ratio)", 0.0, 1.0, 0.1)

# 初始化 session_state 用于保存单次模拟的结果
if 'df' not in st.session_state:
    st.session_state.df = None

if st.sidebar.button("▶️ 运行单次模拟"):
    with st.spinner('正在执行蒙特卡洛仿真...'):
        st.session_state.df = run_simulation(architecture, whitelist_ratio, lockup_ratio, revoked_ratio)

# ================= 主页面内容 =================

# 1. 单次模拟结果展示
if st.session_state.df is not None:
    df = st.session_state.df
    
    # 核心指标计算
    success_rate = df['success'].mean() * 100
    fail_count = len(df) - df['success'].sum()
    total_gas = df['gas_used'].sum()
    
    st.subheader(f"📌 当前架构: {architecture} 的模拟结果")
    col1, col2, col3 = st.columns(3)
    col1.metric("交易成功率", f"{success_rate:.2f}%")
    col2.metric("合规拦截次数", f"{fail_count} 次")
    col3.metric("总 Gas 摩擦成本", f"{total_gas:,.0f}")
    
    # 失败原因饼图
    st.markdown("### 📈 交易失败原因分布")
    fail_reasons = df[df['success'] == False]['failure_reason'].value_counts()
    if not fail_reasons.empty:
        fig1, ax1 = plt.subplots(figsize=(6, 4))
        fail_reasons.plot.pie(autopct='%1.1f%%', ax=ax1, ylabel='', colors=['#ff9999','#66b3ff','#99ff99'])
        ax1.set_title("合规拦截原因占比")
        st.pyplot(fig1)
    else:
        st.success("🎉 当前参数下，100% 交易成功，无任何拦截！")
else:
    st.info("👈 请点击左侧的“运行单次模拟”按钮，查看动态交互结果。")

st.divider()

# 2. 宏观对比结果展示（读取刚才跑的 summary_metrics.csv）
st.subheader("🏁 三架构宏观对比 (基于 1000 次仿真预计算)")
try:
    # 动态定位到 simulation 目录下的 csv
    summary_path = os.path.join(os.path.dirname(__file__), '..', 'simulation', 'summary_metrics.csv')
    summary_df = pd.read_csv(summary_path)
    
    # 展示表格
    st.dataframe(summary_df, use_container_width=True)
    
    # 展示柱状图
    fig2, ax2 = plt.subplots(figsize=(10, 4))
    summary_df.plot(x="架构", y=["失败次数", "总Gas成本"], kind="bar", ax=ax2, color=['#ff6666', '#66b3ff'])
    ax2.set_ylabel("数值")
    ax2.set_title("失败次数与总Gas成本对比")
    plt.xticks(rotation=0)
    st.pyplot(fig2)
    
except FileNotFoundError:
    st.warning("⚠️ 未找到 summary_metrics.csv。请先在终端进入 `simulation` 文件夹，运行 `python monte_carlo.py`。")
except Exception as e:
    st.error(f"读取数据出错: {e}")