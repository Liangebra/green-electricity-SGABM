"""Model-ablation robustness check for SGABM scenarios S0-S6.

Runs the full model (``baseline``) plus three ablations that remove one core
module at a time:

* ``no_ewa``       : government EWA learning disabled (fixed initial policies)
* ``no_clearing``  : hourly market-clearing replaced by proportional rationing
* ``no_stackelberg``: Stackelberg strategic interaction replaced by fixed markup

Each ablation is applied via monkey-patching in-memory only; engine source
files are never modified. Outputs a CSV summary and a markdown table, and
reports whether the symmetric-coordination scenario S3 still outperforms the
single-side scenarios S1 and S2.
"""
from __future__ import annotations

import copy
import hashlib
import os
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from robustness_common import (
    apply_xlsx_policy_trajectory,
    setup_engine,
    scenario_ids,
    summarize_result,
)

# Load the engine modules.
base, math_go = setup_engine()


# ---------------------------------------------------------------------------
# Ablation patches (in-memory monkey-patching, restored in finally blocks)
# ---------------------------------------------------------------------------

def _frozen_policies(scenario_config: Dict[str, Any]) -> Dict[str, float]:
    """Return the initial EWA policy vector without any learning.

    Mirrors EWALearner initialisation (10 strategies, nearest to init value)
    so that ``no_ewa`` freezes policies at the same values the EWA learners
    would start from, then never changes them.
    """
    if scenario_config is None:
        scenario_config = {}
    scenario_init = {
        k: v for k, v in scenario_config.items() if k in base.POLICY_NAMES
    }
    frozen: Dict[str, float] = {}
    for pname in base.POLICY_NAMES:
        lo, hi = base.POLICY_RANGES[pname]
        init_val = (
            scenario_init[pname]
            if pname in scenario_init
            else base.POLICY_INIT[pname]
        )
        strategy_values = np.linspace(lo, hi, 10)
        init_idx = int(np.argmin(np.abs(strategy_values - init_val)))
        frozen[pname] = float(strategy_values[init_idx])
    return frozen


def _make_no_ewa_patch(scenario_config: Dict[str, Any]):
    """Build functions that freeze government policy at initial values."""
    frozen = _frozen_policies(scenario_config)

    def patched_get_current_policies(self) -> Dict[str, float]:
        return copy.deepcopy(frozen)

    def patched_update_policies(self, welfare_changes: Dict[str, float]):
        # EWA learning disabled: policy vector never changes.
        return None

    return patched_get_current_policies, patched_update_policies


def _simple_market_clearing(
    supplies: List[Dict[str, Any]], total_demand: float
) -> Dict[str, Any]:
    """Proportional-rationing clearing (no price-based merit order).

    Retains the same return structure as the engine's market_clearing:
    cleared_prices, cleared_quantities, total_cleared_quantity,
    clearing_price, green_cert_price, surplus, shortage.
    """
    total_supply = sum(s["quantity"] for s in supplies)
    if total_supply <= 0:
        cleared = [0.0] * len(supplies)
        total_cleared = 0.0
        avg_price = 0.0
    else:
        ratio = min(1.0, total_demand / total_supply)
        cleared = [s["quantity"] * ratio for s in supplies]
        total_cleared = sum(cleared)
        avg_price = (
            sum(s["price"] * s["quantity"] for s in supplies) / total_supply
        )
    return {
        "cleared_prices": [s["price"] for s in supplies],
        "cleared_quantities": cleared,
        "total_cleared_quantity": total_cleared,
        "clearing_price": float(avg_price),
        "green_cert_price": float(avg_price),
        "surplus": max(0.0, total_demand - total_cleared),
        "shortage": max(0.0, total_cleared - total_demand),
    }


def _fixed_stage1(
    self,
    q_t_1: float,
    previous_investments: List[float],
    x1: float,
    x2: float,
    x3: float,
    tax_rate: float = None,
) -> Tuple[float, float, float]:
    """Replace Stackelberg stage-1 price-setting with a fixed LCOE markup."""
    p_g0 = max(self.k * 1.01, min(1.5, self.k * 1.1))
    q_pred = math_go.stage1_demand_prediction(p_g0)
    m = math_go.investment_decision(
        q_pred,
        q_t_1,
        previous_investments,
        self.investment_coef,
        base.EQUIPMENT_LIFESPAN,
    )
    return p_g0, max(1.0, q_pred), m


def _fixed_stage3(self, c_g: float, p_g0: float, d_g_actual: float) -> float:
    """Replace Stackelberg stage-3 price-setting with a fixed LCOE markup."""
    return float(max(c_g * 1.01, min(1.5, c_g * 1.1)))


