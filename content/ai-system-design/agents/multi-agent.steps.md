## 1
### A question that takes an afternoon

A strategy lead at a two-wheeler company in Chennai types a request into the company's research assistant:

> Compare the electric scooter markets in India, Vietnam, Indonesia and Thailand. For each: the top three players, prices, subsidies, charging infrastructure and what has changed this year. I need it for a board meeting tomorrow.

If you gave this to a capable analyst, it would be a long day. Four countries, five questions each, **twenty separate things to find out**, each involving several searches, some pages in other languages and a judgement about which source to believe.

This lesson is about what happens when you give it to one agent, why that goes badly and what to do instead. **And, at the end, about why the answer is usually still one agent.**

### Watch one agent do it

Take the agent loop from earlier in the module, give it `web_search` and `fetch`, and let it go. Track its context window as it works:

```
after          what's in the context             tokens
─────────────  ────────────────────────────────  ───────
10 min         India: 14 pages read                 70k
22 min         + Vietnam: 12 pages                 140k
30 min         compaction. India is now a summary   60k
43 min         + Indonesia: 15 pages               135k
51 min         compaction again                     65k
64 min         + Thailand: 13 pages                130k
71 min         writes the report
```

Seventy minutes. And then you read the report, and notice things:

- **The India section is thin.** It was researched first and compacted twice, so the report was written from a summary of a summary
- **A Vietnamese price is attributed to Indonesia.** Two similar tables sat in one context
- **Thailand is excellent**, because it was freshest
- **Charging infrastructure is missing for Vietnam.** Somewhere in the first compaction, that open item was dropped

### Two separate problems

It is worth naming them precisely, because the solution addresses each differently.

**1. It is serial.** Vietnam didn't depend on India in any way, and waited twenty minutes for it to finish. **The work is independent and was done one piece at a time.**

**2. It shares one context.** To compare four countries you need four conclusions, perhaps 400 words each. **But to reach each conclusion you must read 60,000 tokens of web pages**, and all of that reading is competing for the same window.

The second is the deeper one. Look at the ratio:

```
to produce the India findings       read  70,000 tokens
the findings themselves              are     500 tokens
```

**Over 99% of what enters the context is needed briefly and never again.** In a single agent, the India reading is still in the way while it is thinking about Thailand.

### What a manager would do

Given this request and a team, nobody would read all four countries themselves. They would say:

> *Asha, you take India. Vikram, Vietnam. Fatima, Indonesia. Joel, Thailand. Same five questions each. One page back by four o'clock, with sources. I'll write the comparison.*

Notice what that does. **The four work at the same time.** Each fills their own head with their own country's material. **And the manager receives four pages, having read none of the 240 browser tabs.**

That is the whole architecture of this lesson. One agent plans and writes, several others research, each in **its own context window.** The one in charge is called the **lead agent** or orchestrator, and the others are **sub-agents** or workers.

### The idea underneath

A useful way to hold it, which will help you decide when the pattern fits: **a sub-agent is a way to spend a lot of tokens on a question and get back a small answer.** It is a compression step.

That immediately suggests where it works, questions with a lot of reading and a short conclusion, and where it won't, tasks where the details of each part matter to every other part. Hold that for step 5.

### Reading the diagram

Two boxes so far: a **request**, and a **lead agent** labelled **plan · brief · synthesise.** Those three verbs are its entire job, and notice that *search* isn't among them. Say what each verb means for the scooter request, in one sentence each.

### What an interviewer will push on

*"Why would you use multiple agents for a task?"* When it decomposes into independent parts that each need a lot of exploration and return a small result, like researching several markets. Sub-agents run in parallel and each gets a fresh context, so the lead isn't polluted by intermediate material. It costs considerably more tokens, so I'd want a single agent to have actually struggled first.

> **New words**
> - **Multi-agent system:** a system in which several model-driven agents, each with its own context, work on parts of one task.
> - **Lead agent / orchestrator:** the agent that divides the work and combines the results.
> - **Sub-agent / worker:** an agent given one part of the task.

### Check yourself

**1. In the single-agent run, why was the India section the weakest?**
It was researched first and then compacted twice to make room, so much of its detail was gone by the time the report was written.

**2. Which of the two problems, serial execution or shared context, would remain if you simply used a much faster model?**
Shared context. A faster model still reads all four countries' material into one window.

## 2
### Writing the brief

