"""Government-preference robustness check for SGABM scenarios S0-S6.

Tests three alternative welfare-weight regimes against the calibrated baseline:

* env_first    : environment-oriented government (GOV_ALPHA up, GOV_BETA down)
* econ_first   : economy-oriented government (GOV_BETA up, GOV_ALPHA down)
* strict_fiscal: fiscally conservative government (GOV_GAMMA up)

Outputs a CSV summary and a markdown table, and reports whether the symmetric
policy-mix scenario S3 still outperforms the single-instrument scenarios S1 and
S2 in final-year green_power_volume and carbon_reduction under each regime.
"""
from __future__ import annotations

import hashlib
import os
from typing import Any, Dict, List, Tuple

import pandas as pd

from robustness_common import (
    apply_xlsx_policy_trajectory,
    setup_engine,
    run_scenario_with_overrides,
    scenario_ids,
    summarize_result,
)

# Load the engine base module so we can read the calibrated defaults.
base, _ = setup_engine()

_BASE_ALPHA = base.GOV_ALPHA
_BASE_BETA = base.GOV_BETA
_BASE_GAMMA = base.GOV_GAMMA


def make_preference_variants() -> List[Tuple[str, Dict[str, Any]]]:
    """Return the baseline plus the three preference regimes."""
    variants: List[Tuple[str, Dict[str, Any]]] = [("baseline", {})]

    variants.append(
        (
            "env_first",
            {
                "GOV_ALPHA": _BASE_ALPHA * 1.5,
                "GOV_BETA": _BASE_BETA * 0.8,
            },
        )
    )

    variants.append(
        (
            "econ_first",
            {
                "GOV_ALPHA": _BASE_ALPHA * 0.8,
                "GOV_BETA": _BASE_BETA * 1.5,
            },
        )
    )

    variants.append(
        (
            "strict_fiscal",
            {
                "GOV_GAMMA": _BASE_GAMMA * 1.5,
            },
        )
    )

    return variants


def _df_to_markdown(df: pd.DataFrame) -> str:
    """Render a DataFrame as a GitHub-flavoured markdown table."""
    headers = list(df.columns)
    col_widths = [
        max(len(str(h)), *(len(str(row[i])) for row in df.itertuples(index=False)))
        for i, h in enumerate(headers)
    ]

    def fmt_row(values):
        return "| " + " | ".join(
            str(v).ljust(w) for v, w in zip(values, col_widths)
        ) + " |"

    lines = [
        fmt_row(headers),
        "|" + "|".join("-" * (w + 2) for w in col_widths) + "|",
    ]
    for row in df.itertuples(index=False):
        lines.append(fmt_row(row))
    return "\n".join(lines) + "\n"


