## Where the reflog lives

Each reference with a reflog has a file under `.git/logs/`, mirroring the `refs/` layout: `.git/logs/HEAD` for HEAD, `.git/logs/refs/heads/main` for the branch `main`. Each line holds the old hash, the new hash, the committer identity, a timestamp with timezone, and a message (`commit: add dosa`, `checkout: moving from feature to main`). `git reflog` is just a friendly viewer over `git log -g --abbrev-commit --pretty=oneline`. Reflogs are enabled by default in non-bare repositories (`core.logAllRefUpdates`) and absent in bare ones, which is why a server usually cannot tell you where a branch used to be. Remote-tracking branches keep reflogs too, which is how `origin/main@{1}` tells you where the remote branch pointed before your last fetch.

## Garbage collection and reachability

An object is **reachable** if some reference, or a reflog entry, can lead to it. `git gc` removes unreachable objects after a grace period, and first expires reflog entries: `gc.reflogExpire` (default 90 days) for entries whose new value is still reachable and `gc.reflogExpireUnreachable` (default 30 days) for the rest. The sequence explains the practical window: a commit you reset away is unreachable from the branch, kept alive only by the reflog entry for about 30 days, then eligible for pruning once `gc.pruneExpire` (two weeks) has also passed since it became unreferenced. Automatic gc runs occasionally after commands like `commit` and `fetch` when loose objects pile up. Deliberate cleanup, such as removing a leaked secret from history, therefore needs `git reflog expire --expire=now --all` followed by `git gc --prune=now`, and even then every clone and fork elsewhere still has the object.

## ORIG_HEAD, FETCH_HEAD and friends

Several commands save the previous tip in a pseudo-reference before they change something: `ORIG_HEAD` (reset, merge, rebase, pull), `MERGE_HEAD` (during a merge), `CHERRY_PICK_HEAD`, `REBASE_HEAD`, `FETCH_HEAD` (what the last fetch retrieved). `git reset --hard ORIG_HEAD` is the quickest undo immediately after a bad merge or pull. Unlike the reflog it holds only the most recent value, so a second operation overwrites it. Use it as a reflex, and use the reflog when more time has passed.

## fsck, dangling objects and lost-found

`git fsck` verifies the object database and reports problems and **dangling** objects: commits, trees or blobs no reference reaches. A dangling commit is the typical remains of a reset or a dropped stash. `git fsck --lost-found` writes them under `.git/lost-found/` for inspection. Dangling blobs can be staged content that was `git add`ed but never committed, so `git fsck --lost-found` sometimes rescues files an editor mistake destroyed, provided they had been staged. It reports only what is still present, so after gc it may find nothing. When it does find commits, each is reported by hash only, with no message, so you inspect with `git show`, or sort by date with `git log --no-walk --date-order <hashes>`.

## Recovering work on the server side

Hosting platforms differ. Many keep deleted branches restorable for a limited time through a UI or API, keep pull request heads under `refs/pull/<n>/head` even after the branch is deleted (which is why a merged-and-deleted branch's commits are still fetchable), and record push events so an administrator can find the old tip of a force-pushed branch. A common technique is `git fetch origin refs/pull/42/head:rescued`. Teams that care protect important branches against force pushes and deletion, so recovery is rarely needed.

## Rebase, amend and the reflog together

Interactive rebase is the most common reason people search the reflog. The marker `rebase (start)` is the first line of a rebase's story, and the line just below it (older) is the pre-rebase tip. Resetting to it undoes the rebase. Amend leaves `commit (amend)` followed by the replaced commit. A complete undo of an operation is therefore "reset to the line below the operation's first reflog line", and a partial undo is "cherry-pick the one commit you want from the old chain".

## Decisions and trade-offs

The reflog makes most mistakes reversible, but only locally and only for a limited time, so it is a safety net and not a backup. Keeping entries longer costs disk; expiring them sooner frees space but shortens the window. Creating a branch or tag before a risky step is the durable form of the same idea.

## How it fails

Recovery fails when the work was never committed, when the reflog expired or was cleaned by an aggressive `gc`, when you act on the wrong `HEAD@{n}`, or when the mistake happened on someone else's machine or on the server, where no reflog exists.

## In production

Experienced engineers make a backup branch before large rewrites, check the reflog before assuming loss, and push important work early so a remote copy exists. Platforms record pushes and keep pull request refs, which helps when a branch is deleted or force-pushed.

## Interview angles

- "I ran `git reset --hard` and lost commits. How do you recover?" Find the old tip in `git reflog` and `git reset --hard` to it, or branch from it; it works only for committed work.
- "What is the difference between `git log` and `git reflog`?" Log walks ancestry from a commit; reflog records where your references have been, in time order, locally.
- "How long can you recover deleted work?" Roughly 30 to 90 days by default, until expiry and gc, and only locally.
- "Where would you look if the commit is not in the reflog?" `git fsck --lost-found` for dangling commits, the hosting platform's pull request refs, or a teammate's clone.
- "How do you make a risky operation safe?" Create a backup branch or tag first.
