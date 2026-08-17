#!/usr/bin/env python3
"""
view.py - SGABM v2.0 结果可视化模块

生成仿真结果分析图表:
  - 政策演化趋势图
  - 绿电交易量和价格走势图
  - 碳减排和社会福利图
  - 情景对比雷达图

作者: AI Agent
日期: 2026年
版本: 2.0
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import rcParams

from core import base

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
rcParams['axes.unicode_minus'] = False


class VisualizationGenerator:
    """可视化生成器"""

    def __init__(self, output_dir: str = './output/visualizations'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
                       '#8c564b', '#e377c2']

    def plot_policy_evolution(self, policy_history: Dict[str, List[float]],
                              scenario_name: str = '') -> str:
        """绘制政策演化趋势图"""
        fig, axes = plt.subplots(5, 1, figsize=(12, 14))

        for i, pname in enumerate(base.POLICY_NAMES):
            ax = axes[i]
            values = policy_history.get(pname, [])
            years = list(range(1, len(values) + 1))
            ax.plot(years, values, marker='o', linewidth=2, color=self.colors[i])
            ax.set_title(f'政策工具 {pname}', fontsize=12, fontweight='bold')
            ax.set_ylabel('强度', fontsize=10)
            ax.grid(True, alpha=0.3, linestyle='--')
            lo, hi = base.POLICY_RANGES[pname]
            ax.set_ylim(lo - 0.05, hi + 0.05)

        fig.suptitle(f'{scenario_name} 政策演化' if scenario_name else '政策演化趋势',
                     fontsize=14, fontweight='bold')
        plt.tight_layout()
        path = self.output_dir / f'policy_evolution_{scenario_name or "all"}.png'
        plt.savefig(path, dpi=150, bbox_inches='tight')
        plt.close()
        logger.info(f"已保存: {path}")
        return str(path)

    def plot_market_dynamics(self, results_list: List[Dict[str, Any]],
                             scenario_name: str = '') -> str:
        """绘制市场动态图 (价格、交易量、碳减排、福利)"""
        years = [r['year'] for r in results_list]
        gv = [r['green_power_volume'] for r in results_list]
        cp = [r['clearing_price'] for r in results_list]
        cr = [r['carbon_reduction'] for r in results_list]
        wf = [r['welfare'] for r in results_list]

        fig, axes = plt.subplots(2, 2, figsize=(14, 10))

        axes[0, 0].plot(years, gv, color='#2ca02c', linewidth=2)
        axes[0, 0].set_title('绿电交易量', fontsize=12, fontweight='bold')
        axes[0, 0].set_ylabel('万千瓦时', fontsize=10)
        axes[0, 0].grid(True, alpha=0.3)

        axes[0, 1].plot(years, cp, color='#1f77b4', linewidth=2)
        axes[0, 1].axhline(y=base.TRADITIONAL_POWER_PRICE, color='red',
                           linestyle='--', label=f'传统电价({base.TRADITIONAL_POWER_PRICE})')
        axes[0, 1].set_title('出清价格', fontsize=12, fontweight='bold')
        axes[0, 1].set_ylabel('元/kWh', fontsize=10)
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)

        axes[1, 0].plot(years, cr, color='#d62728', linewidth=2)
        axes[1, 0].set_title('碳减排量', fontsize=12, fontweight='bold')
        axes[1, 0].set_ylabel('吨 CO₂', fontsize=10)
        axes[1, 0].grid(True, alpha=0.3)

        axes[1, 1].plot(years, wf, color='#9467bd', linewidth=2)
        axes[1, 1].set_title('社会福利', fontsize=12, fontweight='bold')
        axes[1, 1].set_ylabel('福利值', fontsize=10)
        axes[1, 1].grid(True, alpha=0.3)

        fig.suptitle(f'{scenario_name} 市场动态' if scenario_name else '市场动态',
                     fontsize=14, fontweight='bold')
        plt.tight_layout()
        path = self.output_dir / f'market_dynamics_{scenario_name or "all"}.png'
        plt.savefig(path, dpi=150, bbox_inches='tight')
        plt.close()
        return str(path)

    def plot_scenario_comparison(self, all_results: Dict[str, Dict[str, Any]]) -> str:
        """绘制情景对比图 (聚合指标柱状图)"""
        scenarios = list(all_results.keys())
        metrics = {
            '累计碳减排': [all_results[s]['evaluation'].get('total_carbon_reduction', 0) for s in scenarios],
            '总政策成本': [all_results[s]['evaluation'].get('total_policy_cost', 0) for s in scenarios],
            '平均出清价': [all_results[s]['evaluation'].get('avg_clearing_price', 0) for s in scenarios],
        }

        fig, axes = plt.subplots(1, 3, figsize=(15, 5))
        for i, (name, values) in enumerate(metrics.items()):
            ax = axes[i]
            bars = ax.bar(scenarios, values, color=self.colors[:len(scenarios)])
            ax.set_title(name, fontsize=12, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
            for bar in bars:
                h = bar.get_height()
                ax.text(bar.get_x() + bar.get_width() / 2, h,
                        f'{h:.1f}', ha='center', va='bottom', fontsize=8)

        fig.suptitle('情景关键指标对比', fontsize=14, fontweight='bold')
        plt.tight_layout()
        path = self.output_dir / 'scenario_comparison.png'
        plt.savefig(path, dpi=150, bbox_inches='tight')
        plt.close()
        return str(path)

    def generate_all_plots(self, all_results: Dict[str, Dict[str, Any]]) -> List[str]:
        """生成所有图表"""
        paths = []

        for sc, result in all_results.items():
            if result.get('status') != 'success':
                continue

            # 政策演化
            p = self.plot_policy_evolution(result.get('policy_history', {}), sc)
            paths.append(p)

            # 市场动态
            p = self.plot_market_dynamics(result.get('results', []), sc)
            paths.append(p)

        # 情景对比
        p = self.plot_scenario_comparison(all_results)
        paths.append(p)

        return paths
