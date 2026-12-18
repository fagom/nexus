## 1
### Branch: one branch per change

A pull request is not a Git feature. Git has no such thing. It is a feature of the **hosting platform** (GitHub, GitLab, Bitbucket and others) built on top of Git's branches and remotes. The name is historical: you ask the maintainers to **pull** your changes from your branch. Today it means a proposal, "please merge this branch into that one", with a page for discussion, review and automated checks attached.

Think of submitting a draft chapter to an editor. You do not hand over the only copy and walk away. You send a copy, the editor marks it up, you revise, and when everyone agrees it is added to the book. Your branch is the draft, the pull request is the cover note and the review thread, and the merge is the moment it goes into the book.

The first node of the diagram is your **feature branch**. A good pull request starts with a good branch.

#### The cycle, from the start

1. **Start from an up to date `main`.**

   ```text
   $ git switch main
   $ git pull --ff-only
   ```

2. **Create a branch for this one change.**

   ```text
   $ git switch -c add-idli
   ```

3. **Commit your work** in small, meaningful steps, as the earlier lessons described.
4. **Push the branch** to the shared remote, setting its upstream:

   ```text
   $ git push -u origin add-idli
   ```

5. **Open the pull request** on the platform, choosing `add-idli` as the source and `main` as the target. Most platforms print a link in the output of your first push. You can also use a command line client, such as GitHub's `gh pr create`.

The lab's first task, `open_branch`, is steps 2 to 4 in code: create the branch, commit, and push with tracking. After it runs, the shared repository has a new branch and `main` is untouched, which is the state the pull request starts from.

#### What makes a branch good for review

A reviewer has limited attention. You help them, and yourself, by making the change easy to review:

- **One purpose.** A pull request should do one thing: fix this bug, add this endpoint, rename that module. If the description needs the word "and", consider two pull requests.
- **Small.** Reviews of a few hundred lines are careful; reviews of several thousand are skimmed. Break large features into steps that each leave the project working.
- **Short-lived.** A branch that is merged within a day or two collides with fewer other changes.
- **Tidy commits.** Each commit should make sense alone. A later lesson on rewriting history shows how to clean up a messy series before asking for review.
- **A clear name.** `fix/empty-cart-crash` tells the team more than `patch-3`.

Branch names often include a ticket identifier, so that the platform can link the pull request to the task: `feature/PAY-142-retry-failed-charges`.

#### Branch protection: why you cannot push to main

Most teams **protect** `main` on the platform. Direct pushes are refused. Changes must arrive by pull request, with some number of approvals and passing checks. This is a rule of the platform, not of Git, and it means your push to `main` would be rejected with a message that points to the rule. It is a feature: it guarantees every change is reviewed and tested.

**Try it.** In the lab's first cell, the branch `add-idli` is created and pushed. Look at the output of `origin.git("branch")`: that is the shared copy, holding both branches.

## 2
### Review: the pull request itself

The pull request page is where a change becomes a conversation. The second and third diagram nodes are the **push** that publishes your branch, and the **review** that follows.

#### What happens on the page

When you open a pull request you write a **title** and **description**. A good description answers what and why: what changed, why it was needed, how to test it, anything risky, and a link to the ticket. The platform then adds:

- **The diff**: every change, against the target branch, which reviewers can comment on line by line.
- **Automated checks**: the continuous integration system builds the project and runs tests, linters and security scans, and reports pass or fail on the page. Many teams will not merge on red.
- **Reviewers**: people (or code owners, set by a `CODEOWNERS` file) asked to look.
- **A discussion thread**: comments, questions and suggestions.

A **draft pull request** says "not ready yet, but I want early feedback or a CI run". It is a good way to avoid surprising people with a large change at the last minute.

#### Responding to feedback

Reviewers ask for changes. You do not open a new pull request. You make the changes on the **same branch** and push:

```text
$ git switch add-idli
... edit ...
$ git commit -am "Address review: handle an empty menu"
$ git push
```

