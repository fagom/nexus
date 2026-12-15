## 1
A developer types in bursts, so a suggestion that takes a second is for code they have already written. Ask whether code may leave the company, which decides where models run.

## 2
Include the lines before and after the cursor, imported definitions and similar code found by an index. More context is not always better: it adds latency and distraction. Ranking what to include matters, since the whole budget may be only a few thousand tokens.

## 3
A small model answers in a couple of hundred milliseconds. Debounce requests, cancel on the next keystroke and cache, or most generated tokens are thrown away. Stop generating at the end of the line or block, which saves time and cost.

## 4
Explaining or refactoring can take seconds and benefits from the stronger model. Showing edits as a diff lets the developer accept part of it. Never apply an edit without the developer seeing it first.

## 5
A suggestion accepted and deleted a minute later was not useful. Measure retention after some minutes, latency and whether builds or tests break. Ask developers too, since numbers alone miss annoyance from unwanted pop-ups.

## 6
If the next characters typed match the suggestion, keep showing the remainder without a new request. This saves cost and avoids flicker. Each discarded request still cost compute unless it was cancelled on the server.

## 7
Sample how many accepted characters remain after ten minutes and after commit. Optimising raw acceptance rewards short, obvious completions. This needs only counts and diffs, not storing people's source code.
