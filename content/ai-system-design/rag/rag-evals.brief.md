### What this is about
When a RAG answer is wrong, was the right document never found, or did the model ignore it? You can only fix it if you measure retrieval and answering separately.

### What you need to know
- A **golden set** lists questions with the documents that should be found.
- **Recall@k**: the share of relevant documents found in the top `k`.
- **MRR**: the average of `1 / position` of the first relevant document.
- **Faithfulness**: whether the answer says only what the context supports. Here checked roughly, through numbers.

### What you'll do
Run the first cell to see `golden` (the truth) and `results` (what was retrieved). Then do both tasks.

## Task 1
Write:
- `recall_at(k)`: the mean over questions of the share of relevant ids in the top `k`.
- `mrr()`: the mean of `1 / position` (from 1) of the first relevant id, 0 if none appears.
- `faithfulness(answer, context)`: split the answer into sentences; return the share whose numbers **all** occur in the context. A sentence with no numbers counts as supported.

## Task 2
Some questions have no answer in the documents, and the right response is to refuse. Write `evaluate(cases)`, each `{"expected": set of ids, "retrieved": list, "refused": bool}`. An empty `expected` means unanswerable.

**Return** `(recall, refusal_accuracy)`: mean recall over answerable cases, and the share of unanswerable ones that were refused. Use `None` where there are no such cases.
