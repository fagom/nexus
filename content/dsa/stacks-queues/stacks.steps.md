## 1
### The stack of plates

In a canteen in Pune, clean plates are kept in a spring-loaded stack. A new plate goes on top. When you want a plate, you take the one on top. **You never reach to the bottom**, and nobody can slide one out of the middle without dropping the lot.

So the last plate washed is the first plate used. That ordering has a name: **last in, first out**, or **LIFO.** A **stack** is a data structure with exactly that behaviour and nothing more:

```
push(x)    put x on top
pop()      remove and return the top
peek()     look at the top, without removing it
empty?     is anything there
```

Each of those is O(1). In Python, a plain list is a perfectly good stack: `append` pushes and `pop()` pops, both at the right-hand end.

```python
stack = []
stack.append("(")    # push
stack.append("[")
stack[-1]            # peek  →  '['
stack.pop()          # pop   →  '['
```

### A problem that is secretly a stack

A text editor must tell you whether the brackets in your code are **balanced**. Three kinds of bracket exist, `()`, `[]` and `{}`:

```
{ [ ( ) ] }     balanced
{ [ ( ] ) }     NOT balanced: the ] arrives while ( is still open
( ( )           NOT balanced: one ( is never closed
```

Each opener must be closed by **its own kind**, and in the right **order**: the one opened last must be closed first, like boxes nested inside one another.

### Why counting isn't enough

A first idea is to count: add one for every opener and subtract one for every closer, and check that you end at zero.

```
{ [ ( ] ) }     3 openers, 3 closers  →  zero  →  "balanced"   ✗
```

That's the wrong answer. The count says nothing about **which** bracket is waiting to be closed. We need to remember the pending openers **in order**.

### Look at what the rule says

Walk along the string. When you meet a closer, which opener must it match? Not any of them. **The most recent one that is still open.**

```
{ [ ( ) ] }
      ↑
   this ) must match the ( just before it,
   the latest opener still unclosed
```

*The most recent unclosed thing* is exactly what the top of a stack is. So:

- **When you see an opener, push it**
- **When you see a closer, look at the top.** If it is the matching opener, pop it. Otherwise the string is wrong
- **At the end, the stack must be empty**, since anything left over was never closed

### The code

```python
def is_balanced(s):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack[-1] != pairs[ch]:
                return False
            stack.pop()
    return not stack

is_balanced("{[()]}(")    # False: the last ( is never closed
```

`pairs` maps each closer to the opener it needs. Note `not stack or ...` comes first: **a closer with nothing open** (like `)(`) must be rejected before we peek at an empty stack, which would raise an error.

### The cost

```
each character: one push or one pop, O(1)

time    O(n)
space   O(n)     worst case, all openers: "(((((("
```

### Where stacks turn up

The bracket problem is a gateway. Anything with **nesting**, or "undo the most recent thing", is a stack:

| Where | What is on the stack |
|---|---|
| Undo in an editor | Past actions. Undo pops the latest |
| The browser's Back button | Pages visited |
| Function calls | **The call stack**, from the recursion lesson |
| Evaluating `3 + 4 * 2` | Numbers and operators waiting |
| Matching HTML tags | Open tags |
| Depth-first search | Nodes still to explore |

You have been using a stack all along. Every time a function called itself, a frame was pushed. Every return popped one.

### Reading the picture

The string `{ [ ( ) ] } (` is drawn as seven cells, **and below it an empty stack.** That's the start of the run: nothing is open. Before the next step, trace the first three symbols by hand and predict what the stack will look like after each. Then predict which symbol will be left over at the end.

### What an interviewer will push on

*"Check whether a string of brackets is balanced."* "Use a stack. Push every opener. For a closer, the stack must be non-empty and its top must be the matching opener, which I pop. At the end the stack must be empty. O(n) time, O(n) space."

*"Why not just count?"* "A count loses the order. `([)]` has equal numbers of each, but the closers arrive in the wrong order, and only a stack remembers which opener is pending."

> **New words**
> - **Stack:** a collection where you add and remove only at one end, the top.
> - **LIFO (last in, first out):** the last item added is the first removed.
> - **Push / pop / peek:** add to the top, remove from the top, and look at the top without removing.

### Check yourself

**1. Is `([)]` balanced, and where does the check fail?**
No. When `)` arrives, the top of the stack is `[`, which does not match.

