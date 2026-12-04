
import random
import pandas as pd
import numpy as np

from pathlib import Path

from config import (
    GAS_COSTS,
    NUM_INVESTORS,
    NUM_TRANSACTIONS,
    RANDOM_SEED,
    DEFAULT_WHITELIST_RATIO,
    DEFAULT_LOCKUP_RATIO,
    DEFAULT_REVOKED_RATIO
)

from compliance import check_transfer


# ============================================================
# 1. Experiment configuration
# ============================================================

ARCHITECTURES = [
    "ERC20",
    "ERC1400",
    "ERC3643",
    "HYBRID"
]

FAILED_TX_GAS_RATIO = 0.6

# Number of random seeds for robustness experiments
NUM_SEEDS = 30

# Seed list: 42 is retained as the original experiment
SEED_LIST = [42 + i for i in range(NUM_SEEDS)]

OUTPUT_DIR = Path("simulation_results")
OUTPUT_DIR.mkdir(exist_ok=True)


# ============================================================
# 2. Generate investors
# ============================================================

def generate_investors(
    num,
    whitelist_ratio,
    lockup_ratio,
    revoked_ratio,
    rng
):
    """
    Generate investor agents using a local random generator.

    Each investor has:
    - is_approved
    - is_revoked
    - lockup_until
    - partition
    """

    investors = []

    for i in range(num):

        investors.append({

            "id": i,

            "is_approved":
                rng.random() < whitelist_ratio,

            "is_revoked":
                rng.random() < revoked_ratio,

            "lockup_until":
                1000 if rng.random() < lockup_ratio else 0,

            "partition":
                "GENERAL" if rng.random() > 0.1 else "LOCKED"

        })

    return investors


# ============================================================
# 3. Calculate investor population statistics
# ============================================================

def calculate_population_statistics(investors):
    """
    Calculate actual attribute proportions in the generated
    investor population.

    This is important because the generated population may not
    exactly match the configured probabilities.
    """

    df = pd.DataFrame(investors)

    stats = {

        "actual_approved_ratio":
            df["is_approved"].mean(),

        "actual_revoked_ratio":
            df["is_revoked"].mean(),

        "actual_locked_ratio":
            (df["lockup_until"] > 0).mean(),

        "actual_general_ratio":
            (df["partition"] == "GENERAL").mean(),

        "actual_general_and_approved_ratio":
            (
                (df["partition"] == "GENERAL")
                & df["is_approved"]
            ).mean(),

        "actual_approved_and_not_revoked_ratio":
            (
                df["is_approved"]
                & (~df["is_revoked"])
            ).mean(),

        "num_investors":
            len(df)

    }

    return stats


# ============================================================
# 4. Calculate theoretical success probabilities
# ============================================================

def calculate_theoretical_rates(
    investors,
    population_stats
):
    """
    Calculate two kinds of theoretical success rates:

    A. Configured-probability expectation:
       Uses the configured default probabilities.

    B. Conditional expectation:
       Uses the actual generated investor population.

    The second measure is especially useful for explaining
    the result of a specific random seed.
    """

    # --------------------------------------------------------
    # A. Configured probability expectation
    # --------------------------------------------------------

    whitelist = DEFAULT_WHITELIST_RATIO
    revoked = DEFAULT_REVOKED_RATIO
    locked = DEFAULT_LOCKUP_RATIO

    general = 0.9

    # current_time is randint(0, 2000), inclusive.
    # lockup_until = 1000.
    #
    # A locked investor is unlocked when current_time >= 1000.
    # Therefore, the probability of being unlocked is:
    # 1001 / 2001.

    unlocked_probability = (
        (1 - locked)
        + locked * (1001 / 2001)
    )

    configured_rates = {

        "ERC20": 1.0,

        "ERC1400": general,

        "ERC3643": (
            (1 - revoked)
            * unlocked_probability
            * whitelist
            * (1 - revoked)
        ),

        "HYBRID": (
            general
            * whitelist
            * whitelist
        )

    }

    # --------------------------------------------------------
    # B. Conditional expectation based on actual population
    # --------------------------------------------------------

    approved_ratio = (
        population_stats["actual_approved_ratio"]
    )

    revoked_ratio = (
        population_stats["actual_revoked_ratio"]
    )

    general_ratio = (
        population_stats["actual_general_ratio"]
    )

    general_approved_ratio = (
        population_stats[
            "actual_general_and_approved_ratio"
        ]
    )

    approved_not_revoked_ratio = (
        population_stats[
            "actual_approved_and_not_revoked_ratio"
        ]
    )

    # For ERC3643, sender eligibility also depends on time.
    #
    # For each investor:
    # - revoked investors are always rejected;
    # - unlocked investors are always eligible;
    # - locked investors become eligible when current_time >= 1000.
    #
    # Average eligibility over all investors and all possible
    # transaction times is calculated below.

    sender_eligible_values = []

    for investor in investors:

        if investor["is_revoked"]:
            eligibility = 0.0

        elif investor["lockup_until"] == 0:
            eligibility = 1.0

        else:
            eligibility = 1001 / 2001

        sender_eligible_values.append(eligibility)

    sender_eligible_ratio = np.mean(
        sender_eligible_values
    )

    conditional_rates = {

        "ERC20": 1.0,

        "ERC1400": general_ratio,

        "ERC3643": (
            sender_eligible_ratio
            * approved_not_revoked_ratio
        ),

        "HYBRID": (
            general_approved_ratio
            * approved_ratio
        )

    }

    return configured_rates, conditional_rates


