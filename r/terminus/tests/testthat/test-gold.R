test_that("every row of the gold set reads as the Python package and the gold set say", {
  gold <- utils::read.csv(gold_path(), colClasses = "character", encoding = "UTF-8", na.strings = character())
  expect_gte(nrow(gold), 200)
  r <- tm_read(gold$text)
  num <- function(x) ifelse(is.na(x), "", terminus:::.num_vec(x))
  got <- data.frame(status = r$status, start = num(r$start), end = num(r$end), label = r$label,
                    rules = r$rules, stringsAsFactors = FALSE)
  want <- gold[, c("status", "start", "end", "label", "rules")]
  bad <- which(apply(got != want, 1, any))
  expect_equal(length(bad), 0, info = paste(gold$text[bad], collapse = "; "))
})
