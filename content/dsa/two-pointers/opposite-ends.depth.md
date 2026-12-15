## Real costs and memory

Constant extra space and sequential access from both ends, so it is very fast on arrays. It depends on a property such as sorted order; sorting first costs `O(n log n)` and loses original positions unless you keep them.

## Where it is used

Reversal, palindrome checks, partitioning and matching pairs across sorted data.

## A worked example

Pair sum in a sorted array, `[2, 4, 7, 11, 15]`, target 18:

```python
def pair_sum(a, target):
    i, j = 0, len(a) - 1
    while i < j:
        total = a[i] + a[j]
        if total == target:
            return i, j
        if total < target:
            i += 1          # a[i] is too small for any partner
        else:
            j -= 1          # a[j] is too large for any partner
    return None
```

The pointers see 2 + 15 = 17, which is too small, so the left one advances. Then 4 + 15 = 19 is too large, so the right one retreats. Then 4 + 11 = 15 is small, and 7 + 11 = 18 is the answer. Four comparisons instead of the ten pairs a double loop would test.

The argument for correctness is what matters. When the sum is too small, `a[i]` added to the largest remaining value still falls short, so `a[i]` cannot be part of any answer and dropping it loses nothing. The same reasoning applies at the other end. Every step eliminates one element for good.

## Common mistakes

- Using `<=` in the loop, which pairs an element with itself.
- Applying it to unsorted data. Sorting first costs O(n log n) and destroys the original indexes, so keep pairs of value and index if you need them.
- Moving both pointers after a failed comparison, which can skip the answer.
- Forgetting to skip duplicates when all distinct pairs are wanted.
- For palindromes, comparing before stepping over punctuation, or not normalising case.

## What interviewers probe

Expect to justify why it is safe to discard an element, since that is the difference between knowing the pattern and reciting it. You may be asked to compare with a hash map: the map works on unsorted input in one pass but uses O(n) memory, while two pointers use none and exploit order. Related problems include container with most water, where you move the shorter side because the area is limited by it, reversing a string in place and trapping rain water.

State the cost as O(n) after sorting, O(1) extra space, and mention what you would do if the array did not fit in memory: external sort, then stream from both ends.

## Check yourself

**Why does moving the taller wall never help in container with most water?** The width shrinks and the height is still capped by the shorter wall, so the area cannot grow. Only moving the shorter one has a chance.

## Practice problems

Work these in order; each changes one thing about the pattern.

1. **Valid palindrome.** Move both ends inwards, skipping anything that is not a letter or digit, and compare in lower case. The catch is the inner skipping loops: they must also check `i < j`, or a string of punctuation walks off the end.
2. **Two sum on a sorted array.** The worked example above. Say aloud which element each move rules out, and why it can never be needed again.
3. **Squares of a sorted array.** Negative numbers make large squares at the left end. Compare absolute values at both ends and fill the output from the back, giving O(n) without a sort.
4. **Container with most water.** Area is the width times the shorter wall. Move the shorter side and keep the best area seen.
5. **Trapping rain water.** Keep the highest wall seen from each side. Whichever side has the lower maximum decides the water above its pointer, so it can be added and advanced at once.

For each, test an empty input, a single element, two elements and equal values. State before coding what is true about the range between the pointers: “the answer, if one exists, lies within `i..j`”. If you cannot write that sentence for a problem, two pointers from opposite ends is probably the wrong tool, and a hash map or a sliding window deserves a look instead. Finish by giving time and space, and mention whether the input was allowed to be modified or sorted, since that often decides the approach.
