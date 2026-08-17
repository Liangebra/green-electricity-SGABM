# redraw_origami_zh.py
# Redraw origami-style comparison chart (6 indicators) from first-version plotting data.
# Chinese version. Format preserved from template.

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from pathlib import Path
import warnings

warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Noto Sans SC']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 22

DATA_FILE = Path(r"C:\Users\12258\Desktop\绿电SGABM\英文第一次重构\画图数据\figure_data.csv")
OUT_FILE = Path(r"C:\Users\12258\Desktop\绿电SGABM\英文第一次重构\中文图\折纸风格对比图.png")


def load_data():
    if not DATA_FILE.exists():
        print(f"Data file missing: {DATA_FILE}")
        return None

    df = pd.read_csv(DATA_FILE)
    print(f"Loaded: {len(df)} rows, {len(df.columns)} cols")

    summary_data = []

    for scenario_id in df['scenario_id'].unique():
        scenario_df = df[df['scenario_id'] == scenario_id]

        def sum_positive(series):
            return series[series > 0].sum()

        total_green = sum_positive(scenario_df['green_power_volume'])
        total_carbon = sum_positive(scenario_df['carbon_reduction'])
        total_cost = sum_positive(scenario_df['total_policy_cost'])
        total_welfare = sum_positive(scenario_df['social_welfare'])
        avg_util = scenario_df['capacity_utilization'].mean()
        avg_penetration = scenario_df['green_penetration_rate'].mean()
        avg_purchase = scenario_df['avg_purchase_cost_change'].mean()

        # Cost efficiency: sqrt of (unit carbon cost^2 + unit green cost^2)
        if scenario_id == 'S0':
            cost_efficiency = 0  # S0 spends nothing -> best cost efficiency
        elif total_carbon > 0 and total_green > 0:
            cost_per_carbon = total_cost / total_carbon
            cost_per_green = total_cost / total_green
            cost_efficiency = np.sqrt(cost_per_carbon**2 + cost_per_green**2)
        else:
            cost_efficiency = 0

        summary_data.append({
            'scenario_id': scenario_id,
            'scenario_name': scenario_df['scenario_name'].iloc[0],
            'total_carbon_reduction': total_carbon,
            'total_green_power': total_green,
            'total_policy_cost': total_cost,
            'total_welfare': total_welfare,
            'avg_capacity_util': avg_util,
            'avg_penetration_rate': avg_penetration,
            'avg_purchase_cost_change': avg_purchase,
            'cost_efficiency': cost_efficiency
        })

    summary_df = pd.DataFrame(summary_data)
    print(f"Scenario summary: {len(summary_df)} scenarios")
    return summary_df


def plot_origami_line_chart(summary_df, output_path):
    custom_colors = [
        '#f57c6e', '#f2b56c', '#fbe79e', '#84c3b7',
        '#88d7da', '#71b8ed', '#b8aeea', '#f2a8da'
    ]

    indicators = {
        '碳减排': 'total_carbon_reduction',
        '产能\n利用': 'avg_capacity_util',
        '成本\n效率': 'cost_efficiency',
        '社会\n福利': 'total_welfare',
        '购电\n成本': 'avg_purchase_cost_change',
        '绿电\n渗透': 'avg_penetration_rate'
    }

    categories = list(indicators.keys())
    N = len(categories)
    x_positions = np.arange(N)

    fig, ax = plt.subplots(figsize=(20, 10))

    all_values = []
    labels = []

    for idx, row in summary_df.iterrows():
        values = []
        for indicator_key in indicators.values():
            if indicator_key in row.index and pd.notna(row[indicator_key]):
                value = row[indicator_key]
            else:
                value = 0

            max_val = summary_df[indicator_key].max()
            min_val = summary_df[indicator_key].min()

            if max_val > min_val:
                if indicator_key in ['cost_efficiency', 'avg_purchase_cost_change']:
                    normalized = 1 - (value - min_val) / (max_val - min_val)
                else:
                    normalized = (value - min_val) / (max_val - min_val)
            else:
                normalized = 0.5

            normalized = max(0, min(1, normalized))
            values.append(normalized)

        all_values.append(values)
        labels.append(row['scenario_id'])

    for idx, values in enumerate(all_values):
        scenario_color = custom_colors[idx % len(custom_colors)]

        for i in range(N - 1):
            x_seg = [x_positions[i], x_positions[i], x_positions[i+1], x_positions[i+1]]
            y_seg = [0, values[i], values[i+1], 0]

            poly = Polygon(np.column_stack([x_seg, y_seg]),
                           facecolor=scenario_color,
                           edgecolor='white',
                           linewidth=2,
                           alpha=0.5,
                           zorder=idx)
            ax.add_patch(poly)

            ax.plot([x_positions[i], x_positions[i+1]], [values[i], values[i+1]],
                    color=scenario_color,
                    linewidth=4,
                    alpha=1.0,
                    zorder=idx + 10)

        ax.scatter(x_positions, values, s=200, color=scenario_color,
                   edgecolor='white', linewidth=2, zorder=idx + 20)

    scenario_names_zh = {
        'S0': '基准', 'S1': '强供给侧', 'S2': '强需求侧',
        'S3': '对称协同', 'S4': '偏供给侧', 'S5': '偏需求侧', 'S6': '区域差异化'
    }
    legend_handles = []
    for idx, label in enumerate(labels):
        color = custom_colors[idx % len(custom_colors)]
        handle = plt.Line2D([0], [0], color=color, linewidth=4,
                            label=scenario_names_zh.get(label, label))
        legend_handles.append(handle)

    ax.legend(handles=legend_handles, loc='center left', bbox_to_anchor=(5.25, 0.5),
              bbox_transform=ax.transData,
              fontsize=18, frameon=False, labelspacing=1.0)

    ax.set_xticks(x_positions)
    ax.set_xticklabels(categories, fontsize=22, fontweight='bold')
    ax.set_xlim(-0.3, N + 0.3)

    ax.set_yticks([])
    ax.set_ylim(0, 1.15)

    ax.spines['left'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['top'].set_visible(False)
    ax.spines['bottom'].set_linewidth(2)

    output_path.parent.mkdir(exist_ok=True, parents=True)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"[OK] Generated: {output_path}")


def main():
    print("=" * 60)
    print("Redraw origami comparison chart (Chinese, real data)")
    print("=" * 60)

    summary_df = load_data()

    if summary_df is not None:
        plot_origami_line_chart(summary_df, OUT_FILE)
        print("\nDone!")
    else:
        print("Cannot generate chart: data missing")


if __name__ == "__main__":
    main()
