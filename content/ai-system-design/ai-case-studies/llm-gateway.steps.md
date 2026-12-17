## 1
### Who spent ₹31 lakh?

An insurance company in Mumbai has about fifty engineering teams. Over a year, most of them have shipped something with an LLM in it: claims summarisation, a support bot, document extraction, an internal search. **Each team did it the obvious way: get an API key from a provider, put it in an environment variable, call the API.**

Then, in one month, four things happen:

1. **Finance asks why the bill from one provider went from ₹9 lakh to ₹31 lakh.** It is one invoice with one total. Nobody can say which team
2. **An API key is found in a public GitHub repository.** It is shared by six services. Rotating it means finding all six
3. **The provider has a 50-minute outage** on a Monday morning. Eleven products fail, each in its own way. None had a fallback
4. **Compliance discovers that the claims summariser has been sending customers' medical records to servers outside India**

Look at what these have in common. **Each is a question that applies to all fifty teams, and there is no place in the system where it can be answered once.**

### You've built this before

For a backend engineer, the answer arrives by reflex. When fifty services each did their own authentication and rate limiting for external traffic, the industry put an **API gateway** in front of them. **This is the same move, for outbound calls to models.**

```
BEFORE                              AFTER

claims  ──── key A ───▶ OpenAI      claims  ─┐
support ──── key A ───▶ OpenAI      support ─┤              ┌──▶ provider A
search  ──── key B ───▶ Anthropic   search  ─┼──▶ GATEWAY ──┼──▶ provider B
docs    ──── key C ───▶ Azure       docs    ─┤              └──▶ self-hosted
  ... 46 more                         ...   ─┘

keys in 50 places                   keys in 1 place
no idea who spends what             every call attributed
50 outage behaviours                1 fallback policy
compliance by hope                  compliance by config
```

One internal service that every LLM call goes through. **That is an LLM gateway**, and it is what this lesson designs.

### Clarify

```
"How much traffic?"         400 requests/s peak, 25M/day
"Which providers?"          two external APIs, plus open models
                            on our own GPUs
"Streaming?"                yes, most chat traffic
"Latency we may add?"       under 30 ms. model calls take seconds
"Data rules?"               customer health data stays in India
"Budgets?"                  per team, monthly, enforced
"Who configures it?"        a small platform team
```

### What it must do

Write the responsibilities down as a list, because the rest of the lesson is this list, in order:

| Problem | Responsibility | Step |
|---|---|---|
| Keys everywhere | **Authenticate teams, hold the provider keys** | 1 |
| Model names hard-coded in 50 repos | **Route** logical names to real models | 2 |
| One provider's outage is everyone's | **Fail over** | 3, 8 |
| Data leaving the country | **Enforce residency** | 4 |
| Nobody knows who spends what | **Meter and budget** | 5, 7 |
| A new single point of failure | **Stay up** | 6 |

### What it should look like to a team

The adoption decision will be made by fifty tech leads, so the interface matters as much as the internals. **It should be almost no work to move to.** The de facto standard is the OpenAI-style HTTP API, so speak that, and a team's migration is two lines:

```python
from openai import OpenAI

client = OpenAI(
    base_url="https://llm.internal/v1",     # was: api.openai.com
    api_key=os.environ["LLM_GATEWAY_KEY"],  # was: a provider key
)

resp = client.chat.completions.create(
    model="summarise",                      # a logical name. step 2
    messages=[{"role": "user", "content": text}],
)
```

Their SDK, their code and their streaming all keep working.

### The first job: keys and identity

With traffic coming through one place, the key problem is solved by construction:

- **Provider keys live only in the gateway**, in a secrets manager. No product team ever sees one
- **Each team service gets a gateway key**, or better, authenticates with its existing workload identity
- A leaked team key is revoked in one click, **affects one team and is useless outside the company network**

```python
async def authenticate(request) -> Caller:
    key = bearer_token(request)
    caller = await keys.lookup(sha256(key))      # stored hashed
    if caller is None or caller.revoked:
        raise Unauthorized()
    return caller        # team, service, allowed models, budget id
```

Everything afterwards, routing, budgets, audit, hangs off that `caller`.

### The second job: see and clean the request

The gateway is also the one place where every prompt can be inspected. **Redaction of things that should never leave**, Aadhaar numbers, PAN numbers, card numbers, is implemented once:

```python
PATTERNS = {
    "aadhaar": re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"),
    "pan":     re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
}

def redact(text: str) -> tuple[str, list[str]]:
    found = []
    for name, pattern in PATTERNS.items():
        text, n = pattern.subn(f"[{name}]", text)
        found += [name] * n
    return text, found
```

Regexes catch the structured identifiers and miss a great deal, such as a diagnosis written in a sentence. **It is one layer**, and step 4 handles sensitive data properly, by where it is allowed to go.

### What it should refuse to become

A scoping point that will save you in the interview and in life. **The gateway should be thin.** There will be requests to add prompt templates, RAG, agent frameworks and a chat UI to it. Each one puts product logic into a service that all fifty teams depend on.

A good line to hold: **it handles things that are the same for every team and dangerous or wasteful to do fifty times.** Prompts belong to the teams.

### Is it worth it?

Ask it honestly, since *build a platform* isn't always the answer. **With three teams and one provider, a shared client library and a spreadsheet would do.** At fifty teams, with a residency requirement and a ₹31 lakh mystery, it clearly is. And open-source gateways such as LiteLLM exist, so the real decision is often adopt and configure against build.

### Reading the diagram

Two boxes: **50 teams**, and a **gateway, auth · budget · redaction.** Go back to the four incidents at the top and **match each to what would have happened had this box existed.** One of the four isn't solved by anything on the label yet. Which?

### What an interviewer will push on

*"Fifty teams call LLM providers directly. What problems does that create and what would you build?"* Scattered keys, no cost attribution, inconsistent failure handling and no way to enforce data rules. I'd build a thin, OpenAI-compatible gateway that authenticates teams, holds provider keys, routes logical model names by policy, fails over, meters spend against budgets and enforces residency, designed to be highly available since it's on everyone's path.

> **New words**
> - **LLM gateway:** an internal service through which an organisation's calls to language models pass.
> - **Workload identity:** a credential issued to a running service by the platform, instead of a long-lived key.
> - **Redaction:** removing or masking sensitive values from text.

### Check yourself

**1. Why speak the OpenAI-compatible API instead of designing a cleaner internal one?**
Adoption. Teams can migrate by changing a base URL and a key, keeping their SDKs and code. A bespoke API would require fifty rewrites.

**2. A team asks the platform to add their prompt templates and retrieval logic to the gateway. What do you say?**
Keep that in the team's service. The gateway should hold only cross-cutting concerns, since product logic in it couples every team to each other's changes.

## 2
### "Please change the model string in 63 places"

In October, a provider announces that a model the company uses heavily will be switched off in ninety days. An engineer runs a search across the organisation's repositories:

```
$ rg -l '"gpt-4o-2024-08-06"' | wc -l
63
```

