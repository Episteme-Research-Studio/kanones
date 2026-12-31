# Read a measure expression, as in the Python package's measures/read.py.

.measure_columns <- c("status", "low", "high", "unit", "label", "system", "dimension", "approximate", "uncertain",
                      "rules", "reason", "source", "readings")
.si <- c(length = "m", area = "m2", volume = "l", weight = "g")
.main_rules <- c("M01", "M02", "M03", "M04", "M08", "M09")
.ionic <- paste0('the "Ionic" foot means different units in modern scholarship; ',
                 "name the standard: Attic, Doric, Samian or Olympic")

.fmt <- function(x) {
  if (x == 0) return("0")
  if (abs(x) >= 1000) return(sprintf("%.0f", x))
  sprintf(paste0("%.", 3 - floor(log10(abs(x))), "f"), x)
}

.measure_label <- function(low, high, dimension) {
  unit <- c(length = "m", area = "m\u00b2", volume = "l", weight = "g")[[dimension]]
  scale <- 1
  if (dimension == "length" && high >= 1000) {
    unit <- "km"
    scale <- 1000
  } else if (dimension == "area" && high >= 10000) {
    unit <- "ha"
    scale <- 10000
  } else if (dimension == "weight" && high >= 1000) {
    unit <- "kg"
    scale <- 1000
  }
  a <- .fmt(low / scale)
  b <- .fmt(high / scale)
  if (a == b) paste(a, unit) else paste0(a, "\u2013", b, " ", unit)
}

.number <- function(token) {
  if (grepl("^[0-9]+(\\.[0-9]+)?$", token)) return(as.numeric(token))
  m <- regmatches(token, regexec("^([0-9]+)/([0-9]+)$", token))[[1]]
  if (!length(m)) return(NULL)
  if (as.numeric(m[3]) == 0) .invalid(token, " is not a quantity")
  as.numeric(m[2]) / as.numeric(m[3])
}

.measure_tables <- function(settings) {
  standards <- if (is.null(settings$standards)) .built_in_standards() else kn_read_standards(settings$standards)
  units <- .built_in_units()
  by_name <- list()
  for (i in seq_len(nrow(units))) {
    for (name in strsplit(units$names[i], "|", fixed = TRUE)[[1]]) {
      key <- gsub(" ", "_", name, fixed = TRUE)
      by_name[[key]] <- c(by_name[[key]], i)
    }
  }
  joined <- names(by_name)[grepl("_", names(by_name), fixed = TRUE)]
  joined <- joined[order(-nchar(joined), joined, method = "radix")]
  list(standards = standards, units = units, by_name = by_name, joins = joined)
}

.terms <- function(tokens, tables, env) {
  terms <- list()
  for (tok in tokens) {
    if (tok %in% names(.system_words)) {
      env$systems <- c(env$systems, .system_words[[tok]])
      next
    }
    if (tok == "ionic") .invalid(.ionic)
    n <- .number(tok)
    if (!is.null(n)) {
      k <- length(terms)
      if (k && is.null(terms[[k]]$word) && grepl("/", tok, fixed = TRUE) &&
            !grepl("/", terms[[k]]$qty_text, fixed = TRUE) && !grepl(".", terms[[k]]$qty_text, fixed = TRUE)) {
        terms[[k]]$qty <- terms[[k]]$qty + n
        terms[[k]]$qty_text <- paste(terms[[k]]$qty_text, tok)
      } else {
        terms[[k + 1]] <- list(qty = n, qty_text = tok, word = NULL, units = integer())
      }
      next
    }
    units <- tables$by_name[[tok]]
    if (is.null(units)) .invalid('no rule reads "', gsub("_", " ", tok, fixed = TRUE), '"')
    if (!length(terms)) terms[[1]] <- list(qty = 1, qty_text = "1", word = NULL, units = integer())
    k <- length(terms)
    if (!is.null(terms[[k]]$word)) .invalid("a quantity with two units")
    terms[[k]]$word <- tok
    terms[[k]]$units <- units
  }
  has <- vapply(terms, function(t) !is.null(t$word), logical(1))
  if (!any(has)) .invalid("no unit")
  if (!all(has)) .invalid("a quantity without a unit")
  if (any(vapply(terms, function(t) t$qty == 0, logical(1)))) .invalid("a quantity of 0")
  terms
}

