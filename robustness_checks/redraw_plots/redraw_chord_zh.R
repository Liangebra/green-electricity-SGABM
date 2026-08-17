# redraw_chord_zh.R
# Redraw chord diagrams (G + 15 GE + 10 CE nodes) from REAL engine flows.
# Chinese version. Format preserved from template.
# Data: chord_flows.csv (scenario_id, scenario_name, G_to_GE, G_to_CE, GE_to_CE) in yuan.

suppressPackageStartupMessages({
  if (!require("circlize")) install.packages("circlize", repos = "https://cran.r-project.org/")
  library(circlize)
})
library(readr)
library(dplyr)

if (Sys.info()["sysname"] == "Windows") {
  windowsFonts(SimHei = windowsFont("SimHei"))
}

flows_file <- "C:/Users/12258/Desktop/绿电SGABM/英文第一次重构/robustness_checks/output/plot_data/chord_flows.csv"
out_dir    <- "C:/Users/12258/Desktop/绿电SGABM/英文第一次重构/中文图"

cat("Reading real chord flows...\n")
flows <- read_csv(flows_file, show_col_types = FALSE)
print(as.data.frame(flows))

# Node definitions
nodes <- c("政府G", paste0("GE", 1:15), paste0("CE", 1:10))
n_nodes <- length(nodes)

ge_scale_weights <- c(rep(2, 5), rep(1, 10))
ge_scale_total <- sum(ge_scale_weights)

create_chord_matrix <- function(d) {
  mat <- matrix(0, nrow = n_nodes, ncol = n_nodes)
  rownames(mat) <- nodes
  colnames(mat) <- nodes

  set.seed(2024)
  if (d$G_to_GE > 0) {
    for (i in 1:15) {
      mat["政府G", paste0("GE", i)] <- d$G_to_GE * ge_scale_weights[i] / ge_scale_total
    }
  }

  if (d$G_to_CE > 0) {
    ce_weights <- runif(10, 0.5, 1.5)
    ce_weights <- ce_weights / sum(ce_weights)
    for (j in 1:10) {
      mat["政府G", paste0("CE", j)] <- d$G_to_CE * ce_weights[j]
    }
  }

  if (d$GE_to_CE > 0) {
    ge_out <- d$GE_to_CE * ge_scale_weights / ge_scale_total
    for (i in 1:15) {
      ce_w <- runif(10, 0.5, 1.5)
      ce_w <- ce_w / sum(ce_w)
      for (j in 1:10) {
        mat[paste0("GE", i), paste0("CE", j)] <- ge_out[i] * ce_w[j]
      }
    }
  }
  return(mat)
}

generate_chord_diagram <- function(scenario, mat) {
  filename <- file.path(out_dir, paste0("弦图_", scenario, ".png"))

  grid_col <- rep("grey", length(nodes))
  names(grid_col) <- nodes
  grid_col["政府G"] <- "#E41A1C"
  grid_col[grep("^GE", nodes)] <- "#4DAF4A"
  grid_col[grep("^CE", nodes)] <- "#377EB8"

  g_to_ge <- sum(mat["政府G", grep("^GE", colnames(mat))])
  g_to_ce <- sum(mat["政府G", grep("^CE", colnames(mat))])
  ge_to_ce <- sum(mat[grep("^GE", rownames(mat)), grep("^CE", colnames(mat))])

  status <- ifelse(ge_to_ce > g_to_ce, "OK", "FAIL")
  cat(sprintf("  %s: G->GE=%.2e  G->CE=%.2e  GE->CE=%.2e [%s]\n",
              scenario, g_to_ge, g_to_ce, ge_to_ce, status))

  png(filename, width = 1800, height = 1800, res = 150, bg = "white")

  circos.clear()
  circos.par(start.degree = 90, gap.degree = c(8, rep(2, 15), rep(2, 10)))

  chordDiagram(mat,
               grid.col = grid_col,
               transparency = 0.3,
               directional = 1,
               reduce = 0,
               direction.type = c("diffHeight", "arrows"),
               link.arr.type = "big.arrow",
               annotationTrack = c("grid"),
               preAllocateTracks = 1)

  circos.track(track.index = 1, panel.fun = function(x, y) {
    circos.text(CELL_META$xcenter, CELL_META$ylim[1], CELL_META$sector.index,
                facing = "inside", niceFacing = TRUE, adj = c(0.5, -0.5), cex = 1.8)
  }, bg.border = NA)

  dev.off()
  circos.clear()
  cat(sprintf("  Generated: %s\n", filename))
}

scenarios <- flows$scenario_id
cat("\nGenerating chord diagrams...\n")
for (sc in scenarios) {
  cat(sprintf("\n%s:\n", sc))
  d <- list(G_to_GE = flows$G_to_GE[flows$scenario_id == sc],
            G_to_CE = flows$G_to_CE[flows$scenario_id == sc],
            GE_to_CE = flows$GE_to_CE[flows$scenario_id == sc])
  mat <- create_chord_matrix(d)
  generate_chord_diagram(sc, mat)
}

cat("\nChord diagrams generated.\n")
