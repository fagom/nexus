## 1
### Search: halve the range

A bug appeared sometime in the last 200 commits. Yesterday the checkout page worked; today the total is wrong. You could read 200 diffs, or check out commits one by one hoping to be lucky. **`git bisect`** does something smarter: a **binary search** through history.

You already know the idea from guessing a number between 1 and 100. Guess 50; "higher". Guess 75; "lower". Guess 62... In about seven guesses you have it, instead of up to a hundred. Bisect plays that game with commits. The diagram's first node is a **good commit** (it worked), the next is the tool, then a **bad commit** (it is broken), and the answer is the first bad commit.

#### Doing it by hand

```text
$ git bisect start
$ git bisect bad HEAD           # the current commit is broken
status: waiting for good commit(s), bad commit known
$ git bisect good HEAD~7        # this older one worked
Bisecting: 3 revisions left to test after this (roughly 2 steps)
[f5bd546ea7af...] change 4
```

You told Git one bad and one good commit. It checked out the commit **in the middle** (`change 4`) and told you roughly how many steps remain. Now you test: run the program, run the test, look at the page. Then tell Git what you saw:

```text
$ git bisect good        # change 4 works
$ git bisect bad         # the next one is broken
...
a64b0ad4c286ab4194f0a240da5a8d6325cd99f7 is the first bad commit
commit a64b0ad4c286ab4194f0a240da5a8d6325cd99f7
Author: Asha Rao <asha@example.com>
Date:   Tue Nov 14 22:31:20 2023 +0000

    change 6

 calc.py | 2 +-
 n6.txt  | 1 +
```

Each answer halves the remaining range, so for N commits you need about log2(N) tests: 7 for 100 commits, 10 for 1,000, 20 for a million. When one commit is left, Git names it as the **first bad commit**, with its message and diff. That commit is where the bug was introduced, and its author and message usually tell you why.

Finally, put things back:

```text
$ git bisect reset
```

This returns you to the branch you started on. Forgetting it leaves you in a detached HEAD in the middle of history, which confuses people. (`git bisect log` prints the whole story of your answers, which you can save and replay with `git bisect replay`.)

#### What bisect needs from you

1. **A bad commit** (usually `HEAD`) and **a good commit** (any older commit where it worked). If you do not know a good one, try a release tag, or go back in jumps until it works.
2. **A reliable test.** Each check must give the same answer every time. A flaky test misleads the search, and bisect trusts you completely.
3. **A linear-ish history.** It works with merges, but bisecting a branch with many merges can land on a merge commit; use `--first-parent` to follow only the mainline.

#### Skipping and special cases

- `git bisect skip` says "I cannot test this commit" (it does not build, say). Git picks a neighbour. Too many skips can leave a range of candidates instead of one answer.
- You can test for a **different** property: bisect is about "the first commit where X changed". Use `git bisect start --term-old=fast --term-new=slow` to bisect a performance regression, where "good" and "bad" are not the right words.
- If you mix up good and bad, `git bisect reset` and start again. Nothing is lost.

**Try it.** In the lab's second cell, bisect by hand with `bisect bad HEAD` and `bisect good HEAD~7`. Read the log it prints.

## 2
### Automate: let `bisect run` do it

Answering "good" or "bad" a dozen times is tedious and error-prone. If you can write the check as a command, let Git run the whole search. The second diagram node is the automation.

```text
$ git bisect start HEAD <good-commit>
$ git bisect run sh -c 'python -c "import calc,sys; sys.exit(0 if calc.f()>=0 else 1)"'
running 'sh' '-c' '...'
a64b0ad4c286ab4194f0a240da5a8d6325cd99f7 is the first bad commit
...
bisect found first bad commit
```

`git bisect run <command>` checks out each candidate, runs the command, and reads its **exit code**:

| Exit code | Meaning |
|---|---|
| `0` | this commit is **good** |
| `1` to `127`, except 125 | this commit is **bad** |
| `125` | **skip**: cannot test this commit |
| 128 and above | **abort** the whole bisect |

