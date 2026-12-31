test_that("normalisation gives the canonical forms", {
  expect_equal(tm_normalise(c("c. 350 B.C.", "2nd half of the 4th c. BC", "not after 323 BC", "Ol. 100.1",
                              "\u2212350", "-400 - -350", NA)),
               c("circa 350 bc", "half 2 century 4 bc", "before 323 bc", "olympiad 100.1", "-350",
                 "-400 - -350", ""))
})
