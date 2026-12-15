## 1
Success means a change someone is willing to merge, so tests, readability and scope all count. Source code and credentials must stay where they are. Ask which repositories, what permissions and who reviews before designing.

## 2
State, meaning the task, steps taken and the files changed, is saved after each tool call, so a crash resumes. Limits on steps and spend end runs that are going nowhere.

## 3
The repository is cloned into a fresh machine that can reach only the package mirror and the code host. It is destroyed afterwards. A fresh machine also means one task's mistakes cannot affect the next.

## 4
Run the existing tests and the linter, and ask for a test that fails before the change and passes after. A model saying “fixed” is not evidence.

## 5
Give the reviewer a short description, what was checked and what was not. A large sprawling diff costs more to review than it saves. Link each change to the test or log line that justified it.

## 6
An agent may delete an assertion or hard-code the expected value. Run a hidden or protected test set and highlight any edit to tests in the summary.

## 7
After repeated failures, stop and report: what was tried, the error seen and the likely cause. A partial honest result beats a confident wrong one. Keep the branch so a person can continue from where the agent stopped.
