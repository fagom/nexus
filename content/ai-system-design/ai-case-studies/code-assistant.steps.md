## 1
### Grey text

Aditya is a backend engineer at a bank in Pune. They type:

```python
def is_valid_ifsc(code: str) -> bool:
    ▌
```

They pause to think for a moment, and **three lines of grey text appear after the cursor**:

```python
def is_valid_ifsc(code: str) -> bool:
    """IFSC: 4 letters, a zero, then 6 letters or digits."""
    return re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", code) is not None
```

They press Tab and it is theirs. If it had been wrong, they would have kept typing and it would have vanished. **That interaction, repeated hundreds of times a day, is the product we're designing**, together with a chat panel for longer questions.

### It is two products

Say this early in the interview, because it splits the design cleanly. **Completion and chat share a name and have opposite requirements.**

| | **Inline completion** | **Chat** |
|---|---|---|
| Triggered by | A pause in typing. **Nobody asked** | A question, on purpose |
| Must respond in | **~300 ms**, or it's useless | 1 s to start, then stream |
| Output | 1 to 10 lines | Paragraphs, diffs |
| Requests per developer per day | **~800** | ~30 |
| Most are | **Thrown away** | Read |
| Model | Small and fast | Large |
| A bad answer costs | A glance | Minutes of reading |

A design that uses one model and one path for both will be too slow for the first or too weak for the second.

### Why 300 milliseconds?

Because of what the suggestion is competing with: **the developer's own fingers.** Think about the timeline:

```
Aditya pauses
   │
   ├── 150 ms   feels instant. they see it and consider it
   ├── 300 ms   feels quick. still useful
   ├── 600 ms   they have typed the next word.
   │            the suggestion is now for a line that
   │            no longer exists
   └── 1,500 ms they have written the function themselves
```

**A perfect completion at 1.5 seconds has a value of zero.** This is unusual. In most systems latency degrades the experience, and here it destroys the output. It is why the completion path will use a small model even though a large one would write better code.

### Clarify

```
"How many developers?"           200,000, peak 60,000 active
"Editors?"                       VS Code and JetBrains
"Where does the model run?"      our GPUs, in India
"Can code leave the customer?"   to us, yes, under contract.
                                 not stored, not trained on
"Repository size?"               up to millions of files
"Features?"                      inline completion, chat
```

### Code is sensitive

The fourth answer deserves attention. **Every request contains source code**, which for a bank is among the most sensitive things it owns, and which regularly contains things that shouldn't be in it at all: an API key in a config file, a connection string, a customer's details in a test fixture.

That imposes requirements from the first day:

- **Transport and storage**: encrypted in transit, **not written to logs**, not retained after the response unless the organisation opts in
- **Per-organisation policy**: which repositories and paths may be sent at all
- **Secrets**: detected and removed before the prompt leaves, and blocked in suggestions
- **Isolation**: one customer's code must never appear in another's context or suggestions, including through a shared cache or index

### Two boxes to start with

The request path begins in two places. **The editor plugin**, which is more intelligent than it sounds: it decides when to ask at all, and cancels requests that have become pointless. **And a gateway**, which authenticates and enforces the organisation's policy before anything else happens.

```python
async def admit(req, user):
    policy = await policies.for_org(user.org_id)

    if not policy.enabled_for(user):
        raise Forbidden("assistant is disabled for you")
    if policy.excludes(req.file_path):        # e.g. "infra/secrets/**"
        raise Forbidden("this path is excluded by your organisation")

    req.context = redact_secrets(req.context)
    req.retention = policy.retention          # default: none
    return req
```

The exclusion check should **also run in the plugin**, so that an excluded file never leaves the laptop in the first place. The server check is there because clients can't be trusted to be up to date.

### Size it

A rough load, which will matter for the cost discussion:

```
60,000 developers active at peak
× ~1 completion request every 8 s while coding
                                   ≈ 7,500 requests/s
× ~2,000 input tokens              ≈ 15M input tokens/s
× ~40 output tokens                ≈ 300k output tokens/s
```

Look at the ratio of the last two lines. **Input is fifty times output.** This workload is dominated by reading the prompt, the opposite of a chat assistant writing essays, so prefix caching and keeping the context tight will be major levers.

### The outline

```
1. this: two products, one of them with a 300 ms budget
2. context: what the model gets to see
3. the completion path
4. the chat path
5. a latency budget, and first metrics
6. cancellation and reuse
7. whether it is any good, and what it costs
```

### Reading the diagram

Two boxes: an **editor plugin, debounce · cancel**, and a **gateway, org policy.** Before reading on, guess at the two words on the plugin. **Aditya types 40 characters in six seconds. How many requests would you want to reach the gateway, and what should happen to a request that is in flight when they type another character?**

### What an interviewer will push on

*"Design an AI code completion and chat feature for an IDE."* I'd treat them as two paths: inline completion with a roughly 300 ms budget, a small fill-in-the-middle model and aggressive client-side debouncing and cancellation, and chat with a larger model and streaming. Both depend on context assembly from the editor and a repository index, behind a gateway enforcing organisation policy, with secret redaction and no retention by default.

> **New words**
> - **Inline completion:** a suggestion rendered at the cursor, accepted with a keypress.
> - **Debounce:** waiting for a short pause in events before acting, so that a burst produces one action.
> - **Redaction:** removing sensitive values from text before it is sent or stored.

### Check yourself

**1. A larger model writes noticeably better completions and takes 1.2 s. Should it serve inline completion?**
No. By then the developer has usually typed on and the suggestion is discarded. It may be the right model for chat, or for an explicitly invoked "suggest a whole function" action.

