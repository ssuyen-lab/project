args <- commandArgs(trailingOnly = TRUE)
library(jsonlite)
library(ggplot2)

d    <- fromJSON(args[1])          # 欄位：type, category, n
out  <- args[2]
font <- "Noto Sans CJK TC"
cols <- c("工作"="#957352", "學習"="#647A92", "生活"="#9DB3BC", "健康"="#A9B996",
          "家務"="#C2AD94", "休閒"="#A8767E", "興趣"="#627F6F", "交通"="#C99A93")
extra <- setdiff(unique(d$category), names(cols))   # 自訂分類
if (length(extra))
  cols <- c(cols, setNames(rep_len(c("#7E9397", "#B09A78", "#8C8AA0", "#98A08A",
                                     "#B48E92", "#A5867E"), length(extra)), extra))

types  <- c("固定行程", "彈性任務", "生活活動")
totals <- sort(tapply(d$n, d$category, sum))       # 最多的排最上面
parts  <- sapply(names(totals), function(k) {
  x <- d[d$category == k, ]
  x <- x[order(match(x$type, types)), ]
  paste(paste(x$type, x$n), collapse = "、")
})
sums <- data.frame(category = factor(names(totals), levels = names(totals)),
                   n = as.numeric(totals), parts = parts)
top <- max(sums$n)

p <- ggplot(sums, aes(n, category)) +
  geom_col(aes(fill = category), width = 0.68) +
  geom_text(aes(label = paste0(n, " 項")), hjust = -0.2,
            family = font, size = 5.6, fontface = "bold", colour = "#33363A") +
  geom_text(aes(x = n + top * 0.16, label = paste0("（", parts, "）")), hjust = 0,
            family = font, size = 4.4, colour = "#6B6F75") +
  scale_fill_manual(values = cols) +
  scale_x_continuous(limits = c(0, top * 1.75), expand = c(0, 0)) +
  labs(x = NULL, y = NULL) +
  theme_minimal(base_family = font, base_size = 16) +
  theme(panel.grid = element_blank(), axis.text.x = element_blank(),
        axis.text.y = element_text(size = 13, colour = "#33363A"),
        legend.position = "none", plot.margin = margin(10, 20, 10, 10))

ggsave(file.path(out, "flow.png"), p, width = 9,
       height = 0.8 + 0.55 * length(totals), dpi = 300,
       device = grDevices::png, type = "cairo", bg = "white")
