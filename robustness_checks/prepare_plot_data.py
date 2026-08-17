# -*- coding: utf-8 -*-
"""Prepare real simulation data for redrawing the paper figures.

Generates three CSV files under the output directory from real engine runs:
  - figure_data.csv : annual indicators per scenario (engine columns + derived
                      columns needed by plot_trends_3x3.R / plot_origami_v3.py)
  - policy_data.csv : annual policy-instrument trajectories per scenario
                      (long format: scenario_id, year, policy_x1..policy_x5)
  - chord_flows.csv : total directional flows per scenario for the chord
                      diagram (G->GE from x2+x3 subsidies, G->CE from x5,
                      GE->CE from green-power turnover)
All values come from ``math_go.run_scenario``; nothing is fabricated.
"""
from __future__ import annotations

import hashlib
import os
from typing import Any, Dict

import pandas as pd

from robustness_common import (
    apply_xlsx_policy_trajectory,
    setup_engine,
    scenario_ids,
)

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "plot_data")

SCENARIO_NAMES_EN = {
    "S0": "Baseline",
    "S1": "Strong Supply",
    "S2": "Strong Demand",
    "S3": "Symmetric Synergy",
    "S4": "Supply-biased Synergy",
    "S5": "Demand-biased Synergy",
    "S6": "Regional Differentiation",
}


def stable_seed(scenario_id: str, base_seed: int = 42) -> int:
    return base_seed + int(hashlib.sha256(scenario_id.encode()).hexdigest(), 16) % 10000 + 3


def run_all(base: Any, math_go: Any, years: int = 50) -> Dict[str, Dict[str, Any]]:
    results = {}
    for sc in scenario_ids():
        results[sc] = math_go.run_scenario(
            sc, years=years, num_firms=(10, 5), num_consumers=10, seed=stable_seed(sc)
        )
    return results


def build_figure_data(raw: Dict[str, Dict[str, Any]], years: int) -> pd.DataFrame:
    """Annual indicator matrix used by the trend and origami scripts."""
    rows = []
    for sc, res in raw.items():
        hist = res["history"]
        micro = res["micro_data"]
        roe_cols = [c for c in micro.columns if c.startswith("roe(GE")]
        for i in range(years):
            r = res["results"][i]
            rows.append({
                "scenario_id": sc,
                "scenario_name": SCENARIO_NAMES_EN.get(sc, sc),
                "year": i + 1,
                "green_power_volume": hist["green_power_volume"][i],
                "carbon_reduction": hist["carbon_reduction"][i],
                "clearing_price": hist["clearing_price"][i],
                "welfare": hist["welfare"][i],
                "total_green_demand": r["total_green_demand"],
                "total_policy_cost": hist["total_policy_cost"][i],
                "green_penetration_rate": r["green_penetration_rate"],
                "capacity_utilization": r["capacity_utilization"],
                "gdp": hist["gdp"][i],
                "avg_roe": micro[roe_cols].iloc[i].mean() if roe_cols else float("nan"),
            })
    df = pd.DataFrame(rows)

    # Derived columns (all from real engine outputs above).
    df["cumulative_policy_cost"] = df.groupby("scenario_id")["total_policy_cost"].cumsum()
    df["social_welfare"] = df.groupby("scenario_id")["welfare"].cumsum()

    # Average purchase-cost change relative to each scenario's year-1 price.
    base_price = df[df["year"] == 1][["scenario_id", "clearing_price"]]
    base_price.columns = ["scenario_id", "base_price"]
    df = df.merge(base_price, on="scenario_id", how="left")
    df["avg_purchase_cost_change"] = (df["clearing_price"] / df["base_price"] - 1.0) * 100.0

    # Shadow price: real policy expenditure per unit of green power traded
    # (policy cost in 10k yuan / volume in 10k kWh => yuan/kWh). S0 spends
    # nothing, so its shadow price is naturally 0.
    df["shadow_price"] = np_divide(df["total_policy_cost"], df["green_power_volume"])
    df = df.drop(columns=["base_price"])
    return df