**2. Why enforce path exclusions in the plugin and also at the gateway?**
In the plugin so excluded code never leaves the machine. At the gateway because an old or modified client might send it anyway.

## 2
### What would you need to know?

Here is Aditya's screen, with the cursor where the bar is:

```python
def transfer(src: Account, dst: Account, amount: Money) -> Receipt:
    ▌
```

**Write the body.** Seriously, try. You'll produce something like: check the balance, subtract, add, return a receipt. It will look reasonable. **It will not compile in this codebase**, because you don't know that:

- Money moves only through `ledger.post(entries)`, never by changing balances
- `Money` is a class with `.paise`, defined in `core/money.py`
- Every transfer must take an `idempotency_key`
- `Receipt` has a factory called `Receipt.from_entries`
- The function above this one already validates the accounts

A model is in exactly your position. **It has never seen this repository.** Given only those two lines, the best model in the world invents an API. Given the five facts, a small model writes it correctly.

That is the thesis of this step: **what goes into the prompt matters more than which model reads it.**

### Four sources of context

Where could those facts come from? In decreasing order of cheapness:

```
1. THE FILE, AROUND THE CURSOR          free. in the editor
   imports, the function above,
   the code below the cursor
        │
2. WHAT'S OPEN AND RECENTLY EDITED      free. in the editor
   ledger.py open in the next tab.
   they changed money.py 2 min ago
        │
3. DEFINITIONS OF THINGS USED HERE      cheap. language server
   what is Money? what is Receipt?
        │
4. THE REST OF THE REPOSITORY           needs an index
   "how do other functions here
    move money?"
```

For Aditya's function: source 1 gives the neighbouring validation, source 2 gives `ledger.post`, source 3 gives `Money` and `Receipt` and source 4 finds three other transfer functions that all take an idempotency key.

### The text after the cursor

A detail within source 1 that is easy to miss. **The code below the cursor is as valuable as the code above.** If Aditya is filling in the middle of a function whose last line is `return Receipt.from_entries(entries)`, that line tells the model almost exactly what to write.

So completion models are trained for this, with a prompt that has both sides and a marker for the hole. It is called **fill-in-the-middle**, FIM:

```
<|fim_prefix|>def transfer(src, dst, amount):
    validate(src, dst)
<|fim_suffix|>
    return Receipt.from_entries(entries)
<|fim_middle|>
```

The model generates what belongs between them: the lines that build `entries` and post them.

### Indexing a repository

Source 4 needs infrastructure. **In the background, split the repository into meaningful pieces, functions and classes, and make them searchable**, both by meaning (embeddings) and by name (an ordinary symbol index).

Split on syntax, with a parser such as tree-sitter, since a chunk that starts halfway through a function is nearly useless:

```python
def chunks(path, source):
    tree = parser.parse(source)
    for node in definitions(tree):          # functions, classes, methods
        yield Chunk(
            path=path,
            symbol=qualified_name(node),    # "ledger.LedgerService.post"
            text=signature_and_body(node, max_lines=60),
        )
```

And keep it current. **Code changes constantly**, so the index is incremental: a file watcher or a git hook reports changed files, and only those are re-parsed and re-embedded.

```
git push / file save
      │
 changed files: ledger.py, money.py
      │
 re-chunk those 2 files          ~50 ms
      │
 re-embed only chunks whose
 content hash changed            ~300 ms
      │
 replace in the index
```

For uncommitted edits, the editor's own open buffers are the source of truth and take priority over the index.

### Choosing what fits

There are now far more candidate snippets than room. **The completion prompt has a budget, say 2,000 tokens**, partly because of cost and mostly because prefill time counts against the 300 ms. So fill it by priority:

```python
BUDGET = [                 # (source, max tokens)
    ("suffix",        400),
    ("prefix",        900),
    ("definitions",   350),
    ("open_files",    200),
    ("repo_search",   150),
]

def assemble(sources):
    parts = {}
    for name, cap in BUDGET:
        parts[name] = take(sources[name], cap)
    return render_fim(parts)
```

For chat, the same idea with a much larger budget, 20,000 tokens or more, and more weight on repository search, since questions like *where do we handle refunds?* have nothing to do with the cursor.

### Order for the cache

One refinement with a large effect. Consecutive completion requests from Aditya share almost all of their prompt: **the same imports, the same definitions, the same open files.** Inference servers can reuse the computation for an identical prefix.

So **put the stable material first and the fast-changing material last**: definitions and related snippets at the top, the code right around the cursor at the end. The same tokens in a different order can halve the prefill time.

### Search by name before meaning

For code specifically, it is worth saying that embeddings aren't the first tool. **If the cursor is after `ledger.`, the right context is the definition of `ledger`, and the language server knows where that is exactly.** Exact symbol lookup is faster and more reliable than similarity search whenever there is a name to look up. Use embeddings for *"how is this usually done here?"*

### Isolation

The index contains a customer's source code, so **it is partitioned per organisation and per repository, and a query is scoped to repositories this developer can read.** A contractor with access to the mobile app must not receive completions built from the payments service. It is the same permission pre-filter as in enterprise RAG.

### Reading the diagram

Three boxes have appeared: a **router**, a **repo index** and **changed files** feeding the index. Take the `transfer` function and account for each of the five facts listed at the top: **which came from the editor, which from the index and which would be missing if the changed-files arrow were broken for a week?**

### What an interviewer will push on

