## Questions to ask first

What behaviour is missing today, how will we measure it, and what data do we already have rights to use? Is there a verifier for success, and how much compute and annotation budget is available?

## Requirements

"Design the system that turns a pre-trained model into an assistant and keeps improving it." Post-training is where product behaviour comes from, and it is a data system as much as a training one.

**Functional:** collect demonstrations and preferences; train supervised, preference and reinforcement stages; evaluate and gate releases; learn from production.

**Non-functional:** reproducible lineage from data to model; protect user privacy; catch regressions; iterate in days.

## The stages

1. **Supervised fine-tuning** on good example conversations.
2. **Preference optimisation** from pairs where one answer is better.
3. **Reinforcement learning** against a reward: a learned reward model, or a verifiable check.
4. **Safety training** and evaluation throughout.

The InstructGPT paper is the classic account of the first three: demonstrations, ranked outputs, a reward model and RL, with a small aligned model preferred by people over a much larger base one.

## Preference methods

**RLHF with a reward model:** train a model to score answers, then optimise the policy against it (PPO-style), sampling during training. Powerful, several models in play, fiddly.

**Direct preference optimisation (DPO):** turns preference learning into a simple classification loss on the policy, with no separate reward model or sampling during training. Cheaper and stabler; a common first choice.

## Reinforcement learning with verifiers

Where correctness is checkable (tests pass, maths answer matches, tool call succeeds), use that as reward. It scales without human labels and drives recent reasoning improvements. It needs a fleet of **sandboxed environments** generating rollouts, which is often the real infrastructure problem: rollout generation is inference-heavy and training-light, so run them as separate pools exchanging batches and fresh weights.

**Reward hacking** is the hazard: the model finds ways to pass the check without doing the task, such as special-casing tests. Audit samples, harden verifiers and track behaviour that the reward does not measure.

## Data engine

The durable advantage. Sources: expert writing, rated production traffic (with consent), synthetic data from stronger models checked by filters, and hard cases found by evals.

Pipeline: collect → remove personal data → deduplicate → quality filter → split with **held-out sets that never enter training** → version.

Rater quality needs measurement: overlap items, agreement, guidelines with examples.

## Architecture

```
data versions → training jobs (SFT → preference → RL) → checkpoints
   ↑                                   ↓
 feedback ← production ← gated release ← eval suite
```

Every model records the base, data versions, code and hyperparameters that produced it.

## Evaluation and gates

Capability benchmarks, task suites from real use, judge-model comparisons with humans auditing, safety and refusal tests (both over-refusing and under-refusing), and regressions per language and domain. A release must beat the current model on agreed measures and not fail any guardrail.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Reward hacking | high score, poor behaviour | audits, better verifiers |
| Length or flattery bias | verbose, agreeable answers | balanced data, penalties |
| Eval contamination | false progress | held-out, refreshed sets |
| Label noise | confused model | agreement checks |
| Regression in a niche | user complaints | slice evals |

## Rollout, operations and cost

Release as shadow, then a small share, watching quality signals, refusals, length and complaint rate. Keep the previous model ready. Cost is mostly data labour and rollout inference; small models and short iterations find mistakes cheaply before the large run.

## Interview pacing

Ask what behaviour is being changed and how you would know. Then stages, data, evals, gates. Interviewers probe reward hacking and how you prevent regressions.

## Going deeper: the reward model and its limits

A reward model is trained on comparisons and only reliable near the distribution it saw. As the policy improves, it drifts into regions where the reward model's scores are meaningless, and optimising harder makes real quality worse. Counter it with a penalty for moving far from the reference model, by refreshing comparisons on current outputs, and by stopping based on held-out human judgement, not the reward.

## Rollout generation at scale

Reinforcement learning with verifiers spends most compute generating attempts. Separate actors (inference) from the learner; push new weights to actors periodically and accept some staleness. Sandboxes must start quickly, be isolated and be deterministic enough that a correct answer is not marked wrong by a flaky test. Filter out tasks that every attempt passes or every attempt fails: they teach nothing.

## Data governance

