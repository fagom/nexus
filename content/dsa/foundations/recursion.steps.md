## 1
### Which row am I in?

You walk into a dark cinema after the film has started and sit down. **You want to know which row you are in**, and you can't see far enough to count.

You could lean forward and ask the person in front of you: *which row are you in?* They don't know either, so they ask the person in front of them. And so on, down to someone in the front row, who doesn't need to ask anybody. **They say: "one."** The person behind them says "two". The one behind that, "three". And in a moment the answer reaches you.

You have just executed a recursive algorithm. Notice what your part of it was:

> **Ask the person in front, and add one to whatever they say.**

That is all you did. You didn't think about how many people were involved or how they got their answer. **You trusted that they would get it right, and did one small piece of work.** That trust is the whole skill, and it is what this step teaches.

### The same shape, in code

Take a small problem: add up the numbers in `[4, 7, 2]`.

You know how to do it with a loop. Put that aside for a moment and do it the cinema way. **The sum of the whole array is the first number, plus the sum of the rest:**

```
sum of [4, 7, 2]   =   4   +   sum of [7, 2]
```

And *the sum of [7, 2]* is the same question, about a smaller array. Someone else can answer it.

```python
def total(a, i):
    if i == len(a):               # nothing left
        return 0
    return a[i] + total(a, i + 1)  # mine + the rest

total([4, 7, 2], 0)   # 13
```

Instead of making new, shorter arrays, we pass an index `i` saying **where the rest begins.** `total(a, 1)` means the sum of `[7, 2]`.

### Write the contract first

When people find recursion hard, it is almost always for one reason. **They try to follow the calls down in their head**: this calls that, which calls that, which calls... and by the third level they are lost.

Don't. Before writing any code, write one sentence saying what the function returns. This is its **contract**:

> `total(a, i)` returns **the sum of everything in `a` from index i to the end.**

Then write the body **assuming the contract is already true for any smaller input.** You need the sum from `i` onwards. You are allowed to use `total(a, i + 1)`, which by the contract is the sum from `i + 1` onwards. What is missing? **Only `a[i]`.** So:

```
total(a, i)  =  a[i]  +  total(a, i + 1)
```

You wrote that without tracing anything. The person in the cinema didn't trace anything either.

### Three questions

Nearly every recursive function can be written by answering these, in order:

```
1. CONTRACT   What does f(input) return, in one sentence?
2. SMALLER    If someone handed me f(a smaller input),
              what would I do with it?
3. BASE       Which input is so small that I know the
              answer without asking anyone?
```

For `total`:

```
1.  the sum of a[i:]
2.  add a[i] to it
3.  when i is past the end, the sum is 0
```

### Practise on two more

See how little changes. **The largest value from index i onwards:**

```python
def largest(a, i):
    # returns the largest value in a[i:]
    if i == len(a) - 1:                    # one item left
        return a[i]
    return max(a[i], largest(a, i + 1))    # mine vs theirs
```

*If I knew the largest of the rest, the answer is the bigger of that and `a[i]`.*

**How many times a value appears from index i onwards:**

```python
def count(a, i, x):
    # returns how many times x appears in a[i:]
    if i == len(a):
        return 0
    here = 1 if a[i] == x else 0
    return here + count(a, i + 1, x)
```

*If I knew how many are in the rest, I add one if `a[i]` is a match.* Same three questions, same shape.

### Why is the trust justified?

It can feel like cheating to assume the function works while you are still writing it. **It isn't, and the reason is the same as with dominoes.**

- The base case is correct, by itself: the sum of nothing is 0
- **If** the call on 0 elements is right, then the call on 1 element is right, because it adds one number to a correct answer
- **If** the call on 1 is right, the call on 2 is right
- And so on, up to any size

You check the first domino and you check that each knocks over the next. You do not need to watch a thousand dominoes fall. This argument is called **induction**, and a recursive function is that argument written as code.

### When is this better than a loop?

For summing an array, it isn't. **A `for` loop is shorter, faster and uses less memory.** We use it here because it is small enough to see all of.

Recursion earns its place **when the data itself is recursive**: a folder contains folders, a comment has replies which have replies, a tree node has children which are trees. There, the loop version is awkward and the recursive one reads like the definition:

```python
def size(folder):
    return (sum(f.bytes for f in folder.files)
            + sum(size(sub) for sub in folder.folders))
```

