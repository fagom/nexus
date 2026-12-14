## 1
The input is `{[()]}(`. Counting brackets is not enough: `([)]` has matching counts but is wrong. What matters is nesting, where the latest opener must be closed first. A stack models exactly that. Function calls, undo history and expression parsing follow the same last-in, first-out order, which is why stacks appear everywhere.

## 2
`{` is an opener, so push it. We cannot judge it yet, since its partner may be far away, with much nested content in between. A Python list is a fine stack: `append` pushes and `pop` removes from the end, both in constant time on average.

## 3
`[` is pushed on top of `{`. From now on `[` must be closed before `{` may be. The stack is, in effect, the list of promises still open, in the order they have to be kept, with the most urgent one on top.

## 4
`(` is pushed, three deep. The maximum depth of the stack is the maximum nesting level, so memory is O(n) in the worst case, for example a string of only openers. That is also the reason very deep recursion can overflow the call stack.

## 5
`)` is a closer. The top is `(`, which matches, so pop it. A small map from closer to opener, `{')': '(', ']': '[', '}': '{'}`, keeps the code to one comparison instead of three branches, and makes adding a new bracket type trivial.

## 6
`]` matches the `[` now on top. If the top had been something else, the string would be invalid at once. Check that the stack is not empty before popping: a string beginning with a closer is the input that crashes careless solutions.

## 7
`}` matches `{`, and the stack is empty again. The first six characters are balanced. An empty stack in the middle of a string is normal and does not mean you are finished, so keep reading until the input ends.

## 8
Another `(` is pushed, and the input ends. Each character was handled once with constant work, so the whole check is O(n) time. A single pass also means it works on a stream, without holding the whole text, only the unmatched openers.

## 9
The stack still holds `(`, so the answer is false. Returning `not stack` covers this case; returning `True` after the loop is the usual mistake. To report where the error is, push positions along with the characters, which is what compilers do to point at the unclosed bracket.
