## 1
### A consultant with no memory

Imagine you have hired a brilliant consultant with one peculiarity. **They forget everything the moment they finish a sentence to you.** Every time you speak to them, they have never seen you before.

You could still work with them. **You would just hand over the whole file each time**: who you are, what the project is, what you discussed so far, the relevant documents and then your new question.

That is precisely how a language model works, and it is the single most useful mental model for building with one.

### The model has no memory between calls

It feels as if ChatGPT remembers your conversation. **It doesn't.** The application is resending it.

Look at what goes over the wire when you send your third message:

```python
client.messages.create(
    model=MODEL,
    system="You are a travel assistant for Indian Railways.",
    messages=[
        {"role": "user",
         "content": "I want to go from Pune to Goa."},
        {"role": "assistant",
         "content": "There are three trains daily..."},
        {"role": "user",
         "content": "Which is the cheapest?"},
        {"role": "assistant",
         "content": "The Goa Express, at around ₹400..."},
        {"role": "user",
         "content": "Book that for Friday."},   # the new one
    ],
)
```

*Book that for Friday* is meaningless on its own. **It works because the four earlier messages are in the request.** Delete them and the model will ask you what *that* is.

### What a request is made of

In a real product, there is more in there than the chat. Everything the model should know has to fit in one request:

```
┌──────────────────────────────────┐
│ system prompt                    │  1,200   who it is, the rules
├──────────────────────────────────┤
│ tool definitions                 │  2,500   what it can call
├──────────────────────────────────┤
│ retrieved documents              │  6,000   facts for this question
├──────────────────────────────────┤
│ conversation so far              │  9,000   every earlier turn
├──────────────────────────────────┤
│ the new message                  │    100
├──────────────────────────────────┤
│ room for the answer              │  4,000   reserved
└──────────────────────────────────┘
                            total   22,800 tokens
```

The maximum size of this stack, in tokens, is the **context window.** It is a property of the model: 128k, 200k, a million. **Input and output share it.**

Notice how small the user's actual message is. **100 tokens out of 22,800.** When someone says *"but I only asked a short question, why did it cost so much?"*, this picture is the answer.

### The quadratic surprise in your bill

Because every turn resends everything before it, the cost of a conversation grows faster than the conversation. Say each turn adds 500 tokens:

| Turn | Tokens sent this turn | Total sent so far |
|---:|---:|---:|
| 1 | 500 | 500 |
| 2 | 1,000 | 1,500 |
| 10 | 5,000 | 27,500 |
| **40** | **20,000** | **410,000** |

The conversation is 20,000 tokens long. **You have paid to process 410,000.** The first message has been sent, and billed, forty times.

The formula is the familiar sum, `500 × n(n+1)/2`. **Doubling the length of a conversation roughly quadruples its total cost.** For a consumer chat product, a small number of very long conversations can be a large share of the bill.

### What happens when it is full

Sooner or later a request won't fit. **APIs return an error. Nothing is dropped for you** unless you have asked for that. So the application needs a policy, and you should decide it before a user finds it:

| Policy | How | Loses |
|---|---|---|
| **Refuse** | *"This chat is too long, please start a new one"* | The user's patience |
| **Truncate** | Drop the oldest turns | **Things said early that still matter**, such as *I'm vegetarian* |
| **Summarise** | Replace old turns with a short summary | Detail |
| **Retrieve** | Store old turns and pull back the relevant ones | Complexity, and occasional misses |

A minimal version of truncation, which keeps the system prompt and as many recent turns as fit:

```python
def fit(system, turns, budget, count):
    kept, used = [], count(system)
    for turn in reversed(turns):          # newest first
        cost = count(turn["content"])
        if used + cost > budget:
            break
        kept.append(turn)
        used += cost
    return list(reversed(kept))
```

### State lives in your system

A consequence worth stating for a system design audience. **The model API is stateless, so conversation state is yours.** You need somewhere to store messages, a key to load them by and an answer for what happens when the same user sends two messages at once.

It is good news operationally: **any server can handle any turn**, since there is no session on the model side. And it means that *memory* features in AI products are, underneath, **a database plus a decision about what to put in the context.**