**2. What is the stack's content after processing `{[(` ?**
`{`, `[`, `(` from bottom to top, with `(` on top.

## 2
### The first opener

The first symbol is **`{`.** It is an opener. It is a promise: *somewhere later there must be a `}` to close me.* The way to keep a promise like that is to write it down and put it where you will see it when the time comes.

### The state before

```
i = 0           symbol = '{'
stack: (empty)
```

### The move

An opener needs no checking. It can't be wrong, because nothing has been asked of it yet. **We push it.**

```python
stack.append("{")
```

```
stack (top at right):   [ { ]
```

### What does the stack hold?

This is the idea to be clear about. At every moment, the stack contains **the brackets that have been opened and not yet closed**, in the order in which they were opened:

```
bottom                        top
  │                             │
  oldest unclosed        newest unclosed
```

The top is the bracket that must be closed next. The bottom is the one that will be closed last. **The stack is a to-do list of closing duties, with the most urgent on top.**

### The invariant

As in earlier lessons, one sentence describes the whole algorithm and proves it correct:

> **After processing the first i symbols, the stack holds exactly the openers among them that are still unmatched, oldest at the bottom.** And if any closer so far didn't match, we have already returned False.

Check it for i = 1: the first symbol is `{`, unmatched, and the stack is `[ { ]`. ✓

### Why not just remember the last one?

A natural shortcut: keep a single variable `last_open` instead of a whole stack. For `{ [ ( ) ] }` that fails at the first closer:

```
{ [ ( ) ] }
  last_open = '(' ... then ')' closes it ... what is last_open now?
```

After `(` is closed, the most recent unclosed opener is `[`. **A single variable has forgotten it.** The stack remembers not just the latest opener but all the ones behind it, ready to become "the latest" when it is closed. That is the entire reason we need a data structure.

### How deep can it go?

The stack's height is the **nesting depth.** For `{[()]}` it peaks at 3. For real code it is rarely more than a dozen. For adversarial input like a million opening parentheses it reaches a million, which is why the space is O(n) in the worst case.

```
((((((((((    depth 10
{[({[({[(     depth 9
()()()()()    depth 1 throughout
```

The last line has many brackets and a tiny stack.

### Other things you might push

Brackets are one use. In a longer program, we might push **more than a character.** For example, to report an error that says *"the `(` at line 12 was never closed"*, push the opener together with its position:

```python
stack.append((ch, line_no))
```

The same stack, a richer item. Editors do precisely this to underline the unmatched bracket.

### Trace table

```
 i │ symbol │ action          │ stack after
───┼────────┼─────────────────┼────────────
 0 │   {    │ push            │ {
```

### Reading the picture

The pointer `i` is on the first cell, `{`, **and the stack shows a single item, also `{`, highlighted as the newest.** The rest of the string is untouched. After this you should be able to predict the next two frames completely: two more pushes. State the stack after each, then the first symbol in the string that is a closer.

### What an interviewer will push on

*"What exactly is on your stack at any point?"* "The openers seen so far that haven't been matched yet, in order, with the most recent on top. A closer must match the top."

> **New words**
> - **Opener / closer:** a bracket that begins a group, and one that ends it.
> - **Nesting depth:** how many groups are open at the same time.

### Check yourself

**1. Why can an opener never cause an immediate failure?**
It makes a promise and asks nothing of what came before, so there is nothing for it to mismatch.

**2. Why is one variable remembering the last opener not enough?**
When the latest opener is closed, the previous unclosed one becomes the latest. A single variable has lost it, and a stack still has it.

## 3
### Nested inside

The second symbol is **`[`**, another opener. It goes on top of the `{`.

### The move

```python
stack.append("[")
```

```
before:  [ { ]
after:   [ { [ ]
              ↑ top
```

Now two promises are open. And their order matters: **the `[` is inside the `{`.** So `]` has to arrive before `}`. If a `}` came next, it would be closing the outer bracket while the inner one is still open, which is wrong.

### What nesting looks like

The structure of a balanced string is like a set of boxes, one inside the other, or a set of Russian dolls:

```
{ [ ( ) ] }

{                   }        outer box
  [           ]               inside it
    (       )                  inside that
```

Each pair must be **completely inside** or **completely outside** every other pair. **Pairs that overlap partially are invalid:**

```
( [ ) ]
  └──┘    ] starts inside the ( 
 └───┘    ) ends before the [ closes.  They cross.
```

