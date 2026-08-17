"""Correlation analysis for the S0 benchmark scenario.

Computes a Pearson correlation matrix (with p-values and significance stars)
across 50 years of simulated trajectories for the nine indicators discussed
in Chapter 5.1 of the paper. The output is written as a markdown table that
can replace the original Fig. 5-1 (Correlation_Ring.png).
"""
from __future__ import annotations

import os
from itertools import combinations
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

from robustness_common import (
    apply_xlsx_policy_trajectory,
    setup_engine,
    stable_seed,
)

# Indicators used in Chapter 5.1 (9 indicators total).
HISTORY_INDICATORS = [
    "green_power_volume",
    "carbon_reduction",
    "clearing_price",
    "welfare",
    "total_policy_cost",
    "gdp",
]
RESULTS_INDICATORS = [
    "green_penetration_rate",
    "capacity_utilization",
    "total_green_demand",
]

# Ordered list matching the 5.1 narrative.
INDICATORS = HISTORY_INDICATORS + RESULTS_INDICATORS

# Markdown table friendly display labels (row/col headers).
LABELS: Dict[str, str] = {
    "green_power_volume": "Green Trading Volume",
    "carbon_reduction": "Carbon Reduction",
    "clearing_price": "Clearing Price",
    "welfare": "Welfare",
    "total_policy_cost": "Policy Cost",
    "gdp": "GDP",
    "green_penetration_rate": "Green Penetration",
    "capacity_utilization": "Capacity Utilization",
    "total_green_demand": "Green Demand",
}


def load_s0_result(seed: int = None, years: int = 50) -> Dict[str, Any]:
    """Run the S0 benchmark scenario and return the full result dict."""
    _, math_go = setup_engine()
    if seed is None:
        seed = stable_seed("S0")
    restore = apply_xlsx_policy_trajectory()
    try:
        return math_go.run_scenario(
            "S0",
            years=years,
            num_firms=(10, 5),
            num_consumers=10,
            seed=seed,
        )
    finally:
        restore()


def build_dataframe(result: Dict[str, Any]) -> pd.DataFrame:
    """Build a yearly DataFrame with the nine indicators from S0 output."""
    history = result["history"]
    results = result["results"]

    data: Dict[str, List[float]] = {}
    for key in HISTORY_INDICATORS:
        data[key] = list(history[key])

    for key in RESULTS_INDICATORS:
        data[key] = [yearly[key] for yearly in results]

    df = pd.DataFrame(data)[INDICATORS]

    # Sanity checks.
    assert len(df) == 50, f"Expected 50 yearly observations, got {len(df)}"
    for col in INDICATORS:
        assert df[col].notna().all(), f"Column {col} contains missing values"

    return df


