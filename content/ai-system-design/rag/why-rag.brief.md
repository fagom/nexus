### What this is about
A model only knows what it was trained on, so asked about your refund policy it guesses, confidently. **Retrieval-augmented generation (RAG)** looks up the real text and puts it in the prompt. You build the smallest possible version.

### What you need to know
- **Retrieval** finds the relevant text; **generation** answers using it.
- Messages are `(role, text)` pairs; a `system` message carries instructions and facts.
- Real documents change over time and disagree, so you need a rule for which one wins.

### What you'll do
Run the first cell: without the policy the simulated model invents "30 days". Fix that, then handle conflicting facts.

## Task 1
Write `lookup(question)`: return the text in `POLICIES` whose topic appears in the question, or `""`. Match case-insensitively, and let "refund" match the key `refunds`.

Write `answer(model, question)`: send a system message containing the looked-up text, then the question, and return the reply text.

## Task 2
Write `current(facts, today)`, where each fact is `(key, value, valid_from, source_rank)` and dates are `"YYYY-MM-DD"` strings.

**Return** `{key: value}` using, for each key, the fact with the latest `valid_from` that is not after `today`. If two share that date, the **lower** `source_rank` (more trusted) wins. Keys with only future facts are left out.
