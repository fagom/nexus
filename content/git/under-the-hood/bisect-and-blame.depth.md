## How bisect chooses the next commit

Bisect treats history as a directed acyclic graph, not a line. Given a set of "good" commits and one "bad" commit, the candidates are the commits reachable from bad and not from any good. Git picks the commit that splits that set as evenly as it can, by counting the ancestors of each candidate, which is why it works on branched and merged history, not only on a straight line. The count in `roughly 2 steps` is the logarithm of the remaining candidate set. Because merges make the set non-linear, the "first bad commit" may be a merge, in which case the bug arose from the combination of two lines of work and needs a closer look at both parents. `--first-parent` restricts the search to the mainline.

## Skipping, terms and untestable commits

An untestable commit (it does not build, or the failure is caused by something unrelated) should be skipped, not guessed. When the skipped commits surround the culprit, Git can only report a range: "there are only skipped commits left to test", listing the possible suspects. Teams that merge broken intermediate states, for example through large squashed pull requests or non-buildable commits in a branch, make bisect harder, which is a reason to keep every commit buildable. Custom terms (`--term-old` and `--term-new`) let you bisect "when did it become fast" or "when did the warning disappear" without twisting the meaning of good and bad. `git bisect start --no-checkout` finds the commit without changing the working tree, useful when your test inspects history rather than files.

## The bisect run contract in detail

`git bisect run <cmd>` expects exit code 0 for old/good, 1 to 127 (except 125) for new/bad, and 125 for skip. Exit codes of 128 or more, or a command that cannot run, abort the bisect so that a broken script is not mistaken for a verdict. The command runs in the repository root with the candidate checked out. Since each step replaces the working tree, the script must not live in a tracked path, and any generated build output should be ignored or cleaned. For compiled projects, a good script rebuilds incrementally and returns 125 on a build failure. The final result is stored in `refs/bisect/bad`, and `git bisect log` can be replayed with `git bisect replay <file>`, which makes a bisect session shareable between colleagues.

## Blame internals and move detection

`git blame` walks backwards from the starting commit, comparing each commit's version of the file with its parent's and passing responsibility for unchanged lines to the parent until it finds the commit where each line first appeared in its current form. With `-M` it also checks for lines moved within a file and with `-C` for lines copied from other files modified in the same commit; repeating `-C` widens the search to earlier commits and any file. These options spend time but protect against refactors absorbing the blame. The porcelain format emits one header per commit and a repeated line group per source line, designed for tools and editors. IDE integrations that show the author inline are built on it.

## Ignoring noise: formatting commits and revs files

A project-wide reformat makes everyone the "author" of lines they never wrote. List those commits in a `.git-blame-ignore-revs` file at the repository root and run `git config blame.ignoreRevsFile .git-blame-ignore-revs`. Blame then passes responsibility through them to the previous meaningful change, and major hosting platforms honour the same file. A related rule for tidy history: do formatting in a separate, clearly labelled commit, so it can be ignored.

## Pickaxe, log -L and line history

`-S<string>` is implemented by comparing the occurrence count of the string in each commit with its parent's, so it detects additions and removals but not moves within a file that leave the count unchanged. `-G<regex>` instead reports commits whose diff has an added or removed line matching the pattern, so it also finds modifications that keep the count the same, at some cost in speed. `--pickaxe-regex` makes `-S` treat the text as a regex, and `--pickaxe-all` shows the whole changeset of any matching commit. `git log -L` uses the same machinery as blame to track a range of lines through changes, including across renames, and can follow a function by its name where Git has a language-aware pattern for it (configurable via `.gitattributes` with `diff=` drivers).

## Decisions and trade-offs

Bisect is fast but demands a reliable, automatable test and small, buildable commits; blame is quick but shows only the last change and can point at a reformat. Pickaxe and `log -L` answer deeper questions at the cost of slower searches. The tooling is only as good as the history it reads.

## How it fails

Bisect goes wrong with flaky tests, commits that do not build (use skip), swapped good and bad, or a script that lives inside the repository and changes as it moves. Blame misleads after mass reformatting or file moves, and people misuse it to assign fault instead of find context.

## In production

Teams keep a fast reproduction script for regressions, list formatting commits in a blame-ignore file, write commit messages that explain why, and run `git bisect run` in CI-like scripts to find the offending change automatically.

## Interview angles

- "How does git bisect work, and how many steps?" It binary-searches history between a good and a bad commit: about log2(N) tests for N commits.
- "How would you automate it?" `git bisect run` with a command that exits 0 for good, 1 to 127 for bad and 125 to skip; read `refs/bisect/bad`, then `bisect reset`.
- "Someone changed this line and I need to know why. What do you do?" `git blame` for the commit, `git log -L` for its history, then read the commit message and pull request; use `-w` and an ignore-revs file to see through formatting.
- "How do you find when a string was added?" `git log -S'text'` (or `-G` for a regex).
- "What makes a repository easy to bisect?" Small, focused commits that each build and pass tests, and a reproducible test.
