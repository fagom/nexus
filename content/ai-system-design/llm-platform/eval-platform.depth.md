## Decisions and trade-offs

- **Shared platform or per-team scripts.**
- **Run everything on every change or a fast subset** then the full set.
- **Cost** of judge calls.

## In production

Make runs reproducible by versioning dataset, prompt, model and judge. Protect datasets from leaking into training, control access to real user data in them and show per-case differences, not only averages.
