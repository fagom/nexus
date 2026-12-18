## 1
### Start: on your machine

Think of **CCTV in a shop**. Cameras (spans) record what happens, but footage that sits on the camera's own memory card is hard to use. You want a **control room**: one screen where you can pick a camera, scrub to 3:40 pm, filter for "someone at the cash counter", and star the clips that matter. **Langfuse** is that control room for AI applications: a server that receives traces and lets you browse, search, group and score them. It's **open source** and **self-hostable**, which means you can run the whole thing on your own computer or servers, and your prompts and conversations never leave your hands.

The caption: *"`./nexus observability up` asks you to choose your own login, then serves the UI on port 3100."* The picture shows one box: `app`.

### Why run your own?

| Option | What you get | What it costs you |
|---|---|---|
| **Hosted** (a vendor's cloud) | No servers to run, quick start | Your prompts and replies live on someone else's infrastructure; vendor pricing and retention rules |
| **Self-hosted** (this lesson) | Data stays on your machine; no per-trace fee; same UI | **You** run the databases, upgrades, backups and access control |

For learning, and for companies with strict data rules, self-hosting is attractive. For a small team with no sensitive data, hosted is less work. Many teams start hosted and move in-house later; because the protocol is standard (OTLP), the move is a configuration change.

### Starting it with Nexus

Nexus ships a small helper that sets Langfuse up for you (it is optional; Nexus works without it):

```
./nexus observability up       # first run: choose a login; start the containers
./nexus observability status   # see them
./nexus observability logs     # recent log lines if something is wrong
./nexus observability down     # stop them (your traces are kept)
```

What `up` does, in order:

1. **First run only: it asks you to choose your own email and password** for the Langfuse web UI (at least 8 characters). They are stored **only on this machine**, in a local settings file that is not committed to the repository. Nexus never sets a default password, and nobody else's account is involved
2. It **generates random secrets** for the databases and for the project's API keys (a public key `pk-lf-...` and a secret key `sk-lf-...`), so no two installations share credentials
3. It **starts about six containers** with Docker: the Langfuse web app and worker, plus the databases and queue they need (PostgreSQL, ClickHouse, Redis, and S3-compatible storage). **The first run downloads several gigabytes** of images, and while running it uses a few gigabytes of memory, so keep it off when you don't need it
4. It writes the host and keys into the Nexus API's settings so the API knows where to send traces
5. It **waits up to three minutes** for the health check to pass, then prints the address

Then open **http://127.0.0.1:3100** (port 3100 on your own machine; it is bound to `127.0.0.1`, so other computers on your network cannot reach it) and sign in with the login you chose. Restart Nexus once so the API picks up the new settings: `./nexus restart`.

Because it's Docker, you need Docker installed and running. `./nexus observability down` stops the containers but **keeps the traces** (they live in Docker volumes), so tomorrow's `up` picks up where you left off.

### Why so many containers?

Langfuse stores a lot of small events and has to query them quickly:

| Component | Role |
|---|---|
| **Web** | The UI and the ingestion API (the address you open) |
| **Worker** | Processes incoming events in the background |
| **PostgreSQL** | Users, projects, prompts, settings: transactional data |
| **ClickHouse** | The trace and span data: a columnar database built for fast analytics over millions of rows |
| **Redis** | A queue and cache between web and worker |
| **S3-compatible storage (MinIO)** | Raw event payloads and exports |

This is the same shape as many analytics systems: a transactional database for configuration, an analytical database for events, a queue to absorb bursts. It also explains the memory footprint and why you wouldn't casually run it on a tiny server.

### Keys and projects

A Langfuse **project** is the unit of separation: its own traces, prompts, datasets and keys. Your application authenticates with a **key pair**:

| Key | Prefix | Use |
|---|---|---|
| Public key | `pk-lf-` | Identifies the project (not secret on its own) |
| Secret key | `sk-lf-` | **Secret**: lets you write to and read from the project |

In OpenTelemetry mode, the application sends them as HTTP Basic authentication: the header value is `Basic base64(public:secret)`. Rules that apply to any credential: keep them out of source code and out of repositories (Nexus stores them in untracked settings files), give production and development **separate projects and keys**, rotate them if exposed, and never put them in a lab, a prompt or a screenshot.

### Making it optional

A good integration degrades gracefully. In Nexus, tracing is **off unless the host and both keys are set**; with no Langfuse running, the API simply doesn't forward anything and every lab runs identically. That's the right pattern for your own applications: observability should be **a switch**, never a dependency, because the monitoring system being down must not take your product down.

### What "up" doesn't do

Be clear about its limits: it runs on **your machine**, is meant for learning and development, and isn't a hardened production deployment. A production setup would add TLS, a real domain, backups of PostgreSQL and ClickHouse, resource sizing, upgrade procedures, access control through single sign-on, and monitoring of the monitor.

### Reading the diagram

One box: `app`. **Everything starts at the application, which already knows how to produce spans (previous lesson); Langfuse is the destination you stand up beside it, and the only thing the app needs to know is where it lives and the key pair that proves it may write there.** Say which part of the setup asks you for a password, and what is kept when you run `down`.

### What an interviewer will push on

*"Why self-host an observability backend?"* "To keep prompts, replies and user identifiers on infrastructure I control for privacy and compliance, avoid per-trace pricing, and keep the same standard protocol so I can switch later; the cost is that I operate the databases, upgrades, backups and access control myself."

*"How should the application treat the tracing backend?"* "As optional: configuration-driven, off when not configured, exporting in the background with failures logged and swallowed, so an outage of the observability system never affects users."

> **New words**
> - **Langfuse:** an open-source platform for AI traces, prompts, datasets and scores.
> - **Self-hosted:** run on your own machines.
> - **Project:** Langfuse's unit of separation and key scope.
> - **Public / secret key:** the pair that authenticates your app to a project.
> - **ClickHouse:** a columnar database for fast analytics on events.
> - **Docker volume:** storage that survives container restarts.
> - **Health check:** a request that tells you the service is ready.
> - **Graceful degradation:** working normally when a helper is missing.

### Check yourself

**1. Who chooses the Langfuse login, and where is it stored?**
You do, on the first `up`; it is stored only on your machine in an untracked settings file.

**2. What happens to your traces when you run `./nexus observability down`?**
They are kept; only the containers stop.

## 2
### Send: over OpenTelemetry

The caption: *"Nexus forwards lab spans and its own model calls."* The picture adds `OTLP` and `Langfuse`: `app → OTLP → Langfuse`.

### The wire between the app and Langfuse

The previous lesson said spans leave the application through an **exporter**. For Langfuse, the exporter speaks **OTLP over HTTP**: it POSTs batches of spans, encoded in OpenTelemetry's standard binary format (protocol buffers), to an endpoint on the Langfuse server:

```
POST  http://localhost:3100/api/public/otel/v1/traces
Authorization: Basic base64(public_key:secret_key)
Content-Type:  application/x-protobuf
```

That is all "sending traces" means: an authenticated HTTP request carrying spans. It's useful to know because it explains the failure modes: wrong host or port → connection refused; wrong keys → 401; a short script that exits before the batch is sent → spans never arrive.

Because the protocol is the open standard, **the app isn't tied to Langfuse**. The Nexus tracing module says so in its own first lines: nothing in it is Langfuse-specific beyond the endpoint, so another OTLP backend (Jaeger, Grafana Tempo, Honeycomb, a vendor's APM) would also work. What Langfuse adds is **AI-aware features** built on OpenInference attributes: it understands prompts, completions, token counts and cost, renders conversations nicely, and supports sessions, scores and datasets.