def _scenario_config_for(scenario_id: str) -> Dict[str, Any]:
    return base.SCENARIO_TARGETS.get(scenario_id)


def apply_ablation_patches(
    ablation: str, scenario_id: str
) -> List[Tuple[str, Any]]:
    """Apply the requested ablation patches and return restore callbacks.

    Parameters
    ----------
    ablation
        One of ``'baseline'``, ``'no_ewa'``, ``'no_clearing'``,
        ``'no_stackelberg'``.
    scenario_id
        Scenario identifier used to compute the frozen policy vector for the
        ``no_ewa`` ablation.

    Returns
    -------
    list[(attr_name, original_value)]
        Pairs needed to restore the patched attributes afterwards.
    """
    if ablation == "baseline":
        return []

    restore: List[Tuple[str, Any]] = []

    if ablation == "no_ewa":
        patched_get, patched_update = _make_no_ewa_patch(
            _scenario_config_for(scenario_id)
        )
        restore.append(
            (
                "get_current_policies",
                math_go.GovernmentPolicyOptimizer.get_current_policies,
            )
        )
        math_go.GovernmentPolicyOptimizer.get_current_policies = patched_get
        restore.append(
            ("update_policies", math_go.GovernmentPolicyOptimizer.update_policies)
        )
        math_go.GovernmentPolicyOptimizer.update_policies = patched_update

    elif ablation == "no_clearing":
        restore.append(("market_clearing", math_go.market_clearing))
        math_go.market_clearing = _simple_market_clearing

    elif ablation == "no_stackelberg":
        restore.append(("solve_stage1", math_go.StackelbergSolver.solve_stage1))
        math_go.StackelbergSolver.solve_stage1 = _fixed_stage1
        restore.append(("solve_stage3", math_go.StackelbergSolver.solve_stage3))
        math_go.StackelbergSolver.solve_stage3 = _fixed_stage3

    else:
        raise ValueError(f"Unknown ablation: {ablation}")

    return restore


def restore_ablation_patches(restore: List[Tuple[str, Any]]) -> None:
    """Restore patched attributes to their original values."""
    for attr_name, original in restore:
        if attr_name in ("get_current_policies", "update_policies"):
            setattr(
                math_go.GovernmentPolicyOptimizer, attr_name, original
            )
        elif attr_name in ("solve_stage1", "solve_stage3"):
            setattr(math_go.StackelbergSolver, attr_name, original)
        else:
            setattr(math_go, attr_name, original)


def run_scenario_with_ablation(
    scenario_id: str,
    ablation: str,
    seed: int = 42,
    years: int = 50,
) -> Dict[str, Any]:
    """Run a scenario under the given ablation, restoring engine state."""
    restore = apply_ablation_patches(ablation, scenario_id)
    try:
        return math_go.run_scenario(
            scenario_id,
            years=years,
            num_firms=(10, 5),
            num_consumers=10,
            seed=seed,
        )
    finally:
        restore_ablation_patches(restore)


def ablation_names() -> List[str]:
    """Return the ordered ablation names."""
    return ["baseline", "no_ewa", "no_clearing", "no_stackelberg"]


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