### Reading the diagram

One picture: **one request's context**, drawn as a stack. Name each layer from top to bottom and guess its share for a support bot on its tenth turn. Then look at the metrics: **context 6,000 tokens, KV cache 0.3 GB, time to first token 0.4 s, cost $0.02.** All four are about to move together.

### What an interviewer will push on

*"How does a chatbot remember the conversation?"* It doesn't, at the model level. The application stores the history and resends it, with the system prompt, tools and any retrieved context, on every call, within the context window. That makes per-conversation cost grow roughly quadratically with turns, so I'd add prompt caching and a policy for truncating or summarising old turns.

> **New words**
> - **Context window:** the maximum number of tokens a model can take in and produce in a single request.
> - **Stateless:** keeping no information between requests.
> - **Truncation:** dropping part of the context, usually the oldest turns, to fit a limit.

### Check yourself

**1. A conversation adds 1,000 tokens per turn. Roughly how many input tokens have been sent in total by the end of turn 20?**
About 210,000: 1,000 × 20 × 21 / 2.

**2. After truncation was added, the bot recommended chicken to a user who said in their first message that they're vegetarian. What happened?**
The oldest turns were dropped, including that message. Durable facts should be extracted and kept, for example in the system prompt or a user profile.

## 2
### The most tempting idea

A developer at a logistics company has a problem. There is a bug in how delivery slots are calculated, and they'd like the model's help. The model knows nothing about their code.

Then they read the model's spec sheet: **context window, 200,000 tokens.** And their whole service is about 150,000. The solution presents itself:

> *Why work out which files matter? Just paste in the entire codebase.*

They do. **And it works.** The model finds the bug. It feels like magic, and by Friday it is how the team's internal assistant is built: every question, the full repository.

### Then the invoices and the complaints

Three weeks later, four things are true.

**It is slow.** Before the model writes its first word, it has to read 150,000 tokens. **About ten seconds of nothing**, on every question, including *"what does this env var do?"*

**It is expensive.** At $3 per million input tokens:

```
per question     150,000 tokens × $3 / 1M    =  $0.45
per developer    40 questions a day          =  $18 a day
30 developers    22 working days             =  $11,880 a month
```

**About ₹10 lakh a month**, most of it spent re-reading files that have nothing to do with the question.

**It doesn't fit any more.** The service grew to 215,000 tokens. **The assistant now returns an error on every request.** A design that works until the data grows 30% had a failure date built into it.

**And the answers got worse.** This is the one nobody predicted. Asked about the delivery slot logic, the model cited a function from a deprecated v1 folder that hasn't run in two years. **It was in the context, it looked relevant and the model had no way to know.**

### Compare with what a colleague does

Suppose you asked a senior engineer the same question. They would not read 150,000 tokens. They would:

1. Search for `delivery_slot`
2. Open the two or three files that come up
3. Follow one import
4. **Read perhaps 4,000 tokens in total**, and answer

The information needed for the question was **under 3% of what was sent.** The other 97% was cost, latency and distraction.

### Put the two side by side

| | **Whole repo** | **The relevant files** |
|---|---:|---:|
| Input tokens | 150,000 | 4,000 |
| Time to first token | ~10 s | **~0.6 s** |
| Cost per question | $0.45 | **$0.012** |
| Works when the repo doubles? | **No** | Yes |
| Risk of citing dead code | High | Low |

**About 37 times cheaper and 15 times faster.** The cost of getting there is building the step that finds the relevant files, which is often an afternoon with a search tool.

### So is a long context useless?

No, and it is important not to overlearn this. **There are tasks that genuinely need the whole thing**, and for those a long window is a real capability:

- *"Is there anything in this 90-page lease that contradicts clause 14?"* You can't retrieve the answer to a question about **absence**
- *"Summarise this two-hour meeting transcript."* Every part contributes
- *"Review this pull request"*, where the diff itself is 40,000 tokens
- *"Explain how these six services fit together"*, a question about the whole

A good test to apply:

> **Could a person answer this by looking up a few passages?** If yes, retrieve them. **If they would have to read all of it, send all of it.**

