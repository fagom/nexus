## Three questions

1. **What does the function promise?** State it in one sentence.
2. **What is the smallest input**, where the answer is obvious?
3. **How do you build the answer** from the promise applied to something smaller?

If you can answer them, write the code and don't trace every level in your head.

## Cost

Time = number of calls × work per call. Space = maximum depth (plus anything you store).

## Recursion vs iteration

Any recursion can be rewritten with an explicit stack. Do it when depth can reach tens of thousands (a degenerate tree, a long linked list, a large grid). Go grows goroutine stacks, Java throws `StackOverflowError` after some thousands of deep frames, and Python raises `RecursionError` early.

## Where it appears

Trees, graphs (depth-first search), backtracking, divide and conquer, and dynamic programming with memoisation.
