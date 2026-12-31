#' Read date and measure columns of a data frame
#'
#' Adds the columns of [kn_dates()] and [kn_measures()] after the data frame's own columns,
#' named after the column they read (`date_status`, `date_start`, ...; `length_status`,
#' `length_low`, ...), and optionally the aoristic weights of each date column for a set of
#' time slices (`date_w_<label>`, `date_w_outside`).
#'
#' @param data A data frame.
#' @param dates,measures The names of the columns holding dates and measures.
#' @param settings Settings from [kn_settings()].
#' @param slices Time slices from [kn_slices()], or `NULL`.
#' @return The data frame with the new columns.
#' @examples
#' df <- data.frame(id = c("A", "B"), date = c("c. 350 BC", "366/5 BC"),
#'                  length = c("3 Attic stades", "20 m.p."))
#' kn_read_column(df, dates = "date", measures = "length")
#' @export
kn_read_column <- function(data, dates = NULL, measures = NULL, settings = kn_settings(), slices = NULL) {
  if (!length(dates) && !length(measures)) stop("name at least one date or measure column", call. = FALSE)
  for (column in c(dates, measures)) {
    if (!column %in% names(data))
      stop("no column '", column, "'; the columns are: ", paste(names(data), collapse = ", "), call. = FALSE)
  }
  added <- character()
  for (column in dates) {
    added <- c(added, paste0(column, "_", .columns))
    if (!is.null(slices)) added <- c(added, paste0(column, "_w_", c(slices$label, "outside")))
  }
  for (column in measures) added <- c(added, paste0(column, "_", .measure_columns))
  clash <- intersect(added, names(data))
  if (length(clash))
    stop("the table already has a column '", clash[1], "'; rename it or read another column", call. = FALSE)
  for (column in dates) {
    r <- kn_dates(data[[column]], settings)
    for (c in .columns) data[[paste0(column, "_", c)]] <- r[[c]]
    if (!is.null(slices)) {
      w <- kn_weights(r, slices)
      for (c in names(w)) data[[paste0(column, "_w_", c)]] <- w[[c]]
    }
  }
  for (column in measures) {
    r <- kn_measures(data[[column]], settings)
    for (c in .measure_columns) data[[paste0(column, "_", c)]] <- r[[c]]
  }
  data
}
