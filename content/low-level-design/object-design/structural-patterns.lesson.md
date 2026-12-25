---
title: Wrapping and combining
level: intermediate
minutes: 13
summary: "Adapter, decorator, proxy, facade and composite. Five ways to put one object around another, and the question of which one you have in front of you."
outcomes:
  - Keep someone else's code at the border of your program
  - Add behaviour in layers without writing subclasses
  - Tell decorator, proxy and adapter apart by their purpose
  - Treat a whole and its parts in the same way
key_points:
  - An adapter changes the shape. Behind it, your code speaks its own language.
  - A decorator keeps the shape and adds something. Layers can be combined freely.
  - A proxy keeps the shape and decides whether and when the real one is asked.
  - A facade makes many steps into one.
  - With composite, a folder answers the same question as a file.
references:
  - {kind: article, title: "Adapter", url: "https://refactoring.guru/design-patterns/adapter", source: Refactoring.Guru, minutes: 8, why: "The travel plug with pictures and code."}
  - {kind: article, title: "Decorator", url: "https://refactoring.guru/design-patterns/decorator", source: Refactoring.Guru, minutes: 10, why: "Shows clearly how subclasses multiply without it."}
  - {kind: article, title: "Proxy", url: "https://refactoring.guru/design-patterns/proxy", source: Refactoring.Guru, minutes: 8, why: "Lists the usual kinds, such as lazy, protecting and remembering."}
  - {kind: article, title: "Composite", url: "https://refactoring.guru/design-patterns/composite", source: Refactoring.Guru, minutes: 8, why: "Trees with one interface."}
interview:
  - q: Decorator and proxy look the same in code. What's the difference?
    level: intermediate
    a: "The intention. Both have the same interface as what they wrap. A decorator adds something to it, such as logging or retries, and in principle always calls the inner one. A proxy controls access. It can decide that the inner one isn't asked at all, because the answer is in the cache or because permission is missing. In an interview, I name the purpose first and the pattern afterwards."
  - q: You have to use a provider's library that you might replace. What do you do?
    level: intermediate
    a: "I define the interface I'd wish for, in my own words and with my own types. Then there's exactly one adapter class that knows the library and translates, calls, data and errors as well. The errors are what's forgotten most often. If the provider's exceptions leak through, half the program knows the provider after all. When switching, I write a second adapter and run the same tests against it."
---
You move to Germany with an Indian charger. The plug doesn't fit in the socket.

You don't rewire the house, and you don't cut up the charger. **You put a small adapter in between.** On both sides, everything stays as it was.

All five patterns in this lesson are such things in between. They wrap an object. The difference is only **what for**.

## Adapter: a different shape

Your code would like to pay. The provider's library looks like this:

```python
acme.do_txn({"amt_paise": 49900, "cur": "INR", "ref": "A17"})   # → {"st": 0, "tid": "..."}
```

If you call that in twenty places, twenty places know what `st: 0` means. So translate at the border, **once**:

```python
class AcmeAdapter:                       # fulfils our PaymentGateway
    def __init__(self, acme): self._acme = acme

    def charge(self, amount: int, order_id: str) -> str:
        r = self._acme.do_txn({"amt_paise": amount, "cur": "INR", "ref": order_id})
        if r["st"] == 7:
            raise CardDeclined(order_id)
        if r["st"] != 0:
            raise PaymentFailed(order_id, r["st"])
        return r["tid"]
```

Note that the **errors** are translated too. If you let `AcmeError` through, half of your program knows the provider after all.

## Decorator: a layer on top

Payments sometimes fail for a moment, so try again. And every call should be logged. Where does that go?

Into the adapter? Then the next adapter needs it too. A subclass `LoggingRetryingAcmeAdapter`? With three extras and four providers, that would be dozens of classes.

:::slides
title: Put on like jackets
nodes:
  c: service 0,1.5 Checkout
  l: guardrail 4.6,1.5 WithLog
  r: worker 9.2,1.5 WithRetry
  a: tool 13.8,1.5 AcmeAdapter
frames:
  - title: "The core"
    text: "`AcmeAdapter` can do `charge()`. Nothing else."
    links: ["c -> a: charge()"]
    hot: [a]
  - title: "One layer"
    text: "`WithRetry` **also** has `charge()`. It calls the inner one and tries again if there's a brief failure."
    links: ["c -> r: charge()", "r ~> a: up to 3 times"]
    hot: [r]
  - title: "Two layers"
    text: "`WithLog` around it. Checkout doesn't notice anything, for it's still just something with `charge()`."
    links: ["c ~> l", "l ~> r", "r ~> a"]
    hot: [l]
:::

```python
class WithRetry:
    def __init__(self, inner, tries=3): self._inner, self._tries = inner, tries

    def charge(self, amount, order_id):
        for attempt in range(1, self._tries + 1):
            try:
                return self._inner.charge(amount, order_id)
            except TemporaryFailure:
                if attempt == self._tries:
                    raise

gateway = WithLog(WithRetry(AcmeAdapter(acme)))
```

**The order matters.** Like this, one line is logged per payment. The other way round, `WithRetry(WithLog(…))`, one per attempt. Both can be right.

