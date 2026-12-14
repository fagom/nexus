## 1
Two summaries can both be good in different words, so exact match and word overlap miss the point. Human review is the standard but too slow for every change. A judge model offers a middle path, if you check it.

## 2
“Which answer is correct and states the refund window?” gives steadier results than “which is better?”. Ask for the reason first and then the verdict. A vague rubric gives scores that move for no clear reason.

## 3
Run each pair twice with the order swapped and keep only consistent verdicts. Penalise length in the rubric, and avoid judging a model with itself. Also keep the judge blind to which system produced each answer.

## 4
Label 100 pairs yourself. If the judge agrees 70% of the time and two people agree 90%, improve the rubric before using its numbers to make decisions. Repeat the check on each new task type.

## 5
A judge upgrade can shift every score without your system changing. Pin its version, keep the labelled set and rerun it whenever anything about the judge changes. Report the judge version next to every score.
