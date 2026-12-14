# %% [task] Harder: a save that survives a crash
# Write `save(path, data, dump=json.dump)` so that if `dump` raises part way, the old file is untouched
# and no temporary file is left behind.
# %% [starter]
import json

def save(path, data, dump=json.dump):
    with open(path, "w", encoding="utf-8") as f:
        dump(data, f)
# %% [solution]
import json, os, tempfile

def save(path, data, dump=json.dump):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            dump(data, f)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
# %% [check]
import json, os, tempfile
folder = tempfile.mkdtemp()
target = os.path.join(folder, "state.json")
save(target, {"v": 1})
def crash(data, f):
    f.write('{"v":')
    raise OSError("disk full")
try:
    save(target, {"v": 2}, dump=crash)
except OSError:
    pass
else:
    raise AssertionError("the error must not be hidden")
assert json.load(open(target)) == {"v": 1}, "the old content must survive"
assert os.listdir(folder) == ["state.json"], os.listdir(folder)