### The two sources of traces in Nexus

| Source | What is traced | How it gets there |
|---|---|---|
| **The Nexus API's own model calls** (the AI interviewer, answer graders, live-model labs) | Every LangChain or LangGraph call the API makes, named by job (the API's `config(...)` helper labels each) | The API turns on LangChain instrumentation at startup, with a **batch processor** and an OTLP exporter to Langfuse |
| **Lab runs** (your code in the sandbox) | The spans your lab produced (`tracing = nexus_lab.tracing()`, agents, your own `with` spans) | The sandbox encodes finished spans, **hands them back to the API**, and the API **forwards them in the background** |

The second path is worth understanding because the sandbox has no network. The flow:

```
sandbox: lab code runs → spans collected in memory → encoded as OTLP bytes → printed on the output channel
API:     receives the bytes → adds labels (user, lab) → POSTs them to Langfuse in a background thread
```

and the forwarding code is deliberately defensive: it runs in a small thread pool so the learner never waits for it, and any failure (Langfuse down, wrong key) is logged as a warning and swallowed, because **tracing must never break a lab**. If Langfuse isn't configured, the forwarding function returns immediately.

### The labels the API adds

When forwarding lab spans, the API attaches three attributes to every span, using Langfuse's own attribute names:

| Attribute | Value | Becomes |
|---|---|---|
| `langfuse.user.id` | The learner's id | The trace's **user** |
| `langfuse.session.id` | The lab's id | The trace's **session** (all runs of one lab group together) |
| `langfuse.trace.name` | `lab <lab id>` | The trace's name in the list |

