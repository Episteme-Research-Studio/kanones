.measure_systems <- list(
  length = c("attic", "doric", "olympic", "roman", "samian"),
  volume = c("attic", "roman"),
  weight = c("aeginetan", "attic", "chian", "corinthian", "roman")
)

.choices <- list(
  parts = c("thirds", "quarters"),
  signed_numbers = c("historical", "astronomical"),
  default_era = c("BC", "AD"),
  split_year = c("attic", "none")
)

#' Settings: the conventions on which scholars differ
#'
#' Every reading records the settings that produced it. The defaults are those of the
#' rulebook; see `RULES.md` in the repository.
#'
#' @param circa_years Years added on each side of a year written with "c." (rule T03).
#' @param parts How "early", "mid" and "late" divide a century: `"thirds"` or `"quarters"` (T07).
#' @param signed_numbers Whether -350 is 350 BC (`"historical"`) or 351 BC (`"astronomical"`) (T02).
#' @param default_era The era for dates written without one, `"BC"` or `"AD"`; `NULL` leaves
#'   them ambiguous (T15).
#' @param split_year Whether 366/5 is one Attic civic year (`"attic"`) or one of two years
#'   (`"none"`) (T12).
#' @param open_inclusive Whether "after 366 BC" includes 366 BC itself (T11).
#' @param periods The path of a CSV of named periods (name, start, end, source) replacing
#'   the built-in table, or `NULL` (T14).
#' @param circa_percent Per cent added on each side of a measure written with "c." (M06).
#' @param length_system,volume_system,weight_system The standard for lengths (and areas),
#'   volumes and weights written without one, or `NULL` to leave them ambiguous (M10).
#' @param standards The path of a CSV (system, dimension, low, high, source) replacing the
#'   built-in standards' values, or `NULL` (M09).
#' @return An object of class `kn_settings`.
#' @examples
#' kn_settings(circa_years = 10, default_era = "BC")
#' @export
kn_settings <- function(circa_years = 25, parts = "thirds", signed_numbers = "historical",
                        default_era = NULL, split_year = "attic", open_inclusive = TRUE,
                        periods = NULL, circa_percent = 10, length_system = NULL, volume_system = NULL,
                        weight_system = NULL, standards = NULL) {
  bad <- function(...) stop(..., call. = FALSE)
  whole <- is.numeric(circa_years) && length(circa_years) == 1 && circa_years >= 0 &&
    circa_years == round(circa_years)
  if (!whole) bad("circa_years must be a whole number of years, 0 or more, not ", format(circa_years))
  given <- list(parts = parts, signed_numbers = signed_numbers, default_era = default_era,
                split_year = split_year)
  for (name in names(.choices)) {
    value <- given[[name]]
    if (is.null(value) && name == "default_era") next
    if (!(is.character(value) && length(value) == 1 && value %in% .choices[[name]]))
      bad(name, " must be one of ", paste(.choices[[name]], collapse = ", "), ", not '", format(value), "'")
  }
  if (!(is.logical(open_inclusive) && length(open_inclusive) == 1 && !is.na(open_inclusive)))
    bad("open_inclusive must be TRUE or FALSE")
  for (name in c("periods", "standards")) {
    value <- list(periods = periods, standards = standards)[[name]]
    if (!is.null(value) && !(is.character(value) && length(value) == 1))
      bad(name, " must be the path of a CSV file")
  }
  whole <- is.numeric(circa_percent) && length(circa_percent) == 1 && circa_percent >= 0 &&
    circa_percent == round(circa_percent)
  if (!whole) bad("circa_percent must be a whole number of per cent, 0 or more, not ", format(circa_percent))
  systems <- list(length = length_system, volume = volume_system, weight = weight_system)
  for (dimension in names(systems)) {
    value <- systems[[dimension]]
    allowed <- .measure_systems[[dimension]]
    if (!is.null(value) && !(is.character(value) && length(value) == 1 && value %in% allowed))
      bad(dimension, "_system must be one of ", paste(allowed, collapse = ", "), ", not '", format(value), "'")
  }
  structure(list(circa_years = as.integer(circa_years), parts = parts, signed_numbers = signed_numbers,
                 default_era = default_era, split_year = split_year, open_inclusive = open_inclusive,
                 periods = periods, circa_percent = as.integer(circa_percent), length_system = length_system,
                 volume_system = volume_system, weight_system = weight_system, standards = standards),
            class = "kn_settings")
}

.describe <- function(s) {
  paste0("circa_years = ", s$circa_years, "; parts = ", s$parts, "; signed_numbers = ",
         s$signed_numbers, "; default_era = ", if (is.null(s$default_era)) "none" else s$default_era,
         "; split_year = ", s$split_year, "; open_inclusive = ", if (s$open_inclusive) "true" else "false",
         "; periods = ", if (is.null(s$periods)) "built-in" else s$periods,
         "; circa_percent = ", s$circa_percent,
         "; length_system = ", if (is.null(s$length_system)) "none" else s$length_system,
         "; volume_system = ", if (is.null(s$volume_system)) "none" else s$volume_system,
         "; weight_system = ", if (is.null(s$weight_system)) "none" else s$weight_system,
         "; standards = ", if (is.null(s$standards)) "built-in" else s$standards)
}

#' @export
print.kn_settings <- function(x, ...) {
  cat("<kn_settings>", .describe(x), "\n")
  invisible(x)
}

#' Read settings from a kanones.toml file
#'
#' The file holds flat `name = value` lines, as written for the Python package: whole
#' numbers, `true` or `false`, and strings in double quotes. A relative `periods` path is
#' taken from the file's folder.
#'
#' @param path The path of the file.
#' @return An object of class `kn_settings`.
#' @examples
#' p <- tempfile(fileext = ".toml")
#' writeLines(c("circa_years = 10", 'default_era = "BC"'), p)
#' kn_read_settings(p)
#' @export
kn_read_settings <- function(path) {
  file <- basename(path)
  lines <- readLines(path, encoding = "UTF-8", warn = FALSE)
  values <- list()
  for (i in seq_along(lines)) {
    line <- trimws(sub("#.*$", "", lines[i]))
    if (line == "") next
    if (startsWith(line, "["))
      stop(file, ": settings are flat 'name = value' lines; line ", i, " starts a table", call. = FALSE)
    m <- regmatches(line, regexec("^([A-Za-z_]+)\\s*=\\s*(.+)$", line))[[1]]
    if (length(m) == 0) stop(file, ": line ", i, " is not 'name = value'", call. = FALSE)
    raw <- trimws(m[3])
    value <- if (grepl('^".*"$', raw)) {
      substr(raw, 2, nchar(raw) - 1)
    } else if (raw %in% c("true", "false")) {
      raw == "true"
    } else if (grepl("^-?[0-9]+$", raw)) {
      as.numeric(raw)
    } else {
      stop(file, ": line ", i, ": cannot read the value ", raw, call. = FALSE)
    }
    values[[m[2]]] <- value
  }
  known <- names(formals(kn_settings))
  unknown <- setdiff(names(values), known)
  if (length(unknown))
    stop(file, ": unknown setting '", unknown[1], "'; known settings: ",
         paste(sort(known, method = "radix"), collapse = ", "), call. = FALSE)
  for (name in c("periods", "standards")) {
    if (is.character(values[[name]]) && !grepl("^(/|[A-Za-z]:)", values[[name]]))
      values[[name]] <- file.path(dirname(path), values[[name]])
  }
  tryCatch(do.call(kn_settings, values),
           error = function(e) stop(file, ": ", conditionMessage(e), call. = FALSE))
}
