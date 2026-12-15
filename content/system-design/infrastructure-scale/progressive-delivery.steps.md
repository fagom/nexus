## 1
That is good news, because a change can be reversed. Know what changed, and make every change observable and revertible. Freezing all change is not the answer, since fixes and security patches are changes too.

## 2
Choose the canary so it receives representative traffic. Too small a sample hides rare errors. Pick users by a stable ID, so one person does not flip between versions on each request.

## 3
Comparing with yesterday confuses a release with a traffic change. A side by side control removes that. Watch business numbers such as completed orders too; a release can be healthy technically and broken for users.

## 4
A memory leak or a daily job shows only after hours. Automatic rollback on a breached metric acts faster than a person. Write the stop conditions down before starting, so nobody argues them during a bad rollout.

## 5
During a rollout both versions run, and a rollback must still read what the new one wrote. Removing the old column in the same release is the classic mistake that makes rollback impossible.

## 6
Deploying and releasing become separate: the code ships quietly and exposure is a decision made later. Delete flags once fully on, or the combinations become impossible to test.

## 7
Restore service before finding the cause. Write the review without blame, with owners for each action. Rolling back is usually quicker and safer than writing a fix under pressure.