Langfuse reads the `langfuse.*` attributes to organise traces. Your own application can set the same attributes on spans to get the same grouping, and the lab's task practises exactly this idea with a standard attribute, `session.id`:

```python
def ask(model, question, session):
    with tracing.tracer.start_as_current_span("turn") as span:
        span.set_attribute("session.id", session)
        return model.invoke(question).content
```

Langfuse understands `session.id`, `user.id` and `langfuse.trace.name`, among others, set as span attributes. One root span per conversation turn, tagged with the conversation's session id, means that a five-turn chat becomes **one session containing five traces**, which you can read like a transcript with every hidden model call and tool call behind each turn.

### Configuration, all in one place

The Nexus API turns tracing on only when three settings are present (the helper script writes them for you):

| Setting | Meaning |
|---|---|
| `NEXUS_LANGFUSE_HOST` | Where Langfuse lives, e.g. `http://localhost:3100` |
| `NEXUS_LANGFUSE_PUBLIC_KEY` | The project's public key |
| `NEXUS_LANGFUSE_SECRET_KEY` | The project's secret key (treated as a secret) |

If **any** is missing, tracing stays off. The same pattern suits your own code: read the endpoint and keys from the environment, build the auth header once, create the exporter only if everything is present.

```python
import base64, os

def langfuse_target():
    host, pub, sec = (os.environ.get(k) for k in ("LANGFUSE_HOST", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY"))
    if not (host and pub and sec):
        return None                                   # tracing off
    token = base64.b64encode(f"{pub}:{sec}".encode()).decode()
    return host.rstrip("/") + "/api/public/otel/v1/traces", {"Authorization": f"Basic {token}"}
```

### Seeing your first trace

1. `./nexus observability up`, sign in, then `./nexus restart`
2. Run any lab that calls a model (for example the Langfuse lab, or any LangChain lab in the Python track)
3. In the UI, open **Tracing**: a new trace appears within a few seconds, named after the lab

Spans are **batched**, so there is a short delay (seconds) between the run and the trace showing up: that's normal. If nothing appears, check in order: is Langfuse healthy (`./nexus observability status`)? Did you restart Nexus after `up`? Do the settings exist? Does `./nexus observability logs` show ingestion errors? The labs themselves work without it, as the lab file says.

### Sending from your own applications

For your own Python app, three common routes:

| Route | When |
|---|---|
| **OpenTelemetry + OpenInference** (what Nexus does) | You want standard, vendor-neutral tracing for LangChain, LangGraph and other frameworks |
| **The Langfuse SDK** (with its LangChain callback handler or `@observe` decorator) | You want Langfuse-specific features such as prompt links and scores in the same SDK. Its interface changes between major versions, so follow the documentation for the version you install |
| **Any OTLP exporter** with the Langfuse endpoint | Non-Python services, or frameworks with OTel support |

### Reading the diagram

Three boxes: `app`, `OTLP` and `Langfuse`. **The middle box is the standard protocol: the app doesn't call Langfuse's special API, it speaks OpenTelemetry, so the arrow into the right-hand box could point at a different backend with only an endpoint and key change.** Say what two sources of spans Nexus sends and why lab spans go through the API.

### What an interviewer will push on

*"How do traces get from your app into Langfuse?"* "Over OpenTelemetry's OTLP protocol: a batch span processor and OTLP HTTP exporter POST protobuf-encoded spans to Langfuse's OTel endpoint with Basic authentication built from the project's public and secret keys; configured by environment variables, off when absent, and failures logged but never raised."

*"Why use OTel instead of a vendor SDK?"* "It's vendor-neutral and works across frameworks and languages, so I can change or add backends by configuration and share one instrumentation; a vendor SDK can add convenience features but ties code to one product and changes between versions."

> **New words**
> - **OTLP:** the OpenTelemetry Protocol for sending spans.
> - **Endpoint:** the URL that receives the spans.
> - **Basic authentication:** `Basic base64(user:password)` header.
> - **Protobuf:** a compact binary encoding.
> - **`langfuse.user.id` / `session.id` / `trace.name`:** attributes Langfuse groups by.
> - **Forwarding:** passing spans on from the API to the backend.
> - **Thread pool:** workers doing background jobs.
> - **Vendor-neutral:** not tied to one provider.

### Check yourself

**1. Why do lab spans pass through the API instead of going straight from the sandbox?**
The sandbox has no network, so spans come out on the output channel and the API forwards them.