That is the whole contract, so almost anything can be the test: `make test`, `pytest tests/test_totals.py`, `./check.sh`, `curl -f localhost:8000/health`. Often you write a tiny script that reproduces the bug and exits non-zero when it appears. The lab's first task wraps this: given a good commit and a shell command, return the hash of the first bad commit.

#### Reading the result in code

Bisect stores the answer in a reference. After `git bisect run`, `refs/bisect/bad` is the first bad commit:

```text
$ git rev-parse refs/bisect/bad
a64b0ad4c286ab4194f0a240da5a8d6325cd99f7
$ git bisect reset
```

Read it **before** `bisect reset`, which removes the bisect references. The task's solution does exactly this order: start, run, read, reset.

#### Writing a good bisect script

- **Make it fast.** It runs `log2(N)` times, but each run might build the project. A 20-second test over 1,000 commits is about 3 minutes, still far better than any manual way.
- **Make it deterministic.** No network, no dates, no random data. A test that fails 1 time in 10 will eventually send bisect down the wrong path.
- **Test only the bug.** Write a small reproduction, not the whole test suite, so unrelated failures in old commits do not look like the bug. If old commits cannot build, have the script `exit 125` for "cannot build".
- **Keep the script outside the repository**, or it will be checked out and swapped for old versions as bisect moves. Put it in `/tmp` or untracked.
- **Build what you need.** If the code needs compiling, the script does `make || exit 125` first.

#### Why small, working commits help

Bisect points to a single commit, and the answer is only as useful as the commit is small and understandable. A commit titled "wip" that changed 40 files tells you little. A history of focused commits that each build and pass tests means bisect lands on one small change. This is a practical reason for the tidy-commit advice in the rewriting module: every commit should leave the code in a working state, so that any of them can be tested.

#### Bisecting without a failing test: a manual check script

Not every bug is a test failure. Maybe a page looks wrong. Then you bisect by hand, or script a screenshot comparison. Or bisect a **performance** regression: the script runs a benchmark and exits 1 if it is slower than a threshold. As long as there is a clear yes or no, bisect works.

**Try it.** Solve the first task, then read `git bisect log` in your head: it lists the sequence of good and bad answers Git recorded.

## 3
### Trace: blame, then follow the line

Bisect finds *when* a behaviour broke. Often the question is different: **who changed this line, and why?** You open a file, see something odd, and want its history. The last diagram node is the trace, and the tools are `blame` and the **pickaxe**.

#### git blame

```text
$ git blame calc.py
ee4076a2 (Asha Rao 2023-11-14 22:37:20 +0000 1) def f(): return -8
```

For each line of the file, `blame` shows the **commit** that last changed it, the **author**, the **date** and the **line number**. Despite the name, the point is context, not accusation: the commit hash leads to a message and a diff, which explain *why* the line is as it is. `git show ee4076a2` then tells the story. Good teams treat blame as a way to find the right person to ask, or the pull request with the discussion, and not as a way to assign fault.

Useful options:

- `git blame -L 10,20 file` limits to lines 10 to 20, and `-L :functionName` to a function.
- `git blame -w` ignores whitespace changes, and `-M` and `-C` detect lines moved or copied within or between files, so a reformat or a file split does not take over the blame.
- `git blame <commit> -- file` blames as of an older commit, so you can step further back.
- `git blame --porcelain` prints an easy-to-parse format with lines like `author Asha Rao`. The lab's second task reads `author ...` from it for a given line.
- `--ignore-rev <hash>` (or a `.git-blame-ignore-revs` file, configured with `blame.ignoreRevsFile`) skips formatting-only commits such as a project-wide reformat, so blame shows the meaningful author. Hosting platforms read the same file.

#### Blame shows only the last change

If a line was edited five times, blame shows the fifth. To see the whole story, ask for the history of those lines:

```text
$ git log -L1,1:calc.py --oneline -s
ee4076a change 8
e70e138 change 7
a64b0ad change 6
c6bde55 change 5
...
```

