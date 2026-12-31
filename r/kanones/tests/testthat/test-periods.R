test_that("a user's period table replaces the built-in one", {
  p <- tempfile(fileext = ".csv")
  writeLines(c("name,start,end,source", "Hekatomnid,-392,-334,Hornblower 1982"), p)
  s <- kn_settings(periods = p)
  d <- kn_dates("Hekatomnid", s)
  expect_equal(c(d$start, d$end), c(-392, -334))
  expect_match(d$reason, "Hornblower 1982")
  expect_equal(kn_dates("Classical", s)$status, "unreadable")
})

test_that("bad period tables name the row and column", {
  p <- tempfile(fileext = ".csv")
  check <- function(lines, msg) {
    writeLines(lines, p)
    expect_error(kn_read_periods(p), msg, fixed = TRUE)
  }
  check(c("name,start,source", "A,-1,x"), "missing column 'end'")
  check(c("name,start,end,source", "A,x,-1,s"), "row 2, column 'start'")
  check(c("name,start,end,source", "A,-1,-5,s"), "row 2: end -5 is before start -1")
  check(c("name,start,end,source", "A,0,5,s"), "there is no year 0")
  check(c("name,start,end,source", ",-5,-1,s"), "row 2, column 'name'")
  check(c("name,start,end,source", "A,-5,-1,"), "row 2, column 'source'")
  check(c("name,start,end,source", "A,-5,-1,s", "a,-9,-2,t"), "row 3: the period 'a' is already in the table")
})