### Reading the picture

Two things are drawn. On top, the array 4, 7, 2 with a pointer `i` at index 0. Below, a box labelled **call stack**, containing one entry: `sum(0)`. **The program has just been asked for the sum from index 0.** Before moving to the next step, predict the next entry that will appear on that stack. Then predict the one after.

### What an interviewer will push on

*"Walk me through how you'd write this recursively."* Don't trace calls. State the contract, the recursive step and the base case: "Let f(i) be the sum from index i onwards. That's a[i] plus f(i + 1). When i equals the length it's 0." Interviewers are listening for exactly that structure.

> **New words**
> - **Recursion:** solving a problem by having a function call itself on a smaller version of the problem.
> - **Contract:** a precise statement of what a function returns for a given input.
> - **Base case:** an input small enough to be answered directly, without a recursive call.

### Check yourself

**1. Write the contract and recursive step for counting the characters in a string from index i onwards.**
`length(s, i)` returns the number of characters in `s[i:]`. It is `1 + length(s, i + 1)`, and `0` when `i` is past the end.

**2. You are writing `f(n)` and find yourself mentally expanding `f(n-1)`, then `f(n-2)`. What should you do instead?**
Stop. Assume `f(n-1)` returns what the contract says and ask only what remains to be done to get `f(n)`.

## 2
### Who remembers what?

Think about the cinema again, at the moment the question has reached the third person down. **What are you doing, right then?**

You are waiting. You asked your question and you haven't had an answer, and you must remember that when the answer arrives, *you have to add one to it.* The person in front of you is also waiting, and remembering the same thing. **At that instant, several people are all partway through the same task, each holding their own unfinished piece.**

A computer running a recursive function is in precisely that situation, and this step is about where it keeps all those unfinished pieces.

### A function call needs a place to work

When any function is called, recursive or not, the computer sets aside a small block of memory for it, called a **stack frame.** It holds:

- the **arguments** it was called with
- its **local variables**
- **where to return to** when it finishes

When the function returns, its frame is thrown away.

### Frames pile up

Now, a function that calls another function hasn't finished yet. **So its frame stays, and the new call gets a frame on top of it.** These frames form the **call stack.**

It works like a stack of plates. You add to the top, and only the top one can be taken off.

Watch `total([4, 7, 2], 0)`, one call at a time:

```
① total(0) is called.
   it wants  4 + total(1).  it must wait for total(1)

   ┌──────────────────────┐
   │ total(0)   i=0       │  waiting. will add 4
   └──────────────────────┘


② total(1) is called.
   it wants  7 + total(2).  it must wait too

   ┌──────────────────────┐
   │ total(1)   i=1       │  waiting. will add 7
   ├──────────────────────┤
   │ total(0)   i=0       │  waiting. will add 4
   └──────────────────────┘


③ total(2) is called.
   it wants  2 + total(3).  and it waits

   ┌──────────────────────┐
   │ total(2)   i=2       │  waiting. will add 2   ◀── top
   ├──────────────────────┤
   │ total(1)   i=1       │  waiting. will add 7
   ├──────────────────────┤
   │ total(0)   i=0       │  waiting. will add 4
   └──────────────────────┘
```

**Nothing has been added up yet.** Three calls have been made, three frames exist and not one addition has happened. The whole way down is just asking.

### Each frame has its own i

Look at the three frames and notice that **there are three different variables called `i`**, with the values 0, 1 and 2, all existing at once.

This is the thing that makes recursion work, and it is worth being very clear about. **Each call gets its own copy of its local variables.** When `total(2)` runs with `i = 2`, the `i = 0` belonging to `total(0)` is untouched, sitting in its frame further down, waiting to be used when control comes back.

### See it happen

You don't have to take the diagram on faith. **Add two print statements**, indented by depth:

```python
def total(a, i, depth=0):
    pad = "  " * depth
    print(f"{pad}→ total({i})")
    if i == len(a):
        result = 0
    else:
        result = a[i] + total(a, i + 1, depth + 1)
    print(f"{pad}← total({i}) returns {result}")
    return result

total([4, 7, 2], 0)
```

```
→ total(0)
  → total(1)
    → total(2)
      → total(3)
      ← total(3) returns 0
    ← total(2) returns 2
  ← total(1) returns 9
← total(0) returns 13
```

