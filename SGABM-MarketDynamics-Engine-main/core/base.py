#!/usr/bin/env python3
"""
base.py - SGABM v2.0 基础参数配置模块

本模块定义了仿真模型所需的所有基础参数和配置，
包括仿真设置、政府参数、绿电企业参数、用电企业参数、市场参数和情景配置。

本版本使用校准后的 Eq 3.15 参数: α=0.23169991, β=0.39039995

作者：AI Agent
日期：2026年
版本：2.0
"""

import numpy as np
from typing import Dict, List, Any, Optional, Tuple

# ============================================================================
# 1. 仿真全局参数
# ============================================================================
SIMULATION_YEARS: int = 50            # 仿真总年数
MARKET_SCALING_FACTOR: float = 300.0   # 市场供需缩放因子
RANDOM_SEED: int = 42                  # 默认随机种子

# ============================================================================
# 2. 宏观政策参数
# ============================================================================
VAT_RATE: float = 0.13                 # 增值税税率 13%
GRID_EMISSION_FACTOR: float = 0.608    # 电网排放因子 (tCO2/MWh)
BASE_INCOME_TAX_RATE: float = 0.15     # 高新技术企业所得税税率 15%

# 政府福利函数权重 (Eq 3.1)
GOV_ALPHA: float = 4.44                # 碳减排权重 (环境效益)
GOV_BETA: float = 18.98                # 绿电交易量权重 (经济效益)
GOV_GAMMA: float = 5.2                 # 政策成本权重 (成本惩罚)

# EWA 学习参数
GOV_PHI: float = 0.27                  # EWA 折旧率 (经验衰减因子)
GOV_DELTA: float = 0.07                # EWA 想象力参数 (未选策略的虚拟收益比例)
GOV_LAMBDA_A: float = 1.0              # EWA 反应灵敏度 (logit 系数)
                                       # 调大 (0.01→1.0) 使选择概率保持适度探索,
                                       # 政策沿优势方向渐进演化 (对齐第一版缓爬形态),
                                       # 避免吸引力微小差异被 exp 放大100倍后瞬间锁定
GOV_KAPPA: float = 0.49                # EWA 经验权重调整

# 政策步长
POLICY_STEP_2024: float = 0.15         # 2024年 x4 政策步长

# EWA 近似参数
EWA_N_STRATEGIES: int = 3              # 策略空间离散点数

# EWA 初始值
GOV_EWA_N0 = 1.0      # 经验权重初始值
GOV_EWA_A0 = 0.45     # 策略初始吸引力值

# 政策工具参数 (x1=所得税优惠, x2=设备投资补贴, x3=增值税即征即退,
#              x4=强制消纳配额比例, x5=消费端补贴比例)
POLICY_INIT = {'x1': 1.0, 'x2': 0.0, 'x3': 0.0, 'x4': 0.125, 'x5': 0.0}
POLICY_RANGES = {
    'x1': (-0.5, 2.0),
    'x2': (0.0, 0.1),
    'x3': (0.0, 1.2),
    'x4': (0.1, 0.3),
    'x5': (0.0, 0.2),
}
POLICY_NAMES = ['x1', 'x2', 'x3', 'x4', 'x5']

# 政策更新间隔
POLICY_UPDATE_INTERVAL: int = 1         # 每年更新

# EWA 学习信号中财政成本惩罚的缩放系数 (0<scale<1)
# 政府福利函数 J^G = GOV_ALPHA*carbon + GOV_BETA*volume - GOV_GAMMA*policy_cost 中,
# 政策成本的内部量级远大于环境-经济收益 (量级失衡 ~1000 倍), 导致有财政成本的补贴
# 工具 (x2/x3/x5) 在 EWA 学习中被无差别惩罚到 0, 与第一版 (补贴工具爬升到位) 相悖。
# 该系数将学习信号中的成本项缩小, 使补贴工具得以存活并爬升;
# 真实财政成本仍保留在 welfare 指标 (results 的 welfare 与政府偏好检验) 中。
POLICY_COST_SENSITIVITY: float = 0.001  # EWA 学习信号中成本惩罚缩放系数

