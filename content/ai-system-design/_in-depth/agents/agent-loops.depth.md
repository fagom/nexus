## Decisions and trade-offs

- **Workflow or agent:** code the path when it is known.
- **Budgets** on steps, tokens, time and money.
- **Autonomy or checkpoints** for approval.

## How it fails

Looping on the same error, drifting from the goal, declaring success falsely, and costs that vary tenfold between similar requests. Small per-step error rates compound: ten steps at 95% succeed about 60% of the time.

## In production

Enforce limits outside the model, verify outcomes with code where possible, persist state so a run can resume, and trace everything. Measure task success, steps and cost per task.
