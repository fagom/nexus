## 1
A long document is cut into pieces of a few hundred words with some overlap. An embedding model turns each into a list of numbers that reflects meaning. Store the source and section beside it. Cuts through tables or mid-sentence are a common cause of poor answers.

## 2
The question's vector is compared with every chunk, or an index finds the near ones quickly, and the top few are kept. Similar is not the same as relevant: exact codes and names often need keyword search too. Filter by the user's permissions before retrieving.

## 3
The prompt holds the passages with labels, then the question, with the instruction to answer only from them, cite them and say when they do not contain the answer. Evaluate two things separately: did retrieval find the right passage, and did the answer stick to it.