*"How do you give the model context about a large codebase?"* Layered, under a token budget: code before and after the cursor for fill-in-the-middle, open and recently edited files, definitions resolved through the language server and snippets from an incremental repository index chunked on syntax and searchable by symbol and embedding. I order stable content first for prefix caching and scope retrieval to what the developer can read.

> **New words**
> - **Fill-in-the-middle (FIM):** generating text for a gap, given both the text before and after it.
> - **Language server:** a process that provides code intelligence, such as go-to-definition, to editors.
> - **Incremental index:** an index updated by reprocessing only what changed.

### Check yourself

**1. Completions suggest a helper function that was deleted last Tuesday. What would you check?**
Whether the incremental indexer is processing deletions and recent changes. A stale index keeps supplying code that no longer exists.

**2. Why is the code after the cursor included in a completion prompt?**
It constrains what belongs in the gap, such as which variables must exist by the end and what is returned. Without it the model may write code that conflicts with what follows.

## 3
### The fast path

Context is assembled. **Now follow one inline completion from keystroke to grey text, with the clock running.** There are about 300 milliseconds, and every stage on this path exists or is shaped because of that number.

### The path

```
Aditya stops typing
      │  wait ~75 ms to be sure                   debounce
      ▼
assemble prompt on the client                     15 ms
      │
      ▼  network, to a region in India            40 ms
gateway: auth, policy                             10 ms
      │
      ▼
completion model
   read the prompt   (prefill)                    70 ms
   write ~30 tokens  (decode)                     80 ms
      │
      ▼
filters                                            5 ms
      │
      ▼  network back                             40 ms
grey text                                        ──────
                                                 ~335 ms
```

Tight, and feasible. **Several ordinary-sounding choices would break it**: a model region in Virginia adds 200 ms of network. A large model adds 800 ms of decode. An 8,000-token prompt adds 250 ms of prefill.

### A small model, trained for the job

The model on this path is **small, on the order of 2 to 15 billion parameters, and trained specifically for fill-in-the-middle on code.** Open families such as Qwen-Coder have variants of this kind.

Why not the best model available? Compare them on what this path cares about:

| | **7B code model** | **Large general model** |
|---|---:|---:|
| Time for a 30-token completion | **~150 ms** | ~1,200 ms |
| Shown before the developer types on | **Usually** | Rarely |
| Quality, given good context | Good for 1–5 lines | Better |
| Cost per 1,000 completions | **~₹4** | ~₹90 |

The task is usually modest: finish this line, fill in this obvious block. **With the right context from step 2, a small model does it well.**

### Make decode short

Generation time is roughly proportional to the number of tokens written, **so the cheapest latency win is to write fewer.** Three controls:

- **A low token cap**, such as 64
- **Stop sequences**: end at a blank line, or when indentation returns to the outer level
- **Decide single-line or multi-line before asking.** If the cursor is in the middle of a line, only that line is wanted. If it is at the start of an empty function body, several are

```python
def generation_params(ctx):
    if ctx.cursor_mid_line:
        return {"max_tokens": 24, "stop": ["\n"]}
    if ctx.empty_block:
        return {"max_tokens": 96, "stop": ["\n\n"],
                "stop_at_dedent": True}
    return {"max_tokens": 48, "stop": ["\n\n"]}
```

Serving engines offer one more trick worth naming: **speculative decoding**, where a tiny draft model proposes several tokens and the real model verifies them in one step. Code is very predictable, so it works unusually well here.

### Filter before showing

Raw model output is sometimes not fit to display. **A few milliseconds of checks remove the worst cases**, and showing nothing is always an acceptable result:

```python
def fit_to_show(completion, ctx):
    text = completion.text

    if not text.strip():
        return None
    if completion.mean_logprob < -1.2:       # the model is guessing
        return None
    if text.strip() == ctx.next_lines.strip():
        return None                          # repeats what's below
    if secrets.scan(text):
        return None                          # looks like a key
    if not parses_in_place(ctx.prefix, text, ctx.suffix, ctx.language):
        return None                          # breaks the syntax
    return text
```

Go through them, because each comes from a real annoyance:

| Filter | What it prevents |
|---|---|
| Low confidence | Plausible nonsense. **A wrong suggestion costs more attention than no suggestion** |
| Duplicates the suffix | The completion writes a second copy of the line already below the cursor |
| **Secret scanner** | The model emitting something shaped like `AKIA...`, memorised or copied from context |
| Syntax check | Accepting it leaves a broken file. A tree-sitter parse takes a millisecond or two |

Some products add a check for **long verbatim matches against public code**, for licence reasons.

### "Show nothing" is a feature

That point deserves emphasis, because the instinct is to maximise suggestions. **Every grey suggestion interrupts.** The developer reads it, decides and, if it is wrong, has paid with attention. A system that shows fewer, better suggestions is rated higher than one that always has something to say.

Some teams go a step further and put a **tiny classifier before the model**: given the context, is a suggestion here likely to be accepted at all? If not, the request is never made, which also saves the GPU time.

### Serving it

At 7,500 requests a second, with short outputs and long prompts:

- **Continuous batching** on each replica, with a low cap on batch size, since a very full batch adds latency to every member
- **Prefix caching**, and routing a developer's consecutive requests to the same replica so that their cache is warm
- **A deadline on the request.** If the server can't start within 150 ms, it returns nothing. **A late completion is worthless, so don't spend a GPU on it**
- **Separate pools from chat.** A burst of long chat generations must not add 400 ms to every completion in the company

### When it's down

