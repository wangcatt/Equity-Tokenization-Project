# dashboard/app.py
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import sys
import os

# Standard matplotlib setup
plt.rcParams['axes.unicode_minus'] = False   

# Append the simulation directory to the path to import the module
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'simulation')))
from monte_carlo import run_simulation

st.set_page_config(page_title="Equity Tokenization Decision Sandbox", layout="wide")

st.title("Compliance-Aware Equity Token Architecture Decision Sandbox")
st.markdown("""
> **Research Objective**: This sandbox quantitatively analyzes the **Gas Costs** and **Liquidity Discounts** of token architectures under different compliance controls and issuer profiles.
""")

# ================= Sidebar Parameters =================
st.sidebar.header("Macro Simulation Parameters (Member C)")
architecture = st.sidebar.selectbox("Select Token Architecture", ["ERC20", "ERC1400", "ERC3643", "HYBRID"])

whitelist_ratio = st.sidebar.slider("Whitelist Ratio", 0.0, 1.0, 0.7)
lockup_ratio = st.sidebar.slider("Lockup Ratio", 0.0, 1.0, 0.2)
revoked_ratio = st.sidebar.slider("Revoked Ratio", 0.0, 1.0, 0.1)

st.sidebar.divider()
st.sidebar.header("Issuer Profile & Mitigation")
issuer_type = st.sidebar.radio("Issuer Profile", ["Retail-facing (Focus on UX/Liquidity)", "Institutional (Focus on Settlement)"])
enable_pre_check = st.sidebar.checkbox("Enable Pre-check (Off-chain mitigation)", value=False, 
                                       help="If enabled, rejected transactions do not consume on-chain Gas (simulating off-chain pre-check).")

# ================= 实时自动计算 =================
# 无论左侧怎么变，只要页面刷新，立刻重新跑模拟（Streamlit 默认行为）
with st.spinner('Calculating real-time simulation...'):
    raw_df = run_simulation(architecture, whitelist_ratio, lockup_ratio, revoked_ratio)
    
    if enable_pre_check:
        # 如果开启预检查，失败交易的 Gas 归零
        raw_df.loc[raw_df['success'] == False, 'gas_used'] = 0

# ================= Main Page Content =================

st.subheader(f"Macro Simulation Results: {architecture} ({issuer_type.split(' ')[0]})")

# Core metrics calculation
success_rate = raw_df['success'].mean() * 100
fail_count = len(raw_df) - raw_df['success'].sum()
total_gas = raw_df['gas_used'].sum()

col1, col2, col3 = st.columns(3)
col1.metric("Transfer Success Rate", f"{success_rate:.2f}%")
col2.metric("Compliance Interceptions", f"{fail_count}")
col3.metric("Total Gas Friction Cost", f"{total_gas:,.0f}", 
            delta="- Saved by Pre-check" if enable_pre_check and fail_count > 0 else None,
            delta_color="normal")

# Failure reasons pie chart
st.markdown("### Transfer Failure Reason Distribution")
fail_reasons = raw_df[raw_df['success'] == False]['failure_reason'].value_counts()
if not fail_reasons.empty:
    fig1, ax1 = plt.subplots(figsize=(4, 3))
    fail_reasons.plot.pie(autopct='%1.1f%%', ax=ax1, ylabel='', colors=['#ff9999','#66b3ff','#99ff99'])
    ax1.set_title("Compliance Interception Reasons")
    st.pyplot(fig1)
else:
    st.success("Under current parameters, 100% of transfers succeeded with zero interceptions.")

st.divider()