**Sixty-three files, in thirty-one repositories, owned by nineteen teams.** Each has to notice, test a replacement, change the string and deploy, before January. The migration will take the whole ninety days and two services will break anyway.

The cause is a small design decision that was made sixty-three times: **the code names a specific model.**

### Name the need instead

You would never hard-code a database server's IP address into an application. You use a name, and something resolves it. **Do the same here. Teams ask for a logical name that describes what they need:**

```python
# before
client.chat.completions.create(model="gpt-4o-2024-08-06", ...)

# after
client.chat.completions.create(model="summarise", ...)
```

And the gateway holds the mapping:

```yaml
models:
  summarise:
    - provider: azure-india
      model: gpt-4o-2024-08-06
    - provider: self-hosted
      model: qwen3-32b

  extract-fast:
    - provider: provider-b
      model: small-fast-v3

  reason-hard:
    - provider: provider-a
      model: large-v5
```

When the deprecation notice arrives next time, **one team evaluates the replacement and changes one line of config. Zero deploys in product code.** This indirection is the single most valuable feature of a gateway, and it costs a dictionary lookup.

### Resolving a name

Each name maps to a **list** of candidates, and choosing among them is the router's job. Follow one request, a claims summary from the claims team, through the decision:

```
request: model="summarise", team=claims, data_class=health

candidates
  1. azure-india   gpt-4o        region: in     healthy   ₹210 / 1M
  2. provider-a    large-v5      region: us     healthy   ₹180 / 1M
  3. self-hosted   qwen3-32b     region: in     healthy   ₹ 60 / 1M

filter: health data must stay in India     →  drop 2
filter: team claims may use any remaining  →  keep 1, 3
filter: provider healthy right now         →  keep 1, 3
order:  policy for "summarise" is quality first

→ azure-india
   fallback: self-hosted
```

**Filters first, then preference.** And it produces not one answer but an ordered list, so that step 3's failover has somewhere to go.

### In code

```python
@dataclass(frozen=True)
class Target:
    provider: str
    model: str
    region: str
    price_per_m: float

def route(name: str, caller: Caller, req: Request) -> list[Target]:
    targets = config.models[name]

    targets = [t for t in targets if residency_ok(t, req.data_class)]
    targets = [t for t in targets if caller.may_use(t)]
    targets = [t for t in targets if health.is_up(t.provider)]

    if not targets:
        raise NoRoute(name, req.data_class)

    if config.strategy[name] == "cheapest":
        targets.sort(key=lambda t: t.price_per_m)
    return targets
```

It runs in microseconds, on data that is all in memory. Note the `raise`. **If no permitted target exists, the request fails with a clear error. It does not fall back to a target that the rules excluded**, which matters a great deal once residency is involved.

### Where does the config live?

Not in the gateway's code. **In a control plane: a small service or a git repository, owned by the platform team, that publishes routing config to the gateway instances.**

```
         CONTROL PLANE                      DATA PLANE
   ┌──────────────────────┐          ┌──────────────────────┐
   │ models, routes       │  push /  │ gateway instances    │
   │ team permissions     │  poll    │ config held in       │
   │ budgets              │ ───────▶ │ memory               │
   │ reviewed, versioned  │          │ serves every request │
   └──────────────────────┘          └──────────────────────┘
     changes a few times               400 times a second
     a day                             never waits for the
                                       box on the left
```

The split is a standard one and worth naming. **The control plane decides how things should behave and changes rarely. The data plane handles requests and must be fast and always up.** A request never calls the control plane. Step 6 leans on this.

And since a bad route can break fifty teams at once, config changes get what code changes get: **review, validation, a gradual rollout and one-command rollback.**

### The translation layer

Providers don't have identical APIs. System prompts go in different places, tool calls are shaped differently, streaming events differ. **The gateway accepts one shape and has an adapter per provider:**

```python
class Adapter(Protocol):
    def to_provider(self, req: Request, model: str) -> HttpRequest: ...
    def from_provider(self, resp: HttpResponse) -> Response: ...
    def stream_events(self, raw: AsyncIterator[bytes]) -> AsyncIterator[Chunk]: ...
    def usage(self, resp: Response) -> Usage: ...
```

A new provider is one new class. Be honest that **this is a leaky abstraction**: features that only one provider has need a passthrough, and a team using one is, knowingly, tied to that provider.

### A logical name is a promise

Now the subtlety that separates a good answer. **If `summarise` silently starts pointing at a different model, the claims team's output changes, without them deploying anything.** A new model may write longer summaries, or format dates differently, and break a parser downstream.

So changing what a name means is done with care:

1. **Each important name has an evaluation set**, contributed by the teams that use it
2. A candidate model is run against it before the switch
3. The change is **canaried**: 5% of traffic for that name, with output length, error rate and feedback compared
4. Teams that need to control the timing can pin a versioned name, `summarise@3`, and move when they choose

```yaml
summarise:
  targets:
    - { provider: azure-india, model: gpt-4o-2024-08-06, weight: 95 }
    - { provider: azure-india, model: gpt-5-mini,        weight:  5 }
```

A weight is all the mechanism a canary needs.

### Routing by cost

One more use of the same machinery, which tends to pay for the whole project. With all traffic visible, you can see that **a team is using a frontier model to classify emails into five categories**, 3 million times a month. Point their logical name at a small model, verify on their eval set and their bill drops by 90% with no work on their side.

### Reading the diagram

Three boxes have appeared: a **policy router, region · cost · health**, a **control plane** feeding it and **provider B, fallback.** Trace one `summarise` request and **say what each of the three words in the router's label did to the list of candidates.** Then say which box on the diagram could be switched off for an hour without a single request failing.

### What an interviewer will push on

*"A provider deprecates a model that 30 services use. How does your design help?"* Services call logical names that the gateway resolves from control-plane config, so the migration is evaluating a replacement against those names' eval sets, canarying it by weight and changing config, with no product deploys. Teams that need stability pin a versioned name. Routing applies residency and permission filters before preferences like cost.

> **New words**
> - **Logical model name:** an internal name for a capability, resolved by the gateway to a concrete provider and model.
> - **Control plane / data plane:** the components that manage configuration, and the components that handle live requests using it.
> - **Adapter:** code that translates between the gateway's common interface and one provider's API.

### Check yourself

**1. After the platform team repoints `extract` to a newer model, a billing job starts failing to parse dates in the responses. What process was missing?**
Evaluation against the consumers' test cases and a canary. A logical name's behaviour is an interface, so changing its target needs the care of an API change.

**2. No target for a request satisfies the residency rule because the Indian region is down. Should the router use the US provider?**
No. It should return an error. Residency is a hard filter, and availability doesn't override it.

## 3
### Monday, 10:14

The primary provider starts failing. Not dramatically: **requests hang for 60 seconds and then return a 503.** The support bot, the claims summariser and nine other products call it.

Before the gateway, what happened is instructive. Each service waited 60 seconds, then retried. Each retry waited another 60. **Threads piled up in services that had nothing wrong with them, and two products that don't even use LLMs on their main path went down with them.**

This step is what the gateway does at 10:14 instead.

