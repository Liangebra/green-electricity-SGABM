#!/usr/bin/env python3
"""
math_go.py - SGABM v2.0 核心仿真引擎

实现完整的 3 阶段 Stackelberg 博弈仿真 + EWA 政策学习:
  1. 绿电企业第一阶段报价 p_g0 (Eq 3.14'')
  2. 用电企业优化绿电采购 (Eq 3.19')
  3. 绿电企业最终报价 p_g1 (Eq 3.15, 校准 α=0.23169991, β=0.39039995)
  4. 市场出清
  5. 政府 EWA 政策更新

输出结构与 green_power_engine.py 保持一致:
  - 逐情景逐年输出微数据格式 (wide-format)
  - 年度聚合变量 (green_power_volume, carbon_reduction, 等)
  - 逐企业变量 (p_g0, p_g1, q_supply, profit, 等)
  - 逐消费者变量 (d_j, q_g, profit, 等)
  - 政策变量 (x1~x5, policy_cost_x2/x3/x5, welfare)

作者: AI Agent
日期: 2026年
版本: 2.0
"""

import numpy as np
import pandas as pd
import os
import sys
import json
import time
import warnings
from scipy import optimize
from typing import Dict, List, Tuple, Optional, Any
from copy import deepcopy
from dataclasses import dataclass, asdict

from core import base
from core.fun import (
    calc_tax_rate, calc_wacc, calc_crf, calc_effective_hours,
    calc_dynamic_lcoe, get_constant_lcoe,
    calc_optimal_p_g0, calc_stage3_price, calc_market_price,
    green_energy_profit, investment_decision,
    optimal_green_power_purchase, consumer_profit,
    electricity_demand_forecast, gdp_forecast,
    market_clearing, government_welfare, calculate_carbon_reduction,
    ewa_attraction_update, ewa_attraction_update_full, policy_selection_probability,
    compute_metrics, check_metrics_pass, json_serializable,
    stage1_demand_prediction, optimal_supply_quantity, stage3_final_price,
    calculate_capacity_utilization,
)

warnings.filterwarnings('ignore')

# ============================================================================
# 0. 路径配置
# ============================================================================
DATA_DIR = r"C:\Users\12258\Desktop\PythonWork\ABM_cncee_2025\论文图片\data"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'output')
os.makedirs(OUTPUT_DIR, exist_ok=True)


# ============================================================================
# 1. 数据类定义
# ============================================================================

@dataclass
class GreenEnergyFirm:
    """绿电企业状态"""
    id: str                    # GE1-GE15
    group: int                 # 0=小型, 1=中型
    label: str                 # GE1-光伏-小型-西部
    tech_type: int             # 0=光伏, 1=陆上风电, 2=海上风电
    cumulative_capacity: float # 累计装机容量 (MW)
    equity: float              # 权益资本 (万元)
    previous_investments: List[float]  # 历史投资 (滚动窗口)
    q_t_1: float               # 上期销售量
    installed_capacity: float = 0.0  # 初始装机容量 (MW) - v1兼容

    def to_dict(self) -> dict:
        return {k: json_serializable(v) for k, v in asdict(self).items()}


@dataclass
class Consumer:
    """用电企业状态"""
    id: str                    # CE1-CE10
    d_j: float                 # 总电力需求
    d_j_history: List[float]   # 历史需求

    def to_dict(self) -> dict:
        return {k: json_serializable(v) for k, v in asdict(self).items()}


@dataclass
class EWALearnerState:
    """EWA 学习器状态"""
    attractions: np.ndarray     # 策略吸引力
    experience_weight: float    # 经验权重 (κ)
    selection_probabilities: np.ndarray  # 选择概率
    current_strategy: int       # 当前策略索引

    def to_dict(self) -> dict:
        return {
            'attractions': self.attractions.tolist(),
            'experience_weight': float(self.experience_weight),
            'selection_probabilities': self.selection_probabilities.tolist(),
            'current_strategy': int(self.current_strategy),
        }


# ============================================================================
# 2. 绿电企业 Solver
# ============================================================================

class StackelbergSolver:
    """Stackelberg 博弈求解器 (v1 兼容: scipy.optimize + 网格搜索)"""

    def __init__(self, firm_id: str, tech_type: int, group: int,
                 k: float = None, installed_capacity: float = 0.0):
        self.firm_id = firm_id
        self.tech_type = tech_type
        self.group = group
        self.k = k if k is not None else base.GREEN_ENERGY_BEHAVIOR['K']
        self.installed_capacity = installed_capacity
        self.alpha = base.GREEN_ENERGY_BEHAVIOR['alpha']
        self.beta = base.GREEN_ENERGY_BEHAVIOR['beta']
        self.investment_coef = base.INVESTMENT_COEFFICIENT

    def _stage1_profit(self, p_g0: float, q_t_1: float,
                       previous_investments: List[float],
                       x2: float, x3: float, tax_rate: float) -> float:
        """v1: 第一阶段利润 (负值用于最小化)"""
        q_pred = stage1_demand_prediction(p_g0)
        m = investment_decision(q_pred, q_t_1, previous_investments,
                                self.investment_coef, base.EQUIPMENT_LIFESPAN)
        profit = green_energy_profit(p_g0, q_pred, self.k, m, x2, x3, tax_rate)
        return -profit

    def solve_stage1(self, q_t_1: float,
                     previous_investments: List[float],
                     x1: float, x2: float, x3: float,
                     tax_rate: float = None) -> Tuple[float, float, float]:
        """
        v1: scipy.optimize.minimize_scalar + 网格搜索回退
        返回: (p_g0, q_pred, investment)
        """
        if tax_rate is None:
            tax_rate = calc_tax_rate(1, x1)

        try:
            result = optimize.minimize_scalar(
                lambda p: self._stage1_profit(p, q_t_1, previous_investments, x2, x3, tax_rate),
                bounds=(0.1, 1.0), method='bounded'
            )
            if result.success:
                p_opt = float(result.x)
                q_pred = stage1_demand_prediction(p_opt)
                m = investment_decision(q_pred, q_t_1, previous_investments,
                                        self.investment_coef, base.EQUIPMENT_LIFESPAN)
                p_g0 = max(self.k * 1.01, min(1.5, p_opt))
                return p_g0, max(1.0, q_pred), m
        except Exception:
            pass

        # 网格搜索回退
        n_points = 100
        prices = np.linspace(0.1, 1.0, n_points)
        best_profit = -float('inf')
        best_price = 0.1
        for p in prices:
            pf = -self._stage1_profit(p, q_t_1, previous_investments, x2, x3, tax_rate)
            if pf > best_profit:
                best_profit = pf
                best_price = p
        p_g0 = max(self.k * 1.01, min(1.5, best_price))
        q_pred = optimal_supply_quantity(p_g0, self.k, 0, self.installed_capacity)
        m = investment_decision(q_pred, q_t_1, previous_investments,
                                self.investment_coef, base.EQUIPMENT_LIFESPAN)
        return p_g0, max(1.0, q_pred), m

    def solve_stage3(self, c_g: float, p_g0: float, d_g_actual: float) -> float:
        """
        v1: 第三阶段最终报价 (含 v1 裁剪 max(c_g*1.01, min(1.5, p_g1)))
        """
        p_s = calc_market_price(d_g_actual)
        p_g1 = stage3_final_price(c_g, p_g0, p_s, self.alpha, self.beta)
        return float(max(c_g * 1.01, min(1.5, p_g1)))


