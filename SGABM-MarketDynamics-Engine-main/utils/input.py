#!/usr/bin/env python3
"""
input.py - SGABM v2.0 数据输入输出与验证模块

负责 micro_data 的加载、验证、保存等功能。
与 v1.0 的 utils/input.py 结构一致，但适应 v2.0 的 wide-format 数据格式。

作者: AI Agent
日期: 2026年
版本: 2.0
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
import logging

import pandas as pd
import numpy as np

from core import base
from core.fun import compute_metrics, check_metrics_pass

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MicroDataLoader:
    """micro_data 加载器 (wide-format CSV)"""

    def __init__(self, data_dir: str = None):
        if data_dir is None:
            self.data_dir = Path(
                r"C:\Users\12258\Desktop\PythonWork\ABM_cncee_2025\论文图片\data"
            )
        else:
            self.data_dir = Path(data_dir)

    def load_scenario(self, scenario_id: str) -> pd.DataFrame:
        """加载单个情景的 micro_data"""
        path = self.data_dir / f'micro_data_{scenario_id}.csv'
        if not path.exists():
            raise FileNotFoundError(f"micro_data file not found: {path}")
        df = pd.read_csv(str(path), encoding='utf-8-sig')
        df.columns = df.columns.str.strip()
        logger.info(f"已加载 {scenario_id}: {len(df)} rows × {len(df.columns)} cols")
        return df

    def load_all_scenarios(self) -> Dict[str, pd.DataFrame]:
        """加载全部 7 个情景"""
        result = {}
        for sc in base.SCENARIO_TARGETS:
            try:
                result[sc] = self.load_scenario(sc)
            except FileNotFoundError:
                logger.warning(f"{sc}: 文件未找到, 跳过")
        return result

    def list_ge_columns(self, df: pd.DataFrame, var: str = 'p_g1') -> List[str]:
        """列出 GE 相关列名"""
        return sorted([c for c in df.columns if c.startswith(f'{var}(GE')])

    def list_ce_columns(self, df: pd.DataFrame, var: str = 'd_j') -> List[str]:
        """列出 CE 相关列名"""
        return sorted([c for c in df.columns if c.startswith(f'{var}(CE')])

    def get_ge_data(self, df: pd.DataFrame, ge_id: str) -> pd.DataFrame:
        """提取单个 GE 企业的数据"""
        label = base.GE_LABEL_MAP.get(ge_id, ge_id)
        cols = [f'p_g0({label})', f'p_g1({label})', f'q_supply({label})',
                f'unit_cost({label})', f'investment({label})',
                f'profit({label})', f'cumulative_capacity({label})',
                f'roe({label})']
        return df[[c for c in cols if c in df.columns]]


class MicroDataValidator:
    """micro_data 验证器"""

    @staticmethod
    def validate_aggregation(micro_df: pd.DataFrame,
                             figure_df: pd.DataFrame,
                             verify_cols: List[str] = None) -> Dict[str, Any]:
        """验证微观数据聚合与 figure_data 一致"""
        if verify_cols is None:
            verify_cols = [
                'green_power_volume', 'carbon_reduction', 'clearing_price',
                'total_green_demand', 'welfare', 'total_policy_cost',
                'gdp', 'green_penetration_rate', 'capacity_utilization',
            ]

        results = {}
        all_pass = True

        for col in verify_cols:
            if col not in micro_df.columns or col not in figure_df.columns:
                continue
            micro_val = micro_df[col].values.astype(float)
            fig_val = figure_df[col].values.astype(float)
            metrics = compute_metrics(fig_val, micro_val)
            passed = check_metrics_pass(metrics)
            results[col] = metrics
            if not passed:
                all_pass = False

        return {'all_pass': all_pass, 'metrics': results}

    @staticmethod
    def validate_ge_sum(micro_df: pd.DataFrame) -> Dict[str, float]:
        """验证 GE 企业的供给加总与 green_power_volume 一致"""
        ge_q_cols = [c for c in micro_df.columns if c.startswith('q_supply(GE')]
        if not ge_q_cols:
            return {'error': '无 q_supply 列'}

        summed = micro_df[ge_q_cols].sum(axis=1)
        ref = micro_df['green_power_volume'].values
        rel_diff = np.abs(summed.values - ref) / np.maximum(ref, 1e-10)
        return {
            'max_rel_diff': float(np.max(rel_diff) * 100),
            'mean_rel_diff': float(np.mean(rel_diff) * 100),
        }


class ScenarioConfigLoader:
    """情景配置加载器"""

    def __init__(self):
        self.scenarios = dict(base.SCENARIO_TARGETS)

    def get_config(self, scenario_id: str) -> Dict[str, Any]:
        if scenario_id in self.scenarios:
            config = dict(self.scenarios[scenario_id])
            config['id'] = scenario_id
            return config
        return {'id': scenario_id, 'name': scenario_id}

    def get_all_configs(self) -> Dict[str, Dict[str, Any]]:
        return {sid: self.get_config(sid) for sid in self.scenarios}
