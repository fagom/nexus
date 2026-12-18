### What this is about
A model routes on descriptions. You lint them, find overlapping pairs, and build a tiny router to practise testing with a table of requests.

### What you need to know
- State what it does, when to use it and where it stops.
- Similar descriptions compete; Jaccard overlap of key terms finds candidates.
- A routing table of should-trigger, near-miss and unrelated requests is the test.

### What you'll do
Run the cell to see four skills. Then do the tasks.

## Task 1
Write `check_description(desc)` returning findings.

## Task 2
Write `keywords(desc)` and `overlaps(skills, threshold)`.

## Task 3
Write `route(skills, request, min_hits)` returning a skill name or `None`.