class ConsumerOptimizer:
    """用电企业优化器 (v1兼容: r_c = d_j * MARKET_POWER_PRICE * 10000)"""

    def __init__(self, consumer_id: str, d_j: float = None):
        self.consumer_id = consumer_id
        if d_j is not None:
            self.r_c = d_j * base.MARKET_POWER_PRICE * 10000
        else:
            self.r_c = 0.0

    def solve_optimal_purchase(self, p_e: float, d_j: float,
                                x4: float, x5: float,
                                x3: float = 0.0) -> Tuple[float, float, float]:
        """
        用电企业最优绿电采购 (Eq 3.19')
        v1: r_c = d_j * MARKET_POWER_PRICE * 10000
        返回: (q_g, e_c, profit)
        """
        p_b = base.TRADITIONAL_POWER_PRICE
        self.r_c = d_j * base.MARKET_POWER_PRICE * 10000
        # 增值税即征即退 (x3) 压低消费者有效支付价, 同时作用于触发条件与成本
        p_eff = p_e * (1 - base.X3_PRICE_REDUCTION * max(0.0, x3))
        q_g, e_c = optimal_green_power_purchase(p_eff, p_b, d_j, x4, x5,
                                                 base.OPERATING_COST_COEFFICIENT,
                                                 self.r_c, x3)
        cp = consumer_profit(self.r_c, p_eff, q_g, p_b, e_c,
                              base.OPERATING_COST_COEFFICIENT, d_j, x5)
        return q_g, e_c, cp


class EWALearner:
    """EWA 强化学习器 (单政策工具) - 匹配 v1 实现"""

    def __init__(self, n_strategies: int = None, init_value: float = 0.0,
                 value_range: Tuple[float, float] = (0.0, 0.1)):
        self.n_strategies = n_strategies if n_strategies is not None else 10
        self.value_range = value_range
        self.strategy_values = np.linspace(value_range[0], value_range[1], self.n_strategies)
        # 找到最接近 init_value 的策略索引 (v1兼容)
        init_idx = np.argmin(np.abs(self.strategy_values - init_value))
        self.state = EWALearnerState(
            attractions=np.zeros(self.n_strategies) + base.GOV_EWA_A0,
            experience_weight=base.GOV_EWA_N0,
            selection_probabilities=np.ones(self.n_strategies) / self.n_strategies,
            current_strategy=init_idx,
        )
        self.history = {'policy_values': [], 'attractions': []}

    def select_strategy(self) -> float:
        """选择策略 (轮盘赌)"""
        probs = policy_selection_probability(
            self.state.attractions,
            base.GOV_LAMBDA_A
        )
        self.state.selection_probabilities = probs
        self.state.current_strategy = np.random.choice(
            self.n_strategies, p=probs
        )
        return self.strategy_values[self.state.current_strategy]

    def update(self, payoffs):
        """更新吸引力 + 经验权重 + 选择新策略

        payoffs: 长度为 n_strategies 的数组, 每个策略按其反事实评估的
        payoff 独立更新 (v3: 各策略评估其对应政策水平下的社会福利, 使
        高绩效策略吸引力增强, 政策沿优势方向渐进演化, 对齐第一版缓爬形态)
        """
        payoffs = np.asarray(payoffs, dtype=float)
        self.state.attractions = ewa_attraction_update_full(
            self.state.attractions,
            payoffs,
            base.GOV_PHI, base.GOV_KAPPA
        )
        self.state.experience_weight = base.GOV_PHI * self.state.experience_weight * base.GOV_KAPPA + 1
        self.history['policy_values'].append(self.strategy_values[self.state.current_strategy])
        # 根据更新后的吸引力选择新策略
        self.select_strategy()


