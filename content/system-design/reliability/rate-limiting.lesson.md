---
title: Rate limiting
level: intermediate
minutes: 14
summary: One customer writes a loop by mistake, and everybody else waits. How to set limits that are fair, and what to do when the limiter itself fails.
outcomes:
  - Compare fixed windows, sliding windows and token buckets
  - Count across many servers without losing much time
  - Choose by what, how much, and what happens then
key_points:
  - A limit protects all the others from one, and one from themselves.
  - The token bucket allows short bursts and limits the average. A good default.
  - Read and write the counter in one step, or two will slip through.
  - Say clearly in the answer when it's worth trying again.
references:
  - {kind: article, title: Rate limiting algorithms, url: "https://smudge.ai/blog/ratelimit-algorithms", source: smudge.ai, minutes: 10, why: "All the methods as an animation. You can press yourself and watch when you're blocked."}
  - {kind: article, title: Scaling your API with rate limiters, url: "https://stripe.com/blog/rate-limiters", source: Stripe, minutes: 10, why: "Four different limiters in one company, and which of them is triggered most often."}
  - {kind: article, title: How we built rate limiting capable of scaling to millions of domains, url: "https://blog.cloudflare.com/counting-things-a-lot-of-different-things/", source: Cloudflare, minutes: 15, why: "Shows that an approximation is enough, with measured errors."}
interview:
  - q: Which algorithm would you choose for a public API?
    level: intermediate
    a: The token bucket. It allows a short burst, which is normal for real clients, for example when a page loads ten things at once, and still keeps the average. It needs only two numbers per customer, the level and the time of the last change. If I want to avoid the edge effect of fixed windows without storing every single time, a sliding counter from the current and the previous window is a good alternative.
  - q: What do you do when the store with the counters isn't reachable?
    level: advanced
    a: It depends on what the limit is for. If it's there for fairness, I let requests through, because an outage of the limiter mustn't become an outage of the API. In addition, each server has a rough local limit as an emergency brake. If the limit protects against guessing passwords or expensive actions, I block. In both cases it raises an alarm, and the call to the store has a very short timeout, a few milliseconds.
---
At the breakfast buffet, there are twenty croissants. One guest takes eighteen.

They didn't mean any harm. They were hungry and nobody said anything. **Without a limit, a single person decides how everybody else fares.**

With APIs it's the same. The usual "attacker" is a paying customer whose developer has written a loop that forgets to pause.

## Counting is harder than it looks

"At most 100 requests per minute." What exactly does that mean?

:::slides
title: The trick with the full minute
nodes:
  c: client 0,1.5 Customer
  a: clock 5.4,0 12.00 to 12.01 | limit 100
  b: clock 5.4,3 12.01 to 12.02 | limit 100
  s: server 10.8,1.5 API
frames:
  - title: "A counter per minute"
    text: Every full minute the counter starts from zero. A single number per customer, and simple.
    links: ["c -> a", "a -> s"]
  - title: "100 requests shortly before the turn"
    text: "At 12:00:59 the customer sends 100. All allowed."
    links: ["c ~> a: 100 at :59", "a ~> s"]
  - title: "And 100 shortly after"
    text: "At 12:01:00 the counter is empty again. Another 100. That makes **200 within two seconds**, and every rule has been observed."
    links: ["c ~> b: 100 at :00", "b ~> s"]
    hot: [s]
:::

There are several ways of doing it better:

:::compare
title: Four methods
tabs:
  - label: Fixed window
    text: |
      One counter per minute. Tiny, simple, with the edge effect that you've just seen.

      **Good enough** for rough limits per day.
  - label: Every timestamp
    text: |
      Remember the time of each request and count those of the last 60 seconds.

      **Exact**, but it needs memory for every single request.
  - label: Sliding counter
    text: |
      Two counters, this minute and the last. If we're 25% into the new minute, 75% of the old one still counts.

      **Nearly exact** with two numbers. Cloudflare measured an error of a few thousandths of a percent of requests judged wrongly.
  - label: Token bucket
    text: |
      A bucket holds, for example, 20 tokens. Two are added every second. Each request takes one, and if it's empty, you have to wait.

      **Allows bursts** and still limits the average.
:::

The token bucket fits well because real clients behave that way. Someone opens a page, and ten requests go out at once. Then nothing for half a minute. That isn't abuse.

```python
import time

class TokenBucket:
    def __init__(self, per_second, size):
        self.rate, self.size = per_second, size
        self.tokens, self.last = size, time.monotonic()

    def allow(self):
        now = time.monotonic()
        self.tokens = min(self.size, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True
```

