---
title: Sleep until there's something to do
level: advanced
minutes: 12
summary: "The pot is empty, the customer waits. How a thread sleeps until something becomes true, without asking all the time and without missing the signal. And why it says while and not if."
outcomes:
  - Explain why wait has to release the lock and go to sleep in one step
  - Write the waiting loop correctly
  - Decide between notify and notify_all
  - Know when a finished building block is better
key_points:
  - Three things always go together. A lock, a condition on the data, and the waiting room.
  - wait gives up the lock, sleeps, and has it again when it returns.
  - Check in a loop. After waking up, the condition may no longer be true.
  - First change, then signal, and do both under the lock.
  - In applications, take a queue. It has all of this built in.
references:
  - {kind: paper, title: "Operating Systems: Three Easy Pieces, Condition Variables", url: "https://pages.cs.wisc.edu/~remzi/OSTEP/threads-cv.pdf", source: Arpaci-Dusseau, minutes: 35, why: "Goes through all the wrong variants one after another, and shows what each lacks."}
  - {kind: docs, title: "threading: Condition objects", url: "https://docs.python.org/3/library/threading.html", source: Python, minutes: 10, why: "Including wait_for, which writes the loop for you."}
  - {kind: article, title: "The Little Book of Semaphores", url: "https://greenteapress.com/wp/semaphores/", source: Allen B. Downey, minutes: 120, why: "A free book full of puzzles about waiting and waking."}
  - {kind: article, title: "The Deadlock Empire", url: "https://deadlockempire.github.io/", source: Petr Hudeček and Michal Pokorný, minutes: 30, why: "Has levels of its own on condition variables."}
interview:
  - q: Why does wait have to be in a while loop?
    level: advanced
    a: "Because waking up only means that something may have changed. Between the signal and my getting the lock back, another thread may have taken the item. With notify_all, several are woken, and only the first finds something. And some systems allow waking up without any signal at all. The loop checks each time and goes back to sleep if it isn't true. With an if, I'd carry on and take something from an empty queue."
  - q: What's a lost wake-up?
    level: advanced
    a: "A thread checks, sees nothing, and wants to go to sleep. Exactly in between, another one adds something and signals. Nobody's asleep yet, so the signal goes nowhere. Then the first one goes to sleep and is never woken. Two things prevent this. The signaller changes the state under the same lock, and wait releases the lock and goes to sleep as one indivisible step. Then there's no in between."
---
A tea stall in Madurai with one stove. A customer comes, and the pot is empty. What do they do?

- **Ask every second:** "Ready? Ready? Ready?" That drives everyone mad.
- **Go away for ten minutes.** Perhaps the tea is ready after one, perhaps not even after ten.
- **Sit down and be called.** Clearly the best.

The third is a **condition variable**: a waiting room for threads that need something to become true.

## The naive attempts

```python
while not items: pass                  # asks a billion times, one core at 100%
while not items: time.sleep(0.1)       # up to 100 ms too late, and still constant asking
```

And with a lock and going to sleep? If the customer keeps the lock while sleeping, **nobody can fill the pot**. If they give it back first and then go to sleep, there's a tiny gap:

:::slides
title: The missed call
nodes:
  c: user 0,1.5 Customer
  p: db 6,1.5 Pot
  t: worker 12,1.5 Tea maker
frames:
  - title: "Look"
    text: "The customer looks: empty. They give the lock back and want to sit down **in a moment**."
    links: ["c ~> p: empty"]
    hot: [c]
  - title: "The call"
    text: "Right in this instant, the tea maker fills it and calls: \"Ready!\" In the waiting room there's **nobody yet**."
    links: ["t ~> p: fills", "t ..> c: Ready!"]
    hot: [t]
  - title: "Asleep"
    text: "Now the customer sits down and waits for the call. The pot is full. **They're waiting for something that has already happened.**"
    links: ["c -> p", "t -> p"]
    hot: [c]
:::

That's why **giving the lock back and going to sleep have to be one single step**. That's exactly what `wait` does, and it's why it needs the lock.

## The right shape

```python
cond = threading.Condition()      # brings its own lock

def take():
    with cond:
        while not items:          # while, not if
            cond.wait()           # give back + sleep … woken + take again
        return items.pop(0)

def put(x):
    with cond:
        items.append(x)           # first change
        cond.notify()             # then call
```

:::order
prompt: What happens step by step when the pot is empty and then gets filled?
items:
  - "The customer takes the lock and sees that it's empty"
  - "wait: give the lock back and fall asleep, in one step"
  - "The tea maker takes the lock, fills and calls"
  - "The tea maker gives the lock back"
  - "The customer wakes up and takes the lock again"
  - "The customer checks once more, and only then takes the tea"
why: "Between the call and waking up there's a gap, in which the tea maker still holds the lock or somebody else grabs it. That's why there's the last point."
:::

