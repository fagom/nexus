## 1
Twenty cases drawn from real failures and important paths teach more than a thousand generated ones. Each has an input and what counts as correct. Include refusals and tricky inputs, and add a case every time a bug is found in production.

## 2
Check what code can check before asking a model to judge: it is free, fast and repeatable. Was the JSON valid, was the right tool called, does the answer contain the order number? Use a model grader for tone or faithfulness, and verify it against your own judgement.

## 3
Run the set before and after a change and compare. A prompt edit that fixes one case often breaks two others, which you will not see by trying a few by hand. Outputs vary between runs, so look at pass rates and repeat borderline cases.
