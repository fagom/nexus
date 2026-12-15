## 1
A large model might cost 20 times more and take three seconds where you need one. For a narrow task such as classifying tickets, much of its ability is unused.

## 2
Collect 20,000 real tickets, ask the teacher for the label and a short reason, and keep the input distribution close to production. Check the provider's terms on training from outputs.

## 3
Sample and review by hand, drop refusals and malformed outputs and balance rare categories. A hundred wrong labels teach the student to be wrong confidently. Data quality matters more than quantity here.

## 4
Compare both on a held-out set labelled by people, not by the teacher, per category. Measure the cost and latency saved against the quality lost.

## 5
Route by confidence: the student handles 90%, the teacher the unclear rest. New kinds of input appear over time, so sample production and retrain. Watch the escalation rate, since a rise means the inputs have shifted.
