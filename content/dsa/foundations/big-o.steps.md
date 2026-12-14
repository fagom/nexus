## 1
Big-O describes how the number of steps grows with input size, ignoring constant factors. Finding 35 by scanning looks at seven of the eight items. We usually quote the worst case. An O(n) loop over a million items takes well under a second, even in Python.

## 2
Checking all pairs of 1,000 items is about 500,000 comparisons and feels instant. At 100,000 items it is 5 billion and does not finish in a normal time limit. That jump, from fine to hopeless with the same code, is why you estimate growth before writing.

## 3
Each comparison discards half of what is left: 8, 4, 2, 1. So the step count is the number of times n can be halved, about 20 for a million. It only works because the data is sorted; sorting once costs O(n log n) and pays off across many searches.

## 4
In practice, read the constraints first. If n is 200,000, a quadratic idea needs 4 × 10¹⁰ steps, so you must find O(n log n). If n is 15, the problem is inviting you to try all subsets. This narrows the choice of technique before you have thought about the details.

## 5
Two-sum drops from O(n²) to O(n) by remembering earlier values. That is a good trade when memory is available, but say it out loud: a billion-entry set needs tens of gigabytes in Python. Recursion depth n also costs O(n) space, even without any data structure.
