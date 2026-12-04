# ============================================================
# dashboard/app.py
# Equity Tokenization Decision Sandbox
# Member C - Monte Carlo Simulation & Interactive Dashboard
# ============================================================

import sys
import random
from pathlib import Path

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# 1. Project paths and imports
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SIMULATION_DIR = PROJECT_ROOT / "simulation"
RESULTS_DIR = PROJECT_ROOT / "simulation_results"

sys.path.insert(0, str(SIMULATION_DIR))

import config as cfg
import monte_carlo as mc


# Ensure all simulation outputs are saved in project root
mc.OUTPUT_DIR = RESULTS_DIR
mc.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


ARCHITECTURES = [
    "ERC20",
    "ERC1400",
    "ERC3643",
    "HYBRID"
]


# ============================================================
# 2. Streamlit page configuration
# ============================================================

st.set_page_config(
    page_title="Equity Tokenization Decision Sandbox",
    page_icon="📊",
    layout="wide"
)

st.title("Equity Tokenization Decision Sandbox")

st.markdown("""
### Compliance-Aware Architecture Comparison

This sandbox evaluates four equity tokenization architectures
under different investor compliance profiles.

The simulation focuses on:

- Transfer success rate
- Compliance rejection patterns
- Simulated on-chain Gas costs
- Architecture-level trade-offs
- Parameter sensitivity

**Important:** Transfer success rate is used as a proxy for
transaction accessibility and compliance-related transaction
friction. It is not a direct measurement of real-world market
liquidity.
""")


# ============================================================
# 3. Sidebar: Interactive parameters
# ============================================================

st.sidebar.header("Scenario Configuration")

architecture = st.sidebar.selectbox(
    "Select Token Architecture",
    ARCHITECTURES
)

st.sidebar.markdown("---")

st.sidebar.subheader("Investor Compliance Profile")

whitelist_ratio = st.sidebar.slider(
    "Whitelist Approval Ratio",
    min_value=0.0,
    max_value=1.0,
    value=float(cfg.DEFAULT_WHITELIST_RATIO),
    step=0.05,
    format="%.0f%%"
)

lockup_ratio = st.sidebar.slider(
    "Lock-up Investor Ratio",
    min_value=0.0,
    max_value=1.0,
    value=float(cfg.DEFAULT_LOCKUP_RATIO),
    step=0.05,
    format="%.0f%%"
)

revoked_ratio = st.sidebar.slider(
    "Revoked Investor Ratio",
    min_value=0.0,
    max_value=1.0,
    value=float(cfg.DEFAULT_REVOKED_RATIO),
    step=0.05,
    format="%.0f%%"
)

st.sidebar.markdown("---")

st.sidebar.subheader("Simulation Settings")

seed = st.sidebar.number_input(
    "Random Seed",
    min_value=0,
    max_value=999999,
    value=int(cfg.RANDOM_SEED),
    step=1
)

st.sidebar.caption(
    f"Investors: {cfg.NUM_INVESTORS:,}"
)

st.sidebar.caption(
    f"Transaction Attempts: {cfg.NUM_TRANSACTIONS:,}"
)

st.sidebar.caption(
    "Investor and transaction counts are currently "
    "controlled by simulation/config.py."
)

st.sidebar.markdown("---")

issuer_type = st.sidebar.radio(
    "Issuer Business Perspective",
    [
        "Retail-facing",
        "Institutional"
    ]
)

enable_pre_check = st.sidebar.checkbox(
    "Enable Idealized Off-chain Pre-check",
    value=False
)

st.sidebar.caption(
    "Pre-check is an idealized assumption: rejected transfers "
    "are assumed to consume zero on-chain Gas. "
    "Off-chain processing costs are not included."
)


# ============================================================
# 4. Cached single-run simulation
# ============================================================

