## JUnit

Tests are methods annotated `@Test`; `@ParameterizedTest` with `@CsvSource` or `@MethodSource` runs one body with many inputs. `@BeforeEach` prepares fresh state. AssertJ gives readable assertions: `assertThat(result).containsExactly(1, 2)`.

## What to test

Boundaries (empty, one, many, maximum), error paths and every bug you fix. Name tests after behaviour: `rejectsOverdraft`, not `testWithdraw2`.

## Decisions and trade-offs

- **Coverage** shows what was not run, not what was checked. Chasing a percentage produces tests with no assertions.
- **Test-first** helps with clear rules; exploratory code may need a sketch first.
- **Real dependencies or fakes?** Use a real database in integration tests; an in-memory substitute behaves differently in SQL details.

## How it fails

- Tests that depend on execution order pass alone and fail together.
- `Thread.sleep` to wait for asynchronous work is slow and still flaky.
- Tests that assert on internal calls break on every refactor and catch no bugs.
- A test that was never seen failing may not test anything.

## In production

The test suite is what lets a team deploy often. Keep it fast enough to run on every push, quarantine and fix flaky tests promptly, and add a regression test with each incident fix so it cannot return unnoticed.
