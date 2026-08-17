# redraw_policy_tools_zh.R
# Redraw policy instrument evolution figure from REAL engine policy trajectories.
# Chinese version. Format preserved from template.
# Data: policy_data.csv (long format: scenario_id, year, policy_x1..policy_x5)

library(ggplot2)
library(dplyr)
library(tidyr)
library(readr)

if (Sys.info()["sysname"] == "Windows") {
  windowsFonts(SimHei = windowsFont("SimHei"))
}
zh_family <- "SimHei"

data_file <- "C:/Users/12258/Desktop/绿电SGABM/英文第一次重构/robustness_checks/output/plot_data/policy_data.csv"
out_file  <- "C:/Users/12258/Desktop/绿电SGABM/英文第一次重构/中文图/政策工具演化.png"

colors_8 <- c("#f57c6e", "#f2b56e", "#fbe79e", "#84c3b7", "#88d7da", "#71b8ed", "#b8aeea", "#f2a8da")

policy_tools <- list(
  list(col = "policy_x1", name_zh = "所得税优惠 (x1)"),
  list(col = "policy_x2", name_zh = "设备投资补贴 (x2)"),
  list(col = "policy_x3", name_zh = "增值税即征即退 (x3)"),
  list(col = "policy_x4", name_zh = "强制消纳配额 (x4)"),
  list(col = "policy_x5", name_zh = "消费端补贴 (x5)")
)
policy_cols <- sapply(policy_tools, function(x) x$col)

cat("Reading real policy data...\n")
policy_data <- read_csv(data_file, show_col_types = FALSE)
cat(sprintf("Policy data: %d rows\n", nrow(policy_data)))

scenario_labels <- c("S0" = "基准", "S1" = "强供给侧", "S2" = "强需求侧",
                     "S3" = "对称协同", "S4" = "偏供给侧", "S5" = "偏需求侧", "S6" = "区域差异化")

tool_names <- sapply(policy_tools, function(x) x$name_zh)
names(tool_names) <- policy_cols

# Apply the first-version NA constraints so each scenario only shows the
# instruments it actually employs (S0 baseline has no active instruments,
# S1 uses supply-side tools only, S2 uses demand-side tools only).
plot_data <- policy_data %>%
  mutate(
    policy_x1 = ifelse(scenario_id %in% c("S0", "S2"), NA_real_, policy_x1),
    policy_x2 = ifelse(scenario_id %in% c("S0", "S2"), NA_real_, policy_x2),
    policy_x3 = ifelse(scenario_id %in% c("S0", "S2"), NA_real_, policy_x3),
    policy_x4 = ifelse(scenario_id %in% c("S0", "S1"), NA_real_, policy_x4),
    policy_x5 = ifelse(scenario_id %in% c("S0", "S1"), NA_real_, policy_x5)
  ) %>%
  select(scenario_id, year, all_of(policy_cols)) %>%
  pivot_longer(cols = all_of(policy_cols), names_to = "policy_tool", values_to = "value") %>%
  filter(!is.na(value))

plot_data$tool_name <- factor(plot_data$policy_tool,
                              levels = names(tool_names),
                              labels = tool_names)

p <- ggplot(plot_data, aes(x = year, y = value, color = scenario_id)) +
  geom_line(linewidth = 0.9) +
  facet_wrap(~ tool_name, scales = "free_y", ncol = 5) +
  scale_color_manual(
    values = setNames(colors_8[1:7], c("S0","S1","S2","S3","S4","S5","S6")),
    labels = scenario_labels,
    name = "情景"
  ) +
  labs(x = "仿真年份", y = NULL) +
  theme_minimal(base_size = 20) +
  theme(
    text = element_text(family = zh_family),
    legend.position = "right",
    legend.title = element_text(size = 20, face = "bold"),
    legend.text = element_text(size = 16),
    axis.title = element_text(size = 20),
    axis.text = element_text(size = 14),
    strip.text = element_text(size = 18, face = "bold"),
    strip.background = element_rect(fill = "lightgray", color = NA),
    panel.grid.major = element_line(color = "gray90"),
    panel.grid.minor = element_blank(),
    panel.border = element_rect(color = "gray80", fill = NA),
    plot.background = element_rect(fill = "white", color = NA)
  ) +
  scale_x_continuous(breaks = seq(0, 50, by = 10)) +
  guides(color = guide_legend(override.aes = list(size = 2.5, linewidth = 2)))

ggsave(out_file, p, width = 35, height = 5.2, dpi = 300)
cat("[OK] Chinese policy tools figure ->", out_file, "\n")