### Fallback: try the next one

The router already returns an ordered list of targets. **So the basic behaviour is simple: if the first fails, try the second.**

```python
async def complete(req, targets: list[Target]) -> Response:
    last_error = None
    for t in targets:
        try:
            async with asyncio.timeout(t.timeout):
                return await adapters[t.provider].call(t, req)
        except RETRYABLE as e:
            metrics.increment("gateway.fallback", provider=t.provider)
            last_error = e
    raise AllTargetsFailed(last_error)
```

`RETRYABLE` deserves a moment, because **not every failure should move to the next provider:**

| Response | Try another target? | Why |
|---|---|---|
| Connection refused, DNS failure | **Yes** | Nothing happened |
| 503, 529 overloaded | **Yes** | Their problem, probably temporary |
| 429 rate limited | **Yes** | Another target has its own limits |
| Timeout before any response | **Yes** | Likely stuck |
| **400 bad request** | **No** | It will be just as bad at the next provider |
| **401, 403** | **No** | Our configuration is wrong. Alert |
| **Refused on safety grounds** | **No** | Shopping a refused prompt around providers is its own incident |

### But look at the cost of trying

With only that code, run Monday again. **Every single request first spends 60 seconds discovering that provider A is broken, and only then succeeds on B.**

```
request 1   ──▶ A  ···········60 s··········· ✗  ──▶ B ✓   62 s
request 2   ──▶ A  ···········60 s··········· ✗  ──▶ B ✓   62 s
request 3   ──▶ A  ···········60 s··········· ✗  ──▶ B ✓   62 s
   ... 400 times a second
```

For a support bot, 62 seconds is indistinguishable from down. **And there are now 24,000 requests sitting open against a provider that is struggling.** We are learning the same fact 400 times a second.

### A circuit breaker

The fix is to remember. **After enough recent failures, stop sending traffic to that provider at all**, and go straight to the fallback.

It is named after the thing in a fuse box, and it has three states:

```
            failures exceed threshold
   ┌────────┐  ───────────────────▶  ┌────────┐
   │ CLOSED │                        │  OPEN  │
   │        │                        │        │
   │ normal │                        │ skip   │
   └────────┘                        └───┬────┘
        ▲                                │ after 30 s
        │ probe succeeds                 ▼
        │                          ┌───────────┐
        └───────────────────────── │ HALF-OPEN │
                 probe fails       │ let a few │
                 → back to OPEN    │ through   │
                                   └───────────┘
```

- **Closed**: normal. Requests flow and failures are counted
- **Open**: requests to this provider are not attempted. They fail over in microseconds
- **Half-open**: after a pause, a few requests are let through as probes. If they work, close. If not, open again

### In code

A working one is about thirty lines:

```python
class Breaker:
    def __init__(self, window=30, min_calls=20, max_fail=0.5, cooldown=30):
        self.calls = deque()                 # (time, ok)
        self.opened_at = None
        self.window, self.min_calls = window, min_calls
        self.max_fail, self.cooldown = max_fail, cooldown

    def allow(self, now: float) -> bool:
        if self.opened_at is None:
            return True
        if now - self.opened_at < self.cooldown:
            return False
        return random.random() < 0.02        # half-open: 2% probe

    def record(self, ok: bool, now: float):
        if self.opened_at is not None:
            if ok:
                self.opened_at = None
                self.calls.clear()
            else:
                self.opened_at = now
            return

        self.calls.append((now, ok))
        while self.calls and self.calls[0][0] < now - self.window:
            self.calls.popleft()

        fails = sum(1 for _, good in self.calls if not good)
        if (len(self.calls) >= self.min_calls
                and fails / len(self.calls) > self.max_fail):
            self.opened_at = now
```

Two parameters are worth explaining. **`min_calls`**, so that one failure out of one call at 4 am doesn't open the circuit. And **the failure is a rate over a window**, so a provider that fails 2% of the time, as they all do, stays closed.

### Monday again

```
10:14:00   provider A starts hanging
10:14:08   first requests hit the 8 s timeout, fail over to B
10:14:21   breaker: 61% of last 30 s failed  →  OPEN
10:14:21   all traffic for these names goes to B, ~1 s each
           page: "provider-a circuit open"
10:14–11:03  2% probes, failing
11:03:40   a probe succeeds  →  CLOSED. traffic returns
```

**Users saw about twenty seconds of slow responses, during a fifty-minute outage.** And no product team did anything.

Notice the second line as well. **The timeout was 8 seconds and not 60.** Timeouts are set per logical name from its real latency distribution, and for streaming calls the one that matters is *time to first token.*

### Can the fallback take it?

A question to ask before an interviewer does. **At 10:14:21, all of A's traffic lands on B in the same second.** If B's rate limit with us is half of A's, we have moved the outage.

- **Know the fallback's capacity** and have the quota arranged in advance
- **Shed by priority** if it is short: the support bot keeps going, the overnight batch job waits
- **Ramp back gently** when A recovers, instead of switching all traffic in one second

### Is the fallback any good?

And the other question. **Provider B's model is a different model.** If nobody has ever run the claims summariser on it, the first time will be during an incident, in production.

So a fallback target goes through the same evaluation as a primary, **and receives 1% of normal traffic all the time**, which proves continuously that the path works, the key hasn't expired and the output is acceptable.

### Reading the diagram

A new box: **provider A, circuit open**, next to provider B. The label captures a moment in time. **Narrate the thirty seconds before the diagram looked like this and the thirty seconds after provider A recovers.** Then say what the diagram would do if provider B's circuit opened too.

### What an interviewer will push on

*"Your main model provider goes down. What happens to the fifty products?"* Timeouts and a per-provider circuit breaker in the gateway detect it within seconds and route to an evaluated fallback that already takes a trickle of traffic. Only retryable failures fail over. I'd size the fallback's quota in advance, shed low-priority traffic if needed and probe the primary in a half-open state to recover automatically.

> **New words**
> - **Fallback:** an alternative target used when the preferred one fails.
> - **Circuit breaker:** a mechanism that stops calls to a failing dependency for a period and periodically probes for recovery.
> - **Load shedding:** deliberately refusing lower-priority work so that higher-priority work can succeed.

### Check yourself

**1. A provider returns 400 because a prompt exceeds its context window. Should the gateway fail over automatically?**
Not as a general rule. A 400 indicates a problem with the request. Return it to the caller, unless there is an explicit policy to route long requests to a larger-context model.

**2. Why keep 1% of traffic on the fallback provider when the primary is healthy?**
It verifies continuously that credentials, quotas, the adapter and output quality are all fine, so the fallback isn't first tested during an outage.

## 4
### Where the words go

Incident four from step 1 deserves a closer look, because it is the one that nobody had noticed and it is the most serious. **The claims summariser takes a hospital discharge summary and produces five bullet points.** Its input, on a typical call:

> Patient: Sunil Deshmukh, 54. Admitted 2 Dec with acute myocardial infarction. History of type 2 diabetes and depression, on sertraline. Angioplasty performed...