Read the arrows. **All the `→` lines come first, going deeper. Then all the `←` lines, coming back out, in reverse order.** The first call to start is the last to finish. Printing like this is also the best way to debug a recursive function that is misbehaving.

### Before and after the call

That output reveals something useful. **A recursive function has two moments where it can do work: on the way down, before the recursive call, and on the way back up, after it.** Moving one line changes what the program does:

```python
def down(n):
    if n == 0:
        return
    print(n)          # BEFORE the call
    down(n - 1)

def up(n):
    if n == 0:
        return
    up(n - 1)
    print(n)          # AFTER the call

down(3)   # 3 2 1
up(3)     # 1 2 3
```

Identical, except for where the `print` sits. `down` prints and then descends. `up` descends all the way first, and prints as it unwinds. **This same distinction is the difference between preorder and postorder traversal of a tree**, which you will meet later.

### What it costs

Every frame on the stack is memory in use. **So the space a recursive function needs is proportional to its maximum depth**, the largest number of calls that are unfinished at the same moment.

```
total on 3 items          4 frames at the deepest
total on 1,000 items  1,001 frames              O(n) space

binary search,
recursive, 1 million     ~20 frames              O(log n) space
```

The second example is why depth and size are different things. **Recursive binary search halves the range each call, so it never goes more than about 20 deep.**

The same sum written as a loop uses one frame and two variables: O(1) space. That is the real price of the recursive version.

### Reading the picture

The pointer `i` has moved to index 2, on the value 2, and the call stack now holds three entries: `sum(0)`, `sum(1)`, `sum(2)`. **For each of the three, say what it is waiting for and what it will do when that arrives.** Then answer: how many additions have been performed so far?

### What an interviewer will push on

*"What's the space complexity of your recursive solution?"* This is often asked to catch people who say O(1) because they allocated nothing. "O(d), where d is the maximum recursion depth, because each unfinished call holds a stack frame. Here the depth is n, so O(n)."

> **New words**
> - **Call stack:** the stack of frames for all function calls that have started and not yet returned.
> - **Stack frame:** the memory for one call: its arguments, local variables and return location.
> - **Recursion depth:** the number of nested calls that are unfinished at the same time.

### Check yourself

**1. When `total(2)` is running, what is the value of `i` in `total(0)`?**
Still 0. Each call has its own frame with its own `i`, and `total(0)`'s is unchanged while it waits.

**2. What does this print for `f(3)`? `def f(n): if n == 0: return; f(n-1); print(n)`**
1, 2, 3. The print is after the recursive call, so it happens while the calls unwind.

## 3
### Somebody has to know

Go back to the cinema and change one thing. **Suppose there is no front row.** The seats go on forever, and every single person, when asked which row they are in, turns and asks the person in front.

The question travels forward. And forward. **Nobody ever says "one", so nobody ever answers anybody**, and an ever-growing line of people sits waiting for a reply that will never come.

The front-row person, the one who knows without asking, is the **base case.** Without them, the whole method is just a way of asking a question.

### In the code

For our sum, the base case is the first two lines:

```python
def total(a, i):
    if i == len(a):       # ◀── the base case
        return 0
    return a[i] + total(a, i + 1)
```

When `i` is 3, there are no elements from index 3 onwards in a three-element array. **The sum of nothing is 0. That answer needs no further calls**, and it is the moment the descent stops:

```
┌──────────────────────┐
│ total(3)             │  i == 3. returns 0 immediately   ◀── turns around
├──────────────────────┤
│ total(2)             │  waiting. will add 2
├──────────────────────┤
│ total(1)             │  waiting. will add 7
├──────────────────────┤
│ total(0)             │  waiting. will add 4
└──────────────────────┘
```

This is the deepest the stack will get. From here it only shrinks.

### Leave it out

It is worth seeing the failure once, deliberately, so that you recognise it later:

```python
def total(a, i):
    return a[i] + total(a, i + 1)    # no base case

total([4, 7, 2], 0)
```

```
total(0) → total(1) → total(2) → total(3)
IndexError: list index out of range
```

Here we got lucky: `a[3]` doesn't exist, so it crashed quickly. **Take away the array access and nothing stops it at all:**

```python
def down(n):
    return down(n - 1)

down(5)
```

```
down(5) → down(4) → … → down(0) → down(-1) → … → down(-994)
RecursionError: maximum recursion depth exceeded
```