And volume changes the answer too. **A one-off question over a long contract at $0.45 is a bargain.** A feature that does it 50,000 times a day is a budget line.

### Where the pain comes from

You now have the symptoms: slow, expensive, a hard ceiling and worse answers. The next two steps explain them properly. **Step 3 is why it costs what it costs**, down to the gigabytes. **Step 4 is why the answers got worse**, which is the less intuitive one. Step 5 is what to build.

### Reading the diagram

An **engineer** sends the **whole repo** to the **model**, and the result is **10 s · $0.45.** Read the metrics against the previous step: **context 6,000 → 150,000, time to first token 0.4 → 10 s, cost $0.02 → $0.45, KV cache 0.3 → 7.5 GB.** Nothing about the model changed. Every one of those moved because of what was put in.

### What an interviewer will push on

*"Models have million-token windows now. Do we still need retrieval?"* For many features, yes. Sending everything costs more on every call, raises time to first token, breaks when the corpus outgrows the window and can lower quality by adding distractors. I'd use long context for tasks that need the whole document and retrieval where a few passages answer the question.

> **New words**
> - **Distractor:** content in the context that looks relevant and isn't.
> - **Time to first token (TTFT):** the delay before the first token of the response, driven largely by prompt length.

### Check yourself

**1. A feature sends 80,000 tokens per request at $3 per million, 10,000 times a day. What is the daily input cost?**
$2,400.

**2. A user asks "does this contract mention arbitration anywhere?" Is retrieving the top 3 chunks safe?**
It is risky for a *no* answer. A question about absence needs confidence that the whole document was checked, so send the document or search it exhaustively.

## 3
### Where the money and memory go

We saw that a 150,000-token request is slow and expensive. This step is why, in enough detail that you can estimate it for any model. **There are two separate costs, and they land on two separate resources.**

### Cost 1: reading the prompt

Before writing anything, the model must process every input token through every layer. That is **prefill**, and it is **compute.**

It grows with the length, and part of it, the attention, grows with the **square** of the length, since every token compares itself with every earlier one.

Rough figures for a large model on good hardware:

```
prompt tokens     time to first token
     2,000              0.3 s
    20,000              1.5 s
   150,000             10   s
   500,000             45   s
```

**This is the cost the user feels as waiting before anything appears.**

### Cost 2: remembering it while answering

The second cost is less visible and often matters more. While the model writes its answer, each new token attends to all the previous ones, so their **keys and values** are kept in GPU memory. That is the **KV cache**, from the attention lesson.

How big is it? You can derive it. For **every token**, in **every layer**, the model stores one key vector and one value vector for each key-value head:

```
bytes per token  =  2            a key and a value
                  × layers
                  × kv_heads
                  × head_dim     numbers per vector
                  × bytes        per number
```

Plug in a 70B-class model: 80 layers, 8 KV heads, 128 numbers per head, 2 bytes per number.

```
2 × 80 × 8 × 128 × 2  =  327,680 bytes  ≈  0.33 MB per token
```

**A third of a megabyte, for every token.** A token is about three quarters of a word. Now multiply:

| Context | KV cache, one request |
|---:|---:|
| 1,000 tokens | 0.33 GB |
| 8,000 | 2.6 GB |
| 32,000 | 10 GB |
| **150,000** | **~50 GB** |

**Fifty gigabytes, for one user's one request.** As a function, worth being able to write:

```python
def kv_gb(tokens, layers=80, kv_heads=8,
          head_dim=128, bytes_per=2):
    per_token = 2 * layers * kv_heads * head_dim * bytes_per
    return tokens * per_token / 1e9

kv_gb(150_000)    # 49.2
```

### Now put it in a GPU

This is where it becomes a capacity problem. A high-end GPU has **80 GB of memory.** Set aside the weights, which are spread over several GPUs, and suppose a GPU has 60 GB free for KV cache.

```
requests of   4,000 tokens   1.3 GB each   →  45 at once
requests of  32,000 tokens  10   GB each   →   6 at once
requests of 150,000 tokens  50   GB each   →   1 at once
```

