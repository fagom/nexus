## 1
### Version: immutable

Think of a **bank's official forms**. The loan application has a form number and a revision: "Form 14B, rev. 7". When the bank updates it, they don't scribble over the old copies in circulation; they issue **rev. 8**, and rev. 7 still exists in the archive so that an application filed last March can be examined *as it was then*. If someone asks "which form did this customer sign?", the answer is a precise revision. A **prompt** in an AI application is the same kind of artefact: it shapes every answer the system gives, it changes over time, and you need to know **exactly which version produced which answer**. Treating it as a string constant buried in a Python file, edited in place, throws that away.

The caption: *"Every edit is a new version."* The picture shows one box: `author`.

### Why prompts need management

| Situation | Without management | With management |
|---|---|---|
| A customer complains about an answer from last Tuesday | Nobody knows which wording was live | The trace shows `support-answer v14` |
| Quality drops after a Friday edit | You can't see what changed or revert cleanly | Diff v14 vs v13, move the label back |
| A product manager wants to improve tone | A developer must edit code, test and deploy | An author edits the text, tests it, releases it by label |
| Two people edit the same prompt | Merge conflicts in code, or silent overwrites | Each edit is its own version with an author and note |
| You want to compare wording A with B | Copies in git branches | Both are versions; route traffic and compare |
| An incident needs a fast fix | Redeploy the service | Move a pointer; no deploy |

Prompts are **code and configuration at once**: they define behaviour like code, but are edited by non-engineers like content, and change faster than release cycles. A small amount of structure resolves that tension.

### Immutable versions

The central rule: **a version never changes after it is created.** Editing means making a *new* version. The lab's `Prompts` class starts there:

```python
class Prompts:
    def __init__(self):
        self.versions, self.labels = {}, {}

    def add(self, name, text):
        self.versions.setdefault(name, []).append(text)        # append only
        return len(self.versions[name])                        # the new version number: 1, 2, 3, ...
```

```python
p = Prompts()
print(p.add("summarise", "Summarise: {text}"))                 # 1
print(p.add("summarise", "Summarise for a {audience}: {text}"))# 2
```

`add` **appends** to a list, so version 1 is untouched when version 2 arrives, and numbering is simply the new length of the list. Notice there is no `update` or `delete` method. That absence is the design: if you could edit version 2 in place, a trace saying "answered with version 2" would no longer be reliable, because *which* version 2 would be ambiguous.

Why immutability matters:

| Property | Gives you |
|---|---|
| **Reproducibility** | Re-run an old trace with exactly the prompt it used |
| **Auditability** | "What was live on 3 December?" has one answer |
| **Safe rollback** | The old version is still there to point at |
| **Safe experiments** | Two versions can run side by side without interfering |
| **Trustworthy comparisons** | Metrics by version mean something |

Real registries add metadata to each version: **author**, **timestamp**, a **commit message** ("shorter, ask for the order number first"), and often a **config** (model name, temperature, a JSON schema for the output), because a prompt and the settings it was tested with belong together.

### Prompts are templates with variables

Prompts have blanks: the user's text, the audience, retrieved documents. The lab's starting cell shows the idea with Python's own string formatting:

```python
template = "Summarise for a {audience}: {text}"
print(template.format(audience="manager", text="the outage lasted 12 minutes"))
# Summarise for a manager: the outage lasted 12 minutes
```