Every call added a frame, no call ever returned and **the stack ran out of room.** That is a **stack overflow**, the error the step's text warns about. Python calls it `RecursionError`, Java `StackOverflowError`.

### Two conditions, and both are needed

It is tempting to say that the rule is *have a base case.* The full rule has two parts:

1. **There is a base case** that returns without recursing
2. **Every recursive call moves closer to it**

The second one is just as essential. This function has a perfectly good base case:

```python
def count_down(n):
    if n == 0:
        return "done"
    return count_down(n - 2)

count_down(6)   # 6 4 2 0   "done"
count_down(5)   # 5 3 1 -1 -3 …   RecursionError
```

**For an odd n, it jumps straight over 0.** The base case exists and is never reached. The fix is to make the condition catch everything that is small enough:

```python
    if n <= 0:          # not ==
```

That is a good habit generally: **prefer `<=` or `>=` in a base case**, so that overshooting still stops.

### Finding the base case

When you're writing one, ask: **what is the smallest input this function could be given, and what is the answer for it?** The usual suspects:

| The input is | Smallest case | Typical answer |
|---|---|---|
| An index into an array | `i == len(a)`, nothing left | 0 for a sum, `True` for "all valid" |
| A number counting down | `n <= 0` or `n <= 1` | 0 or 1 |
| A string | `s == ""` | 0, or the empty string |
| A tree | `node is None` | 0 for size or height, `None` for a search |
| A range `lo..hi` | `lo > hi`, the range is empty | "not found" |

### What the empty answer should be

The *value* returned by the base case matters too, and there's a simple way to choose it. **It should be the value that changes nothing when combined with the rest.**

```python
def total(a, i):              # combining with +
    if i == len(a): return 0  # x + 0 = x

def product(a, i):            # combining with ×
    if i == len(a): return 1  # x × 1 = x
    return a[i] * product(a, i + 1)
```

If `product` returned 0 at the bottom, **every answer it ever gave would be 0**, since everything is multiplied by it on the way up. That is a bug that runs perfectly and is always wrong.

### Sometimes there are several

A function can need more than one. Fibonacci, where each number is the sum of the previous two, needs two, because its recursive step reaches back two places:

```python
def fib(n):
    if n == 0:
        return 0
    if n == 1:
        return 1
    return fib(n - 1) + fib(n - 2)
```

With only `n == 0`, then `fib(1)` would call `fib(-1)` and never stop. **Check that every possible path downward lands on a base case.**

### Test it first

A practical habit: **the first two inputs you try on a new recursive function should be the base case itself, and the input one step above it.**

```python
assert total([], 0) == 0       # base case alone
assert total([5], 0) == 5      # one recursive step
assert total([4, 7, 2], 0) == 13
```

If the first two work, the induction argument from step 1 gives you considerable confidence about the rest.

### Reading the picture

The stack now has four entries, and the top one reads **`sum(3) → 0`, marked found.** That is the only frame so far that has produced an answer. **Point at it and say why it didn't need to add a fifth frame.** Then predict which frame disappears next, and what number it will pass down to the one beneath.

### What an interviewer will push on

*"How do you know your recursion terminates?"* Give both halves: "The base case is i equal to the length, and every call increases i by one, so after at most n calls it's reached." Naming the quantity that shrinks, and why it must hit the base case, is a complete answer.

> **New words**
> - **Base case:** the condition under which a recursive function returns without calling itself.
> - **Stack overflow:** failure caused by nesting more calls than the call stack has room for.
> - **Termination:** the property that a function is guaranteed to finish.

### Check yourself

**1. `def f(n): return 0 if n == 1 else 1 + f(n // 2)`. What happens on `f(0)`?**
It never terminates: `0 // 2` is 0, so it calls itself with 0 forever and overflows. The base case should be `n <= 1`.

**2. What should the base case of a recursive function that finds the product of a list return for an empty list?**
1, because multiplying by 1 leaves the rest of the product unchanged. Returning 0 would make every result 0.

## 4
### Now the answers come back

The front-row person has said "one". **Watch what happens next, because this half is where all the actual work is done.**

The second person, who had been waiting, now has what they needed. They add one, say "two" and are finished. They can stop thinking about it. That releases the third person, who says "three". **Each answer unlocks the person behind**, and the answer grows as it travels back to you.

This is called **unwinding**, and in our sum it is where every single addition happens.

