## Prompts change behaviour

A prompt edit is a deployment. It needs a version, a reviewer, a test run and a way back. Storing prompts in a registry lets non-developers edit them and lets you release without building code; it also adds a dependency and a path around review.

## Versions and labels

Give each version an immutable number and point a label such as `production` at one. Releasing and rolling back become moving the label. Record the version used on every trace.

## Worked example: fetch with a safety net

```python
import time

class Prompts:
    def __init__(self, fetch, fallback: dict, ttl=60.0, clock=time.monotonic):
        self.fetch, self.fallback, self.ttl, self.clock = fetch, fallback, ttl, clock
        self.cache = {}

    def get(self, name: str):
        hit = self.cache.get(name)
        if hit and self.clock() - hit[0] < self.ttl:
            return hit[1]
        try:
            value = self.fetch(name)
        except (ConnectionError, TimeoutError):
            value = hit[1] if hit else (self.fallback[name], "fallback")
        self.cache[name] = (self.clock(), value)
        return value
```

`fetch` returns the text and its version. The cache avoids a network call on every request. If the registry is unreachable, the last good version is used, and a copy shipped with the code covers a cold start. The `"fallback"` version label makes this visible in traces.

## Decisions and trade-offs

- **In the repository or a registry?** The repository gives review and atomic releases with code. A registry gives speed of change.
- **Cache time:** long is resilient and slow to roll back.
- **Who may publish to production?** Fewer people than may edit.

## How it fails

- An edit that adds or renames a variable the code does not supply.
- A change published straight to production without evaluation.
- The registry down and no fallback.
- Nobody able to say which prompt produced last week's answer.

## In production

Validate required variables before a version can be labelled. Run the evaluation set as the gate for promotion. Release to a share of traffic and compare. Keep an audit trail of who moved each label, and alert when the fallback is in use.

## Debugging it

Record which prompt version produced each response. Without that, a complaint cannot be tied to a cause. When behaviour changes with no deployment, check whether a label was moved, whether the application is serving a cached copy, and whether the provider changed the model behind an alias. Pin model versions where you can, so only one thing changes at a time.

## Testing it

Test that rendering fails loudly on a missing variable rather than sending a literal placeholder. Test the fallback by making the prompt service unreachable: the application should use the cached or built-in version and keep serving. Run the evaluation set against a candidate version before it receives the production label, with the same model and settings that production uses.

## Who may change production

A prompt edit can alter behaviour as much as a code change, so give it the same discipline: review, a recorded author and reason, evaluation results, and a fast way back. Roll out to a small share first when the risk is real, and compare outcomes between versions. Keeping prompts in the repository gives review and history for free; a prompt service lets non-engineers edit and change without deploying. Choose knowingly, because with the second option your release process has to cover it.

## Interview follow-ups

**How do you roll back?** Move the label to the previous version. It should take seconds and need no build.

**Why are variables a contract?** Code supplies them and the text consumes them. Renaming one on either side breaks the other.

**Where do examples in a prompt come from?** From curated cases, never from the evaluation set, and without real users' personal data.

**What if the service is slow?** Cache with a time limit and fetch in the background; a request should not wait on it.

## Under load

Fetching a prompt on every request adds a network call and a new dependency to the serving path. Cache it in the process with a short lifetime, refresh in the background and keep serving the old copy if the refresh fails. Ship a built-in default so a cold start during an outage still works. Remember that changing a long shared prefix discards any prompt caching at the provider, so cost and latency can rise briefly, or permanently if variable text was moved to the front.

## Cleaning up

Versions accumulate. Record which are in production, keep those needed to explain past outputs for as long as you keep the outputs, and archive experiments so the list stays readable.

## Check yourself

Walk through a bad release: how you notice, how you find the version responsible, how you move back, which outputs need correcting and what test you add so that it cannot happen the same way again.

Then say how long each step takes with your current setup, and which one you would shorten first.
