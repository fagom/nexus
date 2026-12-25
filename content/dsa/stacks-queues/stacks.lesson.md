---
title: The last one goes first
level: beginner
minutes: 10
summary: "A pile of plates in a canteen. You take only from the top. Why exactly this helps with brackets, with undo, with calculating and with a list that always knows its minimum."
outcomes:
  - Recognise when a stack is the right tool
  - Check brackets, and name the three ways they can be wrong
  - Evaluate an expression with a stack
  - Know the minimum of a stack in O(1)
key_points:
  - A stack remembers what's still open. The latest comes first.
  - If something closes, it must fit the last thing opened.
  - Before taking off, check whether there's anything there. At the end, check whether anything's left.
  - Every recursion can be written with a stack of your own.
references:
  - {kind: article, title: "Bags, Queues, and Stacks", url: "https://algs4.cs.princeton.edu/13stacks/", source: "Sedgewick, Wayne", minutes: 25, why: "Building a stack, and calculating with two stacks after Dijkstra."}
  - {kind: article, title: "Shunting yard algorithm", url: "https://en.wikipedia.org/wiki/Shunting_yard_algorithm", source: Wikipedia, minutes: 12, why: "How 3 + 4 × 2 becomes something that a machine can calculate from left to right."}
  - {kind: docs, title: "VisuAlgo: Stack", url: "https://visualgo.net/en/list", source: VisuAlgo, minutes: 5, why: "Put on and take off, animated."}
interview:
  - q: How do you recognise that a task needs a stack?
    level: beginner
    a: "When something is nested, or when the most recent open thing has to be dealt with first. Brackets, HTML tags, function calls, undo. A second sign is a sentence like for each element, the next larger one, that's a monotonic stack. And if I have a recursion that gets too deep, I replace it with a stack of my own."
  - q: Design a stack that returns its minimum in O(1).
    level: intermediate
    a: "I put with each element the minimum of everything up to it. When putting on it's the smaller of the new one and the previous minimum. When taking off it disappears with it, and beneath is automatically the right earlier minimum. That's O(n) extra memory. It can be saved a bit by only putting the minimum on a second stack when it changes, and there equal values have to be put on too."
---
A canteen. The clean plates lie on a pile. You take the **top** one, and the clean ones are put on **top**. Nobody ever gets to the bottom one while there's something above it.

In Python, a stack is simply a list:

```python
stack = []
stack.append(x)      # put on
stack.pop()          # take off the top one
stack[-1]            # only look
```

All O(1). Why would you want something that can do **less** than a list? Because it answers exactly one question: **what was the last thing that's still open?**

## Brackets

Is `{[()]}` right? And `([)]`?

Every opening bracket is a promise: "I'll be closed". And the **last** promise has to be kept first.

:::slides
title: "Checking {[()]}("
frames:
  - {title: "Three opened", step: 4, text: "The stack contains what's still open. At the top is the one that has to be closed next."}
  - {title: "A ) comes", step: 5, text: "Does it fit the top one? Yes. Both are settled."}
  - {title: "A ] comes", step: 6, text: "Fits the [."}
  - {title: "A } comes", step: 7, text: "Fits. The stack is empty, everything's fine so far."}
  - {title: "One more (", step: 8, text: "A new promise."}
  - {title: "The end", step: 9, text: "**Something's left over.** So it's wrong."}
:::

```python
def balanced(s):
    pairs, stack = {")": "(", "]": "[", "}": "{"}, []
    for ch in s:
        if ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
        else:
            stack.append(ch)
    return not stack
```

There are exactly three ways in which it can go wrong. Whoever forgets one fails the hidden tests:

:::sort
prompt: What kind of mistake is it?
buckets: [Closed without opening, Wrong kind, Left open]
items:
  - {text: "`())`", into: Closed without opening, why: "The stack is empty when the second ) comes. Without `not stack`, pop crashes."}
  - {text: "`([)]`", into: Wrong kind, why: "At the top is [, but a ) comes."}
  - {text: "`((`", into: Left open, why: "Only noticed at the end. Hence `return not stack`."}
:::

:::note
kind: insight
title: With one kind of bracket, a number is enough
text: "If there are only `(` and `)`, count: +1, −1, never below 0, 0 at the end. You need the stack only because it has to remember **which** one is open."
:::

## Calculating

