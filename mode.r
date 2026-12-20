args <- commandArgs(trailingOnly = TRUE)
library(jsonlite)
library(ggplot2)

df  <- fromJSON(args[1])
out <- args[2]
font <- "Noto Sans CJK TC"

df$mode <- factor(df$mode, levels = df$mode)

# 圖 1：工作學習與休閒興趣的分鐘數
minutes <- data.frame(
  mode    = rep(df$mode, 2),
  type    = factor(rep(c("工作與學習", "休閒與興趣"), each = nrow(df)),
                   levels = c("休閒與興趣", "工作與學習")),
  minutes = c(df$work_minutes, df$leisure_minutes)
)

p1 <- ggplot(minutes, aes(x = mode, y = minutes, fill = type)) +
  geom_col(width = 0.6) +
  geom_text(aes(label = minutes),
            position = position_stack(vjust = 0.5),
            color = "white", family = font) +
  scale_fill_manual(values = c("工作與學習" = "#4472C4",
                               "休閒與興趣" = "#299B80")) +
  labs(title = "三種模式的已安排時間", x = NULL, y = "分鐘", fill = NULL) +
  theme_minimal(base_family = font, base_size = 14)

ggsave(file.path(out, "minutes.png"), p1, width = 8, height = 4.5,
       dpi = 150, device = grDevices::png, type = "cairo")

# 圖 2：目標比例與實際比例
ratio <- data.frame(
  mode  = rep(df$mode, 2),
  type  = factor(rep(c("目標比例", "實際比例"), each = nrow(df)),
                 levels = c("目標比例", "實際比例")),
  ratio = c(df$target_ratio, df$actual_ratio)
)

p2 <- ggplot(ratio, aes(x = mode, y = ratio, fill = type)) +
  geom_col(position = position_dodge(width = 0.7), width = 0.6) +
  geom_text(aes(label = sprintf("%.1f%%", ratio)),
            position = position_dodge(width = 0.7),
            vjust = -0.4, family = font) +
  scale_fill_manual(values = c("目標比例" = "#939AA7",
                               "實際比例" = "#4472C4")) +
  scale_y_continuous(limits = c(0, 105)) +
  labs(title = "工作學習比例：目標 vs 實際", x = NULL,
       y = "工作學習比例（%）", fill = NULL) +
  theme_minimal(base_family = font, base_size = 14)

ggsave(file.path(out, "ratio.png"), p2, width = 8, height = 4.5,
       dpi = 150, device = grDevices::png, type = "cairo")