.keys <- function(terms, tables) {
  sets <- lapply(terms, function(t) {
    unique(unlist(lapply(t$units, function(i) {
      paste(tables$units$dimension[i], strsplit(tables$units$systems[i], " ", fixed = TRUE)[[1]], sep = "|")
    })))
  })
  Reduce(intersect, sets)
}

.unit_for <- function(t, key, tables) {
  k <- strsplit(key, "|", fixed = TRUE)[[1]]
  for (i in t$units) {
    if (tables$units$dimension[i] == k[1] && k[2] %in% strsplit(tables$units$systems[i], " ", fixed = TRUE)[[1]])
      return(i)
  }
}

.standard_for <- function(i, key, tables) {
  k <- strsplit(key, "|", fixed = TRUE)[[1]]
  dim <- if (startsWith(tables$units$of[i], "foot")) "length" else k[1]
  s <- tables$standards
  s[s$system == k[2] & s$dimension == dim, ]
}

.total <- function(terms, key, which, tables) {
  total <- 0
  for (t in terms) total <- total + t$qty * tables$units$factor_value[.unit_for(t, key, tables)]
  i <- .unit_for(terms[[1]], key, tables)
  b <- as.numeric(.standard_for(i, key, tables)[[which]])
  k <- tables$units$power[i]
  bk <- if (k == 1) b else if (k == 2) b * b else b * b * b
  total * bk * (if (k == 3) 1000 else 1)
}

.measure_reading <- function(left, right, key, circa, tables, settings) {
  i <- .unit_for(left[[1]], key, tables)
  std <- .standard_for(i, key, tables)
  low <- .total(left, key, "low", tables)
  high <- .total(if (is.null(right)) left else right, key, "high", tables)
  if (!is.null(right) && .total(right, key, "low", tables) < low) .invalid("the range runs backwards")
  if (circa) {
    p <- settings$circa_percent
    low <- low * (1 - p / 100)
    high <- high * (1 + p / 100)
  }
  list(standard = std, dimension = strsplit(key, "|", fixed = TRUE)[[1]][1], low = low, high = high)
}

.readings_label <- function(readings) {
  kinds <- length(unique(vapply(readings, function(r) r$dimension, character(1)))) > 1
  paste(vapply(readings, function(r) {
    paste0(r$standard$name, if (kinds) paste0(" ", r$dimension) else "", ": ",
           .measure_label(r$low, r$high, r$dimension))
  }, character(1)), collapse = " | ")
}

.measure_row <- function(text, status, low = NA, high = NA, unit = "", system = "", dimension = "",
                         approximate = FALSE, uncertain = FALSE, rules = character(), reason = "", source = "",
                         readings = list()) {
  read <- status == "read"
  data.frame(
    text = text, status = status, low = low, high = high, unit = unit,
    label = if (read) .measure_label(low, high, dimension) else "",
    system = system, dimension = dimension, approximate = approximate, uncertain = uncertain,
    rules = paste(rules, collapse = " "), reason = reason, source = source,
    readings = if (length(readings)) .readings_label(readings) else "",
    stringsAsFactors = FALSE
  )
}

.measure_body <- function(left, right, key, number_range, tables) {
  desc <- function(t) {
    i <- .unit_for(t, key, tables)
    power <- tables$units$power[i]
    word <- if (startsWith(tables$units$of[i], "foot")) "foot" else .standard_for(i, key, tables)$base
    if (tables$units$factor_value[i] > 1) {
      plural <- c(foot = "feet", kotyle = "kotylai", libra = "librae")
      word <- if (word %in% names(plural)) plural[[word]] else paste0(word, "s")
    }
    base <- paste0(c("", "square ", "cubic ")[power], word)
    paste0(t$qty_text, " \u00d7 ", tables$units$unit[i], " (", tables$units$factor[i], " ", base, " each)")
  }
  all_desc <- function(ts) paste(vapply(ts, desc, character(1)), collapse = " + ")
  if (is.null(right)) return(all_desc(left))
  if (number_range) return(paste0("a range (M05) from ", left[[1]]$qty_text, " to ", desc(right[[1]])))
  paste0("a range (M05) from ", all_desc(left), " to ", all_desc(right))
}

