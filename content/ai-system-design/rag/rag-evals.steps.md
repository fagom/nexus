## 1
Fifty to a few hundred cases is a useful start. Include questions whose answer is not in the documents, to check the system admits it. Label the correct passages too, so retrieval can be scored on its own.

## 2
If the right passage is in the top 5 for 70 of 100 questions, the best possible answer rate is about 70%. Fix retrieval first.

## 3
Check that each claim is supported by a cited passage and that the question was actually answered. A faithful answer to the wrong question still fails. A judge model can do this at scale, checked against people.

## 4
A smaller chunk size may raise recall and lower answer quality, so run both stages every time and compare by question type. Keep the previous results for comparison, question by question.

## 5
Real users ask what you did not imagine. Unanswered questions and thumbs down show missing documents as often as model faults. Remove personal data before adding a real question to the set.
