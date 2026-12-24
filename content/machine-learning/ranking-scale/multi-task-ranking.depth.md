## Decisions and trade-offs

- **Shared layers or separate:** transfer against tasks interfering.
- **How to combine scores** is a product decision expressed as weights.
- **Calibrate each head.**

## In production

Version the weights and change them through experiments, watching guardrails such as reports and hides. Monitor each task's calibration, since one can degrade unnoticed inside the blend.
