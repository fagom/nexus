---
title: Which of the 1,000 mangoes was it?
level: intermediate
minutes: 10
summary: "Yesterday the total was right, today it isn't, with 200 commits in between. You don't read 200 diffs. You halve: eight questions, and you've got the culprit. Git even asks the questions itself if you give it a test. And blame then tells you why it was done."
outcomes:
  - Find a faulty commit with bisect
  - Let the search run by itself
  - Use blame without blaming anybody
  - Find deleted code in the history
key_points:
  - Halving, 1,000 commits need about 10 tests.
  - "bisect run does it by itself: 0 is good, 1 is bad, 125 is skip."
  - blame shows who last touched the line, not who made the mistake.
  - log -S finds where a text appeared or disappeared.
  - Small, working commits make all of this possible.
references:
  - {kind: docs, title: "git bisect", url: "https://git-scm.com/docs/git-bisect", source: Git, minutes: 12, why: "With the exit codes for run, and with your own words instead of good and bad."}
  - {kind: docs, title: "git blame", url: "https://git-scm.com/docs/git-blame", source: Git, minutes: 8, why: "The options -w, -M, -C and the list of ignored commits."}
  - {kind: docs, title: "Maintenance and Data Recovery", url: "https://git-scm.com/book/en/v2/Git-Internals-Maintenance-and-Data-Recovery", source: Pro Git, minutes: 15, why: "Also finds large files in the history, a related search."}
interview:
  - q: A test that was green a month ago is red. How do you find the cause?
    level: intermediate
    a: "If the error message doesn't tell me, git bisect. I need a good commit and a check with an exit code, then git bisect run with it. For 500 commits that's nine runs. The result is one commit, and if it's small, the cause is obvious. If the build doesn't work at some of them, the script returns 125, then it's skipped."
  - q: "blame shows a reformatting commit everywhere. What do you do?"
    level: intermediate
    a: "git blame -w ignores whitespace. For large formatting commits the hashes go into a file .git-blame-ignore-revs, configured with blame.ignoreRevsFile, GitHub respects it too. And git log -L shows the history of a few lines over many commits, instead of just the last."
---
A dealer gets 1,000 mangoes, lined up by the day of the harvest. From a certain day on, all are bad. Which was the first?

He doesn't bite into 1,000. He takes the one **in the middle**. Good? Then it's in the back half. The next middle. After ten bites he knows.

That's `git bisect`. The total was right last Tuesday, today it's wrong, and in between there are 100 commits.

:::slides
title: 16 commits, 4 questions
frames:
  - title: "We know the ends"
    text: "Commit 0 was good, 15 is bad."
    viz:
      - {type: array, title: commits, values: [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15], tones: {0: found, 15: bad}}
  - title: "Test 7: good"
    text: "0 to 7 are innocent."
    viz:
      - {type: array, title: commits, values: [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15], tones: {0: dim, 1: dim, 2: dim, 3: dim, 4: dim, 5: dim, 6: dim, 7: found, 15: bad}}
  - title: "Test 11: bad"
    text: "So between 8 and 11."
    viz:
      - {type: array, title: commits, values: [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15], tones: {0: dim, 1: dim, 2: dim, 3: dim, 4: dim, 5: dim, 6: dim, 7: found, 11: bad, 12: dim, 13: dim, 14: dim, 15: dim}}
  - title: "Test 9: good. Test 10: bad"
    text: "Commit 10 it is."
    viz:
      - {type: array, title: commits, values: [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15], tones: {0: dim, 1: dim, 2: dim, 3: dim, 4: dim, 5: dim, 6: dim, 7: dim, 8: dim, 9: found, 10: bad, 11: dim, 12: dim, 13: dim, 14: dim, 15: dim}}
:::

:::bars
title: Tests needed
unit: tests
caption: "log₂, rounded up. Ten times more history costs three or four more questions."
items:
  - {label: "16 commits", value: 4}
  - {label: "100", value: 7}
  - {label: "1,000", value: 10}
  - {label: "10,000", value: 14}
:::