A stack enforces non-crossing automatically. Since a closer can only close the top, it can never reach past an open inner bracket to close an outer one.

### What the stack is not

It is worth being exact. The stack is not a record of everything seen. **Closed brackets leave it.** So at any point it is a compact summary: only the unresolved part of the past. This is the same thought as the window summary in the previous module: keep only what the future will need.

### Trace table

```
 i │ symbol │ action          │ stack after
───┼────────┼─────────────────┼────────────
 0 │   {    │ push            │ {
 1 │   [    │ push            │ { [
```

### A different bracket language

Once you see the pattern, you can recognise it in disguise. Here are variants that interviewers like, each the same stack with a different rule:

**Only parentheses, find the longest valid run.** Push *indexes* and not symbols. A closer pops an index. The length of the valid stretch is the distance to whatever is now on top:

```python
def longest_valid(s):
    stack, best = [-1], 0           # -1 is a floor marker
    for i, ch in enumerate(s):
        if ch == "(":
            stack.append(i)
        else:
            stack.pop()
            if not stack:
                stack.append(i)     # new floor
            else:
                best = max(best, i - stack[-1])
    return best

longest_valid(")()())")   # 4
```

**Minimum insertions to balance.** Count the unmatched closers (a closer with an empty stack) and the unmatched openers left over at the end. Their sum is the answer.

**Remove the fewest brackets to make it valid.** Push indexes. A matched pair is popped. Whatever indexes remain are the ones to delete.

### Choosing what to push

The three variants show the one real design decision in a stack problem: **what do I push?** The answer changes the algorithm.

| Push | When |
|---|---|
| The character | You only need the type to match |
| **The index** | You need to measure a distance or report a position |
| A pair `(char, position)` | You need both |
| A value (a number) | Evaluating expressions |

### Reading the picture

Two cells are highlighted so far: the `{` is done and the `[` is active, **and the stack shows `{` at the bottom and `[` on top.** Say, aloud, what the stack means: two promises, and which must be kept first. Then predict the third push and write the stack with the new top.

### What an interviewer will push on

*"What's the longest valid parentheses substring?"* "Keep a stack of indexes, starting with −1 as a floor. Push an index for each `(`. For each `)`, pop. If the stack is empty, push the current index as the new floor, otherwise the current length is `i − stack[-1]`."

> **New words**
> - **Non-crossing:** of pairs, being either fully nested or fully disjoint, never partly overlapping.
> - **Floor marker:** a sentinel at the bottom of a stack so it is never empty during the loop.

### Check yourself

**1. After `{[`, what must the next closer be if the string is to be valid?**
`]`, since `[` is on top of the stack.

**2. Why does a stack automatically reject `([)]`?**
When `)` arrives the top is `[`, not `(`. A closer can only match the top, so it can never close an outer bracket across an open inner one.

## 4
### Three deep

The third symbol is **`(`.** Another opener. **Three promises are open**, and the stack is as tall as it will get.

### The move

```
before:  [ { [ ]
after:   [ { [ ( ]
                ↑ top
```

```
 i │ symbol │ action          │ stack after
───┼────────┼─────────────────┼────────────
 0 │   {    │ push            │ {
 1 │   [    │ push            │ { [
 2 │   (    │ push            │ { [ (
```

### Notice what the next symbol will do

The fourth symbol is `)`, which will match the top. Then `]` will match the new top and `}` the one after. **The brackets are going to be closed in the exact reverse of the order in which they were opened**, which is what *last in, first out* means in practice:

```
opened:   {   [   (
closed:   }   ]   )      read right to left
```

If you were to write the closers in the order they must arrive, you would reverse the stack. This is why a stack is also the standard tool for reversing a sequence.

### A free by-product: reversing

```python
def reverse(s):
    stack = list(s)
    out = []
    while stack:
        out.append(stack.pop())
    return "".join(out)

reverse("abc")   # 'cba'
```

Push everything, then pop everything, and the order comes out backwards. You wouldn't write this in practice, since `s[::-1]` is shorter, but it is how you would reverse a linked list's contents or a stream of input.

### Using the stack to produce the answer

A useful variant: **given the openers so far, what are the closers I need to add to finish?** Read the stack from top to bottom and flip each bracket:

```python
def complete(s):
    match = {"(": ")", "[": "]", "{": "}"}
    stack = []
    for ch in s:
        if ch in match:
            stack.append(ch)
        else:
            stack.pop()
    return "".join(match[c] for c in reversed(stack))

complete("{[(")     # ')]}'
```

For `{[(` the answer is `)]}`, which is the stack from the top down with each opener swapped for its closer. It is a nice way of seeing that the stack really is a list of *debts.*

### Space check

Three items on the stack for a six-character string. **In the worst case the stack holds everything**, as in `(((((`. In the best case, `()()()`, it holds one item at a time. So the stack's size depends on the shape of the input, not just its length. Space complexity is **O(n)** in the worst case, and when someone asks for O(1) space with only one kind of bracket, the answer is a counter, because the type doesn't need remembering:

```python
def balanced_parens(s):
    depth = 0
    for ch in s:
        depth += 1 if ch == "(" else -1
        if depth < 0:
            return False
    return depth == 0
```

That's the single-type case. With three types the counter is not enough, as step 1 showed with `([)]`.

### Reading the picture

Three cells are highlighted, `{`, `[` and `(`, **and the stack beside them has three items, with `(` on top.** The remaining symbols are `) ] } (`. Predict the next three frames completely. For each, say which symbol is read, what is on top and what the stack is after. The last symbol in the string, `(`, is the interesting one.

### What an interviewer will push on

*"Can you do the bracket check in O(1) space?"* "With a single bracket type, yes, a counter of the current depth suffices, rejecting if it goes negative and requiring zero at the end. With several types, the order matters and I need a stack, so O(n)."

> **New words**
> - **Pending (unresolved):** waiting for something later in the input to complete it.

### Check yourself

**1. What closers complete the string `[{(` ?**
`)}]`.

**2. When is a counter enough instead of a stack for bracket matching?**
When there is only one kind of bracket, since the type never needs to be remembered.

## 5
### The first closer

The fourth symbol is **`)`.** For the first time, a closer. This is where the stack proves it was worth building.

### The state before

```
i = 3, symbol = ')'
stack:  [ { [ ( ]
                ↑ top
```

### The move

The check has two parts:

```
1. is the stack non-empty?                yes
2. is the top the opener for ')' ?        top = '(',  pairs[')'] = '('   yes
```

Both hold, so this closer **matches.** Pop the top:

```python
stack.pop()
```

```
before:  [ { [ ( ]
after:   [ { [ ]
```

The `(` has been closed, and a promise has been kept.

### The order of the checks

A detail interviewers watch for. **The empty check must come first.** On an input like `)`, the stack is empty and `stack[-1]` raises `IndexError`:

```python
if stack[-1] != pairs[ch]:          # ✗ crashes on ")"
if not stack or stack[-1] != pairs[ch]:   # ✓
```

Python's `or` stops at the first true condition, so when the stack is empty the second condition isn't evaluated. This is another use of short-circuiting.

### Two kinds of failure

A closer can fail in two different ways, and a good error message distinguishes them:

```
")"        the stack is EMPTY:  "unexpected ) with nothing open"
"(]"       the top is WRONG:    "expected ) but found ]"
```

And a third, at the end of the input:

```
"(("       the stack is NOT EMPTY:  "unclosed ( "
```

Compilers report these three separately. They are the three places the code returns False.

### Trace table

```
 i │ symbol │ action                  │ stack after
───┼────────┼─────────────────────────┼────────────
 0 │   {    │ push                    │ {
 1 │   [    │ push                    │ { [
 2 │   (    │ push                    │ { [ (
 3 │   )    │ top is ( → matches, pop │ { [
```

### The pops and pushes balance out

For a valid string, **every push is eventually undone by exactly one pop.** The total number of pushes equals the number of openers, and the total number of pops equals the number of closers. That is the real meaning of "balanced", and it gives a second reason the algorithm is O(n): each symbol causes at most one stack operation.

```
pushes ≤ n,  pops ≤ pushes   →   at most n operations
```

### A related problem: evaluating postfix

The same push-then-pop rhythm evaluates arithmetic in **reverse Polish notation**, where the operator comes after its operands: `3 4 +` means 3 + 4, and `2 3 4 * +` means 2 + 3 × 4.