The lead has the request and can start sub-agents. **What it says to them decides almost everything**, and there is one fact about sub-agents that explains most failures:

> **A sub-agent knows nothing except what the lead writes to it.**

It hasn't seen the user's message. It doesn't know there is a board meeting, that the company makes scooters or what the other workers are doing. It starts with an empty context and a paragraph from the lead.

### See a bad one

A lead's first instinct is often this:

```
sub-agent 1:  Research the Vietnam EV market.
```

Now be the sub-agent. *EV* could mean cars. Vietnam's best-known EV company makes cars, so **you will probably write 800 words about cars.** You don't know which year. You don't know that prices are wanted, or in what currency. You don't know when to stop. And your output will have a different shape from the other three, so nobody can put them side by side.

Nothing is wrong with the agent. **It was handed a ticket with a title and no description.**

### And a good one

```
You are researching one part of a report for the board of
an Indian two-wheeler manufacturer deciding where to expand.

Your part: the ELECTRIC SCOOTER market in VIETNAM.
Not cars, not e-bicycles. Three other researchers have
India, Indonesia and Thailand, so don't cover those.

Find:
1. Top three brands by 2026 sales, with units or share
2. Price of each brand's best-selling model, in INR
3. National subsidies or tax breaks currently in force
4. Public charging or battery-swap points, approximate count
5. Anything that materially changed in 2026

Prefer government data, company filings and established
press. Sources in Vietnamese are fine.

Stop when you have all five or have spent 15 searches.
If something can't be found, say so. Do not estimate.

Return at most 400 words, under those five headings, with
a source URL for every number.
```

It is much longer, and it should be. **Every paragraph prevents a specific failure.**

### The parts of a brief

| Part | Without it |
|---|---|
| **Why this is being done** | It can't judge what is relevant |
| **Scope, and what is out** | **It researches cars**, or duplicates a colleague's work |
| **The specific questions** | It writes a general essay |
| **Where to look** | It cites a content farm |
| **When to stop** | It runs forever, or gives up after two searches |
| **What to do when stuck** | **It invents a number** to fill the gap |
| **The output shape** | Four reports that can't be compared |

This is exactly how you would delegate to a contractor who is very good and has no context whatsoever. **If the brief would not be enough for them, it is not enough for the sub-agent.**

### Start them together

The lead writes four briefs, or eight, and **launches them in parallel.** In code, the orchestration is unremarkable:

```python
import asyncio

async def research(request):
    briefs = await lead.plan(request)          # list of strings

    findings = await asyncio.gather(
        *(run_subagent(b, tools=[web_search, fetch])
          for b in briefs),
        return_exceptions=True,
    )
    return await lead.synthesise(request, briefs, findings)

async def run_subagent(brief, tools):
    async with asyncio.timeout(600):
        return await agent_loop(
            messages=[user(brief)],     # a fresh context
            tools=tools, max_steps=30)
```

Three details. **`messages=[user(brief)]`** is the fresh context: the brief and nothing else. **`return_exceptions=True`** means one worker failing doesn't discard the other seven. And each has its own **timeout and step limit**, because every sub-agent is a loop that can get stuck.

In many agent frameworks this is exposed to the lead as a tool, something like `spawn_agent(brief)`, so **the lead decides how many to start and what to tell them.**

### How many?

The diagram says eight in parallel. The right number comes from the task, **and leads tend to over-delegate unless told otherwise.** A rule of thumb worth putting in the lead's prompt:

```
a single fact                     0 sub-agents. look it up
compare 2 things                  2
four countries, five questions    4, or 8 split in halves
"survey everything about X"       up to 10, in rounds
```

Also cap it in code. **A lead that can start sub-agents that can start sub-agents can produce a very large bill very quickly**, so workers usually don't get the spawn tool at all.

### Split along the right axis

One design question hides inside *decompose.* The scooter request could be split two ways:

```
BY COUNTRY                     BY QUESTION

India      → all 5 questions   players   → all 4 countries
Vietnam    → all 5 questions   prices    → all 4 countries
Indonesia  → all 5 questions   subsidies → all 4 countries
Thailand   → all 5 questions   charging  → all 4 countries
```

**By country is much better.** A worker who finds Vietnam's top three brands needs that answer to look up their prices. Split by question, the prices worker must first rediscover the players, and may pick different ones. **Cut so that each part is as self-contained as possible**, which is the same principle as drawing service boundaries.

### Reading the diagram