For eight months, **that text was sent to an API endpoint in Virginia**, a few thousand times a day. The developer had copied a code sample. Nothing was hacked and nothing broke.

### Why that's a problem

A prompt is data leaving your systems. **When you call a hosted model, everything in the request is transmitted to that provider, to be processed on their servers, wherever those are.**

For many prompts, that is fine under a reasonable contract. For some it isn't. In India, the DPDP Act governs transfers of personal data, and sectoral regulators are stricter: the RBI requires payment data to be stored in India, and IRDAI has rules on where insurers keep policyholder records. **The exact obligations are for the legal team.** The engineering requirement that comes out of them is simple to state:

> **Some data may only be processed by models running in India, and some only by models running on our own machines.**

### Classify, then constrain

So requests carry a **data class**, and each class has an allowed set of destinations. Three or four classes are usually enough:

```yaml
data_classes:
  public:        # marketing copy, public documents
    allow: [any]

  internal:      # code, internal docs, no personal data
    allow: [provider-a, provider-b, azure-india, self-hosted]

  personal:      # names, contact details, policy numbers
    allow: [azure-india, self-hosted]
    region: in

  health:        # medical records, claims
    allow: [self-hosted]
    region: in
    log_bodies: false
```

Read the last one. **Health data goes only to open-weights models on the company's own GPUs in Mumbai, and its request bodies are never logged.**

That is what the third destination in the diagram is for: **self-hosted, in-region data.**

### Who decides the class?

This is the design question in the step. Three options:

| Source | Problem |
|---|---|
| **The caller sets a header** | They will forget, or copy a header from another service |
| **The gateway detects it from the text** | It will miss things. *"Patient has been low since the loss of his wife"* contains no keyword |
| **It is a property of the calling service, set at registration** | **This one, as the baseline** |

When the claims team registers their service, it is registered as `health`. **Every request from it is `health`, whatever it contains and whatever header it sends.** Then the other two are layered on top, with one rule: **they can make a request stricter, and never looser.**

```python
ORDER = ["public", "internal", "personal", "health"]

def data_class(caller: Caller, req: Request) -> str:
    candidates = [caller.registered_class]

    if header := req.headers.get("x-data-class"):
        candidates.append(header)
    if detected := detector.classify(req.text):
        candidates.append(detected)

    return max(candidates, key=ORDER.index)      # strictest wins
```

So a marketing service registered as `public`, where someone pastes in a customer complaint full of policy numbers, **is upgraded to `personal` for that request.** And the claims service can't downgrade itself by sending `x-data-class: public`.

### Fail closed

The rule has to hold in the bad case. **It is 10:14 on that Monday, and the self-hosted cluster is down.** The claims summariser sends a request. The fallback logic from step 3 is looking for somewhere to send it. Provider A is right there, healthy.

**It must return an error.**

```python
targets = [t for t in targets if t.provider in policy.allow]
if not targets:
    raise NoCompliantRoute(
        f"data class '{cls}' requires {policy.allow}; none available")
```

The residency filter runs **before** health and before fallback ordering, so a non-compliant target is never in the list that failover walks. Make this a test in CI, because it is exactly the kind of thing a well-meaning change breaks during an incident:

```python
@pytest.mark.parametrize("down", [[], ["self-hosted"]])
def test_health_data_never_leaves(down, router):
    router.mark_down(down)
    try:
        targets = router.route("summarise", data_class="health")
    except NoCompliantRoute:
        return
    assert {t.provider for t in targets} == {"self-hosted"}
```

The product then needs a plan for that error: **queue the claim and summarise it when the cluster is back**, which for a summariser is perfectly acceptable.

### The side doors

The model call is the obvious path out. **The same data leaves by other routes if nobody thinks about them**, and listing these is a strong interview moment:

- **Logs.** The gateway logs prompts for debugging, and ships logs to a SaaS tool abroad. *Hence `log_bodies: false`*
- **Caches.** A shared semantic cache could serve one customer's summary to another. Sensitive classes aren't cached
- **Embeddings.** A call to an embedding API carries the same text. **Same rules**
- **Evaluation sets.** Someone copies 500 real claims into a test fixture and runs it against provider B
- **Error reports.** An exception handler includes the request body and sends it to an error tracker
- **Traces.** Observability spans with the prompt as an attribute

### Running the self-hosted models

A brief word on what this destination costs, since it isn't free:

```
an open 32B model, two 80 GB GPUs, in Mumbai, ×2 for availability
  4 GPUs × ₹250/hour × 730 hours          ≈ ₹7.3 lakh a month
  plus an engineer who knows how to run it
```

It is usually weaker than the best hosted models and entirely adequate for summarising a discharge note. **Verify that on the claims team's evaluation set before promising it.** And some cloud providers offer hosted models with in-country processing under contract, which is what `azure-india` stands for in the config, and is often the right destination for `personal`.

### Prove it

Finally, someone will ask: *can you show that no health data left the country last quarter?* **Because every call went through one place that recorded its class and destination, the answer is a query:**

```sql
SELECT provider, region, count(*)
FROM   calls
WHERE  data_class = 'health'
  AND  at >= date '2026-09-01' AND at < date '2026-12-01'
GROUP  BY 1, 2;

--  self-hosted | in | 1,204,881
```

One row. That audit query is worth a surprising amount.

### Reading the diagram

A third destination has appeared: **self-hosted, in-region data.** Send two requests through the router: a blog post draft from marketing and Sunil Deshmukh's discharge summary. **Now switch the self-hosted box off and send both again.** One of them should behave exactly as before and the other should fail. Explain why that failure is the system working.

### What an interviewer will push on

*"Some of the data in prompts can't leave the country. How do you enforce that?"* Assign a data class per registered service, allow detection or a header only to make it stricter and filter candidate targets by class before health or fallback logic, so non-compliant providers are never eligible. If no compliant target is up, fail closed. I'd also cover logs, caches, embeddings and traces, and keep a per-call audit of class and destination.

> **New words**
> - **Data residency:** a requirement that data be stored or processed within a particular jurisdiction.
> - **Data classification:** labelling data by sensitivity so that handling rules can be applied.

### Check yourself

**1. A service registered as `health` sends a request with header `x-data-class: internal`. What class is applied?**
`health`. Request-level signals can only raise the classification.

**2. The only compliant provider is down, and the incident commander asks to route health traffic to a US provider "just for an hour". What does the design do?**
It refuses, by construction. That is a legal decision and not an operational one. The product should queue or degrade until a compliant route is available.

## 5
### The invoice, explained

Back to incident one. Finance had a bill for ₹31 lakh and one question: **who?** With every call passing through the gateway, answering it is mostly a matter of writing something down each time.

### What a call costs

First, the unit. **Model APIs charge per token, with different prices for input and output**, and often a discount for input served from the provider's cache. So the cost of one claims summary:

```
input     3,200 tokens   × ₹210 per million   =  ₹0.672
output      240 tokens   × ₹840 per million   =  ₹0.202
                                                 ──────
                                                 ₹0.874
```