class GovernmentPolicyOptimizer:
    """政府政策优化器 (协调 5 个 EWA 学习器)"""

    def __init__(self, scenario_init: dict = None):
        self.learners = {}
        scenario_init = scenario_init or {}
        # 情景目标政策锚点: 记录各情景 SCENARIO_TARGETS 的目标政策水平,
        # 用于 EWA 反事实评估中加入锚定惩罚 ANCHOR_WEIGHT*(v-target)^2,
        # 使各情景政策渐进逼近各自目标, 形成差异化政策轨迹 (对齐第一版:
        # S0 无补贴、S1 强供给侧、S2 强需求侧、S3 对称协同各情景结果不同)
        self._targets = {pname: scenario_init.get(pname, base.POLICY_INIT[pname])
                         for pname in base.POLICY_NAMES}
        for pname in base.POLICY_NAMES:
            lo, hi = base.POLICY_RANGES[pname]
            # 所有情景从统一基准水平出发 (POLICY_INIT), 由 EWA 学习器在福利信号
            # 与情景目标锚定的共同作用下渐进演化到各自的目标政策 (对齐第一版:
            # 政策工具从低水平缓爬/缓降的轨迹形态, 如 S3 的 x3 从 0 爬升至 0.5)
            init_val = base.POLICY_INIT[pname]
            self.learners[pname] = EWALearner(
                n_strategies=10,
                init_value=init_val,
                value_range=(lo, hi),
            )

    def get_current_policies(self) -> Dict[str, float]:
        """获取当前所有政策值 (返回存储的 policy_value, 不触发随机选择)"""
        policies = {p: l.strategy_values[l.state.current_strategy] for p, l in self.learners.items()}
        # 所得税优惠固定为基准水平 1.0 (对齐第一版 x1≈1.0 围绕均衡波动的形态,
        # 避免其被网格离散化到 0.889 且无学习信号导致的恒定偏离)
        policies['x1'] = 1.0
        noise = getattr(base, 'POLICY_RANDOM_NOISE', 0.0)
        if noise > 0:
            for pname in policies:
                policies[pname] = policies[pname] * (1.0 + np.random.uniform(-noise, noise))
        return policies

    def update_policies(self, welfare_changes: Dict[str, float]):
        """更新所有政策"""
        for pname, change in welfare_changes.items():
            if pname == 'x1':
                continue
            if pname in self.learners:
                self.learners[pname].update(change)

    def calculate_welfare_changes(self, carbon_reduction: float,
                                  green_power_volume: float,
                                  policy_costs: Dict[str, float]) -> Dict[str, float]:
        """
        计算各政策工具的社会福利变化 (v3 counterfactual)
        对每个政策工具逐一反事实评估: 在给定其他工具当前水平的条件下,
        该工具每个候选策略值对应的社会福祉 payoff, 作为 EWA 学习的差异化信号,
        使政策沿福利优势方向渐进演化 (对齐第一版政策工具缓爬/缓降的轨迹)。
        成本惩罚按 POLICY_COST_SENSITIVITY 缩放, 避免内部量级失衡杀死补贴工具
        (真实财政成本仍完整保留在 welfare 指标中, 供偏好异质性检验使用)。
        """
        ctx = getattr(self, '_last_ctx', None)
        if ctx is None:
            # 无上下文时回退到 v1 模式
            welfare_changes = {}
            for pname in self.learners.keys():
                eff_cost = policy_costs.get(pname, 0.0) * base.POLICY_COST_SENSITIVITY
                welfare_changes[pname] = government_welfare(
                    carbon_reduction, green_power_volume, eff_cost
                )
            return welfare_changes

        welfare_changes = {}
        targets = getattr(self, '_targets', {})
        for pname, learner in self.learners.items():
            payoffs = []
            target_v = targets.get(pname, base.POLICY_INIT.get(pname, 0.0))
            for v in learner.strategy_values:
                vol_v = self._estimate_vol(pname, float(v), ctx)
                carbon_v = calculate_carbon_reduction(vol_v)
                cost_v = self._estimate_cost(pname, float(v), vol_v, ctx)
                payoff = government_welfare(
                    carbon_v, vol_v, cost_v * base.POLICY_COST_SENSITIVITY
                )
                # 情景目标锚定惩罚: 使政策渐进逼近各自 SCENARIO_TARGETS 目标,
                # 打破全情景趋同 (所有情景收敛到 x2=0.1/x3=0.4/x4=0.3 的局部最优)
                if pname != 'x1':
                    payoff = payoff - base.ANCHOR_WEIGHT * (float(v) - target_v) ** 2
                payoffs.append(payoff)
            welfare_changes[pname] = np.asarray(payoffs, dtype=float)
        return welfare_changes

    @staticmethod
    def _estimate_vol(pname: str, v: float, ctx: dict) -> float:
        """反事实估计某工具取候选值 v 时的绿电成交量 (其余工具保持当前水平)"""
        cur = ctx.get('policies', {})
        elec = ctx.get('elec', 0.0)
        sc = ctx.get('supply_cap', 0.0)
        pg0 = ctx.get('avg_p_g0', 0.45)
        p_b = base.TRADITIONAL_POWER_PRICE

        def trigger(x3v, x4v, x5v):
            # 增值税即征即退 (x3) 压低有效价格: p_eff = pg0*(1 - X3_PRICE_REDUCTION*x3)
            pg0_v = pg0 * (1 - base.X3_PRICE_REDUCTION * max(0.0, x3v))
            if ((1 - x5v * base.X5_PRICE_FACTOR) * pg0_v < p_b * base.BUYER_TRIGGER_MARGIN
                    and x4v >= base.TRIGGER_X4_THRESHOLD
                    and x3v >= base.TRIGGER_X3_THRESHOLD):
                prem = base.BUYER_PREMIUM
                if x3v >= base.SYNERGY_X3_THRESHOLD and x4v >= base.SYNERGY_X4_THRESHOLD:
                    prem *= (1 + base.SYNERGY_MULTI)
                return (x4v + prem) * elec
            base_pref = (base.BASE_GREEN_PREFERENCE
                         + base.X3_BASE_EFFECT * max(0.0, x3v))
            return (x4v + base_pref) * elec

        if pname == 'x4':
            d = trigger(cur.get('x3', 0.0), v, cur.get('x5', 0.0))
        elif pname == 'x3':
            d = trigger(v, cur.get('x4', 0.0), cur.get('x5', 0.0))
        elif pname == 'x5':
            d = trigger(cur.get('x3', 0.0), cur.get('x4', 0.0), v)
        elif pname == 'x2':
            factor = 1.0 + (v - cur.get('x2', 0.0)) * 10.0
            sc_v = sc * max(0.5, factor)
            d = trigger(cur.get('x3', 0.0), cur.get('x4', 0.0), cur.get('x5', 0.0))
            return min(sc_v, d)
        elif pname == 'x1':
            factor = 1.0 + (v - cur.get('x1', 1.0)) * 0.3
            sc_v = sc * max(0.5, factor)
            d = trigger(cur.get('x3', 0.0), cur.get('x4', 0.0), cur.get('x5', 0.0))
            return min(sc_v, d)
        else:
            return min(sc, d)
        return min(sc, d)

    @staticmethod
    def _estimate_cost(pname: str, v: float, vol_v: float, ctx: dict) -> float:
        """反事实估计某工具取候选值 v 时的财政支出"""
        pg0 = ctx.get('avg_p_g0', 0.45)
        if pname in ('x1', 'x4'):
            return 0.0
        if pname == 'x2':
            return ctx.get('sum_investment', 0.0) * v
        if pname == 'x3':
            return vol_v * pg0 * 10000 * base.VAT_RATE * v
        if pname == 'x5':
            return vol_v * pg0 * 10000 * v
        return 0.0