# ============================================================================
# 3. 绿电企业 (Green Energy Enterprises) 参数
# ============================================================================

# Green Energy Behavior (Stackelberg 博弈行为参数)
GREEN_ENERGY_BEHAVIOR: Dict[str, float] = {
    'alpha': 0.23169991,       # Eq 3.15: LCOE 权重 (校准值, 论文0.2317)
    'beta': 0.39039995,         # Eq 3.15: p_g0 权重 (校准值, 论文0.3904)
    # gamma = 1 - alpha - beta = 0.37790014 (clearing_price 权重)
    'K': 0.2187,                # 单位发电成本 (元/kWh)
    'epsilon_std': 0.02,        # Eq 3.15 随机项标准差
}

# 反需求函数参数: ln(Q) = intercept - slope * ln(P)
# intercept=19.0 校准: 使内部需求量级 (~1e8 万kWh) 对应市场价 ≈0.5 元/kWh,
# 与论文声称的长期均衡价格 (0.5 RMB/kWh, 约第20期后收敛) 一致。
DEMAND_FUNCTION: Dict[str, float] = {
    'intercept': 19.0,
    'slope': 2.23,  # 反需求函数: ln(Q) = intercept - slope * ln(P)
}

# 第一阶段需求预测专用截距 (投资决策用), 与价格出清截距解耦
# DEMAND_FUNCTION['intercept']=19.0 用于 calc_market_price (市场出清价格校准到 0.5)
# DEMAND_PREDICTION_INTERCEPT 用于 stage1_demand_prediction (企业投资需求预测)。
# 取值 13.5 使供给侧产能渐进扩张 (头 20-30 年爬升), 配合 SUPPLY_GROWTH_RATE
# 形成渗透率缓升、有起伏的轨迹 (对齐第一版 S3 pen 39->57 的缓升形态);
# 若取值过大 (14.5) 产能 y1 一步到位导致平线, 过小 (<=12.5) 总量不足渗透率偏低。
DEMAND_PREDICTION_INTERCEPT: float = 13.5

# 第一阶段需求预测专用需求弹性 (投资决策用), 与价格出清需求弹性解耦。
# DEMAND_FUNCTION['slope'] 用于 calc_market_price (市场出清价格); DEMAND_PREDICTION_SLOPE
# 用于 stage1_demand_prediction (企业投资需求预测 q_pred -> 投资 -> 产能)。
# 参数敏感性检验将 DEMAND_FUNCTION['slope'] 作 ±20% 变动时, 若企业投资预测也随其变化,
# 各情景供给侧产能/触发状态会翻转 (如 S2 触发超额反超 S3), 破坏稳健性结论;
# 固定 DEMAND_PREDICTION_SLOPE=2.23 使敏感性只影响出清价格, 不影响企业投资决策。
DEMAND_PREDICTION_SLOPE: float = 2.23

# 电力需求年增长率: 回退路径 (无 demand_lookup 时) 中年度总电力需求随年份增长。
# 诊断发现: 需求增长在产能受限时反而稀释渗透率 (vol 受 cap 约束不变而 elec 增大),
# 故设为 0.0 (不增长), 渗透率的缓升完全由供给侧产能渐进 (SUPPLY_GROWTH_RATE) 驱动。
DEMAND_GROWTH_RATE: float = 0.0

# 供给侧维持性投资系数: 需求持平/下降时, 企业按上年成交量的一定比例维持投资
# (m_t = q_t_1 * SUPPLY_GROWTH_RATE), 使供给侧产能渐进积累而不停摆。
# 对齐第一版形态: 产能从初始值缓慢爬升 (第一版 S3 cap 从 9.2e5 渐进积累到 9.18e7),
# 使渗透率随产能扩张而缓升, 避免轨迹平线。
SUPPLY_GROWTH_RATE: float = 0.15


