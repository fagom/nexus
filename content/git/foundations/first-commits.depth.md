## What a commit does, precisely

`git commit` does four things in order. It takes the staging area and writes it as a set of **tree** objects (the snapshot). It writes a **commit** object that names that top-level tree, the current commit as parent, the author and committer with timestamps, and your message. It then moves the **current branch** to point at the new commit. Finally it updates `HEAD` indirectly, since `HEAD` points at the branch. Nothing about your working folder changes, which is why committing is instant and safe. Because the branch only moves forward by pointing at a new commit, the old commit is untouched and still reachable as the new commit's parent.

## Author and committer are different

A commit records two identities: the **author**, who wrote the change, and the **committer**, who recorded it in this repository. Usually they are the same person. They differ when someone applies another person's patch, when a maintainer cherry-picks or rebases a commit, or when you amend a colleague's work. Environment variables such as `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE` set the timestamps, which the lab helper uses to make results repeatable. Remember that the identity is self-declared: anyone can claim any name. Signed commits are the way to prove it.

## Empty commits and no-op commits

Git refuses to commit when nothing is staged ("nothing to commit"). That guard is helpful, because accidentally empty commits are noise. There are legitimate reasons to make one anyway, such as triggering a CI run: `git commit --allow-empty -m "Trigger build"`. Use it sparingly and explain it in the message.

## Staging is cheap, and so is reversing it

Because staging only copies content into the index, nothing is lost by staging the wrong thing. `git restore --staged <file>` takes it back out. What *can* be lost is the working folder: `git add` followed by an edit followed by `git restore <file>` throws away the edit. Treat the working folder as the one place Git does not protect.

## Messages are part of your engineering output

Teams that care about history tend to be teams that debug quickly. Three habits pay for themselves. First, write the subject so that a one-line log reads like a table of contents of the project. Second, put the **why** in the body: the constraint, the bug report, the decision and the alternatives you rejected, because the code already says what. Third, reference the ticket or issue so that people can find the discussion. When you later run `git blame` on a strange line, the message is often the only explanation that survives.

## Patch mode and clean history

`git add -p` is the tool that turns a messy working folder into a clean history. Combined with `git diff --cached` as a review step, it is how experienced developers produce commits that are each one idea, even after hours of mixed edits. The same idea exists for other commands: `git restore -p`, `git reset -p`, `git stash -p` and `git checkout -p` all let you pick hunks instead of whole files.

## Performance and big repositories

`git status` compares the working folder with the index by checking file metadata first and reading content only when the metadata changed. On enormous repositories this can still be slow, so Git has options such as a file-system monitor (`core.fsmonitor`) and the untracked cache (`core.untrackedCache`). If `git status` takes seconds in a large project, that is the place to look, not at your habits.

## Decisions and trade-offs

Small, focused commits are easier to review, revert and bisect, but too many tiny commits of unfinished work create noise; the usual compromise is to commit freely while working and tidy before sharing. The staging area costs an extra step, and in return lets you split one messy working folder into several clean commits. Messages that say why, not just what, take thirty seconds now and save hours later.

## How it fails

Typical mistakes are committing generated files or secrets, a wrong author identity on work commits, a vague message such as 'fix', and staging everything with `git add .` without reading the diff. A commit hook that fails, or a merge conflict marker accidentally committed, can leave a broken state in history; reading `git status` and `git diff --staged` before committing prevents most of these.

## In production

In practice commit messages follow a convention (Conventional Commits or an issue key prefix) so that changelogs, release tooling and reviewers can read history. Teams run a pre-commit check for formatting and secrets, require a clean, reviewed pull request, and set the author identity per repository where personal and work accounts mix.

## Interview angles

- "Walk me through what happens when you run `git commit`." Staging area becomes trees, a commit object is created with the tree and parent, the branch pointer moves, working folder untouched.
- "What is the difference between `git diff` and `git diff --cached`?" Unstaged edits versus what is staged for the next commit.
- "What makes a good commit?" One logical change, working state where possible, a clear imperative subject and a body that explains why.
- "How do you split a messy set of edits into several commits?" `git add -p` (or `git add <files>`), review with `git diff --cached`, commit, repeat.
