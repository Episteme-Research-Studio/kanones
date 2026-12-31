gold_path <- function() system.file("extdata", "gold.csv", package = "terminus")

one <- function(text, ...) tm_read(text, tm_settings(...))