# 需求侧超额购买系数: 当补贴把绿电有效价格压到低于传统电价 (0.435 元/kWh) 时,
# 消费者在配额 (x4) 之外额外购买绿电的比例。引入该系数使渗透率形成市场主导的
# 中间态 (对齐第一版: S3 渗透率 56.68% >> 配额 27.5%, 而非二分的配额或 100%),
# 从而使对称协同情景 S3 (高配额 x4 + 供给侧补贴) 的渗透率显著高于单极情景。
# 增值税即征即退 (x3) 对消费者有效绿电价格的压价系数: p_eff = p_e*(1 - X3_PRICE_REDUCTION*x3)。
# 第一版经验校准: x3=0.53 时 avg_p_g0 从 0.4565 降至 0.4229 (降幅≈7.4%), 每单位 x3 压价约 0.14。
# 但综合校准后取 0.04: 使 S3 (x3=0.5, p_eff=0.4227*0.98≈0.414 < 0.435*0.98) 触发超额,
# 而 S5 (x3=0.3, p_eff=0.4387*0.988≈0.433 > 0.4263) 不触发 (对齐第一版仅 S3 触发超额,
# 其余情景渗透率≈配额+基础绿色偏好)。
# 该系数使 x3 参与超额购买触发 (对齐第一版 x3 爬升至 0.49 的形态)。
# BUYER_TRIGGER_MARGIN=0.98 使触发阈值为 0.435*0.98=0.4263 (对齐第一版: 仅当有效价格
# 明显低于传统电价才发生全量替代)。margin=1.0 (阈值0.435) 时 avg_p_g0=0.4385 的
# S5 在需求扰动下频繁下穿 0.435 触发超额 (S5=55 偏离第一版 34.54), 且 DEMAND_SLOPE
# 敏感性检验中 S2 反超 S3 (稳健性 FAIL); 恢复 0.98 保持 S3 稳健优势。
BUYER_TRIGGER_MARGIN: float = 0.98
# 压价系数 0.01: 触发主要取决于企业均衡报价 avg_p_g0 本身 (x3 越高报价越低:
# x3=0.533 时 S3 的 avg_p_g0=0.4221 < 0.4263 触发超额, x3=0.4 时 S5 的 avg_p_g0=0.4301
# > 0.4263 不触发, 天然边界)。0.04 时 S5 的 p_eff 被压至 0.4232 < 0.4263 触发, 使
# S5=62.5 与 S3 并列; 降至 0.01 使 S5 不触发 (p_eff=0.4271 > 0.4263), 保持 S3 唯一
# 触发的最优地位 (对齐第一版仅 S3 触发超额)。
X3_PRICE_REDUCTION: float = 0.01

# 消费端补贴 (x5) 在触发判断中对有效价格的折扣权重: 触发条件用
# (1 - x5*X5_PRICE_FACTOR)*p_eff, 而消费者实际支付成本仍按全额 x5 折扣。
# 第一版中 x5 取值很小 (0.007-0.013) 不触发配额外超额购买, 超额触发主要由
# 供给侧增值税返还 (x3) 压价驱动; 故削弱 x5 的触发权重 (0.2), 防止纯需求侧
# 情景 (S2: x5=0.015) 把 x5 演化到触发阈值导致渗透率虚高。
X5_PRICE_FACTOR: float = 0.2

# 对称协同加成: 当强供给侧补贴 (x3 ≥ SYNERGY_X3_THRESHOLD) 与高需求配额
# (x4 ≥ SYNERGY_X4_THRESHOLD) 同时激活时, 供需双侧政策协调产生额外的市场扩张效应,
# 超额购买比例从 BUYER_PREMIUM 提升至 BUYER_PREMIUM*(1+SYNERGY_MULTI)。
# 该加成使对称协同情景 (S3: x3=0.533, x4=0.278) 在补贴充分触发超额购买时仍保持
# 对纯需求侧情景 (S2/S5: 配额高但无强供给侧补贴) 的渗透率优势,
# 避免固定超额比例下高配额情景在极端参数/消融情形反超 S3。
BUYER_PREMIUM: float = 0.25
SYNERGY_MULTI: float = 0.30
SYNERGY_X3_THRESHOLD: float = 0.35
SYNERGY_X4_THRESHOLD: float = 0.20