```python
def eval_rpn(tokens):
    stack = []
    for t in tokens:
        if t in "+-*/":
            b, a = stack.pop(), stack.pop()
            stack.append(
                a + b if t == "+" else a - b if t == "-"
                else a * b if t == "*" else int(a / b))
        else:
            stack.append(int(t))
    return stack[0]

eval_rpn(["2", "3", "4", "*", "+"])   # 14
```

Numbers are pushed. An operator pops the top two, combines them and pushes the result. **Note the order of the pops**: the first pop is the right operand `b`, the second is the left operand `a`. Swapping them breaks subtraction and division.

### Reading the picture

The pointer is on the `)`, marked found, **and the stack has lost its top: it reads `{`, `[` only.** The `(` that was open has been closed by this symbol. Predict the next two symbols completely: `]` and `}`. Each matches the new top, and each shrinks the stack by one.

### What an interviewer will push on

*"Evaluate a reverse Polish expression."* "Scan the tokens. Push numbers. For an operator, pop two operands, the first pop being the right operand, apply the operator and push the result. At the end the stack has one value, the answer."

> **New words**
> - **Reverse Polish notation (postfix):** writing an operator after its operands, so no brackets are needed.
> - **Operand:** a value an operator acts on.

### Check yourself

**1. What happens on the input `)`, and why must the empty-stack check come first?**
It returns False. Peeking at the top of an empty stack would raise an error, so the emptiness is checked before the comparison.

**2. In RPN, which operand is popped first for `5 3 -`?**
The right operand, 3, is popped first, then the left, 5, giving 5 − 3 = 2.

## 6
### Closing the middle

The fifth symbol is **`]`.** The stack is `{ [`, with `[` on top. **A match.**

### The move

```
top = '['      pairs[']'] = '['      match.  pop
```

```
before:  [ { [ ]
after:   [ { ]
```

### Why it is correct to only look at the top

Consider what the algorithm is *not* doing. It doesn't search the stack for a matching opener. It looks at the top, and nothing else. Why is that enough?

**Because if the top isn't the matching opener, no deeper one could be the right answer either.** Suppose `]` arrives and the top is `(`:

```
stack:  [ { [ ( ]          next symbol  ]
                ↑
```

The `[` is in the stack, below the `(`. Could we say "close the `[` now"? That would leave the `(` open **inside** a bracket that has been closed, which is the crossing from step 3. So the string is invalid and the check on the top is exactly the right check. Searching deeper would accept strings that it shouldn't.

### A cost model

Each of the six symbols read so far caused one push or pop. Nothing was ever searched, copied or compared with anything deeper than the top. That's why the loop is O(n): **each step is O(1) and there are n of them.**

### What if the string has other characters?

Real input is source code, with letters and digits in between the brackets. The code handles that gracefully:

```python
for ch in s:
    if ch in "([{":
        stack.append(ch)
    elif ch in pairs:
        ...
```

A character that is neither an opener nor a closer falls through both branches and is ignored. `"foo(bar[1])"` works unchanged. **Be careful about brackets inside strings and comments in a real language**, such as `"("` in quotes, which should be ignored too. That needs a small state machine on top of the stack, and it's a good follow-up to mention.

### Trace table

```
 i │ symbol │ action                  │ stack after
───┼────────┼─────────────────────────┼────────────
 0 │   {    │ push                    │ {
 1 │   [    │ push                    │ { [
 2 │   (    │ push                    │ { [ (
 3 │   )    │ top is ( → match, pop   │ { [
 4 │   ]    │ top is [ → match, pop   │ {
```

### The undo stack

A different use of the same structure, to see how general it is. Think of the Undo button. **Every action is pushed on a stack.** Undo pops the top and reverses it:

```python
class Editor:
    def __init__(self):
        self.text = ""
        self.undo = []

    def type(self, s):
        self.undo.append(self.text)     # remember the state before
        self.text += s

    def undo_last(self):
        if self.undo:
            self.text = self.undo.pop()
```

```
type "ab"    undo: [""]
type "cd"    undo: ["", "ab"]       text: "abcd"
undo         text: "ab"             undo: [""]
```

And redo is a **second stack**: undone states are pushed onto it, and a new action clears it. Two stacks and you have the full behaviour of a text editor's history.

### Reading the picture

The `]` at index 4 is marked found, **and the stack now has only the `{`.** The stack has shrunk in the reverse order that it grew. The remaining symbols are `}` and `(`. Predict the next frame, and then the last one: one of them will make the stack empty and the other will refill it.

