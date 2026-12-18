## 1
### Remote: another copy, with a nickname

So far everything you have done happened on your own machine. A **remote** is simply *another copy of the same repository*, usually on a server, that you and your teammates agree to share. GitHub, GitLab, Bitbucket and a company's own server are all just places that host such copies.

Think of two people each keeping a full photocopy of a project notebook, and agreeing to swap new pages from time to time. Neither copy is the "real" one in a technical sense. Both contain the complete history. The remote is the copy everyone agrees to meet at. The first diagram node is **your repository**, and the second is **origin**, the nickname for the copy you share.

#### Cloning: getting your first copy

To start from an existing project, you **clone** it:

```text
$ git clone https://github.com/example/cafe.git
Cloning into 'cafe'...
$ cd cafe
```

`git clone` does four things at once: it creates the folder, copies the entire history into its `.git` folder, checks out the default branch into your working folder, and records the address you cloned from under the nickname **`origin`**. That nickname is only a convention (you can call a remote anything) but nearly everyone uses `origin` for the one they cloned from.

```text
$ git remote -v
origin	https://github.com/example/cafe.git (fetch)
origin	https://github.com/example/cafe.git (push)
```

A remote is a name plus a URL. Git stores it in `.git/config`. You can add one yourself, which is how you connect a repository you started locally:

```text
$ git remote add origin https://github.com/example/cafe.git
```

The lab uses a folder path as the address, since a remote can be anywhere Git can reach: a URL, an SSH address such as `git@github.com:example/cafe.git`, or a path on the same disk. In the lab the "server" is a **bare repository**: a repository with only history and no working folder, the kind a server keeps (`git init --bare`), because nobody edits files in it directly.

#### Everything is local until you say otherwise

This is the single most useful fact about remotes. **Git never talks to the network on its own.** Committing, branching, merging, looking at the log and comparing versions all work with no connection at all. Only four commands contact a remote: `clone`, `fetch`, `pull` and `push`. So you can work on a plane, and the repository on your laptop is a full one, not a thin client.

It also means your picture of the remote can be **out of date**. What your machine knows about the remote is whatever it knew the last time you contacted it. The next step explains where that knowledge is kept.

#### Your first push

After making commits locally, you publish them:

```text
$ git push -u origin main
branch 'main' set up to track 'origin/main'.
```

`git push <remote> <branch>` sends the commits that the remote lacks. The `-u` (short for `--set-upstream`) also records that your local `main` **tracks** `origin/main`. From then on, plain `git push` and `git pull` on that branch know where to go, and `git status` can report how you compare with the remote. Without `-u` you would have to name the remote and branch every time. In the lab's first task you will do exactly this: add the remote and push with tracking.

#### Remote protocols and authentication

You will meet two styles of address. **HTTPS** (`https://github.com/...`) works through firewalls and asks for a credential, today usually a personal access token or a browser sign-in handled by a credential helper, not your account password. **SSH** (`git@github.com:...`) uses a key pair: you keep the private key, and upload the public one to the host. SSH needs no password after the key is set up, and suits automation and frequent use. Pick one and set it up once. Never paste a token into a URL that you then commit or share.

**Try it.** In the lab, the first cell creates a bare "origin", a local repository, adds the remote and pushes. Look at `git branch -vv`: the bracket after the hash is the upstream.

## 2
### Sync: fetch, pull and push

You now have two copies that can drift apart. Three commands move commits between them, and the key to using them well is knowing exactly what each one changes.

The diagram's third node is a **teammate**, another person with their own copy, pushing to the same origin.

#### Remote-tracking branches: what you last knew

When you fetch, Git does not touch your own branches. It updates a separate set of read-only bookmarks called **remote-tracking branches**, named `origin/main`, `origin/feature` and so on. `origin/main` means "where `main` was on `origin` the last time I looked." You cannot commit on it. It is a record of the remote, kept in your repository.

```text
$ git branch -vv
* main 28221eb [origin/main] Merge b
```

The bracket shows `main` is tracking `origin/main` and they agree.

#### git fetch: look, but do not touch

A teammate, Bob, pushes a new commit. You run:

```text
$ git fetch
$ git status -sb
## main...origin/main [behind 1]
$ git log --oneline origin/main -3
e1c8e23 bob adds vada
28221eb Merge b
f7f437b b1
```

`git fetch` contacted the server, downloaded Bob's commit, and moved `origin/main` to it. **Your `main` and your working folder did not change at all.** `git status -sb` now reports `behind 1`: your branch lacks one commit that `origin/main` has. Fetch is always safe, because it only adds information. A good habit is to fetch first and look, then decide how to integrate.

#### git pull: fetch and integrate

`git pull` is `git fetch` followed by an integration step: by default a merge of `origin/main` into your current branch.

```text
$ git pull --ff-only
Updating 28221eb..e1c8e23
Fast-forward
```

When you have no commits of your own, the merge is a **fast-forward**: your `main` label slides to Bob's commit, and your files update. The `--ff-only` flag says "only do this if it is a fast-forward; otherwise stop". That is a safe default, and it is the lab's second task: catch up without making a merge commit.

If you *do* have commits of your own that the remote lacks (the next step), a plain `pull` merges, creating a merge commit; `git pull --rebase` replays your commits on top instead.

#### git push: share your commits

```text
$ git push
```

pushes the commits of your current branch that the remote does not have. Git only allows a push that **adds** to the remote's history in a straight line (a fast-forward on the remote). If the remote has commits you do not, the push is refused, so that you never silently overwrite a teammate's work.

