## What an eval is

Inputs, a runner and a grader. Sources, best first: production transcripts and logs, reported failures, examples written by domain experts, then synthetic variations of those. Start with roughly fifteen to a hundred cases: fewer and one flaky case swings the score; many more and nobody reviews them.

## Case hygiene

One flow per eval. Each case has an id, an input carrying everything the app needs, an expected result or a rubric, and tags. Remove duplicates, include hard and adversarial cases, and keep cases where the right behaviour is to decline or ask.

## Graders

Deterministic first: exact match, contains, regex, parsed JSON equals, tests pass. Model judges for open-ended quality, with a clear rubric and a structured verdict. Always test the grader.
