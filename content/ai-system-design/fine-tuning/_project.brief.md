### What this is about
Most of a real fine-tuning project is not training. It is making sure the data is safe, the evaluation set stays honest and a new model is released only when it is truly better.

### What you need to know
- Personal data such as card numbers must never enter training data.
- Duplicates and leaked test examples make scores look better than they are.
- A **stable split** decides train or eval from a **hash** of the row, so adding data never moves old rows.
- A release **gate** can require no regression on critical cases.

### What you'll do
Run the first cell for some messy raw rows. Then do the four tasks; each stands on its own.

## Task 1
Write `clean(rows)`, rows being `{"q", "a"}`. Drop a row if:
- the answer is empty
- the question or answer holds 12 or more digits in a run (single spaces allowed, like a card number)
- the question, lower-cased and stripped, was already kept

Keep the rest in order.

## Task 2
Write `split(rows, eval_fraction=0.2)` returning `(train, eval)`. Hash the normalised question with `hashlib.sha256`, turn the first 4 bytes into a number between 0 and 1, and put the row in eval if it is below `eval_fraction`. (Python's built-in `hash` changes between runs, so don't use it.)

## Task 3
Write `decide(base, tuned, critical)`, where `base` and `tuned` map case id to pass or fail.

**Return** `True` only if more cases pass than before **and** no case in `critical` went from pass to fail.

## Task 4
Write `audit(rows, test_prompts)`, rows being `{"prompt", "completion"}`. **Return** the positions to drop:
- an empty prompt or completion
- a prompt that is in `test_prompts`
- a later copy of an earlier prompt and completion

Compare ignoring case and extra spaces.
