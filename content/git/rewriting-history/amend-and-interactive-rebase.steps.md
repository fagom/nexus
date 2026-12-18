## 1
### Amend: fix the last commit

You have just committed, and a second later you notice a typo in the message, or a file you forgot to add. It is like sealing an envelope and realising the cheque is still on your desk. You could write a second letter, "ignore the first", but if nobody has opened the first envelope you can simply open it and put the cheque in. `git commit --amend` is that. It reopens your **latest** commit.

Commits cannot actually change. We saw why in the first lesson: a commit's hash is computed from its content, its parent and its message, so changing any of them makes a different commit. What `--amend` really does is build a **new** commit that replaces the latest one, and slide the branch label onto it. The old commit is left behind, unreferenced except by the reflog.

```text
$ git commit --amend -m "add menu (fixed)"
```

changes only the message. To add a forgotten file, stage it and keep the message:

```text
$ git add chart.txt
$ git commit --amend --no-edit
```

`--no-edit` means "reuse the existing message without opening an editor". That is the lab's first task. After it, `git log` looks exactly as before (same message, same number of commits), but the top commit now also contains `chart.txt`, and its hash is different. The first diagram node is the **messy commits** and the next one the tool that cleans them.

You can see the two commits in the reflog, which records every position of `HEAD`:

```text
$ git reflog -3
11c7bbf HEAD@{0}: commit (amend): add menu (fixed)
e01a932 HEAD@{1}: commit: wip 2
```

Both exist. The old one, `e01a932`, is simply not on any branch any more.

#### What amend can and cannot do

- It can change the **message**, add or remove **files** from the last commit, and fix the **author** (`--reset-author`).
- It only touches the **latest** commit. For an older one you need interactive rebase, covered next.
- It must be a commit **nobody else has**. If you already pushed it, the amended commit has a different hash from the one your teammates pulled. Pushing it needs a force push, and their copies diverge from yours. So amend freely before you push, and not after.

#### A habit that pays off

Many experienced developers commit small and early, then tidy before pushing. "Commit now, tidy later" is cheap because the tools in this lesson make tidying easy. The reverse, waiting until the work is perfect, risks losing it. So do not worry about messy intermediate commits: the lesson is about how to clean them up.

**Try it.** Do the first task. Afterwards print `t.log()` and `t.head()` before and after to see that the message stayed but the hash changed.

## 2
### Rebase: edit a whole series

Amend handles the last commit. Real work produces a *series* of commits, and the series is often messier than you would like to publish: "wip", "fix typo", "oops forgot this", "wip 2". Before you ask a colleague to review, you want it to read like a clean story. **Interactive rebase** is the tool.

The diagram's second node is the **interactive rebase** itself. Suppose your branch looks like this, oldest first:

```text
bab1c78 add menu
e4a7133 wip
066904d fix typo
408827c add dosa
e01a932 wip 2
```

You run `git rebase -i bab1c78` (or `HEAD~4`): "let me edit everything after `add menu`". Git opens your editor on a **todo list**, oldest first, one line per commit, every line starting with `pick`:

```text
pick e4a7133 wip
pick 066904d fix typo
pick 408827c add dosa
pick e01a932 wip 2
```

This list is a set of instructions. You edit the words at the start of each line, save and close, and Git replays the commits following your instructions. The commands you will use constantly:

| Command | What it does |
|---|---|
| `pick` | keep the commit as it is |
| `reword` | keep the changes, but stop and let you edit the message |
| `edit` | stop after applying this commit so you can change it (split it, amend it) |
| `squash` | fold the commit into the one above it, and let you combine the messages |
| `fixup` | fold the commit into the one above it and **discard** its message |
| `drop` | remove the commit entirely (you can also delete the line) |

Lines are replayed **top to bottom**, so reordering lines reorders commits. Note the order: oldest at the top, the reverse of `git log`.

For example, to fold "fix typo" into "wip", and fold "wip 2" into "add dosa":

```text
pick e4a7133 wip
fixup 066904d fix typo
pick 408827c add dosa
fixup e01a932 wip 2
```

After saving, the history becomes three commits, with the changes combined and the extra messages gone:

