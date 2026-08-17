# redraw_trends_3x3.R
# Redraw 3x3 trends figure (9 indicators) from real engine data.
# English version only (paper is in English). Format preserved from template.

library(ggplot2)
library(dplyr)
library(tidyr)
library(readr)

# Paths (absolute)
data_file <- "C:/Users/12258/Desktop/绿电SGABM/英文第一次重构/画图数据/figure_data.csv"
out_file  <- "C:/Users/12258/Desktop/绿电SGABM/英文第一次重构/英文图片/Trend_9Indicators.png"

colors_8 <- c("#f57c6e", "#f2b56e", "#fbe79e", "#84c3b7", "#88d7da", "#71b8ed", "#b8aeea", "#f2a8da")

scenario_labels_en <- c(
  "S0" = "S0", "S1" = "S1", "S2" = "S2",
  "S3" = "S3", "S4" = "S4", "S5" = "S5", "S6" = "S6"
)

cat("Reading data...\n")
figure_data <- read_csv(data_file, show_col_types = FALSE)
cat(sprintf("Data: %d rows, %d cols\n", nrow(figure_data), ncol(figure_data)))

indicators <- list(
  list(col = "green_power_volume",     name_en = "Green Power Volume",        unit_en = "10k kWh"),
  list(col = "carbon_reduction",       name_en = "Carbon Reduction",          unit_en = "tCO2"),
  list(col = "clearing_price",         name_en = "Clearing Price",            unit_en = "Yuan/kWh"),
  list(col = "shadow_price",           name_en = "Shadow Price",              unit_en = "Yuan/kWh"),
  list(col = "cumulative_policy_cost", name_en = "Cumulative Policy Cost",    unit_en = "10k Yuan"),
  list(col = "capacity_utilization",   name_en = "Capacity Utilization",      unit_en = "%"),
  list(col = "green_penetration_rate", name_en = "Green Penetration Rate",    unit_en = "%"),
  list(col = "social_welfare",         name_en = "Social Welfare",            unit_en = "10k Yuan"),
  list(col = "avg_roe",                name_en = "Green Power ROE",           unit_en = "%")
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

indicator_names_en <- sapply(indicators, function(x) x$name_en)
names(indicator_names_en) <- sapply(indicators, function(x) x$col)

plot_data$indicator_name <- factor(plot_data$indicator,
                                   levels = names(indicator_names_en),
                                   labels = indicator_names_en)

p_en <- ggplot(plot_data, aes(x = year, y = value, color = scenario_id)) +
  geom_line(linewidth = 0.8) +
  geom_point(size = 1) +
  facet_wrap(~ indicator_name, scales = "free_y", ncol = 3) +
  scale_color_manual(
    values = setNames(colors_8[1:length(unique(plot_data$scenario_id))],
                      unique(plot_data$scenario_id)),
    labels = scenario_labels_en,
    name = "Scenario"
  ) +
  labs(x = "Simulation Year", y = "Indicator Value") +
  theme_minimal(base_size = 20) +
  theme(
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

ggsave(out_file, p_en, width = 22, height = 16, dpi = 300)
cat("[OK] English trends figure ->", out_file, "\n")