Under a rupee. Times 1.1 million claims a month, **₹9.6 lakh.** Small numbers times large numbers is why nobody noticed.

Every provider response includes the token counts, so the gateway doesn't need to estimate anything after the fact. **It reads them off the response.**

### One event per call

After each call, emit a record:

```python
@dataclass(frozen=True)
class UsageEvent:
    id: str                  # unique per call
    at: datetime
    team: str                # from the caller's key
    service: str
    logical_model: str       # "summarise"
    provider: str            # "azure-india"
    model: str               # what actually served it
    input_tokens: int
    cached_tokens: int
    output_tokens: int
    latency_ms: int
    status: str              # ok, error, cancelled
    fallback: bool
```

Note what is **absent: the prompt and the response.** A usage event is about how much. Leaving the text out means these events can be kept for years and shown to finance, with no privacy problem.

Note also that both `logical_model` and `model` are recorded. *What was asked for* and *what answered* differ during a fallback, and the price depends on the second.

### Don't make the request wait for it

400 times a second, the gateway has a small record to store. **The naive version writes it to Postgres before returning the response, which puts a database on the critical path of every LLM call in the company.** If the database hiccups, fifty products stop.

So metering is asynchronous. **Drop the event on a queue and return:**

```
request ──▶ gateway ──▶ provider
              │
              │◀── response ──────────▶ caller    (not delayed)
              │
              └──▶ Kafka: usage events
                        │
                        ▼
                   consumer
                        │
              ┌─────────┴──────────┐
              ▼                    ▼
        running totals        warehouse
        per team (Redis)      every event
        "budget left"         "cost by team"
```

```python
def emit(event: UsageEvent):
    try:
        buffer.put_nowait(event)         # in-memory, flushed in batches
    except queue.Full:
        metrics.increment("usage.dropped")
```

Two consumers read it, for two different questions. **Running totals answer *how much has this team used so far?* within seconds, for budgets. The warehouse answers everything else**, later.

### Turning tokens into rupees

Prices change, so **apply them in the consumer, from a versioned price table**, and not in the gateway:

```sql
SELECT e.team,
       sum( (e.input_tokens - e.cached_tokens) * p.input_per_m
          +  e.cached_tokens                   * p.cached_per_m
          +  e.output_tokens                   * p.output_per_m
          ) / 1e6                                AS rupees
FROM   usage_events e
JOIN   prices p
  ON   p.provider = e.provider
 AND   p.model    = e.model
 AND   e.at >= p.valid_from AND e.at < p.valid_to
WHERE  e.at >= date '2026-11-01' AND e.at < date '2026-12-01'
GROUP  BY e.team
ORDER  BY rupees DESC;
```

The join on a validity range means last March's calls are priced at last March's rates.

### The answer finance wanted

That query, for the month in question:

```
team             service           rupees     vs. last month
claims           summariser        9,61,000       +4%
support          bot               3,88,000       +11%
underwriting     doc-extract      16,74,000      +812%  ◀──
everyone else    41 services       1,02,000       −2%
                                  ─────────
                                  31,25,000
```

**It took four seconds, and the mystery is over.** Drilling into the third row: a deploy on the 6th introduced a bug that retried failed extractions in a loop, resending a 90-page PDF each time. The team fixes it that afternoon.

### Budgets

Attribution explains last month. **A budget prevents next month.** Each team gets a monthly amount, with three levels:

```yaml
budgets:
  underwriting:
    monthly_rupees: 400000
    at_70_percent:  notify_team
    at_90_percent:  notify_team_and_manager
    at_100_percent: block_except: [tier-1]
```

Before a request is routed, the gateway checks the running total, which is a single read from Redis:

```python
async def check_budget(caller: Caller):
    spent = await redis.get(f"spend:{caller.team}:{this_month()}") or 0
    b = budgets[caller.team]
    if float(spent) >= b.monthly and caller.tier != "tier-1":
        raise BudgetExceeded(team=caller.team, spent=spent)
```

`tier-1` matters. **A customer-facing claims flow shouldn't go dark on the 28th because a batch job in the same team spent the money.** Critical services are exempt from the hard stop and alert loudly instead.

The retry loop from earlier would have hit the 70% alert on the 9th and been blocked on the 14th, **at ₹4 lakh instead of ₹16.7 lakh.**

(This check is slightly approximate, since totals lag by seconds and many requests run at once. Step 7 tightens it.)

### A dashboard per team

The last piece changes behaviour more than any enforcement. **Give every team a page that shows their own spend**: by service, by day, by model and the cost per unit of their work.

```
claims · summariser · November

  ₹9,61,000      1.1M calls      ₹0.87 per claim

  input tokens   ████████████████  77%
  output tokens  █████             23%

  tip: 61% of input is an identical 2,000-token system
       prompt. enabling prompt caching would save ~₹3.4 lakh
```

*₹0.87 per claim* is a number a product manager can reason about. **And the tip is generated from data the gateway already has.**

### Reading the diagram

The metering pipeline has been added: **usage events** and **cost by team.** Notice that the arrow leaves the **gateway** and doesn't pass through the router or back. **Say what that shape means for a request if Kafka is down for ten minutes, and what it means for the dashboard.**

### What an interviewer will push on

*"How would you attribute LLM costs to teams and enforce budgets?"* The gateway knows the caller and reads token counts from each response, so it emits a usage event per call, asynchronously, without prompt content. Consumers maintain near-real-time totals in Redis for budget checks and load events into a warehouse, joined with a versioned price table for reporting. Budgets alert at thresholds and block non-critical traffic at the limit.

> **New words**
> - **Metering:** recording resource usage per caller so that it can be attributed and charged.
> - **Cost attribution:** assigning spend to the team or service that caused it.

### Check yourself

**1. A call uses 10,000 input tokens, of which 8,000 were cached at ₹20 per million, with uncached input at ₹200 and 500 output tokens at ₹800. What did it cost?**
2,000 × 200 / 1M = ₹0.40, plus 8,000 × 20 / 1M = ₹0.16, plus 500 × 800 / 1M = ₹0.40. Total ₹0.96.

**2. Why emit usage events asynchronously?**
Writing to a database synchronously would add latency and a new failure point to every model call. A metering outage shouldn't stop the company's products.

## 6
### You built a single point of failure

The gateway has been live for six months and it is a success. Then, in a design review, a principal engineer asks:

> Before this, if a provider was down, some products broke. **What breaks if the gateway is down?**

**Everything. All fifty teams, at once.** We took fifty independent failures and built one large shared one. This step is about earning the right to have done that.

### List how it could fail

The exercise is to go through the boxes and unplug each:

| If this fails | Naive result | What we want |
|---|---|---|
| One gateway instance | Its requests fail | **Another instance takes them** |
| An availability zone | Gateway gone | **Instances in other zones keep serving** |
| The control plane | Gateway can't get routes | **Serve with the last known config** |
| Redis, for budgets | Every budget check errors | **Allow, and alert** |
| Kafka, for usage events | Requests block on metering | **Buffer, and keep serving** |
| A bad config push | Every route breaks in a second | **Validate, canary, roll back** |
| A bad gateway deploy | Same | Canary, roll back |