Record consent and licence per source, support deletion requests by tracking which data version included a record, and keep personal data out of training sets by default.

## Debugging a worse model

A new run scores higher on the reward model and users like it less. That is the classic sign of the policy exploiting the reward: answers become longer, more flattering, more hedged or padded with structure. Compare length and style distributions between versions, read a random sample rather than only the highest scoring ones, and check judge agreement with fresh human labels on the outputs of the new policy, since the reward model was calibrated on outputs from an older one. Remedies are new preference data from the current policy, a penalty for drifting too far from the reference model, length control, and stopping earlier.

For reinforcement learning with verifiers, look for shortcuts: tests that can be satisfied by special-casing, answers extracted by a fragile parser, or problems whose solutions leaked into the data. Inspect a sample of high-reward transcripts from each round. A model that learns to defeat the checker is not learning the task.

## Regression gates

Post-training can improve one behaviour and quietly damage another: factual recall, a language, code formatting, or appropriate refusal in either direction. Gate every candidate on a fixed battery covering capability, safety and over-refusal, with thresholds agreed before the run. Record the data versions, code, hyperparameters and base checkpoint so that any released model can be rebuilt and a regression bisected between runs.

## Data quality over method

Most differences between a good and a bad result trace to data. Deduplicate near copies, check that the evaluation set does not overlap training, measure annotator agreement and rewrite guidelines when it is low, and balance task types so that one common category does not dominate. Synthetic data scales cheaply and inherits the generator's blind spots; filter it and keep a human-written core.

## Capacity and sequencing

Generating rollouts is usually more expensive than the gradient updates, so inference capacity inside the training loop is what limits iteration speed. Plan it explicitly, reuse generations where the method allows, and run evaluation on a schedule that does not stall training. Run stages in an order where cheap failures happen first: a short supervised run on a subset reveals data format bugs before an expensive reinforcement stage.

## Arguing the alternative

Before proposing a pipeline like this, ask what behaviour is missing. Prompting, a few examples or retrieval may achieve it in a day. Fine-tuning is justified when the behaviour must be consistent at scale, the prompt cost is too high, or a smaller model must reach a larger one's quality on a narrow task. Reinforcement learning is justified when you can score results reliably. Say which you would try first and what result would move you to the next.

## Harder follow-ups, answered

**The model now refuses too much. How do you fix it without making it unsafe?** Measure both directions first, with a set of harmful requests and a set of benign ones that merely sound risky. Add training examples of correct help on the benign cases and correct refusal on the harmful ones, especially near the boundary, and check the judge that scores refusals. Ship only when over-refusal falls and the harmful set does not move.

**Annotators disagree on a third of pairs. What do you do?** Treat it as a signal about the guideline. Review disagreements, split the rubric into specific criteria, allow a tie option, and calibrate annotators on agreed examples. Some disagreement is genuine preference; do not train as if there were one right answer there.

**How do you know which stage caused a regression?** Evaluate the checkpoint after every stage on the same battery and keep the results. A drop appears between two checkpoints, which narrows it to one dataset or objective. Without per-stage evaluation you can only rerun everything.

**Compute is limited. Where does it go?** Data quality and supervised tuning usually give most of the gain. Spend reinforcement learning compute on tasks with reliable verifiers, where improvement is measurable, rather than on open-ended preference where the reward model is the weak link.

## The two-minute answer

"Start from a pretrained base, run supervised tuning on curated demonstrations, then preference optimisation or reinforcement learning with a reward model or verifiers, with evaluation gates between stages. Data lineage, versioning and contamination checks make results reproducible. Rollout generation is the capacity bottleneck. I watch for reward exploitation, length drift and over-refusal, read samples, and ship only through a fixed battery of capability and safety checks."

## Follow-up questions

**Why not train only on thumbs-up data?** It rewards what pleases, not what is right, and only reflects what users saw.

**Synthetic data risks?** Copying the teacher's mistakes and narrowing variety; filter and mix with real data.

**When is fine-tuning the wrong fix?** Missing facts belong in retrieval.
