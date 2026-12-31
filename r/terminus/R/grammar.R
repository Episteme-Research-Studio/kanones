# The rules that read one end of a date, as in the Python package's grammar.py. Each
# returns an atom (a list) or NULL; an impossible piece signals a "tm_invalid" condition.

.invalid <- function(...) {
  stop(structure(class = c("tm_invalid", "error", "condition"),
                 list(message = paste0(...), call = NULL)))
}

.phrase <- function(description, rules, note = "") {
  paste0(description, " (", paste(rules, collapse = ", "), if (nzchar(note)) paste0("; ", note) else "", ")")
}

.atom <- function(kind, era, needs_era, rules, phrase, compute, approximate = FALSE, widened = FALSE,
                  uncertain = FALSE, digits = "") {
  list(kind = kind, era = era, needs_era = needs_era, rules = rules, phrase = phrase, compute = compute,
       approximate = approximate, widened = widened, uncertain = uncertain, digits = digits)
}

.match <- function(pattern, x) {
  m <- regmatches(x, regexec(paste0("^(?:", pattern, ")$"), x, perl = TRUE))[[1]]
  if (length(m) == 0) NULL else m
}

.year_bounds <- function(year, era) {
  if (year == 0) .invalid("there is no year 0: 1 BC is followed by AD 1")
  y <- if (identical(era, "BC")) -year else year
  c(y, y)
}

.circa <- function(b, n) c(.add(b[1], -n), .add(b[2], n))

.signed <- function(digits, s) {
  if (s$signed_numbers == "astronomical") return(.from_astro(-as.numeric(digits)))
  if (as.numeric(digits) == 0)
    .invalid("there is no year 0 in historical numbering (signed_numbers = historical)")
  -as.numeric(digits)
}

.read_year <- function(rest, era, s) {
  m <- .match("(circa )?(-)?(\\d+)", rest)
  if (is.null(m)) return(NULL)
  circa <- nzchar(m[2])
  minus <- nzchar(m[3])
  digits <- m[4]
  n <- s$circa_years
  if (minus) {
    if (!is.null(era)) .invalid("a signed number takes no era: write -350 or 350 BC")
    year <- .signed(digits, s)
    note <- paste0("signed_numbers = ", s$signed_numbers)
    if (circa) {
      rules <- c("T02", "T03")
      desc <- paste0('a signed number with "c.", ', n, " years each way")
      return(.atom("signed", NULL, FALSE, rules, .phrase(desc, rules, paste0(note, "; circa_years = ", n)),
                   function(e) .circa(c(year, year), n), approximate = TRUE, widened = TRUE))
    }
    desc <- paste0("a signed number in ", s$signed_numbers, " numbering")
    return(.atom("signed", NULL, FALSE, "T02", .phrase(desc, "T02", note), function(e) c(year, year)))
  }
  y <- as.numeric(digits)
  if (circa) {
    rules <- c("T01", "T03")
    desc <- paste0('a year with "c.", ', n, " years each way")
    return(.atom("circa", era, TRUE, rules, .phrase(desc, rules, paste0("circa_years = ", n)),
                 function(e) .circa(.year_bounds(y, e), n), approximate = TRUE, widened = TRUE))
  }
  .atom("year", era, TRUE, "T01", .phrase("a year", "T01"), function(e) .year_bounds(y, e), digits = digits)
}

.read_decade <- function(rest, era, s) {
  m <- .match("decade (\\d*0)", rest)
  if (is.null(m)) return(NULL)
  d <- as.numeric(m[2])
  compute <- function(e) {
    if (identical(e, "BC")) {
      if (d) c(-(d + 9), -d) else c(-9, -1)
    } else {
      if (d) c(d, d + 9) else c(1, 9)
    }
  }
  .atom("decade", era, TRUE, "T05", .phrase("a decade", "T05"), compute)
}

.read_split <- function(rest, era, s) {
  m <- .match("(\\d+)/(\\d+)", rest)
  if (is.null(m)) return(NULL)
  a <- m[2]
  b <- m[3]
  first <- as.numeric(a)
  second <- if (nchar(b) < nchar(a)) as.numeric(paste0(substr(a, 1, nchar(a) - nchar(b)), b)) else as.numeric(b)
  compute <- function(e) {
    if (identical(e, "BC") && second == first - 1) return(c(-first, -second))
    if (identical(e, "AD") && second == first + 1) return(c(first, second))
    .invalid(a, "/", b, " ", e, " is not a split year: the second year must be the year after the first")
  }
  if (s$split_year == "attic")
    return(.atom("split", era, TRUE, "T12",
                 .phrase("an Attic civic year, midsummer to midsummer", "T12", "split_year = attic"), compute))
  .atom("split", era, TRUE, "T12", .phrase("one of two consecutive years", "T12", "split_year = none"),
        compute, uncertain = TRUE)
}

