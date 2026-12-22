args <- commandArgs(trailingOnly = TRUE)
library(jsonlite)
library(ggplot2)

d    <- fromJSON(args[1])          # 欄位：type, category, n
out  <- args[2]
font <- "Noto Sans CJK TC"
cols <- c("工作"="#957352", "學習"="#647A92", "生活"="#BCCBD1", "健康"="#C3CDB6",
          "家務"="#D8CBBB", "休閒"="#A8767E", "興趣"="#627F6F", "交通"="#DDBFBA")
extra <- setdiff(unique(d$category), names(cols))   # 自訂分類
if (length(extra))
  cols <- c(cols, setNames(rep_len(c("#A5867E", "#7E9397", "#B09A78", "#8C8AA0",
                                     "#98A08A", "#B48E92"), length(extra)), extra))

types  <- intersect(c("固定行程", "彈性任務", "生活活動"), d$type)
totals <- tapply(d$n, d$category, sum)
# 依主要來源類型分組（組內由多到少），減少色帶交叉
main <- sapply(names(totals), function(k) {
  v <- sapply(types, function(y) sum(d$n[d$category == k & d$type == y]))
  which.max(v)
})
cats <- names(totals)[order(main, -totals)]
total  <- sum(d$n)
gap    <- total * 0.04

# 計算兩側節點的上下位置（整體垂直置中）
nodes <- function(keys, field) {
  n <- sapply(keys, function(k) sum(d$n[d[[field]] == k]))
  h <- total + gap * (length(keys) - 1)
  top <- h / 2 - c(0, head(cumsum(n + gap), -1))
  data.frame(key = keys, n = n, ymax = top, ymin = top - n)
}
left  <- nodes(types, "type")
right <- nodes(cats, "category")

# 色帶：用平滑曲線連接左右節點
d <- d[order(match(d$type, types), match(d$category, cats)), ]
used_l <- setNames(left$ymax, left$key)
used_r <- setNames(right$ymax, right$key)
t <- seq(0, 1, length.out = 60)
s <- t * t * (3 - 2 * t)
flows <- do.call(rbind, lapply(seq_len(nrow(d)), function(i) {
  a <- used_l[[d$type[i]]]
  b <- used_r[[d$category[i]]]
  used_l[[d$type[i]]]     <<- a - d$n[i]
  used_r[[d$category[i]]] <<- b - d$n[i]
  data.frame(id = i, category = d$category[i], x = 0.04 + 0.92 * t,
             ymax = a + (b - a) * s, ymin = a + (b - a) * s - d$n[i])
}))

p <- ggplot() +
  geom_ribbon(data = flows, aes(x, ymin = ymin, ymax = ymax, group = id,
              fill = category), alpha = 0.72) +
  geom_rect(data = left, aes(xmin = 0, xmax = 0.04, ymin = ymin, ymax = ymax),
            fill = "#5B6874") +
  geom_rect(data = right, aes(xmin = 0.96, xmax = 1, ymin = ymin, ymax = ymax,
            fill = key)) +
  geom_text(data = left, aes(-0.02, (ymin + ymax) / 2,
            label = paste0(key, "  ", n)), hjust = 1, family = font,
            size = 4.6, colour = "#45484D") +
  geom_text(data = right, aes(1.02, (ymin + ymax) / 2,
            label = paste0(key, "  ", n)), hjust = 0, family = font,
            size = 4.6, colour = "#45484D") +
  annotate("text", x = c(0.02, 0.98), y = max(left$ymax, right$ymax) + total * 0.09,
           label = c("項目類型", "生活分類"), family = font, size = 5,
           fontface = "bold", colour = "#5B6874") +
  scale_fill_manual(values = cols) +
  scale_x_continuous(limits = c(-0.24, 1.2)) +
  theme_void(base_family = font) +
  theme(legend.position = "none")

ggsave(file.path(out, "flow.png"), p, width = 9, height = 5.2, dpi = 180,
       device = grDevices::png, type = "cairo", bg = "white")