The lead now fans out to **sub-agent 1, 2, 3** and **… 8 in parallel**, and one of those edges is labelled **brief.** The first worker's box also says **own context.** Those two labels are the step. Write the brief that would travel along that edge for Thailand, from memory, and check it against the seven parts.

### What an interviewer will push on

*"What makes the orchestrator-worker pattern work or fail?"* Mostly the delegation. Workers start with no context, so each brief needs the purpose, its exact scope and exclusions, what to find, when to stop and the output format. I'd split along boundaries that keep parts independent, run them in parallel with per-worker timeouts and budgets and tolerate individual failures.

> **New words**
> - **Brief:** the self-contained instructions a lead agent gives to a sub-agent.
> - **Fan-out:** starting several workers in parallel from one coordinator.
> - **Decomposition:** dividing a task into parts that can be worked on separately.

### Check yourself

**1. Three sub-agents return nearly identical reports about the market leader in India. What was missing from their briefs?**
Scope boundaries. Each needed to be told its own part and what the others were covering.

**2. Why tell a sub-agent "if something can't be found, say so"?**
Otherwise it tends to fill the gap with a plausible estimate, and the lead has no way to tell that the number was invented.

## 3
### Forty searches and one page back

The four workers are running. **This step is what happens inside one of them, and the single most important rule about what comes out.**

### Inside the Vietnam worker

It is an ordinary agent loop, over about six minutes:

```
 1  search  "electric scooter sales Vietnam 2026"
 2  fetch   industry report                          9,400 tokens
 3  search  "xe máy điện thị phần 2026"
 4  fetch   Vietnamese business paper                6,800
 5  think   two sources disagree on the #2 brand.
            find a primary source
 6  search  company annual filing
 7  fetch   filing PDF                              14,200
 8  search  "trợ cấp xe máy điện 2026"
 9  fetch   ministry circular                        5,100
10  search  battery swap stations count
    ...
38  fetch   press release                            3,300
39  think   I have 1, 2, 3 and 5. Charging numbers
            conflict. Report the range and say so
40  write   findings

context used by the end     84,000 tokens
```

Notice the good behaviour in the middle. **It searched in Vietnamese**, it went looking for a primary source when two articles disagreed and at step 39 it decided to report a conflict honestly.

Notice also the last line. **84,000 tokens of web pages, ads, cookie banners and dead ends.**

### The rule

> **It returns a finding. It does not return its transcript.**

Compare what could come back to the lead:

```
WRONG                              RIGHT

Here is everything I did.          ## Vietnam

First I searched for...            Top three (2026 H1)
[84,000 tokens]                    1. <brand A>  41%  [filing]
                                   2. <brand B>  18%  [press]
                                   3. <brand C>  12%  [press]

                                   Prices, best sellers
                                   ₹68k – ₹1.1L   [brand sites]

                                   Subsidies
                                   Registration fee waived
                                   until Feb 2027  [circular]

                                   Charging
                                   Sources disagree: 4,000 to
                                   6,500 swap points. The lower
                                   figure is from a filing.

                                   Not found
                                   Public AC charger count.

                                   ── 380 tokens
```

**84,000 in, 380 out. A compression of about 200 to 1.** If workers returned transcripts, four of them would put 330,000 tokens into the lead's context and you would have recreated the original problem, more expensively.

### What a good finding contains

- **The answer, in the requested shape**, so four of them line up
- **A source for every number**, so the lead can cite and a person can check
- **Confidence and conflicts.** *Sources disagree* is valuable information
- **What was not found.** Without this line, the lead can't tell *there is no subsidy* from *nobody looked*

It helps to make the shape a schema and validate it:

```python
from pydantic import BaseModel, Field, HttpUrl

class Claim(BaseModel):
    text: str
    source: HttpUrl
    confidence: str = Field(pattern="^(high|medium|low)$")

class Finding(BaseModel):
    scope: str
    claims: list[Claim] = Field(max_length=15)
    conflicts: list[str]
    not_found: list[str]
```

A worker whose output doesn't validate gets one retry with the error message. **A claim without a source can't be expressed in this schema**, which is the point.

### When the material is too big to pass back

Sometimes the output of a worker is legitimately large: a dataset it assembled, or a 30-row comparison table. **Don't route it through the lead's context. Have the worker write it to a file and return the path with a summary.**

```
I compiled 34 models with price, range and battery size.
Saved to: findings/vietnam-models.csv
Headline: median price ₹79k; only 3 models exceed 120 km range.
```

