## 1
### Ignore: patterns for what Git should skip

Every project produces files that are not part of the project's *source*: compiled output, downloaded libraries, log files, editor settings, temporary files, and the file with your passwords in it. You do not want any of those in history. They are large, they change constantly and make noisy diffs, they differ from machine to machine, and some are dangerous to publish. Think of a bouncer at a door with a list: "these never come in." That list is a **`.gitignore`** file.

The first node of the diagram is the **project folder**, with all its files, wanted and unwanted. The second is the `.gitignore` that filters it.

#### How it works

Create a plain text file named `.gitignore` in the project folder. Each line is a **pattern**. Git skips any *untracked* file that matches. A real example, with the effect on `git status`:

```text
# .gitignore
*.log
!important.log
build/
/todo.txt
```

Files created: `a.log`, `important.log`, `build/out.bin`, `todo.txt`, `src/todo.txt`, `src/main.py`. Now `git status --short` reports:

```text
?? .gitignore
?? important.log
?? src/
```

`a.log`, `build/` and the top-level `todo.txt` vanished from the report, while `important.log` and the nested `src/todo.txt` remained. To ask Git *why* a path is ignored, use `check-ignore -v`, which names the file, line and pattern responsible:

```text
$ git check-ignore -v a.log important.log build/out.bin todo.txt src/todo.txt
.gitignore:1:*.log	a.log
.gitignore:2:!important.log	important.log
.gitignore:3:build/	build/out.bin
.gitignore:4:/todo.txt	todo.txt
```

Notice that `important.log` is listed against line 2, the `!` line, which means "matched, but the rule *re-includes* it", so it is not ignored. And `src/todo.txt` is missing from the list: it is not ignored at all. That tells you the pattern rules, which are worth learning properly because they are where most `.gitignore` mistakes happen.

#### The pattern rules

- **`*.log`** matches by name anywhere in the project, at any depth. `*` matches any characters within one path segment, `?` matches one character, and `[abc]` matches a set.
- **`build/`** with a trailing slash matches only **directories** called `build`, and everything inside.
- **`/todo.txt`** with a leading slash is anchored to the folder holding the `.gitignore`. It ignores `todo.txt` at the top, but not `src/todo.txt`. Without the slash, `todo.txt` would match both.
- **`**/cache`** matches a `cache` folder at any depth, and `docs/**/*.pdf` matches PDFs anywhere under `docs`.
- **`!important.log`** is a **negation**: it re-includes something an earlier pattern ignored. Order matters, and the **last matching pattern wins**. A negation cannot rescue a file whose *parent folder* is ignored. If you ignore `build/`, you cannot then un-ignore `build/keep.txt`, because Git never looks inside the ignored folder. (You would have to ignore `build/*` instead, then add `!build/keep.txt`.)
- **`#`** starts a comment, and blank lines are ignored.

#### Where should the rules live?

There are three places, for three audiences:

1. **`.gitignore` in the repository**, committed and shared by everyone. Use it for things that belong to the *project*: build output, dependency folders, generated files, `.env` files.
2. **`.git/info/exclude`**, which has the same syntax but stays on your machine. Use it for personal clutter that only you create.
3. **A global ignore file** (set with `git config --global core.excludesFile ~/.gitignore_global`) for things that follow you across all projects, such as your editor's folder or the operating system's `.DS_Store`.

A good rule: if a teammate on a different editor and operating system would not need the rule, it is personal, so keep it out of the shared file.

You do not have to write `.gitignore` files for common languages from scratch. GitHub maintains a collection of templates for most languages and frameworks. Start from one, then adjust.

**Try it.** In the lab, run the cells and use `git check-ignore -v` on a few paths. Then do the first task: write rules that ignore every `.log` and the `build/` folder, except `important.log`.

## 2
### Configure: identity, editor and aliases

Git is configured through plain key-value settings, in plain text files you can read. You already used two of them, `user.name` and `user.email`. The second diagram node is the **`git config`** tool.

#### Three levels, and the closest one wins

Settings live in three places, from broadest to narrowest:

| Scope | Flag | File | Applies to |
|---|---|---|---|
| System | `--system` | `/etc/gitconfig` | every user on the machine |
| Global | `--global` | `~/.gitconfig` | you, in every repository |
| Local | `--local` (the default) | `.git/config` | this one repository |

A narrower scope overrides a broader one. So you might set your personal email globally and a work email locally in a work repository, and Git picks the right one automatically. Ask Git where a value came from:

```text
$ git config --show-origin --get alias.lg
file:.git/config	log --oneline --graph --decorate
```

`git config --list` prints every active setting; add `--show-origin` to see which file each came from, and `--local` to see only the repository's own. That last form is handy when you wonder "why is this repository behaving differently?"

#### The settings almost everyone should have

```text
git config --global user.name  "Asha Rao"
git config --global user.email "asha@example.com"
git config --global init.defaultBranch main
git config --global core.editor "code --wait"
git config --global pull.rebase false
```

- **`user.name` and `user.email`** go on every commit. Set them first.
- **`init.defaultBranch`** names the first branch of new repositories.
- **`core.editor`** chooses the editor Git opens for commit messages. For graphical editors you must add a flag that makes Git *wait* until you close the file (`--wait` for VS Code).
- **`pull.rebase`** controls what `git pull` does when your branch and the remote have both moved. Setting it explicitly avoids a warning, and the branching module explains the choice.

You can use different identities for different folders with **conditional includes**: in your global config, `[includeIf "gitdir:~/work/"]` followed by `path = ~/.gitconfig-work` applies the work settings to every repository under that folder. It is a neat solution to "I keep committing to work projects with my personal email."

#### Aliases save thousands of keystrokes

An alias is a short name for a longer command. Define one and use it like any command:

```text
$ git config alias.lg "log --oneline --graph --decorate"
$ git lg
* 6e1bd05 (HEAD -> main) init
```

Popular ones: `st` for `status -sb`, `co` for `checkout`, `br` for `branch`, `lg` for the graph log, `unstage` for `restore --staged`. Do not overdo it: a command you cannot remember how to spell out is one you cannot explain to a colleague, and you will be lost on a machine without your configuration. A few aliases for what you type every day is plenty.

You can also edit the files directly. `git config --global --edit` opens `~/.gitconfig`, which is a plain INI-style file:

```text
[user]
	name = Asha Rao
	email = asha@example.com
[alias]
	lg = log --oneline --graph --decorate
```

#### Never put secrets in configuration that you commit

Configuration files in the repository (`.git/config`) are not committed, but other files in the repository, such as an `.env` with a database password, will be if you are not careful. Credentials for pushing to remotes should be managed by a **credential helper** (`git config --global credential.helper`) that stores them in your operating system's keychain, rather than typed into URLs or written to files.

**Try it.** The third lab cell sets a name locally and lists the local configuration. Add an alias and use it.

## 3
### Mistakes: already tracked, already pushed

The final diagram node is the **repository**, where the damage is done. Two mistakes with ignoring are so common that every Git user meets them.

#### Mistake 1: "I ignored it, but Git still shows it"

You add `secret.env` to `.gitignore`, and `git status` still lists changes to it. The reason is the single most important fact about ignoring: **`.gitignore` only affects files that are not yet tracked.** If a file was committed before you ignored it, Git is already tracking it, and ignore rules do not apply to tracked files.

The fix is to tell Git to stop tracking it, while keeping your copy:

```text
$ git rm --cached secret.env
rm 'secret.env'
$ git commit -m "Stop tracking secret.env"
```

`git rm --cached` removes the file from the **index** only, leaving it in your working folder. After the commit, the ignore rule takes over. For a whole folder use `git rm -r --cached build/`. The harder case, removing something *sensitive* from history entirely, is covered in the teams module; a plain `rm --cached` does not remove it from earlier commits.

Related: if you really do want to add a file that is ignored, Git refuses and tells you which rule is in the way, and `git add -f <file>` forces it. That is rarely the right choice. If you keep forcing files in, the ignore rule or the file's location is wrong.

#### Mistake 2: committing secrets

The worst version of the first mistake is committing a password, an API key or a private key. Treat this rule as absolute:

> **Once a secret has been pushed, assume it is public and compromised, even if you delete it immediately.**

Why: the repository keeps history. A later commit that removes the file does not remove it from earlier commits, and anyone who cloned, forked or fetched in the meantime has a copy. Automated scanners watch public repositories continuously and can find a freshly pushed key within minutes. The correct response is to **revoke and rotate the secret** first (the key itself is the problem), and only then clean up history.

Prevention is far cheaper than cure:

- Add `.env`, `*.pem`, `*.key` and similar to `.gitignore` **before** your first commit. Keep a committed `.env.example` with fake values to show what is needed.
- Read `git status` and `git diff --cached` before committing.
- Use a pre-commit hook or scanner that blocks commits containing secrets (the hooks lesson shows how).
- Load secrets from the environment or a secrets manager at run time rather than from files in the repository.

#### Other common ignoring mistakes

- **Ignoring too much.** `*.json` would also ignore your `package.json`. Be as specific as you can.
- **Ignoring lock files.** Files such as `package-lock.json` or `poetry.lock` should usually be committed, since they make builds reproducible. Generated output belongs in the ignore list; dependency lock files do not.
- **Expecting empty folders to be tracked.** Git tracks files, not folders. To keep an otherwise empty folder, put a placeholder file in it, conventionally `.gitkeep`.
- **Forgetting the trailing slash.** `build` matches both a file and a folder named build; `build/` only a folder.
- **Line endings in `.gitignore` itself.** A file saved with Windows endings can make the last character of each pattern a stray carriage return on some tools. Keep it plain.

#### A short checklist for a new project

1. `git init`, then create `.gitignore` from a template for your language before the first commit.
2. Add anything secret or machine-specific (`.env`, local config).
3. Set `user.name` and `user.email` for this repository if it needs a different identity.
4. Commit the `.gitignore` as one of the first commits, so the rules are shared.
5. Run `git status` after your first build. Anything unexpected that appears is either a missing ignore rule or a file you want to keep.

**Try it.** The second task, `untrack`, is the `git rm --cached` fix. After you solve it, confirm both facts: the file is gone from `git ls-files`, and still on disk.

#### A worked scenario: starting a Python project properly

You start a small service. Before the first commit, set up the ignore rules and look at the result.

```text
$ mkdir invoices && cd invoices
$ git init -b main
$ python -m venv .venv
$ echo "DATABASE_URL=postgres://user:pass@localhost/db" > .env
$ git status -s
?? .env
?? .venv/
```

Both are things you never want to commit: a virtual environment with thousands of files, and a file with a credential. Write the rules first:

```text
# .gitignore
.venv/
__pycache__/
*.pyc
.env
.pytest_cache/
dist/
```

```text
$ git status -s
?? .gitignore
```

Now `.env` and `.venv/` are invisible. Give your teammates a way to know what the settings should be, without the real values, by committing an **example** file:

```text
$ cp .env .env.example     # then edit it to hold fake values only
$ git add .gitignore .env.example
$ git commit -m "Add ignore rules and example settings"
```

Notice what is committed: the rules and an **example** with fake values. The real `.env` stays only on each developer's machine. To confirm that Git is skipping the right things:

```text
$ git check-ignore -v .env
.gitignore:4:.env	.env
```

Months later a new developer asks why `.env` is missing after cloning. The answer, "it is ignored on purpose, copy `.env.example`", is the pattern for every project.

#### Questions people ask at this point

**Can I ignore a file only on my machine?** Yes. Put the pattern in `.git/info/exclude` for one repository, or in a global ignore file for all of them.

**Why is `git status` showing a file I ignored an hour ago?** It was tracked before. Run `git rm --cached <file>` and commit.

**Does `.gitignore` apply to subfolders?** Yes, and a subfolder may have its own `.gitignore` whose rules apply to that folder and below.

**How do I see everything Git is ignoring?** `git status --ignored`, which marks ignored paths with `!!`.

**Where do my settings live?** Run `git config --list --show-origin`: each line names the file it came from.

**Does `git config` change a repository's history?** No. It only changes how Git behaves on this machine (or this repository). Nothing about it is committed.