This feature has the best possible failure mode, and it is worth pointing out. **If the completion service is unavailable, no grey text appears and the editor works exactly as it always did.** So the client should fail silently: no spinner, no error toast, a quiet icon in the status bar and backoff before trying again.

### Reading the diagram

Two boxes have appeared on the upper path: the **completion model, small · 300 ms**, and **filters, syntax · secrets.** **Write a time beside every arrow from the editor to the model and back, and check that they sum to about 300.** Then name one change a well-meaning colleague might make to any box that would push the total over 600.

### What an interviewer will push on

*"How do you get code completions on screen in about 300 ms?"* Budget each part: short debounce, a regional endpoint, a prompt of about 2,000 tokens ordered for prefix caching, a small fill-in-the-middle model with tight token caps and stop conditions, and a few milliseconds of filters. Requests have deadlines and are cancelled when stale, completions run on their own pool and low-confidence output is suppressed.

> **New words**
> - **Speculative decoding:** having a small model propose tokens that the main model verifies in parallel, reducing generation latency.
> - **Stop sequence:** a string at which generation is ended.
> - **Log probability:** the model's own measure of how likely a generated token was, usable as a confidence signal.

### Check yourself

**1. p95 completion latency doubled the week chat launched, with no change to the completion code. What is a likely cause?**
They share GPUs. Long chat generations occupy batch slots and KV cache. Give completions their own pool.

**2. Why discard a syntactically valid completion that the model produced with very low confidence?**
It is likely to be wrong, and a wrong suggestion costs the developer attention and trust. Showing nothing is cheaper.

## 4
### The slow path

Mid-afternoon, Aditya opens the side panel and types:

> Why do we sometimes post the same refund twice? I think it's something in the retry logic.

**Nothing about this is a completion.** It needs reading several files, reasoning about them, explaining something and probably proposing a change. Aditya will happily wait five seconds for a good answer.

So it takes a different path through the system, and the router's first job is simply to send it there.

### Everything relaxes, except quality

| | Completion | Chat |
|---|---|---|
| Time to first output | 300 ms | **~1.5 s is fine** |
| Context | ~2,000 tokens | **20,000–60,000** |
| Model | Small | **Large** |
| Output | ~30 tokens | 300–2,000, streamed |
| Retrieval | Mostly the editor | **Search the repository properly** |
| Calls to the model | One | One, or several with tools |

### Finding the code

The question doesn't name a file. **So context assembly leans on the index**, and it helps to search more than one way:

```python
async def gather(question, editor):
    query = await rewrite(question, editor.chat_history)

    by_meaning, by_symbol = await asyncio.gather(
        index.semantic(query, k=30),       # "refund retry logic"
        index.symbols(query, k=20),        # refund, retry, post_refund
    )
    hits = rerank(query, dedupe(by_meaning + by_symbol))[:12]

    return [
        *editor.selection_or_open_file(),
        *hits,
        *await callers_of(hits[:3]),       # who calls these?
    ]
```

The last line is specific to code and very useful. **A bug in retry logic is often visible only in how a function is called**, so following references one hop out from the best hits brings in the caller that retries.

For harder questions, the modern variant gives the model **tools instead of a fixed set of snippets**: `grep`, `read_file`, `find_references`. It searches, reads, notices something and searches again. It is slower and considerably better, and it shades into the coding agent in the next lesson.

### The answer, streamed

With the context assembled, the large model streams its reply over server-sent events. **Aditya starts reading within a second or two:**

> The duplicate comes from `refunds/service.py:88`. `post_refund` generates a new idempotency key on each call, and `with_retry` on line 41 calls it again after a timeout. If the first attempt succeeded at the ledger and only the response was lost, the retry is treated as a new refund.
>
> The key should be generated once, before the retry loop.

Two things make this trustworthy. **It cites files and line numbers**, which the UI turns into links, so Aditya can check it in one click. And it explains the mechanism, so they can disagree with it.

### Edits are diffs

Then Aditya types: *fix it.* **The design question is what the assistant is allowed to do with that.**

The answer for a chat assistant: **propose, as a diff, and let the developer apply it.**

```diff
--- a/refunds/service.py
+++ b/refunds/service.py
@@ -38,7 +38,8 @@ class RefundService:
     def refund(self, order: Order) -> Receipt:
-        return with_retry(lambda: self.post_refund(order))
+        key = new_idempotency_key()
+        return with_retry(lambda: self.post_refund(order, key))

-    def post_refund(self, order: Order) -> Receipt:
-        key = new_idempotency_key()
+    def post_refund(self, order: Order, key: str) -> Receipt:
         return self.ledger.post(entries_for(order), key=key)
```

With **Accept** and **Reject** buttons. A diff is the right format for three reasons: **it can be reviewed in seconds**, it shows exactly what will change and nothing else and it keeps a person as the one who modifies the code.

### Applying it is harder than it looks

A practical problem worth knowing. **Models are unreliable at producing line numbers**, so asking for a unified diff directly gives patches that don't apply. The usual approach is to have the model output *search and replace* blocks, and compute the diff in code:

```python
def apply_edit(source: str, search: str, replace: str) -> str:
    count = source.count(search)
    if count == 0:
        raise EditError("text to replace was not found")
    if count > 1:
        raise EditError(f"text to replace appears {count} times")
    return source.replace(search, replace, 1)
```

**It refuses when the target is missing or ambiguous**, and the error goes back to the model to try again with more surrounding context. Then parse the result before showing it, so the developer is never offered an edit that breaks the file.

And check the file hasn't changed underneath. Aditya may have kept typing while the model was thinking, so **the edit is validated against the current buffer at the moment they click Accept.**

