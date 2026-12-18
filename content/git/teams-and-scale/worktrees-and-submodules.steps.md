## 1
### Worktrees: two folders, one repository

You are halfway through a feature, the tests are running in the terminal and will take ten minutes, and a colleague asks you to look at a bug on another branch. In the earlier lesson you learned to **stash**: shelve your work, switch, look, switch back, unstash. That works, but it disturbs everything: the running tests see their files change, your editor reloads, your build cache is invalidated. What you really want is two folders, each with its own branch, at the same time.

Git has exactly that: **worktrees**. A repository normally has one working folder next to its `.git` directory. A **linked worktree** is an additional working folder attached to the *same* repository. They share all the history, objects and branches, and each has its own checked-out branch, its own index and its own files. The diagram starts at the repository, goes through the worktree tool, to a second folder.

#### Creating one

```text
$ git worktree add ../hotfix-tree hotfix
HEAD is now at 876e728 start
$ git worktree list
/tmp/nexus-git-wmdpt8yx/repo         876e728 [main]
/tmp/nexus-git-wmdpt8yx/hotfix-tree  876e728 [hotfix]
```

(Real output; the folder names are the lab's temporary ones.) `git worktree add <path> <branch>` creates the folder `<path>` and checks out the existing branch `hotfix` there. To create a new branch at the same time, use `-b`: `git worktree add -b hotfix ../hotfix-tree` (the lab's first task), optionally followed by a starting point such as `origin/main`. `git worktree list` shows every worktree with its commit and branch.

Now `cd ../hotfix-tree`, edit, commit, run tests: the main folder is untouched, and your ten-minute test run keeps running. Because the history is shared, a commit made in one worktree is immediately visible in the other: `git log hotfix` from the main folder shows it. There is nothing to fetch or copy.

#### One branch, one worktree

Git refuses to check out the same branch in two worktrees, because two folders editing one branch would trample each other's index:

```text
$ git switch hotfix
fatal: 'hotfix' is already used by worktree at '/tmp/nexus-git-wmdpt8yx/hotfix-tree'
```

If you need to look at the same commit twice, use a **detached** worktree: `git worktree add --detach ../inspect <commit>`.

#### Cleaning up

```text
$ git worktree remove ../hotfix-tree
$ git worktree list
/tmp/nexus-git-wmdpt8yx/repo  876e728 [main]
```

`git worktree remove` deletes the folder and the bookkeeping (it refuses if there are uncommitted changes unless you pass `--force`). If you delete the folder by hand, Git still remembers it, and `git worktree prune` cleans up the stale entries. `git worktree lock` protects a worktree on removable storage from being pruned. Inside a linked worktree, `.git` is not a folder but a small **file** pointing back at the main repository's `.git/worktrees/<name>` directory; that is how Git knows they belong together.

#### When worktrees shine

- **Context switches** without stash: a hotfix while a long task runs.
- **Reviewing a pull request** in its own folder, running it without disturbing your work.
- **Long builds and test runs** on one branch while you code on another.
- **Comparing versions** side by side in two editor windows.
- **Parallel AI coding sessions or scripts**, each on its own branch in its own folder, with no risk of two jobs editing the same files. This is increasingly common.

Costs: each worktree is a full checkout of the files (not of the history, which is shared), so for a very large working tree they take disk space; dependencies and build caches such as `node_modules` are per folder; and tools that assume one folder per repository can be confused.

**Try it.** In the lab's first cell, create a worktree and try to switch to the same branch in the main folder. Read the error message.

## 2
### Submodules: a pinned commit of another repository

Sometimes your project depends on code that lives in **another repository**: a shared library, a vendored dependency, a set of common configuration files. How do you include it? Options: copy the files in (and lose their history and updates), use a package manager (when the code is published as a package), or, in Git, make it a **submodule**.

A submodule is not a copy of files. It is a **pointer**: the parent repository records "at this path, use repository X at **exactly this commit**". The diagram's second idea is that pointer, the pinned commit of another repository.

#### Adding one

```text
$ git submodule add <url> vendor/lib
$ git status -s
A  .gitmodules
A  vendor/lib
```

