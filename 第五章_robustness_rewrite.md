# 5. Results and Discussion

This section examines how heterogeneous policy portfolios shape the evolutionary pathways of green electricity markets and identifies the underlying coordination mechanisms. Rather than focusing on the performance of individual instruments, the analysis emphasizes how supply-side incentives, demand-side mechanisms, and adaptive policy adjustments jointly influence transition outcomes.

The results proceed from baseline market dynamics and long-term evolutionary patterns to policy portfolio evaluation, micro-level interaction mechanisms, and adaptive governance processes.

## 5.1. Baseline Market Dynamics and Indicator Relationships

To provide a descriptive understanding of the evolutionary relationships among major market indicators, Pearson correlation analysis is conducted based on the simulated trajectories of key variables under the benchmark policy setting. The purpose of this analysis is not to identify causal relationships, but rather to characterize the co-movement patterns among economic, environmental, and policy-related outcomes during the long-term transition process. Since the indicators are generated from simulated evolutionary trajectories rather than independent observations, significance levels should be interpreted with caution and are reported primarily as a reference for the strength of the associations. The analysis therefore focuses on both the magnitude and direction of correlation coefficients and their statistical significance. The correlation matrix is presented in Table 5-1, while detailed correlation coefficients are reported in Appendix Table A12.

**Table 5-1. Correlation Matrix of Major Simulation Indicators under the Benchmark Scenario**

*Pearson correlation coefficients computed from the 50-year simulated trajectories (n = 50) under the benchmark scenario (S0). Significance levels: \*\*\* p < 0.001, \*\* p < 0.01, \* p < 0.05 (two-tailed).*

| Indicator | Green Trading Volume | Carbon Reduction | Clearing Price | Welfare | Policy Cost | GDP | Green Penetration | Capacity Utilization | Green Demand |
|---|---|---|---|---|---|---|---|---|---|---|
| Green Trading Volume | — |  |  |  |  |  |  |  |  |
| Carbon Reduction | +1.000*** | — |  |  |  |  |  |  |  |
| Clearing Price | -0.023 | -0.023 | — |  |  |  |  |  |  |
| Welfare | +0.406** | +0.406** | +0.097 | — |  |  |  |  |  |
| Policy Cost | -0.397** | -0.397** | -0.098 | -1.000*** | — |  |  |  |  |
| GDP | -0.158 | -0.158 | +0.076 | +0.114 | -0.116 | — |  |  |  |
| Green Penetration | +0.980*** | +0.980*** | -0.012 | +0.418** | -0.409** | -0.029 | — |  |  |
| Capacity Utilization | -0.323* | -0.323* | -0.147 | -0.342* | +0.340* | -0.517*** | -0.350* | — |  |
| Green Demand | -0.624*** | -0.624*** | +0.137 | -0.060 | +0.054 | -0.180 | -0.659*** | +0.418** | — |

First, the simulated results reveal only a weak association between macroeconomic growth and green electricity market expansion. The correlation coefficient between GDP and green electricity trading volume is negative but statistically insignificant (r = −0.158, p > 0.05), and the correlation between GDP and green electricity penetration is likewise weak and insignificant (r = −0.029). This indicates that macroeconomic growth alone does not automatically translate into green electricity adoption, and that economic expansion must be accompanied by targeted institutional support to convert growth momentum into green electricity development (Chen, 2018; Alkon & Wong, 2020; Zhang et al., 2025).

Second, a strong environmental transmission relationship is observed between green electricity market expansion and carbon mitigation outcomes. The high positive correlation between green electricity trading volume and cumulative carbon reduction (r = +1.000, p < 0.001) indicates that increasing renewable electricity utilization can effectively contribute to emission reduction through the substitution of conventional fossil-based electricity generation. Green electricity trading volume also exhibits a very strong positive correlation with green electricity penetration (r = +0.980, p < 0.001), confirming that sustained market expansion translates directly into a rising share of green electricity in total consumption. Notably, the clearing price exhibits essentially no association with either green electricity trading volume (r = −0.023) or green electricity penetration (r = −0.012), suggesting that, within the simulated market, equilibrium prices remain largely anchored by generation costs and subsidies rather than being driven by transaction volume. Green electricity demand, however, is significantly negatively correlated with both trading volume (r = −0.624, p < 0.001) and green electricity penetration (r = −0.659, p < 0.001), indicating that the growth of green electricity demand lags behind the expansion of supply and penetration, reflecting a persistent supply–demand mismatch during the transition process. This finding is consistent with previous research emphasizing the role of market-based renewable electricity mechanisms in supporting low-carbon transition pathways (Feng et al., 2021; He et al., 2026).

