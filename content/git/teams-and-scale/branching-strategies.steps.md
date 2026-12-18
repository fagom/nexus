## 1
### Models: three common shapes

Git lets you make as many branches as you like and says nothing about how to use them. That freedom is why every team ends up with an unwritten set of rules: where does new work go, how long may a branch live, who may touch `main`, and how do we ship? A **branching strategy** is simply those rules written down. Choosing one on purpose beats inheriting one by accident.

Think of a road network. Trunk-based development is a single wide motorway where everyone merges in often and in small groups. Git flow is a system of side roads and slip roads with signs for each kind of vehicle. Neither is "right"; the question is what traffic you have. The diagram runs from the developer, through a short branch and a pull request, to `main` and finally a release tag. That is the shape of the middle option.

#### Trunk-based development

Everyone integrates into one branch, `main` (the "trunk"), at least daily. Branches, if used, live for hours or a day or two, and are small. Work that is not ready for users is hidden behind a **feature flag**, a switch in code that keeps the new behaviour off in production. The trunk is always releasable, because a broken trunk stops everyone.

What you gain: integration problems show up immediately while they are small, merges are tiny, and there is no long "integration phase". It is the style associated with high-performing delivery teams, and it needs what makes it safe: fast automated tests, code review that happens within hours, and feature flags.

What it costs: discipline. You must break big changes into steps that each keep the product working, and you must be willing to merge code that is dormant.

#### GitHub flow

A simplification many web teams use: `main` is always deployable; to do anything, create a descriptively named branch from `main`; commit to it; open a pull request early for discussion; when it is reviewed and the checks pass, merge it to `main` and deploy from `main`. Delete the branch. Branches are short, but each change travels with a review. It is trunk-based development with a pull request in the middle, and it fits teams that deploy continuously.

#### Git flow

Described in 2010 for software that ships **versions**. It has two permanent branches, `main` (what is released, each commit a version) and `develop` (the next release being assembled), plus supporting branches: `feature/*` from and back to `develop`, `release/*` to stabilise a version, and `hotfix/*` from `main` for urgent fixes to production. It is a good fit when you must support several released versions at once, such as installed software, mobile apps going through store review, or libraries with long-lived major versions. For a web service that deploys many times a day it is mostly overhead, and its long-lived `develop` branch is exactly what trunk-based teams avoid. Even the author later noted that it is not suited to continuous delivery.

#### Choosing

| Question | Points to |
|---|---|
| Do you deploy from `main` many times a week? | trunk-based or GitHub flow |
| Do you need to maintain several released versions? | Git flow, or release branches on top of trunk-based |
| Is your test suite fast and reliable? | trunk-based needs it; invest first if not |
| Many contributors you do not know (open source)? | fork and pull request, a form of GitHub flow |
| Regulated releases with sign-off? | release branches and tags, with protected branches |

A useful rule is to prefer the **simplest** strategy that covers your release needs, and to add branches only when a real need appears. Teams that adopt Git flow "because it is standard" often discover they are paying for a release process they do not have.

#### Why short-lived branches matter

The cost of a merge grows faster than the size of the branch. A branch that lives a day conflicts with a day of other people's changes. One that lives a month conflicts with a month, and the people who wrote the clashing code have forgotten the details. This is the strongest argument behind every strategy that says "merge often". You already know the tools to keep branches current: rebase or merge `main` into your branch regularly, as in the rebase lesson.

**Try it.** In the lab's first cell, a feature is squash-merged into `main`. Print the graph and notice that `main` has one commit for the whole feature, and the feature branch is untouched.

## 2
### Landing: merge, squash or rebase

Whatever the strategy, a branch eventually has to land on `main`, and the **method** decides what history looks like afterwards. Hosting platforms offer three buttons, and they are not interchangeable. The second diagram node is the pull request where this choice is made.

#### Merge commit

`git merge --no-ff feature` joins the branch with a commit that has two parents. History keeps every branch commit and shows exactly when the work was integrated.

Good for: preserving the true story, keeping each branch's commits individually revertable as a group (revert the merge), and long-lived or shared branches.
Costs: a busier graph, and a main history full of "Merge pull request" commits and "fix typo" commits unless branches are tidy.

