## 1
### The description is the interface

When you write a function, its signature tells callers how to use it. When you write a skill, an agent or a tool for a model, the **description** plays that part, and it is the only part the model reads when deciding whether to use it. The model does not see your intent, your tests or your README. It sees a name and a few sentences. The first diagram node is that handoff.

This changes how you write. A description for a human reader can be vague, because the human will ask. A description for a router cannot, because there is nobody to ask. It has to answer three questions on its own:

1. **What does this do?** Say it in the first clause, in the words a user would use. "Review a diff for real bugs" beats "Code quality assistance".
2. **When should it be used?** Name the situation or the phrases that signal it. "Use when asked to review changes or a pull request." This is the trigger, and without it the model has to guess from the first clause alone.
3. **Where does it stop?** Name the nearest thing it is *not* for, when there is one. "Not for style-only cleanups; use the format skill." A boundary stops a neighbour's requests being stolen.

#### Why short, and why specific

A description is paid for twice: once in the model's attention when it chooses, and once in tokens on every turn for every user who enables the plugin. A paragraph of caveats loses on both counts. The skill's body is where detail goes, because the body loads only after the choice has been made. Aim for one or two sentences, and keep concrete nouns and verbs (diff, pull request, release checklist) over abstractions (workflow, assistance, support).

The first lab task, `check_description`, encodes four house rules as findings: too short, too long, no trigger and vague. These are lint rules for your own plugins, not product requirements, and the sample `helper` skill ("Helps with things.") fails three at once. Notice what the lint cannot do: it checks form, not truth. A description can pass every rule and still describe the wrong capability. Only routing tests tell you that, which is the third step.

#### The same applies to tools

Everything here applies to the tool descriptions an MCP server exposes, and to the tool definitions in the API track. The model chooses among tools by their descriptions and parameter descriptions. A server with twenty tools that all begin "Manage ..." leaves the model guessing. Fewer, sharply described tools beat many overlapping ones.

**Try it.** Take three descriptions from plugins you use. For each, can you tell what it does, when to use it, and what it is not for? If not, the model cannot either.

## 2
### Overlap: neighbours compete

A plugin rarely ships one skill. It ships several, and your users enable several plugins. Every description sits in the same pool, and the model picks the best match for the request. When two descriptions say nearly the same thing, the choice between them is close to arbitrary, and the result is that some requests go to the wrong skill and some go to neither because the model hesitates. The second diagram node is a pair of skills pulling at one request.

You can measure the risk cheaply. Take each description's **key terms** (the meaningful words, minus filler like "use when asked"), and compare the sets. The second lab task does that with **Jaccard similarity**: the size of the shared set divided by the size of the combined set. Two descriptions with no shared terms score 0; identical ones score 1. In the lab data, `review` ("review a diff for real bugs ... review changes or a pull request") and `pr-summary` ("summarize a pull request for reviewers ... describe or summarize a pull request") share "pull" and "request", and the function reports them as the closest pair. That is a real signal: a request like "look at my pull request" could plausibly go to either.

#### What to do about an overlap

- **Narrow the triggers.** Make each description name its own situation. Review is about correctness of a diff; summary is about explaining a pull request to reviewers.
- **Name the boundary.** Add "Not for ..., use X instead". It costs a few tokens and removes the most common confusion.
- **Merge them.** If you cannot say what distinguishes the two, they are one skill with two modes, and one description plus a body that branches is simpler.
- **Split a greedy one.** A description that lists five unrelated triggers is several skills pretending to be one, and it will steal requests from all its neighbours.

Overlap is not only within your plugin. You cannot see other plugins' descriptions, but you can avoid generic phrases (such as "review", "help", "fix") as the only distinguishing words, and you can namespace your intent with the domain: "Review Terraform plans" overlaps far less than "Review code".

The score is a smoke alarm, not a verdict. A word-overlap measure misses synonyms (it will not notice that "tidy" and "format" are close) and flags harmless shared words. Use it to find pairs worth reading, then read them.

**Try it.** Run `overlaps` over the descriptions of every skill in your plugin. Which pair is highest, and would you merge, narrow or leave it?

## 3
### Test routing before you ship

You cannot tell by reading whether a description routes well. You find out by trying requests. A **routing table** is the cheapest honest test: a list of requests, each with the skill it should trigger, or none. The third diagram node is that table running against the descriptions.

A useful table has three kinds of rows:

- **Should trigger**: the plain phrasing ("review my pull request"), a casual one ("can you look over this diff?"), and one that uses the domain words differently.
- **Near misses**: requests that sound close but belong elsewhere ("summarize this pull request" must not trigger review). These test the boundary.
- **Unrelated**: requests that should trigger nothing ("what is the weather"), which test that the skill is not greedy.

The third lab task builds a deliberately tiny router: it counts how many of a request's key terms appear in each description, picks the best, and returns nothing when the best count is below a minimum or when two skills tie. It is **not** how Claude chooses (a model reads meaning, not word counts), and the lesson does not claim it is. It is a stand-in that makes the testing *habit* concrete: a table of requests, each with an expected answer, run automatically, failing when a description change breaks a row. The check includes ties and a "no match" row, because the cases where nothing should happen are the ones people forget to write.

#### Testing with the real thing

The word-count router catches gross problems offline and in milliseconds. For the real answer, run the table in a session with your plugin enabled and note which skill loaded. Do that by hand while you iterate, and in the evals module of this track you will automate it using the plugin eval runner, whose `tool_used` grader can assert that the skill fired, or did not. Because model behaviour varies, run each row several times and treat a row as passing when it passes consistently.

#### Rules of thumb

- **One change at a time**, since skills compete and widening one affects its neighbours.
- **Record the table with the plugin version.** A description edit is a behaviour change.
- **Add a row for every misroute you meet.** The table becomes your memory of what went wrong.
- **Prefer a few strong rows** over a hundred weak ones.

#### Common mistakes

- **Describing the implementation** ("uses git diff and grep") instead of the situation.
- **No trigger** in the description.
- **Generic words as the only distinguishers.**
- **Never testing near misses.**
- **Editing a description without rerunning the table.**
- **Trusting the offline router as if it were the model.**

#### A worked scenario

Elif's plugin has `review` and `pr-summary`. Users complain that asking "summarize this PR" sometimes starts a full code review. She runs `overlaps` and sees the pair at the top. She rewrites `review` to end with "Not for summaries; use pr-summary." and `pr-summary` to say "Use when asked to describe or summarize a pull request, not to find bugs." She writes a table of twelve requests, four per kind, and runs it by hand in three sessions. Ten rows pass every time; two near misses pass two of three. She adds those two phrasings to the descriptions' trigger words, reruns, and all twelve pass. She commits the table beside the skills with a note of the plugin version, so the next person who edits a description knows what to rerun.