Now take them one group at a time.

### Stateless, in several places

The first two are the standard answer and there is little to add. **The gateway keeps no state of its own between requests**, so it can run as a dozen identical instances across three zones behind a load balancer, and losing any of them loses nothing.

```
                 load balancer
                 ┌─────┼─────┐
               zone a zone b zone c
                [gw]   [gw]   [gw]
                [gw]   [gw]   [gw]
```

One wrinkle specific to LLM traffic: **requests are long.** A streamed response can run for a minute, so a deploy that kills an instance immediately cuts hundreds of answers mid-sentence. Instances must **drain**: stop accepting new requests and wait, up to a couple of minutes, for open streams to finish.

### Running without the control plane

The control plane holds routes, keys and policies. **The data plane must not need it in order to serve a request.**

```python
class ConfigStore:
    def __init__(self, path="/var/cache/gateway/config.json"):
        self.path = path
        self.current = load(path)            # last known good, on disk

    async def refresh_forever(self):
        while True:
            try:
                new = await control_plane.fetch()
                validate(new)                # refuse nonsense
                atomic_write(self.path, new)
                self.current = new
            except Exception as e:
                log.warning("config refresh failed, keeping last good: %s", e)
            await asyncio.sleep(15 + random.random() * 5)
```

Read what this buys. **If the control plane is down for a day, no request notices.** Nobody can change a route, which is annoying. If an instance restarts during that day, it boots from the file on disk. And a config that fails validation is never applied.

This is called **static stability**: the system keeps doing what it was doing when its dependencies disappear.

### Decide which way each dependency fails

For each thing on the request path, choose deliberately what happens when it is unavailable. **The answer is not the same for all of them:**

| Dependency | If unavailable | Reason |
|---|---|---|
| **Budget check** (Redis) | **Fail open.** Allow and alert | An hour of unchecked spend is a cost. An hour with no LLM features is an outage |
| **Usage events** (Kafka) | **Fail open.** Buffer to disk | Same |
| **Authentication** | Use cached keys | Keys change rarely |
| **Residency policy** | **Fail closed** | Sending health data abroad can't be undone |

Being able to say *fail open here and closed here, and why* is most of a staff-level answer to this question.

### A bad change is more likely than a bad server

Look at the postmortems of large shared services and a pattern stands out: **the big outages are usually caused by a change.** A config with a typo, pushed to every instance in the same second, beats any number of availability zones.

So changes roll out in stages, automatically checked:

```
new config v214
   │  schema and policy validation
   │  "does every logical name still have a target?"
   ▼
one instance, 5 min        compare error rate with the others
   ▼
one zone, 15 min           compare again
   ▼
everywhere                 rollback = point back at v213, ~10 s
```

### Retries, and the rule about the first token

The callout on this step is a specific and very good detail: **retry only before the first token has been sent.**

Think about why. A claims agent asks the support bot a question, and the answer is streaming:

```
gateway ──▶ provider A

streamed to the user:  "The policy covers hospitalisation for up to"
                                                        ▲
                                          provider A drops here
```

The fallback logic from step 3 says: it failed, try provider B. **B generates a new answer from the beginning.** What the user sees:

> The policy covers hospitalisation for up to**Based on the policy document, the maximum cover is**...

Half of one answer welded to the start of another. **It may contradict itself, and there is no way to un-send the first half.**

So the rule has a clean boundary. **Until the first byte has gone to the caller, failures are invisible and can be retried freely. After it, they are the caller's to handle:**

```python
async def stream(req, targets):
    for t in targets:
        sent_anything = False
        try:
            async for chunk in adapters[t.provider].stream(t, req):
                yield chunk
                sent_anything = True
            return
        except RETRYABLE as e:
            if sent_anything:
                yield ErrorEvent("upstream_interrupted")   # tell them
                return
            metrics.increment("gateway.fallback", provider=t.provider)
    yield ErrorEvent("all_targets_failed")
```

On `upstream_interrupted`, a chat UI shows *Something went wrong, try again.* That is a much better outcome than a fabricated-looking hybrid.

### How much does it add?

One more expectation of a shared hop: **it must be nearly free.**

```
authenticate (cached)         0.3 ms
budget check (Redis)          1.0 ms
classify + route              0.5 ms
redaction scan                3.0 ms
proxy overhead                2.0 ms
                              ──────
added, p50                   ~7 ms

the model call itself       800–8,000 ms
```

Under one per cent. **Keep it that way: nothing on this path may make a slow network call that isn't the model.**

### And a last resort

Even so, design for the day it is down. **The most critical two or three products get a documented break-glass path**: a flag that sends them directly to a provider with a separate, tightly held key. It is used perhaps once a year. It is also tested once a quarter, since an untested escape route is a rumour.

### Reading the diagram

No new boxes. **Put your finger on each box in turn and unplug it, aloud: what happens to a request from the support bot?** You should be able to answer for the control plane, provider A, usage events and the gateway itself. For exactly one of them the honest answer should be uncomfortable.

### What an interviewer will push on

*"The gateway is now a single point of failure. How do you mitigate that?"* Run it stateless across zones with connection draining, keep the data plane statically stable on last-known-good config, choose fail-open for budgets and metering and fail-closed for residency, roll out config and code in stages with fast rollback, retry only before the first token has been streamed and keep a tested break-glass path for critical services.

> **New words**
> - **Static stability:** the property that a system continues to operate with its existing state when its control dependencies fail.
> - **Draining:** letting in-flight requests finish on an instance that has stopped accepting new ones.
> - **Break-glass:** a pre-arranged emergency procedure that bypasses normal controls.

### Check yourself

**1. Redis, which holds budget totals, is down. Should the gateway reject LLM requests?**
No. Allow them and alert. Temporarily unenforced budgets are far less harmful than every LLM feature in the company failing.

**2. A provider fails after 40 tokens of a response have been streamed to the client. Why not fail over to another provider?**
The client has already received part of an answer. A second model would start a new one, producing a spliced and possibly contradictory response. Send an error event instead.

## 7
### The race to the budget

Underwriting has ₹5,000 left in its monthly budget. On the 29th, a batch job starts and **fires 2,000 document extractions in the same second.** Each will cost about ₹15.

Run them through the budget check from step 5:

```python
spent = await redis.get(f"spend:underwriting:2026-12")
if spent < budget:
    allow()
```

- Request 1 reads the total: ₹5,000 left. **Allowed**
- Request 2 reads the total: ₹5,000 left. **Allowed**
- ...
- Request 2,000 reads the total: ₹5,000 left. **Allowed**

The total is only updated when a call *finishes*, which is twenty seconds from now. **All 2,000 pass the check, and the team spends ₹30,000 against ₹5,000 remaining.** Six times over, in one second, with every line of code doing what it says.

### You know this bug

It is the same shape as overselling the last seat on a flight, or two ATM withdrawals against one balance. **Check, then act, with a gap in between.** And the solution is the one payments systems have used for decades.

### Think of a hotel