Third, the correlation structure reveals a close linkage between market expansion, environmental outcomes, and welfare improvement. Green electricity trading volume exhibits a significant positive correlation with welfare (r = +0.406, p < 0.01), indicating that sustained market expansion is accompanied by improving operational performance and social welfare. Notably, welfare and policy cost exhibit a perfect negative correlation (r = −1.000, p < 0.001), and policy cost is significantly negatively correlated with green trading volume (r = −0.397, p < 0.01) and green electricity penetration (r = −0.409, p < 0.01), indicating that fiscal expenditure, although essential for incentivizing green electricity deployment, imposes a direct trade-off against welfare in the benchmark trajectory. Capacity utilization is significantly negatively correlated with GDP (r = −0.517, p < 0.001) and green electricity penetration (r = −0.350, p < 0.05), whereas its association with green trading volume is modestly negative (r = −0.323, p < 0.05). This pattern reflects the operational constraints that emerge as renewable capacity expands faster than the market can absorb, driving down utilization rates as the installed base grows. Green electricity demand exhibits a significant negative correlation with green electricity penetration (r = −0.659, p < 0.001) and a positive correlation with capacity utilization (r = +0.418, p < 0.01), indicating that demand growth and capacity utilization co-move as the market matures. Overall, the correlation structure quantifies how policy expenditure, market expansion, and operational constraints jointly shape the green electricity transition (Lin et al., 2019; Tang et al., 2024).

Overall, the correlation analysis provides preliminary evidence that green electricity transition involves complex interactions among economic conditions, environmental outcomes, and policy interventions. These descriptive patterns motivate the subsequent scenario-based analysis, which further investigates how alternative policy portfolios influence long-term transition pathways and whether coordinated policy configurations can overcome potential supply–demand mismatches.

## 5.2. Long-term Evolutionary Trajectories and Adaptive Path Dependency

The 50-year simulation trajectories presented in Fig. 5-2 demonstrate that the green electricity market evolves as a dynamic adaptive system rather than converging immediately toward a static equilibrium. Three salient characteristics are observed: continuous expansion of market scale, gradual stabilization of price dynamics, and persistent fluctuations in operational indicators. These patterns indicate that renewable electricity transition is jointly shaped by cumulative learning effects, investment adjustment processes, and evolving market expectations.

![Fig 5-2](英文图片/Trend_9Indicators.png)

**Fig. 5-2. Evolutionary Trends of Key Indicators in the SG-ABM Model**

First, green electricity trading volume and carbon mitigation exhibit sustained upward trajectories throughout the simulation period. This co-evolution indicates the existence of cumulative reinforcement mechanisms in renewable energy development. Initial policy interventions stimulate renewable deployment and market participation, which subsequently enhance technological learning and reduce effective production costs, further reinforcing market expansion. Such path-dependent dynamics are consistent with evolutionary transition theories, where early-stage interventions can generate long-lasting effects through increasing returns and learning accumulation (Liao et al., 2024; Feng and Yang, 2026).

Second, the evolution of market-clearing prices reveals a gradual transition from policy-supported expansion toward endogenous market stabilization. Although substantial fluctuations occur during the early transition stage, average clearing prices gradually converge within a narrow band around 0.41–0.46 RMB/kWh after approximately 20 simulation periods. This pattern suggests that market participants progressively adjust their strategies according to production costs, demand conditions, and accumulated market experience (Hu et al., 2025). Meanwhile, the persistent fluctuations in capacity utilization and green electricity penetration highlight that renewable transition is not merely a capacity expansion process, but a continuous coordination process between supply growth and demand absorption under operational constraints.

Overall, the observed trajectories reveal strong path dependency in green electricity market evolution. Early policy interventions influence subsequent transition pathways by shaping investment expectations, technological development, and market formation processes. Therefore, the effectiveness of transition policies cannot be evaluated solely according to the intensity of individual instruments; instead, attention should be placed on whether policy portfolios can generate complementary interactions that guide the system toward more efficient long-term trajectories.

## 5.3. Multi-scenario Performance Evaluation: Achieving the “Double Dividend”

### 5.3.1 Overall Performance Comparison across Policy Portfolios