Read the right-hand column. **The same hardware serves 45 users or 1, depending only on how long their prompts are.**

And recall from the transformers lesson why batching matters: during generation, the GPU reads all the weights for every step, and **that read is shared by everyone in the batch.** With 45 requests it is split 45 ways. With one, one user pays for all of it. **So long contexts raise the cost of every token they produce, as well as the cost of reading them.**

It is like a restaurant where one party has spread its luggage over every table. The kitchen is fine. There is nowhere to seat anybody.

### What has been done about it

The formula has five factors, and most of the research on efficient serving is an attack on one of them:

| Technique | Shrinks | Roughly |
|---|---|---:|
| **Grouped-query attention** | `kv_heads`: many query heads share one KV head | 8× |
| **Quantised KV cache** | `bytes`: store 8-bit values | 2× |
| **Sliding-window layers** | `tokens` kept, in those layers | Varies |
| **PagedAttention** | Nothing per token. **Removes wasted reservation**, allocating in small blocks | 2 – 4× more requests |

The 0.33 MB figure above **already includes grouped-query attention.** With one KV head per query head, 64 of them, it would be about 2.6 MB per token and a 150k request would need 390 GB.

### The one you can use today: prompt caching

The callout on this step is the technique that matters most to an application developer. Think about two consecutive requests from the same assistant:

```
request 1:  [system + tools + style guide: 12,000] [question A: 80]
request 2:  [system + tools + style guide: 12,000] [question B: 65]
             └──────────── identical ────────────┘
```

The KV cache for those first 12,000 tokens will come out **exactly the same both times.** So providers let you reuse it. That is **prompt caching**, and cached input tokens are typically billed at **around a tenth of the normal price**, and skip most of the prefill time.

It has one rule, and it decides how you should assemble prompts:

> **It matches on an exact prefix. One changed character invalidates everything after it.**

So **put stable content first and changing content last.** A classic mistake:

```python
# cache never hits: the first line changes every second
system = f"Current time: {datetime.now()}\n" + STYLE_GUIDE

# cache hits: stable part first, volatile part at the end
system   = STYLE_GUIDE
messages = [{"role": "user",
             "content": f"{question}\n\nTime: {now}"}]
```

One timestamp at the top of a prompt can multiply an LLM bill several times over, with no error anywhere. **Check the cache-hit tokens in the API's usage response** to know it is working.

### Reading the diagram

A **GPU with 80 GB of HBM**, which is the name for its memory. Beside it, **KV request A, 50 GB**, fits. **KV request B** is labelled **no room.** Explain to an imaginary colleague why B is waiting when the GPU has 30 GB free. Then take the KV metric, 50 GB, and derive it from 150,000 tokens and 0.33 MB.

### What an interviewer will push on

*"Why does long context reduce serving throughput?"* Every token in flight needs KV-cache memory, roughly 2 × layers × KV heads × head dim × bytes, about 0.3 MB per token for a 70B-class model. Long requests fill GPU memory, which cuts the batch size, and decode efficiency depends on batching. Mitigations are GQA, KV quantisation, paged allocation, prefix caching and sending less context.

> **New words**
> - **KV cache:** the stored keys and values for all tokens of an in-progress request.
> - **HBM:** high-bandwidth memory, the main memory on a data-centre GPU.
> - **Grouped-query attention (GQA):** a design in which several query heads share one key-value head, shrinking the KV cache.
> - **Prompt caching:** reusing the computed KV cache for an identical prompt prefix across requests.

### Check yourself

**1. At 0.33 MB per token, how much KV cache does a 20,000-token request need?**
About 6.6 GB.

**2. You added a per-request trace ID as the first line of the system prompt and your LLM bill tripled. Why?**
The prefix is now different on every request, so prompt caching never hits. Move the ID to the end, or out of the prompt.

## 4
### It was in there. The model missed it

Here is an experiment you can run yourself. Take a long document, say 100,000 tokens of company policies. **Somewhere in it, insert one sentence:**

> The office wifi password for guests is `jalebi-42`.

Then ask the model: *what's the guest wifi password?*

