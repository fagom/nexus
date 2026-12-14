## 1
Outputs vary and a change can help one kind of input while hurting another, so it needs many cases scored the same way each time. The platform makes running them cheap enough to do on every change.

## 2
Each case has an input, expected behaviour and tags such as language or topic. Versioning means last month's score can be reproduced. Keep answers out of any training data. A held-back portion guards against tuning to the test.

## 3
Exact match, schema checks and unit tests come first. Judges handle open text, and a human sample keeps the judges honest. Spend money on judges only where code cannot decide.

## 4
If the new version fixes 12 cases and breaks 10, the net gain is probably noise. Read the broken ones before deciding. Running each case several times shows how much is chance.

## 5
A fast set keeps developers moving; the full one, including safety cases, gates the release. Publish the results beside the change so reviewers see them. Block the release if any safety case fails, whatever the average.

## 6
A failure that reached a user should never recur unnoticed, so it becomes a test, with personal data removed. This way the set grows exactly where the system is weak. Tag each with the incident it came from.

## 7
Old cases drift from real use, and teams tune to the ones they see. Held-out cases show whether gains are real. Review the set on a schedule, not only after incidents.