.measure_default <- function(readings, settings) {
  chosen <- list(length = settings$length_system, area = settings$length_system, volume = settings$volume_system,
                 weight = settings$weight_system)
  kept <- Filter(function(r) identical(chosen[[r$dimension]], r$standard$system), readings)
  if (length(kept) != 1) return(list(readings = readings, tail = character()))
  r <- kept[[1]]
  setting <- if (r$dimension %in% c("length", "area")) "length_system" else paste0(r$dimension, "_system")
  list(readings = kept, tail = paste0("no standard named, read as ", r$standard$name, " (M10; ", setting, " = ",
                                      r$standard$system, ")"))
}

.measure_one <- function(text, s, tables, settings) {
  for (j in tables$joins) {
    s <- gsub(paste0("\\b", gsub("_", " ", j, fixed = TRUE), "\\b"), j, s, perl = TRUE)
  }
  tokens <- strsplit(s, " ", fixed = TRUE)[[1]]
  uncertain <- "?" %in% tokens
  circa <- "circa" %in% tokens
  tokens <- tokens[!tokens %in% c("?", "circa")]
  env <- new.env()
  env$systems <- character()
  right <- NULL
  number_range <- FALSE
  if ("-" %in% tokens) {
    if (sum(tokens == "-") > 1) .invalid("more than one range dash")
    i <- match("-", tokens)
    right <- .terms(tokens[-seq_len(i)], tables, env)
    lt <- tokens[seq_len(i - 1)]
    is_num <- vapply(lt, function(t) !is.null(.number(t)), logical(1))
    if (length(lt) && all(is_num) && length(right) == 1) {
      q <- 0
      for (t in lt) q <- q + .number(t)
      left <- list(list(qty = q, qty_text = paste(lt, collapse = " "), word = right[[1]]$word,
                        units = right[[1]]$units))
      number_range <- TRUE
    } else {
      left <- .terms(lt, tables, env)
    }
  } else {
    left <- .terms(tokens, tables, env)
  }
  named <- sort(unique(env$systems), method = "radix")
  st <- tables$standards
  if (length(named) > 1) {
    shown <- sort(unique(vapply(strsplit(st$name[st$system %in% named], " ", fixed = TRUE), `[`, "", 1)),
                  method = "radix")
    .invalid("it names two standards: ", paste(shown, collapse = " and "))
  }
  everything <- c(left, right)
  keys <- .keys(everything, tables)
  if (length(named)) {
    keys <- keys[vapply(strsplit(keys, "|", fixed = TRUE), `[`, "", 2) == named]
    if (!length(keys)) {
      name <- st$name[st$system == named][1]
      if (length(everything) == 1 || number_range)
        .invalid("the ", name, " standard has no unit ", gsub("_", " ", left[[1]]$word, fixed = TRUE))
      .invalid("the ", name, " standard does not have all of these units")
    }
  } else if (!length(keys)) {
    .invalid("no single standard has all of these units")
  }
  readings <- list()
  problem <- NULL
  for (key in keys) {
    r <- tryCatch(.measure_reading(left, right, key, circa, tables, settings), kn_invalid = function(e) e)
    if (inherits(r, "kn_invalid")) problem <- r else readings[[length(readings) + 1]] <- r
  }
  if (!length(readings) && !is.null(problem)) stop(problem)
  ord <- order(vapply(readings, function(r) r$standard$name, character(1)),
               vapply(readings, function(r) r$dimension, character(1)), method = "radix")
  readings <- readings[ord]
  rules <- c("M01", "M09")
  tail <- character()
  if (.uses_number_words(text)) rules <- c(rules, "M02")
  if (length(named)) rules <- c(rules, "M03")
  if (length(left) > 1 || (!is.null(right) && length(right) > 1)) rules <- c(rules, "M04")
  if (!is.null(right)) rules <- c(rules, "M05")
  powers <- unlist(lapply(left, function(t) tables$units$power[t$units]))
  if (any(powers > 1)) rules <- c(rules, "M08")
  if (length(readings) > 1 && !length(named)) {
    d <- .measure_default(readings, settings)
    readings <- d$readings
    tail <- d$tail
  }
  if (length(readings) > 1) {
    kinds <- unique(vapply(readings, function(r) r$dimension, character(1)))
    rl <- .readings_label(readings)
    if (length(kinds) > 1) {
      why <- paste0("Ambiguous (M11): the same word names more than one kind of measure; it reads as ", rl, ".")
      return(.measure_row(text, "ambiguous", rules = "M11", readings = readings, reason = why))
    }
    setting <- if (kinds %in% c("length", "area")) "length_system" else paste0(kinds, "_system")
    why <- paste0("Ambiguous (M10): no standard named, and it reads as ", rl, "; name the standard, or set ",
                  setting, ".")
    return(.measure_row(text, "ambiguous", rules = "M10", readings = readings, reason = why))
  }
  r <- readings[[1]]
  std <- r$standard
  if (!length(named)) {
    rules <- c(rules, "M10")
    if (!length(tail)) tail <- paste0("no standard named, and only the ", std$name, " standard has these units (M10)")
  }
  if (circa) {
    rules <- c(rules, "M06")
    p <- settings$circa_percent
    tail <- c(tail, paste0('"c." widens it by ', p, "% each way (M06; circa_percent = ", p, ")"))
  }
  if (uncertain) {
    rules <- c(rules, "M07")
    tail <- c(tail, '"?" marks it uncertain (M07)')
  }
  rules <- sort(unique(rules), method = "radix")
  key <- paste(r$dimension, std$system, sep = "|")
  body <- .measure_body(left, right, key, number_range, tables)
  main <- paste(rules[rules %in% .main_rules], collapse = ", ")
  reason <- paste0(.measure_label(r$low, r$high, r$dimension), ": ", body, " on the ", std$name, " standard, ",
                   std$base, " = ", std$low, "\u2013", std$high, " ", std$unit, " (", main, ")",
                   paste0(vapply(tail, function(x) paste0("; ", x), character(1)), collapse = ""), ".")
  .measure_row(text, "read", r$low, r$high, .si[[r$dimension]], std$system, r$dimension, approximate = circa,
               uncertain = uncertain, rules = rules, reason = reason, source = std$source)
}