Put the sentence at the very start of the document and it answers. Put it at the very end and it answers. **Put it 55% of the way through, and noticeably more often, it doesn't.** It says the document doesn't mention one, or it produces something plausible from another section.

The sentence was in the context. **Being in the context and being used are different things.**

### The shape of it

This has been measured systematically, most famously in a 2023 paper by Liu and colleagues titled *Lost in the Middle.* Plot accuracy against where the relevant fact sits, and you get a U:

```
chance of using the fact

 95% │●                                              ●
     │ ●                                            ●
 85% │   ●                                        ●
     │     ●                                    ●
 75% │        ●                              ●
     │            ●                      ●
 60% │                 ●●  ●  ●  ●  ●●
     │
     └──────────────────────────────────────────────────
     start                 middle                   end
                  position of the fact
```

**Good at the start, good at the end, worst in the middle.** Current models are much better at this than the ones in that paper, especially at finding a single distinctive fact. The effect hasn't gone, and it comes back as tasks get harder.

### It is familiar

It is roughly what happens to you. Someone reads you a 30-item shopping list over the phone. **You'll remember the first few and the last few**, and item 17 is gone. Psychologists call it the serial position effect.

For models, the causes are different and only partly understood. Training data tends to put important material at the beginnings and ends of documents, and the mechanics of attention over long sequences contribute. You don't need the cause to design around the effect.

### The second effect: clutter

Position is one problem. **The amount of irrelevant text is another, and in practice it often matters more.** Keep the fact in the same place and grow the haystack around it, with material that is *similar* to it:

```
question: what is the refund window for electronics?

context                                        answer
─────────────────────────────────────────      ────────────
the electronics policy                         "10 days"  ✓
+ furniture, apparel and grocery policies      "10 days"  ✓
+ the same policies from 2023 and 2024         "15 days"  ✗
```

The third row is the dangerous one. **Nothing is missing. There are now three sentences that look like the answer, and two are out of date.** This is the deprecated-folder problem from step 2.

A test that is hard for models, and much closer to real work than a wifi password, is **combining several facts scattered through a long context.** Scores on those fall off well before the advertised window is full. So a useful distinction:

> **The advertised window is how much the model will accept. The effective window is how much it can use well for your task.** The second is smaller, and you find it by testing.

### What to do about it

Five techniques, all cheap.

**1. Put the question after the documents.** For long inputs, instructions and the actual question at the end work measurably better than at the start. Anthropic's guidance reports quality improvements of up to 30% from this alone on complex, multi-document prompts.

```
<documents>
  ... 40,000 tokens ...
</documents>

Using the documents above, what is the refund window
for electronics? Quote the sentence you relied on.
```

**2. Order by relevance, best at the edges.** If you retrieved ten chunks, don't leave the best one fifth in the list.

**3. Label everything.** Give each document a source and a date, so the model can prefer the current one.

```xml
<doc source="refunds/electronics.md" updated="2026-11-02">
  Electronics may be returned within 10 days...
</doc>
```

**4. Ask it to find the evidence first.** *"First quote the relevant passages, then answer from the quotes."* It makes the model locate the material before reasoning, and it gives you something to verify.

**5. Remove things.** The most effective of the five. **Don't send the 2023 policy.** No prompt technique beats not including the wrong answer.

### Test it on your own feature

Don't take any of this on faith for your product. The experiment is an afternoon's work:

```python
import random

def probe(docs, fact, question, expected, ask):
    results = {}
    for pos in (0.0, 0.25, 0.5, 0.75, 1.0):
        ok = 0
        for _ in range(20):
            d = random.sample(docs, len(docs))
            d.insert(int(pos * len(d)), fact)
            ok += expected in ask(d, question)
        results[pos] = ok / 20
    return results

# {0.0: 1.0, 0.25: 0.9, 0.5: 0.75, 0.75: 0.85, 1.0: 1.0}
```

Run it at the context lengths you actually expect. **A table like that in a design review ends a great many arguments.**

### Reading the diagram

One chart: **retrieval accuracy by position.** Draw the U on paper from memory and label both axes. Then mark on it where you would put: the system instructions, the single most relevant chunk, a style example and the user's question. Notice that the metrics haven't changed from the previous step. **This cost doesn't appear on any invoice or latency dashboard**, which is what makes it easy to miss.

