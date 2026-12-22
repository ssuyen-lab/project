args <- commandArgs(trailingOnly = TRUE)
library(jsonlite)
library(ggplot2)

d    <- fromJSON(args[1])          # 欄位：type, category, n
out  <- args[2]
font <- "Noto Sans CJK TC"
types  <- intersect(c("固定行程", "彈性任務", "生活活動"), d$type)
totals <- sort(tapply(d$n, d$category, sum))       # 最多的排最上面
d$category <- factor(d$category, levels = names(totals))
d$type     <- factor(d$type, levels = types)
sums <- data.frame(category = factor(names(totals), levels = names(totals)),
                   n = as.numeric(totals))
top <- max(sums$n)

p <- ggplot(d, aes(n, category)) +
  geom_col(aes(fill = type), width = 0.68, colour = "white", linewidth = 0.8,
           position = position_stack(reverse = TRUE)) +
  geom_text(data = sums, aes(label = paste0(n, " 項")), hjust = -0.2,
            family = font, size = 5.6, fontface = "bold", colour = "#33363A") +
  scale_fill_manual(values = c("固定行程"="#647A92", "彈性任務"="#A8767E",
                               "生活活動"="#627F6F")) +
  scale_x_continuous(limits = c(0, top * 1.18), expand = c(0, 0)) +
  labs(x = NULL, y = NULL, fill = NULL) +
  theme_minimal(base_family = font, base_size = 16) +
  theme(panel.grid = element_blank(), axis.text.x = element_blank(),
        axis.text.y = element_text(size = 17, colour = "#33363A"),
        legend.position = "top", legend.text = element_text(size = 16),
        plot.margin = margin(10, 20, 10, 10))

ggsave(file.path(out, "flow.png"), p, width = 9,
       height = 1.4 + 0.55 * length(totals), dpi = 300,
       device = grDevices::png, type = "cairo", bg = "white")