:::note
kind: warning
title: Only repeat what can be repeated
text: "If the first attempt was paid for and only the answer got lost, the second one pays again. That's why `order_id` goes with it. The provider recognises the same reference and doesn't charge twice (idempotency). Without that, `WithRetry` around a payment is dangerous."
:::

## Proxy: standing at the door

A proxy also has the same shape. But it doesn't add anything, it **decides whether** the real one is asked:

:::cards
title: Three proxies you know
items:
  - {front: "Remembering", back: "`status(id)` takes 400 ms at the provider. The proxy looks into its memory first and asks only if there's nothing there."}
  - {front: "Protecting", back: "\"May this person refund?\" If not, the real object never finds out about it."}
  - {front: "Lazy", back: "The large picture is loaded only when somebody really wants to see it. Until then a small object stands in its place."}
:::

:::quiz
questions:
  - q: "A class has the same interface as the inner one and returns stored exchange rates if they're less than a minute old. What is it?"
    options: ["Proxy, it decides whether the real one is asked at all", "Adapter, it changes the answer", "Decorator, it adds caching", "Facade, it makes things simpler"]
    answer: 1
    why: "The purpose is to control access. In practice, some call it a \"caching decorator\", and nobody gets hurt by that. What's important is that you can say what it does."
  - q: "How do you recognise an adapter?"
    options: ["It has the word 'adapter' in it", "It calls several objects", "It can be put on several times", "It has a different interface on the outside than what it wraps"]
    answer: 4
    why: "Decorator and proxy keep the shape. Only the adapter changes it."
:::

## Composite: a folder is like a file

How big is this folder? The sum of what's in it. And if there are folders inside? Then the same again.

```python
class File:
    def __init__(self, size): self._size = size
    def size(self): return self._size

class Folder:
    def __init__(self, items): self._items = items
    def size(self): return sum(i.size() for i in self._items)
```

`Folder` doesn't ask whether there's a file or a folder in it. **Both answer `size()`.** That's all, and with it trees of any depth work: menus with submenus, departments with sub-departments, a shopping basket with sets that consist of products.

## Facade: one door

To place an order you need six calls in the right order: reserve stock, calculate the price, tax, charge, create the parcel, send the mail. If that stands in three places, one of them will forget the tax.

A **facade** offers `place_order(cart, customer)`. Behind it are the six steps. The parts stay reachable for whoever needs them one by one. A facade makes the normal case easy and doesn't forbid the special one.

:::sort
prompt: What do you need here?
buckets: [Adapter, Decorator, Proxy, Facade, Composite]
items:
  - {text: "Weather data from two providers with completely different field names", into: Adapter, why: "One for each. Your code sees only your format."}
  - {text: "Compress and encrypt each file before writing, sometimes only one of them", into: Decorator, why: "Two layers that you can combine as you like."}
  - {text: "Starting a video conversion takes nine settings, and nearly everyone wants the same", into: Facade, why: "One call for the usual case."}
  - {text: "A quiz consists of questions and groups of questions, and everything has a number of points", into: Composite, why: "points() for a question and for a group."}
  - {text: "Only administrators may call delete()", into: Proxy, why: "It stands in front and lets nobody else through."}
:::

:::compare
title: "The same wrapping, a different purpose"
tabs:
  - label: Shape
    text: |
      **Adapter:** different outside from inside.
      **Decorator and proxy:** the same outside as inside.
      **Facade:** something new and smaller in front of many.
      **Composite:** the whole looks like the part.
  - label: How many inside?
    text: |
      **Adapter, decorator, proxy:** exactly one.
      **Facade:** several different ones.
      **Composite:** any number of the same kind.
  - label: What to say in an interview
    text: |
      Not "I'd use the decorator pattern here", but: "I don't want retries in every provider, so I put a layer around it with the same method." The name can follow.
:::

In Python there's also `@decorator` above a function. It's the same idea for functions: something goes in, something with the same shape comes out, with an extra around it.

:::video
youtube_id: v6tpISNjHf8
title: "The Decorator Pattern Explained and Implemented in Java"
channel: Geekific
minutes: 6
why: "Short and with good drawings. The Java code can be read without knowing Java."
:::

:::think
prompt: |
  You use an AI provider's API to summarise support tickets. Requirements: change the provider without a big rebuild, don't pay twice for the same ticket, log each call with its cost, and nobody but the support team may use it. Which layers do you build, and in what order?
answer: |
  **The interface in my own words:** `summarise(ticket) → Summary`. No "prompt" and no "tokens" in it, because that's provider language.

  From the inside out:

  1. **Adapter** per provider. Knows the API, the prompt and the error codes.
  2. **Log** (decorator) right around it, so that exactly the calls that cost money are logged.
  3. **Memory** (proxy) around that, keyed by the ticket's content. If it hits, neither the log nor the provider is reached, so no cost appears in it, and that's right.
  4. **Permission** (proxy) at the very outside.

  Why is permission outside the memory? If it were inside, somebody without permission could get a stored summary. **With the order of layers, you decide on security and not only on taste.**

  When changing provider, only the first one changes. But the memory's key has to include the provider or a version, otherwise you'll mix old and new summaries.
:::