def compute_correlation_and_pvalues(
    df: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Return Pearson correlation matrix, p-value matrix, and variance flags."""
    cols = df.columns.tolist()
    n = len(cols)
    corr = pd.DataFrame(np.eye(n), index=cols, columns=cols)
    pvals = pd.DataFrame(np.eye(n), index=cols, columns=cols)
    has_variance = df.std(ddof=0) > 0

    for i, j in combinations(range(n), 2):
        xi, xj = df.iloc[:, i], df.iloc[:, j]
        if not has_variance.iloc[i] or not has_variance.iloc[j]:
            # Pearson correlation is undefined when at least one variable is
            # constant. Mark with NaN.
            corr.iloc[i, j] = corr.iloc[j, i] = np.nan
            pvals.iloc[i, j] = pvals.iloc[j, i] = np.nan
        else:
            r, p = pearsonr(xi, xj)
            corr.iloc[i, j] = corr.iloc[j, i] = r
            pvals.iloc[i, j] = pvals.iloc[j, i] = p

    return corr, pvals, has_variance


def star_annotation(p: float) -> str:
    """Return significance stars for a two-tailed p-value."""
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return ""


def format_cell(r: float, p: float) -> str:
    """Format a correlation cell as 'r' followed by significance stars."""
    if np.isnan(r) or np.isnan(p):
        return "—"
    stars = star_annotation(p)
    return f"{r:+.3f}{stars}"


def build_markdown_table(corr: pd.DataFrame, pvals: pd.DataFrame) -> str:
    """Build a 9x9 markdown correlation table with significance stars."""
    cols = corr.columns.tolist()
    labels = [LABELS[c] for c in cols]

    header = "| Indicator | " + " | ".join(labels) + " |"
    separator = "|" + "|".join(["---"] * (len(labels) + 1)) + "|"

    rows: List[str] = [header, separator]
    for c in cols:
        row_label = LABELS[c]
        cells = [format_cell(corr.loc[c, other], pvals.loc[c, other]) for other in cols]
        rows.append(f"| {row_label} | " + " | ".join(cells) + " |")

    return "\n".join(rows)


def key_correlations(corr: pd.DataFrame, pvals: pd.DataFrame) -> Dict[str, str]:
    """Return a few key correlations to sanity-check against 5.1 narrative."""

    def fmt(label: str, r: float) -> str:
        if np.isnan(r):
            return f"{label}: undefined (zero variance)"
        return f"{label}: {r:+.3f}"

    return {
        "green_power_volume vs carbon_reduction": fmt(
            "green_power_volume vs carbon_reduction",
            corr.loc["green_power_volume", "carbon_reduction"],
        ),
        "gdp vs green_power_volume": fmt(
            "gdp vs green_power_volume",
            corr.loc["gdp", "green_power_volume"],
        ),
        "gdp vs carbon_reduction": fmt(
            "gdp vs carbon_reduction",
            corr.loc["gdp", "carbon_reduction"],
        ),
        "total_policy_cost vs carbon_reduction": fmt(
            "total_policy_cost vs carbon_reduction",
            corr.loc["total_policy_cost", "carbon_reduction"],
        ),
        "total_policy_cost vs green_power_volume": fmt(
            "total_policy_cost vs green_power_volume",
            corr.loc["total_policy_cost", "green_power_volume"],
        ),
    }


def main() -> None:
    """Run the correlation analysis and write the markdown report."""
    print("Running S0 benchmark scenario (50 years, stable_seed(S0))...")
    result = load_s0_result(seed=None, years=50)

    print("Building yearly indicator DataFrame...")
    df = build_dataframe(result)

    print("Computing Pearson correlation matrix and p-values...")
    corr, pvals, has_variance = compute_correlation_and_pvalues(df)

    constant_cols = [c for c in INDICATORS if not has_variance[c]]
    if constant_cols:
        print("\nWarning: the following indicator(s) have zero variance in S0:")
        for c in constant_cols:
            print(f"  - {LABELS[c]} ({c}) = {df[c].iloc[0]:.6f}")
        print("Correlations involving these indicators are undefined and shown as '—'.")

    print("\nKey correlations (sanity check):")
    for desc, value in key_correlations(corr, pvals).items():
        print(f"  {value}")

    md_table = build_markdown_table(corr, pvals)
    report = (
        "# Correlation Matrix of Key Indicators (S0 Benchmark)\n\n"
        "This table reports Pearson correlation coefficients among the nine "
        "indicators discussed in Chapter 5.1, computed from the S0 benchmark "
        "scenario's 50-year simulated trajectories (n = 50 yearly observations). "
        "Significance stars are based on two-tailed p-values from "
        "`scipy.stats.pearsonr`:\n\n"
        "- \*\*\* p < 0.001\n"
        "- \*\* p < 0.01\n"
        "- \* p < 0.05\n\n"
        f"{md_table}\n\n"
        "**Note:** n = 50 yearly observations from the benchmark (S0) "
        "50-year simulated evolutionary trajectories. "
    )
    if constant_cols:
        report += (
            "The S0 benchmark has no active policy intervention, so "
            "`total_policy_cost` is identically zero and its Pearson correlations "
            "with other indicators are undefined (shown as '—'). "
            "As noted in the chapter text, statistical significance tests are not "
            "emphasized because the observations are simulated evolutionary "
            "trajectories rather than independent samples.\n"
        )
    else:
        report += (
            "As noted in the chapter text, statistical significance tests are not "
            "emphasized because the observations are simulated evolutionary "
            "trajectories rather than independent samples.\n"
        )

    output_dir = os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "correlation_table.md")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"\nCorrelation table written to: {output_path}")


if __name__ == "__main__":
    main()
