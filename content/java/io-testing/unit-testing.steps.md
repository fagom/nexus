## 1
`var cart = new Cart(); cart.add(item, 2); assertEquals(1000, cart.totalCents());`. One behaviour per test, named for it, such as `totalMultipliesPriceByQuantity`. When it fails, the name alone should say what broke. Several unrelated assertions in one test hide the later ones.

## 2
`@ParameterizedTest` with `@CsvSource` runs the same check for 0, 1, 99 and 100 items. Put cases on both sides of every threshold, where off-by-one errors live. Each row is reported separately, so you see exactly which input failed.

## 3
Code that calls `Instant.now()` behaves differently at midnight and month end. Accept a `Clock` and pass `Clock.fixed(...)` in the test. Do the same for random seeds and ID generators. A test that passes on some days and fails on others will soon be ignored.
