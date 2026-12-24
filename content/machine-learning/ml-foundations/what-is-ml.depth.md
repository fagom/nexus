## Decisions and trade-offs

- **Rules or learning:** write rules when the logic is known and must be exact; learn when patterns are too many or fuzzy to write down. A rule-based baseline is often the right first version.
- **Model complexity:** a simple model trains quickly, explains itself and fails predictably.
- **What to predict** matters most: the label stands in for the goal, and a poor stand-in is optimised faithfully.

## How it fails

The label does not mean what the business meant, such as predicting clicks and calling it satisfaction. A feature secretly contains the answer. Training data does not represent real users. A model changes behaviour, which changes the data it is next trained on.

## In production

A model is a component that degrades. Plan for monitoring, retraining, a fallback when it is unavailable and a way to turn it off. Log inputs and outputs so decisions can be explained later, and check performance for the groups that could be harmed, not only overall.