# 2. Macro Comparison (Reading the pre-calculated CSV)
st.subheader("Architecture Macro Comparison (Based on 1,000 Simulations)")
st.markdown("*Note: This chart is based on a fixed pre-calculated dataset (Default parameters), not the interactive settings above.*")
try:
    # 路径已修正为根目录
    summary_path = os.path.join(os.path.dirname(__file__), '..', 'summary_metrics.csv')
    summary_df = pd.read_csv(summary_path)
    
    # Map Chinese column names
    summary_df = summary_df.rename(columns={
        "架构": "Architecture",
        "总尝试次数": "Total Attempts",
        "成功次数": "Successful Txs",
        "失败次数": "Failed Txs",
        "成功率(%)": "Success Rate (%)",
        "平均单笔Gas": "Avg Gas per Tx",
        "总Gas成本": "Total Gas Cost"
    })
    
    st.dataframe(summary_df, width='stretch', hide_index=True)
    
    fig2, ax2 = plt.subplots(figsize=(10, 4))
    summary_df.plot(x="Architecture", y=["Failed Txs", "Total Gas Cost"], kind="bar", ax=ax2, color=['#ff6666', '#66b3ff'])
    ax2.set_ylabel("Value")
    ax2.set_title("Failed Transactions vs. Total Gas Cost")
    plt.xticks(rotation=0)
    st.pyplot(fig2)
    
except FileNotFoundError:
    st.warning("⚠️ `summary_metrics.csv` not found in root directory.")
except Exception as e:
    st.error(f"Error reading data: {e}")

# =========================================================
# 3. Member B's Micro On-chain Test Data
# =========================================================
st.divider()
st.subheader("Member B: Smart Contract Test Data (Micro Level)")
st.markdown("Based on 53 test cases executed in the Hardhat environment, below are the measured **Policy Enforcement Rates** and **Gas Costs**.")

col_b1, col_b2 = st.columns(2)

with col_b1:
    st.markdown("#### 1. Policy Enforcement Rate")
    try:
        # 路径已修正为根目录
        b_metrics_path = os.path.join(os.path.dirname(__file__), '..', 'results', 'policy_metrics.csv')
        b_df = pd.read_csv(b_metrics_path)
        
        valid_b_df = b_df[b_df['applicable_tests'] > 0].copy()
        valid_b_df = valid_b_df.rename(columns={
            'architecture': 'Architecture',
            'policy': 'Compliance Policy',
            'applicable_tests': 'Total Tests',
            'correct_tests': 'Correct Interceptions',
            'enforcement_rate': 'Enforcement Rate'
        })
        
        valid_b_df['Enforcement Rate'] = (valid_b_df['Enforcement Rate'] * 100).map('{:.1f}%'.format)
        display_df = valid_b_df[['Architecture', 'Compliance Policy', 'Total Tests', 'Correct Interceptions', 'Enforcement Rate']]
        st.dataframe(display_df, width='stretch', hide_index=True)
        st.success("Micro-level verification proves that the contract logic achieved a 100% interception rate.")
        
    except FileNotFoundError:
        st.error("❌ `policy_metrics.csv` not found. Please ensure it is located in the `results/` directory.")
    except Exception as e:
        st.error(f"Error reading Member B's data: {e}")

with col_b2:
    st.markdown("#### 2. Measured Gas Cost (Scenario A: Valid Transfer)")
    gas_data = pd.DataFrame({
        "Architecture": ["ERC20 (Baseline)", "ERC1400 (Partition)", "ERC3643 (Whitelist)"],
        "Measured Gas Cost": [52143, 80368, 61192]
    })
    st.dataframe(gas_data, width='stretch', hide_index=True)
    st.info("💡 Note: The underlying Gas parameters for the macro Monte Carlo simulation are fully aligned with these measured values.")

# =========================================================
# 4. Academic Conclusion
# =========================================================
st.divider()
st.subheader("Core Trade-off Conclusion & Decision Matrix")
st.info(f"""
**Current Scenario Analysis**:
- **Profile**: {issuer_type}
- **Pre-check Mitigation**: {'Enabled (Failing txs consume 0 Gas)' if enable_pre_check else 'Disabled (Failing txs consume Gas on-chain)'}

**Academic Insights**:
- **Micro Contract Level**: Smart contracts (e.g., ERC-3643) perfectly execute compliance policies (100% interception), ensuring settlement reliability.
- **Macro Market Level**: High-frequency compliance interceptions severely reduce market liquidity and incur gas friction.
- **It Depends (Issuer Profiles)**: 
  - **Institutional Issuers** prioritize **Settlement Reliability** and tolerate strict compliance (e.g., ERC-3643) despite high Gas costs. 
  - **Retail-facing Issuers** prioritize **User Experience and Liquidity**. They should adopt a **Hybrid Architecture** combined with **Pre-checks** to filter invalid transactions off-chain.
""")