### Frame by frame

We left `total([4, 7, 2], 0)` at its deepest point. Take it from there, slowly:

```
① total(3) returns 0. its frame is removed.

   ┌──────────────────────────────┐
   │ total(2)   2 + [waiting]     │   ◀── receives 0
   ├──────────────────────────────┤
   │ total(1)   7 + [waiting]     │
   ├──────────────────────────────┤
   │ total(0)   4 + [waiting]     │
   └──────────────────────────────┘


② total(2) can finish:  2 + 0 = 2.  its frame is removed.

   ┌──────────────────────────────┐
   │ total(1)   7 + [waiting]     │   ◀── receives 2
   ├──────────────────────────────┤
   │ total(0)   4 + [waiting]     │
   └──────────────────────────────┘


③ total(1) can finish:  7 + 2 = 9.  its frame is removed.

   ┌──────────────────────────────┐
   │ total(0)   4 + [waiting]     │   ◀── receives 9
   └──────────────────────────────┘


④ total(0) can finish:  4 + 9 = 13.  its frame is removed.

   (empty)                               answer: 13
```

Notice the order of the additions: **2 first, then 7, then 4.** Right to left, the reverse of the array, because the last call made is the first to finish. *Last in, first out*, which is what makes it a stack.

### Or write it as algebra

The same execution, on paper, is substitution. It can be a helpful second view:

```
total(0)
= 4 + total(1)
= 4 + (7 + total(2))
= 4 + (7 + (2 + total(3)))
= 4 + (7 + (2 + 0))         ← bottom reached
= 4 + (7 + 2)               ← unwinding
= 4 + 9
= 13
```

The expression gets wider on the way down and collapses on the way up. **The widest line is the moment the stack is deepest.**

### When the stack is too small

Now the callout on this step, which is a practical limit that will bite you in an interview if you don't know it. **Python stops at about 1,000 frames by default.**

```python
total(list(range(10_000)), 0)
# RecursionError: maximum recursion depth exceeded
```

There is nothing wrong with that function. It has a correct base case and it moves towards it. **It simply needs 10,001 frames, and Python allows about 1,000.** Other languages allow more, commonly somewhere in the thousands to tens of thousands, and all of them have a limit.

So, before writing a recursive solution, **ask how deep it can go:**

| Recursing over | Depth | Safe in Python? |
|---|---|---|
| An array, one element per call | n | **Only for n below ~1,000** |
| Halving the input | log₂ n, ~30 for a billion | **Yes** |
| A balanced tree | ~log n | **Yes** |
| A tree that is really a long chain | n | **No** |
| Cells of a 500 × 500 grid, flood fill | up to 250,000 | **No** |

### The quick fix, and why it is weak

You will see this in other people's solutions:

```python
import sys
sys.setrecursionlimit(1_000_000)
```

It raises Python's counter. **It doesn't create more actual stack memory**, so for a deep enough input the process crashes outright, without even a Python error. It's acceptable in a contest. In production code, or as your considered answer in an interview, it isn't.

### The real fix: your own stack

The call stack is just a stack. **You can keep one yourself, in an ordinary list, which lives in the heap and can grow to millions of entries.** The summary of the advice: for deep inputs, use a loop with your own stack.

For our sum, the translation shows the idea clearly:

```python
def total(a):
    stack = []
    for x in a:                # the way down:
        stack.append(x)        # remember what to add
    result = 0                 # the base case
    while stack:               # the way back up:
        result += stack.pop()  # add, last in first out
    return result
```

The first loop is the descent, the second is the unwinding. **It performs the same additions in the same order, with no recursion at all.**

