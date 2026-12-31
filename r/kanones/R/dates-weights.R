#' Time slices
#'
#' Checks and sorts time slices with inclusive historical years (-480 for 480 BC). Slices
#' may leave gaps but may not overlap; the label `outside` is reserved.
#'
#' @param label,start,end The slices' labels and first and last years.
#' @return A data frame of slices, sorted by start.
#' @examples
#' kn_slices(c("I", "II"), c(-480, -454), c(-455, -413))
#' @export
kn_slices <- function(label, start, end) {
  if (!length(label)) stop("give at least one slice", call. = FALSE)
  df <- data.frame(label = as.character(label), start = as.numeric(start), end = as.numeric(end),
                   stringsAsFactors = FALSE)
  df <- df[order(df$start), , drop = FALSE]
  rownames(df) <- NULL
  seen <- character()
  for (i in seq_len(nrow(df))) {
    l <- df$label[i]
    if (l == "outside")
      stop("the slice label 'outside' is reserved for years outside every slice", call. = FALSE)
    if (l %in% seen) stop("the slice '", l, "' is named twice", call. = FALSE)
    seen <- c(seen, l)
    if (df$start[i] == 0 || df$end[i] == 0)
      stop("the slice '", l, "': there is no year 0 (use -1 for 1 BC)", call. = FALSE)
    if (df$end[i] < df$start[i]) stop("the slice '", l, "' ends before it starts", call. = FALSE)
    if (i > 1 && df$start[i] <= df$end[i - 1])
      stop("the slice '", l, "' overlaps '", df$label[i - 1], "'", call. = FALSE)
  }
  df
}

#' Read time slices from a CSV
#'
#' @param path A CSV with the columns label, start and end.
#' @return A data frame of slices, as from [kn_slices()].
#' @examples
#' p <- tempfile(fileext = ".csv")
#' writeLines(c("label,start,end", "I,-480,-455", "II,-454,-413"), p)
#' kn_read_slices(p)
#' @export
kn_read_slices <- function(path) {
  file <- basename(path)
  df <- utils::read.csv(path, colClasses = "character", check.names = FALSE, encoding = "UTF-8",
                        fileEncoding = "UTF-8-BOM", na.strings = character())
  for (column in c("label", "start", "end")) {
    if (!column %in% names(df)) stop(file, ": missing column '", column, "'", call. = FALSE)
  }
  for (i in seq_len(nrow(df))) {
    if (trimws(df$label[i]) == "") stop(file, ": row ", i + 1, ", column 'label' is empty", call. = FALSE)
    for (column in c("start", "end")) {
      if (!grepl("^-?[0-9]+$", trimws(df[[column]][i])))
        stop("row ", i + 1, ", column '", column, "': '", df[[column]][i], "' is not a whole year", call. = FALSE)
    }
  }
  tryCatch(kn_slices(trimws(df$label), as.numeric(df$start), as.numeric(df$end)),
           error = function(e) stop(file, ": ", conditionMessage(e), call. = FALSE))
}

.overlap <- function(a0, a1, b0, b1) {
  lo <- max(.to_astro(a0), .to_astro(b0))
  hi <- min(.to_astro(a1), .to_astro(b1))
  max(0, hi - lo + 1)
}

#' Aoristic weights over time slices
#'
#' For each read date with both ends, the share of its years in each slice, every year
#' equally likely, and the share outside every slice; each row sums to 1. Weights are
#' written with six decimals, as text; other dates get empty strings.
#'
#' @param dating A data frame from [kn_dates()].
#' @param slices Time slices from [kn_slices()].
#' @return A data frame with one column per slice and a column `outside`.
#' @examples
#' kn_weights(kn_dates("2nd half of the 4th c. BC"), kn_slices("355-323", -355, -323))
#' @export
kn_weights <- function(dating, slices) {
  labels <- c(slices$label, "outside")
  rows <- lapply(seq_len(nrow(dating)), function(i) {
    d <- dating[i, ]
    if (d$status != "read" || is.na(d$start) || is.na(d$end)) return(rep("", length(labels)))
    total <- .span(d$start, d$end)
    inside <- vapply(seq_len(nrow(slices)), function(j) {
      .overlap(d$start, d$end, slices$start[j], slices$end[j])
    }, numeric(1))
    sprintf("%.6f", c(inside, total - sum(inside)) / total)
  })
  out <- as.data.frame(do.call(rbind, c(list(matrix(character(), 0, length(labels))), rows)),
                       stringsAsFactors = FALSE)
  names(out) <- labels
  out
}
