args <- commandArgs(trailingOnly = TRUE)
library(jsonlite)
library(ggplot2)

d    <- fromJSON(args[1])
out  <- args[2]
font <- "Noto Sans CJK TC"
cols <- c("工作"="#957352", "學習"="#647A92", "休閒"="#A8767E", "興趣"="#627F6F",
          "生活"="#BCCBD1", "健康"="#C3CDB6", "家務"="#D8CBBB", "交通"="#DDBFBA")
extra <- setdiff(unique(d$任務類別), names(cols))   # 自訂分類
if (length(extra)) cols <- c(cols, setNames(rep_len(c("#A5867E", "#7E9397", "#B09A78", "#8C8AA0", "#98A08A", "#B48E92"), length(extra)), extra))

days <- sort(unique(d$日期))
d$x  <- match(d$日期, days)
d$y1 <- d$開始
d$y2 <- d$開始 + d$長度
week <- c("日", "一", "二", "三", "四", "五", "六")
day_labels <- paste0(format(as.Date(days), "%m/%d"), "（",
                     week[as.POSIXlt(as.Date(days))$wday + 1], "）")

# 色塊夠高才放文字，避免擠在一起
wrap <- function(x, n) vapply(x, function(s)
  paste(substring(s, seq(1, nchar(s), n), pmin(seq(n, nchar(s) + n - 1, n), nchar(s))),
        collapse = "\n"), "")
name <- sub("｜第[0-9]+天$", "", d$任務名稱)
big  <- d$長度 >= 1.5
d$label <- ifelse(big, paste0(wrap(name, 7), "\n", d$開始時間, "–", d$結束時間),
                  ifelse(d$長度 >= 0.5, name, ""))
d$ink <- ifelse(d$任務類別 %in% c("工作", "學習", "休閒", "興趣"), "white", "#3F4448")

lo <- floor(min(d$y1))
hi <- ceiling(max(d$y2))
n  <- length(days)

p <- ggplot(d) +
  annotate("rect", xmin = seq_len(n) - 0.48, xmax = seq_len(n) + 0.48,
           ymin = lo, ymax = hi, fill = "#F4F2EE") +
  geom_hline(yintercept = lo:hi, colour = "#E2DDD6", linewidth = 0.3) +
  geom_rect(aes(xmin = x - 0.45, xmax = x + 0.45, ymin = y1, ymax = y2,
                fill = 任務類別), colour = "white", linewidth = 0.8) +
  geom_text(aes(x, (y1 + y2) / 2, label = label, colour = ink),
            family = font, size = 3.4, lineheight = 0.95) +
  scale_colour_identity() +
  scale_fill_manual(values = cols) +
  scale_x_continuous(breaks = seq_len(n), labels = day_labels, position = "top",
                     limits = c(0.5, n + 0.5), expand = c(0, 0)) +
  scale_y_reverse(breaks = lo:hi, labels = sprintf("%02d:00", lo:hi),
                  expand = c(0, 0.1)) +
  labs(x = NULL, y = NULL, fill = NULL) +
  theme_minimal(base_family = font, base_size = 13) +
  theme(panel.grid = element_blank(), legend.position = "bottom",
        axis.text.x = element_text(face = "bold", colour = "#45484D"),
        axis.text.y = element_text(colour = "#8A8680"))

ggsave(file.path(out, "gantt.png"), p, width = if (n > 1) 12 else 6,
       height = max(7, (hi - lo) * 0.65), dpi = 160, bg = "white",
       device = grDevices::png, type = "cairo")
