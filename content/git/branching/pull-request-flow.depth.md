## Pull requests are refs on the server

When you open a pull request on GitHub, the platform also creates special references in the remote repository, such as `refs/pull/<number>/head` (the branch tip) and `refs/pull/<number>/merge` (a trial merge of the branch into the target). Continuous integration usually tests the **merge** ref, because what matters is whether the result of merging passes, not whether the branch passes in isolation. You can fetch these yourself with a refspec such as `+refs/pull/*/head:refs/remotes/origin/pr/*`, which lets you check out a colleague's pull request locally with `git switch origin/pr/142 --detach` or `gh pr checkout 142`. GitLab's merge requests work the same way with different reference names.

## Trunk-based development and feature flags

The pull request flow assumes branches are short. Teams practising trunk-based development take it further: branches live for hours, merge to `main` many times a day, and unfinished features are hidden behind **feature flags** so that `main` is always releasable. This reduces merge pain and makes continuous delivery possible. It demands good automated tests, because every merge may be deployed. The alternative, long-lived feature branches, defers integration cost to the end, which is when it is most expensive. Research on delivery performance (the DORA reports) consistently associates short-lived branches and frequent integration with higher performance.

## What each merge method does to history

A merge commit has two parents and preserves the branch. A squash commit has one parent and none of the branch's commits, so `git blame` points at the squash commit and the author is whoever made it (platforms usually add co-author trailers). A rebase merge creates new commits, so the original commit hashes in the pull request do not appear in `main`. This matters for tooling: `git bisect` is most useful when each commit on `main` builds, which favours squash or well-built rebased commits; `git revert` of a whole pull request is simplest with a merge commit or a squash; and anything that records commit hashes (release notes, cross-references) must record the **merged** hashes, not the branch's.

## Protecting the main branch

Common platform rules: require pull requests, require N approvals, dismiss stale approvals when new commits arrive, require status checks to pass and the branch to be up to date with `main`, require signed commits, require linear history, restrict who can push or force-push, and require review from code owners. A **merge queue** serialises merges: each pull request is tested together with the ones ahead of it, so two individually green pull requests cannot break `main` together. Queues matter on busy repositories where "up to date with main" would otherwise force a constant race of rebases.

## Stacked pull requests

Large changes can be split into a chain of dependent branches, each based on the previous one, with a pull request for each step, targeting the one below. Each is small and reviewable. The cost is bookkeeping: when you change an early branch, the later ones need rebasing onto it (`git rebase --onto` and the `--update-refs` option help), and a squash merge of the base breaks the later branches' ancestry. Tools such as Graphite, `git-branchless` and `spr` exist to manage this. It is an advanced technique, and worth knowing that it exists.

## Reviews at scale

Healthy teams measure review latency, the time from opening to first response, because slow reviews cause stale branches and conflicts. Common practices are: small changes, a rota or auto-assignment, a rule that review is the first task of the day, a written style guide so that reviews do not argue about taste, and automation (formatters and linters) that removes mechanical comments. Reviewers should look for design, correctness, tests, security and clarity, and leave formatting to tools.

## Decisions and trade-offs

Pull requests add a review gate and a record of discussion, but also latency. Small pull requests get faster, better reviews; large ones get rubber-stamped. Choosing who must approve, what checks must pass and how to merge is a balance between safety and speed.

## How it fails

Reviews fail when changes are too big, the description is empty, CI is flaky so people ignore it, or reviewers cannot run the change. Pull requests that sit for days go stale and conflict. Approving without reading is the quiet failure that makes the process theatre.

## In production

Production teams require checks and at least one approval, use CODEOWNERS to route reviews, add templates for descriptions, merge through a queue, delete the branch on merge, and track review latency as a team health measure.

## Interview angles

- "What is a pull request?" A platform feature for proposing a merge of one branch into another, with review, discussion and checks. Not part of Git itself.
- "Merge commit, squash or rebase: how do you choose?" By the history you want: faithful and branching, one clean commit per change, or linear with commits preserved. Consistency matters more than the choice.
- "How do you keep a long-running branch from conflicting?" Merge or rebase `main` into it often, keep it small, and split the work.
- "How would you review a large pull request?" Ask for it to be split; failing that read the description and tests first, review by commit, and run it.
- "Why test the merge result and not just the branch?" Because two correct changes can break each other when combined.