### What an interviewer will push on

*"Our RAG system retrieves the right document but the model still answers wrong. Why might that be?"* The relevant passage may be buried in the middle of a long context, or surrounded by similar but stale or conflicting passages. I'd retrieve fewer and better chunks, deduplicate versions, label sources and dates, put the question after the documents and ask for a supporting quote. Then measure accuracy by position and context size.

> **New words**
> - **Lost in the middle:** the tendency of models to use information at the start and end of a long context more reliably than information in the middle.
> - **Effective context:** the context length up to which a model performs a given task well.
> - **Needle in a haystack:** a test that hides a specific fact in a long context and asks the model to recall it.

### Check yourself

**1. You retrieve 12 chunks and the top-ranked one is placed sixth in the prompt. What would you change?**
Move it to an edge of the context, typically closest to the question, and consider sending fewer chunks.

**2. A vendor says their model scores 99% on needle-in-a-haystack at 1M tokens. Is that enough to trust it with your 800k-token analysis task?**
No. Finding one distinctive sentence is much easier than combining scattered facts or resolving conflicting ones. Evaluate on your actual task.

## 5
### Treat it as a budget

We have established four things. The model sees only what you send. Sending more is slower, costs more and uses GPU memory. And past a point, **sending more makes the answer worse.**

So this last step is the design response. The job has a name, **context engineering**, and the goal fits in a sentence:

> **The smallest context that contains everything needed for this request.**

Four tools get you most of the way, and they compose. We'll apply all four to the logistics company's assistant from step 2.

### Tool 1: retrieve, for the knowledge

The codebase is 2 million tokens across all their services. **Don't send it. Search it, per question, and send the hits.**

```python
def context_for(question):
    chunks = search(question, top_k=15)     # keyword + vector
    return "\n\n".join(
        f'<file path="{c.path}">\n{c.text}\n</file>'
        for c in chunks)
```

```
before   150,000 tokens of everything
after      7,500 tokens: 15 chunks of ~500
```

This is **retrieval-augmented generation**, RAG, and it has a module of its own. An increasingly common variant is to **give the model the search tool** and let it look things up itself, the way the senior engineer did.

### Tool 2: compact, for the conversation

A debugging session runs to 60 turns. Most of it is now history: hypotheses that were wrong, logs that have been read. **Replace the old turns with a summary and keep the recent ones word for word.**

```python
def compact(turns, keep_last=6):
    if len(turns) <= keep_last:
        return turns
    old, recent = turns[:-keep_last], turns[-keep_last:]
    summary = llm(
        "Summarise for someone continuing this work. "
        "Keep: the goal, decisions made, file paths, "
        "what was ruled out, open questions.\n\n"
        + render(old))
    note = {"role": "user",
            "content": f"Summary of earlier work:\n{summary}"}
    return [note] + recent
```

Look at what the summary prompt asks for. **"What was ruled out"** is easy to forget and very valuable, since without it the model will cheerfully re-try the fix that failed an hour ago.

```
before   54,000 tokens of old turns
after     1,500 token summary + 6 recent turns
```

The cost is that summaries lose detail, and you can't know in advance which detail will matter. **Keep the full history in your database**, so that it can be searched if needed.

### Tool 3: delegate, for exploration

Some subtasks are messy. *"Find out why deliveries to Whitefield are being assigned the wrong slot"* might mean reading 40 files and 3,000 lines of logs. **If the main conversation does that, all of it lands in the main context and stays there.**

So hand it to a **sub-agent**: a separate model call, or loop, with a fresh context of its own. It does the digging and **returns only the finding.**

```
main context                     sub-agent's context
────────────                     ───────────────────
"find the cause" ──────────────▶ reads 40 files
                                 reads the logs
      (waits)                    tries three theories
                                 ... 120,000 tokens
                 ◀────────────── "slots.py:212 compares
                                  local time with UTC.
                                  Affects orders after
                                  6:30 pm IST."
+ 45 tokens
```