### What an interviewer will push on

*"Design the undo and redo of a text editor."* "Two stacks. Each action pushes the previous state onto the undo stack. Undo pops it, saving the current state onto the redo stack. Redo does the reverse. A new edit clears the redo stack, since the future it described no longer exists."

> **New words**
> - **History stack:** a stack of past states used to reverse actions.

### Check yourself

**1. A closer arrives and the top of the stack is a different kind of opener. Why can't the algorithm look further down for a match?**
Closing a deeper bracket would leave the top one open inside it, a crossing, so the string is invalid.

**2. How many stacks does an editor with undo and redo need?**
Two: one for states to undo to, and one for states to redo.

## 7
### The outermost closes

The sixth symbol is **`}`**, which matches the last opener on the stack.

### The move

```
top = '{'      pairs['}'] = '{'      match.  pop
```

```
before:  [ { ]
after:   [ ]          the stack is EMPTY
```

**An empty stack is the signature of a balanced prefix.** At this moment, `{[()]}`, the first six symbols, is a perfectly balanced string. If the string ended here, we would return `True`.

### The state

```
 i │ symbol │ action                  │ stack after
───┼────────┼─────────────────────────┼────────────
 0 │   {    │ push                    │ {
 1 │   [    │ push                    │ { [
 2 │   (    │ push                    │ { [ (
 3 │   )    │ top is ( → match, pop   │ { [
 4 │   ]    │ top is [ → match, pop   │ {
 5 │   }    │ top is { → match, pop   │ (empty)
```

### Reading a balanced string as a tree

The structure we just consumed, `{[()]}`, can be drawn as a tree, and the stack is its depth at every moment:

```
          {  }
            |
          [  ]
            |
          (  )

depth over time:   1  2  3  2  1  0
                   {  [  (  )  ]  }
```

The depth rises with every opener and falls with every closer. **A string is balanced exactly when this line never dips below zero and ends at zero.** That is what the simple counter checks for one bracket type, and the stack extends it to many types.

You can draw it as text:

```
depth
  3 │      ●
  2 │   ●     ●
  1 │ ●           ●
  0 └──────────────────
      {  [  (  )  ]  }
```

### Common shortcuts and their dangers

Some people try to avoid a stack with string tricks, such as repeatedly deleting matched pairs:

```python
def balanced_replace(s):
    while "()" in s or "[]" in s or "{}" in s:
        s = s.replace("()", "").replace("[]", "").replace("{}", "")
    return s == ""
```

It is clever and it works: `{[()]}` becomes `{[]}`, then `{}`, then empty. But **each pass scans the whole string and may remove only one pair**, so the worst case is O(n²). Mention it as an idea if you like, and write the stack.

### Where does the empty stack end the algorithm?

Not here. The string has one more symbol. An empty stack at an intermediate point doesn't mean we're done, it means the prefix so far is balanced. A string like `{}(` has an empty stack after index 1 and still fails. **Only the end of the input decides.**

### Trying to break it

It is a good habit to list the inputs that would break a half-correct solution, because they are the ones an interviewer will use:

```python
assert is_balanced("") is True            # empty is balanced
assert is_balanced("()[]{}") is True
assert is_balanced("([)]") is False       # crossing
assert is_balanced("(") is False          # leftover opener
assert is_balanced(")") is False          # closer on empty
assert is_balanced("((") is False
assert is_balanced("{[()]}") is True
```

The first one surprises people. The empty string has no unmatched brackets, so it is balanced, and the code gives `True` because the stack is empty at the end.

### Reading the picture

The `}` at index 5 is marked found and **the stack is now empty.** Look at the depth line above and find this moment: it is the point where the line comes back to zero. The input has one symbol left, a `(`. Decide what happens: is the stack going to be empty at the end, and what does that mean for the answer?

### What an interviewer will push on

*"What does an empty stack in the middle of the input tell you?"* "That the prefix read so far is balanced. It doesn't mean the whole string is, since more symbols follow, and the final answer is decided by whether the stack is empty after the last symbol."

> **New words**
> - **Balanced prefix:** a beginning part of a string in which every opener has been closed.

### Check yourself

**1. Is the empty string balanced under this algorithm?**
Yes. No brackets are open, the stack stays empty and the function returns True.

**2. Why is the repeated-replace approach O(n²) in the worst case?**
Each pass scans the string and may remove only the innermost pair, so deeply nested input needs about n/2 passes of O(n) each.