By hand: `git bisect start`, `git bisect bad` (here it's broken), `git bisect good v1.4` (there it was right). Git goes to the middle, you try it out and say `good` or `bad`. At the end `git bisect reset`, and you're back where you were.

## Let Git do the asking

If you can write the question as a **command**, you go and fetch a tea. Here: does the total still come to 90?

```text
$ cat check.sh
[ "$(sh total.sh)" = 90 ]
$ git log --oneline | wc -l
100
$ git bisect start HEAD HEAD~99
Bisecting: 49 revisions left to test after this (roughly 6 steps)
[0aeee0be6220cba7597053ad14315e9f088391fb] Note 50
$ git bisect run sh check.sh | grep -A 6 'is the first bad'
79fb5ac7d816a628208900a72d10e8bb6c47030d is the first bad commit
commit 79fb5ac7d816a628208900a72d10e8bb6c47030d (HEAD)
Author: Ravi Kumar <ravi@example.com>
Date:   Fri Jan 2 06:10:00 2026 +0530

    Read the discount as a percentage
$ git bisect log | grep -c '^git bisect'
8
$ git bisect reset 2>/dev/null
```

(The count contains the `start` line as well.) With `bisect run pytest tests/test_total.py` it's just the same.

The exit code decides: **0** good, **1 to 124** bad, **125** "can't be tested, skip".

:::quiz
questions:
  - q: "The test for the bug only exists since today. How do you use it with bisect in old commits?"
    options: ["Not possible", "Commit it into each", "Put it outside the repository (or as an untracked file), it stays there when switching", "Use blame"]
    answer: 3
    why: "Bisect switches the tracked files. What Git doesn't know stays lying there."
  - q: "At one commit, the project can't even be built. What does your script return?"
    options: ["125: skip and take a neighbour", "1", "0", "Nothing"]
    answer: 1
    why: "With 1 you'd say \"the bug's in here\", and the search would go in the wrong direction. A wrong answer ruins everything after it."
:::

## And why was it done?

Now you know the commit. If you only have a strange line and want to know **where it comes from**:

```text
$ git blame -L 1,2 total.sh
^550ef11 (Asha Rao   2026-01-01 09:40:00 +0530 1) price=100
79fb5ac7 (Ravi Kumar 2026-01-02 06:10:00 +0530 2) discount=10 # percent
```

`git show <hash>` then shows the entire commit with its message and all the other files that belong to it. That's where the actual answer is, not in the name.

:::note
kind: insight
title: "\"Blame\" is an unfortunate word"
text: "It shows who **last touched** the line. Perhaps they only moved it, or corrected the spelling. And whoever wrote it had a reason, or a deadline. The question isn't \"who was that?\" but \"what did they know that I don't?\""
:::

:::compare
title: If blame is looking at the wrong thing
tabs:
  - label: Only formatted
    text: |
      `git blame -w` ignores spaces. For entire formatting commits: put their hashes in `.git-blame-ignore-revs`.
  - label: Only moved
    text: |
      `git blame -C -C` also looks in other files, to see where the lines came from.
  - label: The layer below
    text: |
      `git blame <hash>^ -- file`: how was it **before** this commit?
  - label: The whole story
    text: |
      `git log -L 10,20:file` shows each change to these lines, one after the other.
:::

## Looking for what no longer exists

Blame only knows lines that are there. If something's **disappeared**:

```text
$ git log --oneline -S 'discount' -- total.sh
550ef11 Calculate the total
```

`-S` ("pickaxe") finds commits in which the **number of occurrences** of a text changes, so where it came in or went out. That's why the commit from above isn't in the list: it changed these lines, but the word occurs just as often as before. For "changed in any way" there's `-G`.

:::sort
prompt: Which tool for which question?
buckets: [bisect, blame, "log -S"]
items:
  - {text: "Since when has the page been slow?", into: bisect, why: "Behaviour, not text. The script measures the time."}
  - {text: "Why does it say `sleep(3)` here?", into: blame, why: "The line's there, you're looking for its story."}
  - {text: "Who removed the check for negative amounts?", into: "log -S", why: "It's gone, so blame doesn't find it."}
  - {text: "Since when has the test been red?", into: bisect, why: "With `run`, by itself."}
:::

:::order
prompt: "From the bug to the repair"
items:
  - "Reproduce it reliably"
  - "Write a small test for it"
  - "Find a commit where it was green"
  - "`git bisect run`"
  - "Read the message and diff of the commit: what was the intention?"
  - "Repair it so that both the intention and the test are right"
why: "Simply undoing the commit often brings back the old bug it repaired."
:::

:::cards
title: What makes bisect strong or useless
items:
  - {front: "Small commits", back: "Result: 20 lines. The cause is obvious."}
  - {front: "One squash with 3,000 lines", back: "Result: \"somewhere in here\"."}
  - {front: "Commits that don't run", back: "Have to be skipped. In the end there are five suspects."}
  - {front: "Flickering tests", back: "One wrong answer, and you end up at an innocent commit."}
:::

:::video
youtube_id: D7JJnLFOn4A
title: "Git bisect tutorial. How to find a bad bug commit."
channel: Ihatetomatoes
minutes: 7
why: "A search from start to reset, with a real project."
:::

:::think
prompt: |
  A page has become slow. Somewhere in the last 400 commits. The measurement fluctuates: good is 180 to 260 ms, bad 380 to 600 ms, and now and then a good state takes 450 ms. How do you build a script for `bisect run` that you can rely on?
answer: |
  400 commits are 9 steps. If each answer is wrong with a probability of only 5%, the whole search goes wrong in about 37% of cases (1 − 0.95⁹). So each individual answer must be **very** reliable.

  1. **Measure several times and take the median or the minimum.** Slowness by chance only makes things slower and never faster, so the minimum of ten runs is a very stable number here.
  2. **A limit in the gap:** 320 ms, well away from both.
  3. **Doubt → 125?** Better not. Skipping doesn't make it clearer. When it's between 280 and 360, measure another 20 times.
  4. **The same conditions:** the same data, warm up first, nothing else on the computer. No download of packages during the measurement.
  5. **Can't be built → 125.** Important: separate it from "slow".

  ```text
  #!/bin/sh
  make -s build || exit 125
  best=$(for i in $(seq 10); do ./measure; done | sort -n | head -1)
  [ "$best" -lt 320 ]
  ```

  Try the script **first** on the known good and the known bad commit, five times each. If it gives the right answer ten times, start.

  And afterwards the cross-check: measure the found commit and its direct predecessor again. If the jump's there, you've got it. If not, one answer was wrong, and you've saved yourself an unpleasant conversation with somebody innocent.

  Perhaps there isn't a jump at all but 40 commits, each with 5 ms. Then bisect shows a random one. In that case only a curve over all the commits helps, so measuring continuously in the pipeline.
:::