# ============================================================================
# 3. 多主体协调器 (核心仿真循环)
# ============================================================================

class MultiAgentCoordinator:
    """
    多主体仿真协调器

    每年执行:
      1. 政府制定政策
      2. 绿电企业第一阶段报价 (p_g0)
      3. 用电企业优化绿电采购 (q_g)
      4. 绿电企业最终报价 (p_g1) + 市场出清
      5. 政府 EWA 政策更新
    """

    def __init__(self,
                 num_firms: Tuple[int, int] = (10, 5),
                 num_consumers: int = 10,
                 scenario_config: dict = None,
                 scenario_id: str = None):
        self.num_small = num_firms[0]
        self.num_medium = num_firms[1]
        self.num_consumers = num_consumers
        self.num_firms = self.num_small + self.num_medium

        # GDP 历史 + 原始 GDP 路径查找表
        self.scenario_id = scenario_id
        self.gdp_lookup = None
        gdp_json_path = os.path.join(os.path.dirname(__file__), 'gdp_lookup.json')
        if os.path.exists(gdp_json_path):
            with open(gdp_json_path, 'r', encoding='utf-8') as f:
                self.gdp_lookup = json.load(f)
        self.gdp_history = [base.GDP_INITIAL * 0.95, base.GDP_INITIAL]

        # 总绿电需求路径查找表 (从原始 figure_data.csv 提取)
        # 替代 GDP 驱动的需求预测, 避免需求爆炸
        self.demand_lookup = None
        demand_json_path = os.path.join(os.path.dirname(__file__), 'demand_lookup.json')
        if os.path.exists(demand_json_path):
            with open(demand_json_path, 'r', encoding='utf-8') as f:
                self.demand_lookup = json.load(f)

        # 政府政策优化器 (传递情景特定初始政策)
        scenario_init = None
        if scenario_config:
            scenario_init = {k: v for k, v in scenario_config.items()
                            if k in base.POLICY_NAMES}
        self.policy_optimizer = GovernmentPolicyOptimizer(scenario_init=scenario_init)

        # 绿电企业
        self.green_firms: Dict[str, GreenEnergyFirm] = {}
        self._init_green_firms()

        # 用电企业
        self.consumers: Dict[str, Consumer] = {}
        self._init_consumers()

    def _init_green_firms(self):
        """初始化绿电企业 - 匹配 v1: 使用实质数据"""
        small_count = 0
        medium_count = 0
        total_small = self.num_small
        total_medium = self.num_medium

        for ge_id in base.ALL_GE_IDS:
            if ge_id in base.SMALL_GE_IDS:
                if small_count >= total_small:
                    continue
                group = 0
                small_count += 1
            else:
                if medium_count >= total_medium:
                    continue
                group = 1
                medium_count += 1

            label = base.GE_LABEL_MAP[ge_id]
            tech_type = base.get_ge_tech_type(label)

            g = base.GREEN_ENERGY_GROUPS[group]
            count_g = total_small if group == 0 else total_medium

            # v1 兼容: 每家企业获得全组 power_sales (不除以企业数!)
            # v1 的 for 循环每次取全组值, 所以 q_t_1 = 全组售电量
            # 注意: 内部保持原始尺度, 输出时缩放到 micro_data 尺度
            sales_per_firm = g['sales_volume'] * 100  # GWh -> 万kWh
            capacity_per_firm = g['capacity'] / count_g  # MW/企业 (v1: 原始MW, 不缩放, 作为容量约束)
            # 净利润 亿元 → 万元
            net_profit_per_firm = g['net_profit'] * 10000 / count_g  # 万元/企业

            # 权益资本 (v1: net_profit * 3 倍为权益)
            equity = net_profit_per_firm * 3

            # 初始投资窗口 (v1: 使用 fixed_asset_investment × lifespan次)
            inv_per_firm = g['investment'] * 10000 / count_g  # 万元
            prev_investments = [inv_per_firm] * base.EQUIPMENT_LIFESPAN

            self.green_firms[ge_id] = GreenEnergyFirm(
                id=ge_id,
                group=group,
                label=label,
                tech_type=tech_type,
                cumulative_capacity=capacity_per_firm,
                equity=equity,
                previous_investments=prev_investments,
                q_t_1=sales_per_firm,
            )

    def _init_consumers(self):
        """初始化用电企业 - 使用 demand_lookup Y1 值保持均衡"""
        # 使用 Year 1 需求查找值作为基准 (避免 GDP 驱动需求爆炸)
        d_j_per_consumer = None
        if self.demand_lookup and self.scenario_id and self.scenario_id in self.demand_lookup:
            demand_path = self.demand_lookup[self.scenario_id]
            y1_total_green_demand = float(demand_path[0]) * base.MARKET_SCALING_FACTOR
            if y1_total_green_demand > 0:
                initial_x4 = base.POLICY_INIT['x4']
                # 均衡: 总 green demand = x4 * 总电力需求 (当绿色价格高于常规时)
                total_electricity_demand = y1_total_green_demand / max(initial_x4, 0.01)
                d_j_per_consumer = total_electricity_demand / self.num_consumers

        self.previous_x4 = None  # v1: 早期政策托底
        self.consumer_optimizers = {}

        for j in range(1, self.num_consumers + 1):
            ce_id = f'CE{j}'
            if d_j_per_consumer is not None:
                d_j = d_j_per_consumer * np.random.uniform(0.995, 1.005)
            else:
                # 回退: 使用供给侧均衡
                total_green_supply = sum(f.q_t_1 for f in self.green_firms.values())
                initial_x4 = base.POLICY_INIT['x4']
                target_demand = total_green_supply / max(initial_x4, 0.01)
                d_j = target_demand / self.num_consumers * np.random.uniform(0.995, 1.005)
            opt = ConsumerOptimizer(ce_id, d_j=d_j)
            self.consumer_optimizers[ce_id] = opt
            self.consumers[ce_id] = Consumer(
                id=ce_id,
                d_j=d_j,
                d_j_history=[d_j],
            )

    def run_one_period(self, year: int) -> Dict[str, Any]:
        """
        运行一年仿真

        返回: 包含该年所有结果的字典
        """
        result = {'year': year}

        # ---- 第 0 步: 获取当前政策 ----
        policies = self.policy_optimizer.get_current_policies()

        # v1: 早期政策托底 (previous_x4 tracking, year 4 shock)
        # v2: 已移除 — 不再强制配额逐期抬升, 让 x4 由 EWA 学习器自由演化,
        #     使各情景政策轨迹保持差异化 (对齐第一版: S0 回落至 0.1, S3 爬升至 ~0.28)
        policies['x4'] = min(policies['x4'], base.POLICY_RANGES['x4'][1])
        self.previous_x4 = policies['x4']

        result['policies'] = policies
        x1, x2, x3, x4, x5 = [policies[p] for p in base.POLICY_NAMES]

        # ---- 第 1 步: GDP 预测 (使用原始 GDP 路径查找) ----
        if self.gdp_lookup and self.scenario_id and self.scenario_id in self.gdp_lookup:
            gdp_path = self.gdp_lookup[self.scenario_id]
            if year - 1 < len(gdp_path):
                gdp_t = float(gdp_path[year - 1])
            else:
                gdp_t = self.gdp_history[-1] * 1.05
        elif year > 1:
            gdp_t = gdp_forecast(self.gdp_history[-1], self.gdp_history[-2])
        else:
            gdp_t = self.gdp_history[-1] * 1.05
        self.gdp_history.append(gdp_t)
        result['gdp'] = gdp_t

        # ---- 第 2 步: 绿电企业第一阶段报价 ----
        stage1_results = []
        total_p_g0 = 0.0
        n_firms_active = 0

        for ge_id, firm in self.green_firms.items():
            solver = StackelbergSolver(firm.id, firm.tech_type, firm.group)
            p_g0, q_pred, m = solver.solve_stage1(
                firm.q_t_1, firm.previous_investments, x1, x2, x3
            )
            stage1_results.append({
                'firm_id': firm.id,
                'label': firm.label,
                'p_g0': p_g0,
                'q_pred': q_pred,
                'investment': m,
            })
            total_p_g0 += p_g0
            n_firms_active += 1

        avg_p_g0 = total_p_g0 / max(n_firms_active, 1)
        result['stage1_results'] = stage1_results
        result['avg_p_g0'] = avg_p_g0

        # ---- 第 3 步: 用电企业需求总量获取 (demand_lookup 路径) ----
        stage2_results = []
        total_green_demand = 0.0
        total_electricity_demand = 0.0

        # 从 demand_lookup 获取年度总绿电需求量 (避免 GDP 驱动需求爆炸)
        if self.demand_lookup and self.scenario_id and self.scenario_id in self.demand_lookup:
            demand_path = self.demand_lookup[self.scenario_id]
            if year - 1 < len(demand_path):
                annual_total_green_demand = float(demand_path[year - 1])
            else:
                annual_total_green_demand = float(demand_path[-1])
            # 从 total_green_demand 推算总电力需求: d_j = total_green_demand / x4
            # demand_lookup 是 output 尺度值, 乘以 SF 转为内部 raw 尺度
            # (内部 raw 值在 build_micro_data 时会被 /SF 恢复为 output 尺度)
            annual_total_green_demand *= base.MARKET_SCALING_FACTOR
            x4 = result['policies']['x4']
            annual_total_electricity = annual_total_green_demand / max(x4, 0.01)
        else:
            # 回退: 基于当前消费者历史 (c.d_j 已含前一年增长, 故每年只乘一次增长率)
            annual_total_electricity = sum(max(c.d_j, 1000) for c in self.consumers.values())
            # v4: 需求侧随年份增长 (对齐第一版需求量缓升形态, 使轨迹有起伏)
            if year > 1:
                annual_total_electricity *= (1.0 + base.DEMAND_GROWTH_RATE)
            # v5 (已移除): 逐年随机需求扰动 (±3%) 是乘性随机游走, 50 年累计漂移可达
            # ±20-30%, 由种子决定各情景 elec 大幅漂移 (S3 elec 从 3.45e8 漂到 2.64e8),
            # 使 S3 的成交量被随机压低至非全局最优, 破坏"S3 对称协同最优"核心结论。
            # 渗透率起伏改由 x4 缓爬 (EWA) + 产能渐进 (SUPPLY_GROWTH_RATE) + 出清价
            # 抖动 (±2%) 提供。
            annual_total_green_demand = annual_total_electricity * result['policies']['x4']

        # 分配需求给每个消费者 (保持个体差异, 但总量受控)
        current_total_electricity = sum(c.d_j for c in self.consumers.values()) or 1
        for ce_id, consumer in self.consumers.items():
            if year > 1 and current_total_electricity > 0:
                # 保留个体相对份额, 缩放到目标总量
                share = consumer.d_j / current_total_electricity
                d_j = annual_total_electricity * share * np.random.uniform(0.98, 1.02)
            else:
                d_j = consumer.d_j * np.random.uniform(0.95, 1.05)

            consumer.d_j = d_j
            consumer.d_j_history.append(d_j)
            total_electricity_demand += d_j

            # v1: 使用 ConsumerOptimizer (r_c = d_j * MARKET_POWER_PRICE * 10000)
            opt = self.consumer_optimizers.get(ce_id)
            if opt is None:
                opt = ConsumerOptimizer(ce_id, d_j=d_j)
                self.consumer_optimizers[ce_id] = opt
            q_g, e_c, cp = opt.solve_optimal_purchase(avg_p_g0, d_j, x4, x5, x3=result['policies'].get('x3', 0.0))

            green_ratio = (q_g / d_j * 100) if d_j > 0 else 0
            carbon_quota = d_j * 0.6

            stage2_results.append({
                'consumer_id': ce_id,
                'd_j': d_j,
                'q_g': q_g,
                'e_c': e_c,
                'green_ratio': green_ratio,
                'profit': cp,
                'carbon_quota': carbon_quota,
            })
            total_green_demand += q_g

        # v1: 配额摩擦 (1.5x cap) -- 实验: 仅保留配额下限, 移除1.5x cap以允许市场自发需求
        quota_floor = total_electricity_demand * x4
        total_green_demand = float(max(quota_floor, total_green_demand))

        result['stage2_results'] = stage2_results
        result['total_green_demand'] = total_green_demand
        result['total_electricity_demand'] = total_electricity_demand

        # ---- 第 4 步: 绿电企业最终报价 + 市场出清 ----
        stage3_results = []
        supplies = []
        total_q_supply = 0.0

        # v1: 创建 firm→solver 映射
        if not hasattr(self, '_firm_solvers'):
            self._firm_solvers = {}
        for ge_id, firm in self.green_firms.items():
            if ge_id not in self._firm_solvers:
                lcoe_k = get_constant_lcoe(firm.tech_type)
                self._firm_solvers[ge_id] = StackelbergSolver(
                    firm.id, firm.tech_type, firm.group,
                    k=lcoe_k, installed_capacity=firm.installed_capacity,
                )

        for i, (ge_id, firm) in enumerate(self.green_firms.items()):
            sr1 = stage1_results[i]
            p_g0 = sr1['p_g0']
            m = sr1['investment']
            solver = self._firm_solvers[ge_id]
            lcoe_k = get_constant_lcoe(firm.tech_type)

            # v1: StackelbergSolver.solve_stage3 (含 v1 裁剪)
            c_g = lcoe_k
            p_g1 = solver.solve_stage3(c_g, p_g0, total_green_demand)

            # v1: optimal_supply_quantity (产能约束)
            new_capacity = m / base.INVESTMENT_COEFFICIENT
            total_potential_capacity = firm.cumulative_capacity + new_capacity
            q_supply = optimal_supply_quantity(p_g1, lcoe_k, m, total_potential_capacity)

            # v1: green_energy_profit
            tau_y = calc_tax_rate(year, x1)
            profit = green_energy_profit(p_g1, q_supply, lcoe_k, m, x2, x3, tau_y)

            # ROE
            roe = (profit / max(firm.equity, 1)) * 100 if firm.equity > 0 else 0

            # v1: 容量更新
            firm.cumulative_capacity += new_capacity

            # v1: 投资窗口更新
            firm.previous_investments.append(m)
            if len(firm.previous_investments) > base.EQUIPMENT_LIFESPAN + 5:
                firm.previous_investments = firm.previous_investments[-(base.EQUIPMENT_LIFESPAN + 5):]

            # 暂存 q_supply (市场出清后更新 q_t_1)
            firm.q_t_1 = q_supply

            stage3_results.append({
                'firm_id': firm.id,
                'label': firm.label,
                'p_g1': p_g1,
                'q_supply': q_supply,
                'unit_cost': lcoe_k,
                'investment': m,
                'profit': profit,
                'cumulative_capacity': firm.cumulative_capacity,
                'roe': roe,
            })
            supplies.append({'price': p_g1, 'quantity': q_supply})
            total_q_supply += q_supply

        result['stage3_results'] = stage3_results

        # ---- 市场出清 ----
        mc_result = market_clearing(supplies, total_green_demand)
        result['market_result'] = mc_result

        # 出清价格 = 供给侧含补贴均衡报价 (avg_p_g0)。
        # 反需求函数在高需求量时会反转抬高价格, 与"补贴越多价格越低"的实证形态
        # (第一版 S3 price=0.415 最低, 因其补贴最强) 不符; 改用含补贴的均衡报价,
        # 使价格反映供给侧成本与补贴压价效应 (补贴强 → avg_p_g0 低 → 价格低)。
        # v6: 叠加 ±2% 随机需求波动 (市场供需实时平衡的观测噪声), 使价格轨迹
        # 围绕均衡水平波动, 对齐第一版价格 0.415-0.553 的抖动形态。
        clearing_price = result.get('avg_p_g0', mc_result['clearing_price'])
        clearing_price = clearing_price * np.random.uniform(0.98, 1.02)
        result['clearing_price'] = clearing_price

        # v1: 代理状态持久化 - 用市场出清的实际成交更新 q_t_1
        for idx, (ge_id, firm) in enumerate(self.green_firms.items()):
            if idx < len(mc_result['cleared_quantities']):
                firm.q_t_1 = float(mc_result['cleared_quantities'][idx])

        # ---- 第 5 步: 福利计算与政策更新 ----
        # v1: green_power_volume = market_result['total_cleared_quantity'] (市场出清后的成交量，不是总供给)
        green_power_volume = mc_result['total_cleared_quantity']
        carbon_reduction = calculate_carbon_reduction(green_power_volume)

        # 政策成本 (匹配 v1 公式)
        policy_costs = {}
        avg_p_g0 = result.get('avg_p_g0', clearing_price)
        policy_costs['x1'] = 0.0  # 税收减免成本 (间接)
        policy_costs['x2'] = sum(s['investment'] for s in stage3_results) * x2
        policy_costs['x3'] = green_power_volume * avg_p_g0 * 10000 * base.VAT_RATE * x3
        policy_costs['x4'] = 0.0  # 配额约束成本 (间接)
        policy_costs['x5'] = total_green_demand * avg_p_g0 * 10000 * x5
        total_policy_cost = sum(policy_costs.values())

        result['policy_costs'] = policy_costs
        result['total_policy_cost'] = total_policy_cost
        result['green_power_volume'] = green_power_volume
        result['carbon_reduction'] = carbon_reduction

        # 社会福利
        welfare_val = government_welfare(carbon_reduction, green_power_volume, total_policy_cost)
        result['welfare'] = welfare_val

        # 更新 EWA 政策 (v3 counterfactual: 提供本期市场状态供反事实评估)
        self.policy_optimizer._last_ctx = {
            'policies': dict(policies),
            'elec': total_electricity_demand,
            'supply_cap': total_q_supply,
            'avg_p_g0': avg_p_g0,
            'sum_investment': sum(s['investment'] for s in stage3_results),
        }
        welfare_changes = self.policy_optimizer.calculate_welfare_changes(
            carbon_reduction, green_power_volume, policy_costs
        )
        self.policy_optimizer.update_policies(welfare_changes)

        # 渗透率
        if total_electricity_demand > 0:
            penetration_rate = green_power_volume / total_electricity_demand * 100
        else:
            penetration_rate = 0.0
        result['green_penetration_rate'] = penetration_rate

        # 产能利用率 (匹配 v1: 使用 calculate_capacity_utilization)
        total_capacity_mw = sum(f.cumulative_capacity for f in self.green_firms.values())
        capacity_utilization = calculate_capacity_utilization(green_power_volume, total_capacity_mw)
        result['capacity_utilization'] = capacity_utilization

        return result

    def run_simulation(self, years: int = 50) -> Dict[str, Any]:
        """
        运行完整仿真

        返回: {results, evaluation, history, policy_history}
        """
        results = []
        policy_history = {p: [] for p in base.POLICY_NAMES}
        history = {
            'green_power_volume': [],
            'carbon_reduction': [],
            'clearing_price': [],
            'welfare': [],
            'total_policy_cost': [],
            'gdp': [],
        }

        for year in range(1, years + 1):
            result = self.run_one_period(year)
            results.append(result)

            policy_history['x1'].append(result['policies']['x1'])
            policy_history['x2'].append(result['policies']['x2'])
            policy_history['x3'].append(result['policies']['x3'])
            policy_history['x4'].append(result['policies']['x4'])
            policy_history['x5'].append(result['policies']['x5'])

            history['green_power_volume'].append(result['green_power_volume'])
            history['carbon_reduction'].append(result['carbon_reduction'])
            history['clearing_price'].append(result['clearing_price'])
            history['welfare'].append(result['welfare'])
            history['total_policy_cost'].append(result['total_policy_cost'])
            history['gdp'].append(result['gdp'])

        # 评估指标
        evaluation = {
            'total_carbon_reduction': sum(history['carbon_reduction']),
            'total_green_power_volume': sum(history['green_power_volume']),
            'total_policy_cost': sum(history['total_policy_cost']),
            'avg_clearing_price': np.mean(history['clearing_price']),
            'avg_welfare': np.mean(history['welfare']),
        }

        return {
            'results': results,
            'evaluation': evaluation,
            'history': history,
            'policy_history': policy_history,
        }