(In the lab, with a local path as the URL, you must also allow the file protocol: `git -c protocol.file.allow=always submodule add ...`, because newer Git blocks local-path submodules by default for security. Real remote URLs need no such flag.)

Two things were staged. `.gitmodules` is a small text file that lists each submodule's path and URL:

```text
[submodule "vendor/lib"]
	path = vendor/lib
	url = <the repository's URL>
```

And `vendor/lib` itself was staged as a special entry of mode **160000**, called a **gitlink**. Look inside the commit (the lab's check does):

```text
$ git ls-tree HEAD vendor/lib
160000 commit 079322d4551f13170193a77cff41fc75436cf18e	vendor/lib
```

There are no files, and no subtree: the parent's tree stores the **hash of one commit of the other repository**. That is the whole idea. The parent says exactly which version of the library it was built against, so checking out an old parent commit gets the matching old library.

`git submodule status` shows the state: the commit hash, the path, and the branch or tag name if known.

```text
$ git submodule status
079322d4551f13170193a77cff41fc75436cf18e vendor/lib (heads/main)
```

A leading `-` means not initialised, `+` means the checked-out commit differs from the recorded one, `U` means conflicts.

#### Cloning a repository that has submodules

A plain `git clone` creates empty folders for submodules. Either clone with `git clone --recurse-submodules <url>`, or afterwards run `git submodule update --init --recursive`. Forgetting this is the number one cause of "the build says the library is missing". CI scripts need it too (most platforms have a checkbox).

#### The submodule is its own repository

Inside `vendor/lib` there is a normal Git repository (its `.git` is a file pointing into the parent's `.git/modules/`). You can `cd` in, see its own `git log` and `git status`, make commits and push them to the library's own remote. When you check out a recorded commit, the submodule is in a **detached HEAD**, so if you intend to change the library, `git switch main` inside it first.

#### Why submodules have a bad reputation

They are precise and they are sharp. People forget to initialise them, forget to push the submodule's commit before pushing the parent (leaving the parent pointing at a commit that exists only on one laptop, so others cannot fetch it), and get confused by detached HEADs and by two repositories needing separate commits. The rule that avoids most pain: **push the submodule first, then the parent.** `git push --recurse-submodules=check` refuses a parent push whose submodule commit is not on a remote.

Alternatives to know: a **package manager** (npm, pip, Maven) when the dependency is published, which is almost always better for libraries; **git subtree**, which copies the other project's history into a subfolder so there is nothing special to initialise but updates are heavier; a **monorepo**, which removes the boundary; or **vendoring** a copy with a script. Use submodules when you need an exact commit of another repository, with its history, and the other team's workflow is separate.

**Try it.** In the lab's second task, add a submodule, then use `git ls-tree` to see the gitlink. Compare it with `git rev-parse HEAD` inside the library.

## 3
### Updating: a pointer move is a commit

The library gets new commits. How does your project get them? Not automatically, on purpose: the parent pins an exact commit, so nothing changes under you until you decide. Updating is a deliberate act, and it ends with a **commit in the parent**. The last diagram node is the update step.

#### Moving the pointer

```text
$ git -c protocol.file.allow=always submodule update --remote
Submodule path 'vendor/lib': checked out '2282ac2d96ba22e7e7518b0d7dc418ff18c6e2fc'
$ git status -s
M vendor/lib
$ git diff --submodule
Submodule vendor/lib 079322d..2282ac2:
  > lib two
```

`git submodule update --remote` fetches the submodule's remote and checks out the newest commit of its tracked branch (set with `git config -f .gitmodules submodule.<name>.branch <branch>`, default the remote's HEAD). From the parent's point of view, the gitlink now points at a different commit, so `git status` shows `M vendor/lib`: the parent has an **uncommitted change** that is only a hash. `git diff --submodule` shows what that hash move means: which commits entered the library. (`git config diff.submodule log` makes this the default view.)

To record it, commit as you would any change:

```text
$ git add vendor/lib
$ git commit -m "Update vendor/lib"
```

That is the lab's harder task. After this commit, everyone who pulls the parent and runs `git submodule update` gets the new library version. A pull request that bumps a submodule shows as a one-line change (old hash, new hash), so reviewers should look at the library's own diff before approving it.

#### The other update: after pulling the parent

When a teammate bumps the submodule and you `git pull`, your parent's pointer changes but your submodule's checkout does **not** follow automatically. Run `git submodule update --init --recursive` (or set `git config submodule.recurse true`, so `pull`, `checkout` and `switch` recurse). If you see `M vendor/lib` right after a pull without having changed it, you are simply behind the recorded commit; update the submodule and it goes away.

#### Keeping it safe

- **Pin, then review upgrades.** The point of a pointer is reproducibility; bump it on purpose, in its own commit, with a message saying why.
- **Push the submodule before the parent.** Otherwise colleagues get "fatal: remote error: upload-pack: not our ref".
- **Use full URLs that everyone can reach.** A relative or `file` URL works on your machine only. Prefer `https` or `ssh`, or relative URLs (`../lib.git`) that resolve against the parent's URL.
- **Do not edit inside a submodule on a detached HEAD** and expect the commits to be safe. Switch to a branch first.
- **Automate bumps** with a dependency bot, so updates are small, regular and tested.

#### When to avoid them

If the other code is published as a package, depend on a version of the package. If two repositories always change together, they are probably one repository. If most of your team does not know Git well, submodules will cost more than they save. Many teams adopt submodules once, suffer, and move to packages or a monorepo; many large projects use them happily with documented rules and automation. Make it a decision, not an accident.

#### Common mistakes

- **Cloning without `--recurse-submodules`** and wondering why files are missing.
- **Committing a gitlink to a commit that was never pushed.**
- **Editing in detached HEAD** and losing the work.
- **Forgetting to commit the pointer move** after `update --remote`, so teammates never see the update.
- **Two worktrees checking out one branch**, which Git refuses; use a new branch or `--detach`.
- **Deleting a worktree folder by hand** and leaving stale entries (`git worktree prune`).
- **Using absolute local URLs** in `.gitmodules`.

**Try it.** After the harder task, run `git status` in the parent and inside the submodule. The parent is clean, and the submodule is on a detached HEAD at the commit the parent recorded.

#### A worked scenario: a shared design system

The cafe has a web app and a mobile app. Both use the same set of colour and spacing definitions, kept in a repository called `design-tokens`. The web team adds it as a submodule at `vendor/design-tokens`. When the designers change a colour, they commit in `design-tokens`. Nothing happens in the web app, by design.

On Monday the web team lead runs `git submodule update --remote vendor/design-tokens`, runs the tests and the visual checks, and sees `git diff --submodule` list three token changes. She commits "Update design tokens: new brand orange" and opens a pull request. The reviewer sees a one-line change and clicks through to the three library commits. The mobile team bumps on their own schedule, a week later. Each app is reproducible: checking out last month's web release gets last month's tokens.

Meanwhile an engineer working on both a feature and a hotfix keeps two **worktrees**: `~/cafe` on `feature/loyalty` with the long test run going, and `~/cafe-hotfix` on a hotfix branch. Both have the submodule, initialised separately. When the hotfix ships, `git worktree remove ~/cafe-hotfix` tidies up. No stash, no interruptions.

#### Questions people ask at this point

**Do worktrees copy the repository?** No. They share the object store; only the checked-out files are duplicated.

**Can I check out the same branch in two worktrees?** Not by default; use a new branch or `--detach`. (`--force` exists but is rarely wise.)

**How do I remove a submodule?** `git submodule deinit -f vendor/lib`, `git rm -f vendor/lib`, then remove `.git/modules/vendor/lib` and commit. Check the current documentation, because it is fiddly.

**What is the difference between a submodule and a subtree?** A submodule stores a pointer to another repository; a subtree merges the other project's files and history into yours.

**Why does `git diff` show `-Subproject commit` and `+Subproject commit`?** That is the gitlink hash changing; use `--submodule` to see commits instead.
