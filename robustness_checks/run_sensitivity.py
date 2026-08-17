"""Parameter-sensitivity robustness check for SGABM scenarios S0-S6.

Varies three calibrated parameters by +/-20% and records evaluation metrics
for every scenario. Outputs a CSV and a markdown table fragment, plus a
qualitative conclusion on whether the symmetric-coordination scenario S3
remains superior to the single-side scenarios S1 and S2.
"""
from __future__ import annotations

import copy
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

_BASE_PHI = base.GOV_PHI
_BASE_SLOPE = base.DEMAND_FUNCTION["slope"]
_BASE_LAMBDA_A = base.GOV_LAMBDA_A


def make_variants() -> List[Tuple[str, Dict[str, Any]]]:
    """Define the baseline plus six +/-20% parameter variants."""
    variants: List[Tuple[str, Dict[str, Any]]] = [("baseline", {})]

    # EWA depreciation rate
    variants.append(("GOV_PHI_-20%", {"GOV_PHI": _BASE_PHI * 0.8}))
    variants.append(("GOV_PHI_+20%", {"GOV_PHI": _BASE_PHI * 1.2}))

    # Consumer demand elasticity (inverse-demand slope)
    for label, factor in (
        ("DEMAND_SLOPE_-20%", 0.8),
        ("DEMAND_SLOPE_+20%", 1.2),
    ):
        demand = copy.deepcopy(base.DEMAND_FUNCTION)
        demand["slope"] = _BASE_SLOPE * factor
        variants.append((label, {"DEMAND_FUNCTION": demand}))

    # EWA logit response coefficient
    variants.append(("GOV_LAMBDA_A_-20%", {"GOV_LAMBDA_A": _BASE_LAMBDA_A * 0.8}))
    variants.append(("GOV_LAMBDA_A_+20%", {"GOV_LAMBDA_A": _BASE_LAMBDA_A * 1.2}))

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
    """Check, for each variant, whether S3 dominates S1 and S2 at year 50."""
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


def print_conclusions(conclusions: List[Dict[str, Any]]) -> bool:
    """Print the S3-robustness summary and return the overall pass flag."""
    print("\n=== Sensitivity robustness check: S3 vs S1/S2 (final-year values) ===")
    all_ok = True
    for c in conclusions:
        status = "PASS" if c["s3_superior"] else "FAIL"
        print(f"{c['variant']}: {status}")
        print(
            f"  last_green_power_volume: "
            f"S3={c['s3_gpv']:.4e}  S1={c['s1_gpv']:.4e}  S2={c['s2_gpv']:.4e}"
        )
        print(
            f"  last_carbon_reduction:   "
            f"S3={c['s3_cr']:.4e}  S1={c['s1_cr']:.4e}  S2={c['s2_cr']:.4e}"
        )
        if not c["s3_superior"]:
            all_ok = False

    if all_ok:
        print(
            "\nConclusion: S3 remains superior to S1/S2 in final-year "
            "green_power_volume and carbon_reduction across all parameter "
            "variants."
        )
    else:
        broken = [c["variant"] for c in conclusions if not c["s3_superior"]]
        print(
            "\nConclusion: S3 final-year superiority is NOT robust under all "
            f"listed variants; broken variants: {broken}."
        )
    return all_ok


def run_all_sensitivity_checks(
    years: int = 50,
    output_dir: str = "robustness_checks/output",
    seed: int = 42,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """Run the full sensitivity matrix and write outputs.

    Returns
    -------
    df : pandas.DataFrame
        One row per (variant, scenario) pair (49 rows total).
    conclusions : list[dict]
        Per-variant S3-superiority verdicts.
    """
    os.makedirs(output_dir, exist_ok=True)
    variants = make_variants()
    rows: List[Dict[str, Any]] = []

    # Follow the first-version policy trajectories (from 仿真输出数据.xlsx)
    # so that the sensitivity check evaluates the calibrated market dynamics
    # under the paper's original policy paths.
    restore = apply_xlsx_policy_trajectory()
    try:
        for variant_name, overrides in variants:
            print(f"[variant] {variant_name}")
            for sc in scenario_ids():
                # Deterministic scenario-specific seed. Using a stable hash
                # instead of Python's randomized ``hash()`` guarantees
                # reproducible results across process restarts.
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
                    }
                )
    finally:
        restore()

    df = pd.DataFrame(rows)

    csv_path = os.path.join(output_dir, "sensitivity_summary.csv")
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"[saved] {csv_path} ({len(df)} rows)")

    md_path = os.path.join(output_dir, "sensitivity_summary.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Parameter sensitivity summary\n\n")
        f.write(_df_to_markdown(df))
    print(f"[saved] {md_path}")

    conclusions = build_conclusions(df)
    print_conclusions(conclusions)
    return df, conclusions


def main() -> int:
    """CLI entry point."""
    _, conclusions = run_all_sensitivity_checks(years=50)
    return 0 if all(c["s3_superior"] for c in conclusions) else 1


if __name__ == "__main__":
    raise SystemExit(main())
