test_that("every row of the measures gold set reads as the Python package and the gold set say", {
  gold <- utils::read.csv(system.file("extdata", "gold_measures.csv", package = "kanones"), colClasses = "character",
                          encoding = "UTF-8", na.strings = character())
  expect_gte(nrow(gold), 150)
  r <- kn_measures(gold$text)
  g6 <- function(x) ifelse(is.na(x), "", sprintf("%.6g", x))
  got <- data.frame(status = r$status, low = g6(r$low), high = g6(r$high), unit = r$unit, system = r$system,
                    dimension = r$dimension, rules = r$rules, stringsAsFactors = FALSE)
  want <- gold[, names(got)]
  bad <- which(apply(got != want, 1, any))
  expect_equal(length(bad), 0, info = paste(gold$text[bad], collapse = "; "))
})

test_that("reasons, readings and labels as in the Python package", {
  want <- paste0("529.2\u2013532.8 m: 3 \u00d7 stadion (600 feet each) on the Attic standard, ",
                 "foot = 0.294\u20130.296 m (M01, M03, M09).")
  expect_equal(kn_measures("3 Attic stades")$reason, want)
  a <- kn_measures("3 stades")
  expect_equal(c(a$status, a$rules), c("ambiguous", "M10"))
  expect_equal(a$readings, paste("Attic: 529.2\u2013532.8 m | Doric: 585.0\u2013590.4 m |",
                                 "Olympic: 576.7\u2013576.9 m | Samian: 626.4\u2013630.0 m"))
  expect_equal(kn_measures("an uncia")$rules, "M11")
  expect_equal(kn_measures("200 iugera")$label, "49.79\u201350.81 ha")
  expect_equal(kn_measures("c. 30 Attic stades", kn_settings(circa_percent = 0))$label, "5.292\u20135.328 km")
  expect_equal(kn_measures("3 stades", kn_settings(length_system = "attic"))$label, "529.2\u2013532.8 m")
  expect_equal(kn_measures(c("", NA))$status, c("empty", "empty"))
  expect_equal(nrow(kn_measures(character())), 0)
  expect_error(kn_measures("x", list()), "kn_settings")
  bad <- kn_measures(c("3 bananas", "3 Ionic feet", "0/0 feet", "3 - 4 - 5 feet", "3 Attic Roman feet"))
  expect_true(all(bad$status == "unreadable"))
  expect_match(bad$reason[3], "not a quantity")
  expect_match(bad$reason[4], "more than one range dash")
  expect_match(kn_measures("3 Doric feet - 2 Doric palms")$reason, "runs backwards")
  expect_equal(kn_measures("3 Attic feet - 4 Attic feet 2 palms")$status, "read")
  expect_match(kn_measures("3 Roman feet 2 dactyls")$reason, "does not have all of these units")
})

test_that("settings and standards for measures are checked", {
  expect_error(kn_settings(circa_percent = -1), "circa_percent")
  expect_error(kn_settings(length_system = "aeginetan"), "length_system")
  expect_error(kn_settings(standards = 3), "standards")
  p <- tempfile(fileext = ".csv")
  writeLines(c("system,dimension,low,high,source", "attic,length,0.308,0.308,Cuntz 1923"), p)
  m <- kn_measures("1 Attic stade", kn_settings(standards = p))
  expect_equal(c(m$label, m$source), c("184.8 m", "Cuntz 1923"))
  check <- function(lines, msg) {
    writeLines(lines, p)
    expect_error(kn_read_standards(p), msg, fixed = TRUE)
  }
  check(c("system,dimension,low,source", "attic,length,1,x"), "missing column 'high'")
  check(c("system,dimension,low,high,source", "nowhere,length,1,2,x"), "row 2: no standard 'nowhere' for length")
  check(c("system,dimension,low,high,source", "attic,length,x,2,s"), "row 2, column 'low'")
  check(c("system,dimension,low,high,source", "attic,length,3,2,s"), "row 2: high 2 is below low 3")
  check(c("system,dimension,low,high,source", "attic,length,0,2,s"), "must be above 0")
  check(c("system,dimension,low,high,source", "attic,length,1,2,"), "row 2, column 'source'")
})

test_that("a data frame with dates and measures", {
  df <- data.frame(id = "A", date = "c. 350 BC", length = "3 Attic stades")
  out <- kn_read_column(df, dates = "date", measures = "length")
  expect_equal(names(out)[1:4], c("id", "date", "length", "date_status"))
  expect_equal(out$length_low, 3 * 600 * 0.294)
  expect_equal(out$length_label, "529.2\u2013532.8 m")
})

test_that("the base unit is plural only above one, as in Python", {
  r <- kn_measures(c("2 iugera", "1 Attic talent", "1 Attic medimnos", "1 Attic foot", "3 sextarii"))
  parts <- c("(28800 square feet each)", "(6000 drachms each)", "(192 kotylai each)", "(1 foot each)",
             "(1/48 cubic foot each)")
  expect_true(all(mapply(grepl, parts, r$reason, fixed = TRUE)))
})