#### Tracking branches and upstream

Each local branch can have one **upstream**, the remote branch it normally syncs with. It is stored as two settings, which `git push -u` sets for you:

```text
branch.main.remote = origin
branch.main.merge  = refs/heads/main
```

With an upstream set, plain `git pull` and `git push` need no arguments, and `git status` reports ahead and behind counts. You can write the upstream as `@{u}` (or `@{upstream}`): `git log @{u}` shows the remote's version of your branch, and `git rev-parse --abbrev-ref @{u}` names it. The lab's checks use that.

#### A safe daily rhythm

1. `git fetch` (or `git pull --ff-only` on a branch you do not work on directly) at the start of the day.
2. Work and commit locally.
3. Before pushing, fetch again, and integrate anything new.
4. `git push`.

**Try it.** In the lab's second cell, Bob pushes and you fetch. Read `git status -sb` and the log of `origin/main` before and after, and notice that your own files never moved.

## 3
### Diverged: ahead and behind

The most common situation in team work is neither "I am behind" nor "I am ahead" but **both**. You made two commits locally, and your teammate pushed one to the same branch. Now the copies have diverged, and the diagram's last idea applies: integrate before you push.

#### Reading ahead and behind

```text
$ git status -sb
## main...origin/main [ahead 1, behind 1]
```

This line is the whole story. **Ahead 1** means you have one commit that the remote does not. **Behind 1** means the remote has one commit that you do not. If you try to push now, Git refuses:

```text
$ git push
To /path/to/origin.git
 ! [rejected]        main -> main (fetch first)
error: failed to push some refs to '/path/to/origin.git'
```

Git then prints a few `hint:` lines explaining that the remote contains work you do not have locally, and suggesting that you integrate it (for example with `git pull`) before pushing again. Read the hint, because it is exactly right: the rejection is Git protecting your colleague's commit. The label in brackets tells you which case you are in: `(fetch first)` means the remote has commits you have not even downloaded, and `(non-fast-forward)` means you have fetched them, and your branch and the remote's have diverged. To get the numbers programmatically, the lab's harder task uses:

```text
$ git rev-list --left-right --count HEAD...@{u}
2	1
```

The left number is commits only on your side (ahead), the right number commits only on the upstream (behind).

#### Fixing it: integrate, then push

You have two ways to bring the remote's commit into your branch. Both are correct, and teams choose by policy.

**Merge.** `git pull` (which by default means `git pull --no-rebase`) fetches and merges:

```text
$ git pull --no-rebase
Merge made by the 'ort' strategy.
$ git log --oneline --graph -6
*   1647012 Merge branch 'main' of origin
|\
| * e1c8e23 bob adds vada
* | 9998ec3 local work
|/
*   28221eb Merge b
```

The history now shows the two lines of work and a merge commit joining them. It is honest, and it never rewrites any commit. The cost is extra merge commits in a busy branch.

**Rebase.** `git pull --rebase` fetches, then **replays your local commits on top of the remote's**, as if you had started from Bob's commit:

```text
* 7a1c0f2 local work          (a new commit; the old one is replaced)
* e1c8e23 bob adds vada
* 28221eb Merge b
```

The history is a straight line. Your commit gets a new hash, because its parent changed. That is fine for commits you have not pushed. Never rebase commits that others already have. The rebase lessons explain the trade-offs fully.

Then push:

```text
$ git push
```

Many teams set `git config --global pull.rebase true` (or `false`, or `only` for `--ff-only`) so that `git pull` does what they want without having to remember a flag. Git asks you to choose when your branches diverge.

#### The force push, and why to avoid it

`git push --force` tells the remote "make your branch look exactly like mine", discarding any commits you do not have. It is the way to publish a rewritten history (after a rebase or amend), and the way to destroy a colleague's work if you use it carelessly. Two rules keep you safe:

1. **Never force-push a shared branch** such as `main`. Many platforms block it.
2. If you must force-push your **own** branch, use `git push --force-with-lease`. It refuses if the remote branch has moved since you last fetched, so you cannot overwrite commits you have not seen.

#### Other useful remote commands

- `git remote show origin` describes the remote, its branches and what `pull` and `push` will do.
- `git fetch --prune` (or `git config fetch.prune true`) deletes remote-tracking branches whose remote branch was deleted, tidying `git branch -a`.
- `git push origin --delete feature` deletes a remote branch.
- `git remote set-url origin <new-url>` changes the address, for example when a repository moves or you switch from HTTPS to SSH.
- `git branch -u origin/main` sets the upstream of the current branch after the fact.

#### Common mistakes

- **Pushing without pulling first, then force pushing to "fix" the rejection.** This deletes your teammate's work. Integrate instead.
- **Confusing `origin/main` with `main`.** `origin/main` is your last picture of the remote; `main` is yours. After a fetch, they can differ, and that difference is the "ahead and behind" count.
- **Thinking `git fetch` changes your files.** It does not. `git pull` does, because of its merge step.
- **Forgetting `-u` on the first push.** Then `git pull` complains `There is no tracking information for the current branch`. Fix it with `git branch -u origin/<branch>`.
- **Working for days without fetching.** The longer your picture of the remote is stale, the larger the surprise.

**Try it.** In the lab's third cell, you commit locally while Bob's commit sits on the remote, so the copies diverge. Read `git status -sb`, then watch the push get rejected. Then solve the harder task by fetching and counting.