`git log -L start,end:file` follows the **lines** through history (and, with `-p` instead of `-s`, shows each diff). `-L :funcName:file` follows a function. It is the best answer to "how did this get this way?".

#### The pickaxe: when did this text appear?

```text
$ git log -S'-6' --oneline
e70e138 change 7
a64b0ad change 6
```

`git log -S<text>` lists commits where the **number of occurrences** of the text changed, so it finds the commit that added a string and the one that removed it. It is the classic tool for "when did we introduce this function name / config key / URL?" `-G<regex>` matches lines whose diff contains the pattern. Add `-p` to see the diffs.

Lines are fine for code, but what about a file that has been **renamed**? `git log --follow -- <path>` continues history across renames for one file. (Put the options before the path, as the real output shows: `git log --oneline -3 --follow calc.py` works, while `-3` after the path is an error.) And `git shortlog -sn` counts commits by author.

#### Which tool when

| Question | Tool |
|---|---|
| "Which commit broke it?" | `git bisect` |
| "Who last touched this line?" | `git blame` |
| "How has this line or function evolved?" | `git log -L` |
| "When was this string introduced or removed?" | `git log -S` or `-G` |
| "What happened to this file, including renames?" | `git log --follow` |

#### Using the answers well

1. **Read the commit message and the pull request**, not only the name. The message often says why, and the PR has the discussion.
2. **Check whether the commit is the real cause.** The blamed commit may be a reformat, a move, or a merge. Use `-w`, `-M`, `-C` or ignore-revs to get through it.
3. **Respect people.** "Who wrote this" is for asking, not blaming. Many teams call it `git annotate` or "history" for exactly this reason.
4. **Write better commit messages yourself**, because you are creating the answer to someone's future question. A message that says why a line exists saves hours.

#### Common mistakes

- **Forgetting `git bisect reset`**, leaving yourself detached in the past.
- **A flaky test**, which sends bisect the wrong way.
- **Mixing up good and bad** (very easy when the "good" is the broken behaviour). Use the custom terms.
- **Blaming the reformat commit.** Use `-w` or ignore-revs.
- **Putting the bisect script in the repository**, so it changes as you bisect.
- **Assuming the first bad commit is the whole story.** It is where the symptom starts; the design decision behind it may be older.

**Try it.** The harder task uses the pickaxe to find the commit that introduced a string. Compare its answer with what `git blame` says for the same line today.

#### A worked scenario: the slow report

The cafe's weekly report took 4 seconds last month and takes 90 seconds now. Nobody changed "the report". Asha has a tag `v2.3` from last month, where it was fast.

1. She writes `bench.sh`, outside the repo, which generates sample data, runs the report, and does `exit 1` if it takes longer than 10 seconds (and `exit 125` if the build fails).
2. `git bisect start HEAD v2.3` and `git bisect run ../bench.sh`. About eight steps over 250 commits later, Git names a commit titled "Load customer history for each order".
3. `git show` on it reveals the loop: a database query inside a loop, one per order. She fixes it by loading all at once.
4. To find out why anyone wrote it that way, she runs `git blame -L` on the function and opens the pull request, and learns the author needed the data for a new feature and did not know the report called the function in a loop. She adds a test for performance and writes the lesson in the PR description.

Four commands and a script found a bug that reading 250 diffs would have taken a day to find. And because the answer was one small commit, the fix was obvious.

#### Questions people ask at this point

**What if the bad commit is a merge?** Bisect reports it. Look at both parents, or rerun with `--first-parent`.

**Can I bisect without a good commit?** You need one. Try a tag or an old release, and double the distance until it passes.

**Does bisect change my files?** It checks out commits, so uncommitted work could clash. Commit or stash first, and `bisect reset` at the end.

**What does `git blame` show for a deleted line?** Nothing; the line is not there. Use `git log -S` or `git log -p` to find when it disappeared.

**How is `git log -S` different from `git grep`?** `grep` searches the current (or a given) tree; `-S` searches **history** for when text appeared or disappeared.
