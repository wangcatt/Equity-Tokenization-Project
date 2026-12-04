
# simulation/sensitivity.py

import random
from pathlib import Path

import pandas as pd

from config import (
    NUM_INVESTORS,
    DEFAULT_WHITELIST_RATIO,
    DEFAULT_LOCKUP_RATIO,
    DEFAULT_REVOKED_RATIO
)

from monte_carlo import (
    ARCHITECTURES,
    SEED_LIST,
    generate_investors,
    run_simulation,
    summarize_simulation
)


# ============================================================
# 1. Configuration
# ============================================================

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "simulation_results"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

WHITELIST_VALUES = [
    0.5, 0.6, 0.7, 0.8, 0.9, 1.0
]

LOCKUP_VALUES = [
    0.0, 0.1, 0.2, 0.3, 0.4
]


# ============================================================
# 2. Generic sensitivity experiment
# ============================================================

def run_parameter_sensitivity(
    parameter_name,
    parameter_values
):
    """
    Run sensitivity analysis for all architectures
    using the existing Monte Carlo simulation.

    Common random numbers are used:
    - Same seed
    - Same investor population across architectures
    - Same transaction sequence across architectures

    Only the selected parameter is changed.
    """

    print(f"\nStarting {parameter_name} sensitivity analysis...")

    records = []

    for parameter_value in parameter_values:

        print(
            f"\nTesting {parameter_name} = "
            f"{parameter_value:.0%}"
        )

        # ----------------------------------------------------
        # Run all random seeds
        # ----------------------------------------------------

        for seed in SEED_LIST:

            # Start with default parameters
            whitelist_ratio = DEFAULT_WHITELIST_RATIO
            lockup_ratio = DEFAULT_LOCKUP_RATIO
            revoked_ratio = DEFAULT_REVOKED_RATIO

            # Change only the selected parameter
            if parameter_name == "whitelist_ratio":

                whitelist_ratio = parameter_value

            elif parameter_name == "lockup_ratio":

                lockup_ratio = parameter_value

            else:

                raise ValueError(
                    f"Unsupported parameter: {parameter_name}"
                )

            # Generate one shared investor population
            # for all architectures under this seed.
            population_rng = random.Random(seed)

            investors = generate_investors(
                NUM_INVESTORS,
                whitelist_ratio,
                lockup_ratio,
                revoked_ratio,
                population_rng
            )

            # ------------------------------------------------
            # Compare all four architectures
            # ------------------------------------------------

            for architecture in ARCHITECTURES:

                df = run_simulation(
                    architecture=architecture,
                    whitelist_ratio=whitelist_ratio,
                    lockup_ratio=lockup_ratio,
                    revoked_ratio=revoked_ratio,
                    seed=seed,
                    investors=investors
                )

                result = summarize_simulation(df)

                records.append({

                    "parameter": parameter_name,

                    "parameter_value": parameter_value,

                    "architecture": architecture,

                    "seed": seed,

                    "success_rate": result["success_rate"],

                    "failure_count": result["failure_count"],

                    "average_gas": result["average_gas"],

                    "total_gas": result["total_gas"]

                })

    detail_df = pd.DataFrame(records)

    # ========================================================
    # 3. Aggregate results across seeds
    # ========================================================

    summary_df = (

        detail_df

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

            mean_failure_count=(
                "failure_count",
                "mean"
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

    # ========================================================
    # 4. Save CSV files
    # ========================================================

    detail_path = (
        OUTPUT_DIR /
        f"{parameter_name}_sensitivity_detail.csv"
    )

    summary_path = (
        OUTPUT_DIR /
        f"{parameter_name}_sensitivity_summary.csv"
    )

    detail_df.to_csv(
        detail_path,
        index=False
    )

    summary_df.to_csv(
        summary_path,
        index=False
    )

    print("\nSensitivity analysis completed.")

    print("\nSummary:")

    print(
        summary_df.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    print(f"\nDetailed results: {detail_path}")
    print(f"Summary results: {summary_path}")

    return detail_df, summary_df


# ============================================================
# 5. Main
# ============================================================

if __name__ == "__main__":

    print("=" * 65)
    print("PARAMETER SENSITIVITY ANALYSIS")
    print("=" * 65)

    # Experiment A: Whitelist approval ratio
    whitelist_detail, whitelist_summary = (
        run_parameter_sensitivity(
            "whitelist_ratio",
            WHITELIST_VALUES
        )
    )

    # Experiment B: Lock-up investor ratio
    lockup_detail, lockup_summary = (
        run_parameter_sensitivity(
            "lockup_ratio",
            LOCKUP_VALUES
        )
    )

    print("\nAll sensitivity experiments completed.")