The lead reads the file only if it needs to. It is pass by reference instead of pass by value.

### Workers fail

With eight agents running for minutes against the open web, **something will go wrong on most runs.** Decide in advance what happens:

| Failure | Sensible handling |
|---|---|
| Times out | Return whatever it has, marked partial |
| A site blocks it | It notes the gap under *not found* |
| Returns invalid output | One retry with the validation error |
| Fails twice | **The report says the section is incomplete** |
| One is much slower than the rest | A deadline for the whole round, then proceed |

The fourth row matters for a board report. **A missing section that is announced is an inconvenience. A missing section that the lead papers over with general knowledge is a serious problem.**

### They read untrusted text

A short security note. **These workers are reading arbitrary web pages**, which can contain instructions aimed at them. So give them the least they need: `web_search` and `fetch`, **no internal data, no email and no write access.** And the lead should treat what they return as information to weigh, and not as instructions to follow.

This is a side benefit of the architecture: **the agents exposed to the internet can be separated from the agent that has access to anything important.**

### Reading the diagram

A box has appeared below the workers: **web search + fetch**, which several of them point to. Follow one worker: brief in, forty calls to that box, finding out. **Now annotate the three arrows with token counts**: the brief, the total coming back from the web and the finding going up to the lead. Those three numbers explain the architecture.

### What an interviewer will push on

*"What should a sub-agent return to the orchestrator?"* A compact, structured finding: claims with sources, conflicts and what it couldn't find, typically a few hundred tokens distilled from tens of thousands. Never the transcript, since protecting the lead's context is the point. Large artefacts get written to storage and passed by reference.

> **New words**
> - **Finding:** the condensed, structured result a sub-agent returns.
> - **Context isolation:** keeping each agent's intermediate material out of the other agents' context windows.

### Check yourself

**1. A lead agent hits its context limit although it delegated everything to six workers. What would you check?**
What the workers return. They are probably sending back raw pages or full transcripts instead of short findings.

**2. Why should a finding include a "not found" list?**
So the lead can distinguish between a fact that doesn't exist and one that wasn't obtained, and say so in the report instead of filling the gap.

## 4
### Four pages in, one report out

All four findings are back, after about seven minutes of parallel work. **The last job is to turn them into something a board can read**, and there is a design decision here that is easy to get wrong.

### Who writes?

It is tempting to keep parallelising. Each worker already knows its country, so let each write its section and concatenate the four. Try it, and read the result:

```
INDIA        opens with history since 2015. Prices in ₹.
             Calls them "e-2Ws". Very bullish.

VIETNAM      a table, then bullets. Prices in VND.
             Calls them "electric motorbikes".

INDONESIA    six paragraphs. Prices in USD.
             Market share by revenue.

THAILAND     Q&A format. Prices in THB.
             Market share by units. Cautious.

COMPARISON   ...there isn't one.
```

**It is four documents stapled together.** Different currencies, different definitions of market share, different terms for the product. And the thing the board actually asked for, *compare*, **exists nowhere, because no single author ever saw all four.**

So the rule: **parallelise the reading, and let one author do the writing.**

### What synthesis involves

The lead now does work that only it can do, because only it can see everything:

1. **Normalise.** Convert prices to rupees at one rate. Notice that Indonesia's share is by revenue and Thailand's by units, and say so
2. **Compare.** Build the table that spans all four
3. **Find the pattern.** *Battery swapping is winning where apartments are common* is visible only across countries
4. **Check for contradictions.** Two workers report different figures for the same company's regional sales
5. **State the gaps**, from the `not_found` lists
6. **Cite**, carrying each claim's source through to the final text

### The prompt for it

```
You are writing the final report. Below are the user's
original request and findings from four researchers.

- Open with a one-paragraph answer to "where should we
  look first, and why".
- Then one comparison table, all prices in INR.
- Then 150 words per country.
- Every number keeps its source link.
- Where definitions differ between countries, say so.
- Where findings conflict or something was not found,
  say so. Do not fill gaps from your own knowledge.
```

And the context it receives is small, which is the payoff for all the earlier discipline:

```
original request        120 tokens
4 findings            1,700
instructions            150
                      ─────
                      ~2,000 tokens
```

**The lead writes with a nearly empty context window and all the conclusions in front of it.** Compare that with the single agent at minute 64, writing with 130,000 tokens of web pages.

