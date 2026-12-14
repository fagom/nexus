## 1
Fixing a build may need reading a log, opening three files, editing one and running tests, and which three depends on what the log says. Use a fixed pipeline when the steps are known; it is cheaper and more predictable.

## 2
For example: search for the error, read the file, edit, run the test, see it still fail, read again. Each observation is added to the context, so the model reacts to real results. Ten steps can easily cost 100,000 tokens.

## 3
A loop might allow 30 steps, ₹50 of tokens and 15 minutes. The same failing command three times should end the run. Stopping with a clear report of what was tried is better than spending without progress.

## 4
If the process dies after sending an email at step 7, restarting from the top sends it again. Save state after each step and give side effects an idempotency key, so resuming continues from step 8.

## 5
Reading and searching can run freely. Deleting data, spending money or messaging a customer waits for a person who sees the exact action and arguments. Too many prompts and people approve without reading.
