# Reading courses: curriculum

Three tracks are reading courses: written lessons with walkthroughs, quizzes, videos and links to the
best articles. Building happens outside the app.

| Course | Status | Size |
|---|---|---|
| Claude, from First Prompt to Production | Written | 31 lessons, 7 modules |
| Claude Code Plugins | Written | 21 lessons, 6 modules |
| AI System Design | Written | 52 lessons, 10 modules |

Every lesson takes 10 to 15 minutes and has one idea, a worked example, at least one interactive block, and
three or more sources. The course page shows when its facts were last checked.

## Claude Code Plugins

For people who finished the *Extending Claude Code* module of the Claude course.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Plugin basics | Beginner | What a plugin is, and when a loose skill is enough · Anatomy: folders and the manifest · Your first plugin, from scaffold to running · Installing, scopes and trust |
| 2 | The components | Beginner to intermediate | Skills in a plugin · Subagents in a plugin · Hooks in a plugin · MCP servers and user settings · Language servers and monitors · Mods |
| 3 | Designing for a model | Intermediate | Descriptions that trigger at the right time · What your plugin costs in context · Where a plugin keeps its state |
| 4 | Safety | Intermediate | What a plugin can do to a machine · Reviewing a plugin before you install it |
| 5 | Shipping | Advanced | Marketplaces, public and private · Versions, updates and dependencies · Debugging a plugin that doesn't load |
| 6 | Proving it works | Advanced | Eval cases with `claude plugin eval` · Graders, and comparing with and without the plugin · Eval gates in CI |

## AI System Design

For engineers who can design an ordinary web service. Modules 1 to 4 suit someone new to AI; 5 to 8 are what
an AI engineer uses every week; 9 and 10 are senior and staff interview depth.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Thinking in AI systems | Beginner | What changes when a component is probabilistic · Prompt, retrieve, fine-tune or don't use AI · A framework for any AI design question · Estimating tokens, latency and cost |
| 2 | How language models work | Beginner | Tokens and embeddings · Attention and the transformer · How a model is trained · Sampling, and why answers vary · Reasoning models and effort |
| 3 | Building on a model API | Beginner to intermediate | Prompts as code · Structured output · Streaming and perceived speed · Prompt caching · Choosing and routing between models |
| 4 | Retrieval | Intermediate | Why retrieval · Parsing and chunking · Vector search · Hybrid search and reranking · Agentic search or a fixed pipeline · Permissions and fresh data · Measuring retrieval |
| 5 | Agents | Intermediate | Workflow or agent · Tools and MCP · Context engineering for long tasks · Memory · Several agents · Durable runs, retries and human approval |
| 6 | Evals and observability | Intermediate to advanced | Error analysis and datasets · Models as judges · Evaluating agents by their steps · Traces, cost and drift in production · Online experiments |
| 7 | Safety and security | Advanced | Hallucination and grounding · Prompt injection · Sandboxes and least privilege · Guardrails, privacy and abuse |
| 8 | Serving models | Advanced | Prefill, decode and the KV cache · Continuous batching · Quantization · Speculative decoding · Prefix-aware routing · Separating prefill from decode · GPU sizing and cost |
| 9 | Adapting models | Advanced | When fine-tuning pays · LoRA and distillation · Reinforcement learning from graders |
| 10 | Whole designs | Staff | A support assistant · Enterprise search over private documents · A coding agent · A deep-research agent · A voice agent · An LLM gateway for a whole company |

Classic machine learning (recommenders, ranking, feature stores, ads, fraud) and training large models are in
a track of their own, Machine Learning System Design, because they answer a different interview. It has 35
step-through lessons with labs.
