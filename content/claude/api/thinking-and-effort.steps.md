## 1
### Two controls: thinking and effort

Some questions are answered by recall and some need working out: a proof, a tricky refactor, a plan with constraints. Letting the model **think** before it answers improves results on the second kind, at the price of extra tokens and time. Two request parameters govern this, and the first diagram node is where you set them.

- **`thinking`** decides whether and how the model reasons before replying.
- **`output_config.effort`** sets how thorough the model is overall, covering both the depth of that reasoning and the amount of work it puts into the answer and its tool calls.

#### Adaptive thinking

The current approach is **adaptive thinking**: you send `thinking: {"type": "adaptive"}` and the model decides, request by request, whether it needs to reason and for how long. An easy question gets a quick answer; a hard one gets extended reasoning. This replaces the earlier design in which you set a fixed `budget_tokens` for thinking. The documentation is explicit about the migration: on the newest models (the Fable 5 family, Opus 5.5, Opus 5, Opus 4.8 and 4.7, the Sonnet 5 models), `budget_tokens` is **rejected with a 400 error**, and on Opus 4.6 and Sonnet 4.6 it is deprecated. Older code that sets a budget needs updating, and a request from someone who asks for "a thinking budget" on a current model should be built with adaptive thinking and an effort level.

Model by model, the current rules (as of the documentation this lesson was written against), which the first lab task, `thinking_config`, encodes for three representative models:

- **Claude Opus 5.5 and Fable 5.2**: thinking is always on. Omit the `thinking` parameter or send `{"type": "adaptive"}`. `{"type": "disabled"}` and `{"type": "enabled", "budget_tokens": N}` both return a 400. Effort is how you turn the dial down.
- **Claude Haiku 4.5** and some older models: the older style. `thinking: {"type": "enabled", "budget_tokens": N}` with N at least 1,024 and less than `max_tokens`, or no thinking at all, and no effort setting.
- Other models differ in details, for example the Sonnet 5.5 models do not accept `disabled` and offer a `between_tools` mode instead. Check the model's page; this is exactly the kind of table to keep in configuration and test.

The lab raises `ValueError` for each invalid combination, and that is the point of writing it: a wrapper that rejects `thinking=False` on a model that cannot comply fails in your tests instead of with a 400 in production.

#### Effort

`output_config: {"effort": "low" | "medium" | "high" | "xhigh" | "max"}`. It sits **inside `output_config`**, not at the top level of the request. The levels mean what they say: `low` for quick, cheap, high-volume work (and good for sub-agents and simple routes), `medium` as a balanced setting, `high` for demanding work, `xhigh` for the hardest coding and agentic tasks, `max` when correctness matters more than cost and you have measured that it helps. Lower effort also means fewer and more consolidated tool calls, less preamble and terser replies.

Defaults are not uniform: on many models the default is `high`, on some (Opus 5.5 and Haiku 5.5 among them) it is `medium`, so **set it explicitly** for any route where it matters. Levels are also recalibrated between model generations, so a level that was right on one model is a starting point, not an answer, on the next.

**Try it.** Write `thinking_config` and then list which model strings in your own code base would hit each branch.

## 2
### Thinking blocks: display, billing and replay

When the model reasons, the response includes `thinking` blocks before the answer. How you handle them has three aspects. The second diagram node is the response with its blocks.

#### Display

On the current models the raw chain of thought is never returned. Two display settings control what you see, via `thinking: {"type": "adaptive", "display": ...}`:

- **`"summarized"`**: the block contains a readable summary of the reasoning.
- **`"omitted"`** (the default on current models): the block is present but its `thinking` text is an empty string.

`display` controls **visibility only**. The reasoning happens and is billed identically either way. This default changed from earlier models, where summaries were shown, and it has a visible side effect: if you stream the response to a user and show reasoning, the default looks like a long silence before the answer starts. If you want progress to show, request a summary explicitly. Some models also offer an `updates` display that shows short progress notes between tool calls; check the model's page for availability.

The second lab task, `split_blocks`, separates a response into its thinking strings, its text and the names of tools it called, in order. Note its check: a block with an empty thinking string must still appear in the list. A UI that shows "thinking..." only when there is text would hide the fact that reasoning happened and was paid for.

#### Billing and limits

Thinking tokens are **output tokens**. They are billed as such and they count toward `max_tokens`, so a low `max_tokens` can be consumed by reasoning before any answer text appears, giving a reply that stops early with `stop_reason: "max_tokens"` and no visible answer. When you raise effort or enable thinking, raise `max_tokens` and recheck truncation handling from the first lesson. Hard tasks on the most capable models can run for many minutes in a single request, so use streaming and sensible timeouts for these routes.

#### Replaying thinking blocks

When a conversation continues, especially around **tool calls**, thinking blocks from the assistant's turn must be **passed back unchanged**. The reasoning is part of the state the model uses to continue coherently, and for tool loops the API checks it. The practical rules:

- Append `response.content` as returned; do not rebuild the assistant message from the text.
- Do not edit, reorder or drop thinking blocks from the history you send back.
- Blocks are tied to the model that produced them. If you switch models within a conversation, the new model may be unable to read the old model's blocks, in which case they are dropped (not billed), and which models can read which blocks is documented per model. Design model switches as deliberate events.
- A history-editing check can reject requests whose earlier thinking blocks were altered, depending on the model and account. Append-only histories are safe; edited ones need care.

This is another reason to keep the assistant message intact, the same discipline that the tool-use lesson required for `tool_use` blocks.

**Try it.** Write `split_blocks` and run it on a response with two tool calls. What would a user-facing UI show while the tools run?

## 3
### Choosing a level by measurement

Everyone has an opinion about how much a model should think. The honest answer is "it depends on your task, and you can measure it." The third diagram node is the table of results you build. The documentation's guidance is consistent with how teams find the right setting in practice.

#### What the trade looks like

Raising effort generally increases quality on hard problems, increases token use (so cost and latency), and does little for easy ones. Coding and long-horizon agentic work respond strongly. Chat, classification and high-volume or latency-sensitive routes often do as well at `low` or `medium`. At the top of the range the gains flatten: `max` earns its cost only on tasks where measurement shows headroom at the level below. On the very newest, most capable models, lower efforts often match what earlier-generation models managed at high effort, which is a reason to test a stronger model at lower effort before building a cascade of different models; one model also means one cache namespace.

#### The procedure

1. **Define the task and a quality metric** that you can compute (pass rate on tests, exact-match accuracy, a grader's score).
2. **Assemble a representative set** of inputs, at least dozens, including hard cases.
3. **Run every candidate level** (and, if relevant, candidate models) on the same set, recording quality, tokens, cost and latency per level.
4. **Pick the cheapest level that meets your bar.** That is the third lab task, `choose_effort`: filter to levels meeting the quality bar, take the lowest cost, break ties toward lower effort, and return `None` when no level meets it, which is itself an important result (the task needs a different model, prompt or tool, not more thinking).
5. **Set it per route**, not globally. A product usually has easy and hard routes, and one default for both wastes money or quality.
6. **Re-run when anything changes**: the model, the prompt, the tools or the traffic mix.

Judge **cost per completed task**, not per request. A low effort that needs two retries or a human correction may cost more overall than a higher effort that succeeds first time.

#### Related controls

- **`max_tokens`** must leave room for thinking plus the answer.
- **Task budgets and turn limits** bound agents regardless of effort.
- **Prompting** still matters. Newer models often need less prescriptive prompts, and prompts that told earlier models to "think step by step" can be too heavy-handed now; an instruction about *what a good answer looks like* usually serves better than instructions about *how to reason*.
- **Per-message effort** is available in beta on some models, letting you change effort mid-conversation without invalidating the cache, which matters for long agent sessions.
- **Fast mode** exists on certain models: the same model at higher output speed and a premium price, a latency option rather than a quality one.

#### Common mistakes

- **Setting `budget_tokens`** on models that reject it.
- **Disabling thinking** on a model that does not allow it.
- **Leaving effort at an unknown default** and being surprised by cost.
- **Raising effort globally** instead of per route.
- **Reading an empty thinking block as "no reasoning happened".**
- **Rebuilding assistant messages without the thinking blocks.**
- **Forgetting that thinking counts toward `max_tokens`.**
- **Choosing by feel** instead of by an eval.

**Try it.** Do the harder task, `choose_effort`, then change the bar from 0.85 to 0.91. What does the answer tell you about whether to pay for `max`?

#### A worked scenario: two routes, two settings

Ines's product has two features on the same model: a chat answer for quick questions and a "review my pull request" button. The first version used the default effort for both. Ines builds an eval for each route. For chat, forty real questions with a rubric-based grader: accuracy is 0.86 at medium and 0.88 at high, but the median reply takes twice as long and costs about 1.8 times as much at high, and the product's bar is 0.85. She sets chat to medium, and later tries low, which scores 0.78 and fails the bar. For pull-request review, thirty historical PRs with known bugs: low finds 40% of the bugs, medium 61%, high 74% and xhigh 78% at double the cost of high. The team's bar is 70%, so she picks high, and notes that xhigh buys four points for a lot of tokens. She raises `max_tokens` on the review route after seeing a handful of replies end early because thinking consumed the budget. Both settings, and the evidence for them, live in a short config file reviewed with the code. When a new model arrives, she reruns both evals the same day and finds that medium on the new model now meets the review bar, which halves the cost of that route. The decision rule did not change; the measurements did.

#### Questions people ask at this point

**Can I see the reasoning?** You can request a summary with `display: "summarized"`; the raw chain of thought is not exposed on current models.

**Does thinking make answers longer?** Not necessarily. Effort changes reply length less than people expect; control length in the prompt.

**Should I tell the model to think step by step?** Usually not on current models; adaptive thinking does that. Describe the goal and the quality bar instead.

**Why did my request fail with a 400 when I set a thinking budget?** The model you chose rejects `budget_tokens`. Use adaptive thinking and effort, or choose a model that supports the old form.

**What about temperature?** Sampling parameters are rejected on newer models and are being removed; do not depend on them.