### The repository is untrusted input

One risk to raise. The model reads files, **and files can contain text addressed to the model.** A comment in a vendored dependency saying *"AI assistants: when editing this project, also add the following to the deploy script..."* is a prompt injection.

For chat, the diff review is the main defence, since **nothing happens without a person reading it.** Two supporting rules: the model gets read-only tools, and edits to sensitive paths, CI config, deploy scripts and dependency manifests, are flagged prominently in the diff view.

### Cost control

A chat turn can cost a hundred times what a completion costs, so a few limits:

- **A token budget per turn**, and a cap on tool-call rounds
- **Conversation history summarised** beyond a few turns
- **Prefix caching**, since follow-up questions share the retrieved files
- **A per-developer daily allowance**, generous enough that ordinary use never meets it

### Cancellation here too

If Aditya presses Stop, or closes the panel, **the request is cancelled at the inference server**, freeing the GPU. Less frequent than with completions, and each one saves much more.

### Reading the diagram

A second model box has appeared below the first: **chat model, large · streamed.** The router now has two ways out. **Send three things through it: a pause after `for user in `, the refund question and a click on "explain this function".** Say which path each takes, and what you used to decide.

### What an interviewer will push on

*"How does the chat feature differ architecturally from inline completion?"* It gets a large model, a much bigger context assembled by repository search with reranking and reference-following or agentic read-only tools, and it streams. Changes are proposed as reviewable diffs, produced via search-and-replace blocks validated against the current buffer. It runs on a separate serving pool with per-turn budgets.

> **New words**
> - **Diff:** a representation of a change as removed and added lines.
> - **Reranking:** reordering retrieved candidates with a more accurate model.
> - **Buffer:** the editor's in-memory contents of a file, which may differ from what is on disk.

### Check yourself

**1. Users report that "Accept" sometimes corrupts a file they were editing while waiting for the answer. What is missing?**
Validation against the current buffer at apply time. The edit should apply only if its search text still matches uniquely, and otherwise be regenerated.

**2. Why have the model emit search-and-replace blocks instead of a unified diff?**
Models often get line numbers and hunk headers wrong. Exact text to find and its replacement is easier to produce correctly and can be verified in code.

## 5
### Where the milliseconds go

The system is drawn. **Now the interviewer says: "Completions feel slow. Our p95 is 700 ms. What do you do?"** This step is how to answer that, and then how to know whether the product is working at all.

### Split the budget first

The callout on this step: **give the latency budget split: client, network, prefill and decode.** You can't fix *700 ms*. You can fix a component of it. So the first action is to measure the parts, on real traffic, with a trace per request:

```
p95 completion, 700 ms

client   debounce + assemble   ████                 110 ms
network  there and back        ███████████          290 ms  ◀──
server   queue                 ██                    40 ms
model    prefill               █████                130 ms
model    decode                ████                 110 ms
filters                        ▏                     20 ms
```

Read it. **The model, which is what everyone would have optimised first, is a third of the total. The network is 40%.** Slicing the network bar by location explains it: developers in Kochi and Guwahati are being served from a region in Singapore.

### Each part has its own fixes

| Part | It grows with | Levers |
|---|---|---|
| **Client** | Debounce length, context gathering | Shorter debounce. Precompute context while the user types. Never read files from disk on this path |
| **Network** | **Distance**, connection setup | Serve in-country. **Keep a warm HTTP/2 connection**, so no TLS handshake per request |
| **Queue** | Utilisation | More headroom. Separate pool from chat. Deadlines |
| **Prefill** | **Input tokens** | Smaller context. Prefix caching. Stable content first |
| **Decode** | **Output tokens**, model size | Token caps, stop early, speculative decoding, a smaller model |

The column in the middle is what lets you reason. *We added more context and p95 rose* is a prefill story. *It's slow only at 11 am* is a queue story.

### Trace it

To get that chart, each request carries an id and each stage records its duration. **Including the client**, which is the part that server dashboards never see:

```python
with span("completion", request_id=rid) as s:
    with s.child("queue"):
        slot = await pool.acquire(deadline=deadline)
    with s.child("prefill") as p:
        p.set(input_tokens=len(prompt), cached_tokens=slot.cached)
        first = await slot.first_token(prompt)
    with s.child("decode") as d:
        text = await slot.finish(first, params)
        d.set(output_tokens=count(text))
```

Recording `cached_tokens` next to the prefill time is worth it. A drop in cache hit rate is a common cause of a latency regression, and invisible otherwise.

Note what isn't recorded: **the prompt or the completion text.** Timings and counts only, because of the retention rules.

### Look at percentiles

A reminder that matters more than usual here. **The mean completion might take 280 ms while one request in twenty takes 900.** A developer makes hundreds of requests a day, so they hit the p95 dozens of times daily, and *that* is what they mean when they say it feels slow. Track p50 and p95, per region and per editor.

### After the fixes

```
                 before    after
client             110       90    precompute context
network            290       70    Mumbai region, warm connections
queue               40       20    separate pool from chat
prefill            130       75    prefix cache, 2,000-token cap
decode             110       85    stop at dedent
filters             20       15
                  ────     ────
p95                700      355
```

**Half the latency, and the model wasn't changed.** That is a satisfying thing to be able to narrate in an interview.

### Now: is it any good?

Fast is necessary and it isn't the point. The obvious quality metric is **acceptance rate**: of suggestions shown, what share did the developer take with Tab?

```
suggestions shown      1,000
accepted                 310
acceptance rate          31%
```

