## Decisions and trade-offs

- **Prompting, retrieval, then tuning,** in order of cost.
- **Tune for** format, tone, a narrow task or a smaller cheaper model; not for fresh facts.
- **Ownership:** a tuned model is something you maintain.

## How it fails

Tuning without an evaluation, so nobody can tell if it helped. Too little or inconsistent data. The base model is retired and the work must be redone. Other abilities degrade.

## In production

Establish a strong prompt baseline and a test set first. Version data, base model and settings. Estimate the whole cost, including labelling and re-tuning, against the saving, and keep a fallback.
