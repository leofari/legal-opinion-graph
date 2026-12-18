# Legal IR presentation charts
# Run this whole script in RStudio or with Rscript. Requires ggplot2.
# Edit the data or style below, then rerun. PNGs are saved in the from-r folder.

args <- commandArgs(trailingOnly = FALSE)
script_arg <- grep("^--file=", args, value = TRUE)
editor_path <- if (interactive() && requireNamespace("rstudioapi", quietly = TRUE) &&
                   rstudioapi::isAvailable()) rstudioapi::getSourceEditorContext()$path else ""
script_path <- if (length(script_arg)) sub("^--file=", "", script_arg[1]) else editor_path
if (!nzchar(script_path)) script_path <- tryCatch(sys.frame(1)$ofile, error = function(e) NULL)
output_dir <- file.path(if (length(script_path) && nzchar(script_path))
  dirname(normalizePath(script_path)) else getwd(), "from-r")
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

# Frozen presentation sample: 49 loaded cases versus 169 SLAPP Back California entries.
case_types <- data.frame(
  label = c("Business", "Alleged Misconduct", "Legal", "Property", "Housing",
            "Social Media", "Estate", "Media"),
  loaded = c(12, 9, 4, 8, 5, 3, 3, 1),
  total = c(38, 29, 29, 17, 16, 10, 9, 8)
)
decision_dates <- data.frame(
  label = c("Jan–Mar", "Apr–Jun", "Jul–Sep", "Oct–Dec"),
  loaded = c(12, 10, 8, 19),
  total = c(50, 36, 36, 47)
)
opinion_lengths <- data.frame(
  label = c("1–10 pages", "11–20 pages", "21–30 pages", "31–40 pages", "41+ pages"),
  loaded = c(5, 25, 14, 4, 1)
)
dismissals <- data.frame(
  label = c("Yes", "No", "Partial", "Unresolved"),
  loaded = c(18, 24, 7, 0),
  total = c(66, 80, 21, 2)
)
# API receipts for 46 completed Terra cases, excluding three earlier pilots.
extraction_costs <- data.frame(
  label = c("Under $0.50", "$0.50–$0.99", "$1.00–$1.49", "$1.50 or more"),
  loaded = c(16, 23, 4, 3)
)

library(ggplot2)

# Change the colors here to restyle all five charts.
loaded_color <- "#09716B"
other_color <- "#DCE7EC"
theme_set(theme_minimal(base_size = 16))

# Compare the loaded sample with the rest of the SLAPP Back dataset.
coverage_plot <- function(data, title, subtitle) {
  data$label <- factor(data$label, levels = rev(data$label))
  bars <- rbind(
    data.frame(label = data$label, cases = data$loaded, group = "Loaded in Neo4j"),
    data.frame(label = data$label, cases = data$total - data$loaded,
               group = "Other SLAPP Back entries")
  )
  bars$group <- factor(bars$group, levels = c("Other SLAPP Back entries", "Loaded in Neo4j"))

  ggplot(bars, aes(x = cases, y = label, fill = group)) +
    geom_col(width = 0.65) +
    geom_text(data = data, aes(x = total, y = label, label = paste(loaded, "/", total)),
              inherit.aes = FALSE, hjust = -0.15, size = 4.7) +
    scale_fill_manual(values = c("Loaded in Neo4j" = loaded_color,
                                 "Other SLAPP Back entries" = other_color),
                      breaks = c("Loaded in Neo4j", "Other SLAPP Back entries")) +
    scale_x_continuous(expand = expansion(mult = c(0, 0.19))) +
    labs(title = title, subtitle = subtitle, x = "Cases", y = NULL, fill = NULL) +
    theme(legend.position = "top", panel.grid.major.y = element_blank())
}

# Chart 1. Case types
case_type_plot <- coverage_plot(
  case_types, "What kinds of disputes are in the sample?",
  "Top eight SLAPP Back tags. Cases may have multiple tags."
)

# Chart 2. Decision dates
date_plot <- coverage_plot(
  decision_dates, "When were the decisions filed?",
  "Opinion filing dates by quarter in 2024"
)

# Chart 3. Opinion length
length_plot <- ggplot(opinion_lengths, aes(x = label, y = loaded)) +
  geom_col(fill = loaded_color, width = 0.65) +
  geom_text(aes(label = loaded), vjust = -0.5, size = 4.7) +
  scale_x_discrete(limits = opinion_lengths$label) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.14))) +
  labs(title = "How long are the opinions?",
       subtitle = "49 opinions  |  Mean 19.6 pages  |  Median 18  |  Range 8–49",
       x = "PDF length", y = "Cases")

# Chart 4. SLAPP Back dismissal outcomes
dismissal_plot <- coverage_plot(
  dismissals, "How did the anti-SLAPP challenges turn out?",
  "SLAPP Back’s “Dismissed?” classification"
)

# Chart 5. Extraction cost
cost_plot <- ggplot(extraction_costs, aes(x = label, y = loaded)) +
  geom_col(fill = loaded_color, width = 0.65) +
  geom_text(aes(label = loaded), vjust = -0.5, size = 4.7) +
  scale_x_discrete(limits = extraction_costs$label) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.14))) +
  labs(title = "What did a Terra extraction cost?",
       subtitle = "46 cases  |  Median $0.57  |  Mean $0.72  |  Total $33.01",
       x = "Estimated API cost per completed case (USD)", y = "Cases",
       caption = "Stage 2 and Stage 3 token receipts, including recorded retries.")

# Save the five plots. Run any plot name (for example, cost_plot) to preview it.
plots <- list(
  "01-case-types.png" = case_type_plot,
  "02-decision-dates.png" = date_plot,
  "03-opinion-length.png" = length_plot,
  "04-dismissal-outcomes.png" = dismissal_plot,
  "05-extraction-cost.png" = cost_plot
)
for (file in names(plots)) {
  ggsave(file.path(output_dir, file), plot = plots[[file]],
         width = 10, height = 5.625, dpi = 160, bg = "white")
}
if (interactive()) print(case_type_plot)
message("Charts saved in ", output_dir)