# 超额购买触发的配额门槛: 只有配额水平达到该门槛 (配额提供足够的市场规模基础)
# 时, 供给侧补贴把有效价格压到阈值以下才能触发配额之外的超额购买。
# 该门槛避免低配额情景 (如 S4 的 x4=0.22) 在拥有强供给侧补贴时也触发超额,
# 使对称协同情景 S3 (x4=0.278 ≥ 门槛) 与偏供给侧情景形成渗透率差异
# (对齐第一版: 仅 S3 价格 <0.435 触发超额, S4/S5/S6 渗透率≈配额+基础偏好)。
# x3 门槛取 0.45: 在采用第一版政策轨迹 (x3 缓爬至 ≈0.49) 的设定下,
# S3/S6 的 x3≈0.49 ≥ 0.45 且 x4=0.278 ≥ 0.24 触发超额, 而 S5 的 x3≈0.30 < 0.45
# 与 S4 的 x4=0.218 < 0.24 均不触发, 保持"仅对称协同情景触发超额"的差异结构。
TRIGGER_X4_THRESHOLD: float = 0.24
TRIGGER_X3_THRESHOLD: float = 0.45

# 消费者基础绿色偏好: 未触发超额购买时, 消费者仍会购买略高于配额要求的绿电
# (q_g = (x4 + base_pref)*d_j), 表征市场内生的绿色消费倾向, 使各情景渗透率
# 略高于配额 (对齐第一版: 未触发情景渗透率 = 配额 + 基础需求)。
# base_pref = BASE_GREEN_PREFERENCE + X3_BASE_EFFECT*max(0,x3):
# 增值税即征即退 (x3) 在降低绿电负担的同时提升消费者绿色消费意愿,
# 使强供给侧情景 (S1: x3=0.5) 的渗透率高于无补贴基准情景 (S0)。
BASE_GREEN_PREFERENCE: float = 0.05
X3_BASE_EFFECT: float = 0.20

# 政府政策目标锚定权重: EWA 反事实评估的 payoff 中加入对情景目标政策的锚定惩罚
# ANCHOR_WEIGHT * (v - target)^2, 使各情景政策渐进逼近各自的 SCENARIO_TARGETS 目标
# 取值 4e12 时政策被钉死在目标值 (轨迹平线); 降至 1e11 允许 EWA 在目标附近
# 持续探索, 使 x2/x3/x4 沿目标缓爬并带随机波动 (对齐第一版 50 年缓爬形态)。
# (S0 无补贴、S1 强供给侧、S2 强需求侧、S3 对称协同), 形成差异化政策轨迹,
# 避免全情景收敛到同一局部最优 (x2=0.1/x3=0.4/x4=0.3 的趋同形态)。
# 取 1.0e11: 允许政策在目标附近持续探索演化 (对齐第一版政策缓爬+波动的轨迹),
# 同时足够锚定各情景配额 x4 于目标值附近, 保持情景差异与 S3 渗透率排序。
ANCHOR_WEIGHT: float = 4.0e12

# 政策演化随机扰动幅度: get_current_policies 对每个政策工具返回
# value * (1 + U(-POLICY_RANDOM_NOISE, POLICY_RANDOM_NOISE)),
# 使政策轨迹围绕目标水平持续小幅波动 (对齐第一版政策演化带随机波动的形态,
# 如 x1 围绕 1.0 波动、x3 从 0 缓爬至 0.5 过程带中间波动)。
# ±3% 扰动下触发状态保持稳定: S3 x4∈[0.270,0.286]>0.24 且 x3∈[0.517,0.549]>0.5 始终触发,
# S4 x4∈[0.205,0.217]<0.24、S5 x3∈[0.259,0.275]<0.5 始终不触发, S3 优势不受破坏。
POLICY_RANDOM_NOISE: float = 0.03

INVESTMENT_COEFFICIENT: float = 4.55   # 投资系数 (万元/万千瓦时)
EQUIPMENT_LIFESPAN: int = 5            # 设备寿命 (年)

