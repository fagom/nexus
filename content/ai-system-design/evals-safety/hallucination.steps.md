## 1
Ask about a policy that does not exist and a model may describe it confidently, with numbers. It predicts likely text, and likely is not the same as true.

## 2
Put the relevant passages in the prompt and instruct the model to use only them. The answer is then only as good as retrieval, so measure that separately. Tell the model what to say when the passages do not answer.

## 3
A retrieval score threshold, or an explicit instruction with examples of refusing, lets the system admit a gap. Track how often it refuses when it should and when it should not.

## 4
Split the answer into claims and check each against the passages with a small model. Catching unsupported sentences costs extra time, worth it for medical or legal answers. Decide what happens on failure: retry, remove the sentence or refuse.

## 5
A link to the exact paragraph lets a person check in seconds. Verify that cited IDs were actually retrieved, since models can invent references too. Showing the source also lets users catch outdated documents.