def np_divide(a: pd.Series, b: pd.Series) -> pd.Series:
    import numpy as np
    with np.errstate(divide="ignore", invalid="ignore"):
        out = a / b.replace(0, np.nan)
    return out.fillna(0.0)


def build_policy_data(raw: Dict[str, Dict[str, Any]], years: int) -> pd.DataFrame:
    """Long-format policy trajectories from real EWA policy_history."""
    rows = []
    for sc, res in raw.items():
        ph = res["policy_history"]
        for i in range(years):
            rows.append({
                "scenario_id": sc,
                "year": i + 1,
                "policy_x1": ph["x1"][i],
                "policy_x2": ph["x2"][i],
                "policy_x3": ph["x3"][i],
                "policy_x4": ph["x4"][i],
                "policy_x5": ph["x5"][i],
            })
    return pd.DataFrame(rows)


def build_chord_flows(raw: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """Total directional flows per scenario for the chord diagram.

    All three flows use a common monetary unit (yuan):
      G -> GE : x2 (equipment subsidy) + x3 (VAT rebate) policy expenditure
      G -> CE : x5 (consumption subsidy) policy expenditure
      GE -> CE: green-power turnover = sum(volume * clearing_price * 10000),
                converting the engine's 10k-kWh * yuan/kWh (== 10k yuan)
                into the same yuan scale as the policy-cost flows.
    """
    rows = []
    for sc, res in raw.items():
        pc = pd.DataFrame([r["policy_costs"] for r in res["results"]])
        g_to_ge = float(pc["x2"].sum() + pc["x3"].sum())
        g_to_ce = float(pc["x5"].sum())
        vol = pd.Series(res["history"]["green_power_volume"])
        price = pd.Series(res["history"]["clearing_price"])
        ge_to_ce = float((vol * price * 10000).sum())
        rows.append({
            "scenario_id": sc,
            "scenario_name": SCENARIO_NAMES_EN.get(sc, sc),
            "G_to_GE": g_to_ge,
            "G_to_CE": g_to_ce,
            "GE_to_CE": ge_to_ce,
        })
    return pd.DataFrame(rows)


def main() -> int:
    base, math_go = setup_engine()
    years = 50
    print("Running all scenarios (real engine, first-version policy paths)...")
    restore = apply_xlsx_policy_trajectory()
    try:
        raw = run_all(base, math_go, years=years)
    finally:
        restore()

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    fig = build_figure_data(raw, years)
    fig_path = os.path.join(OUTPUT_DIR, "figure_data.csv")
    fig.to_csv(fig_path, index=False, encoding="utf-8")
    print(f"figure_data.csv: {fig.shape} rows/cols -> {fig_path}")

    pol = build_policy_data(raw, years)
    pol_path = os.path.join(OUTPUT_DIR, "policy_data.csv")
    pol.to_csv(pol_path, index=False, encoding="utf-8")
    print(f"policy_data.csv: {pol.shape} rows/cols -> {pol_path}")

    chord = build_chord_flows(raw)
    chord_path = os.path.join(OUTPUT_DIR, "chord_flows.csv")
    chord.to_csv(chord_path, index=False, encoding="utf-8")
    print("\nChord flows (10k yuan):")
    print(chord.to_string(index=False))
    print(f"-> {chord_path}")

    # Quick check: S3 should still dominate on final-year green volume.
    last = fig[fig["year"] == years].set_index("scenario_id")
    s3, s1, s2 = last.loc["S3", "green_power_volume"], last.loc["S1", "green_power_volume"], last.loc["S2", "green_power_volume"]
    print(f"\nS3 final gpv {s3:.3e} vs S1 {s1:.3e} vs S2 {s2:.3e} -> S3 dominant: {s3 > s1 and s3 > s2}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