## Why `while` and not `if`

The customer was called. On the way to the counter, **somebody else comes in through the door**, sees the full pot and takes the last cup. When our customer arrives, it's empty.

With `if`, they'd carry on and take something from an empty pot. With `while`, they look, see "empty" and sit down again.

:::cards
title: Three reasons why it may not be true after waking
items:
  - {front: "Somebody was faster", back: "A thread that wasn't even waiting took the item in between."}
  - {front: "Several were woken", back: "With notify_all, five get up for one cup."}
  - {front: "Nobody called", back: "Some systems wake threads for no reason (*spurious wakeup*). It's allowed, so your code has to put up with it."}
:::

Python can write the loop for you: `cond.wait_for(lambda: items)`.

:::quiz
questions:
  - q: "Someone writes `cond.notify()` first and then `items.append(x)`, both under the lock. Is it wrong?"
    options: ["It works, because the woken one only gets the lock after the append, but it's asking for trouble", "Yes, the woken one sees an empty list", "Yes, notify gives the lock back immediately", "It raises an error"]
    answer: 1
    why: "Under the lock the order doesn't matter in practice. As soon as somebody makes the block smaller, it breaks. So get used to \"change, then call\"."
  - q: "What's wrong if a thread doesn't hold the lock while changing `items`?"
    options: ["Nothing, as long as it calls notify", "It can slip in between the check and falling asleep, and the call gets lost", "It's only slower", "notify always raises an error"]
    answer: 2
    why: "The whole guarantee rests on nobody being able to change the state between the check and the sleep."
:::

## One or all?

:::compare
title: Whom do you wake?
tabs:
  - label: notify (one)
    text: |
      Right if **anyone** who's waiting can do something with it, and it's enough for only one.

      One cup of tea, five waiting: wake one.
  - label: notify_all
    text: |
      Right if many can carry on ("the shop is open"), or if they're waiting for **different things**.

      Always correct, sometimes wasteful: a hundred wake up, 99 go back to sleep.
  - label: The trap
    text: |
      In a queue with limited space, some wait for "not empty" and others for "not full", in **the same** waiting room.

      `notify` might wake another producer in place of a consumer. It sees "still full" and goes back to sleep. **The signal is used up, and everyone's asleep.**

      Solution: two waiting rooms with one lock (`not_empty`, `not_full`), or `notify_all`.
:::

**When in doubt, `notify_all`.** Correct and a bit slow beats fast and sometimes stuck.

## Do you have to write that yourself?

Hardly ever. Under almost every ready-made building block there's a condition variable, and somebody has already made all these mistakes:

:::sort
prompt: What do you use?
buckets: [Ready-made building block, Condition variable of your own]
items:
  - {text: "Workers wait for tasks", into: Ready-made building block, why: "`queue.Queue`, BlockingQueue, a channel."}
  - {text: "Main program waits until five threads are finished", into: Ready-made building block, why: "join, a latch, or a WaitGroup."}
  - {text: "Wait until the service has started", into: Ready-made building block, why: "`threading.Event`. Once set, it stays set, so nobody can miss it."}
  - {text: "Wait until at least 3 large and 1 small connection are free", into: Condition variable of your own, why: "An unusual condition across several values. That's what it's there for."}
:::

:::note
kind: tip
title: Never wait forever
text: "Give `wait` a time limit, for example 30 seconds, and then log what's being waited for. A program that hangs and says why is repaired within minutes."
:::

:::video
youtube_id: 13dFggo4t_I
title: "C++ Threading #6: Condition Variable"
channel: Bo Qian
minutes: 7
why: "Rebuilds the naive loop into a correct one. The code is C++, the steps are the same everywhere."
:::

:::think
prompt: |
  Write (in words or code) a gate: `wait_open()` blocks until somebody calls `open()`. After that, everyone passes straight through. Then extend it with `close()`. Where does it get tricky?
answer: |
  **The simple version:**

  ```python
  class Gate:
      def __init__(self): self._cond, self._open = threading.Condition(), False
      def wait_open(self):
          with self._cond:
              while not self._open: self._cond.wait()
      def open(self):
          with self._cond:
              self._open = True
              self._cond.notify_all()          # everyone may pass
  ```

  The state `_open` is important. Whoever comes later sees it and doesn't wait. Without it, only those already waiting would be let through. (`threading.Event` is exactly this.)

  **With `close()`** it gets tricky: `open()` followed immediately by `close()`. All those waiting get woken, but until they have the lock, `_open` is false again. They check, and go back to sleep, although the gate **was** open.

  Is that wrong? It depends on the promise. If it's "the gate is open right now", it's fine. If it's "everyone who was waiting when it opened gets through", you need a counter: remember the number of openings on arrival, and go through as soon as it's increased. `while not self._open and self._count == mine`.

  That's the lesson: first formulate exactly what's being waited for. Then the code is easy.
:::