#### Squash merge

`git merge --squash feature` stages the combined change and you commit it as **one** commit; the branch's own commits do not enter `main`.

```text
$ git merge --squash feature
$ git commit -m "Add the feature"
```

Good for: a clean, one-commit-per-pull-request history on `main`; branches with messy "wip" commits; easy revert (one commit). It is the default for many teams for exactly these reasons.
Costs: the individual commits are lost from `main`, so bisect finds the whole feature, not the small step. The branch is not recorded as merged: Git does not know `feature` was integrated, so `git branch --merged` will not list it, and continuing to work on the same branch afterwards causes duplicate-change conflicts. After a squash, delete the branch. The lab's second task is this: one commit, no merge commit, the branch itself untouched.

#### Rebase and merge

The branch's commits are replayed one by one onto the tip of `main` and fast-forwarded in:

```text
$ git switch feature
$ git rebase main
$ git switch main
$ git merge --ff-only feature
```

Good for: a perfectly linear history that keeps each well-made commit, for teams that write tidy commits and want `git log` to read like a story.
Costs: commits get new hashes (so the branch's old hashes in review comments no longer match), conflicts are resolved per commit, and it demands that every commit is a good one, since all of them are kept. It rewrites the branch, so it applies only when the branch is yours alone. The lab's harder task is this method with `--ff-only`, which refuses to create a merge commit if a fast-forward is not possible.

#### Comparing the three

| | Merge commit | Squash | Rebase and merge |
|---|---|---|---|
| Branch commits kept on main | yes | no (one) | yes |
| Merge commit | yes | no | no |
| History | branched | linear | linear |
| Revert a whole PR | revert the merge | revert one commit | revert several |
| Needs tidy commits | not much | no | yes |

#### Decide once, enforce it

Most platforms let you allow only certain methods per repository. Pick one (or two, with a rule), set it in the settings, and document it. A common combination: squash for ordinary pull requests, a merge commit for a release branch coming back into `main`. The worst situation is a repository where everyone chooses differently, so the history is a mixture that is hard to read, bisect or revert.

#### Protecting main

Strategies rely on `main` staying healthy. Branch protection rules usually require: a pull request (no direct pushes), a number of approving reviews, passing status checks (tests, linters), up-to-date branches before merging, and no force pushes or deletion. These rules are what turn "we agree to review" into "it cannot be skipped by accident". Add a **CODEOWNERS** file so that changes to sensitive paths ask the right people.

#### Merge queues

On a busy repository each merge makes every other open pull request stale, and if each must be rebased and retested before merging, people spend their day re-running checks. A **merge queue** serialises it: approved pull requests enter a queue, the platform tests each one combined with the ones ahead of it, and merges them in order. It keeps `main` green without humans racing. Useful when you have dozens of merges a day.

**Try it.** Make a feature with three commits and land it the three ways in three scratch repositories. Compare `git log --oneline --graph` in each. The difference is the whole lesson.

## 3
### Releases: branch and tag

Shipping software means being able to say "version 1.4 is exactly this" and, later, "fix the bug in 1.4 without including what we have built since". Git gives you two simple tools: a **tag** to name a version and a **branch** to maintain it. The last diagram node is the release tag.

#### Tags name versions

```text
$ git tag -a v1.0 -m "Release 1.0"
$ git push origin v1.0
```

An **annotated** tag (`-a`) is a full object with the tagger, date and message, and can be signed. A lightweight tag is just a name. For releases always use annotated tags, and treat published tags as **immutable**: moving a tag that others have is like rewriting public history, and package managers, build systems and users will have cached the old one. (Tags are not pushed by default; `git push --tags` or push each by name.)

Use a consistent scheme. **Semantic versioning** (`MAJOR.MINOR.PATCH`) says: bump MAJOR for incompatible changes, MINOR for compatible features and PATCH for compatible fixes. It lets users read risk from the number, and it is what many tools assume.

#### Release branches

A release branch is a place to **stabilise** and later **maintain** a version while `main` moves on:

```text
$ git switch -c release/1.0      # from main, when features are done
$ git tag -a v1.0 -m "Release 1.0"
$ git switch main
```

That is the lab's first task: branch, tag on the branch, return to `main`. From now on, `main` can get the 1.1 features while `release/1.0` receives only fixes. A bug found in 1.0 is fixed **on main first**, so it is not forgotten in the next version, and then **cherry-picked** to the release branch with `git cherry-pick -x <hash>` (the earlier lesson showed `-x`). A new patch release is tagged `v1.0.1` on that branch. This "fix forward, then backport" rule prevents the classic mistake of fixing 1.0 and silently reintroducing the bug in 1.1.

Do you need release branches at all? If you deploy `main` continuously and keep only one live version, no: a tag per deploy, or none, is enough. If you must support several versions, yes. Add the machinery when the need exists.

#### Hotfixes

For an urgent production bug when `main` contains unfinished work, branch **from the released tag or branch**, fix, release, then bring the fix back to `main`:

```text
$ git switch -c hotfix/rounding v1.0
... fix and test ...
$ git tag -a v1.0.1 -m "Hotfix: rounding"
$ git switch main
$ git cherry-pick -x <fix>
```

In trunk-based teams with continuous deploys the "hotfix" is simply the next small change to `main`, shipped fast.

#### Feature flags versus feature branches

A long-running feature can live on a branch (and drift away from `main`), or it can be merged in small steps behind a flag, off until ready. Flags trade branch complexity for runtime complexity: stale flags must be removed, and tests must cover both settings. Most teams that practise trunk-based development use flags; a flag with an owner and an expiry date is far cheaper than a six-week branch.

#### Changelogs and conventional commits

Releases are easier when commit messages are structured. The **Conventional Commits** convention (`feat:`, `fix:`, `docs:`, `chore:`, with `!` for breaking changes) lets tools generate changelogs and choose the next version number automatically: a `feat` bumps MINOR, a `fix` bumps PATCH, a breaking change bumps MAJOR. The next lesson shows a hook that enforces the format.

#### Common mistakes

- **Adopting Git flow without needing versions**, and maintaining a `develop` branch for nothing.
- **Long-lived feature branches** that diverge and merge painfully.
- **Mixing merge methods** so history is inconsistent.
- **Fixing only the release branch** and forgetting `main`.
- **Moving or deleting a published tag.**
- **Direct pushes to `main`** because protection is off, until the day someone pushes a broken build.
- **Not tagging**, then being unable to say what shipped.

**Try it.** In the lab's third task, `main` has a commit the branch does not. Land the branch with no merge commit. Compare the log to the output of a plain `git merge`.

#### A worked scenario: choosing for a growing team

A five-person team builds a cafe ordering web app and deploys on every merge. They have a fast test suite and use pull requests. Choice: **GitHub flow with squash merges**, branches named `feature/short-description`, a protection rule that requires one review and green checks, and a deploy from `main`. A tag `v2026.12.18` marks each deploy (automated).

A year later they ship a mobile app too. App store reviews take days and customers stay on old versions for months. Now they need **release branches** for the mobile app only: `release/3.2` is cut when a version goes to review, receives only fixes (cherry-picked from `main` with `-x`), and is tagged `v3.2.0`, `v3.2.1`. The web app keeps deploying from `main`. They did not adopt the whole of Git flow; they added exactly the part that matched a new need.

Later, a 30-person team arrives and `main` merges pile up. They turn on a **merge queue**, so each pull request is tested with the ones ahead of it. The strategy changed three times in a year, each time because of a real pressure and never for fashion. That is the real lesson: strategy follows the shape of your delivery.

#### Questions people ask at this point

**Should I delete branches after merging?** Yes. The commits are on `main` (or, for a squash, replaced by one). Platforms can delete automatically.

**What name should a branch have?** Descriptive, short and consistent, such as `feature/loyalty-card` or `fix/rounding-error`, or with the ticket id. Many teams enforce a pattern.

**Can I mix strategies across repositories?** Yes, and you should if their delivery differs. Just document each.

**Is `develop` obsolete?** For continuously deployed products, mostly. For versioned products, an integration branch can still make sense.

**What is a monorepo's strategy?** Almost always trunk-based, with tooling that tests only what changed, because a single huge branch model would not scale.