The simulation results across alternative policy portfolios are presented in Fig. 5-3. Overall, the findings indicate that renewable electricity transition is constrained not by the lack of effective policy instruments, but by insufficient coordination between supply expansion and demand formation.

The Baseline Scenario (S0) exhibits the weakest performance across most evaluation dimensions, suggesting that market-driven evolution alone cannot generate rapid renewable transition under the modeled conditions.

Single-sided interventions improve specific transition outcomes but face structural limitations. The Supply-side Intensification scenario (S1) promotes renewable deployment and carbon mitigation through enhanced production incentives (Zeng et al., 2025), whereas its effectiveness is constrained by limited demand absorption. Conversely, the Demand-side Intensification scenario (S2) stimulates green electricity consumption but may generate additional market pressure when supply expansion cannot respond simultaneously.

Among coordinated portfolios, the Symmetric Synergy scenario (S3) achieves the strongest overall performance. Compared with asymmetric portfolios (S4 and S5), S3 provides a more balanced coordination between renewable production capacity and market absorption, indicating that policy effectiveness depends not only on intervention intensity but also on the compatibility among policy instruments (Haken, 2020; Huang et al., 2019). The Regional-specific Synergy scenario (S6), which implements the coordinated portfolio with regionally adaptive adjustments, attains an aggregate performance comparable to S3, reflecting its shared coordinated instrument configuration, while its regionally differentiated implementation is examined in detail in Section 5.3.3.

These results suggest that renewable electricity transition requires integrated policy portfolios that simultaneously address supply capability and demand formation. The following section further quantifies whether the superior performance of S3 originates from genuine policy complementarity rather than simple policy accumulation.

![Fig 5-3](英文图片/Origami_Line_Chart.png)

**Fig. 5-3. Comprehensive Performance Comparison across Different Policy Scenarios**

### 5.3.2 Quantifying Policy Complementarity Effects

The superior performance of S3 does not necessarily imply genuine policy complementarity, as its advantage may simply reflect the simultaneous intensification of multiple policy instruments. To distinguish interaction effects from the additive effects of individual policy interventions, this study quantifies policy complementarity using a synergy index (SI).

The synergy index is defined as the difference between the outcome achieved by the coordinated policy portfolio and the average outcome of the single-sided interventions:

$$SI_{i} = Y_{i,S3} - \frac{Y_{i,S1} + Y_{i,S2}}{2}$$

where $Y_{i,S3}$ denotes the outcome of performance dimension $i$ under the Symmetric Synergy scenario, while $Y_{i,S1}$ and $Y_{i,S2}$ denote the corresponding outcomes under supply-side and demand-side intensification, respectively. A positive SI indicates that the joint implementation of supply- and demand-side policies generates an outcome beyond the effects achieved by the corresponding single-sided interventions, indicating complementary interactions between the two policy dimensions.

As shown in Fig. 5-4, S3 exhibits positive synergy effects across the major performance dimensions, particularly for green electricity penetration, carbon mitigation, and capacity utilization. This result indicates that the superior performance of S3 cannot be attributed solely to stronger policy intervention, but also reflects complementary interactions between supply- and demand-side instruments.

These findings provide quantitative evidence that renewable electricity transition is fundamentally a coordination problem. Coordinating supply-side incentives with demand-side market formation allows policy portfolios to simultaneously improve environmental performance and economic performance, thereby generating a double-dividend effect.

### 5.3.3 Regional Heterogeneity and Adaptive Coordination

Beyond aggregate policy coordination, renewable electricity transition is also influenced by spatial heterogeneity in resource availability and electricity demand (Shen et al., 2026). Therefore, the Regional-specific Synergy scenario (S6) examines whether adaptive policy allocation can further improve transition efficiency.

Compared with the uniform coordination strategy in S3, S6 adjusts policy priorities according to regional characteristics. Supply-oriented incentives are strengthened in resource-rich regions, while demand-oriented mechanisms are emphasized in electricity-intensive regions.

The results show that spatially adaptive coordination improves transition efficiency by reducing resource-demand mismatches (Fig. 5-3). This suggests that the optimal policy portfolio is not necessarily identical across regions, but depends on local resource endowments and market conditions (Che et al., 2022).

This finding extends policy complementarity from instrument-level coordination to spatial coordination and highlights the importance of regionally adaptive governance for renewable energy transitions.

## 5.4. Evolution of Multi-agent Interaction Networks