## 8
### One last opener

The seventh and last symbol is **`(`.** An opener, pushed onto the empty stack.

### The move

```
before:  [ ]
after:   [ ( ]
```

```
 i │ symbol │ action                  │ stack after
───┼────────┼─────────────────────────┼────────────
 5 │   }    │ match, pop              │ (empty)
 6 │   (    │ push                    │ (
```

The input has ended. **But the stack isn't empty.**

### Waiting for a closer that never comes

This opener made the promise *"someone will close me."* Nobody will. The string finishes and the promise is broken. In compiler terms: **unexpected end of input, one unclosed `(`.**

That is the third failure mode from step 5, and the reason the code ends with:

```python
return not stack
```

`not stack` is `True` when the list is empty and `False` when anything is in it. So this single line says: *valid only if nothing is left unresolved.*

### Which opener was it?

The stack knows more than yes or no. **Its contents are the diagnosis.** If we had pushed `(char, index)`, the leftover tells us exactly where the problem is:

```python
def first_problem(s):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for i, ch in enumerate(s):
        if ch in "([{":
            stack.append((ch, i))
        elif ch in pairs:
            if not stack:
                return f"unexpected {ch} at {i}"
            if stack[-1][0] != pairs[ch]:
                return f"{ch} at {i} does not match {stack[-1][0]} at {stack[-1][1]}"
            stack.pop()
    if stack:
        ch, i = stack[-1]
        return f"{ch} at {i} is never closed"
    return "ok"

first_problem("{[()]}(")    # '( at 6 is never closed'
```

Real compilers and editors do this to place the red squiggle in the right spot.

### The finished code

```python
def is_balanced(s):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack[-1] != pairs[ch]:
                return False
            stack.pop()
    return not stack
```

```
time    each symbol: one push or one pop, O(1)   →  O(n)
space   the stack, at most n items                →  O(n)
```

### The recurring question: what is the loop invariant?

Every stack problem comes down to the same discipline, and this is the template to use on new ones:

```
1. What does the stack hold at any moment?
   (here: unresolved openers, oldest at the bottom)

2. When do I push?
   (an opener)

3. When do I pop, and what must I check first?
   (a closer, after checking non-empty and matching top)

4. What does it mean if the stack isn't empty at the end?
   (unresolved items: failure)
```

If you can answer those four questions for a new problem, the code writes itself.

### Explicit recursion

The summary of this lesson also said *explicit recursion*, so here is that connection. A recursive function uses the call stack. **You can replace it with your own stack**, which avoids the recursion depth limit from the recursion lesson. For example, the depth-first walk of a nested structure:

```python
def flatten(nested):
    out, stack = [], [nested]
    while stack:
        item = stack.pop()
        if isinstance(item, list):
            stack.extend(reversed(item))    # so the first is popped first
        else:
            out.append(item)
    return out

flatten([1, [2, [3, 4]], 5])   # [1, 2, 3, 4, 5]
```

A list is a nested structure, and pushing its children in reverse means they come off in order. This is exactly depth-first search, which you will do again on trees and graphs.

### The whole answer, in one minute

> "Brackets must close in the reverse of the order they were opened, so I use a stack. I push every opener. For a closer, the stack must be non-empty and its top must be the matching opener, which I pop, otherwise it's invalid. At the end the stack must be empty, since anything left was never closed. Each symbol is one push or pop, so O(n) time, and the stack can hold n items, so O(n) space."

### Reading the picture

The last symbol, the `(` at index 6, is marked bad, **and the stack's one item, a `(`, is bad too.** The answer is no. The picture shows exactly what is wrong: an item that is left on the stack when the input has run out. Say in one sentence what the stack's contents mean at this moment, and where in the string you would put the red squiggle.

### What an interviewer will push on

*"How would you report where the error is?"* "Push the index along with the bracket. When a mismatch is found, I can name the offending closer's position and the top's. If the stack isn't empty at the end, the top is the innermost unclosed opener, and its index is where the problem is."

> **New words**
> - **Unresolved:** still waiting for its counterpart at the end of the input.

### Check yourself

**1. What does `is_balanced("(()")` return, and what is the stack at the end?**
False. The stack holds one `(`.

**2. What do you push to be able to report the position of an unclosed bracket?**
A pair of the bracket and its index, instead of the bracket alone.