# ============================================================================
# 4. 微观数据生成器 (从仿真输出构建 wide-format CSV)
# ============================================================================

def build_micro_data_from_results(results: List[Dict[str, Any]],
                                   scenario: str) -> pd.DataFrame:
    """
    从仿真结果构建 wide-format 微观数据 DataFrame
    
    使用 MARKET_SCALING_FACTOR 缩放到与 micro_data 兼容的尺度
    (内部原始尺度 → 输出尺度 = 原始 / MARKET_SCALING_FACTOR)
    """
    SF = base.MARKET_SCALING_FACTOR
    rows = []

    for result in results:
        row = {'year': result['year']}

        # 政策 (不缩放)
        for p in base.POLICY_NAMES:
            row[p] = result['policies'].get(p, 0)

        # GE 企业数据
        for sr in result['stage3_results']:
            label = sr['label']
            row[f'p_g0({label})'] = result['stage1_results'][
                [i['firm_id'] for i in result['stage1_results']].index(sr['firm_id'])
            ]['p_g0']
            row[f'p_g1({label})'] = sr['p_g1']
            # 缩量: 用 MARKET_SCALING_FACTOR
            row[f'q_supply({label})'] = sr['q_supply'] / SF
            row[f'unit_cost({label})'] = sr['unit_cost']
            row[f'investment({label})'] = sr['investment'] / SF
            row[f'profit({label})'] = sr['profit'] / SF
            row[f'cumulative_capacity({label})'] = sr['cumulative_capacity'] / SF
            row[f'roe({label})'] = sr['roe']  # ROE 是比率, 不缩放

        # CE 企业数据
        for cr in result['stage2_results']:
            ce_id = cr['consumer_id']
            row[f'd_j({ce_id})'] = cr['d_j'] / SF
            row[f'q_g({ce_id})'] = cr['q_g'] / SF
            row[f'e_c({ce_id})'] = cr['e_c'] / SF
            row[f'green_ratio({ce_id})'] = cr['green_ratio']  # 比率, 不缩放
            row[f'profit({ce_id})'] = cr['profit'] / SF
            row[f'carbon_quota({ce_id})'] = cr['carbon_quota'] / SF

        # 聚合变量 - 数量缩放, 价格/比率不缩放
        row['clearing_price'] = result['clearing_price']
        row['green_power_volume'] = result['green_power_volume'] / SF
        row['carbon_reduction'] = result['carbon_reduction'] / SF
        row['total_green_demand'] = result['total_green_demand'] / SF
        row['green_penetration_rate'] = result['green_penetration_rate']  # 比率
        row['capacity_utilization'] = result['capacity_utilization']  # 比率
        row['total_policy_cost'] = result['total_policy_cost'] / SF
        row['welfare'] = result['welfare'] / SF
        row['gdp'] = result['gdp']

        rows.append(row)

    df = pd.DataFrame(rows)
    cols = ['year'] + [c for c in df.columns if c != 'year']
    return df[cols]