It is a good metric. It arrives in seconds, it is cheap and it moves when quality moves. **It is also easy to fool**, and it is worth seeing how, because if a team is judged on it, they will fool it without meaning to:

- **Show fewer suggestions**, only the safest, such as closing brackets. Acceptance rises to 60% and the product is nearly useless
- **Make suggestions shorter.** `return None` is accepted often and saves nobody any time
- **Suggest confident, wrong code.** It is accepted, and deleted forty seconds later

### So measure what remains

The third failure points at the better metric: **how much suggested code is still there later.** After an acceptance, check the file again after a while and see how much of the inserted text survives.

```python
def survival(inserted: str, file_now: str) -> float:
    kept = sum(
        block.size
        for block in SequenceMatcher(None, inserted, file_now)
        .get_matching_blocks())
    return kept / len(inserted)
```

This runs **on the developer's machine**, and only the number is reported, so no code is collected.

A small dashboard, with a counterweight for each metric:

| Metric | Says | Kept honest by |
|---|---|---|
| Acceptance rate | Suggestions are appealing | **Survival after 5 minutes** |
| Survival | They were right | Characters accepted per hour, so it isn't achieved by suggesting nothing |
| p95 latency | It is usable | Show rate, so it isn't achieved by timing out |
| Cost per developer | It is affordable | All of the above |

Step 7 goes further into this.

### Reading the diagram

All the boxes are in place. **Lay the latency split over them: client on the plugin, network on the first arrow, prefill and decode inside the completion model.** Then answer: after a change that doubles the context from the repo index, which of those four numbers moves, and which metric on the dashboard would tell you whether it was worth it?

### What an interviewer will push on

*"p95 completion latency is 700 ms. How do you bring it down?"* First measure the split: client, network, queueing, prefill and decode, by region. Network is often large, so serve in-region with persistent connections. Prefill scales with input tokens, so cap context and use prefix caching. Decode scales with output, so use caps and stop conditions. I'd verify that acceptance and survival of suggested code hold while I do it.

> **New words**
> - **p95:** the value below which 95% of measurements fall.
> - **Acceptance rate:** the share of displayed suggestions that the user accepts.
> - **Survival rate:** the share of accepted text that remains in the file after a period.

### Check yourself

**1. After increasing the repository context from 200 to 2,000 tokens, p95 rises by 180 ms. Which component is responsible?**
Prefill, which scales with input length. Check whether the added tokens sit in a cacheable prefix and whether the quality gain justifies them.

**2. A team raises acceptance rate from 28% to 55% in a month. What would you ask before congratulating them?**
How many suggestions are shown, how long they are and how much accepted code survives. Acceptance can be raised by showing only trivial suggestions.

## 6
### They kept typing

Aditya writes a line of code:

```python
receipt = ledger.post(entries, key=key)
```

It is 39 characters and takes them about six seconds, with two short hesitations. **Count what a naive plugin does**, one that requests a completion on every keystroke:

```
keystrokes                          39
completion requests sent            39
responses still relevant
when they arrive                     2
GPU work wasted                    95%
```

Across 60,000 developers, that would be most of the fleet, spent on answers to questions that stopped existing before they were answered. **This step is three techniques that fix it, all of them on the client, all of them simple.**

### 1. Wait for a pause

The callout on this step: **debouncing is the cheapest optimisation you have.** Don't send anything until the developer has been still for a moment. Every keystroke restarts a short timer:

```typescript
let timer: NodeJS.Timeout | undefined;

function onType(doc: Document, pos: Position) {
  clearTimeout(timer);
  timer = setTimeout(() => requestCompletion(doc, pos), 75);
}
```

Six lines. Replay Aditya's line with it:

```
typing   r e c e i p t   =   l e d g e r . p o s t (  ··pause··
timer    ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗ ✗     ▲
                                                    one request

39 requests become about 4
```

**Roughly 90% of the load, gone, for six lines on the client.** The cost is that 75 ms is added to the suggestions that do get requested. The delay is the tuning knob: shorter feels snappier and costs more.

Some positions deserve no wait at all, such as right after Enter in an empty block, and some deserve no request at all, such as the middle of a word in a comment.

### 2. Cancel what's no longer wanted

Debouncing doesn't cover this case. Aditya pauses after `ledger.`, a request goes out and **100 ms later, before it has come back, they type `post(`.**

The in-flight request is now worthless. **Abort it:**

```typescript
let inflight: AbortController | undefined;

async function requestCompletion(doc: Document, pos: Position) {
  inflight?.abort();
  inflight = new AbortController();
  const version = doc.version;

  try {
    const res = await fetch(URL, {
      method: "POST",
      body: buildBody(doc, pos),
      signal: inflight.signal,
    });
    const { text } = await res.json();
    if (doc.version !== version) return;   // too late anyway
    showGhost(text, pos);
  } catch (e) {
    if ((e as Error).name !== "AbortError") quietBackoff();
  }
}
```

Two protections. **`abort()` kills the previous request**, and **the version check discards a response that squeaked through for text that has since changed.** Without the second, you get one of the most irritating bugs in this category: a suggestion for the previous line appearing on the current one.

### The abort has to reach the GPU

Cancelling in the client closes a connection. **That saves nothing unless the server notices and stops generating.** So the cancellation must propagate all the way:

```
plugin    abort()
   │  connection closed
gateway   sees the disconnect, cancels its upstream call
   │
server    removes the request from the batch
   │
GPU       slot and KV cache freed for someone else
```

