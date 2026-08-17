# redraw_trends_3x3_zh.R
# Redraw 3x3 trends figure (9 indicators) from first-version plotting data.
# Chinese version. Format preserved from template.

library(ggplot2)
library(dplyr)
library(tidyr)
library(readr)

if (Sys.info()["sysname"] == "Windows") {
  windowsFonts(SimHei = windowsFont("SimHei"))
}
zh_family <- "SimHei"

# Paths (absolute)
data_file <- "C:/Users/12258/Desktop/绿电SGABM/英文第一次重构/画图数据/figure_data.csv"
out_file  <- "C:/Users/12258/Desktop/绿电SGABM/英文第一次重构/中文图/趋势图_九指标.png"

colors_8 <- c("#f57c6e", "#f2b56e", "#fbe79e", "#84c3b7", "#88d7da", "#71b8ed", "#b8aeea", "#f2a8da")

scenario_labels_zh <- c(
  "S0" = "基准", "S1" = "强供给侧", "S2" = "强需求侧",
  "S3" = "对称协同", "S4" = "偏供给侧", "S5" = "偏需求侧", "S6" = "区域差异化"
)

cat("Reading data...\n")
figure_data <- read_csv(data_file, show_col_types = FALSE)
cat(sprintf("Data: %d rows, %d cols\n", nrow(figure_data), ncol(figure_data)))

indicators <- list(
  list(col = "green_power_volume",     name_zh = "绿电成交量"),
  list(col = "carbon_reduction",       name_zh = "碳减排量"),
  list(col = "clearing_price",         name_zh = "出清价格"),
  list(col = "shadow_price",           name_zh = "影子价格"),
  list(col = "cumulative_policy_cost", name_zh = "累计政策成本"),
  list(col = "capacity_utilization",   name_zh = "产能利用率"),
  list(col = "green_penetration_rate", name_zh = "绿电渗透率"),
  list(col = "social_welfare",         name_zh = "社会福利"),
  list(col = "avg_roe",                name_zh = "绿电企业ROE")
)

plot_data <- figure_data %>%
  select(scenario_id, year,
         green_power_volume, carbon_reduction, clearing_price,
         shadow_price, cumulative_policy_cost, capacity_utilization,
         green_penetration_rate, social_welfare, avg_roe) %>%
  pivot_longer(cols = c(green_power_volume, carbon_reduction, clearing_price,
                        shadow_price, cumulative_policy_cost, capacity_utilization,
                        green_penetration_rate, social_welfare, avg_roe),
               names_to = "indicator",
               values_to = "value") %>%
  filter(!is.na(value))

indicator_names_zh <- sapply(indicators, function(x) x$name_zh)
names(indicator_names_zh) <- sapply(indicators, function(x) x$col)

plot_data$indicator_name <- factor(plot_data$indicator,
                                   levels = names(indicator_names_zh),
                                   labels = indicator_names_zh)

p_zh <- ggplot(plot_data, aes(x = year, y = value, color = scenario_id)) +
  geom_line(linewidth = 0.8) +
  geom_point(size = 1) +
  facet_wrap(~ indicator_name, scales = "free_y", ncol = 3) +
  scale_color_manual(
    values = setNames(colors_8[1:length(unique(plot_data$scenario_id))],
                      unique(plot_data$scenario_id)),
    labels = scenario_labels_zh,
    name = "情景"
  ) +
  labs(x = "仿真年份", y = "指标值") +
  theme_minimal(base_size = 20) +
  theme(
    text = element_text(family = zh_family),
    legend.position = "right",
    legend.title = element_text(size = 20, face = "bold"),
    legend.text = element_text(size = 16),
    axis.title = element_text(size = 20),
    axis.text = element_text(size = 14),
    strip.text = element_text(size = 24, face = "bold"),
    strip.background = element_rect(fill = "lightgray", color = NA),
    panel.grid.major = element_line(color = "gray90"),
    panel.grid.minor = element_blank(),
    panel.border = element_rect(color = "gray80", fill = NA),
    plot.background = element_rect(fill = "white", color = NA)
  ) +
  scale_x_continuous(breaks = seq(0, 50, by = 10)) +
  guides(color = guide_legend(override.aes = list(size = 3, linewidth = 2)))

ggsave(out_file, p_zh, width = 22, height = 16, dpi = 300)
cat("[OK] Chinese trends figure ->", out_file, "\n")