@st.cache_data(show_spinner=False)
def run_single_simulation(
    architecture,
    whitelist_ratio,
    lockup_ratio,
    revoked_ratio,
    seed
):
    """
    Run one architecture using the existing Monte Carlo module.

    The investor population is generated with a local RNG.
    The existing run_simulation function generates the
    transaction sequence using the same seed.

    No compliance rules are duplicated in this dashboard.
    """

    population_rng = random.Random(seed)

    investors = mc.generate_investors(
        cfg.NUM_INVESTORS,
        whitelist_ratio,
        lockup_ratio,
        revoked_ratio,
        population_rng
    )

    df = mc.run_simulation(
        architecture=architecture,
        whitelist_ratio=whitelist_ratio,
        lockup_ratio=lockup_ratio,
        revoked_ratio=revoked_ratio,
        seed=seed,
        investors=investors
    )

    return df


# ============================================================
# 5. Run interactive simulation
# ============================================================

st.header("1. Interactive Scenario Simulation")

st.markdown(
    "The following results are generated using the selected "
    "architecture and investor compliance parameters."
)

with st.spinner("Running Monte Carlo simulation..."):

    raw_df = run_single_simulation(
        architecture,
        whitelist_ratio,
        lockup_ratio,
        revoked_ratio,
        int(seed)
    )


# Preserve original Gas values before applying pre-check
raw_df = raw_df.copy()

raw_df["gas_before_precheck"] = raw_df["gas_used"]

if enable_pre_check:

    raw_df.loc[
        raw_df["success"] == False,
        "gas_used"
    ] = 0


# ============================================================
# 6. Calculate interactive metrics
# ============================================================

total_transactions = len(raw_df)

success_count = int(
    raw_df["success"].sum()
)

failure_count = (
    total_transactions - success_count
)

success_rate = (
    success_count / total_transactions * 100
    if total_transactions > 0 else 0
)

failure_rate = 100 - success_rate

gas_without_precheck = (
    raw_df["gas_before_precheck"].sum()
)

gas_with_precheck = (
    raw_df["gas_used"].sum()
)

gas_saved = (
    gas_without_precheck - gas_with_precheck
)

average_gas = (
    raw_df["gas_used"].mean()
    if total_transactions > 0 else 0
)

total_gas = raw_df["gas_used"].sum()


# ============================================================
# 7. Display key metrics
# ============================================================

st.subheader("Simulation Results")

col1, col2, col3, col4 = st.columns(4)

with col1:

    st.metric(
        "Transfer Success Rate",
        f"{success_rate:.2f}%"
    )

with col2:

    st.metric(
        "Rejected Transfers",
        f"{failure_count:,}"
    )

with col3:

    st.metric(
        "Average Gas per Attempt",
        f"{average_gas:,.2f}"
    )

with col4:

    st.metric(
        "Total On-chain Gas",
        f"{total_gas:,.0f}"
    )


if enable_pre_check:

    st.success(
        f"Idealized Pre-check saves "
        f"{gas_saved:,.0f} units of simulated on-chain Gas."
    )

    st.caption(
        "This saving only represents avoided on-chain Gas "
        "for rejected transfers. It excludes off-chain "
        "identity verification and pre-check processing costs."
    )


# ============================================================
# 8. Scenario information
# ============================================================