**2. What happens if one of the three Langfuse settings is missing?**
Tracing stays off and nothing is sent.

## 3
### Explore: traces, sessions, scores

The caption: *"Filter by user, session or latency, and score answers."* The picture's last box: `web UI`.

### What you can do in the UI

Once spans arrive, the Langfuse web interface turns the raw data into views for different questions. (The interface evolves between versions, so treat the names below as the stable ideas rather than exact menu labels.)

| View | What it shows | Use it to |
|---|---|---|
| **Traces** | One row per request: name, user, session, latency, cost, tokens, time | Find a specific request or sort by slowest or most expensive |
| **Trace detail** | The span tree with a timeline and the input and output of each span | Read exactly what the model saw and said, step by step |
| **Sessions** | Traces grouped by `session.id`, shown as a conversation | Follow one chat from the first message to the last |
| **Users** | Activity and cost per `user.id` | Find heavy users; investigate "this customer says it failed" |
| **Generations** (model calls) | Every `LLM` span with model, tokens, cost, latency | Compare models; find prompts that cost too much |
| **Scores** | Numbers or labels attached to traces (quality, feedback) | Track quality over time; filter for poor answers |
| **Datasets** | Saved test cases built from traces or by hand | Run evaluations (the next lessons) |
| **Prompts** | Versioned prompt templates | Manage releases (the prompt-management lesson) |
| **Dashboards** | Charts: latency percentiles, cost, volume by model or user | Spot trends and regressions |

### A debugging walkthrough

A user reports: "The assistant told me the refund window is 30 days; our policy says 7." With traces, you work like this:

1. **Find the trace**: filter by user id and time, or search for the text of the question
2. **Open it**: see the tree: `LangGraph → retrieve → model → ...`
3. **Inspect `retrieve`**: its output lists the chunks the model was given. Suppose the 7-day chunk is missing and a 2022 FAQ saying 30 days was returned instead: the bug is in **retrieval or the index**, not the model
4. **Inspect the `LLM` span's input**: confirm the prompt contained the old chunk
5. **Fix and verify**: re-index, then replay the same question; the new trace shows the right chunk
6. **Add it to a dataset** so that this failure becomes a permanent test (the evals lessons)

Without traces, the same investigation is guesswork: re-asking the model and hoping to reproduce a random failure.

### Filtering and finding the interesting runs

The power of a backend is **selection**. Typical filters:

- **User or session**: "everything for session `lab-session-1`"
- **Latency greater than X**: the slow 5%
- **Cost greater than Y**: the expensive runs
- **Status = error**: failed requests
- **Tags and metadata**: `prod`, `release=2026-12`, a prompt version
- **Text in input or output**: find all conversations mentioning "refund"
- **Score below a threshold**: poorly-rated answers

This is why **attributes at write time** matter: a trace with no `user.id`, `session.id` or release tag can be viewed but not sliced. Decide your standard attributes early (user, session, release, environment, prompt version) and set them everywhere.

### Sessions: a conversation as a unit

A session groups traces that belong together, typically a multi-turn chat. In the lab, each turn is a root span `turn` carrying `session.id`. In the UI the session shows turns in order, with the cumulative cost and duration; you can tell **which turn went wrong** and what context the model carried by then. For agents that run for many steps, a session can also group the separate runs of one job.

### Scores: attaching judgement to traces

A **score** is a named value attached to a trace (or a span): `helpfulness = 4`, `thumbs = 0`, `faithful = true`, `category = "billing"`. Scores come from several sources:

| Source | Example |
|---|---|
| **User feedback** | Thumbs up or down in your UI, sent with the trace id |
| **Automated checks** | Code that verifies a format, a citation, a length limit |
| **LLM-as-judge** | A model grades the answer against a rubric (the evals lessons) |
| **Human annotation** | A reviewer scores a sample in the UI |

Once scored, you can ask real quality questions: "average faithfulness this week versus last week", "all traces with thumbs-down and cost above ₹2", "which prompt version scored best". Scores turn traces from a *debugging log* into a *quality measurement system*.

### Metrics worth watching (and their cautions)

| Metric | Shows | Caution |
|---|---|---|
| **p50 and p95 latency** | Typical and tail response time | Averages hide the tail (the cost-and-latency lesson) |
| **Cost per trace or per user** | Spend, and who or what drives it | Depends on correct price tables |
| **Tokens in and out** | Prompt size growth, verbosity | Compare like with like (same task) |
| **Error rate** | Reliability | Includes tool errors the model recovered from |
| **Score distributions** | Quality | Needs enough samples; the judge's own bias matters |
| **Volume by model or release** | Traffic mix; effect of a rollout | Tag releases consistently |

