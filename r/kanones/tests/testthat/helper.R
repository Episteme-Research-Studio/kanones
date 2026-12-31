gold_path <- function() system.file("extdata", "gold.csv", package = "kanones")

one <- function(text, ...) kn_read(text, kn_settings(...))
