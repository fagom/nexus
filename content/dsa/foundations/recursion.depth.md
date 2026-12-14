## Real costs and memory

Each call uses a stack frame, so depth is memory. Stacks are limited: Python stops at about a thousand frames by default, and native threads overflow at some thousands to millions depending on frame and stack size. Most languages here do not eliminate tail calls. Memoisation trades memory for repeated work.

## Where it is used

Parsing, directory and tree traversal and divide-and-conquer. For input whose depth a user controls, such as nested JSON, set a limit or use an explicit stack.

## A worked example

Raising x to the n-th power:

```python
def power(x, n):
    if n == 0:
        return 1
    half = power(x, n // 2)
    return half * half if n % 2 == 0 else half * half * x
```

`power(2, 10)` calls itself with 5, 2, 1 and 0: five calls instead of ten multiplications. For n of a billion it is about 30 calls. Computing `half` once is essential; writing `power(x, n//2) * power(x, n//2)` brings the cost back to O(n).

## How to design one

Decide what the function returns, in a sentence. Find the smallest inputs you can answer directly. Assume it already works for smaller inputs and use that to solve the current one. Check that every path gets closer to a base case.

## The shapes

- **Linear:** one call per level, such as a list sum.
- **Divide and conquer:** halves solved separately, then combined.
- **Tree:** one call per child.
- **Backtracking:** choose, recurse, undo.

## Turning it into a loop

Any recursion can use an explicit stack:

```python
def size(root):
    stack, count = [root] if root else [], 0
    while stack:
        node = stack.pop()
        count += 1
        stack += [c for c in (node.left, node.right) if c]
    return count
```

## Common mistakes

- A missing or unreachable base case.
- Not returning the recursive result, so the function yields `None`.
- Passing a shared list and storing it without copying.
- Recomputing the same subproblem many times.
- A depth proportional to input size in Python.

## What interviewers probe

Draw the call tree for a small input: the number of nodes gives the time and the depth gives the stack space. Merge sort has O(n log n) work and O(log n) depth; a naive Fibonacci has an exponential tree and depth n. Mention that Python has no tail-call optimisation, so deep tail recursion still overflows. Raising the limit with `sys.setrecursionlimit` risks crashing the interpreter, so prefer a loop for unbounded input.

## Check yourself

**What does the call stack hold?** For each unfinished call, its arguments, local variables and where to continue.

**When is recursion clearly the better choice?** When the data is recursive, such as trees or nested structures, and the depth is bounded.

**What makes `lru_cache` fail on a list argument?** Lists cannot be hashed; pass a tuple or an index.

## Practice problems

1. **Factorial and sum of a list.** Identify the base case.
2. **Reverse a string** recursively, then note why slicing makes it quadratic and fix it with indexes.
3. **Fibonacci** plain, memoised and iterative; count the calls for n = 20.
4. **Fast power.**
5. **Flatten a nested list** of arbitrary depth.
6. **Towers of Hanoi.** Move n − 1 aside, move the largest, move n − 1 back: 2ⁿ − 1 moves.
7. **Generate balanced parentheses.** Add an opener while fewer than n, a closer while fewer than the openers.

Trace one of them by writing each call indented under its caller, with its return value. That picture answers most questions about order, memory and cost.

For each solution, say the base case, what gets smaller on each call, and the maximum depth. If depth can reach the size of the input, offer a loop or an explicit stack.

Test the smallest inputs first, since a wrong base case shows there immediately. Then test one size where the answer is known, such as three disks needing seven moves or n = 3 giving five bracket strings.