Nobody has to add tokens in the background. You work out how many there would be by now.

:::quiz
questions:
  - q: "A bucket holds 20 tokens, and 2 are added per second. It's full. How many requests can a customer make at most in the next 10 seconds?"
    options: ["20", "22", "40", "200"]
    answer: 3
    why: "20 at once, plus 10 × 2 refilled. In the long run it's 2 a second, whatever they do."
  - q: "What does the size of the bucket determine?"
    options: ["The average", "How large a sudden burst may be", "The number of customers", "The memory needed"]
    answer: 2
    why: "The refill rate limits the average, and the size limits the burst. Two separate knobs, and that's the method's strength."
:::

## Many servers, one limit

You've got 20 servers. If each counts for itself, a customer gets twenty times their limit. So the counter belongs in a shared place, usually Redis.

There's a trap lurking there that you know from the lesson on transactions: *read, calculate, write*. Two servers read "99" at the same time, both think "one more is allowed", and both let one through. Reading and changing must happen **in one step**, for example with `INCR` or a small script that Redis executes as a whole.

:::diagram
title: Exact, or fast?
nodes:
  c: client 0,1.5 Customer
  a: server 4.6,0 Server 1 | small stock
  b: server 4.6,3 Server 2 | small stock
  r: cache 10.4,1.5 Redis | the account
links: ["c ~> a", "c ~> b", "a ..> r: fetch 10 in advance", "b ..> r: fetch 10 in advance"]
caption: "If asking every time is too slow, each server fetches a few tokens in advance. Quick, but not quite exact. For fairness, that's enough."
:::

## By what, and how much?

:::sort
prompt: What do you count by?
buckets: [Customer or key, IP address, Both]
items:
  - {text: "Calls to a paid API", into: Customer or key, why: "The contract is with the customer, wherever they're calling from."}
  - {text: "Login attempts", into: Both, why: "Per account, so that nobody guesses one password for long, and per address, so that nobody tries out a thousand accounts."}
  - {text: "Pages for visitors who aren't logged in", into: IP address, why: "There's nothing else. But remember that a whole university may be behind one address."}
:::

And not every request weighs the same. A search across everything costs a hundred times what a simple lookup does. So it takes **more tokens**. For AI interfaces, people therefore count tokens and not requests.

In addition to "how many per second", there's a second kind of limit that often does more good: **how many at the same time**. If a customer has 20 slow reports open, the number per second is small and your database is still at its limit.

## Say no politely

:::cards
title: A good refusal
items:
  - {front: "The right status", back: "`429 Too Many Requests`, and not `500`. Otherwise the client thinks you're broken and tries again at once."}
  - {front: "When it's worth coming back", back: "`Retry-After: 12`. Without it, everybody guesses, usually too early."}
  - {front: "The state of things beforehand", back: "How many are left? In every answer, not only when it's too late."}
  - {front: "Cheap to refuse", back: "Check at the very beginning, before the database is asked. If a \"no\" costs as much as a \"yes\", the limit hasn't protected you."}
:::

:::note
kind: warning
title: A new limit is a change
text: "If you introduce a limit, somebody will exceed it on the first day, probably your largest customer. First let it run in silence: count and record who *would have been* blocked. After a week, talk to them, adjust the number, and only then switch it on."
:::

## And if the limiter fails?

Redis doesn't answer. Let everybody through or nobody?

For **fairness**: through. An aid mustn't bring down the main thing. For **protection**, with passwords or sending text messages for money: block. Decide this beforehand and for each limit, because in the program it's one line that somebody writes without thinking.

:::think
prompt: |
  A ticket shop has a limit of 10 requests per second per IP address. At the start of a sale, thousands of honest buyers complain that they're blocked, while resellers with bots get tickets without any problem. Explain both, and suggest something better.
answer: |
  The honest ones are sitting in offices, universities and mobile networks, where hundreds of people share one address. Together they exceed 10 a second in no time. The bots, on the other hand, rent thousands of addresses and stay well below the limit with each. So the limit hits exactly the wrong people, because an address isn't a person.

  It would be better to count by what's scarce and hard to multiply: a logged-in account with a verified telephone number, or a means of payment. In addition, a waiting room at the start of a sale. Everyone who's there at the beginning gets a **random** place. Then speed isn't an advantage any more, and that takes away the bots' strongest weapon. After that, people are let in as fast as the shop can cope with. That's also a kind of rate limit, but one for the whole system and not for each person.

  And a limit on the result: at most four tickets per account and payment method. Keep the limit per address as a rough protection against floods, but set it a hundred times higher.
:::