## 9
### Why this lesson was a stack

You've now seen a stack do one job from start to finish. Here is the picture from above, in full, as a single trace:

```
 i │ symbol │ action                  │ stack after
───┼────────┼─────────────────────────┼────────────
 0 │   {    │ push                    │ {
 1 │   [    │ push                    │ { [
 2 │   (    │ push                    │ { [ (
 3 │   )    │ top is ( → match, pop   │ { [
 4 │   ]    │ top is [ → match, pop   │ {
 5 │   }    │ top is { → match, pop   │ (empty)
 6 │   (    │ push                    │ (
end│        │ stack not empty         │ ✗ invalid
```

### When to think "stack"

Problems with these features want a stack:

- **Matching or nesting**: brackets, tags, quotes
- **"Most recent unresolved thing"**: the last item still open, still waiting, still pending
- **Reversal** of order
- **Undo** or backtracking: "go back to how it was"
- **Evaluating expressions**, including operator precedence
- **Anything recursive** where you'd like to avoid the recursion limit

A good test question to ask of a problem is: **"when something arrives, does it interact with the most recent unresolved item?"** If yes, stack.

### And when not to

The wrong data structure is tempting in two cases.

- **You need the *oldest* unresolved thing, not the newest.** That is first in, first out, a queue. The third lesson of this module
- **You need to look anywhere in the pile**, or the smallest, or a particular key. A stack gives you only the top. Use a heap or a hash map

### Next in the module

The next lesson is a clever variation: **a stack that is kept in sorted order.** It solves *"for each element, find the next larger one"* in O(n), a question that looks as if it needs a nested loop. The trick is to ask what to do with the elements that will never be needed again, and the stack's pops are the answer.

### A design checklist for stack code

Before you write, say these aloud. In an interview, doing so is worth more than the code itself:

```
- what goes on the stack: the item, its index, or both?
- what order does it hold?
- what event pushes, what event pops?
- what is checked before a pop (non-empty, matching)?
- what must be true of the stack at the end?
- space in the worst case: how tall can it get?
```

### Typical bugs

| Bug | Symptom | Fix |
|---|---|---|
| Peek on an empty stack | `IndexError` on `)` | Check `not stack` first |
| Forgetting the end check | `"(("` returns True | `return not stack` |
| Comparing the wrong way round | `"(]"` accepted | `pairs` maps closer to opener |
| Using `pop(0)` | O(n) per pop, a queue not a stack | Pop from the end |
| Mutating while iterating | Skipped elements | Iterate over the input, not the stack |

The fourth is worth remembering. **`list.pop(0)` shifts every element** (from the arrays lesson). Use `pop()` for a stack and `collections.deque` for a queue.

### Test with random input

For a function this small, you can compare against an obviously correct (slow) version:

```python
import random

def brute(s):
    prev = None
    while s != prev:
        prev, s = s, s.replace("()", "").replace("[]", "").replace("{}", "")
    return s == ""

for _ in range(5000):
    s = "".join(random.choice("()[]{}") for _ in range(random.randint(0, 10)))
    assert is_balanced(s) == brute(s), s
```

Short random strings of brackets hit all the odd cases quickly.

### Reading the picture

The final frame: **the last cell is bad and the stack's single item is bad.** There is nothing more to do, and no way to rescue the string by a smarter algorithm: the data is wrong. Check your understanding by appending one symbol to the string that makes it balanced. Then say what the stack would look like after processing it.

### What an interviewer will push on

*"What kinds of problems should make you reach for a stack?"* "Ones where each new item interacts with the most recent unresolved one: matching brackets, undo, expression evaluation, converting recursion to iteration, and the monotonic stack pattern, where I keep unresolved elements in sorted order."

> **New words**
> - **Monotonic stack:** a stack whose items are kept in sorted order, covered in the next lesson.

### Check yourself

**1. What symbol, appended to `{[()]}(`, makes it balanced?**
`)`. It closes the final `(`, and the stack ends empty.

**2. Why is `list.pop(0)` unsuitable for a stack?**
It removes from the front, which shifts every other element and costs O(n). A stack should push and pop at the same end, in O(1).

**3. Name a problem where the oldest unresolved item matters and so a stack is the wrong choice.**
Processing tasks in the order they arrived, such as a print queue. That needs first in, first out, which is a queue.