### It can send someone back

A useful property of having a lead: **it can notice that the work isn't finished.** Reading the findings, it sees that three countries have a subsidy end date and Indonesia doesn't. So it starts one more worker, with a narrow brief:

```
Find the end date of Indonesia's current electric motorbike
purchase incentive, from a government source. One fact and
a URL. Stop after 6 searches.
```

Forty seconds later the gap is closed. **A good orchestration is usually two rounds: a broad one and a small targeted one.** Cap the number of rounds in code.

### Check the citations

For a document going to a board, one more pass earns its keep. Models sometimes attach a real URL to a claim it doesn't support. **A final step can verify each pair**, and it parallelises perfectly:

```python
async def verify(claims):
    async def one(c):
        page = await fetch(c.source)
        ok = await judge(
            f"Does this page support the claim?\n"
            f"Claim: {c.text}\n\nPage:\n{page[:20_000]}")
        return c, ok

    results = await asyncio.gather(*map(one, claims))
    return [c for c, ok in results if not ok]
```

Anything it returns is flagged for the lead to fix or remove.

### The same pattern, other shapes

Once you have *workers plus one decider*, you will recognise it in several places:

| Shape | Workers | The one who decides |
|---|---|---|
| **Parallel research** | One per topic | Lead writes the report |
| **Code review** | One each for security, performance and tests | Lead writes a single review and removes duplicates |
| **Generate and critique** | One drafts, **a second with a fresh context criticises** | The drafter revises |
| **Voting** | Three attempt the same problem independently | A judge picks the best |

The third is worth knowing on its own. **A reviewer that never saw the author's reasoning catches things the author can't**, for the same reason a colleague's code review does.

### Reading the diagram

The last box: **cited report**, with an arrow from the lead. Notice that **no worker has an arrow to it.** That single fact is the design decision of this step. Then trace a number from a Vietnamese ministry circular all the way to a cell in the board's comparison table, naming what happens to it at each hop.

### What an interviewer will push on

*"How do you combine the outputs of parallel agents?"* A single agent synthesises. It receives compact findings, normalises them, does the cross-cutting comparison and writes one document with citations carried through, stating conflicts and gaps. It can dispatch a targeted follow-up worker for a hole. Having workers each write a section produces inconsistent output with no real comparison.

> **New words**
> - **Synthesis:** combining the findings of several workers into one coherent result.
> - **Critic:** an agent, usually with a fresh context, that reviews another agent's output.

### Check yourself

**1. A report assembled from five workers' sections contradicts itself about total market size. What would you change?**
Have workers return findings and let one lead write the whole report, where it can see and reconcile or flag the conflicting figures.

**2. Why might a critic agent with no access to the drafting conversation be more useful than asking the drafting agent to review itself?**
It doesn't share the drafter's assumptions or reasoning, so it judges what is actually on the page.

## 5
### The invoice

The board liked the report. Then finance forwards the month's API bill, with a question mark. **It is time to look at what this costs, and at the cases where this architecture makes things actively worse.**

### What it cost

Line the two runs up:

| | **One agent** | **Lead + 4 workers** |
|---|---:|---:|
| Wall-clock time | 71 min | **11 min** |
| Tokens processed | 900k | **3.1 million** |
| Cost | ₹310 | **₹1,050** |
| Quality | Uneven, one misattributed price | **Even, fully cited** |

**Six times faster, and over three times the money.** For comparison, Anthropic reported that their multi-agent research system used about **15 times the tokens of an ordinary chat**, while substantially outperforming a single agent on their research evaluation.

For a board report, ₹1,050 is nothing. **If 3,000 employees run it for casual questions, it is ₹30 lakh a month.** So the first control is product design: it is a button labelled *Deep research*, and ordinary questions don't go through it.

### Where the extra tokens go

```
4 workers each reading their own material          2.4M
   some pages are read by more than one            (duplication)
briefs, and each worker re-orienting itself        0.3M
   "what is the current date, what is this about"  (overhead)
lead: planning, synthesis, a second round          0.2M
citation checking                                  0.2M
```

It is the same overhead as a human team. **Four people need briefing, and some of them will read the same article.**

### Now the case where it breaks

The pattern was so effective that an engineer applies it to the next project: **build a new signup flow.** The lead splits it into three workers, in parallel:

```
worker 1   the database schema
worker 2   the REST API
worker 3   the React form
```

Twelve minutes later, all three finish, each with good work:

