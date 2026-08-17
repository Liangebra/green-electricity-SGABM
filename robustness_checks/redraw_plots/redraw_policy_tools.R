# redraw_policy_tools.R
# Redraw policy instrument evolution figure from REAL engine policy trajectories.
# English version only. Format preserved from template.
# Data: policy_data.csv (long format: scenario_id, year, policy_x1..policy_x5)

library(ggplot2)
library(dplyr)
library(tidyr)
library(readr)

data_file <- "C:/Users/12258/Desktop/绿电SGABM/英文第一次重构/robustness_checks/output/plot_data/policy_data.csv"
out_file  <- "C:/Users/12258/Desktop/绿电SGABM/英文第一次重构/英文图片/Policy_Tools_Evolution.png"

colors_8 <- c("#f57c6e", "#f2b56e", "#fbe79e", "#84c3b7", "#88d7da", "#71b8ed", "#b8aeea", "#f2a8da")

policy_tools <- list(
  list(col = "policy_x1", name_en = "Tax Incentive (x1)",   range_en = "(-0.5~2)"),
  list(col = "policy_x2", name_en = "Equip. Subsidy (x2)",  range_en = "(0~0.1)"),
  list(col = "policy_x3", name_en = "VAT Rebate (x3)",      range_en = "(-0.2~1.2)"),
  list(col = "policy_x4", name_en = "RPS Quota (x4)",       range_en = "(0.1~0.3)"),
  list(col = "policy_x5", name_en = "Consum. Subsidy (x5)", range_en = "(0~0.2)")
)
policy_cols <- sapply(policy_tools, function(x) x$col)

cat("Reading real policy data...\n")
policy_data <- read_csv(data_file, show_col_types = FALSE)
cat(sprintf("Policy data: %d rows\n", nrow(policy_data)))

scenario_labels <- c("S0" = "S0", "S1" = "S1", "S2" = "S2",
                     "S3" = "S3", "S4" = "S4", "S5" = "S5", "S6" = "S6")

tool_names <- sapply(policy_tools, function(x) x$name_en)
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
    name = "Scenario"
  ) +
  labs(x = "Simulation Year", y = NULL) +
  theme_minimal(base_size = 20) +
  theme(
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
cat("[OK] Policy tools figure ->", out_file, "\n")
