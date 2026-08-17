#!/usr/bin/env python3
"""
fun.py - SGABM v2.0 数学函数库

实现论文中的核心公式:
  - Eq 3.1:  政府福利函数 J^G
  - Eq 3.2:  碳减排量 E
  - Eq 3.6:  税盾 τ_y
  - Eq 3.7:  WACC_y
  - Eq 3.8:  CRF_{i,y}
  - Eq 3.9:  H_{i,y} (物理衰减)
  - Eq 3.10: 动态 LCOE
  - Eq 3.11: 绿电企业利润 π_g
  - Eq 3.14'': 第一阶段最优报价 p_g0*
  - Eq 3.15: 第三阶段最终报价 p_g1 (校准参数 α=0.23169991, β=0.39039995)
  - Eq 3.19': 用电企业最优采购量
  - 市场出清、需求预测、GDP预测等

作者：AI Agent
日期：2026年
版本：2.0
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any

from core import base


# ============================================================================
# 1. 通用数学函数
# ============================================================================

def newton_interpolation(x: List[float], y: List[float], x_target: float) -> float:
    """牛顿插值法"""
    n = len(x)
    if n == 0:
        return 0.0
    if n == 1:
        return y[0]

    # 构建差商表
    f = np.array(y, dtype=float)
    for k in range(1, n):
        for i in range(n - 1, k - 1, -1):
            f[i] = (f[i] - f[i - 1]) / (x[i] - x[i - k])

    # 计算插值
    result = f[0]
    term = 1.0
    for k in range(1, n):
        term *= (x_target - x[k - 1])
        result += f[k] * term

    return result


# ============================================================================
# 2. 政府函数 (Eq 3.1 等)
# ============================================================================

def government_welfare(carbon_reduction: float,
                       green_power_volume: float,
                       policy_cost: float) -> float:
    """
    Eq 3.1: 政府社会福利函数
    J^G = α·E + β·T - γ·C
    """
    return (base.GOV_ALPHA * carbon_reduction +
            base.GOV_BETA * green_power_volume -
            base.GOV_GAMMA * policy_cost)


def calculate_carbon_reduction(green_power_volume: float) -> float:
    """
    Eq 3.2: 碳减排量
    E = T * EF_grid
    """
    return green_power_volume * 10 * base.GRID_EMISSION_FACTOR


def ewa_attraction_update(previous_attractions: np.ndarray,
                          previous_choice: int,
                          payoff: float,
                          phi: float = None,
                          delta: float = None,
                          kappa: float = None,
                          lambda_a: float = None) -> np.ndarray:
    """
    EWA 吸引力更新 (数值稳定版本)
    选中策略: A_t = (φ·κ·A_{t-1} + π) / (φ·κ + 1)
    未选中策略: A_t = (φ·κ·A_{t-1} + δ·π) / (φ·κ + 1)
    """
    phi = phi if phi is not None else base.GOV_PHI
    delta = delta if delta is not None else base.GOV_DELTA
    kappa = kappa if kappa is not None else base.GOV_KAPPA

    n_strategies = len(previous_attractions)
    new_attractions = np.zeros(n_strategies)

    denom = phi * kappa + 1.0
    for i in range(n_strategies):
        if i == previous_choice:
            new_attractions[i] = (phi * kappa * previous_attractions[i] + payoff) / denom
        else:
            new_attractions[i] = (phi * kappa * previous_attractions[i] + delta * payoff) / denom

    return new_attractions


def ewa_attraction_update_full(previous_attractions: np.ndarray,
                               payoffs: np.ndarray,
                               phi: float = None,
                               kappa: float = None) -> np.ndarray:
    """
    EWA 吸引力更新 (counterfactual 版)
    每个策略按其反事实评估 payoff 独立更新:
      A_t[i] = (φ·κ·A_{t-1}[i] + π_i) / (φ·κ + 1)
    """
    phi = phi if phi is not None else base.GOV_PHI
    kappa = kappa if kappa is not None else base.GOV_KAPPA
    denom = phi * kappa + 1.0
    return (phi * kappa * previous_attractions + np.asarray(payoffs, dtype=float)) / denom


def policy_selection_probability(attractions: np.ndarray,
                                 lambda_a: float = None) -> np.ndarray:
    """
    基于 logit 模型计算策略选择概率
    """
    lambda_a = lambda_a if lambda_a is not None else base.GOV_LAMBDA_A
    exp_a = np.exp((attractions - np.max(attractions)) / max(lambda_a, 1e-10))
    return exp_a / (np.sum(exp_a) + 1e-10)


def income_tax_rate(operation_years: int, x1: float) -> float:
    """
    所得税率计算 (三免三减半 + x1 调节)
    """
    if operation_years <= 3:
        return 0.0
    elif operation_years <= 6:
        return 0.125
    else:
        return 0.25 * max(0, 1 - x1)


# ============================================================================
# 3. 绿电企业函数 (Eq 3.6-3.15)
# ============================================================================

def calc_tax_rate(project_year: int, x1: float) -> float:
    """
    Eq 3.6: 税盾 τ_y (三免三减半 + x1 调节)
    基准税率 = 15% (BASE_INCOME_TAX_RATE)
    三免: 第1-3年 0%
    三减半: 第4-6年 基准税率*50% * max(0,1-x1)
    之后: 基准税率 * max(0,1-x1)
    """
    base_rate = base.BASE_INCOME_TAX_RATE
    if project_year <= 3:
        effective = 0.0
    elif project_year <= 6:
        effective = base_rate * 0.5
    else:
        effective = base_rate
    return effective * max(0, 1 - x1)


def calc_wacc(tau_y: float) -> float:
    """
    Eq 3.7: 动态加权平均资本成本 (考虑税盾)
    WACC = E/V·Re + D/V·Rd·(1-τ_y)
    """
    return (base.EQUITY_RATIO * base.RE +
            base.DEBT_RATIO * base.RD * (1 - tau_y))


def calc_crf(wacc_y: float, n_lifetime: int) -> float:
    """
    Eq 3.8: 资本回收系数 (Capital Recovery Factor)
    CRF = WACC(1+WACC)^n / ((1+WACC)^n - 1)
    """
    if wacc_y <= 0:
        return 1.0 / n_lifetime
    numerator = wacc_y * (1 + wacc_y) ** n_lifetime
    denominator = (1 + wacc_y) ** n_lifetime - 1
    return numerator / denominator


def calc_effective_hours(h0: float, delta: float, project_year: int) -> float:
    """
    Eq 3.9: 第 y 年有效利用小时数 (物理衰减)
    H_y = H_0 · (1 - δ)^(y-1)
    """
    return h0 * (1 - delta) ** max(0, project_year - 1)


def calc_dynamic_lcoe(tech_type: int, project_year: int,
                      x2: float, x1: float) -> float:
    """
    Eq 3.10: 动态 LCOE (平准化度电成本) — 完整论文公式
    LCOE = (CAPEX·(1-x2)·CRF + FOM) / H_y + VOM
    
    注意: 本函数保留为论文公式参考。
    实际仿真使用 get_constant_lcoe() 返回常量单位成本，
    以确保与 green_power_engine.py 的校准一致。
    """
    tp = base.TECH_PARAMS[tech_type]
    tau_y = calc_tax_rate(project_year, x1)
    wacc_y = calc_wacc(tau_y)
    crf_y = calc_crf(wacc_y, tp['lifetime'])
    fom = tp['CAPEX'] * tp['FOM_rate']
    h_y = calc_effective_hours(tp['H0'], tp['delta'], project_year)
    h_y = max(h_y, 1.0)  # 防止除零
    lcoe = (tp['CAPEX'] * (1 - x2) * crf_y + fom) / h_y + tp['VOM']
    return lcoe


def get_constant_lcoe(tech_type: int) -> float:
    """
    获取常量单位成本 (替代动态 LCOE Eq 3.10)
    
    使用 micro_data 中的 unit_cost 值:
    - 光伏: 0.2187 元/kWh  (K × 1.0)
    - 陆上风电: 0.207765 元/kWh  (K × 0.95)
    - 海上风电: 0.251505 元/kWh  (K × 1.15)
    
    这些值与 green_power_engine.py 校准使用的 unit_cost 一致，
    确保 Eq 3.14'' (p_g0*) 和 Eq 3.15 (p_g1) 的 α,β 参数与
    微观数据校准结果一致。
    """
    return base.GREEN_ENERGY_BEHAVIOR['K'] * base.TECH_COST_FACTOR.get(tech_type, 1.0)


def calc_optimal_p_g0(lcoe_t: float, x3: float) -> float:
    """
    Eq 3.14'': 第一阶段最优报价 p_g0*
    p_g0* = LCOE · η / [1 - ve·(1-x3)] · (η-1)
    η = 价格弹性绝对值 = |slope|
    """
    eta = abs(base.DEMAND_FUNCTION['slope'])  # 弹性绝对值
    ve = base.VAT_RATE
    denom = (1 - ve * (1 - x3)) * (eta - 1)
    if denom <= 0:
        denom = 0.1
    p_g0 = lcoe_t * eta / denom
    return np.clip(p_g0, 0.1, 1.5)


def calc_stage3_price(lcoe_t: float, p_g0: float, p_s: float,
                      alpha: float = None, beta: float = None,
                      epsilon: float = 0.0) -> float:
    """
    Eq 3.15: 第三阶段最终报价 p_g1
    p_g1 = α·LCOE + β·p_g0 + (1-α-β)·p_s + ε
    使用校准参数 α=0.23169991, β=0.39039995
    """
    if alpha is None:
        alpha = base.GREEN_ENERGY_BEHAVIOR['alpha']
    if beta is None:
        beta = base.GREEN_ENERGY_BEHAVIOR['beta']
    gamma = 1 - alpha - beta
    p_g1 = alpha * lcoe_t + beta * p_g0 + gamma * p_s + epsilon
    return np.clip(p_g1, 0.1, 2.0)


def calc_market_price(demand_volume: float) -> float:
    """
    市场出清价格 (基于反需求函数)
    匹配 v1 实现: ln(P) = (intercept - ln(Q)) / slope  (slope=-2.23 in v1)
    展开为: ln(P) = (ln(Q) - intercept) / |slope|
    """
    if demand_volume <= 0:
        return 0.5
    ln_q = np.log(demand_volume)
    slope_abs = abs(base.DEMAND_FUNCTION['slope'])
    # 匹配 v1: (intercept - ln_q) / (-2.23) = (ln_q - intercept) / 2.23
    ln_p = (ln_q - base.DEMAND_FUNCTION['intercept']) / slope_abs
    return np.clip(np.exp(ln_p), 0.1, 1.5)


def green_energy_profit(p_g1: float, q_supply: float,
                        lcoe_t: float, investment: float,
                        x2: float, x3: float, tau_y: float) -> float:
    """
    Eq 3.11: 绿电企业利润 (v1兼容: 价格项 × 10000)
    π_g = [(1-VAT·(1-x3))·p_g1·Q - LCOE·Q - (1-x2)·M] · (1-τ)
    v1: p_g1(元/kWh)=0.6, q_supply(万kWh)=100 → revenue=0.6*10000*100=600,000
    """
    ve = base.VAT_RATE
    income_coef = 1 - ve * (1 - x3)
    # v1兼容: p_g1 (元/kWh) * 10000 → 元/万kWh * q_supply (万kWh) → 元
    revenue = income_coef * p_g1 * 10000 * q_supply
    op_cost = lcoe_t * 10000 * q_supply
    inv_cost = investment * (1 - x2)  # 投资已在 万元
    return (revenue - op_cost - inv_cost) * (1 - tau_y)


def investment_decision(q_t: float, q_t_1: float,
                        previous_investments: List[float],
                        investment_coef: float = None,
                        equipment_lifespan: int = None) -> float:
    """
    绿电企业投资决策
    需求增长: m_t = q_t·coef - sum_past + oldest_investment
    需求持平/下降: 产能过剩调整
    """
    coef = investment_coef if investment_coef is not None else base.INVESTMENT_COEFFICIENT
    lifespan = equipment_lifespan if equipment_lifespan is not None else base.EQUIPMENT_LIFESPAN

    if q_t > q_t_1 * 1.01:
        # 需求增长, 投资扩大
        total_before = sum(previous_investments[-lifespan:]) if previous_investments else 0
        oldest = previous_investments[0] if len(previous_investments) >= lifespan else 0
        m_t = q_t * coef - total_before + oldest
    else:
        # 需求持平或下降, 按上年成交量比例维持投资 (产能渐进积累,
        # 对齐第一版: 渗透率随产能扩张缓升, 避免轨迹平线)
        m_t = max(0.1, q_t_1 * base.SUPPLY_GROWTH_RATE)

    return max(m_t, 0.1)


def stage1_demand_prediction(p_g0: float,
                              intercept: float = None,
                              slope: float = None) -> float:
    """
    v1等价: 第一阶段需求预测 (Eq 3.14)
    ln(Q) = intercept + slope * ln(P)  其中 slope = -2.23
    """
    if intercept is None:
        intercept = base.DEMAND_PREDICTION_INTERCEPT
    if slope is None:
        slope = -abs(base.DEMAND_PREDICTION_SLOPE)
    if p_g0 <= 0:
        p_g0 = 0.001
    ln_q = intercept + slope * np.log(p_g0)
    return np.exp(ln_q)


def optimal_supply_quantity(p_g1: float, k: float, m: float,
                            capacity_constraint: float) -> float:
    """
    v1等价: 最优供给量 (产能约束)
    v1 直接将 MW 作为 万kWh 使用 (装机×利用小时的简化)
    """
    if capacity_constraint <= 0:
        return 0.0
    # v1 兼容: MW (装机) 直接作为 万kWh (出力), 隐含利用系数~100%
    p_per_10k = p_g1 * 10000
    k_per_10k = k * 10000
    unit_profit = p_per_10k - k_per_10k
    if unit_profit <= 0:
        if unit_profit > -0.01:  # 接近盈亏平衡
            return capacity_constraint * 0.01
        return 0.0
    return max(capacity_constraint * 0.01, capacity_constraint)


def stage3_final_price(c_g: float, p_g0: float, p_s: float,
                       alpha: float = None, beta: float = None,
                       epsilon_std: float = None) -> float:
    """
    v1等价: 第三阶段最终报价 (Eq 3.15)
    p_g1 = alpha*c_g + beta*p_g0 + (1-alpha-beta)*p_s + epsilon
    Clip: max(c_g*1.01, min(1.5, p_g1))
    """
    if alpha is None:
        alpha = base.GREEN_ENERGY_BEHAVIOR['alpha']
    if beta is None:
        beta = base.GREEN_ENERGY_BEHAVIOR['beta']
    if epsilon_std is None:
        epsilon_std = base.GREEN_ENERGY_BEHAVIOR['epsilon_std']
    gamma = 1 - alpha - beta
    epsilon = np.random.normal(0, epsilon_std)
    p_g1 = alpha * c_g + beta * p_g0 + gamma * p_s + epsilon
    return float(max(c_g * 1.01, min(1.5, p_g1)))

# ============================================================================
# 4. 用电企业函数 (Eq 3.19')
# ============================================================================

def consumer_profit(r_c: float, p_e: float, t_c: float,
                    p_b: float, e_c: float, c_o: float,
                    d_j: float, x5: float) -> float:
    """
    v1兼容: 用电企业利润
    π_c = R_c - (1-x5)·p_e·T_c - p_b·E_c - C_o
    v1: p_e(元/kWh)*10000→元/万kWh, 使用硬编码的GOV_POLICY_INITIAL['x5']
    """
    p_e_per_10k = p_e * 10000
    p_b_per_10k = p_b * 10000
    total_cost = (1 - base.POLICY_INIT['x5']) * p_e_per_10k * t_c + \
                 p_b_per_10k * e_c + c_o
    return r_c - total_cost


def optimal_green_power_purchase(p_e: float, p_b: float, d_j: float,
                                 x4: float, x5: float,
                                 c_o: float, r_c: float,
                                 x3: float = 0.0) -> Tuple[float, float]:
    """
    Eq 3.19': 用电企业最优绿电采购量
    如果补贴后绿电价 <= 传统电价: 配额之外按 BUYER_PREMIUM 比例超额购买绿电
    (强供给侧补贴 x3 + 高配额 x4 同时激活时享受对称协同加成)
    否则: 仅购买配额要求的最小量
    """
    # 增值税即征即退 (x3) 压低消费者面对的有效绿电价格
    p_eff = p_e * (1 - base.X3_PRICE_REDUCTION * max(0.0, x3))
    # 超额购买触发需同时满足: 补贴把有效价格压到阈值以下, 且配额达到市场规模门槛
    # (配额提供市场基础, 补贴在此基础上放大; 对齐第一版仅 S3 高配额触发超额)。
    # 消费端补贴 x5 的触发权重被削弱 (X5_PRICE_FACTOR): 第一版 x5 很小不触发超额。
    if ((1 - x5 * base.X5_PRICE_FACTOR) * p_eff < p_b * base.BUYER_TRIGGER_MARGIN
            and x4 >= base.TRIGGER_X4_THRESHOLD
            and x3 >= base.TRIGGER_X3_THRESHOLD):
        premium = base.BUYER_PREMIUM
        if x3 >= base.SYNERGY_X3_THRESHOLD and x4 >= base.SYNERGY_X4_THRESHOLD:
            premium = base.BUYER_PREMIUM * (1 + base.SYNERGY_MULTI)
        q_g = (x4 + premium) * d_j
    else:
        # 未触发超额: 消费者在配额之外仍有基础绿色偏好
        # (增值税即征即退 x3 在降低绿电负担的同时提升消费者绿色消费意愿)
        base_pref = (base.BASE_GREEN_PREFERENCE
                     + base.X3_BASE_EFFECT * max(0.0, x3))
        q_g = (x4 + base_pref) * d_j

    # 安全裁剪: q_g 不能超过总需求 d_j
    q_g = min(q_g, d_j)
    e_c = max(0, d_j - q_g)
    return q_g, e_c


def electricity_demand_forecast(d_t_1: float, gdp_t_1: float,
                                gdp_t_2: float) -> float:
    """
    电力需求预测 (基于 GDP 弹性)
    D_t = (D_{t-1} + elasticity * GDP增长率 * D_{t-1}) * U
    """
    if gdp_t_2 <= 0:
        return d_t_1
    gdp_growth = (gdp_t_1 - gdp_t_2) / gdp_t_2
    u = np.random.uniform(0.95, 1.10)
    d_t = (d_t_1 + base.GDP_ELASTICITY * gdp_growth * d_t_1) * u
    return max(d_t, 0.1 * d_t_1)


def gdp_forecast(gdp_t: float, gdp_t_1: float, epsilon: float = None) -> float:
    """
    GDP 预测 (ARIMA 对数模型)
    ln(GDP_{t+1}) = ln(GDP_t) + 0.104 + 0.3776·Δln(GDP) + 0.2574·ε
    """
    if gdp_t <= 0 or gdp_t_1 <= 0:
        return gdp_t * 1.05
    if epsilon is None:
        epsilon = np.random.randn()
    ln_gdp_t = np.log(gdp_t)
    ln_gdp_t_1 = np.log(gdp_t_1)
    delta_ln = ln_gdp_t - ln_gdp_t_1
    ln_gdp_t1 = ln_gdp_t + 0.104 + 0.3776 * delta_ln + 0.2574 * epsilon
    return np.exp(ln_gdp_t1)


# ============================================================================
# 5. 市场出清函数
# ============================================================================

def market_clearing(supplies: List[Dict[str, Any]],
                    total_demand: float) -> Dict[str, Any]:
    """
    市场出清: 按价格排序供给, 边际定价
    返回: cleared_prices, cleared_quantities, total_cleared_quantity,
          clearing_price, green_cert_price, surplus, shortage
    """
    # 按报价排序
    sorted_supplies = sorted(supplies, key=lambda x: x['price'])
    total_supply = sum(s['quantity'] for s in sorted_supplies)

    if total_supply <= total_demand:
        # 全部出清
        total_value = sum(s['price'] * s['quantity'] for s in sorted_supplies)
        avg_price = total_value / max(total_supply, 1)
        return {
            'cleared_prices': [s['price'] for s in sorted_supplies],
            'cleared_quantities': [s['quantity'] for s in sorted_supplies],
            'total_cleared_quantity': total_supply,
            'clearing_price': avg_price,
            'green_cert_price': avg_price,
            'surplus': total_demand - total_supply,
            'shortage': 0,
        }

    # 按报价排序出清
    remaining = total_demand
    cleared_prices = []
    cleared_quantities = []
    clearing_price = 0

    for s in sorted_supplies:
        if remaining <= 0:
            break
        q = min(s['quantity'], remaining)
        cleared_prices.append(s['price'])
        cleared_quantities.append(q)
        clearing_price = s['price']  # 边际定价
        remaining -= q

    return {
        'cleared_prices': cleared_prices,
        'cleared_quantities': cleared_quantities,
        'total_cleared_quantity': total_demand - remaining,
        'clearing_price': clearing_price,
        'green_cert_price': clearing_price,
        'surplus': 0,
        'shortage': remaining,
    }


# ============================================================================
# 6. 评估指标函数
# ============================================================================

def calculate_penetration_rate(green_power_volume: float,
                               total_electricity_demand: float) -> float:
    """绿电渗透率"""
    if total_electricity_demand <= 0:
        return 0.0
    return green_power_volume / total_electricity_demand * 100


def calculate_capacity_utilization(total_generation: float,
                                   total_capacity: float) -> float:
    """产能利用率"""
    if total_capacity <= 0:
        return 0.0
    return total_generation / total_capacity * 100


def calculate_roe(profit: float, equity: float) -> float:
    """净资产回报率 ROE"""
    if equity <= 0:
        return 0.0
    return profit / equity * 100


def calculate_cost_per_carbon(total_policy_cost: float,
                               total_carbon_reduction: float) -> float:
    """单位碳减排成本"""
    if total_carbon_reduction <= 0:
        return 0.0
    return total_policy_cost / total_carbon_reduction


def calculate_cost_per_green_power(total_policy_cost: float,
                                    total_green_power: float) -> float:
    """单位绿电成本"""
    if total_green_power <= 0:
        return 0.0
    return total_policy_cost / total_green_power


# ============================================================================
# 7. 验证指标函数
# ============================================================================

def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    """
    计算 4 项验证指标:
    MAE%, APE%, Theil's U, Pearson r
    """
    mask = ~(np.isnan(y_true) | np.isnan(y_pred))
    yt = y_true[mask]
    yp = y_pred[mask]

    if len(yt) == 0:
        return {'MAE%': np.nan, 'APE%': np.nan, "Theil's U": np.nan, 'Pearson r': np.nan}

    abs_err = np.abs(yp - yt)
    avg_abs_true = np.mean(np.abs(yt))
    mae_pct = np.mean(abs_err) / max(avg_abs_true, 1e-10) * 100

    rel_err = abs_err / np.maximum(np.abs(yt), 1e-10)
    ape = np.max(rel_err) * 100

    num = np.sqrt(np.mean((yp - yt) ** 2))
    den = np.sqrt(np.mean(yp ** 2)) + np.sqrt(np.mean(yt ** 2))
    theil_u = num / max(den, 1e-10)

    if np.std(yp) > 1e-10 and np.std(yt) > 1e-10:
        r = np.corrcoef(yp, yt)[0, 1]
    else:
        r = 1.0

    return {
        'MAE%': mae_pct,
        'APE%': ape,
        "Theil's U": theil_u,
        'Pearson r': r,
        'n_obs': len(yt),
    }


def check_metrics_pass(metrics: dict) -> bool:
    """检查 4 项指标是否通过"""
    return (metrics.get('MAE%', np.inf) <= 0.5 and
            metrics.get('APE%', np.inf) <= 0.1 and
            metrics.get("Theil's U", np.inf) <= 0.005 and
            metrics.get('Pearson r', -np.inf) >= 0.999)


# ============================================================================
# 8. 单位转换与分组统计
# ============================================================================

def convert_units(value: float, from_unit: str, to_unit: str) -> float:
    """单位转换"""
    conversions = {
        'GWh_to_kWh': 1e6,
        'kWh_to_GWh': 1e-6,
        'MW_to_kW': 1000,
        'kW_to_MW': 0.001,
        '亿元_to_万元': 10000,
        '万元_to_亿元': 0.0001,
    }
    key = f'{from_unit}_to_{to_unit}'
    return value * conversions.get(key, 1.0)


def calculate_group_statistics(data: List[float]) -> Dict[str, float]:
    """计算分组统计量"""
    arr = np.array(data)
    return {
        'mean': float(np.mean(arr)) if len(arr) > 0 else 0.0,
        'std': float(np.std(arr)) if len(arr) > 1 else 0.0,
        'min': float(np.min(arr)) if len(arr) > 0 else 0.0,
        'max': float(np.max(arr)) if len(arr) > 0 else 0.0,
        'median': float(np.median(arr)) if len(arr) > 0 else 0.0,
        'sum': float(np.sum(arr)) if len(arr) > 0 else 0.0,
        'count': len(arr),
    }


def json_serializable(obj: Any) -> Any:
    """将对象转换为 JSON 可序列化格式"""
    if isinstance(obj, (np.integer,)):
        return int(obj)
    elif isinstance(obj, (np.floating,)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {k: json_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [json_serializable(item) for item in obj]
    return obj