and a missing variable fails loudly: `template.format(audience="x")` raises `KeyError: 'text'`. (LangChain's `ChatPromptTemplate` does the same with a clearer message, as the prompts lesson showed.) A registry stores the **template** with named variables, and the application **compiles** it at call time by filling in the variables. Rules worth keeping:

- **Name variables clearly** and keep the list stable across versions, or an app expecting `{text}` breaks when version 5 renames it to `{document}`
- Treat the variable list as the prompt's **interface**; changing it is a *breaking change* needing a coordinated code change
- Escape literal braces (`{{ }}`) in templates that contain JSON examples
- Keep **secrets and personal data out** of templates; variables are the only place user content belongs

### What belongs in a registry, and what doesn't

| Keep in the registry | Keep in code |
|---|---|
| System prompts, instructions, few-shot examples | Business logic, validation, permissions |
| Judge rubrics and classifier instructions | The decision about *whether* to call a model |
| Tone and style guidelines | Tool implementations |
| Per-locale wording | Secrets, API keys |
| Model settings that were tuned *with* the text | Infrastructure configuration |

A rule of thumb: if a domain expert could improve it without understanding Python, it's a candidate for the registry; if getting it wrong is a security issue, keep control in code.

### Git or a registry?

Both can version prompts:

| | Prompts in git, shipped with code | A prompt registry (a database or Langfuse) |
|---|---|---|
| Review process | Pull requests: familiar, strong | Built-in review and comments, depending on the tool |
| Release speed | Needs a deploy | Immediate by label |
| Who edits | Developers | Developers and domain experts |
| Tied to code version | Exactly | Loosely: must be tracked deliberately |
| Rollback | Revert and deploy | Move a label |
| Best for | Small teams, prompts that change rarely, code-coupled prompts | Frequent iteration, non-engineer authors, many prompts |

Neither is "right". A common hybrid: prompts live in the registry for fast iteration, with **a copy cached or committed as a fallback**, so the app still works when the registry is unreachable.

### Reading the diagram

One box: `author`. **Every prompt starts with a person writing or editing it; the discipline of this lesson is that the author's edit never overwrites what exists, it adds a new numbered version, and the earlier ones stay exactly as they were.** Say which methods the lab's registry deliberately lacks, and why.

### What an interviewer will push on

*"Why version prompts, and what does immutability buy you?"* "A prompt determines behaviour, so I need to know exactly which wording produced any answer, reproduce it, diff it, compare versions and roll back; immutable, numbered versions with author and notes make that reliable, because an edit can never change what an earlier trace used."

*"What is a breaking change to a prompt?"* "Changing its variables, such as renaming `{text}` or requiring a new one, or changing the expected output format, since the calling code or downstream parser depends on them; those need a coordinated release, whereas pure wording changes don't."

> **New words**
> - **Prompt version:** one numbered, unchangeable edit of a prompt.
> - **Immutable:** cannot be changed after creation.
> - **Template:** text with named blanks to fill.
> - **Variable:** a named blank such as `{text}`.
> - **Compile (a prompt):** fill in variables to get the final text.
> - **Breaking change:** one that requires code changes elsewhere.
> - **Prompt registry:** a store that versions and serves prompts.
> - **Config (of a version):** model settings saved with the text.

### Check yourself

**1. What does `Prompts.add` return and why can't a version be edited?**
The new version number; there is no edit method, so earlier versions stay exactly as they were.

**2. What happens if you call `.format` without a required variable?**
It raises a `KeyError` naming the missing variable.

## 2
### Label: release by pointer

The caption: *"The app asks for `production`."* The picture adds `prompt registry` and `app`: `author → prompt registry → app`.

### Separating "written" from "live"

Versions answer "what was the text?". A second question is "**which version is live right now?**". If the application hard-codes "use version 7", releasing means a code change. Instead, the application asks for a **label**, a movable name that **points at** one version:

| Label | Typical meaning |
|---|---|
| `production` | What real users get |
| `staging` | What testers and the pre-release environment get |
| `canary` | A small share of traffic, to test cautiously |
| `latest` | The newest version (convenient, but not for production) |
| `experiment-a` / `experiment-b` | Variants in an A/B test |

Versions are **immutable**; labels are **mutable pointers**. Releasing means **moving a label**; no code is touched, no deploy happens.

### The lab's registry, completed

```python
class Prompts:
    def __init__(self):
        self.versions, self.labels = {}, {}

    def add(self, name, text):
        self.versions.setdefault(name, []).append(text)
        return len(self.versions[name])

    def release(self, name, version, label="production"):
        if not 1 <= version <= len(self.versions.get(name, [])):
            raise KeyError((name, version))
        self.labels[name, label] = version

    def get(self, name, label="production"):
        version = self.labels[name, label]
        return version, self.versions[name][version - 1]
```

Two structures hold everything: `versions[name]` is the list of texts (index 0 is version 1), and `labels[(name, label)]` is the version number a label currently points to. Trace through the lab's checks:

```python
p = Prompts()
print(p.add("s", "one"), p.add("s", "two"))      # 1 2          two versions
p.release("s", 1)                                 # production -> v1
p.release("s", 2, "staging")                      # staging    -> v2
print(p.get("s"), p.get("s", "staging"))          # (1, 'one') (2, 'two')

p.release("s", 2)                                 # promote v2: production -> v2
print(p.get("s"))                                 # (2, 'two')

p.release("s", 1)                                 # roll back: production -> v1
print(p.get("s"))                                 # (1, 'one')
```

| Step | production → | staging → | What a call to `get("s")` returns |
|---|---|---|---|
| after `release("s", 1)` | v1 | | `(1, "one")` |
| after `release("s", 2, "staging")` | v1 | v2 | `(1, "one")` (users still on v1) |
| after `release("s", 2)` | v2 | v2 | `(2, "two")` |
| after `release("s", 1)` | **v1** | v2 | `(1, "one")`: **rolled back** |

Look at the last row: **rolling back is just moving the label.** Version 2 isn't deleted; it simply isn't the one `production` points to. That's why a rollback takes seconds, with no deploy, no code review and no downtime. The whole safety story of prompt releases is in those two lines.

### Safe failure modes

The lab also checks two failure behaviours:

```python
p.release("s", 3)                    # KeyError: ('s', 3)    releasing a version that doesn't exist
p.get("s", "canary")                 # KeyError: ('s', 'canary')    asking for a label that was never set
```

Both **fail loudly** instead of doing something surprising. Releasing a missing version would otherwise leave production pointing at nothing; asking for an unset label shouldn't quietly fall back to some random version. In a real application, decide the *caller's* policy explicitly: on a missing label, **fall back to a known-good version bundled with the code**, and log a warning, so that a registry mistake degrades gracefully rather than taking the feature down.

### A safe release routine

A practical process, from least to most careful:

1. **Author** writes version N with a note
2. **Test** it offline: run the eval set (the evals lesson) against N, compare with the current production version, check cost and latency
3. **Release to `staging`**; run end-to-end tests; let colleagues try it
4. **Canary**: point `canary` at N for 5 to 10% of traffic; watch error rates, scores, cost and user feedback, **per version**
5. **Promote**: move `production` to N
6. **Watch**: keep dashboards open for an hour; keep the previous version ready
7. **Roll back** by moving `production` back if metrics regress

Each step uses only labels and versions, with no code change.

### Releasing requires care and control

A label move changes live behaviour for every user, so it deserves controls like code deploys:

| Control | Why |
|---|---|
| **Permissions**: who can change `production` | Authors may edit versions freely, only a few may release |
| **Audit log**: who moved which label, when | Incident review |
| **Required evals**: a gate before moving `production` (the evals lesson) | Stops obvious regressions |
| **Approvals** for high-risk prompts (safety, billing) | Two-person rule |
| **Change notes** | The next person knows why |
| **Environments**: separate `staging` and `production` pointers or projects | Experiments never touch users |

And since prompt text can leak into responses, treat prompts that contain **proprietary instructions** as sensitive: don't put secrets in them, and don't assume a user can't extract them.

### Caching, so the registry isn't a point of failure

If every request fetches its prompt from a remote registry, then a slow or unreachable registry slows or breaks every request. Standard remedies:

- **Cache** the fetched prompt in memory for a short time (say 60 seconds), refreshing in the background, so a label move reaches users within a minute without a network call per request
- **Keep a local fallback**: a bundled copy of the last-known-good prompt, used if the registry is unreachable or the label is missing
- **Fetch at startup and refresh**, rather than on the hot path
- **Fail safe**: if everything fails, use the fallback and alert; never serve an empty prompt

The cache TTL is a trade-off: longer = fewer calls and slightly slower propagation of a rollback. For safety-critical prompts, keep the TTL short.

### Using a registry from code

Whether your registry is a hosted tool or the lab's class, the application pattern is the same:

```python
version, text = prompts.get("support-answer")                 # by label, "production" by default
messages = [("system", text.format(company="Acme", language="English")), ("user", question)]
reply = model.invoke(messages)
```

and note down `version` for the trace (next step). In LangChain, you'd build a `ChatPromptTemplate` from the fetched text and attach the version as metadata.

### Reading the diagram

Three boxes: `author`, `prompt registry` and `app`. **The registry in the middle holds immutable versions and movable labels: the author writes into it, and the app reads from it by label, so the two never talk directly and a release is a single pointer move.** Say what a rollback is in the lab's registry, and what each of the two `KeyError` cases protects against.

### What an interviewer will push on

*"How do you release a prompt change safely?"* "Versions are immutable and the app asks for a label such as production; I evaluate the new version offline against the current one, release it to staging, canary it to a small share of traffic while watching per-version metrics, then move the production label, and rolling back is just moving the label back, with no deploy."

*"What if the prompt registry is down?"* "The app caches fetched prompts with a short TTL and keeps a bundled last-known-good fallback, failing safe and alerting rather than serving an empty prompt, so the registry is never a single point of failure."

> **New words**
> - **Label:** a movable name pointing at a version.
> - **Release / promote:** point a label at a version.
> - **Rollback:** point the label back at an earlier version.
> - **Canary:** a small share of traffic on a new version.
> - **Staging:** a pre-production environment or label.
> - **TTL (time to live):** how long a cached value is reused.
> - **Fallback prompt:** a bundled last-known-good copy.
> - **Audit log:** a record of who changed what and when.

### Check yourself

**1. In the lab, after `release("s", 2)` then `release("s", 1)`, what does `get("s")` return?**
`(1, "one")`: production was moved back to version 1.

**2. Why does `release` raise `KeyError` for a version that doesn't exist?**
So production can never point at a missing version.

## 3
### Trace: close the loop

The caption: *"Compare quality and cost by version."* The picture's last box: `traces by version`.

### Without the link, versions are bookkeeping

Versions and labels give you control. But the point of managing prompts is to **learn which wording is better**, and that needs every answer the system gives to carry a note of **which version produced it**. That connection turns a prompt registry from a filing cabinet into a feedback loop.

```
author → registry (versions, labels) → app → model call → TRACE records "prompt: support-answer, version 14"
                  ▲                                                       │
                  └────── compare quality, cost, latency BY VERSION ◀─────┘
```

### Recording the version on the trace

When your app fetches a prompt, it already knows `(name, version)`. Put both on the span that wraps the model call, using the attribute techniques from the tracing lessons:

```python
version, text = prompts.get("support-answer")                        # (14, "You are a support assistant...")
with tracing.tracer.start_as_current_span("answer") as span:
    span.set_attribute("prompt.name", "support-answer")
    span.set_attribute("prompt.version", version)
    span.set_attribute("release", "2026-12-18")
    reply = model.invoke([("system", text), ("user", question)])
```

Now each trace says which version made it. Platforms such as Langfuse go further and can **link** a prompt version directly to the model-call spans (a "generation" is tied to the prompt object that produced it), giving per-version dashboards without extra work. If you roll your own, plain attributes like these are enough, as long as you use the **same names everywhere** so you can filter and group by them.

### Comparing versions

With the version on every trace, the questions of the earlier lessons gain a dimension:

| Metric (from traces) | Question answered |
|---|---|
| **Eval score** by version (offline) | Does v15 beat v14 on the test set? |
| **Online score** (feedback, sampled judge) by version | Do real users prefer it? |
| **Tokens and cost** per call by version | Did the new wording make answers longer and costlier? |
| **Latency p50 and p95** by version | Did it slow things down? |
| **Error and refusal rate** by version | Did it break formats or over-refuse? |
| **Escalation rate** (handed to a human) by version | Is it resolving more or fewer issues? |

An illustrative table of what a canary comparison might show (invented numbers):

| | v13 (production) | v14 (canary, 10% of traffic) |
|---|---|---|
| Traces | 18,200 | 2,010 |
| Eval score (offline, 120 cases) | 0.81 | 0.84 |
| Avg output tokens | 210 | 305 |
| Cost per call | ₹0.62 | ₹0.81 |
| p95 latency | 4.1 s | 5.6 s |
| Thumbs-up rate | 71% | 74% |
| Escalations to a human | 9.8% | 8.9% |

v14 is better on quality and resolution but **costs 31% more** (0.81 ÷ 0.62 = 1.306) and is **slower at the tail**. Is that a win? It depends on the value of a resolved ticket against the extra ₹0.19 per call, and whether the latency is acceptable; the point is that the table lets you have *that* conversation, instead of arguing about whether the new prompt "feels better". You might also ask the author to tighten v14's verbosity and test v15.

A caution on **small samples and confounders**: with 2,010 traces and a 3-point difference in thumbs-up rate, the gap is only borderline-significant (feedback is sparse and noisy); canary users may also differ from the rest; a model or retriever change at the same time muddies the comparison. Change **one thing at a time** and log what else changed.

### The release loop in practice

1. **Observe**: dashboards or sampled reviews show a weakness (the assistant over-apologises; the refund policy is mis-stated)
2. **Hypothesise and edit**: a new version fixes it
3. **Offline eval**: run the dataset; check newly failing cases
4. **Canary** the label; compare by version
5. **Promote or roll back** by moving the label
6. **Add** any interesting failures from the traces to the eval dataset

Notice how all four lessons of this module are used: tracing (to see), cost and latency (to price), evals (to judge), prompt management (to release and attribute).

### Attributing failures correctly

When an answer is wrong, the version on the trace helps you ask the *right* question:

| Question | Where you look |
|---|---|
| Was it the **prompt**? | Did this version fail similar cases offline? Compare with the prior version on the same input |
| The **retrieved context**? | The retrieval span's output |
| The **model** or its settings? | Model name and parameters on the span (tied to the version's config) |
| A **tool** error? | The tool span and its error status |
| The **user input** (ambiguous, adversarial)? | The first span's input |

Without a version on the trace, the first question can't even be asked, and people end up blaming the prompt for retrieval bugs, or the model for prompt mistakes.

### Governance and privacy

- Prompts and traces may contain **personal data** and **proprietary instructions**: apply access control and retention to both
- Put the **prompt name and version** on traces, never the user's raw data in the prompt *name* or *label*
- **Delete or redact** traces on request; keep prompt versions themselves (they contain no user data if variables are kept out of the stored text)
- Keep an **audit trail** of who released what; it doubles as the change log for incident reviews

### Common pitfalls

| Pitfall | Effect |
|---|---|
| Editing a version in place | Metrics by version become meaningless |
| Hard-coding the version number in the app | Releases need deploys; rollbacks are slow |
| No version on traces | Can't attribute quality or cost changes |
| Releasing without an offline eval | Regressions reach users first |
| Changing prompt and model together | You can't tell which caused the change |
| No fallback when the registry is down | The feature breaks with it |
| Using `latest` in production | A new edit goes live instantly, unreviewed |
| Everyone can move `production` | An accident becomes an incident |

### The whole answer, in one minute

> "A prompt determines behaviour, so I manage it like a release artefact: every edit creates a new immutable numbered version with author and notes, templates have named variables treated as their interface, and the app requests a label such as production rather than a number, so releasing is moving a pointer and rollback is moving it back, with no deploy. Releases go through an offline eval against the current version, staging, then a canary on a small share of traffic, with permissions, approvals and an audit log on who can move production; the app caches fetched prompts with a short TTL and keeps a bundled last-known-good fallback so the registry is never a single point of failure. Each trace records the prompt name and version, as attributes or a Langfuse link, so I can compare eval scores, user feedback, cost, tokens, latency and escalations by version, change one thing at a time, attribute failures to prompt, retrieval, model or tool, and feed interesting failures back into the eval dataset to close the loop."

### Reading the diagram

Four boxes: `author`, `prompt registry`, `app` and `traces by version`. **The last box closes the circle: the traces say which version each answer came from, so what happens in production flows back to the author as numbers per version, and the next edit is informed by them.** Say what the canary table showed about v14 compared with v13, and what you would do next.

### What an interviewer will push on

*"How do you know a new prompt version is better?"* "I compare it with the current version offline on a fixed eval set, looking at newly failing cases, cost and latency, then canary it on a share of traffic while comparing online metrics per version, thumbs-up rate, escalations, tokens and p95, which only works because every trace records the prompt name and version."

*"Why not change the prompt and the model in the same release?"* "Then any change in quality, cost or latency can't be attributed; I change one variable at a time, record the model and settings with the version, and keep the previous version ready for rollback."

> **New words**
> - **Attribution:** tying an outcome to the version that produced it.
> - **`prompt.version` attribute:** the version recorded on a span.
> - **Per-version metrics:** quality, cost and latency grouped by version.
> - **Canary comparison:** new version versus production on live traffic.
> - **Confounder:** another change that muddies a comparison.
> - **Feedback loop:** production results informing the next edit.
> - **Verbosity:** how long an answer is for the same content.
> - **Governance:** permissions, approvals and audit around releases.

### Check yourself

**1. Why must each trace record the prompt name and version?**
So quality, cost and latency can be attributed and compared by version.

**2. In the canary table, by how much did v14 raise the cost per call?**
About 31%, from ₹0.62 to ₹0.81.