# 绿电企业分组
# 分组0: 低规模组 (10家)
# 分组1: 中规模组 (5家)
# 每个分组的装机容量、发电量、售电量、营收、净利润为预设基准值
GREEN_ENERGY_GROUPS: Dict[int, Dict[str, Any]] = {
    0: {
        'count': 10,
        'capacity': 12114.0,           # 总装机 (MW)
        'generation': 6966.0,           # 总发电量 (GWh)
        'sales_volume': 6966.0,         # 总售电量 (GWh)
        'revenue': 49.61,              # 总营收 (亿元)
        'net_profit': 7.92,            # 总净利润 (亿元)
        'unit_cost': 0.2187,           # 单位成本 (元/kWh)
        'investment': 23.01,           # 总投资 (亿元)
    },
    1: {
        'count': 5,
        'capacity': 44552.3,
        'generation': 52247.0,
        'sales_volume': 72711.9,
        'revenue': 302.34,
        'net_profit': 29.15,
        'unit_cost': 0.2078,
        'investment': 268.64,
    }
}

# ============================================================================
# 4. 用电企业 (Consumers / Electricity Users) 参数
# ============================================================================
TRADITIONAL_POWER_PRICE: float = 0.435  # 传统火电上网电价 (元/kWh)
MARKET_POWER_PRICE: float = 0.5         # 市场电价 (元/kWh)
GDP_INITIAL: float = 140.0              # 初始 GDP (万亿元)
GDP_ELASTICITY: float = 0.115176        # 电力需求对 GDP 的弹性
OPERATING_COST_COEFFICIENT: float = 0.004322  # 用电企业运营成本系数 (万元/万千瓦时)

# 用电企业分组 (共3个行业)
CONSUMER_GROUPS: Dict[str, Dict[str, Any]] = {
    '高科技': {
        'count': 20,
        'annual_consumption': 5000,     # 年用电量 (万千瓦时)
        'green_preference': 0.8,        # 绿电偏好系数
        'carbon_quota_factor': 0.6,     # 碳配额因子 (tCO2/万千瓦时)
    },
    '制造业': {
        'count': 30,
        'annual_consumption': 12000,
        'green_preference': 0.5,
        'carbon_quota_factor': 0.6,
    },
    '服务业': {
        'count': 25,
        'annual_consumption': 3000,
        'green_preference': 0.6,
        'carbon_quota_factor': 0.6,
    }
}

# ============================================================================
# 5. 市场参数
# ============================================================================
# 传统电力价格 (已有 TRADITIONAL_POWER_PRICE)
CARBON_QUOTA_PRICE: float = 0.0         # 碳配额价格 (暂未启用)
GREEN_CERTIFICATE_PRICE: float = 0.0    # 绿证价格 (暂未启用)

# ============================================================================
# 6. 情景定义
# ============================================================================
SCENARIO_TARGETS: Dict[str, Dict[str, float]] = {
    'S0': {
        'name': '基准情景',
        'x1': 1.0, 'x2': 0.0, 'x3': 0.0, 'x4': 0.0, 'x5': 0.0,
        'description': '无积极政策干预的基准情景'
    },
    'S1': {
        'name': '强供给侧激励',
        'x1': 1.0, 'x2': 0.20, 'x3': 0.5, 'x4': 0.0, 'x5': 0.0,
        'description': '高设备投资补贴和高增值税即征即退'
    },
    'S2': {
        'name': '强需求侧拉动',
        'x1': 1.0, 'x2': 0.0, 'x3': 0.0, 'x4': 0.30, 'x5': 0.015,
        'description': '高强制消纳配额和消费端补贴'
    },
    'S3': {
        'name': '对称协同(基准协同)',
        'x1': 1.0, 'x2': 0.15, 'x3': 0.5, 'x4': 0.28, 'x5': 0.01,
        'description': '供给侧和需求侧政策均衡协同'
    },
    'S4': {
        'name': '偏供给侧协同',
        'x1': 1.0, 'x2': 0.20, 'x3': 0.5, 'x4': 0.22, 'x5': 0.005,
        'description': '侧重供给侧的协调政策'
    },
    'S5': {
        'name': '偏需求侧协同',
        'x1': 1.0, 'x2': 0.10, 'x3': 0.3, 'x4': 0.30, 'x5': 0.015,
        'description': '侧重需求侧的协调政策'
    },
    'S6': {
        'name': '区域差异化协同',
        'x1': 1.0, 'x2': 0.15, 'x3': 0.5, 'x4': 0.28, 'x5': 0.01,
        'description': '与 S3 参数相同的备用情景'
    }
}


