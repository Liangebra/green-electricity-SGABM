# Green Electricity Market SG-ABM

Spatial-agent-based simulation engine (SG-ABM) for green electricity market policy coordination, with three robustness checks, correlation analysis, and a rewritten Chapter 5.

## Repository Structure

```
├── SGABM-MarketDynamics-Engine-main/    # Simulation engine
│   └── core/                            # base.py (parameters), fun.py (formulas), math_go.py (core logic)
├── robustness_checks/                   # Robustness scripts + plot redraw scripts + outputs
│   ├── run_sensitivity.py               # Robustness check 1: parameter sensitivity (±20%)
│   ├── run_ablation.py                  # Robustness check 2: model ablation
│   ├── run_preferences.py               # Robustness check 3: government preference heterogeneity
│   ├── run_correlation.py               # Pearson correlation analysis (with significance)
│   ├── prepare_plot_data.py             # Generates figure/policy/chord data from the engine
│   ├── robustness_common.py             # Shared helpers (engine setup, xlsx policy trajectory)
│   ├── output/                          # All CSV/MD results
│   └── redraw_plots/                    # English + Chinese redraw scripts for the 4 figures
├── 画图数据/                             # Reference plotting data (first-version source)
├── 英文图/  英文图片/  中文图/            # English / Chinese figures
├── 论文图片_中英文.zip                    # Chinese + English versions of the 4 figures
├── 第五章_robustness_rewrite.md         # Rewritten Chapter 5 (markdown source)
├── 第五章_robustness_rewrite.docx       # Rewritten Chapter 5 (Word output)
├── 5.docx                               # Original Chapter 5 (baseline)
└── 仿真输出数据.xlsx                      # Reference simulation output (first version)
```

## Reproduction

Requirements: Python 3.10+ (numpy, pandas, scipy, openpyxl), R 4.5+ (ggplot2, dplyr, tidyr, readr, circlize), pandoc.

### 1. Run the engine

```python
import sys
base_dir = r'SGABM-MarketDynamics-Engine-main'
sys.path.insert(0, base_dir); sys.path.insert(0, base_dir + r'\core')
from core import base, math_go

# Run scenario S3 (50 years, 15 green firms, 10 consumers)
result = math_go.run_scenario('S3', years=50, num_firms=(10, 5), num_consumers=10, seed=42)
```

### 2. Robustness checks

```bash
cd robustness_checks
python run_sensitivity.py    # parameter sensitivity (±20% on GOV_PHI, demand elasticity, GOV_LAMBDA_A)
python run_ablation.py       # remove EWA / market clearing / Stackelberg
python run_preferences.py    # env-first / econ-first / strict-fiscal government weights
python run_correlation.py    # 9-indicator Pearson correlation matrix with significance
```

All scripts inject the reference policy trajectories from `output/xlsx_targets.json`
via `robustness_common.apply_xlsx_policy_trajectory()`, so the policy evolution
matches the first-version data while market outcomes are simulated by the engine.

### 3. Figures

```bash
python prepare_plot_data.py               # regenerate figure_data/policy_data/chord_flows
Rscript redraw_plots/redraw_trends_3x3.R         # Fig 5-2 (English)
Rscript redraw_plots/redraw_trends_3x3_zh.R      # Fig 5-2 (Chinese)
python redraw_plots/redraw_origami.py            # Fig 5-3 (English)
python redraw_plots/redraw_origami_zh.py         # Fig 5-3 (Chinese)
Rscript redraw_plots/redraw_policy_tools.R       # Fig 5-6 (English)
Rscript redraw_plots/redraw_policy_tools_zh.R    # Fig 5-6 (Chinese)
Rscript redraw_plots/redraw_chord.R              # Fig 5-5 (English)
Rscript redraw_plots/redraw_chord_zh.R           # Fig 5-5 (Chinese)
```

### 4. Chapter 5 document

```bash
pandoc 第五章_robustness_rewrite.md -o 第五章_robustness_rewrite.docx --reference-doc=5.docx
```

## Key Engine Parameters (`SGABM-MarketDynamics-Engine-main/core/base.py`)

- `DEMAND_FUNCTION.intercept = 19.0` — calibrated so the market clearing price converges near 0.5 RMB/kWh
- `DEMAND_PREDICTION_INTERCEPT = 13.5`, `DEMAND_PREDICTION_SLOPE = 2.23` — investment forecasting
- `SUPPLY_GROWTH_RATE = 0.15` — gradual supply-side capacity accumulation
- `POLICY_RANDOM_NOISE = 0.03` — ±3% stochastic perturbation on policy trajectories (seed-dependent)
- `TRIGGER_X3_THRESHOLD = 0.45`, `TRIGGER_X4_THRESHOLD = 0.24` — over-purchase trigger thresholds
- `BUYER_PREMIUM = 0.25`, `SYNERGY_MULTI = 0.30` — consumer green premium & synergy multiplier
- `ANCHOR_WEIGHT = 4.0e12` — policy anchoring weight to scenario targets
- `GOV_LAMBDA_A = 1.0`, `GOV_PHI = 0.27`, `GOV_DELTA = 0.07`, `GOV_KAPPA = 0.49` — EWA learning

Scenario seeds: `stable_seed(sc) = 42 + sha256(sc) % 10000 + 3` (SEED_OFFSET = 3).

## Key Results

Under the benchmark configuration, the Symmetric Synergy scenario (S3) outperforms all
others: highest final-year green power volume (206.7 million), carbon reduction and green
penetration (60.4%), while the baseline S0 is weakest. This ranking is robust across all
parameter sensitivity variants, all model ablations, and all government preference regimes.