When you check into a hotel, the front desk doesn't know what your bill will be. **So they place a hold on your card, say ₹10,000.** Three days later your actual bill is ₹6,400. They charge that and release the rest.

That is the whole pattern, and it has three moves:

```
1. RESERVE   before the call, set aside the most it might cost
2. CALL      the model
3. SETTLE    after, replace the reservation with the actual cost
```

### What might it cost?

Before the call, we know most of it. **The input tokens can be counted from the prompt, and the output is capped by `max_tokens`.** So an upper bound is computable:

```python
def estimate(req, price) -> int:
    input_tokens = count_tokens(req.messages)
    max_output = req.max_tokens or price.default_max_output
    rupees = (input_tokens * price.input_per_m
              + max_output * price.output_per_m) / 1e6
    return ceil(rupees * 100)          # integer paise
```

For an extraction with 40,000 input tokens and `max_tokens=4000`, this says ₹11.76. The real cost will likely be lower, since the model won't use all 4,000. **That's fine. It is a hold.**

Note that money is in **integer paise.** Floating point and running totals of money don't mix.

### Reserve, atomically

The check and the increment must be **one indivisible operation**, or the race is still there. Redis runs a Lua script atomically, so:

```python
RESERVE = """
local spent    = tonumber(redis.call('GET', KEYS[1]) or '0')
local reserved = tonumber(redis.call('GET', KEYS[2]) or '0')
local amount   = tonumber(ARGV[1])
local limit    = tonumber(ARGV[2])

if spent + reserved + amount > limit then
  return 0
end
redis.call('INCRBY', KEYS[2], amount)
return 1
"""

async def reserve(team: str, paise: int, limit: int) -> bool:
    keys = [f"spent:{team}:{month()}", f"reserved:{team}:{month()}"]
    return bool(await redis.eval(RESERVE, 2, *keys, paise, limit))
```

Run the batch job again. **Request 1 reserves ₹11.76, request 2 reserves ₹11.76 and by request 426 the reservations add up to ₹5,000. Request 427 is refused.** It doesn't matter that nothing has finished yet, because reservations count.

### Settle

When the response comes back, with its real token counts:

```python
SETTLE = """
redis.call('DECRBY', KEYS[2], ARGV[1])
redis.call('INCRBY', KEYS[1], ARGV[2])
return 1
"""

async def settle(team: str, held: int, actual: int):
    keys = [f"spent:{team}:{month()}", f"reserved:{team}:{month()}"]
    await redis.eval(SETTLE, 2, *keys, held, actual)
```

One call, walked through:

```
                          spent     reserved    available
before                  3,95,000         0        5,000
reserve ₹11.76          3,95,000     11.76        4,988.24
   ... 18 seconds ...
settle, actual ₹7.10    3,95,007.10      0        4,992.90
```

**The ₹4.66 that wasn't used is available again.**

### Every ending must settle

Now list the ways a call can end, because each one must release its hold:

| The call | Settle with |
|---|---|
| Succeeded | Actual tokens |
| Failed before the provider did any work | **0** |
| **Streamed, and the client disconnected halfway** | The tokens generated up to then. The provider charges for them |
| Fell back to a second provider | What the second one cost, at its price |
| **The gateway instance crashed** | Nothing will settle it. **See below** |

In code, that is a `try/finally`. For the crash, **every reservation is also recorded with an expiry**, and a sweeper releases any older than, say, ten minutes. Otherwise leaked holds would slowly eat every team's budget.

```python
async def metered(caller, req, call):
    held = estimate(req, price_for(req))
    if not await reserve(caller.team, held, budgets[caller.team]):
        raise BudgetExceeded(caller.team)

    actual = 0
    try:
        resp = await call(req)
        actual = cost_of(resp.usage)
        return resp
    except Interrupted as e:
        actual = cost_of(e.partial_usage)
        raise
    finally:
        await asyncio.shield(settle(caller.team, held, actual))
```

### Retries

The callout on this step: **retries need idempotency keys or teams pay twice.**

Here is how. The claims service calls the gateway. The gateway calls the provider, which takes 25 seconds. **The claims service has a 20-second timeout, so it gives up and retries.** The first call was still running and completes. Now there are two provider calls, two charges and one claim.

The fix is the standard one. **The caller sends a key identifying the operation, and the gateway remembers it:**

```http
POST /v1/chat/completions
Idempotency-Key: claim-88123-summary
```

```python
async def handle(caller, req):
    key = req.headers.get("idempotency-key")
    if not key:
        return await metered(caller, req, call)

    slot = f"idem:{caller.team}:{key}"
    if not await redis.set(slot, "running", nx=True, ex=600):
        return await wait_for_result(slot)        # attach to the first

    resp = await metered(caller, req, call)
    await redis.set(slot, dump(resp), ex=600)
    return resp
```

**The retry attaches to the call that is already running and receives its result.** One provider call, one charge. The key is scoped by team, so two teams using the same string can't see each other's responses.

### The ledger is still the event log

One clarification of roles. **The Redis counters exist to make a fast yes-or-no decision. They are not the accounting record.** That remains the usage events from step 5. Once an hour, a job recomputes each team's spend from the events and corrects the counter, and once a month the events are reconciled against the provider's invoice.

It is the usual pairing: **a fast approximate control, and a slower source of truth that keeps it honest.**

### Reading the diagram

The boxes are unchanged. **This step is three moments on the life of one request: before the router, during the provider call and after it.** Point to where each happens. Then run the batch job through: which box says no to request 427, and what had it been told by the 426 requests before it?

### What an interviewer will push on

*"Many requests arrive at once from a team that's nearly out of budget. How do you stop them overspending?"* Reserve an upper-bound estimate, from input tokens and max output tokens, atomically against spent plus reserved before calling the provider, then settle to actual usage when the call ends, including on errors and disconnects, with expiry for crashed holds. Client retries carry idempotency keys so they attach to the running call instead of paying twice.

> **New words**
> - **Reservation (hold):** an amount set aside before an operation whose final cost isn't known yet.
> - **Settlement:** replacing a reservation with the actual cost once it is known.
> - **Idempotency key:** a client-supplied identifier that lets a server recognise a retry of the same operation.

### Check yourself

**1. A team has ₹100 available. Ten requests arrive together, each with an estimated maximum of ₹15. With atomic reservation, how many are admitted immediately?**
Six, reserving ₹90. The seventh would take the total to ₹105. More can be admitted as the first ones settle below their estimates.

**2. A client disconnects halfway through a streamed response and the gateway settles the call at ₹0. What is wrong?**
The provider charges for the tokens already generated. The settlement should use the partial usage, or the team's counter drifts below real spend.

## 8
### Slow is worse than down

Step 3 handled a provider that fails. **This last step is about a provider that doesn't**, which is more common and more dangerous.

It is a Wednesday afternoon. Provider A hasn't gone down. **It has gone from answering in 2 seconds to answering in 45.** Every request succeeds, eventually.

### Watch what that does

Look at the circuit breaker. **Failure rate: 0%. It stays closed.** By its definition, everything is fine.