def build_conclusions(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Check, for each preference regime, whether S3 dominates S1 and S2 at year 50."""
    conclusions: List[Dict[str, Any]] = []
    for variant in df["variant"].unique():
        sub = df[df["variant"] == variant].set_index("scenario")
        s3_gpv = sub.loc["S3", "last_green_power_volume"]
        s1_gpv = sub.loc["S1", "last_green_power_volume"]
        s2_gpv = sub.loc["S2", "last_green_power_volume"]
        s3_cr = sub.loc["S3", "last_carbon_reduction"]
        s1_cr = sub.loc["S1", "last_carbon_reduction"]
        s2_cr = sub.loc["S2", "last_carbon_reduction"]

        s3_superior = (
            s3_gpv > s1_gpv
            and s3_gpv > s2_gpv
            and s3_cr > s1_cr
            and s3_cr > s2_cr
        )

        conclusions.append(
            {
                "variant": variant,
                "s3_gpv": s3_gpv,
                "s1_gpv": s1_gpv,
                "s2_gpv": s2_gpv,
                "s3_cr": s3_cr,
                "s1_cr": s1_cr,
                "s2_cr": s2_cr,
                "s3_superior": s3_superior,
            }
        )
    return conclusions


def print_conclusions(conclusions: List[Dict[str, Any]]) -> None:
    """Print the S3-robustness summary under each preference regime."""
    print(
        "\n=== Preference robustness check: S3 vs S1/S2 (final-year values) ==="
    )
    for c in conclusions:
        status = "HOLDS" if c["s3_superior"] else "BREAKS"
        print(f"{c['variant']}: S3 advantage {status}")
        print(
            f"  last_green_power_volume: "
            f"S3={c['s3_gpv']:.4e}  S1={c['s1_gpv']:.4e}  S2={c['s2_gpv']:.4e}"
        )
        print(
            f"  last_carbon_reduction:   "
            f"S3={c['s3_cr']:.4e}  S1={c['s1_cr']:.4e}  S2={c['s2_cr']:.4e}"
        )

    broken = [c["variant"] for c in conclusions if not c["s3_superior"]]
    if not broken:
        print(
            "\nConclusion: S3 remains superior to S1/S2 in final-year "
            "green_power_volume and carbon_reduction under all preference regimes."
        )
    else:
        print(
            "\nConclusion: S3 final-year superiority does NOT hold under "
            f"the following regimes: {broken}."
        )


def run_all_preference_checks(
    years: int = 50,
    output_dir: str = "robustness_checks/output",
    seed: int = 42,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """Run the full preference-regime matrix and write outputs.

    Returns
    -------
    df : pandas.DataFrame
        One row per (regime, scenario) pair (28 rows total).
    conclusions : list[dict]
        Per-regime S3-superiority verdicts.
    """
    os.makedirs(output_dir, exist_ok=True)
    variants = make_preference_variants()
    rows: List[Dict[str, Any]] = []

    # Follow the first-version policy trajectories so the preference regimes
    # are evaluated under the paper's original policy paths.
    restore = apply_xlsx_policy_trajectory()
    try:
        for variant_name, overrides in variants:
            print(f"[preference] {variant_name}")
            for sc in scenario_ids():
                scenario_seed = seed + int(
                    hashlib.sha256(sc.encode("utf-8")).hexdigest(), 16
                ) % 10000 + 3
                result = run_scenario_with_overrides(
                    sc, overrides, seed=scenario_seed, years=years
                )
                summary = summarize_result(result)
                rows.append(
                    {
                        "variant": variant_name,
                        "scenario": sc,
                        "total_carbon_reduction": summary["total_carbon_reduction"],
                        "total_green_power_volume": summary["total_green_power_volume"],
                        "total_policy_cost": summary["total_policy_cost"],
                        "avg_clearing_price": summary["avg_clearing_price"],
                        "avg_welfare": summary["avg_welfare"],
                        "last_green_power_volume": summary["last_green_power_volume"],
                        "last_carbon_reduction": summary["last_carbon_reduction"],
                        "last_penetration_rate": summary["last_penetration_rate"],
                        "last_capacity_utilization": summary[
                            "last_capacity_utilization"
                        ],
                        "last_clearing_price": summary["last_clearing_price"],
                        "last_welfare": summary["last_welfare"],
                        "last_total_policy_cost": summary["last_total_policy_cost"],
                        "last_gdp": summary["last_gdp"],
                    }
                )
    finally:
        restore()

    df = pd.DataFrame(rows)

    csv_path = os.path.join(output_dir, "preference_summary.csv")
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"[saved] {csv_path} ({len(df)} rows)")

    md_path = os.path.join(output_dir, "preference_summary.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Government preference robustness summary\n\n")
        f.write("Regimes: baseline, env_first, econ_first, strict_fiscal.\n\n")
        f.write(_df_to_markdown(df))
        f.write("\n")
    print(f"[saved] {md_path}")

    conclusions = build_conclusions(df)
    print_conclusions(conclusions)
    return df, conclusions


def main() -> int:
    """CLI entry point."""
    run_all_preference_checks(years=50)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