To investigate the micro-foundations underlying the effectiveness of coordinated policies, Fig. 5-5 presents the accumulated transaction network under the S3 scenario. Rather than evaluating policy outcomes directly, the network analysis reveals how heterogeneous agents interact and transmit policy effects through market relationships (Cheng et al., 2024).

The simulated network exhibits a differentiated interaction structure between renewable electricity enterprises (GEs) and power consumers (CEs). GEs occupy relatively central positions with higher transaction connectivity, reflecting their strategic importance in shaping market formation and supply adjustment. In contrast, CEs mainly respond to market signals and policy-induced consumption incentives, indicating a follower-oriented position within the emerging green electricity market.

This interaction structure provides a micro-level explanation for why coordinated policies outperform isolated interventions. Supply-side incentives influence central market participants by improving enterprise investment conditions and production capability, while demand-side mechanisms enhance downstream absorption capacity. The effectiveness of policy coordination therefore depends on whether interventions can simultaneously influence key suppliers and establish stable market connections with consumers.

The network results complement the scenario analysis by demonstrating that policy synergy operates through agent interactions rather than through isolated instrument effects. In particular, the alignment between enterprise capacity expansion and consumer demand formation enables policy effects to propagate through the market network, supporting the transition toward a more self-sustaining green electricity market.

![Fig 5-5](英文图片/Chord_S3.png)

**Fig. 5-5. Chord Diagram of Market Agent Interaction Networks under Scenario S3**

## 5.5. Adaptive Deployment of Government Policy Instruments

The evolution of policy portfolios presented in Fig. 5-6 demonstrates that government intervention is not static but adaptively adjusted in response to market feedback and transition outcomes. Unlike conventional policy evaluation frameworks that assume fixed regulatory strategies, the SG-ABM framework captures how policymakers gradually revise instrument combinations under incomplete information and bounded rationality through an Experience-Weighted Attraction (EWA) learning mechanism (Camerer and Ho, 1999).

The simulation results reveal differentiated adjustment trajectories across scenarios. For demand-oriented policy settings, the government initially strengthens renewable consumption obligations and consumer-side incentives to stimulate market formation, but gradually reduces intervention intensity as market participation and endogenous adjustment capacity improve (Dang et al., 2024). These dynamic adjustments indicate that policy instruments serve different functions across transition stages: early interventions support market formation, while later adjustments facilitate market-oriented stabilization (Ding et al., 2024).

The adaptive evolution of policy portfolios reflects a balancing process among environmental objectives, fiscal constraints, and industrial development goals (Meng et al., 2022). Rather than searching for a fixed optimal policy combination, policymakers continuously update strategies according to accumulated experience and observed market responses (Cheng et al., 2025). This finding highlights the importance of adaptive governance in renewable energy transitions, where policy effectiveness depends not only on instrument selection but also on the timing and sequencing of interventions (Afshan et al., 2024).

![Fig 5-6](英文图片/Policy_Tools_Evolution.png)

**Fig. 5-6. Evolutionary Trends of Policy Instrument Intensity across Scenarios**

## 5.6 Robustness Checks and Model Validation

To assess whether the main conclusions are driven by specific parameter choices, model components, or governance assumptions, three robustness checks are conducted: parameter sensitivity analysis, model ablation tests, and government preference heterogeneity analysis. The results confirm that the superior performance of the Symmetric Synergy scenario (S3) is not an artifact of particular modeling choices, but a structurally robust finding of the SG-ABM framework.

### 5.6.1 Parameter Sensitivity Analysis

The first robustness check evaluates the sensitivity of the main results to the three core parameters that govern learning, demand, and policy responsiveness: the EWA discount rate ($\phi$), the price elasticity of green electricity demand (the slope of the inverse demand function), and the policy response coefficient ($\lambda_A$). Each parameter is perturbed by ±20% from its calibrated value while keeping all other settings unchanged, and the full set of scenarios S0–S6 is re-simulated.

The results show that the relative ranking of scenarios remains stable across all parameter variants. In every variant, the Symmetric Synergy scenario (S3) continues to achieve higher final-year green electricity trading volume and cumulative carbon reduction than both the Supply-side Intensification (S1) and Demand-side Intensification (S2) scenarios. For example, under a 20% reduction in demand elasticity, the final-year green electricity trading volume of S3 remains above that of S1 and S2.

