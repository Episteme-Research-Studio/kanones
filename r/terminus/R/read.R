# Read a whole date expression, as in the Python package's read.py.

.limit <- 9999
.columns <- c("status", "start", "end", "label", "edtf", "approximate", "uncertain", "rules", "reason",
              "readings")

.periods_for <- function(s) .as_periods(if (is.null(s$periods)) .built_in else tm_read_periods(s$periods))

.expression <- function(s, settings, periods) {
  m <- .match("(after|before) (.+)", s)
  if (!is.null(m)) {
    atom <- .read_atom(m[3], settings, periods)
    if (is.null(atom)) return(NULL)
    return(list(kind = m[2], atoms = list(atom), short = FALSE))
  }
  problem <- NULL
  hits <- gregexpr(" - ", s, fixed = TRUE)[[1]]
  if (hits[1] > 0) {
    for (h in hits) {
      left <- substr(s, 1, h - 1)
      right <- substr(s, h + 3, nchar(s))
      parsed <- tryCatch(list(.read_atom(left, settings, periods), .read_atom(right, settings, periods)),
                         tm_invalid = function(e) e)
      if (inherits(parsed, "tm_invalid")) {
        if (is.null(problem)) problem <- parsed
        next
      }
      la <- parsed[[1]]
      ra <- parsed[[2]]
      if (!is.null(la) && !is.null(ra)) {
        short <- la$kind == "year" && ra$kind == "year" && nchar(ra$digits) < nchar(la$digits)
        return(list(kind = "range", atoms = list(la, ra), short = short))
      }
    }
  }
  atom <- .read_atom(s, settings, periods)
  if (is.null(atom) && !is.null(problem)) stop(problem)
  if (is.null(atom)) return(NULL)
  list(kind = "single", atoms = list(atom), short = FALSE)
}

.or <- function(...) {
  for (x in list(...)) if (!is.null(x)) return(x)
  NULL
}

.raw_bounds <- function(x, era, settings) {
  if (x$kind == "range") {
    la <- x$atoms[[1]]
    ra <- x$atoms[[2]]
    le <- .or(la$era, ra$era, era)
    re <- .or(ra$era, la$era, era)
    lb <- la$compute(le)
    rb <- if (x$short) {
      .year_bounds(as.numeric(paste0(substr(la$digits, 1, nchar(la$digits) - nchar(ra$digits)), ra$digits)), re)
    } else {
      ra$compute(re)
    }
    if (rb[2] < lb[1])
      .invalid("the range ends before it starts: ", .label_range(lb[1], lb[2]), " to ", .label_range(rb[1], rb[2]))
    return(list(range = c(lb[1], rb[2]), parts = list(lb, rb)))
  }
  a <- x$atoms[[1]]
  b <- a$compute(.or(a$era, era))
  inclusive <- settings$open_inclusive
  if (x$kind == "after") return(list(range = c(if (inclusive) b[2] else .add(b[2], 1), NA), parts = list(b)))
  if (x$kind == "before") return(list(range = c(NA, if (inclusive) b[1] else .add(b[1], -1)), parts = list(b)))
  list(range = b, parts = list(b))
}

.bounds <- function(x, era, settings) {
  out <- .raw_bounds(x, era, settings)
  if (any(abs(unlist(out$parts)) > .limit))
    .invalid("Terminus reads years from ", .limit, " BC to AD ", .limit)
  out
}

.needs_era <- function(x) {
  if (x$kind == "range")
    return(all(vapply(x$atoms, function(a) is.null(a$era), logical(1))) &&
             any(vapply(x$atoms, function(a) a$needs_era, logical(1))))
  a <- x$atoms[[1]]
  a$needs_era && is.null(a$era)
}

.reason <- function(x, rng, parts, tail, settings) {
  label <- .label_range(rng[1], rng[2])
  lab <- function(b) .label_range(b[1], b[2])
  body <- if (x$kind == "range") {
    paste0("a range (T10) from ", x$atoms[[1]]$phrase, ", ", lab(parts[[1]]), ", to ", x$atoms[[2]]$phrase,
           ", ", lab(parts[[2]]), if (x$short) ", the second year written short" else "")
  } else if (x$kind %in% c("after", "before")) {
    paste0("an open range (T11; open_inclusive = ", if (settings$open_inclusive) "true" else "false", ") ",
           x$kind, " ", x$atoms[[1]]$phrase, ", ", lab(parts[[1]]))
  } else {
    x$atoms[[1]]$phrase
  }
  paste0(label, ": ", paste(c(body, tail), collapse = "; "), ".")
}

.dating <- function(text, status, start = NA, end = NA, approximate = FALSE, uncertain = FALSE,
                    rules = character(), reason = "", readings = list(), widened = FALSE) {
  read <- status == "read"
  data.frame(
    text = text, status = status, start = start, end = end,
    label = if (read) .label_range(start, end) else "",
    edtf = if (read) .edtf_range(start, end, uncertain, approximate && !widened) else "",
    approximate = approximate, uncertain = uncertain, rules = paste(rules, collapse = " "),
    reason = reason,
    readings = paste(vapply(readings, function(r) .label_range(r[1], r[2]), character(1)), collapse = " | "),
    stringsAsFactors = FALSE
  )
}