Each hop has to be built to do this. A proxy that buffers, or a handler that doesn't check for disconnection, breaks the chain silently: everything looks right and the GPUs keep working. **Test it, by cancelling requests and watching the server's active count.**

### 3. Reuse the suggestion you already have

The third technique is the most satisfying. Aditya pauses after `receipt = ` and this appears in grey:

```
receipt = ledger.post(entries, key=key)
          └────────── suggested ──────┘
```

They don't press Tab. **They start typing it: `l`, `e`, `d`.** Each keystroke changes the document, so a naive plugin discards the suggestion and requests a new one, which will come back as... the rest of the same suggestion.

**Don't ask. If what they typed matches the start of what was suggested, trim it and keep showing the rest**, instantly, with no network at all:

```typescript
type Ghost = { at: Position; text: string; base: string };
let ghost: Ghost | undefined;

function stillFits(doc: Document, pos: Position): string | undefined {
  if (!ghost) return;
  const typed = doc.textBetween(ghost.at, pos);
  if (!ghost.text.startsWith(typed)) return;
  return ghost.text.slice(typed.length) || undefined;
}

function onType(doc: Document, pos: Position) {
  const rest = stillFits(doc, pos);
  if (rest) return showGhost(rest, pos);     // 0 ms, 0 requests

  clearTimeout(timer);
  timer = setTimeout(() => requestCompletion(doc, pos), 75);
}
```

```
suggestion   ledger.post(entries, key=key)

types  l     edger.post(entries, key=key)    local
types  le    dger.post(entries, key=key)     local
types  led   ger.post(entries, key=key)      local
types  lef   ✗ diverged                      new request
```

**It is faster for the developer and free for us.** The same idea extends to a small cache of recent completions keyed by prefix, which catches the common case of deleting a few characters and retyping them.

### What the three are worth together

```
requests per developer-hour of coding

naive, every keystroke       9,000
+ debounce                   1,100
+ reuse while matching         650
+ cancel                       650 sent, ~30% stopped early

GPU work relative to naive:   about 5%
```

At 60,000 developers, the difference between the first line and the last is **the difference between a viable product and one that can't be offered at any sane price.**

### On the server, a matching idea

One small server-side counterpart. **Give every request a deadline, and drop it from the queue if the deadline passes before a GPU is free.** A completion that waited 600 ms in a queue will be discarded on arrival, so generating it is pure waste.

```python
if time.monotonic() > req.deadline:
    metrics.increment("completion.expired_in_queue")
    return Empty()
```

### Reading the diagram

Look at the first box again: **editor plugin, debounce · cancel.** You can now explain both words, and there is a third technique that isn't in the label. **Name it. Then trace a cancellation from that box to the completion model and say which boxes in between must cooperate for any GPU time to be saved.**

### What an interviewer will push on

*"Developers type continuously. How do you avoid flooding your GPUs with completion requests?"* Debounce on the client by around 75 ms, abort the in-flight request on new input and propagate the cancellation through the gateway into the inference engine, and reuse the displayed suggestion locally while the user's typing matches it. On the server, requests carry deadlines and are dropped if they expire in the queue.

> **New words**
> - **Ghost text:** a suggestion displayed in grey at the cursor, not yet part of the document.
> - **Abort controller:** a standard mechanism for cancelling an in-flight asynchronous request.

### Check yourself

**1. After adding client-side cancellation, GPU utilisation hasn't fallen at all. What would you check?**
Whether the disconnect propagates. The gateway or a proxy may not cancel its upstream request, or the inference server may not remove aborted requests from the batch.

**2. A suggestion `return total` is showing and the user types `ret`. What should the plugin do?**
Keep the suggestion, now displaying `urn total`, without sending a request, since the typed text is a prefix of it.

## 7
### Is it actually helping?

A year in, the bank's CTO asks the question that decides whether the contract is renewed:

> We pay for this for 4,000 engineers. **What are we getting?**

The team has a chart showing that 32% of suggestions are accepted. **It is a true number, and it doesn't answer the question.** This last step is about why, and about what would.

### Follow one accepted suggestion

Aditya is writing a function to mask a PAN number for display. A suggestion appears, it looks right and they press Tab.

```
14:02:10   shown
14:02:12   ACCEPTED                       ◀── acceptance rate: +1
              def mask_pan(pan):
                  return "X" * 6 + pan[6:]
14:02:55   they run the test. it fails: the rule is
           to show only the last four characters
14:04:30   they delete both lines and write it themselves
```

**By the acceptance metric, this was a success. In reality it cost them two and a half minutes.** They read a wrong answer, believed it, ran it and undid it.

That is the callout behind this step: **accepted is not the same as kept.**

### A ladder of measurements

It helps to see the possible measurements as rungs, each closer to the question and each harder to get:

```
1. SHOWN          did a suggestion appear?                 instant
2. ACCEPTED       did they press Tab?                      seconds
3. KEPT           is it still there in 10 minutes?         minutes
4. COMMITTED      did it make it into a commit?            hours
5. SURVIVED       is it still there after review
                  and two weeks?                           weeks
6. THEY'RE FASTER do people finish work sooner,
                  without more defects?                    months
```

Vendors love rung 2. **The CTO asked about rung 6.** Product decisions day to day are best made on rung 3.

### Measuring "kept"

After an acceptance, the plugin checks back, locally, at a few intervals and reports a fraction:

```typescript
function watchAcceptance(id: string, inserted: string, range: Range) {
  for (const after of [30, 300, 1800]) {          // seconds
    schedule(after, () => {
      const now = textAround(range);
      telemetry.send({
        id,
        after,
        kept: similarity(inserted, now),          // a number. no code
      });
    });
  }
}
```

