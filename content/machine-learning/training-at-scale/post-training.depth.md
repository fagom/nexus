## Decisions and trade-offs

- **Supervised examples or preferences:** examples teach a format; preferences teach which of two answers is better.
- **Helpfulness against caution:** too cautious refuses legitimate requests.
- **Human or model-generated feedback:** cheaper feedback carries the judge's biases.

## How it fails

The model learns to please: agreeing with the user, writing longer answers, sounding certain. Reward shortcuts raise the score without the quality. Improving one behaviour degrades another. Safety behaviour can be weakened by later fine-tuning.

## In production

Keep a broad regression suite, including refusals that should and should not happen, and run it on every new model version. Do not rely on training alone for safety: enforce permissions and checks outside the model.
