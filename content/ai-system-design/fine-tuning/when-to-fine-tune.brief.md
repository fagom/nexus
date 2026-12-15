### What this is about
Teams often reach for fine-tuning when a better prompt or retrieval would do. Interviewers test exactly this judgement. You write the decision down as code, then check the money.

### What you need to know
- **Prompting**: cheapest to change; try it first.
- **Retrieval**: for facts that change; training would go stale.
- **Fine-tuning**: for consistent **behaviour** (style, format, a narrow skill) that prompting could not achieve, given enough examples.
- Tuning a small model to replace a large one has an up-front cost and monthly upkeep.

### What you'll do
Run the first cell for three example needs. Then do both tasks.

## Task 1
Write `choose(facts_change, behaviour_gap, prompt_tried, examples)`, returning a string:
1. If the facts change: `"retrieval"`.
2. Else, if there is a behaviour gap **and** prompting was tried **and** there are at least 200 examples: `"fine-tune"`.
3. Otherwise: `"prompting"`.

## Task 2
Write `breakeven(monthly_requests, large_cost, small_cost, tuning_cost, monthly_upkeep)`, costs per request.

Monthly saving `= requests × (large - small) - upkeep`. **Return** the number of whole months (rounded up) until savings cover `tuning_cost`, or `None` if the saving is zero or negative.
