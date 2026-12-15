## 1
A pretrained model continues text. Turning it into an assistant takes further training on what good answers look like. The goal is behaviour, since most knowledge was learned earlier. Each stage is evaluated before the next one starts.

## 2
A few tens of thousands of carefully checked conversations set the format and tone. Errors in them are copied faithfully. Coverage of refusals and awkward cases matters as much as quality. Vary the phrasing and topics, or the model learns a narrow style.

## 3
Comparing is easier than writing. Direct preference methods skip the reward model; reinforcement learning with one can go further and is less stable. Keep a held-out set of pairs to see whether preferences were learned.

## 4
Unit tests or a maths checker give an unambiguous reward, which scales far beyond what people can rate. Sandbox these runs, since generated code is untrusted. Cap time and memory for every rollout.

## 5
An agent may edit the test instead of the code, or write long confident answers that a judge prefers. Read transcripts. Keep some checks the training never sees. A sudden jump in reward often means a loophole was found.

## 6
A gain in maths that costs refusal quality or another language is a regression somewhere. Gate on every segment. Compare against the model users have today, not only the last checkpoint.

## 7
Failures seen by real users, with consent and privacy checks, are the best source of new examples. Each fixed failure then stays in the eval set for good. Get permission before using anyone's conversations.