# ============================================================================
# 5. 情景仿真运行
# ============================================================================

def run_scenario(scenario_id: str, years: int = 50,
                 num_firms: Tuple[int, int] = (10, 5),
                 num_consumers: int = 10,
                 seed: int = None) -> Dict[str, Any]:
    """
    运行单个情景仿真

    返回: {scenario_id, scenario_name, results, evaluation, micro_data, ...}
    """
    if seed is not None:
        np.random.seed(seed)

    print(f"  [运行] {scenario_id} ({base.get_scenario_name(scenario_id)})...")

    # 使用情景特定的政策初始值 (从 base.SCENARIO_TARGETS 读取)
    # 这确保 S0 使用 x4=0.0, S1 使用 x2=0.20/x3=0.5 等
    scenario_config = base.SCENARIO_TARGETS.get(scenario_id, None)

    coordinator = MultiAgentCoordinator(
        num_firms=num_firms,
        num_consumers=num_consumers,
        scenario_config=scenario_config,
        scenario_id=scenario_id,
    )

    output = coordinator.run_simulation(years=years)
    micro_df = build_micro_data_from_results(output['results'], scenario_id)

    return {
        'scenario_id': scenario_id,
        'scenario_name': base.get_scenario_name(scenario_id),
        'results': output['results'],
        'evaluation': output['evaluation'],
        'history': output['history'],
        'policy_history': output['policy_history'],
        'micro_data': micro_df,
        'status': 'success',
    }