```text
226b49b add dosa and idli
f425e1e wip
bab1c78 add menu
```

(That output is real, from the lab helper, using a slightly different edit that also reworded the message.) Every replayed commit has a **new hash**. The commits before the base (`add menu`) are untouched.

#### The lab uses a helper instead of an editor

Opening an editor does not work inside the lab, so `repo.rebase_interactive(base, edit)` stands in: it builds the todo lines, hands them to your function `edit`, which returns the edited list, and runs the rebase. In the lab's cells you print the lines and then change them. That matches what you would do by hand. On your own machine you simply run `git rebase -i` and your editor opens.

#### Fixing an older commit without a manual edit: fixup commits

A very useful pair of options automates the common case "this fix belongs to an earlier commit":

```text
$ git commit --fixup <hash-of-the-older-commit>
$ git rebase -i --autosquash <base>
```

The first creates a commit whose message is `fixup! <old message>`. The second reads those markers and **moves each fixup commit directly under the commit it fixes**, with the `fixup` command already filled in. You just save and close. With `git config --global rebase.autosquash true`, the `--autosquash` flag is implied. The harder lab task uses exactly this.

#### Splitting a commit

If one commit does two things, mark it `edit`. The rebase stops after applying it. Then:

```text
$ git reset HEAD~           # un-commit, keep the changes in your folder
$ git add -p ...            # stage the first idea
$ git commit -m "first idea"
$ git add -p ...            # stage the second
$ git commit -m "second idea"
$ git rebase --continue
```

You have turned one commit into two. Everything in your toolkit (`add -p`, `commit`) works as normal in the middle of a rebase.

#### If something goes wrong

- `git rebase --abort` stops and returns to the state before you began.
- If you saved a bad todo list, `git rebase --abort` and try again; nothing was changed yet.
- If the rebase finished but the result is wrong, the **reflog** has the old tip: `git reflog`, find the entry before `rebase (start)`, and `git reset --hard <that hash>` brings the branch back.
- Conflicts can appear, because replaying a commit in a different order can make it conflict with the one now before it. You resolve them as in a merge, then `git rebase --continue`.

**Try it.** In the lab's third cell, fold a commit into the one above with `fixup`. Print the log before and after and count the commits.

## 3
### Rule: only before you share

Rewriting history is powerful and it comes with one big rule. The third diagram node is a **warning**, and it is the most important idea in this lesson.

> **Only rewrite commits that nobody else has.**

Here is why. Imagine you and Bob both have commit `C`. You amend it into `C'` (a different commit, as we learned) and push. Bob still has `C`, and has made `D` on top of it. Bob's history says "`D` comes after `C`". Yours says "`C'` replaced `C`". When he fetches, Git sees that his branch and yours disagree about what came before, and the histories have **diverged**. Merging them brings back both `C` and `C'`, with duplicate changes and probably conflicts. You have created a mess that costs every collaborator time, and it is hard to explain to them.

The same logic applies to `rebase`, `reset` followed by new commits, and `filter-repo`: any operation that creates new versions of commits that others already have.

#### What is safe

- **Commits that exist only on your machine.** Rewrite as much as you like.
- **Your own feature branch that nobody else uses**, even if pushed. You may rewrite it and force-push, as long as you are certain nobody has based work on it. Say so in the pull request if reviewers are looking.
- **A branch under review** is a grey area. Reviewers' comments are attached to commits. If you rewrite, their context may be lost. Prefer adding commits during review, and tidy at the end (or squash on merge).

#### What is not safe

- **`main`, release branches and any branch others pull from.** Never rewrite these. Platforms let you block force pushes to them, and you should turn that on.
- **Commits already tagged for a release.** A tag is a promise.

If you must publish rewritten commits to your own branch, use the safe form of force push:

```text
$ git push --force-with-lease
```

It overwrites the remote branch **only if** it is still where your last fetch said it was. If someone else pushed to it meanwhile, the push is refused instead of destroying their commits. Plain `--force` has no such check, which is why careful teams ban it.

#### The reflog: your net under the rewrite

Every rewrite leaves the old commits where the reflog can find them:

