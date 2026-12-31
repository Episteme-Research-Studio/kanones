# The two tables of measures, read from the same CSV files as the Python package.

.system_words <- c(attic = "attic", athenian = "attic", euboic = "attic", doric = "doric", samian = "samian",
                   olympic = "olympic", roman = "roman", aeginetan = "aeginetan", aiginetan = "aeginetan",
                   corinthian = "corinthian", chian = "chian", rhodian = "chian")

.extdata <- function(name) system.file("extdata", name, package = "kanones")

.read_table <- function(path) {
  utils::read.csv(path, colClasses = "character", check.names = FALSE, encoding = "UTF-8",
                  fileEncoding = "UTF-8-BOM", na.strings = character())
}

.built_in_standards <- function() .read_table(.extdata("standards.csv"))

.built_in_units <- function() {
  u <- .read_table(.extdata("units.csv"))
  u$factor_value <- vapply(u$factor, function(f) {
    p <- strsplit(f, "/", fixed = TRUE)[[1]]
    if (length(p) == 2) as.numeric(p[1]) / as.numeric(p[2]) else as.numeric(p[1])
  }, numeric(1), USE.NAMES = FALSE)
  u$power <- vapply(strsplit(u$of, "^", fixed = TRUE), function(p) if (length(p) == 2) as.integer(p[2]) else 1L,
                    integer(1))
  u
}

#' Read a table of standards
#'
#' A CSV with the columns system, dimension, low, high and source, giving the modern value
#' (in m, l or g) of a standard's base unit: the foot for lengths, the kotyle for Attic
#' volumes, the drachm or libra for weights. Its rows replace the built-in values; use it
#' with `kn_settings(standards = path)`.
#'
#' @param path The path of the CSV file.
#' @param base The standards to replace, by default the built-in ones.
#' @return A data frame of standards.
#' @examples
#' p <- tempfile(fileext = ".csv")
#' writeLines(c("system,dimension,low,high,source", "attic,length,0.308,0.308,Cuntz 1923"), p)
#' kn_read_standards(p)[1, ]
#' @export
kn_read_standards <- function(path, base = .built_in_standards()) {
  file <- basename(path)
  df <- .read_table(path)
  for (column in c("system", "dimension", "low", "high", "source")) {
    if (!column %in% names(df)) stop(file, ": missing column '", column, "'", call. = FALSE)
  }
  positive <- function(value, row, column) {
    v <- trimws(value)
    x <- suppressWarnings(as.numeric(v))
    if (is.na(x)) stop(file, ": row ", row, ", column '", column, "': '", value, "' is not a number", call. = FALSE)
    if (!(x > 0)) stop(file, ": row ", row, ", column '", column, "': must be above 0, not ", v, call. = FALSE)
    v
  }
  for (i in seq_len(nrow(df))) {
    row <- i + 1
    sys <- trimws(df$system[i])
    dim <- trimws(df$dimension[i])
    j <- which(base$system == sys & base$dimension == dim)
    if (!length(j)) stop(file, ": row ", row, ": no standard '", sys, "' for ", dim, call. = FALSE)
    low <- positive(df$low[i], row, "low")
    high <- positive(df$high[i], row, "high")
    if (as.numeric(high) < as.numeric(low))
      stop(file, ": row ", row, ": high ", high, " is below low ", low, call. = FALSE)
    source <- trimws(df$source[i])
    if (source == "")
      stop(file, ": row ", row, ", column 'source' is empty: say where the value comes from", call. = FALSE)
    base$low[j] <- low
    base$high[j] <- high
    base$source[j] <- source
    base$status[j] <- "given by the user"
  }
  base
}
