## Decisions and trade-offs

- **Data sources:** experts are dear, synthetic data is biased.
- **How many rounds** before release.
- **Gates** that block a regression in safety or core skills.

## In production

Version data, reward models and checkpoints so a behaviour change can be traced. Keep held-out evaluations out of training data, review samples by hand and release gradually.