Now look at the gateway, and count:

```
requests arriving for provider A          100 per second

when A answers in  2 s:   100 ×  2  =    200 open at once
when A answers in 45 s:   100 × 45  =  4,500 open at once
```

Traffic hasn't changed at all. **The number of requests in flight has gone up by a factor of 22**, because each one stays 22 times as long. That relationship is Little's law, and it is the whole incident:

> in flight = arrival rate × time each one takes

Each of those 4,500 holds a connection, memory and a place in some pool. **The gateway runs out of them.** And then:

```
14:02  provider A slows to 45 s
14:04  4,500 requests parked on A. connection pool exhausted
14:05  requests for provider B start failing: no connections free
14:05  requests for the self-hosted model start failing
14:06  the gateway fails its health check and is restarted
14:06  ALL FIFTY TEAMS DOWN
```

**Provider B was perfectly healthy. So was the self-hosted cluster. They went down because provider A was slow.** A dependency that fails fast gives its resources back. One that is slow keeps them.

### Fix 1: a cap per provider

The first fix is to make sure one provider can't take everything. **Give each provider a maximum number of requests that may be in flight to it at once.** It is called a **bulkhead**, after the walls that stop one flooded compartment from sinking a ship.

```python
class Bulkhead:
    def __init__(self, limit: int):
        self.limit, self.inflight = limit, 0

    @asynccontextmanager
    async def slot(self):
        if self.inflight >= self.limit:
            raise ProviderBusy()            # at once. no waiting
        self.inflight += 1
        try:
            yield
        finally:
            self.inflight -= 1

bulkheads = {
    "provider-a":  Bulkhead(600),
    "provider-b":  Bulkhead(400),
    "self-hosted": Bulkhead(150),
}
```

`ProviderBusy` is retryable, so **request 601 goes straight to provider B.** Provider A can hold at most 600 requests hostage, and everything else keeps working.

Note that it **rejects instead of queueing.** A queue in front of a slow dependency is just a second place for requests to pile up.

### Fix 2: a timeout that means something

The second fix: **don't wait 45 seconds for something that normally takes 2.** For streaming calls, which is most of them, the useful deadline is on the **first token**, since a long answer that is flowing is fine and a silent one isn't.

```python
async def first_token_within(stream, seconds: float):
    it = stream.__aiter__()
    async with asyncio.timeout(seconds):
        first = await anext(it)         # raises if nothing arrives

    yield first
    async for chunk in it:              # no deadline on the rest
        yield chunk
```

And because it fires **before the first token**, the request can still fail over cleanly, by the rule from step 6. Set it per logical name, from data: if p99 time to first token for `summarise` is 3 seconds, a deadline of 6 is reasonable.

### Fix 3: teach the breaker about slowness

The third fix closes the blind spot. **Count a call that exceeded its latency threshold as a failure for the breaker's purposes**, whether or not it eventually succeeded:

```python
ok = response.ok and ttft < policy.slow_after
breaker.record(ok, now)
```

One line. Now a provider where half the calls take 45 seconds **opens its circuit**, exactly as if it were returning errors.

### The same Wednesday, with all three

```
14:02:00  provider A slows to 45 s
14:02:06  first requests hit the 6 s first-token deadline,
          retried on B. users see a 7 s answer
14:02:09  A's bulkhead is full at 600. new requests → B instantly
14:02:31  A's breaker: 74% slow over 30 s  →  OPEN
14:02:31  all traffic on B, ~2 s responses. page sent
15:47     probes to A are fast again  →  CLOSED, ramped back
```

**Half a minute of degraded latency instead of a company-wide outage.** The three mechanisms did different jobs: the deadline rescued individual requests, the bulkhead protected everyone else and the breaker stopped the whole thing.

| Mechanism | Question it answers | Acts in |
|---|---|---|
| **Deadline** | How long will *this request* wait? | Seconds |
| **Bulkhead** | How much can *this provider* hold? | Instantly |
| **Circuit breaker** | Should we use this provider *at all* right now? | Tens of seconds |

### Fail over to something you have tested

The summary of this step says *use an evaluated fallback*, and it is worth one more beat. **At 14:02:31 the entire company's traffic moved to a different model.** That is only good news if someone already knows that B produces acceptable output for those logical names, has the quota to take the load and has been sending it 1% of traffic all year. All three were arranged on a calm day, in step 3.

For names with no acceptable fallback, the right configuration is **none**, and a clear error that the product handles. A wrong answer about someone's insurance cover is worse than *try again shortly.*

### Practise it

Everything in this step can be tested on a Tuesday morning, on purpose. **Inject 40 seconds of latency into calls to provider A, in staging and then for 1% of production, and watch.** Teams that do this find the pool that nobody capped. Teams that don't, find it at 14:05.

### The callout

The last line of the lesson in the outline is worth repeating exactly: **a gateway is a single point of failure you chose to build.** It gave the company attribution, residency, key management and one place to change a model. It also means that the reliability engineering in steps 6, 7 and 8 isn't optional polish. **It is the price of the first five steps.**

### The whole answer, in one minute

> "A thin, OpenAI-compatible gateway between our services and model providers. It authenticates teams and holds provider keys, resolves logical model names through versioned config and filters targets by data residency, failing closed. It meters every call asynchronously and enforces budgets with atomic reserve and settle. Providers are isolated with per-provider concurrency caps, first-token deadlines and circuit breakers that count slow calls, with evaluated fallbacks. The data plane is stateless and keeps serving on cached config."

### Reading the diagram

The finished design. **Replay 14:02 on it twice: once with a gateway that has only the circuit breaker on errors, and once with all three mechanisms.** In each run, say what colour the box for provider B is at 14:06. Then, for a last question to yourself: which arrow on this diagram would you most want an alert on?

### What an interviewer will push on

*"One provider becomes very slow but doesn't return errors. What happens to your gateway?"* Without protection, in-flight requests to it multiply by the latency increase and exhaust shared connections, taking down traffic to healthy providers. I'd cap concurrency per provider, put a deadline on time to first token so requests can fail over before anything is streamed and count slow calls as failures in the circuit breaker, with an evaluated fallback that has the capacity.

> **New words**
> - **Bulkhead:** a per-dependency resource limit that stops one failing dependency from exhausting resources needed for others.
> - **Little's law:** the average number of requests in a system equals the arrival rate times the average time each spends in it.
> - **Time to first token (TTFT):** the delay before a streaming response produces its first output.

### Check yourself

**1. A dependency's latency rises from 1 s to 20 s at a steady 50 requests per second. How many requests are in flight before and after?**
50 before and 1,000 after.

**2. A circuit breaker is configured to open at 50% errors. A provider takes 40 s for every call and succeeds. Does it open? What would you change?**
No, since nothing is failing by its definition. Count calls over a latency threshold as failures, and add a deadline and a concurrency cap.

**3. Why should a bulkhead reject when full instead of queueing requests?**
Queued requests still hold memory and connections and wait behind a slow dependency. Rejecting immediately frees resources and lets the request fail over while there is still time.
