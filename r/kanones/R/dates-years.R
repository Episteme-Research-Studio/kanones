# Years as historians count them, and as EDTF writes them.
#
# Historical years have no year 0: 1 BC is followed by AD 1. They are held as signed
# numbers, -350 for 350 BC. EDTF (ISO 8601-2) counts astronomically, with a year 0 for
# 1 BC, so 350 BC is written -0349. Every conversion goes through the two functions below.

.dash <- "\u2013"

.to_astro <- function(year) {
  if (year == 0) stop("there is no year 0 in historical numbering", call. = FALSE)
  if (year < 0) year + 1 else year
}

.from_astro <- function(year) if (year <= 0) year - 1 else year

.add <- function(year, n) .from_astro(.to_astro(year) + n)

.span <- function(start, end) .to_astro(end) - .to_astro(start) + 1

.num <- function(x) formatC(x, format = "d", big.mark = "")

.num_vec <- function(x) vapply(x, .num, character(1))

.label_year <- function(year) if (year < 0) paste0(.num(-year), " BC") else paste0("AD ", .num(year))

.label_range <- function(start, end) {
  if (is.na(start) && is.na(end)) stop("a range needs at least one end", call. = FALSE)
  if (is.na(end)) return(paste0(.label_year(start), " or later"))
  if (is.na(start)) return(paste0(.label_year(end), " or earlier"))
  if (start == end) return(.label_year(start))
  if (end < 0) return(paste0(.num(-start), .dash, .num(-end), " BC"))
  if (start > 0) return(paste0("AD ", .num(start), .dash, .num(end)))
  paste0(.label_year(start), .dash, .label_year(end))
}

.edtf_year <- function(year) {
  a <- .to_astro(year)
  if (a < 0) sprintf("-%04d", as.integer(-a)) else sprintf("%04d", as.integer(a))
}

.edtf_range <- function(start, end, uncertain = FALSE, approximate = FALSE) {
  mark <- if (uncertain && approximate) "%" else if (uncertain) "?" else if (approximate) "~" else ""
  first <- if (is.na(start)) ".." else paste0(.edtf_year(start), mark)
  last <- if (is.na(end)) ".." else paste0(.edtf_year(end), mark)
  if (identical(start, end)) first else paste0(first, "/", last)
}
