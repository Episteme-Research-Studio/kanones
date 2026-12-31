.studio <- "the built-in table of conventional dates"

.built_in <- data.frame(
  name = c("Geometric", "Archaic", "Classical", "Early Classical", "High Classical", "Late Classical",
           "Hellenistic", "Early Hellenistic", "Middle Hellenistic", "Late Hellenistic", "Augustan",
           "Julio-Claudian", "Flavian", "Trajanic", "Hadrianic", "Antonine", "Severan", "Roman Imperial"),
  start = c(-900, -700, -480, -480, -450, -400, -323, -323, -200, -100, -27, -27, 69, 98, 117, 138, 193, -27),
  end = c(-700, -480, -323, -450, -400, -323, -31, -200, -100, -31, 14, 68, 96, 117, 138, 192, 235, 284),
  source = .studio,
  stringsAsFactors = FALSE
)

.period_key <- function(name) sub("\\s+(?:period|era)$", "", kn_normalise(name), perl = TRUE)

.as_periods <- function(df) {
  df$key <- .period_key(df$name)
  df
}

#' Read a table of named periods
#'
#' A CSV with the columns name, start, end and source, in historical years (-480 for
#' 480 BC). Use it with `kn_settings(periods = path)` to replace the built-in table.
#'
#' @param path The path of the CSV file.
#' @return A data frame of periods.
#' @examples
#' p <- tempfile(fileext = ".csv")
#' writeLines(c("name,start,end,source", "Hekatomnid,-392,-334,Hornblower 1982"), p)
#' kn_read_periods(p)
#' @export
kn_read_periods <- function(path) {
  file <- basename(path)
  df <- utils::read.csv(path, colClasses = "character", check.names = FALSE, encoding = "UTF-8",
                        fileEncoding = "UTF-8-BOM", na.strings = character())
  for (column in c("name", "start", "end", "source")) {
    if (!column %in% names(df)) stop(file, ": missing column '", column, "'", call. = FALSE)
  }
  year <- function(value, row, column) {
    v <- trimws(value)
    if (!grepl("^-?[0-9]+$", v))
      stop("row ", row, ", column '", column, "': '", value, "' is not a whole year", call. = FALSE)
    if (as.numeric(v) == 0)
      stop("row ", row, ", column '", column, "': there is no year 0 (use -1 for 1 BC)", call. = FALSE)
    as.numeric(v)
  }
  seen <- character()
  starts <- ends <- numeric(nrow(df))
  for (i in seq_len(nrow(df))) {
    row <- i + 1
    name <- trimws(df$name[i])
    if (name == "") stop(file, ": row ", row, ", column 'name' is empty", call. = FALSE)
    if (trimws(df$source[i]) == "")
      stop(file, ": row ", row, ", column 'source' is empty: say where the dates come from", call. = FALSE)
    starts[i] <- year(df$start[i], row, "start")
    ends[i] <- year(df$end[i], row, "end")
    if (ends[i] < starts[i])
      stop(file, ": row ", row, ": end ", .num(ends[i]), " is before start ", .num(starts[i]), call. = FALSE)
    k <- .period_key(name)
    if (k %in% seen) stop(file, ": row ", row, ": the period '", name, "' is already in the table", call. = FALSE)
    seen <- c(seen, k)
  }
  data.frame(name = trimws(df$name), start = starts, end = ends, source = trimws(df$source),
             stringsAsFactors = FALSE)
}