**A dashboard is not monitoring.** Charts only help if someone looks. Real monitoring adds **alerts** (error rate above X for 5 minutes; p95 latency above 8 s; daily cost above budget) that notify a person. Langfuse gives you the data; you still decide the thresholds and the routing.

### Privacy and safety when exploring

- Traces show **actual user text**: restrict who can open the UI, and record that access if rules require
- **Mask** emails, card numbers and keys before export (the depth page's `mask` function replaces them with `[email]`, `[number]`, `[key]`): in our test, `"mail ada@example.com card 4111 1111 1111 1111 key sk-abcdef123456"` became `"mail [email] card [number] key [key]"`. **Patterns catch only common shapes**: a name such as "Priya Nair" passes through untouched, as does a secret written in free text. So also avoid sending fields you don't need, and consider metadata-only capture for sensitive products
- **Retention**: delete old traces on a schedule; support deletion of one user's data on request
- **Don't screenshot or share** trace pages carelessly; they contain real conversations
- **Local Langfuse is a development tool**: treat anything real with production-grade controls

### How tracing fails you

| Failure | Result | Remedy |
|---|---|---|
| Keys committed to the repository | Anyone can write to or read your project | Secret store; rotate |
| Self-hosted instance with no backups or access control | Lost history, or exposed conversations | Backups, SSO, network rules |
| Short script exits before the batch is sent | Last spans missing | `force_flush()` / `shutdown()` before exit |
| No standard attributes | Can't filter by user, release or session | Define and enforce a small attribute set |
| Tracing everything forever | Cost and privacy exposure | Sampling and retention |
| Sampling drops the rare failure | You never see the bad run | Always keep errors and low-score traces |
| Dashboard with nobody watching | Incidents found by users | Alerts routed to a person |
| Application breaks when the backend is down | Observability outage becomes a product outage | Optional, background, failure-tolerant export |

### The whole answer, in one minute

> "Langfuse is an open-source, self-hostable platform for AI traces, sessions, scores, datasets and prompts. In Nexus, `./nexus observability up` asks me for my own login the first time, generates random secrets and project keys, starts about six containers, and serves the UI on port 3100; the API only forwards traces when the host and both keys are configured. The API instruments its own LangChain and LangGraph calls and forwards lab spans from the sandbox in a background thread, labelled with user, session and trace name, over OTLP with Basic auth to Langfuse's OpenTelemetry endpoint, so the integration is vendor-neutral and failure-tolerant. In the UI I find a request by user, session, latency, cost or error, open the span tree to see what each step received and returned, group multi-turn chats into sessions, and attach scores from feedback, code checks, judges or reviewers. I set standard attributes everywhere, mask sensitive data, restrict access, set retention, keep errors when sampling, and add alerts, because a dashboard alone isn't monitoring."

### Reading the diagram

Four boxes: `app`, `OTLP`, `Langfuse` and `web UI`. **The web UI is the only box a human looks at: it is a window on what the earlier boxes stored, and what you can ask it depends entirely on the attributes the app attached on the way in.** Say how you would find one user's slow request, and why a name like "Priya Nair" survives the masking function.

### What an interviewer will push on

*"How would you use traces to debug a wrong answer in a RAG application?"* "Find the trace by user, session or text, open the span tree, inspect the retrieval span's output to see whether the right document was fetched, then the model span's input to see exactly what the model was given; that separates retrieval or index bugs from prompt or model bugs, and I then add the case to a dataset so it becomes a regression test."

*"What are scores for?"* "They attach quality judgements, from user feedback, code checks, LLM judges or human review, to traces, so I can track quality over time, compare prompt versions or models, and filter for poor answers; without them, traces explain individual runs but don't measure quality."

> **New words**
> - **Trace list / detail:** one row per request / the span tree view.
> - **Session:** traces grouped as one conversation.
> - **Score:** a named value attached to a trace.
> - **Generation:** a model-call span in Langfuse.
> - **Dataset:** saved test cases.
> - **Masking:** replacing sensitive text before export.
> - **Sampling:** keeping only a fraction of traces.
> - **Alert:** an automatic notification when a threshold is crossed.

### Check yourself

**1. Which span output would you inspect first when an answer cites an outdated policy?**
The retrieval span's output, to see which chunks the model was given.

**2. Why isn't a dashboard the same as monitoring?**
Monitoring needs alerts that notify a person; a dashboard only helps when someone looks.
