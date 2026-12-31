# Bring the many ways of writing a date to one canonical string. The steps are those of
# the Python package's normalise.py, in the same order; the crosscheck compares the two.

.number_words <- c("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth",
                   "ninth", "tenth", "eleventh", "twelfth", "thirteenth", "fourteenth", "fifteenth",
                   "sixteenth", "seventeenth", "eighteenth", "nineteenth", "twentieth")

.letter <- "(?![a-z])"

.steps <- c(
  list(
    c("[\u2010\u2011\u2012\u2013\u2014\u2015\u2212]", "-"),
    c("[()\\[\\]]", " "),
    c("\\?", " ? "),
    c(paste0("\\bb\\.?\\s?c\\.?\\s?e\\.?", .letter), " bc "),
    c(paste0("\\bb\\.?\\s?c\\.?", .letter), " bc "),
    c(paste0("\\ba\\.?\\s?d\\.?", .letter), " ad "),
    c(paste0("(?<=[\\d ])c\\.?\\s?e\\.?", .letter), " ad "),
    c("\\bnot before\\b", " after "),
    c("\\bnot after\\b", " before "),
    c(paste0("\\b(?:terminus post quem|t\\.?\\s?p\\.?\\s?q\\.?|later than|post|after)", .letter), " after "),
    c(paste0("\\b(?:terminus ante quem|t\\.?\\s?a\\.?\\s?q\\.?|earlier than|ante|before)", .letter), " before "),
    c("\\bol(?:ympiad)?\\.?\\s*(\\d+)", " olympiad \\1")
  ),
  lapply(seq_along(.number_words), function(i) c(paste0("\\b", .number_words[i], "\\b"), paste0(" ", i, "th "))),
  list(
    c("\\b(\\d+)\\s?(?:st|nd|rd|th)\\b", "\\1th"),
    c("\\b(?:latter|last)\\s+half\\b", " half 2 "),
    c("\\blast\\s+quarter\\b", " quarter 4 "),
    c("\\b([12])th\\s+half\\b", " half \\1 "),
    c("\\b([1-4])th\\s+quarter\\b", " quarter \\1 "),
    c(paste0("\\b(\\d+)th\\s*(?:centuries|century|cent\\.?|c\\.|c)", .letter), " century \\1 "),
    c("\\b(\\d+)th\\b(?=.*\\bcentury\\b)", " century \\1 "),
    c("\\bmiddle\\b", " mid "),
    c("\\bmid-", " mid "),
    c("\\b(?:of|the)\\b", " "),
    c(paste0("\\b(?:circa|approximately|approx\\.?|about|around|ca\\.?|c\\.|c(?=\\s?-?\\d))", .letter, "?"),
      " circa "),
    c("\\b(\\d*0)\\s?'?s\\b", " decade \\1 "),
    c("\\s+to\\s+", " - "),
    c("\\s*-\\s*", " - "),
    c("^\\s*-\\s*(?=\\d)", "-"),
    c(" -\\s+-\\s+(?=\\d)", " - -"),
    c("\\b(circa|after|before) - (?=\\d)", "\\1 -"),
    c("(\\d+)\\s*/\\s*(\\d+)", "\\1/\\2"),
    c("[.,;:]+(?=\\s|$)", " "),
    c("\\s+", " ")
  )
)

#' Normalise a date expression
#'
#' Returns the canonical form in which the rules read a date: lower case, one spelling per
#' word (`bc`, `ad`, `circa`, `century 4`, `half 2`, `after`, `olympiad 100.1`, ...).
#'
#' @param text A character vector.
#' @return A character vector of the same length.
#' @examples
#' kn_normalise(c("c. 350 B.C.", "2nd half of the 4th c. BC"))
#' @export
kn_normalise <- function(text) {
  vapply(text, function(t) {
    if (is.na(t)) return("")
    s <- stringi::stri_trans_tolower(stringi::stri_trans_nfkc(enc2utf8(t)))
    for (step in .steps) s <- gsub(step[1], step[2], s, perl = TRUE)
    trimws(s, whitespace = "[ \t\r\n\f\v]")
  }, character(1), USE.NAMES = FALSE)
}