with st.expander("View Current Scenario Parameters"):

    scenario_info = pd.DataFrame({

        "Parameter": [
            "Architecture",
            "Whitelist Ratio",
            "Lock-up Ratio",
            "Revoked Ratio",
            "Random Seed",
            "Number of Investors",
            "Transaction Attempts",
            "Issuer Perspective",
            "Pre-check Enabled"
        ],

        "Value": [
            architecture,
            f"{whitelist_ratio:.0%}",
            f"{lockup_ratio:.0%}",
            f"{revoked_ratio:.0%}",
            seed,
            cfg.NUM_INVESTORS,
            cfg.NUM_TRANSACTIONS,
            issuer_type,
            enable_pre_check
        ]

    })

    st.dataframe(
        scenario_info,
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# 9. Failure reason analysis
# ============================================================

st.subheader("Failure Reason Analysis")

failure_df = raw_df[
    raw_df["success"] == False
].copy()

if failure_df.empty:

    st.info(
        "No rejected transfers occurred in this simulation."
    )

else:

    reason_counts = (
        failure_df["failure_reason"]
        .value_counts()
        .rename_axis("Failure Reason")
        .reset_index(name="Count")
    )

    col1, col2 = st.columns([1, 1])

    with col1:

        st.markdown("**Failure Counts**")

        st.bar_chart(
            reason_counts.set_index("Failure Reason")
        )

    with col2:

        st.markdown("**Failure Distribution**")

        st.dataframe(
            reason_counts,
            use_container_width=True,
            hide_index=True
        )

        reason_counts["Percentage"] = (
            reason_counts["Count"]
            / reason_counts["Count"].sum()
            * 100
        )

        st.caption(
            "Percentages are calculated among rejected "
            "transfers, not among all transaction attempts."
        )

        st.dataframe(
            reason_counts[
                ["Failure Reason", "Percentage"]
            ].style.format({
                "Percentage": "{:.2f}%"
            }),
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# 10. Architecture comparison: 30-seed experiment
# ============================================================

st.markdown("---")

st.header("2. Multi-seed Architecture Comparison")

st.markdown("""
The formal robustness experiment uses:

- 30 random seeds
- 1,000 transaction attempts per seed
- 1,000 investors
- The same investor population and transaction sequence
  across architectures within each seed

This produces 30,000 simulated transaction attempts
per architecture.
""")


refresh_experiment = st.button(
    "Run / Refresh Formal 30-seed Experiment",
    type="primary"
)

if refresh_experiment:

    with st.spinner(
        "Running the formal 30-seed experiment..."
    ):

        multi_detail, multi_summary = (
            mc.run_multi_seed_experiment()
        )

    st.success(
        "Formal multi-seed experiment completed. "
        "Results have been refreshed."
    )

    st.cache_data.clear()

    st.rerun()


summary_path = (
    RESULTS_DIR / "multi_seed_summary.csv"
)

if summary_path.exists():

    summary_df = pd.read_csv(summary_path)

    st.caption(
        "The table below is loaded from "
        "simulation_results/multi_seed_summary.csv. "
        "If config.py or the simulation rules have changed "
        "since the CSV was generated, refresh the experiment "
        "before interpreting the results."
    )

    display_columns = [
        "architecture",
        "mean_success_rate",
        "std_success_rate",
        "ci95_lower",
        "ci95_upper",
        "mean_average_gas",
        "std_average_gas"
    ]

    available_columns = [
        c for c in display_columns
        if c in summary_df.columns
    ]

    comparison_df = summary_df[
        available_columns
    ].copy()

    st.markdown("**30-seed Robustness Results**")

    st.dataframe(
        comparison_df.style.format({
            "mean_success_rate": "{:.2f}%",
            "std_success_rate": "{:.2f}",
            "ci95_lower": "{:.2f}%",
            "ci95_upper": "{:.2f}%",
            "mean_average_gas": "{:,.2f}",
            "std_average_gas": "{:,.2f}"
        }),
        use_container_width=True,
        hide_index=True
    )

    if "mean_success_rate" in summary_df.columns:

        st.markdown("**Mean Transfer Success Rate**")

        chart_df = summary_df[
            ["architecture", "mean_success_rate"]
        ].set_index("architecture")

        st.bar_chart(chart_df)

    if "mean_average_gas" in summary_df.columns:

        st.markdown("**Mean Gas Consumption per Attempt**")

        gas_chart_df = summary_df[
            ["architecture", "mean_average_gas"]
        ].set_index("architecture")

        st.bar_chart(gas_chart_df)

else:

    st.warning(
        "No formal multi-seed result file was found. "
        "Click the button above to generate the results."
    )


# ============================================================
# 11. Parameter sensitivity analysis
# ============================================================

st.markdown("---")

st.header("3. Parameter Sensitivity Analysis")

st.markdown("""
This section examines how changes in investor compliance
profiles affect the four token architectures.

All sensitivity experiments use multiple random seeds.
Within each seed and parameter setting, architectures share
the same investor population and transaction sequence.
""")


@st.cache_data(show_spinner=False)
def run_sensitivity_experiment(
    parameter_name,
    parameter_values,
    default_whitelist,
    default_lockup,
    default_revoked
):
    """
    Run sensitivity analysis with common random numbers.

    The function reuses the existing Monte Carlo implementation.
    """

    records = []

    for parameter_value in parameter_values:

        for current_seed in mc.SEED_LIST:

            current_whitelist = default_whitelist
            current_lockup = default_lockup
            current_revoked = default_revoked

            if parameter_name == "whitelist_ratio":

                current_whitelist = parameter_value

            elif parameter_name == "lockup_ratio":

                current_lockup = parameter_value

            population_rng = random.Random(
                current_seed
            )

            investors = mc.generate_investors(
                cfg.NUM_INVESTORS,
                current_whitelist,
                current_lockup,
                current_revoked,
                population_rng
            )

            for arch in ARCHITECTURES:

                df = mc.run_simulation(
                    architecture=arch,
                    whitelist_ratio=current_whitelist,
                    lockup_ratio=current_lockup,
                    revoked_ratio=current_revoked,
                    seed=current_seed,
                    investors=investors
                )

                result = mc.summarize_simulation(df)

                records.append({

                    "parameter": parameter_name,

                    "parameter_value": parameter_value,

                    "architecture": arch,

                    "seed": current_seed,

                    "success_rate": result[
                        "success_rate"
                    ],

                    "average_gas": result[
                        "average_gas"
                    ]

                })

    return pd.DataFrame(records)


# ------------------------------------------------------------
# 11A. Whitelist ratio sensitivity
# ------------------------------------------------------------

st.subheader("A. Whitelist Approval Ratio")

st.markdown("""
The whitelist ratio represents the proportion of investors
who have been approved.

Other parameters are held constant.
""")

whitelist_values = [
    0.5,
    0.6,
    0.7,
    0.8,
    0.9,
    1.0
]

run_whitelist = st.button(
    "Run Whitelist Sensitivity Analysis"
)

if run_whitelist:

    with st.spinner(
        "Running whitelist sensitivity experiments..."
    ):

        whitelist_results = run_sensitivity_experiment(
            "whitelist_ratio",
            whitelist_values,
            cfg.DEFAULT_WHITELIST_RATIO,
            cfg.DEFAULT_LOCKUP_RATIO,
            cfg.DEFAULT_REVOKED_RATIO
        )

        st.session_state[
            "whitelist_sensitivity_results"
        ] = whitelist_results


if "whitelist_sensitivity_results" in st.session_state:

    whitelist_results = st.session_state[
        "whitelist_sensitivity_results"
    ]

    whitelist_summary = (

        whitelist_results

        .groupby([
            "parameter_value",
            "architecture"
        ])

        .agg(
            mean_success_rate=(
                "success_rate",
                "mean"
            ),

            std_success_rate=(
                "success_rate",
                "std"
            ),

            mean_average_gas=(
                "average_gas",
                "mean"
            )
        )

        .reset_index()
    )

    st.markdown(
        "**Success Rate under Different Whitelist Ratios**"
    )

    whitelist_chart = whitelist_summary.pivot(
        index="parameter_value",
        columns="architecture",
        values="mean_success_rate"
    )

    whitelist_chart.index = [
        f"{x:.0%}" for x in whitelist_chart.index
    ]

    st.line_chart(whitelist_chart)

    st.dataframe(
        whitelist_summary.style.format({
            "parameter_value": "{:.0%}",
            "mean_success_rate": "{:.2f}%",
            "std_success_rate": "{:.2f}",
            "mean_average_gas": "{:,.2f}"
        }),
        use_container_width=True,
        hide_index=True
    )


# ------------------------------------------------------------
# 11B. Lock-up ratio sensitivity
# ------------------------------------------------------------

st.markdown("---")

st.subheader("B. Lock-up Investor Ratio")

st.markdown("""
This experiment changes the proportion of investors
assigned a lock-up status.

It does not change the duration of the lock-up period.

The current Monte Carlo implementation uses a fixed
lockup_until value of 1000 and transaction times between
0 and 2000.
""")

lockup_values = [
    0.0,
    0.1,
    0.2,
    0.3,
    0.4
]

run_lockup = st.button(
    "Run Lock-up Ratio Sensitivity Analysis"
)

if run_lockup:

    with st.spinner(
        "Running lock-up sensitivity experiments..."
    ):

        lockup_results = run_sensitivity_experiment(
            "lockup_ratio",
            lockup_values,
            cfg.DEFAULT_WHITELIST_RATIO,
            cfg.DEFAULT_LOCKUP_RATIO,
            cfg.DEFAULT_REVOKED_RATIO
        )

        st.session_state[
            "lockup_sensitivity_results"
        ] = lockup_results


if "lockup_sensitivity_results" in st.session_state:

    lockup_results = st.session_state[
        "lockup_sensitivity_results"
    ]

    lockup_summary = (

        lockup_results

        .groupby([
            "parameter_value",
            "architecture"
        ])

        .agg(
            mean_success_rate=(
                "success_rate",
                "mean"
            ),

            std_success_rate=(
                "success_rate",
                "std"
            ),

            mean_average_gas=(
                "average_gas",
                "mean"
            )
        )

        .reset_index()
    )

    st.markdown(
        "**Success Rate under Different Lock-up Ratios**"
    )

    lockup_chart = lockup_summary.pivot(
        index="parameter_value",
        columns="architecture",
        values="mean_success_rate"
    )

    lockup_chart.index = [
        f"{x:.0%}" for x in lockup_chart.index
    ]

    st.line_chart(lockup_chart)

    st.dataframe(
        lockup_summary.style.format({
            "parameter_value": "{:.0%}",
            "mean_success_rate": "{:.2f}%",
            "std_success_rate": "{:.2f}",
            "mean_average_gas": "{:,.2f}"
        }),
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# 12. Decision support
# ============================================================

st.markdown("---")

st.header("4. Decision Support & Industry Implications")

st.markdown("""
The most suitable architecture depends on the issuer's
compliance requirements and the desired level of transaction
accessibility.
""")

if issuer_type == "Retail-facing":

    st.subheader("Retail-facing Issuer Perspective")

    st.markdown("""
    Retail-facing platforms may place greater emphasis on:

    - Lower transaction rejection rates
    - Simpler investor onboarding
    - Easier transfer experiences
    - Reduced failed transaction costs

    A restrictive architecture may increase compliance
    protection but can also create additional transaction
    friction.

    Therefore, architecture selection should balance
    compliance requirements with investor accessibility.
    """)

else:

    st.subheader("Institutional Issuer Perspective")

    st.markdown("""
    Institutional platforms may place greater emphasis on:

    - Investor eligibility verification
    - Transfer restrictions
    - Regulatory compliance
    - Controlled settlement processes
    - Clear auditability

    More restrictive architectures may be appropriate
    when stronger transfer controls are required.

    However, their additional rejection rates and execution
    costs should also be considered.
    """)


st.markdown("### Current Architecture Rules")

rule_table = pd.DataFrame({

    "Architecture": [
        "ERC20",
        "ERC1400",
        "ERC3643",
        "HYBRID"
    ],

    "Main Compliance Controls": [
        "No additional transfer restrictions",
        "Sender must be in GENERAL partition",
        "Sender revocation and lock-up checks; "
        "receiver approval and revocation checks",
        "Sender GENERAL partition and "
        "sender/receiver whitelist approval"
    ]

})

st.dataframe(
    rule_table,
    use_container_width=True,
    hide_index=True
)


st.info("""
**Interpretation note**

The issuer perspective changes the decision-making lens,
not the underlying contract rules or simulated outcomes.

Transfer success rate is not equivalent to actual market
liquidity. Real liquidity analysis would require additional
market mechanisms such as order books, bid-ask spreads,
trading demand, and price impact.
""")


# ============================================================
# 13. Download current simulation results
# ============================================================

st.markdown("---")

st.header("5. Export Simulation Results")

csv_data = raw_df.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Current Simulation CSV",
    data=csv_data,
    file_name=(
        f"{architecture}_simulation_seed_{seed}.csv"
    ),
    mime="text/csv"
)


# ============================================================
# 14. Footer
# ============================================================

st.markdown("---")

st.caption("""
Equity Tokenization Decision Sandbox
Member C - Market Simulation and Interactive Sandbox

Simulation results are generated from simplified investor
profiles and compliance rules. They should be interpreted
as controlled experimental results rather than predictions
of actual financial-market behavior.
""")