# ============================================================
# 5. Run one simulation
# ============================================================

def run_simulation(
    architecture,
    whitelist_ratio,
    lockup_ratio,
    revoked_ratio,
    seed=RANDOM_SEED,
    investors=None
):
    """
    Run one Monte Carlo simulation for one architecture.

    A local random generator is used instead of global random.seed().

    If investors are supplied, the same investor population can be
    reused across architectures.

    This supports paired comparisons using common random numbers.
    """

    rng = random.Random(seed)

    # Generate population only if not supplied
    if investors is None:

        investors = generate_investors(
            NUM_INVESTORS,
            whitelist_ratio,
            lockup_ratio,
            revoked_ratio,
            rng
        )

    # Separate RNG for transaction sampling.
    # All architectures with the same seed receive the same
    # transaction sequence.
    tx_rng = random.Random(seed + 100000)

    records = []

    for tx_id in range(NUM_TRANSACTIONS):

        sender = tx_rng.choice(investors)

        receiver = tx_rng.choice(investors)

        current_time = tx_rng.randint(0, 2000)

        is_success, reason = check_transfer(
            architecture,
            sender,
            receiver,
            current_time
        )

        if is_success:
            actual_gas = GAS_COSTS[architecture]

        else:
            actual_gas = (
                GAS_COSTS[architecture]
                * FAILED_TX_GAS_RATIO
            )

        records.append({

            "architecture": architecture,

            "seed": seed,

            "tx_id": tx_id,

            "sender_id": sender["id"],

            "receiver_id": receiver["id"],

            "current_time": current_time,

            "success": is_success,

            "gas_used": actual_gas,

            "failure_reason": reason

        })

    return pd.DataFrame(records)


# ============================================================
# 6. Summarize one simulation
# ============================================================

def summarize_simulation(df):

    total_tx = len(df)

    success_count = int(df["success"].sum())

    fail_count = total_tx - success_count

    success_rate = (
        success_count / total_tx
        if total_tx > 0 else 0
    )

    avg_gas = df["gas_used"].mean()

    total_gas = df["gas_used"].sum()

    return {

        "architecture": df["architecture"].iloc[0],

        "seed": int(df["seed"].iloc[0]),

        "total_transactions": total_tx,

        "success_count": success_count,

        "failure_count": fail_count,

        "success_rate": success_rate * 100,

        "average_gas": avg_gas,

        "total_gas": total_gas

    }


# ============================================================
# 7. Failure reason statistics
# ============================================================

def summarize_failure_reasons(all_results):

    failure_df = all_results[
        all_results["success"] == False
    ].copy()

    if failure_df.empty:
        return pd.DataFrame()

    result = (

        failure_df

        .groupby(
            ["architecture", "failure_reason"]
        )

        .size()

        .reset_index(name="failure_count")

    )

    result["failure_percentage"] = (

        result["failure_count"]

        / result.groupby("architecture")[
            "failure_count"
        ].transform("sum")

        * 100

    )

    return result


# ============================================================
# 8. Run original seed-42 experiment
# ============================================================