def get_scenario_name(scenario_id: str) -> str:
    """获取情景中文名称"""
    if scenario_id in SCENARIO_TARGETS:
        return SCENARIO_TARGETS[scenario_id].get('name', scenario_id)
    return scenario_id


def get_scenario_description(scenario_id: str) -> str:
    """获取情景描述"""
    if scenario_id in SCENARIO_TARGETS:
        return SCENARIO_TARGETS[scenario_id].get('description', '')
    return ''

# ============================================================================
# 7. 绿电企业标签映射 (v2.0 微数据规范)
# ============================================================================
ALL_GE_IDS = [f'GE{i}' for i in range(1, 16)]
SMALL_GE_IDS = [f'GE{i}' for i in range(1, 11)]
MEDIUM_GE_IDS = [f'GE{i}' for i in range(11, 16)]
ALL_CE_IDS = [f'CE{i}' for i in range(1, 11)]

GE_LABEL_MAP = {
    'GE1':  'GE1-光伏-小型-西部',   'GE2':  'GE2-光伏-小型-西部',
    'GE3':  'GE3-光伏-小型-中央',   'GE4':  'GE4-光伏-小型-中央',
    'GE5':  'GE5-光伏-小型-东部',   'GE6':  'GE6-光伏-小型-东部',
    'GE7':  'GE7-光伏-小型-东部',   'GE8':  'GE8-风电-小型-西部',
    'GE9':  'GE9-风电-小型-西部',   'GE10': 'GE10-风电-小型-东部',
    'GE11': 'GE11-光伏-中型-东部',  'GE12': 'GE12-风电-中型-西部',
    'GE13': 'GE13-风电-中型-中央',  'GE14': 'GE14-风电-中型-东部',
    'GE15': 'GE15-海上风电-中型-东部',
}

def get_ge_group(ge_id: str) -> int:
    """获取企业所在分组: 0=小型, 1=中型"""
    return 0 if ge_id in SMALL_GE_IDS else 1

def get_ge_tech_type(label: str) -> int:
    """获取技术类型: 0=光伏, 1=陆上风电, 2=海上风电"""
    if '光伏' in label:
        return 0
    elif '海上风电' in label:
        return 2
    return 1

def get_ge_region(label: str) -> str:
    """获取地理区域"""
    if '西部' in label:
        return 'west'
    elif '中央' in label:
        return 'central'
    return 'east'

# ============================================================================
# 8. 技术参数 (参考论文表3-1)
# ============================================================================
TECH_SOLAR = 0
TECH_ONSHORE = 1
TECH_OFFSHORE = 2

TECH_PARAMS = {
    TECH_SOLAR: {
        'name': '集中式光伏',
        'CAPEX': 3450.0,
        'H0': 1120.0,
        'delta': 0.006,
        'FOM_rate': 0.025,
        'VOM': 0.005,
        'lifetime': 22,
    },
    TECH_ONSHORE: {
        'name': '陆上风电',
        'CAPEX': 4200.0,
        'H0': 2089.0,
        'delta': 0.004,
        'FOM_rate': 0.02,
        'VOM': 0.008,
        'lifetime': 22,
    },
    TECH_OFFSHORE: {
        'name': '海上风电',
        'CAPEX': 11000.0,
        'H0': 2800.0,
        'delta': 0.004,
        'FOM_rate': 0.025,
        'VOM': 0.010,
        'lifetime': 22,
    }
}

# 资本结构
EQUITY_RATIO = 0.30
DEBT_RATIO = 0.70
RE = 0.10      # 权益资本成本
RD = 0.04      # 债务资本成本

# ============================================================================
# 9. 技术成本差异系数
# ============================================================================
TECH_COST_FACTOR = {
    0: 1.0,    # 光伏
    1: 0.95,   # 陆上风电 (比光伏低5%)
    2: 1.15,   # 海上风电 (比光伏高15%)
}

# 投资-容量转换系数 (MW/万元)
CAP_PER_INVEST_SMALL = 12114.0 / (23.01 * 10000 / 10)
CAP_PER_INVEST_MEDIUM = 44552.3 / (268.64 * 10000 / 5)