`3 4 + 2 *` means (3 + 4) × 2. This notation needs no brackets and can be read by a machine from left to right:

:::slides
title: "3 4 + 2 *"
frames:
  - title: "Numbers go on the stack"
    text: "3, then 4."
    viz:
      - {type: array, title: "input", values: ["3", "4", "+", "2", "*"], pointers: {i: 1}}
      - {type: stack, items: [3, 4]}
  - title: "+ takes two and puts one back"
    text: "4 and 3 off, 7 on."
    viz:
      - {type: array, title: "input", values: ["3", "4", "+", "2", "*"], pointers: {i: 2}}
      - {type: stack, items: [7], tones: {0: active}}
  - title: "2, then *"
    text: "7 × 2 = **14**. One number remains, that's the result."
    viz:
      - {type: array, title: "input", values: ["3", "4", "+", "2", "*"], pointers: {i: 4}}
      - {type: stack, items: [14], tones: {0: found}}
:::

With minus and divided, the order matters: the first one off is the **right** one. `5 3 −`: first the 3 comes off, then the 5, and 5 − 3 is calculated.

Python itself, Java and WebAssembly work inside like this: their bytecode is instructions for a stack.

:::quiz
questions:
  - q: "You press undo three times, then type something new. What happens to the three undone steps?"
    options: ["They stay on the undo stack", "They're added again", "Nothing", "They're on the redo stack, and it's emptied"]
    answer: 4
    why: "Two stacks. Undo moves from one to the other, redo moves back. After something new, there's no more 'forward', because that future never happened."
  - q: "What happens inside the computer with a recursion that's too deep?"
    options: ["The call stack is full: stack overflow", "It gets slow", "It switches to a queue", "Nothing"]
    answer: 1
    why: "Every open call lies on a stack that has a fixed maximum size. With a stack of your own (a list), you can go as deep as you have memory."
:::

## Always know the minimum

A stack that should also say in O(1) what the **smallest** in it is. Remembering one variable isn't enough: if the minimum's taken off, what's the next one?

Remember with every plate the minimum **up to there**:

```python
class MinStack:
    def __init__(self):
        self.s = []
    def push(self, x):
        low = min(x, self.s[-1][1]) if self.s else x
        self.s.append((x, low))
    def pop(self):
        return self.s.pop()[0]
    def top(self):
        return self.s[-1][0]
    def low(self):
        return self.s[-1][1]
```

What lies below can't change as long as something's on top of it. **So the note stays right.** That's only true for a stack, and that's its strength.

:::cards
title: Stack in daily life
items:
  - {front: "Back button in the browser", back: "Each page on top. Back: take one off."}
  - {front: "`/a/b/../c`, simplify the path", back: "Split by `/`. A name goes on, `..` takes one off, `.` nothing. Result: /a/c."}
  - {front: "`3[a2[c]]` becomes accaccacc", back: "At `[` put number and previous text on. At `]` take off and repeat."}
  - {front: "Depth-first search without recursion", back: "A stack of nodes still to be visited. Comes with the graphs."}
:::

:::video
youtube_id: WTzjTskDFMg
title: "Valid Parentheses - Stack - Leetcode 20 - Python"
channel: NeetCode
minutes: 10
why: "The bracket task as you'd explain it in an interview."
:::

:::think
prompt: |
  An editor should show, in a text with `(` and `)`, the smallest number of brackets that have to be removed so that it's right. For `())(()` for example. And which ones?
answer: |
  Put the **places** of the opening ones on the stack instead of the brackets themselves.

  ```python
  def remove_at(s):
      stack, bad = [], set()
      for i, ch in enumerate(s):
          if ch == "(":
              stack.append(i)
          elif ch == ")":
              if stack:
                  stack.pop()
              else:
                  bad.add(i)           # nobody opened it
      return bad | set(stack)          # what was left open
  ```

  `())(()` : place 2 closes without opening → bad. Place 3 opens, 4 opens, 5 closes the 4. The 3 is left. So {2, 3}, two brackets. What remains is `()()`.

  **Why is that the smallest number?** Every closing one without a partner has to go, however you look at it. And of the opening ones left over, each has nobody behind it who could close it.

  It's worth remembering: on the stack, often it isn't the thing itself that's most useful, but **its place**. With that you can later mark, measure or cut something out.
:::