(For a sum you wouldn't need the stack either, just a running total. The technique matters for trees and graphs, where you do.)

A more realistic one, walking nested folders of any depth:

```python
def size(root):
    total, stack = 0, [root]
    while stack:
        folder = stack.pop()
        total += sum(f.bytes for f in folder.files)
        stack.extend(folder.folders)   # to do later
    return total
```

*Keep a list of folders still to visit. Take one, do its work and add its children to the list.* This pattern is **depth-first search**, and you will write it many times in the graphs module.

### Choosing

| | **Recursion** | **Loop + own stack** |
|---|---|---|
| Readability for trees | **Excellent** | Fine |
| Limited by | The call stack | **Available memory** |
| Work after the children finish | **Natural** | Fiddly |
| Debugging | Stack traces help | You inspect your list |
| Use when | Depth is small or logarithmic | **Depth can be large** |

A good default in an interview: **write the recursive version, state its depth and offer the iterative one if the input can be deep.**

### Reading the picture

The stack has shrunk to two entries. **The top one reads `sum(1) → 9`, marked found: it has just computed 7 + 2.** The 7 and the 2 in the array are highlighted, since both are now accounted for. Only `sum(0)` remains below it. **Do the last step yourself: what does `sum(0)` compute, and what does the picture look like afterwards?**

### What an interviewer will push on

*"What happens if this input has a million elements?"* "The recursion depth is n, so it would overflow the call stack, in Python at around a thousand. I'd rewrite it as a loop with an explicit stack, which is limited by heap memory instead. Time complexity stays the same."

> **New words**
> - **Unwinding:** the phase in which nested calls return, one by one, each completing its remaining work.
> - **Explicit stack:** a stack data structure managed by your code in place of the call stack.
> - **Heap:** the large region of memory from which ordinary objects are allocated.

### Check yourself

**1. In `total([10, 20, 30], 0)`, which addition happens first?**
30 + 0. The deepest call that does an addition finishes first, so the last element is added first.

**2. You have a recursive flood fill that works on a 20 × 20 grid and crashes on 1,000 × 1,000. Why, and what do you change?**
The recursion can nest once per cell, up to a million deep, which overflows the call stack. Replace the recursion with a loop over an explicit stack or a queue.

## 5
### Four seconds, then four days

Fibonacci numbers: 0, 1, 1, 2, 3, 5, 8, 13. Each is the sum of the two before it. **The recursive version is perhaps the most natural function you will ever write**, a direct transcription of the definition:

```python
def fib(n):
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)
```

Contract, recursive step, base case. It is correct. Now run it:

```
fib(20)    instant
fib(30)    a fraction of a second
fib(35)    a few seconds
fib(40)    about half a minute
fib(50)    about an hour
fib(60)    several days
```

**Something is very wrong, and it isn't a bug.** Finding out what, and fixing it with three lines, is one of the more satisfying moments in this subject.

### Draw the calls

Don't reason about it. **Draw what `fib(5)` asks for.** Each call makes two more:

```
                              fib(5)
                    ┌────────────┴────────────┐
                 fib(4)                     fib(3)
              ┌─────┴─────┐               ┌───┴───┐
           fib(3)       fib(2)         fib(2)   fib(1)
          ┌──┴──┐       ┌──┴──┐        ┌──┴──┐
       fib(2) fib(1) fib(1) fib(0)  fib(1) fib(0)
       ┌──┴──┐
    fib(1) fib(0)
```

Now look for repetition. **`fib(3)` appears twice**: once on the left and once on the right, each with its whole subtree. **`fib(2)` appears three times. `fib(1)`, five times.**

The computer works out `fib(3)`, gets 2, returns it, forgets it completely and a moment later **works it out again from scratch.**

### How bad it gets

Count the calls, and the slowness stops being mysterious:

```
n     calls made        different questions asked
 5            15                  6
10           177                 11
20        21,891                 21
30     2,692,537                 31
40   331,160,281                 41
50  ~40 billion                  51
```

Put the two columns next to each other. **For `fib(50)`, there are only 51 different questions, from `fib(0)` to `fib(50)`. The program asks them 40 billion times.**

Each call spawns two more, so the work roughly multiplies by 1.6 for every increase of 1 in n. **It is exponential.** And the cause has a name: **overlapping subproblems**, the same sub-question reached by many different paths.

### The fix is what you would do by hand

If I asked you for the fifteenth Fibonacci number with pen and paper, **you would not recompute anything.** You would write 0, 1, 1, 2, 3, 5 … down the page, and whenever you needed an earlier one you would look at it.

So give the function a piece of paper. **Before computing, check whether the answer is already written down. After computing, write it down:**

```python
def fib(n, memo=None):
    if memo is None:
        memo = {}
    if n in memo:                 # seen it? done
        return memo[n]
    if n <= 1:
        return n
    result = fib(n - 1, memo) + fib(n - 2, memo)
    memo[n] = result              # write it down
    return result
```

This is **memoisation.** The recursive logic hasn't changed at all. Three lines were added around it.

### What the tree becomes

```
                  fib(5)
                 ╱      ╲
             fib(4)    fib(3)  ← already known. returns at once
            ╱      ╲
        fib(3)    fib(2)  ← already known
       ╱      ╲
   fib(2)    fib(1)  
  ╱      ╲
fib(1)  fib(0)

memo at the end:  {2: 1, 3: 2, 4: 3, 5: 5}
```

The first trip down the left side does the real work. **Every branch on the right finds its answer waiting and doesn't descend at all.** The bushy tree has collapsed into a thin one.

```
              naive              memoised
fib(30)     2,692,537 calls      59 calls
fib(50)    40 billion calls      99 calls
time, n=50    about an hour      instant
```

Each value from 2 to n is computed exactly once. **Exponential has become linear: O(n) time and O(n) space.** It is the space-for-time trade from the Big-O lesson.

### Python will do it for you

This is common enough that it is in the standard library. **One decorator:**

```python
from functools import cache

@cache
def fib(n):
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)

fib(100)   # 354224848179261915075, instantly
```

`@cache` keeps a dictionary from arguments to results. It's fine to use in an interview, **provided you can explain what it does**, which you now can.

### When it helps and when it doesn't

Memoisation is not a general way to speed up recursion. **It needs two things:**

| | Condition | Why |
|---|---|---|
| 1 | **The same inputs come up again** | Otherwise nothing is ever found in the memo |
| 2 | **Same input, same answer, always** | Otherwise a stored answer may be wrong |

Check them against what you know. `fib` has both. **`total(a, i)` from the earlier steps fails the first**: it visits each index once, so a memo would fill up and never be read. And a function that reads the clock or a global counter fails the second.

One practical detail for the second: **the memo's key must include everything the answer depends on.** If the result depends on an index and a remaining budget, the key is `(i, budget)`.

### The other direction

There is one more observation, and it is the bridge to a later module. Look at the order in which answers got written into the memo: **2, then 3, then 4, then 5. Smallest first.** If we know that's the order, why recurse at all? **Just compute them in that order, with a loop:**

```python
def fib(n):
    prev, cur = 0, 1
    for _ in range(n):
        prev, cur = cur, prev + cur
    return prev
```

No recursion, no depth limit and, since each value only needs the previous two, **O(1) space.**

Those are the two forms of **dynamic programming**: *top-down*, recursion with a memo, and *bottom-up*, a loop that fills in answers from the smallest. That is what the summary means by *the doorway.* When you reach that module, you will already have done it once.

### The lesson on one card

```
1. Write the contract:  what does f(x) return?
2. Trust f(smaller), and do only the remaining work.
3. Add a base case, and check every call moves towards it.
4. Know the depth: that's your space cost, and Python
   stops near 1,000.
5. If the same call happens twice, remember the answer.
```

### Reading the picture

The picture is just the piece of paper: **a map titled memo, with `fib(2)` through `fib(5)` and their values 1, 2, 3 and 5.** Say what happens, call by call, if the program is now asked for `fib(6)` with this memo already filled. How many additions does it perform?

### What an interviewer will push on

*"What's the complexity of naive recursive Fibonacci, and how would you improve it?"* "It's exponential, roughly O(1.6ⁿ), because the same subproblems are recomputed along different branches. Memoising by n makes each value computed once, so O(n) time and O(n) space. Going bottom-up and keeping only the last two values gets it to O(1) space."

*"When would memoisation not help?"* "When subproblems don't repeat, like merge sort, where every recursive call is on a different range, or when the function isn't deterministic."

> **New words**
> - **Overlapping subproblems:** the same smaller problem being needed by several different recursive calls.
> - **Memoisation:** storing the result of a function call keyed by its arguments, and returning the stored value on later calls.
> - **Dynamic programming:** solving a problem by computing each distinct subproblem once and reusing the answers.

### Check yourself

**1. How many distinct subproblems does `fib(30)` have, and roughly how many calls does the naive version make?**
31 distinct subproblems, from 0 to 30, and about 2.7 million calls.

**2. Would memoising a recursive binary search speed it up?**
No. Each call examines a different range and no call is repeated within a search, so nothing would ever be found in the memo.

**3. A function `ways(i, coins_left)` is memoised using only `i` as the key and returns wrong answers. Why?**
The answer also depends on `coins_left`. Two calls with the same `i` and different budgets share a key, so one gets the other's result. The key must be `(i, coins_left)`.
