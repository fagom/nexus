### What this is about
A coding agent writes code, runs the tests, reads the failure and tries again. The loop is simple; the difficulty is that an agent under pressure may "pass" by changing the tests instead of the code.

### What you need to know
- The test output is **feedback**: put it in the next request.
- The conversation grows each attempt: the previous code, then the failure.
- A retry limit bounds cost.
- A change can be green and still unacceptable: skipped tests, edited tests, weakened CI.

### What you'll do
Run the first cell: `run_tests(source)` returns `"ok"` or the error. The model is scripted. Then do both tasks.

## Task 1
Write `solve(model, task, max_attempts=3)`.
1. Ask the model; its reply is the source code.
2. If `run_tests` returns `"ok"`, return `(source, attempts_used)`.
3. Otherwise append the code as the assistant turn and `"Tests failed: ..."` as a user turn, and ask again.

After `max_attempts` failures return `(None, max_attempts)`.

## Task 2
Write `review(diff_files, tests_passed)`, where `diff_files` is `{path: added text}`. **Return** a sorted list, without duplicates, of:
- `"tests failed"`
- `"edited tests"`: a path under `tests/`
- `"skipped test"`: added text that skips or xfails a test
- `"ci change"`: a path under `.github/`