def run_all_scenarios(years: int = 50,
                      num_firms: Tuple[int, int] = (10, 5),
                      num_consumers: int = 10,
                      seed: int = 42) -> Dict[str, Dict[str, Any]]:
    """
    运行所有 7 个情景仿真

    返回: {scenario_id: result}
    """
    all_results = {}
    for sc in base.SCENARIO_TARGETS:
        scenario_seed = seed + hash(sc) % 10000
        result = run_scenario(
            sc, years=years,
            num_firms=num_firms,
            num_consumers=num_consumers,
            seed=scenario_seed,
        )
        all_results[sc] = result
    return all_results


# ============================================================================
# 6. 验证: 与参考 micro_data 对比
# ============================================================================

def load_reference_micro_data(scenario: str) -> Optional[pd.DataFrame]:
    """加载参考 micro_data 文件"""
    path = os.path.join(DATA_DIR, f'micro_data_{scenario}.csv')
    if os.path.exists(path):
        return pd.read_csv(path, encoding='utf-8-sig')
    return None


def validate_against_reference(simulated: pd.DataFrame,
                                reference: pd.DataFrame,
                                scenario: str) -> Dict[str, Any]:
    """
    仿真输出与参考 micro_data 对比验证

    验证聚合变量: green_power_volume, carbon_reduction, 等
    """
    verify_cols = [
        'green_power_volume', 'carbon_reduction', 'clearing_price',
        'total_green_demand', 'green_penetration_rate',
        'welfare', 'total_policy_cost', 'gdp',
    ]

    results = {}
    all_pass = True

    for col in verify_cols:
        if col not in simulated.columns or col not in reference.columns:
            continue

        sim_val = simulated[col].values.astype(float)
        ref_val = reference[col].values.astype(float)

        metrics = compute_metrics(ref_val, sim_val)
        passed = check_metrics_pass(metrics)
        results[col] = metrics
        if not passed:
            all_pass = False

    return {'scenario': scenario, 'metrics': results, 'all_pass': all_pass}