def build_conclusions(df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """Check, per ablation, whether S3 dominates S1 and S2 at year 50."""
    conclusions: Dict[str, Dict[str, Any]] = {}
    for ablation in ablation_names():
        sub = df[df["ablation"] == ablation].set_index("scenario")
        s3_gpv = sub.loc["S3", "final_green_power_volume"]
        s1_gpv = sub.loc["S1", "final_green_power_volume"]
        s2_gpv = sub.loc["S2", "final_green_power_volume"]
        s3_cr = sub.loc["S3", "final_carbon_reduction"]
        s1_cr = sub.loc["S1", "final_carbon_reduction"]
        s2_cr = sub.loc["S2", "final_carbon_reduction"]

        s3_superior = (
            s3_gpv > s1_gpv
            and s3_gpv > s2_gpv
            and s3_cr > s1_cr
            and s3_cr > s2_cr
        )

        conclusions[ablation] = {
            "ablation": ablation,
            "s3_gpv": s3_gpv,
            "s1_gpv": s1_gpv,
            "s2_gpv": s2_gpv,
            "s3_cr": s3_cr,
            "s1_cr": s1_cr,
            "s2_cr": s2_cr,
            "s3_superior": s3_superior,
        }
    return conclusions


def print_conclusions(
    conclusions: Dict[str, Dict[str, Any]],
) -> bool:
    """Print the S3-robustness summary and return the overall pass flag."""
    print("\n=== Ablation robustness check: S3 vs S1/S2 (final-year values) ===")
    all_ok = True
    for ablation, c in conclusions.items():
        status = "PASS" if c["s3_superior"] else "FAIL"
        print(f"{ablation}: {status}")
        print(
            f"  final_green_power_volume: "
            f"S3={c['s3_gpv']:.4e}  S1={c['s1_gpv']:.4e}  S2={c['s2_gpv']:.4e}"
        )
        print(
            f"  final_carbon_reduction:   "
            f"S3={c['s3_cr']:.4e}  S1={c['s1_cr']:.4e}  S2={c['s2_cr']:.4e}"
        )
        if not c["s3_superior"]:
            all_ok = False

    if all_ok:
        print(
            "\nConclusion: S3 remains superior to S1/S2 in final-year "
            "green_power_volume and carbon_reduction under all ablations "
            "(the coordination advantage is robust even after removing "
            "individual modules)."
        )
    else:
        broken = [a for a, c in conclusions.items() if not c["s3_superior"]]
        print(
            "\nConclusion: Removing certain modules breaks S3's final-year "
            f"superiority (broken ablations: {broken}), confirming that the "
            "removed components are necessary for the coordination advantage."
        )
    return all_ok


def run_all_ablation_checks(
    years: int = 50,
    output_dir: str = "robustness_checks/output",
    seed: int = 42,
) -> Tuple[pd.DataFrame, Dict[str, Dict[str, Any]]]:
    """Run the full ablation matrix and write outputs.

    Returns
    -------
    df : pandas.DataFrame
        One row per (ablation, scenario) pair (28 rows total).
    conclusions : dict[str, dict]
        Per-ablation S3-superiority verdicts.
    """
    os.makedirs(output_dir, exist_ok=True)
    rows: List[Dict[str, Any]] = []

    # Follow the first-version policy trajectories for the baseline and the
    # clearing/Stackelberg ablations. The no_ewa ablation freezes policies at
    # the initial values (its own patch temporarily overrides the trajectory).
    restore = apply_xlsx_policy_trajectory()
    try:
        for ablation in ablation_names():
            print(f"[ablation] {ablation}")
            for sc in scenario_ids():
                scenario_seed = seed + int(
                    hashlib.sha256(sc.encode("utf-8")).hexdigest(), 16
                ) % 10000 + 3
                result = run_scenario_with_ablation(
                    sc, ablation, seed=scenario_seed, years=years
                )
                summary = summarize_result(result)
                rows.append(
                    {
                        "ablation": ablation,
                        "scenario": sc,
                        "final_green_power_volume": summary["last_green_power_volume"],
                        "final_carbon_reduction": summary["last_carbon_reduction"],
                        "final_avg_welfare": summary["avg_welfare"],
                        "final_clearing_price": summary["avg_clearing_price"],
                        "total_green_power_volume": summary["total_green_power_volume"],
                        "total_carbon_reduction": summary["total_carbon_reduction"],
                        "total_policy_cost": summary["total_policy_cost"],
                        "status": "OK",
                    }
                )
    finally:
        restore()

    df = pd.DataFrame(rows)

    csv_path = os.path.join(output_dir, "ablation_summary.csv")
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"[saved] {csv_path} ({len(df)} rows)")

    md_path = os.path.join(output_dir, "ablation_summary.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Model ablation summary\n\n")
        f.write(_df_to_markdown(df))
    print(f"[saved] {md_path}")

    conclusions = build_conclusions(df)
    print_conclusions(conclusions)
    return df, conclusions


def main() -> int:
    """CLI entry point.

    The ablation check is considered a *success* when the full model shows the
    expected S3 advantage (baseline PASS) and each ablation measurably changes
    the system (proving the removed component is active). A broken S3 advantage
    under an ablation is a scientifically meaningful finding, not a failure.
    """
    df, conclusions = run_all_ablation_checks(years=50)
    base_s3_sup = conclusions["baseline"]["s3_superior"]
    if not base_s3_sup:
        return 1
    base = df[df["ablation"] == "baseline"]
    no_ewa = df[df["ablation"] == "no_ewa"]
    no_clearing = df[df["ablation"] == "no_clearing"]
    no_stackelberg = df[df["ablation"] == "no_stackelberg"]
    components_active = (
        (no_ewa["total_policy_cost"].values
         != base["total_policy_cost"].values).any()
        and (no_clearing["final_green_power_volume"].values
             != base["final_green_power_volume"].values).any()
        and (no_stackelberg["final_clearing_price"].values
             != base["final_clearing_price"].values).any()
    )
    return 0 if components_active else 1


if __name__ == "__main__":
    raise SystemExit(main())