## 1
Say 10 million documents and 50,000 employees. A wrong answer with a citation is bad; showing a salary file to the wrong person is far worse. Ask how fresh answers must be and which sources carry the strictest access rules.

## 2
Each chunk keeps its source, position and allowed groups. Parsing quality matters: a table turned into a jumble of numbers cannot be answered from. When a source changes, re-index only the affected chunks and delete the old ones.

## 3
The permission filter is applied inside the search, not after the model has read the text. Asking a model to ignore forbidden content is not a control. Test it with a user who should see nothing and confirm the search returns nothing.

## 4
Vector and keyword search give about 50 candidates; a reranker reads each with the question and keeps the best few, improving precision at modest cost. Skip it only if measurement shows it adds no gain on your questions.

## 5
Require citations per claim and check that they point to retrieved passages. “I could not find this” is a correct answer and should be measured as one.

## 6
Listen for change events and also reconcile on a schedule. A revoked document that stays searchable for a week is an incident. Track the delay from a source change to the index as a metric with a target.

## 7
Ask the source system, “may this user read these eight documents”, just before generating. It is cheap for a handful and closes the lag. If any check fails, drop that passage and answer from the rest, or say nothing was found.

## 8
Look at parsed chunks by hand for each document type. Most poor answers trace to extraction or chunking, not to the model. Store a link to the page or section, so users can verify against the original.