The pull request updates automatically to include the new commits, and checks run again. When the reviewers are satisfied they approve. Replying to each comment with either a fix or a reason keeps the thread easy to follow.

Some teams ask for fixup commits to be tidied before merge (squashing them into the commits they belong to), others merge with squash so it does not matter. Follow your team's rule. Do **not** rewrite the branch's history and force-push while someone is in the middle of reviewing it, because their comments can lose their place. If you must, say so on the page.

#### Keeping your branch up to date

Review takes time, and meanwhile other pull requests merge into `main`. When `main` moves, your branch falls behind, and the platform may warn that it conflicts or is out of date. Bring the new work in:

```text
$ git fetch origin
$ git merge origin/main
```

This is the lab's second task. It puts the new commits from `main` into your branch with a merge commit (or fast-forward if you have none). Then resolve any conflicts, run the tests, and push. Teams that prefer a linear history do `git rebase origin/main` here instead, which rewrites your branch's commits and so needs a force push; a later lesson explains when that is fine.

Updating early and often means small conflicts, resolved while the change is fresh in your mind.

#### Reviewing other people's work

Reading code is half of pull requests. A few habits make you a reviewer people value:

- **Read the description first**, then the diff, in the order that tells the story.
- **Run it** if the change is risky, or at least read the tests.
- **Be specific and kind.** "This loop is quadratic for large menus; a set would make it linear" beats "this is slow".
- **Separate must-fix from preference.** Label nits as nits.
- **Approve when it is good enough**, not when it matches how you would have written it.

Review is also how knowledge spreads in a team, so it pays for itself even when it finds no bugs.

**Try it.** In the lab's second cell a teammate merges a fix to `main` while your branch is open. Print the graph with `git log --graph --all` and see how the two lines have diverged.

## 3
### Merge: three ways to land it

The last diagram node is **main**, where the change ends up. When the review is approved and the checks are green, someone clicks the merge button. Most platforms offer three ways to merge, and they leave different histories. Knowing them is a standard interview topic and a real daily decision.

Suppose your branch has three commits, and `main` has moved on by one commit since you branched:

```text
main:    A---B---E
              \
add-idli:      C---D---F
```

#### 1. Create a merge commit

Git merges the branch into `main` with a merge commit, exactly like `git merge --no-ff`:

```text
main:    A---B---E-------M
              \         /
add-idli:      C---D---F
```

**Pros:** every commit is preserved, with its original author and hash, and the graph shows that the work was done in parallel. It is the most faithful record, and a branch can be reverted as a whole with one revert of `M`. **Cons:** the history has many merge commits and branching lines, which some people find noisy to read. `git log --first-parent` hides the noise.

#### 2. Squash and merge

All the branch's commits are combined into **one new commit** on `main`, with a single parent:

```text
main:    A---B---E---S      (S contains the changes of C, D and F)
```

