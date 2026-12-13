# %% [lab] 45 | Fallbacks, quotas and a cache
# %%
import nexus_lab

def broken(messages):
    raise ConnectionError("provider down")

try:
    nexus_lab.model(broken).invoke("hi")
except ConnectionError as e:
    print(e)
# %% [task] The gateway
# Write `Gateway(providers, quota)` with `call(team, prompt)`: a cached prompt **for the same team** returns
# without using quota; otherwise refuse with `PermissionError` when the team has made `quota` provider calls;
# otherwise try providers in order, returning the first answer text, raising `RuntimeError` if all fail.
# %% [starter]
class Gateway:
    def __init__(self, providers, quota):
        self.providers, self.quota = providers, quota

    def call(self, team, prompt):
        return self.providers[0].invoke(prompt).content
# %% [solution]
class Gateway:
    def __init__(self, providers, quota):
        self.providers, self.quota = providers, quota
        self.used, self.cache = {}, {}

    def call(self, team, prompt):
        if (team, prompt) in self.cache:
            return self.cache[team, prompt]
        if self.used.get(team, 0) >= self.quota:
            raise PermissionError("quota exhausted")
        self.used[team] = self.used.get(team, 0) + 1
        for p in self.providers:
            try:
                answer = p.invoke(prompt).content
            except Exception:
                continue
            self.cache[team, prompt] = answer
            return answer
        raise RuntimeError("all providers failed")
# %% [check]
ok = nexus_lab.model(lambda m: f"re:{m[-1].content}")
g = Gateway([nexus_lab.model(broken), ok], quota=2)
assert g.call("a", "x") == "re:x" and g.call("a", "x") == "re:x" and ok.calls == 1
assert g.call("a", "y") == "re:y"
try:
    g.call("a", "z")
except PermissionError:
    pass
else:
    raise AssertionError("Third distinct call should be over quota")
assert g.call("a", "x") == "re:x", "Cached answers are still free"
assert g.call("b", "x") == "re:x" and ok.calls == 3, "Never serve one team's cache to another"
try:
    Gateway([nexus_lab.model(broken)], 5).call("a", "x")
except RuntimeError:
    pass
else:
    raise AssertionError("All failing should raise RuntimeError")
