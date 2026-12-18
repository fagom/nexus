## Integration frequency is the real variable

Branching strategies differ mostly in one number: how long changes wait before meeting everyone else's changes. Research on software delivery (the DORA reports and the book Accelerate) consistently links short-lived branches and frequent integration with better delivery performance, along with automated testing and continuous integration. The mechanism is simple: conflicts, semantic clashes and bad assumptions are cheapest to find when the divergence is small. A strategy that lets branches live for weeks is therefore choosing to postpone and enlarge the integration cost. This is why **continuous integration** originally meant integrating to a shared line at least daily, and why running CI on a long-lived branch is not the same thing.

## Feature flags and dark launches

Trunk-based development depends on separating **deploy** from **release**. Code can be merged and deployed while remaining invisible to users behind a flag, and turned on gradually: for staff, for one percent of users, for one region. Flag systems range from a boolean in configuration to services with targeting rules and kill switches. The disciplines that keep flags healthy: give each an owner and an expiry, remove it when fully rolled out, test both states, and avoid nesting flags deeply. Flags also act as the fastest rollback, since turning a flag off is quicker than redeploying. They add risk too: a flag combination that nobody tested is a classic outage cause.

## Merge methods and their effect on tooling

History shape determines what other tools can do. `git bisect` works best on a history of small buildable commits, so squash merges give coarse answers (the whole pull request) while rebase-and-merge gives fine ones. `git revert` of a merge commit needs `-m 1` to choose the mainline parent, while reverting a squash commit is a plain revert. `git blame` on a squash shows the pull request's author for every line, losing the original commit authorship unless co-author trailers are kept. `git log --first-parent` gives a clean one-line-per-pull-request view of merge-commit histories. Changelog generators, release note tools and code-review archaeology all behave differently depending on the method, which is a further reason to choose consistently.

## Merge queues and batching

When many pull requests are open, the naive "update branch, rerun checks, merge" loop makes throughput collapse because each merge invalidates the others. A merge queue builds a temporary branch containing the pull request on top of the queue's predecessors, runs the required checks on that combination, and merges if they pass, optionally batching several to amortise slow suites. If a batch fails, it bisects automatically. The same idea appears in monorepo systems such as Bors, Mergify, GitHub merge queue and Gerrit submit queues. The guarantee is that `main` always equals something that has passed the tests, which is the property humans racing each other cannot provide.

## Release engineering with branches and tags

Release branches suit parallel maintenance. Mature projects document their support policy (for example the last two minor versions get fixes), and automate backports with labels or bots that open a pull request against each supported branch. Semantic versioning provides the contract, and pre-release identifiers (`1.4.0-rc.1`) and build metadata extend it. Signed annotated tags and reproducible builds let users verify what they run. For compliance, release branches combine with protected tags (so nobody can move or delete a release tag) and with an audit trail of who approved what. An alternative to long-lived release branches, used by some large web companies, is to cut a release **from** trunk by tagging and to forward-fix only, never maintaining old versions.

## Monorepos and branching at scale

Large monorepos typically allow only trunk-based work, because the number of interacting changes makes long-lived branches unmanageable. They rely on tooling to keep that safe: change-aware builds that test only affected targets, code ownership files for review routing, automated large-scale refactoring tools, and gating checks before submission. Branches are short-lived or replaced by stacked changes, where a series of small dependent changes is reviewed and landed in order. Tools that manage stacks (for example Graphite and Sapling-style workflows) rebase the stack automatically when the bottom change lands, which is the practical answer to "I have to wait for review but want to keep building".

## Decisions and trade-offs

Short-lived branches and frequent integration reduce merge pain, but need fast tests, quick reviews and feature flags. Release branches add support for several versions at the cost of backporting work. A squash merge cleans history and loses granularity; merge commits keep it and add noise.

## How it fails

Strategies fail when they do not match delivery: Git flow on a continuously deployed web app adds a pointless develop branch, trunk-based without tests breaks main, and mixed merge methods leave an unreadable history. Fixing only the release branch reintroduces the bug in the next version.

## In production

Production teams protect `main` with required reviews and checks, choose one landing method, use a merge queue when volume is high, tag every release with annotated tags, and automate backports and changelogs from conventional commits.

## Interview angles

- "Trunk-based, GitHub flow or Git flow, and how do you choose?" By delivery model: continuous deployment favours short branches off `main`; parallel supported versions justify release branches; avoid long-lived branches either way.
- "Squash, merge commit or rebase: tradeoffs?" Squash gives one clean commit per PR but loses granularity; merge commits keep the true history; rebase gives a linear history of every commit but rewrites the branch.
- "How do you ship a hotfix to production when main has unfinished work?" Branch from the released tag, fix, tag and deploy, then bring the fix onto main (cherry-pick or merge).
- "Why do long-lived branches hurt?" Integration cost grows faster than branch size, and context is lost while it grows.
- "What protects `main`?" Required reviews and checks, no force push or deletion, up-to-date requirement and a merge queue for high volume.