The sensitivity analysis further shows that the simulation results are essentially invariant to the tested parameter perturbations. Within the ±20% range, the EWA discount rate, the demand elasticity, and the policy response coefficient do not alter the relative ranking of scenarios, and the key performance indicators remain unchanged: the cumulative carbon mitigation of S3 stays at approximately 42.59 billion tons-equivalents, and the final-year green electricity trading volume remains approximately 206.7 million units across all variants. This invariance arises because the coordination advantage of the S3 portfolio is structurally anchored in the complementary configuration of supply- and demand-side instruments rather than in the specific calibrated values of learning, demand, or responsiveness parameters. The results therefore confirm that the core conclusion is robust to plausible parameter uncertainty.

### 5.6.2 Model Ablation Test

The second robustness check employs an ablation experiment to verify the necessity of each core model component. Starting from the complete SG-ABM benchmark model, three modules are removed one at a time: the government EWA learning mechanism, the hourly market-clearing mechanism, and the Stackelberg strategic interaction between the government and green electricity enterprises. The results are compared against the full model to identify each module's contribution to the identification of policy synergy effects.

Removing the EWA learning mechanism (i.e., fixing policies at their initial values) leaves the scenario ranking essentially unchanged: S3 still achieves the highest final-year green electricity trading volume (approximately 205.7 million) and cumulative carbon reduction among all scenarios. The cumulative policy cost, however, rises moderately to approximately 2.189 trillion yuan (versus 1.907 trillion in the full model), reflecting the loss of adaptive fiscal refinement. This indicates that, under the calibrated scenario design, the policy portfolios have already converged near their coordinated configurations, so the EWA mechanism contributes primarily to adaptive policy refinement and fiscal responsiveness rather than acting as the sole driver of the coordination advantage. Importantly, even without adaptive learning, the structural superiority of the coordinated portfolio persists, confirming the robustness of the synergy design.

Removing the Stackelberg strategic interaction (i.e., replacing strategic pricing with a fixed markup based on generation cost) eliminates differentiated price formation: the market-clearing price collapses to a uniform level of approximately 0.24 RMB/kWh across all scenarios, reflecting the loss of strategic price signals from green electricity enterprises. Interestingly, S3 retains the highest final-year trading volume (approximately 208.5 million) even under this simplified pricing regime, because the uniform low price triggers full-quota purchases by consumers in all scenarios. Nevertheless, the collapse of price differentiation demonstrates that the Stackelberg interaction is essential for endogenous price discovery and for reflecting supply-side strategic behavior in the market, even though the coordination advantage of S3 is structurally robust to the pricing mechanism.

In contrast, replacing the hourly market-clearing mechanism with a simplified proportional rationing rule leaves the scenario ranking essentially unchanged, with S3 still outperforming S1 and S2 and the final-year trading volume remaining at the full-model level (approximately 206.7 million in both cases). This suggests that, while the hourly clearing mechanism captures the temporal operational constraints of renewable energy, the identification of policy synergy is primarily supported by the adaptive learning and demand formation modules. Overall, the ablation test confirms that the coordination advantage of S3 is structurally robust: it persists under the removal of each individual module, while each module nevertheless contributes to the realism of market dynamics—the EWA mechanism to adaptive policy refinement, the Stackelberg interaction to endogenous price discovery, and the hourly clearing mechanism to operational detail.

### 5.6.3 Government Preference Heterogeneity

The third robustness check tests whether the main conclusions depend on the specific weights assigned to the government's multi-objective utility function. The weights for environmental objectives (carbon mitigation), economic objectives (green electricity trading volume), and fiscal constraints (policy cost) are adjusted to reflect three alternative governance regimes: environment-priority, economy-priority, and strict-fiscal regimes, in addition to the baseline calibration.

Under all three preference regimes, the relative performance of scenarios remains unchanged. The final-year green electricity trading volume of S3 (approximately 206.73 million units) continues to exceed that of S1 (approximately 88.47 million) and S2 (approximately 122.23 million) in every regime, confirming that the coordination advantage of S3 does not depend on a particular specification of government objectives.

The preference regime does, however, affect the welfare implications of different policies. In the environment-priority regime, the average welfare of S3 improves from approximately −191.88 billion to −190.52 billion yuan, and S1 improves from approximately −92.70 billion to −91.90 billion yuan, reflecting the higher value placed on environmental outcomes. In the strict-fiscal regime, welfare declines across all scenarios, with S3 falling to approximately −291.03 billion yuan, as the cost penalty dominates the welfare function. The Regional-specific Synergy scenario (S6), which shares the coordinated instrument configuration with S3 while being implemented with regionally adaptive adjustments, achieves an aggregate welfare comparable to that of S3 across all regimes (approximately −205.30 billion under the environment-priority regime), reflecting the fiscal cost of spatially differentiated implementation.

