# Correlation Matrix of Key Indicators (S0 Benchmark)

This table reports Pearson correlation coefficients among the nine indicators discussed in Chapter 5.1, computed from the S0 benchmark scenario's 50-year simulated trajectories (n = 50 yearly observations). Significance stars are based on two-tailed p-values from `scipy.stats.pearsonr`:

- \*\*\* p < 0.001
- \*\* p < 0.01
- \* p < 0.05

| Indicator | Green Trading Volume | Carbon Reduction | Clearing Price | Welfare | Policy Cost | GDP | Green Penetration | Capacity Utilization | Green Demand |
|---|---|---|---|---|---|---|---|---|---|
| Green Trading Volume | +1.000 | +1.000*** | -0.023 | +0.406** | -0.397** | -0.158 | +0.980*** | -0.323* | -0.624*** |
| Carbon Reduction | +1.000*** | +1.000 | -0.023 | +0.406** | -0.397** | -0.158 | +0.980*** | -0.323* | -0.624*** |
| Clearing Price | -0.023 | -0.023 | +1.000 | +0.097 | -0.098 | +0.076 | -0.012 | -0.147 | +0.137 |
| Welfare | +0.406** | +0.406** | +0.097 | +1.000 | -1.000*** | +0.114 | +0.418** | -0.342* | -0.060 |
| Policy Cost | -0.397** | -0.397** | -0.098 | -1.000*** | +1.000 | -0.116 | -0.409** | +0.340* | +0.054 |
| GDP | -0.158 | -0.158 | +0.076 | +0.114 | -0.116 | +1.000 | -0.029 | -0.517*** | -0.180 |
| Green Penetration | +0.980*** | +0.980*** | -0.012 | +0.418** | -0.409** | -0.029 | +1.000 | -0.350* | -0.659*** |
| Capacity Utilization | -0.323* | -0.323* | -0.147 | -0.342* | +0.340* | -0.517*** | -0.350* | +1.000 | +0.418** |
| Green Demand | -0.624*** | -0.624*** | +0.137 | -0.060 | +0.054 | -0.180 | -0.659*** | +0.418** | +1.000 |

**Note:** n = 50 yearly observations from the benchmark (S0) 50-year simulated evolutionary trajectories. As noted in the chapter text, statistical significance tests are not emphasized because the observations are simulated evolutionary trajectories rather than independent samples.
