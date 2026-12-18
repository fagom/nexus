### What this is about
A remote is another copy of the repository. Git works offline and talks to a remote only when you ask: `fetch` downloads, `pull` downloads and integrates, `push` uploads. You practise all three, using a folder as the "server".

### What you need to know
- `origin/main` is your last known copy of the remote's `main`; `fetch` updates it without touching your files.
- `git push -u origin <branch>` pushes and sets the **upstream**, so later `pull` and `push` need no arguments.
- `git pull --ff-only` only moves your branch forward, and refuses to create a merge commit.
- `git rev-list --left-right --count HEAD...@{u}` prints how many commits you are ahead and behind.

### What you'll do
Run the cells to push, then let a teammate push and fetch it. Then do the tasks: publish a branch with tracking, catch up with `--ff-only`, and report how far ahead and behind you are.

## Task 1
Write `publish(repo, url)`. Add a remote called `origin` that points to `url`, push the current branch (`main`) to it, and set it so that the branch **tracks** `origin/main`.

## Task 2
Write `catch_up(repo)`. A teammate has pushed new commits to `origin/main` and you have no new commits of your own. Bring your `main` up to date **without** creating a merge commit.

## Task 3
Write `ahead_behind(repo)`. **Return** a tuple `(ahead, behind)`: how many commits you have that the upstream lacks, and how many the upstream has that you lack. Your copy of the remote is out of date, so fetch first.