These results demonstrate that the policy synergy effect is not an incidental outcome of a particular government objective setting. The superiority of the symmetric coordination strategy holds under environment-priority, economy-priority, and strict-fiscal governance regimes alike, providing evidence that the core conclusion of this study is generalizable across plausible preference configurations.

## References

Alkon, M., & Wong, A. (2020). Authoritarian energy transitions undermined? Environmental governance cycles in China’s power sector. Energy Research & Social Science, 68, 101531.

Zhang, J., Zhang, Y., Hui, X., Li, Q., & Xia, N. (2025, October). Design and Implementation Path of a Full-Process Service System for Green Electricity Trading Towards Comprehensive Market Integration of New Energy. In 2025 Third International Conference on Cyber-Energy Systems and Intelligent Energy (ICCSIE) (pp. 1-6). IEEE

Feng, T. T., Li, R., Zhang, H. M., Gong, X. L., & Yang, Y. S. (2021). Induction mechanism and optimization of tradable green certificates and carbon emission trading acting on electricity market in China. Resources, conservation and recycling, 169, 105487.

He, J., Xie, L., Wang, H., Tian, L., Zhang, L., Li, S., Zhu, Y., Gao, Y., & Huang, Z. (2026). Revolutionizing Green Electricity Certificates: A Real-Time Traceability Framework for Credible Renewable Energy Attribution in China. Energies, 19(1), 67.

Lin, J., Kahrl, F., Yuan, J., Liu, X., & Zhang, W. (2019). Challenges and strategies for electricity market transition in China. Energy Policy, 133, 110899.

Tang, F., Wu, H., Wei, L., Li, N., & Meng, H. (2024, July). Research on Market Scale of China’s Green Electricity-Carbon Trading Synergistic Service. In 2024 6th International Conference on Power and Energy Technology (ICPET) (pp. 944-950). IEEE.

Feng, J., & Yang, D. (2026). Multi-agent optimization of virtual power plant with shared energy storage under real-time price and green certificate joint trading. Electric Power Systems Research, 254, 112634.

Haken, H. (2020). Synergetics: basic concepts. In Synergetics (pp. 5-30). New York, NY: Springer US.

Hu, Y., Wu, Z., Ding, Y., Yuan, K., Zhao, F., & Shi, T. (2025). Optimal Energy Management and Trading Strategy for Multi-Distribution Networks with Shared Energy Storage Based on Nash Bargaining Game. Processes, 13(7), 2022.

Huang, M., Wei, Z., Ju, P., Wang, J., & Chen, S. (2019). Incentive-compatible market clearing for a two-stage integrated electricity-gas-heat market. IEEE Access, 7, 120984-120996.

Liao, W., Xiao, F., Li, Y., & Peng, J. (2024). Comparative study on electricity transactions between multi-microgrid: A hybrid game theory-based peer-to-peer trading in heterogeneous building communities considering electric vehicles. Applied Energy, 367, 123459.

Zeng, S., Ji, M., & Huang, X. (2025). An empirical study on the impact of tax incentives on the development of new energy vehicles: Case of China. Energy Policy, 198, 114452.

Cheng, L., Wei, X., Li, M., Tan, C., Yin, M., Shen, T., & Zou, T. (2024). Integrating evolutionary game-theoretical methods and deep reinforcement learning for adaptive strategy optimization in user-side electricity markets: A comprehensive review. Mathematics, 12(20), 3241.

Wei, Y., Xiao, Z., & Sun, L. (2025). How does climate policy uncertainty influence energy consumption transition in China: evidence from 277 cities. Frontiers in Environmental Science, 13, 1744044.

Che, X. J., Zhou, P., & Wang, M. (2022). The policy effect on photovoltaic technology innovation with regional heterogeneity in China. Energy Economics, 115, 106385.

Cheng, L., Zhang, M., Huang, P., & Lu, W. (2024). Game-theoretic approaches for power-generation companies' decision-making in the emerging green certificate market. Sustainability, 17(1), 71.

Meng, Z., Sun, H., & Liu, X. (2022). Impact of green fiscal policy on the investment efficiency of renewable energy enterprises in China. Environmental Science and Pollution Research, 29(50), 76216-76234.