**Pros:** `main` stays a clean straight line with one commit per pull request, and the messy "fix typo" and "address review" commits disappear. The squash commit message is often the pull request title, which makes history read as a list of features. **Cons:** the individual commits are lost, so a large change becomes one large commit, which is harder to bisect. Also, Git no longer knows `add-idli` was merged: `git branch --merged` will not list it, and you delete it by hand (or with the platform's automatic deletion). That is the lab's harder task: `git merge --squash add-idli` stages the combined changes, and you commit them yourself.

#### 3. Rebase and merge

The platform replays each of the branch's commits onto the tip of `main`, creating new commits with new hashes and no merge commit:

```text
main:    A---B---E---C'---D'---F'
```

**Pros:** a straight line **and** the individual commits are kept. **Cons:** the commits get new hashes, so your local copy of the branch no longer matches `main`, and conflicts can appear commit by commit. Each replayed commit should build and pass on its own, which not every branch guarantees.

#### Choosing

There is no universally right answer, but there are good defaults:

- Teams that want a **simple, readable `main`** and treat a pull request as the unit of change usually pick **squash**.
- Teams with **carefully crafted commits** (each one a reviewed, atomic step) usually pick **rebase** or **merge commits**.
- Projects that value an **exact record** prefer **merge commits**.

Pick one, write it down and set the platform to allow only that option, so that every pull request lands the same way.

#### After the merge

1. **Delete the branch** on the remote (most platforms offer a button or an automatic setting). The commits are safe in `main`.
2. **Update your local copy:**

   ```text
   $ git switch main
   $ git pull --ff-only
   $ git branch -d add-idli
   ```

   If you squash-merged, `-d` will refuse (Git cannot tell the branch was merged), and you use `-D` once you have confirmed the pull request is merged.
3. **Prune stale remote-tracking names:** `git fetch --prune`.

#### Common mistakes

- **Huge pull requests.** Nobody can review 4,000 lines. Split.
- **Committing to `main` directly** on a team that reviews. The platform may stop you; if not, you have skipped the safety net.
- **Merging with red checks** "because it is just a typo". The check that fails is often the one that matters.
- **Forgetting to update local `main`** after your branch merges, then branching from the stale one, which brings back conflicts.
- **Force-pushing a branch under review** without telling the reviewer.
- **Leaving branches around** after merge. Delete them.

**Try it.** The harder task, `squash_merge`, asks you to do the second option by hand. After it, compare the history on `main` with the branch's: one commit versus several, and no link between them.

#### A worked scenario: one pull request, start to finish

Asha is asked to add idli to the cafe menu. Here is the whole cycle with real commands.

```text
$ git switch main && git pull --ff-only          # start from the latest main
$ git switch -c add-idli                         # a branch for this one change
$ echo "idli" >> menu.txt
$ git commit -am "Add idli to the menu"
$ git push -u origin add-idli                    # publish; the output prints a link to open the pull request
```

She opens the pull request with the title "Add idli to the menu" and a short description: what changed, why (the kitchen now makes it) and how to check it (open the menu page). Continuous integration runs and passes.

Bob reviews and comments that the menu should stay in alphabetical order. Asha fixes it and pushes to the same branch:

```text
$ git commit -am "Keep the menu in alphabetical order"
$ git push
```

While this was happening, Priya merged a price fix into `main`. The platform shows "this branch is out of date". Asha brings the new work in:

```text
$ git fetch origin
$ git merge origin/main
$ git push
```

The checks run again on the merged result, and Bob approves. The team squash-merges, so `main` receives one commit titled "Add idli to the menu (#31)". The platform deletes the remote branch. Asha tidies her machine:

```text
$ git switch main && git pull --ff-only
$ git branch -D add-idli                         # -D because a squash merge hides the link
$ git fetch --prune
```

Notice how little of this is "advanced Git". The whole flow is branches, push, fetch and merge, which you have now practised. The skill is in the habits around them: small branches, clear descriptions, quick responses and merging `main` in early.

#### Questions people ask at this point

**Can I keep working while my pull request is open?** Yes. Make a new branch from your pull request branch (or from `main` if the work is independent) and continue. Avoid adding unrelated commits to the open branch.

**Should I force-push after review comments?** Not unless your team rewrites history on purpose. Plain new commits keep the reviewer's context. If you must tidy, say so on the page and use `--force-with-lease`.

**What if my pull request has conflicts?** Merge `origin/main` into your branch locally, resolve them as you did in the merging lesson, run the tests and push. The platform's web conflict editor works for simple cases.

**Who clicks merge?** By team policy: often the author, once approved, sometimes a maintainer or a merge queue.

**Does the reviewer need to check out my branch?** Not always. For risky changes, `git fetch origin add-idli` and `git switch add-idli` (or the platform's CLI) lets them run it.

**Why does my squash-merged branch still look unmerged to Git?** Because the squash commit has no link to your branch's commits. Git sees different commits with the same content. Confirm on the platform that it merged, then force-delete the local branch.
