test_that("reasons are written as in the Python package", {
  expect_equal(kn_dates("c. 350 BC")$reason,
               '375\u2013325 BC: a year with "c.", 25 years each way (T01, T03; circa_years = 25).')
  want <- paste0(
    "433\u2013367 BC: a range (T10) from the late third of a century (T06, T07; parts = thirds), ",
    "433\u2013401 BC, to the early third of a century (T06, T07; parts = thirds), 400\u2013367 BC."
  )
  expect_equal(kn_dates("late 5th\u2013early 4th c. BC")$reason, want)
  expect_equal(kn_dates("350 BC?")$reason, '350 BC: a year (T01); "?" marks it uncertain (T04).')
  expect_equal(kn_dates("350 BC?")$edtf, "-0349?")
})

test_that("statuses, readings and settings", {
  a <- kn_dates("4th c.")
  expect_equal(c(a$status, a$rules, a$readings), c("ambiguous", "T15", "400\u2013301 BC | AD 301\u2013400"))
  expect_equal(one("4th c.", default_era = "BC")$start, -400)
  q <- kn_dates(c("early 4th c. BC", "mid 4th c. BC", "late 4th c. BC"), kn_settings(parts = "quarters"))
  expect_equal(q$start, c(-400, -375, -325))
  expect_equal(one("c. 350 BC", circa_years = 10)$start, -360)
  expect_equal(one("-349", signed_numbers = "astronomical")$start, -350)
  expect_equal(one("after 366 BC", open_inclusive = FALSE)$start, -365)
  expect_equal(one("before 323 BC", open_inclusive = FALSE)$end, -324)
  n <- one("366/5 BC", split_year = "none")
  expect_true(n$uncertain)
  e <- kn_dates(c("", NA))
  expect_equal(e$status, c("empty", "empty"))
  expect_equal(nrow(kn_dates(character())), 0)
  expect_error(kn_dates("x", list()), "kn_settings")
  expect_match(kn_dates("12000 BC")$reason, "from 9999 BC to AD 9999")
  expect_equal(kn_dates("123456789012345678901234567890")$status, "unreadable")
})

test_that("a data frame column gets the new columns, with weights", {
  df <- data.frame(id = c("A", "B"), date = c("2nd half of the 4th c. BC", "after 366 BC"))
  out <- kn_read_column(df, dates = "date", slices = kn_slices("I", -355, -323))
  expect_equal(names(out)[1:3], c("id", "date", "date_status"))
  expect_equal(out$date_w_I, c("0.560000", ""))
  expect_equal(out$date_w_outside, c("0.440000", ""))
  expect_error(kn_read_column(df, dates = "when"), "no column 'when'; the columns are: id, date")
  expect_error(kn_read_column(df), "at least one")
  expect_error(kn_read_column(out, dates = "date"), "already has a column 'date_status'")
})

test_that("a range where only one end needs an era", {
  d <- kn_dates("Severan\u20134th c.")
  expect_equal(c(d$start, d$end), c(193, 400))
  expect_match(d$reason, "only AD fits")
  expect_equal(kn_dates("Classical\u2013early 3rd c.")$status, "ambiguous")
  expect_equal(kn_dates("429/8 - -115")$label, "429\u2013115 BC")
})

test_that("the remaining rules and their impossibilities, as in the Python tests", {
  r <- kn_dates(c("c. -350", "-350", "0s BC", "0s AD", "AD 350s", "350s BC", "Ol. 100", "Ol. 100.1", "Classical",
                  "450\u201325 BC", "after 366/5 BC", "c. 4th c. BC", "1st quarter of the 4th c. BC",
                  "first half of the 4th c. BC", "AD 14/15"))
  expect_equal(r$start, c(-375, -350, -9, 1, 350, -359, -380, -380, -480, -450, -365, -400, -400, -400, 14))
  expect_equal(r$end, c(-325, -350, -1, 9, 359, -350, -376, -379, -323, -425, NA, -301, -376, -351, 15))
  expect_equal(r$edtf[12], "-0399~/-0300~")
  bad <- kn_dates(c("Hekatomnid?", "350\u2013400 BC", "366/7 BC", "0 BC", "0th c. BC", "Ol. 100.5", "Ol. 0",
                    "-350 BC", "Classical BC", "350 BC AD", "-0", "Ol. 100.1 BC", "c. AD 9990"))
  expect_true(all(bad$status == "unreadable"))
  why <- c("no rule reads", "ends before it starts", "is not a split year", "no year 0", "no century 0",
           "year 1 to 4", "Olympiad 1", "takes no era", "takes no era", "both BC and AD", "no year 0",
           "takes no era", "from 9999 BC")
  for (i in seq_along(why)) expect_match(bad$reason[i], why[i], fixed = TRUE)
  a <- kn_dates(c("-349", "c. -349"), kn_settings(signed_numbers = "astronomical"))
  expect_equal(a$start, c(-350, -375))
  expect_match(kn_dates("366/5 BC", kn_settings(split_year = "none"))$reason, "split_year = none")
})