def run_original_experiment():

    print("\n")
    print("=" * 65)
    print("ORIGINAL EXPERIMENT: RANDOM SEED 42")
    print("=" * 65)

    # Generate exactly one investor population.
    population_rng = random.Random(RANDOM_SEED)

    investors = generate_investors(
        NUM_INVESTORS,
        DEFAULT_WHITELIST_RATIO,
        DEFAULT_LOCKUP_RATIO,
        DEFAULT_REVOKED_RATIO,
        population_rng
    )

    population_stats = calculate_population_statistics(
        investors
    )

    configured_rates, conditional_rates = (
        calculate_theoretical_rates(
            investors,
            population_stats
        )
    )

    print("\n[Investor Population Statistics]")

    for key, value in population_stats.items():

        if isinstance(value, float):
            print(f"{key}: {value:.4f}")

        else:
            print(f"{key}: {value}")

    print("\n[Theoretical Success Rates]")

    for arch in ARCHITECTURES:

        print(
            f"{arch}: "
            f"configured={configured_rates[arch] * 100:.2f}%, "
            f"conditional={conditional_rates[arch] * 100:.2f}%"
        )

    all_results = []

    summary_data = []

    for arch in ARCHITECTURES:

        df = run_simulation(
            architecture=arch,

            whitelist_ratio=DEFAULT_WHITELIST_RATIO,

            lockup_ratio=DEFAULT_LOCKUP_RATIO,

            revoked_ratio=DEFAULT_REVOKED_RATIO,

            seed=RANDOM_SEED,

            investors=investors
        )

        all_results.append(df)

        summary = summarize_simulation(df)

        summary_data.append(summary)

        expected_rate = (
            conditional_rates[arch] * 100
        )

        print(f"\n[{arch}]")

        print(
            f"Actual success rate: "
            f"{summary['success_rate']:.2f}%"
        )

        print(
            f"Conditional expected rate: "
            f"{expected_rate:.2f}%"
        )

        print(
            f"Failures: "
            f"{summary['failure_count']}"
        )

        print(
            f"Average Gas: "
            f"{summary['average_gas']:,.2f}"
        )

        print(
            f"Total Gas: "
            f"{summary['total_gas']:,.2f}"
        )

    final_df = pd.concat(
        all_results,
        ignore_index=True
    )

    summary_df = pd.DataFrame(summary_data)

    failure_summary = summarize_failure_reasons(
        final_df
    )

    # Save original experiment outputs
    final_df.to_csv(
        OUTPUT_DIR / "monte_carlo_seed42_detail.csv",
        index=False
    )

    summary_df.to_csv(
        OUTPUT_DIR / "monte_carlo_seed42_summary.csv",
        index=False
    )

    failure_summary.to_csv(
        OUTPUT_DIR / "failure_reasons_seed42.csv",
        index=False
    )

    pd.DataFrame(
        [population_stats]
    ).to_csv(
        OUTPUT_DIR / "investor_population_seed42.csv",
        index=False
    )

    return final_df, summary_df


# ============================================================
# 9. Run multi-seed robustness experiment
# ============================================================

def run_multi_seed_experiment():

    print("\n")
    print("=" * 65)
    print("MULTI-SEED ROBUSTNESS EXPERIMENT")
    print("=" * 65)

    all_seed_results = []

    for seed in SEED_LIST:

        print(f"\nRunning seed {seed}...")

        # One population per seed, shared across architectures.
        population_rng = random.Random(seed)

        investors = generate_investors(
            NUM_INVESTORS,
            DEFAULT_WHITELIST_RATIO,
            DEFAULT_LOCKUP_RATIO,
            DEFAULT_REVOKED_RATIO,
            population_rng
        )

        for arch in ARCHITECTURES:

            df = run_simulation(
                architecture=arch,

                whitelist_ratio=DEFAULT_WHITELIST_RATIO,

                lockup_ratio=DEFAULT_LOCKUP_RATIO,

                revoked_ratio=DEFAULT_REVOKED_RATIO,

                seed=seed,

                investors=investors
            )

            all_seed_results.append(
                summarize_simulation(df)
            )

    multi_df = pd.DataFrame(
        all_seed_results
    )

    # --------------------------------------------------------
    # Calculate mean, standard deviation and 95% CI
    # --------------------------------------------------------

    robustness_summary = (

        multi_df

        .groupby("architecture")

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
            ),

            std_average_gas=(
                "average_gas",
                "std"
            ),

            mean_total_gas=(
                "total_gas",
                "mean"
            )

        )

        .reset_index()

    )

    # Approximate 95% confidence interval using
    # the t critical value for 29 degrees of freedom.
    #
    # For 30 seeds, t_0.975 approximately equals 2.045.

    t_critical = 2.045

    robustness_summary["ci95_margin"] = (

        t_critical

        * robustness_summary["std_success_rate"]

        / np.sqrt(NUM_SEEDS)

    )

    robustness_summary["ci95_lower"] = (

        robustness_summary["mean_success_rate"]

        - robustness_summary["ci95_margin"]

    )

    robustness_summary["ci95_upper"] = (

        robustness_summary["mean_success_rate"]

        + robustness_summary["ci95_margin"]

    )

    multi_df.to_csv(
        OUTPUT_DIR / "multi_seed_detail.csv",
        index=False
    )

    robustness_summary.to_csv(
        OUTPUT_DIR / "multi_seed_summary.csv",
        index=False
    )

    print("\n[Multi-seed Results]")

    print(
        robustness_summary.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    return multi_df, robustness_summary


# ============================================================
# 10. Main
# ============================================================

if __name__ == "__main__":

    print("=" * 65)
    print("MONTE CARLO SIMULATION")
    print("=" * 65)

    # Step 1: Original experiment with seed 42
    original_detail, original_summary = (
        run_original_experiment()
    )

    # Step 2: Multi-seed robustness experiment
    multi_detail, multi_summary = (
        run_multi_seed_experiment()
    )

    print("\n")
    print("=" * 65)
    print("ALL EXPERIMENTS COMPLETED")
    print(f"Results saved in: {OUTPUT_DIR}")
    print("=" * 65)