```text
$ git reflog
226b49b HEAD@{0}: rebase (finish): returning to refs/heads/main
226b49b HEAD@{1}: rebase (squash): add dosa and idli
...
f425e1e HEAD@{4}: rebase (fixup): wip
e4a7133 HEAD@{5}: rebase (start): checkout HEAD~4
11c7bbf HEAD@{6}: commit (amend): add menu (fixed)
e01a932 HEAD@{7}: commit: wip 2
```

If the rebase went wrong, `git reset --hard HEAD@{6}` (or the hash) returns to before it. The reflog is local and expires, by default after 30 to 90 days, so it is a safety net and not a backup. Also, the habit that saves most heartache: **before a risky rewrite, create a backup branch** with `git branch backup`. It is a free, permanent bookmark on the old tip.

#### Squashing in practice

Squashing everything on a branch into one commit is such a common request that it is worth knowing two ways:

1. **Interactive rebase:** `git rebase -i <base>`, keep the first `pick`, change the rest to `squash` or `fixup`.
2. **Reset and recommit:** `git reset --soft <base>` moves the branch back but keeps all the changes **staged**, then a single `git commit` records them as one commit:

   ```text
   $ git reset --soft HEAD~3
   $ git commit -m "Add the feature"
   ```

The second is simpler and is the lab's second task. It does not let you pick and choose, so use the first when you want to keep some commits separate.

#### What a clean history looks like

There is no single standard, but good reviewable series share qualities. Each commit does one logical thing. Each leaves the project in a working state, so tools like `git bisect` can test any commit. Messages say what and why. Noise (debug prints, "wip", reverted experiments) is removed. This is not vanity: someone will read it to review, to bisect a bug or to understand a decision.

#### Common mistakes

- **Rewriting after pushing, on a shared branch.** The single most damaging mistake.
- **Plain `--force`.** Prefer `--force-with-lease`.
- **Squashing too much.** A thousand-line single commit is harder to review and bisect than five tidy ones.
- **Forgetting the rebase is in progress.** `git status` says so ("interactive rebase in progress"). Finish with `--continue` or leave with `--abort`.
- **Reordering commits that depend on each other.** Moving a commit above the one that created a file it edits causes a conflict. Keep dependent commits in order.

**Try it.** The third task, `tidy`, combines three skills: reordering, dropping and keeping files. Afterwards print the log and ask yourself whether it reads like a story.

#### A worked scenario: from messy to reviewable

Asha has been working all morning on a feature and her branch looks like this, oldest first:

```text
add retry client
wip
fix test
add retry config
debug print
fix typo in retry config
```

Before opening a pull request, she wants a story: one commit for the client, one for the config. She counts six commits and runs `git rebase -i HEAD~6` (or `main` as the base). She edits the list:

```text
pick add retry client
fixup wip
fixup fix test
pick add retry config
drop debug print
fixup fix typo in retry config
```

Two clean commits come out, and the messy ones are gone. She runs the tests on each, because a rebase can create states that never existed before and may not build. Then she pushes her branch (the first push, so there is nothing to overwrite). The reviewer sees two focused commits with messages that explain themselves.

Later a reviewer asks for a change to the config. Asha makes it and runs:

```text
$ git commit --fixup <hash of add retry config>
$ git rebase -i --autosquash main
```

The fix folds into the right commit automatically. Because the pull request is open, she tells the reviewer she rewrote it and pushes with `--force-with-lease`.

#### Questions people ask at this point

**Does amend change the date?** The author date is kept; the committer date becomes the time of the amend. `--reset-author` also resets the author date and name.

**Can I undo an amend?** Yes, through the reflog: `git reset --soft HEAD@{1}` returns to the commit before the amend with your changes staged.

**What if I want to edit a commit's message in the middle of history?** Mark it `reword` in an interactive rebase.

**Is `git rebase -i` dangerous?** Only as dangerous as the rule above. Used on private commits with a backup branch, it is very safe.

**How do I see what a rewrite changed?** `git range-diff old-tip..old new-tip..new` compares two versions of a series commit by commit. It is what reviewers use to see what changed between versions of a patch series.