.thirds <- list(early = list(0, 34, "the early third"), mid = list(34, 67, "the middle third"),
                late = list(67, 100, "the late third"))
.quarters <- list(early = list(0, 25, 'the first quarter, as "early",'),
                  mid = list(25, 75, 'the middle half, as "mid",'),
                  late = list(75, 100, 'the last quarter, as "late",'))
.ordinal <- c("first", "second", "third", "fourth")

.part <- function(word, s) {
  if (!nzchar(word)) return(list(0, 100, "a century", "T06", ""))
  if (word %in% names(.thirds)) {
    p <- (if (s$parts == "thirds") .thirds else .quarters)[[word]]
    return(list(p[[1]], p[[2]], paste0(p[[3]], " of a century"), c("T06", "T07"), paste0("parts = ", s$parts)))
  }
  w <- strsplit(word, " ", fixed = TRUE)[[1]]
  i <- as.numeric(w[2])
  if (w[1] == "half")
    return(list(50 * (i - 1), 50 * i, paste0("the ", .ordinal[i], " half of a century"), c("T06", "T08"), ""))
  list(25 * (i - 1), 25 * i, paste0("the ", .ordinal[i], " quarter of a century"), c("T06", "T09"), "")
}

.read_century <- function(rest, era, s) {
  m <- .match("(circa )?(?:(early|mid|late|half [12]|quarter [1-4]) )?century (\\d+)", rest)
  if (is.null(m)) return(NULL)
  circa <- nzchar(m[2])
  n <- as.numeric(m[4])
  p <- .part(m[3], s)
  rules <- p[[4]]
  desc <- p[[3]]
  if (circa) {
    rules <- sort(unique(c(rules, "T03")), method = "radix")
    desc <- paste0(desc, ', marked approximate by "c."')
  }
  compute <- function(e) {
    if (n == 0) .invalid("there is no century 0: the 1st century BC is followed by the 1st century AD")
    first <- if (identical(e, "BC")) -100 * n else 100 * (n - 1) + 1
    c(.add(first, p[[1]]), .add(first, p[[2]] - 1))
  }
  .atom("century", era, TRUE, rules, .phrase(desc, rules, p[[5]]), compute, approximate = circa)
}

.read_olympiad <- function(rest, era, s) {
  m <- .match("olympiad (\\d+)(?:\\.(\\d+))?", rest)
  if (is.null(m)) return(NULL)
  if (!is.null(era)) .invalid("an Olympiad date takes no era")
  n <- as.numeric(m[2])
  k <- if (nzchar(m[3])) as.numeric(m[3]) else NA
  if (n < 1) .invalid("Olympiads are numbered from Olympiad 1 (776/5 BC)")
  if (!is.na(k) && !(k >= 1 && k <= 4)) .invalid("an Olympiad year is year 1 to 4, not ", .num(k))
  first <- -775 + 4 * (n - 1) + (if (is.na(k)) 0 else k - 1)
  last <- first + (if (is.na(k)) 4 else 1)
  desc <- if (is.na(k)) paste0("the four years of Olympiad ", .num(n)) else
    paste0("Olympiad ", .num(n), ", year ", .num(k))
  b <- c(.from_astro(first), .from_astro(last))
  .atom("olympiad", NULL, FALSE, "T13", .phrase(desc, "T13", "Ol. 1.1 = 776/5 BC"), function(e) b)
}

.read_period <- function(rest, era, periods) {
  if (grepl("[0-9]", rest)) return(NULL)
  i <- match(sub("\\s+(?:period|era)$", "", rest, perl = TRUE), periods$key)
  if (is.na(i)) return(NULL)
  if (!is.null(era)) .invalid("a named period takes no era")
  p <- periods[i, ]
  desc <- paste0("the period ", p$name, " as defined in ", p$source)
  b <- c(p$start, p$end)
  .atom("period", NULL, FALSE, "T14", .phrase(desc, "T14"), function(e) b)
}

.read_atom <- function(piece, s, periods) {
  words <- strsplit(piece, " ", fixed = TRUE)[[1]]
  eras <- unique(c(bc = "BC", ad = "AD")[words[words %in% c("bc", "ad")]])
  if (length(eras) > 1) .invalid("it has both BC and AD")
  era <- if (length(eras)) unname(eras) else NULL
  rest <- paste(words[!words %in% c("bc", "ad")], collapse = " ")
  for (rule in list(.read_year, .read_decade, .read_split, .read_century, .read_olympiad)) {
    atom <- rule(rest, era, s)
    if (!is.null(atom)) return(atom)
  }
  .read_period(rest, era, periods)
}