.settle <- function(text, x, marked, settings) {
  tail <- character()
  extra <- if (x$kind == "range") "T10" else if (x$kind %in% c("after", "before")) "T11" else character()
  era <- NULL
  if (.needs_era(x)) {
    if (!is.null(settings$default_era)) {
      era <- settings$default_era
      tail <- c(tail, paste0("no era given, read as ", era, " (T15; default_era = ", era, ")"))
    } else {
      found <- list()
      problem <- NULL
      for (e in c("BC", "AD")) {
        b <- tryCatch(.bounds(x, e, settings), tm_invalid = function(err) err)
        if (inherits(b, "tm_invalid")) {
          if (is.null(problem)) problem <- b
        } else {
          found[[length(found) + 1]] <- list(era = e, b = b)
        }
      }
      if (!length(found) && !is.null(problem)) stop(problem)
      if (length(found) > 1) {
        readings <- lapply(found, function(f) f$b$range)
        both <- paste(vapply(readings, function(r) .label_range(r[1], r[2]), character(1)), collapse = " or ")
        return(.dating(text, "ambiguous", rules = "T15", readings = readings,
                       reason = paste0("Ambiguous (T15): no era given; it reads as ", both,
                                       ". Add the era, or set default_era.")))
      }
      era <- found[[1]]$era
      tail <- c(tail, paste0("no era given, and only ", era, " fits (T15)"))
    }
    extra <- c(extra, "T15")
  }
  b <- .bounds(x, era, settings)
  any_of <- function(field) any(vapply(x$atoms, function(a) a[[field]], logical(1)))
  if (marked) {
    tail <- c(tail, '"?" marks it uncertain (T04)')
    extra <- c(extra, "T04")
  }
  rules <- sort(unique(c(unlist(lapply(x$atoms, function(a) a$rules)), extra)), method = "radix")
  .dating(text, "read", b$range[1], b$range[2], approximate = any_of("approximate"),
          uncertain = marked || any_of("uncertain"), rules = rules,
          reason = .reason(x, b$range, b$parts, tail, settings), widened = any_of("widened"))
}

.read_one <- function(text, settings, periods) {
  s <- tm_normalise(text)
  if (!nzchar(s)) return(.dating(text, "empty"))
  words <- strsplit(s, " ", fixed = TRUE)[[1]]
  marked <- "?" %in% words
  s <- paste(words[words != "?"], collapse = " ")
  unreadable <- function(why) {
    .dating(text, "unreadable", rules = "T16", reason = paste0("Unreadable (T16): ", why, "."))
  }
  tryCatch({
    x <- .expression(s, settings, periods)
    if (is.null(x)) {
      unreadable(paste0('no rule reads "', trimws(text, whitespace = "[ \t\r\n\f\v]"), '"'))
    } else {
      .settle(text, x, marked, settings)
    }
  }, tm_invalid = function(e) unreadable(conditionMessage(e)))
}

#' Read dates as scholars write them
#'
#' Reads each expression ("c. 350 BC", "2nd half of the 4th c. BC", "366/5", "Ol. 100.1",
#' "Hellenistic") into an inclusive range of historical years, with its status, the rules
#' applied and a reason. Nothing is guessed: dates without an era are `ambiguous` unless
#' only one era fits or `default_era` is set; dates no rule reads are `unreadable`.
#'
#' @param text A character vector of date expressions.
#' @param settings Settings from [tm_settings()].
#' @return A data frame with one row per expression and the columns text, status, start,
#'   end (historical years: -350 is 350 BC), label, edtf, approximate, uncertain, rules,
#'   reason and readings.
#' @examples
#' tm_read(c("c. 350 BC", "2nd half of the 4th c. BC", "366/5", "4th c."))
#' @export
tm_read <- function(text, settings = tm_settings()) {
  if (!inherits(settings, "tm_settings")) stop("settings must come from tm_settings()", call. = FALSE)
  periods <- .periods_for(settings)
  text <- as.character(text)
  text[is.na(text)] <- ""
  rows <- lapply(text, .read_one, settings = settings, periods = periods)
  if (!length(rows)) return(.dating("", "empty")[0, ])
  out <- do.call(rbind, rows)
  rownames(out) <- NULL
  out
}

#' Read the date column of a data frame
#'
#' Adds the columns of [tm_read()] after the data frame's own columns, named after the
#' date column (`date_status`, `date_start`, ...), and optionally the aoristic weights for
#' a set of time slices (`date_w_<label>`, `date_w_outside`).
#'
#' @param data A data frame.
#' @param column The name of the column holding the dates.
#' @param settings Settings from [tm_settings()].
#' @param slices Time slices from [tm_slices()], or `NULL`.
#' @return The data frame with the new columns.
#' @examples
#' df <- data.frame(id = c("A", "B"), date = c("c. 350 BC", "366/5 BC"))
#' tm_read_column(df, "date")
#' @export
tm_read_column <- function(data, column, settings = tm_settings(), slices = NULL) {
  if (!column %in% names(data))
    stop("no column '", column, "'; the columns are: ", paste(names(data), collapse = ", "), call. = FALSE)
  r <- tm_read(data[[column]], settings)
  added <- paste0(column, "_", .columns)
  if (!is.null(slices)) added <- c(added, paste0(column, "_w_", c(slices$label, "outside")))
  clash <- intersect(added, names(data))
  if (length(clash))
    stop("the table already has a column '", clash[1], "'; rename it or read another column", call. = FALSE)
  for (c in .columns) data[[paste0(column, "_", c)]] <- r[[c]]
  if (!is.null(slices)) {
    w <- tm_weights(r, slices)
    for (c in names(w)) data[[paste0(column, "_w_", c)]] <- w[[c]]
  }
  data
}