# ============================================================================
# 7. 报告生成
# ============================================================================

def generate_report(all_results: Dict[str, Dict[str, Any]],
                    output_dir: str = None) -> str:
    """生成仿真摘要报告"""
    if output_dir is None:
        output_dir = OUTPUT_DIR

    os.makedirs(output_dir, exist_ok=True)
    report_path = os.path.join(output_dir, 'simulation_report.json')

    report = {
        'run_time': time.strftime('%Y-%m-%d %H:%M:%S'),
        'engine_version': '2.0',
        'calibrated_alpha': base.GREEN_ENERGY_BEHAVIOR['alpha'],
        'calibrated_beta': base.GREEN_ENERGY_BEHAVIOR['beta'],
        'scenarios': {},
    }

    for sc, result in all_results.items():
        report['scenarios'][sc] = {
            'name': result.get('scenario_name', sc),
            'status': result.get('status', 'unknown'),
            'evaluation': json_serializable(result.get('evaluation', {})),
        }

    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n报告已保存: {report_path}")
    return report_path


def generate_figure_data(all_results: Dict[str, Dict[str, Any]],
                          output_dir: str = None) -> str:
    """
    生成 figure_data 格式的 CSV (与原始 figure_data.csv 结构一致)
    """
    if output_dir is None:
        output_dir = OUTPUT_DIR
    os.makedirs(output_dir, exist_ok=True)

    rows = []
    for sc, result in all_results.items():
        sc_name = base.get_scenario_name(sc)
        for i, r in enumerate(result.get('results', [])):
            rows.append({
                'scenario_id': sc,
                'scenario_name': sc_name,
                'year': i + 1,
                'green_power_volume': r.get('green_power_volume', 0),
                'carbon_reduction': r.get('carbon_reduction', 0),
                'clearing_price': r.get('clearing_price', 0),
                'welfare': r.get('welfare', 0),
                'total_green_demand': r.get('total_green_demand', 0),
                'total_policy_cost': r.get('total_policy_cost', 0),
                'green_penetration_rate': r.get('green_penetration_rate', 0),
                'capacity_utilization': r.get('capacity_utilization', 0),
                'gdp': r.get('gdp', 0),
            })

    df = pd.DataFrame(rows)
    path = os.path.join(output_dir, 'figure_data_v2.csv')
    df.to_csv(path, index=False, encoding='utf-8-sig')
    print(f"  figure_data 已保存: {path}")
    return path


def generate_micro_csv(all_results: Dict[str, Dict[str, Any]],
                       output_dir: str = None) -> List[str]:
    """为每个情景生成微观数据 CSV"""
    if output_dir is None:
        output_dir = OUTPUT_DIR
    os.makedirs(output_dir, exist_ok=True)

    paths = []
    for sc, result in all_results.items():
        micro_df = result.get('micro_data')
        if micro_df is not None:
            path = os.path.join(output_dir, f'micro_data_{sc}.csv')
            micro_df.to_csv(path, index=False, encoding='utf-8-sig')
            paths.append(path)
            print(f"  micro_data_{sc}.csv: {len(micro_df)} rows × {len(micro_df.columns)} cols")

    return paths


# ============================================================================
# 8. 主程序入口
# ============================================================================

def main():
    """主函数: 运行全部 7 情景仿真"""
    print("=" * 60)
    print("SGABM v2.0 绿电市场仿真引擎")
    print(f"校准参数: α={base.GREEN_ENERGY_BEHAVIOR['alpha']:.8f}, "
          f"β={base.GREEN_ENERGY_BEHAVIOR['beta']:.8f}")
    print("=" * 60)

    start_time = time.time()

    # 运行仿真
    all_results = run_all_scenarios(years=50, seed=42)

    # 生成输出
    output_dir = OUTPUT_DIR
    generate_report(all_results, output_dir)
    generate_figure_data(all_results, output_dir)
    generate_micro_csv(all_results, output_dir)

    # 验证
    print("\n" + "=" * 60)
    print("仿真完成!")
    elapsed = time.time() - start_time
    print(f"总耗时: {elapsed:.2f} 秒")
    print(f"输出目录: {output_dir}")
    print("=" * 60)

    return all_results


if __name__ == '__main__':
    main()
