## Real costs and memory

An array-backed stack is fast and compact. A linked one allocates per element. The explicit stack lives on the heap, so it can go far deeper than the call stack, and should still be bounded for untrusted input.

## Where it is used

Parsers, undo histories, expression evaluation, depth-first search and the call stack itself.

## A worked example

Balanced brackets:

```python
def valid(s):
    close = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in s:
        if ch in close:
            if not stack or stack.pop() != close[ch]:
                return False
        else:
            stack.append(ch)
    return not stack
```

For `{[()]}`, three openers are pushed and each closer matches the most recent one. For `([)]`, the `)` finds `[` on top and fails, although the counts of each bracket are equal. The last thing opened must be the first closed, which is exactly what a stack models.

A stack also holds work to do later. Depth-first search without recursion pushes nodes to visit. Evaluating `3 4 + 2 *` pushes numbers and, on an operator, pops two and pushes the result. Undo in an editor and the call stack of a program work the same way.

A stack that also answers “what is the minimum” stores pairs of value and the minimum so far, so both `pop` and `min` stay O(1).

## Common mistakes

- Popping an empty stack; a string starting with `)` must be handled.
- Returning true without checking that the stack is empty at the end.
- Using `list.pop(0)`, which is a queue operation and costs O(n).
- Reversing the operand order for subtraction and division.
- Deep recursion where an explicit stack is needed.

## What interviewers probe

Explain why a stack fits: the problem has nesting, or the most recent unfinished item matters first. You may be asked to build a queue from two stacks: push onto one, and when the other is empty move everything across, giving amortised O(1) per operation. Or a basic calculator with precedence, where a stack of pending values and operators delays addition until multiplication has been applied.

Cost is O(1) per push and pop, O(n) memory in the worst case. In Python a list is the right structure; in Java use `ArrayDeque`.

## Check yourself

**How would you report the position of the first error?** Push the index together with the bracket, and on failure or at the end report the offending index.

**Can this be done with a counter instead?** Only with one kind of bracket. With several kinds the order of closing matters, and a counter forgets it.

## Practice problems

1. **Valid parentheses.** Push openers, match closers, require an empty stack at the end.
2. **Min stack.** Store the minimum alongside each value.
3. **Evaluate reverse Polish notation.** Pop the right operand first, then the left.
4. **Simplify a Unix path.** Split on `/`, push names, pop on `..` and ignore `.` and empty parts.
5. **Decode `3[a2[c]]`.** Keep a stack of the string so far and the repeat count; the answer is `accaccacc`.
6. **Basic calculator with + − × ÷.** Push signed terms, apply multiplication and division to the top at once, then sum.
7. **Asteroid collision.** A right-moving asteroid waits on the stack; a left-moving one destroys smaller ones until it meets a larger one.
8. **Queue using two stacks.** Move items across only when the output stack is empty.

In each, ask what is waiting to be completed, and check that the most recent such thing is always the one completed first. That is the test for whether a stack is the right structure.

Test empty input, input that starts with a closer or an operator, and deeply nested input. In Python, note that a recursive solution would hit the depth limit on the last of those while the explicit stack would not, which is a good reason to mention when asked why you chose this form.

## Before you move on

Trace one input by writing the stack after every character. Three lines of that usually reveal a wrong pop order or a missing empty check faster than reading the code again, and it is a clear way to show an interviewer how the solution behaves.

## In one minute

Use a stack when the most recent unfinished thing must be completed first: brackets, nested strings, undo and depth-first search.
