test_that("historical and astronomical years convert both ways, with no year 0", {
  pairs <- list(c(-1, 0), c(-2, -1), c(-350, -349), c(-776, -775), c(1, 1), c(14, 14))
  for (p in pairs) {
    expect_equal(terminus:::.to_astro(p[1]), p[2])
    expect_equal(terminus:::.from_astro(p[2]), p[1])
  }
  expect_error(terminus:::.to_astro(0), "no year 0")
  expect_equal(terminus:::.add(-1, 1), 1)
  expect_equal(terminus:::.span(-27, 14), 41)
})

test_that("labels and EDTF", {
  expect_equal(terminus:::.label_range(-400, -301), "400\u2013301 BC")
  expect_equal(terminus:::.label_range(-27, 14), "27 BC\u2013AD 14")
  expect_equal(terminus:::.label_range(-366, NA), "366 BC or later")
  expect_equal(terminus:::.label_range(NA, -323), "323 BC or earlier")
  expect_error(terminus:::.label_range(NA, NA), "at least one end")
  expect_equal(terminus:::.edtf_range(-375, -325), "-0374/-0324")
  expect_equal(terminus:::.edtf_range(-366, NA), "-0365/..")
  expect_equal(terminus:::.edtf_range(-400, -301, TRUE, TRUE), "-0399%/-0300%")
  expect_equal(terminus:::.edtf_year(-1), "0000")
})