.measure_read <- function(text, tables, settings) {
  s <- .measure_normalise(text)
  if (!nzchar(s)) return(.measure_row(text, "empty"))
  tryCatch(.measure_one(text, s, tables, settings), kn_invalid = function(e) {
    .measure_row(text, "unreadable", rules = "M12", reason = paste0("Unreadable (M12): ", conditionMessage(e), "."))
  })
}

#' Read measures as scholars write them
#'
#' Reads lengths, areas, volumes and weights of the Greek and Roman world ("3 Attic stades",
#' "20 m.p.", "1 iugerum", "3 sextarii", "2 talents 3,000 drachms, Attic") into a modern
#' range (m, m2, l or g): the quantity times the unit's exact factor times the low and the
#' high modern value of its standard's base unit, with the rules applied, a reason and the
#' source of the value. A unit that several standards share is `ambiguous`, with every
#' reading, unless the standard is named or set in [kn_settings()].
#'
#' @param text A character vector of measure expressions.
#' @param settings Settings from [kn_settings()].
#' @return A data frame with one row per expression and the columns text, status, low, high,
#'   unit, label, system, dimension, approximate, uncertain, rules, reason, source and readings.
#' @examples
#' kn_measures(c("3 Attic stades", "20 m.p.", "1 iugerum", "3 stades"))
#' @export
kn_measures <- function(text, settings = kn_settings()) {
  if (!inherits(settings, "kn_settings")) stop("settings must come from kn_settings()", call. = FALSE)
  tables <- .measure_tables(settings)
  text <- as.character(text)
  text[is.na(text)] <- ""
  rows <- lapply(text, .measure_read, tables = tables, settings = settings)
  if (!length(rows)) return(.measure_row("", "empty")[0, ])
  out <- do.call(rbind, rows)
  rownames(out) <- NULL
  out
}
