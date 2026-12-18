# %% [task] Harder: move a branch with --onto
# Write `move_topic(repo)`: `topic` was started from `feature`; `feature` has stalled. Replay only `topic`'s own
# commits onto `main`, so that `topic` no longer contains `feature`'s commits. `feature` must not change.
# %% [starter]
def move_topic(repo):
    pass
# %% [hint]
# `git rebase --onto <new-base> <old-base> <branch>`: here `main`, `feature`, `topic`.
# %% [solution]
def move_topic(repo):
    repo.git("rebase", "--onto", "main", "feature", "topic")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("base", {"base.txt": "1"})
t.git("switch -c feature")
t.commit("feature 1", {"f1.txt": "1"})
t.commit("feature 2", {"f2.txt": "1"})
t.git("switch -c topic")
t.commit("topic 1", {"t1.txt": "1"})
t.commit("topic 2", {"t2.txt": "1"})
t.git("switch main")
t.commit("main moved", {"m.txt": "1"})
feature_tip = t.git("rev-parse feature")
move_topic(t)
assert t.log("%s", "topic") == ["topic 2", "topic 1", "main moved", "base"], t.log("%s", "topic")
assert t.git("rev-parse feature") == feature_tip, "feature must not change"
assert "f1.txt" not in t.git("ls-tree -r --name-only topic").split(), "topic must not carry feature's files"