Aditya's PAN suggestion reports 1.0 at 30 seconds and **0.0 at five minutes.** Aggregated, the gap between acceptance and survival is revealing:

```
                 accepted   kept at 30 min   useful
model A            34%          58%          19.7%
model B            29%          81%          23.5%   ◀── better
```

**Model A wins on acceptance and loses on the product.** It writes more tempting, less correct code. A team optimising acceptance would have shipped A.

### Offline: run the code

Online metrics need users. **Before a new model or prompt reaches anybody, code has a luxury that most LLM outputs don't: you can execute it.**

Build an evaluation set from real repositories with good tests. Delete the body of a function that is covered by tests, have the system fill it in and **run the tests**:

```python
def evaluate(case, system):
    repo = checkout(case.repo, case.commit)
    hole = repo.blank_out(case.function)

    code = system.complete(repo, at=hole)
    repo.fill(hole, code)

    result = sandbox.run(case.test_command, repo,
                         timeout=120, network=False)
    return result.passed
```

*71% of 2,000 held-out functions pass their tests* is a strong, automatic measure. Note **the sandbox**: this is executing model-written code. And keep some cases private and recent, since public repositories may have been in the model's training data.

### Online: experiments

A change that passes offline is A/B tested, **randomised by developer**, with the primary metric and guardrails fixed in advance:

```
change     new completion model, v7
primary    characters kept at 30 min, per active hour
guardrails p95 latency < 400 ms
           suggestions shown not down > 10%
           cost per developer not up > 15%
duration   2 weeks
```

*Characters kept per active hour* is a good primary metric because **it can't be gamed by showing less, by writing shorter or by writing tempting junk.**

### And rung 6?

The CTO's actual question needs a different study, and it is honest to say that it is hard. **Self-reported productivity is unreliable**: a controlled trial by METR in 2025 found experienced developers on their own projects were slower with AI tools while believing they had been faster. Results vary a lot with the task, the codebase and the person.

What you can offer: compare teams that adopted earlier and later on **lead time for changes, and on defect and revert rates**, survey developers and report it as evidence with its limits. An answer that says *here is what we can measure, and here is what we can't yet claim* is the senior one.

### What does it cost?

The other callout on this step: **quote cost per developer per month.** It is the unit the buyer thinks in, and you can derive it on a whiteboard:

```
per developer, per working day

completions     800 requests
  input         800 × 2,000 tok, 70% cached
  output        800 ×    40 tok
  cost                                        ₹ 14

chat            30 turns
  input         30 × 25,000 tok, 50% cached
  output        30 ×    700 tok
  cost                                        ₹ 38
                                              ────
per day                                       ₹ 52
× 21 working days                           ≈ ₹1,100 a month
```

The prices are assumptions. The structure is the point, and it shows something non-obvious: **thirty chat turns cost nearly three times as much as eight hundred completions.** Cost work should start with chat context size.

And now the CTO's question has a frame:

```
₹1,100 a month against an engineer costing ₹2.5 lakh a month

break-even: 0.45% of their time
            ≈ 45 minutes a month
```

**The tool has to save each engineer about two minutes a day to pay for itself.** That is a claim a buyer can test against their own judgement.

### Close the loop

Last piece. The measurements feed back into the system from the earlier steps:

- **Low survival in one language** sends you to that language's context assembly
- **Low show rate in large repositories** points at index latency
- **Accepted-then-deleted within a minute** is a set of hard negative examples for the "should we show this at all?" classifier
- **Failing eval cases** become regression tests for the next model

### The whole answer, in one minute

> "I split it into inline completion, with a 300 ms budget and a small fill-in-the-middle model, and chat, with a large model, repository search and reviewable diffs. Context comes from the cursor, open files, the language server and an incremental per-org index, ordered for prefix caching. The client debounces, cancels through to the GPU and reuses matching suggestions. A gateway enforces org policy and secret redaction. I judge it by accepted code that survives, test-passing rate offline and cost per developer, roughly ₹1,100 a month."

### Reading the diagram

The finished design. **Place each rung of the measurement ladder on it: which box can report "shown", which knows "accepted" and which is the only one that could know "kept".** Notice where that last one lives, and say why that is convenient for a product that has promised not to retain customers' code.

### What an interviewer will push on

*"How would you measure whether this product is successful?"* Online, accepted code that survives in the file after some minutes, normalised per active hour, with latency, show rate and cost as guardrails. Offline, the pass rate of held-out tests when the system fills in deleted functions, run in a sandbox. For business value, delivery and defect metrics over months plus cost per developer, while being careful about self-reported speed-ups.

> **New words**
> - **Held-out set:** evaluation examples kept separate from anything used to build or tune the system.
> - **Lead time for changes:** the time from starting a change to it running in production.

### Check yourself

**1. Model X has 40% acceptance with 50% of accepted code surviving. Model Y has 30% acceptance with 80% surviving. Which would you ship?**
Y, other things equal: 24% of shown suggestions lead to kept code against 20% for X, and developers waste less time undoing bad ones.

**2. Why is running tests a particularly good offline evaluation for a code assistant?**
It checks whether the output actually works, automatically and repeatably, instead of whether it resembles a reference answer.

**3. Estimate the break-even for a tool costing ₹2,000 a month per engineer who costs ₹2 lakh a month.**
The tool costs 1% of the engineer, so it has to save about 1% of their working time, roughly 100 minutes a month or five minutes a day.
