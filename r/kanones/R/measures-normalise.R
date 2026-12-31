# Bring the many ways of writing a measure to one canonical string, as in the Python package's
# measures/normalise.py, in the same order.

.fraction_chars <- c("\u00bd", "\u00bc", "\u00be", "\u2153", "\u2154", "\u215b")
.fraction_texts <- c("1/2", "1/4", "3/4", "1/3", "2/3", "1/8")
.measure_words <- c("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
                    "twelve")

.measure_steps <- c(
  list(
    c("[\u2010\u2011\u2012\u2013\u2014\u2015\u2212]", "-"),
    c("[()\\[\\]]", " "),
    c("\\?", " ? "),
    c("(?<=\\d),(?=\\d{3}(?!\\d))", ""),
    c("\\bm\\.\\s?p\\.?(?=\\s|$|,)", " mp "),
    c("\\b(?:circa|approximately|approx\\.?|about|around|ca\\.?|c\\.|c(?=\\s?\\d))(?![a-z])\\s*", " circa "),
    c("\\bhalf\\s+(?:a|an)\\b", " 1/2 "),
    c("\\b(?:a|an)\\b", " 1 ")
  ),
  lapply(seq_along(.measure_words), function(i) c(paste0("\\b", .measure_words[i], "\\b"), paste0(" ", i, " "))),
  list(
    c("\\b(?:of\\s+)?(?:silver|gold|bronze|electrum)\\b", " "),
    c("\\b(?:and|of|the)\\b", " "),
    c("\\s+to\\s+", " - "),
    c("\\s*-\\s*", " - "),
    c("[.,;:]+(?=\\s|$)", " "),
    c("\\s+", " ")
  )
)

.measure_normalise <- function(text) {
  s <- enc2utf8(text)
  for (i in seq_along(.fraction_chars)) {
    s <- gsub(.fraction_chars[i], paste0(" ", .fraction_texts[i], " "), s, fixed = TRUE)
  }
  s <- stringi::stri_trans_tolower(stringi::stri_trans_nfkc(s))
  for (step in .measure_steps) s <- gsub(step[1], step[2], s, perl = TRUE)
  trimws(s, whitespace = "[ \t\r\n\f\v]")
}

.uses_number_words <- function(text) {
  pattern <- paste0("[\u00bc-\u00be\u2153\u2154\u215b]|\\d/\\d|\\b(?:a|an|half|",
                    paste(.measure_words, collapse = "|"), ")\\b")
  grepl(pattern, stringi::stri_trans_tolower(enc2utf8(text)), perl = TRUE)
}
