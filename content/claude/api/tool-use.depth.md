## Tools are the agent's interface to the world

An agent is a loop around a model and a set of tools; the quality of the tools often matters more than the choice of model. A good tool set is small, orthogonal, well described, and returns results that move the task forward. Designing it resembles designing a public API for a very literal, very fast, occasionally confused client. Names must be self-explanatory, descriptions must say when to use the tool, inputs must be few and typed, outputs must be concise and unambiguous, errors must say what to do next. Teams that treat tool design as API design, with review and tests, see large gains without changing the model.

## Granularity and ergonomics

Too fine-grained (one tool per REST endpoint) and the model burns turns and context stitching calls together. Too coarse (one `do_everything(command)` tool) and you lose validation, permissioning and clear descriptions. A good middle: tools correspond to user-level actions ("find customer", "refund order"), with parameters that match how the model thinks about the task rather than how your database is shaped. Consolidate chatty sequences into one tool that returns the useful aggregate. Return identifiers the next call needs. Let list tools accept filters so the model does not need to read everything.

## Safety architecture

The model's output is untrusted, however well aligned the model is. The core defences are structural and belong in code: the authenticated principal comes from the session, never from model arguments; every tool enforces authorization; write tools are separated from read tools; destructive actions require confirmation, and idempotency keys protect against repeats; allow lists constrain paths, hosts and commands; and results are bounded in size. For agents that read untrusted content (web, email, tickets), assume prompt injection will occur and ensure that nothing reachable from that session can both read secrets and send them out. A human in the loop is a feature, not a failure.

## Observability

Log every tool call with the request id, tool name, arguments, result size, duration, error flag and the session or user. These logs answer most production questions: why did the agent do that, which tool is slow, which description confuses the model, how often do arguments fail validation. They also become test cases: a real conversation that went wrong, replayed with a fix, is the most valuable regression test you will have. The evals module shows how to turn these traces into graders.

## Cost and context

Every tool definition is sent with every request, and every tool result stays in the history until you remove it. Large schemas and verbose results are therefore recurring costs. Keep definitions tight, trim results to what is needed, paginate, and consider clearing old tool results from context once they have been used (a later lesson on context management). Prompt caching helps with the definitions, because they sit at the start of the prefix and rarely change, as long as you keep their order and content stable.

## Decisions and trade-offs

Tool runner versus manual loop: less code and built-in hooks versus full control and no beta dependency. Strict mode versus plain: guaranteed shape versus the schema limits that strict mode imposes. Forced tool choice versus auto with prompting: determinism versus compatibility with models that reject forcing. Many specialised tools versus few general ones: accuracy per call versus selection difficulty and context cost. Executing parallel calls concurrently versus sequentially: latency versus safety when calls interact.

## How it fails

Tool-using systems fail through ambiguous descriptions (wrong tool chosen), overlapping tools, missing or mismatched result ids, results split across messages, exceptions that abort the loop, unbounded loops, arguments used without validation, authorization decided by the model, oversized results, unlogged side effects, and prompt injection through tool results. They also fail silently: a tool that returns plausible but wrong data produces confident wrong answers, which is why tool outputs need their own tests.

## In production

Teams keep tool definitions in code with tests that lint them and exercise each tool with valid and invalid inputs, inject the principal server-side, gate side effects, log every call, cap loop length and spend, and maintain an eval set of conversations covering each tool's triggers and the near-misses where a tool should not be called.

## Interview angles

- "Walk me through a tool call." The model returns `tool_use` with an id and input; the client runs it, appends the assistant content, and sends one user message of `tool_result` blocks keyed by `tool_use_id`; repeat until `end_turn`.
- "What do you do when a tool fails?" Return `is_error` with an actionable message so the model can adapt; do not crash the loop.
- "How do you secure tool use?" Server-side identity, least privilege, authorization in the tool, validation of arguments, allow lists, human approval for side effects, bounded results and logging.
- "Why is a schema not enough?" It guides shape but not meaning or authorization, and without strict mode shape can still be wrong.
- "How would you improve tool selection accuracy?" Better descriptions with explicit triggers, fewer overlapping tools, enums, and an eval set of should-call and should-not-call cases.