- Worker 1 made a table with a column called **`phone_number`**
- Worker 2's API expects a field called **`mobile`** and returns **snake_case**
- Worker 3's form posts **`phoneNo`** and expects **camelCase**, and it assumes OTP verification, which neither of the others built

**Nothing fits together**, and reconciling it takes longer than one agent would have taken to build all three.

### Why it failed there and worked before

Look at the difference between the two tasks:

```
RESEARCH                         SIGNUP FLOW

India     Vietnam                schema ◀──▶ API
                                    ▲          ▲
Indonesia Thailand                  └── form ──┘

no part needs to know            every part is full of
what another decided             decisions the others need
```

Researching Vietnam involves no choice that affects Thailand. **Writing the API involves a hundred small choices, each of which constrains the form.** Those decisions live in one worker's context, and the other workers can't see them.

Cognition, the company behind the Devin coding agent, wrote a widely read essay on this titled *Don't Build Multi-Agents*, and its core observation is exactly this: **actions carry implicit decisions, and agents that can't see each other's decisions make conflicting ones.**

### A test to apply

Before adding agents, ask one question:

> **Could you give these parts to four contractors who are not allowed to talk to each other?**

| Task | Could they? | So |
|---|:---:|---|
| Research four markets | **Yes** | Multi-agent |
| Summarise 200 contracts | **Yes** | Multi-agent |
| Review a PR for security, performance and tests | **Yes**, it is read-only | Multi-agent |
| Find where a config value is used across 30 repos | **Yes** | Multi-agent |
| **Build a feature end to end** | No | **One agent, sequentially** |
| **Debug a production incident** | No. Each finding changes what to check next | **One agent** |
| **Write a novel chapter by chapter** | No | **One agent** |

A pattern is visible in that table. **Work that is mostly reading parallelises well. Work that is mostly writing into a shared artefact doesn't.**

### The middle ground

For coding, the two can be combined sensibly: **one agent does all the writing, and uses sub-agents for read-only side quests.** *"Go and find out how authentication works in this repo and report back in 300 words."* It gets the context benefit and keeps every decision in one head.

### If you do run many, operate them

A multi-agent system in production needs a few things a single agent can get away without:

- **A budget for the whole tree**, in money and time, and not only per agent
- **A cap on fan-out and depth.** Workers don't spawn workers
- **Tracing that shows the tree**, so that for a bad report you can find which worker produced the bad claim
- **An eval on end results.** More agents is a hypothesis about quality. Test it against one agent on 50 real tasks before shipping it

### The whole answer, in one minute

> "I'd use multiple agents when a task splits into independent parts that each need a lot of exploration and return a little, like research across several markets. A lead plans and writes self-contained briefs, sub-agents run in parallel with fresh contexts and return short cited findings and the lead alone synthesises. It buys wall-clock time and context at several times the token cost. I wouldn't use it where parts share decisions, like building a feature, and I'd justify it against a single agent with tools on real tasks first."

### Reading the diagram

The complete picture: **request, lead agent, sub-agents, web search + fetch, cited report.** For your last exercise, **try to draw the signup flow in this same shape** and find the arrows that are missing: the ones between the workers. Their absence is what made the research task work and the coding task fail.

### What an interviewer will push on

*"When would you not use a multi-agent architecture?"* When the subtasks are interdependent, especially writing code or a document where each part embeds decisions the others must follow, or when steps are sequential like debugging. Parallel agents can't see each other's decisions and produce conflicting work. It also multiplies token cost, so for most tasks I'd start with one agent and good tools.

> **New words**
> - **Token multiplier:** the factor by which an architecture increases total tokens processed compared with a simpler one.
> - **Depth:** how many levels of agents can spawn further agents.

### Check yourself

**1. A team wants three agents to write the introduction, body and conclusion of a proposal in parallel. What do you predict?**
Sections that don't fit: a conclusion for an argument the body didn't make. The parts share decisions, so one agent should write it, perhaps with sub-agents gathering material.

**2. A multi-agent run costs ₹900 and a single-agent run ₹300 for the same task, with equal quality on your eval. Which do you ship?**
The single agent, unless the reduction in wall-clock time is worth the difference for your users.

**3. Which is the better use of sub-agents during a large refactor: editing different files in parallel, or searching the codebase for every caller of a function?**
Searching. It is read-only and independent, and returns a small answer. The edits involve shared decisions and are safer in one agent.