**120,000 tokens of work, 45 tokens of cost to the main conversation.** It is what you do when you ask a colleague to look into something and tell you what they find. You don't ask them to read you every file they opened.

### Tool 4: cache, for the stable part

What remains is some material that is needed on **every** request: the system prompt, the tool definitions, the team's conventions. It can't be removed. **It can be cached**, as in step 3, by keeping it byte-for-byte identical at the front.

### Assemble it

Now put the four together, in the order that makes both caching and attention work well: **stable first, volatile last, question at the end.**

```
┌────────────────────────────────┐
│ system prompt + tools          │  4,000  ┐ identical every time
│ team conventions               │  1,500  ┘ → prompt cache
├────────────────────────────────┤
│ summary of earlier turns       │  1,500    → compaction
│ last 6 turns, verbatim         │  2,500
├────────────────────────────────┤
│ retrieved code, 15 chunks      │  2,400    → retrieval
├────────────────────────────────┤
│ the question                   │    100    → last
└────────────────────────────────┘
                          total   12,000
```

And compare with where they started:

| | **Paste everything** | **Engineered** |
|---|---:|---:|
| Context | 150,000 tokens | **12,000** |
| KV cache | 50 GB | **4 GB** |
| Time to first token | 10 s | **0.9 s** |
| Cost per question | $0.45 | **$0.03** |
| Monthly, 30 developers | $11,880 | **~$800** |

### A way to decide, per item

When you are unsure whether something belongs in the context, ask these in order:

1. **Is it needed for this request?** No → leave it out
2. **Is it needed for every request?** Yes → put it in the cached prefix
3. **Can it be looked up when needed?** Yes → retrieve it, or give the model a tool
4. **Is only its conclusion needed?** Yes → summarise it, or delegate it
5. **None of the above?** → include it verbatim

### Make it observable

One last thing, because context bugs are invisible by default. When an answer is bad, the first question is always **what did the model actually see?** and if you can't answer it, you will debug by guessing.

So log, for every request: **the token count of each section, which chunks were retrieved, whether compaction ran and the cache-hit tokens.** It is a few fields, and it turns *"the bot was weird yesterday"* into *"retrieval returned the v1 folder."*

### The whole answer, in one minute

> "Models are stateless, so every request carries its whole context: instructions, tools, documents and history, within a fixed window. Length costs prefill time, money and KV-cache memory, about 0.3 MB per token on a 70B model, which cuts how many requests a GPU can batch. It can also hurt quality through lost-in-the-middle effects and distractors. So I treat context as a budget: retrieve the relevant material, compact old turns, push messy exploration into sub-agents and keep a stable prefix for prompt caching, with the question last. And I log what was sent so failures can be debugged."

### Reading the diagram

The **codebase, 2M tokens**, goes through **retrieve, top 15 chunks**, into the **model.** The **chat history** goes through **summarise old turns** into the same model. Those are two of the four tools. **Say where the other two would be drawn.** Then read the change line, **150k → 12k tokens**, and check the three metrics that fell with it.

### What an interviewer will push on

*"Design the context management for a coding assistant that works with users for hours."* A cached prefix for system prompt, tools and project conventions. Code is pulled in per task through search tools. Old turns are compacted into a structured summary that keeps decisions and dead ends, with full history persisted. Large explorations run in sub-agents that return findings. I'd log per-section token counts and set a budget that triggers compaction well before the window is full.

> **New words**
> - **Context engineering:** deciding what goes into a model's context for each request, and in what form.
> - **Compaction:** replacing older context with a shorter summary.
> - **Sub-agent:** a separate model run with its own context that performs a subtask and returns a result.

### Check yourself

**1. An agent re-attempts a fix that failed 50 turns ago, right after compaction. What would you change?**
The summary didn't preserve what was ruled out. Make the compaction prompt keep failed approaches and why they failed.

**2. Where in the prompt would you put a 5,000-token style guide that never changes, and why?**
At the front, byte-identical on every request, so it is served from the prompt cache.

**3. A user reports a wrong answer from last Tuesday. What do you need in your logs to diagnose it?**
What was actually in the context: the retrieved chunks, any summary, section token counts and the model and settings used.
