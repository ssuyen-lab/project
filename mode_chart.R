args <- commandArgs(trailingOnly = TRUE)
library(jsonlite)
library(ggplot2)

inp  <- fromJSON(args[1])
out  <- args[2]
font <- "Noto Sans CJK TC"
cols <- c("工作"="#D1A15C", "學習"="#4472C4", "生活"="#68B5D2", "健康"="#55A868",
          "家務"="#A68B70", "休閒"="#8064A2", "興趣"="#299B80", "固定行程"="#939AA7")
mode_cols <- c("工作"="#4472C4", "平衡"="#D1A15C", "自由"="#299B80")

save_png <- function(p, name, w, h)
  ggsave(file.path(out, name), p, width = w, height = h, dpi = 160,
         device = grDevices::png, type = "cairo", bg = "white")

# 圖 1–3：各模式的 24 小時時鐘圖（極座標）
for (mode in inp$modes) {
  d <- inp$clock[inp$clock$mode == mode, ]
  p <- ggplot() +
    annotate("rect", xmin = 0, xmax = 24, ymin = 1, ymax = 2, fill = "#EDF0F4")
  if (length(d) && nrow(d) > 0)
    p <- p + geom_rect(data = d, aes(xmin = start, xmax = end, ymin = 1,
                       ymax = 2, fill = category), colour = "white")
  p <- p +
    annotate("text", x = 0, y = 0, label = paste0(mode, "模式"),
             family = font, size = 5.5, fontface = "bold") +
    coord_polar() +
    scale_x_continuous(limits = c(0, 24), breaks = seq(0, 21, 3),
                       labels = paste0(seq(0, 21, 3), "時")) +
    scale_y_continuous(limits = c(0, 2)) +
    scale_fill_manual(values = cols) +
    theme_void(base_family = font) +
    theme(axis.text.x = element_text(size = 11, colour = "#34465A"),
          legend.position = "none")
  save_png(p, paste0("clock_", match(mode, inp$modes), ".png"), 4, 4)
}

# 圖 4：統計指標分面比較
s <- inp$stats
s$mode <- factor(s$mode, levels = inp$modes)
s$metric <- factor(s$metric, levels = unique(s$metric))
p <- ggplot(s, aes(mode, value, colour = mode)) +
  geom_segment(aes(xend = mode, y = 0, yend = value), linewidth = 2) +
  geom_point(size = 5) +
  geom_text(aes(label = sprintf("%.0f", value)), vjust = -1.2,
            family = font, show.legend = FALSE) +
  facet_wrap(~metric, nrow = 1) +
  scale_colour_manual(values = mode_cols) +
  scale_y_continuous(limits = c(0, 118), breaks = seq(0, 100, 25)) +
  labs(x = NULL, y = "分數（0–100）", colour = NULL) +
  theme_minimal(base_family = font, base_size = 12) +
  theme(legend.position = "none", panel.grid.major.x = element_blank())
save_png(p, "stats.png", 12, 3.4)
