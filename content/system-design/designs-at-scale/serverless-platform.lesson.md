---
title: "Design: a serverless platform"
level: staff
minutes: 30
summary: "Customers upload a function, and it runs, whether it's called once a month or a hundred thousand times a second. How do you start strangers' code within milliseconds, without paying for machines that sit around waiting?"
outcomes:
  - Calculate concurrency from the request rate and duration
  - Make cold starts rare first, and then fast
  - Load ten-gigabyte images without moving ten gigabytes
  - Divide a platform into cells, and know how large a cell may become
key_points:
  - Concurrency is rate times duration. It decides on everything, more than the request rate itself.
  - Most functions sleep most of the time. The business consists of nobody noticing.
  - The fastest way of loading data is not to load it, because hardly any of it is needed.
  - Waiting requests are a memory of the overload. Reject early instead of queueing everything.
  - A cell limits damage only if it never becomes larger than what you have tested.
references:
  - {kind: paper, title: On-demand Container Loading in AWS Lambda, url: "https://arxiv.org/abs/2305.13162", source: "AWS, USENIX ATC 2023", why: "How ten-gigabyte images start within milliseconds. One of the best papers about a real system."}
  - {kind: article, title: Summary of the AWS Lambda Service Event, url: "https://aws.amazon.com/message/061323/", source: AWS, minutes: 5, why: "The bad day of this lesson, told by AWS itself."}
  - {kind: article, title: "Under the hood: how AWS Lambda SnapStart optimizes function startup latency", url: "https://aws.amazon.com/blogs/compute/under-the-hood-how-aws-lambda-snapstart-optimizes-function-startup-latency/", source: AWS Compute Blog, why: "Starting from a stored memory image instead of from scratch."}
  - {kind: video, title: "A serverless journey: AWS Lambda under the hood", url: "https://www.youtube.com/watch?v=xmacMfbrG28", source: AWS Events, minutes: 51, why: "The path of a request through the platform, shown by the people who build it."}
interview:
  - q: How do you reduce cold starts?
    level: staff
    a: First I make them rare. Environments stay warm for a few minutes after a call, and for functions with a regular pattern I start them shortly before they're needed. Then I make them fast. The machine isn't booted, but comes from a pool or a memory snapshot, and the image is loaded in small blocks when they're touched, as only a few percent of it is needed at startup. What's left is the customer's own initialisation, and a snapshot taken after it helps there. I'd measure it as a share of requests and as p99, separately for small and large functions.
  - q: How does your platform protect customers from one another?
    level: staff
    a: On three levels. For security, each environment is its own small virtual machine that never serves two customers. For performance, each customer has a limit on concurrency, and a machine gets a mix of many customers so that no single one dominates it. For failures, the platform is divided into cells, each with its own front end and its own capacity. A customer lives in a few cells, so that a faulty cell affects a small share. And the limit is checked at the entrance, before the request costs anything.
  - q: What happens with an asynchronous call if the function keeps failing?
    level: advanced
    a: The call was confirmed when it was written to the durable queue, so we owe an attempt. It's retried with growing intervals, limited in number and in age. After that it goes to a dead-letter destination that the customer can look at, and doesn't disappear. Since a call can arrive twice, the customer's code has to tolerate repetition, and we give them an event ID for that. Failing customers get their own share of the queue, so that their retries don't hold up everyone else's calls.
---
Imagine a restaurant with a million dishes on the menu. Most are ordered once a month. A few are ordered a thousand times a minute, and nobody can say beforehand which ones it'll be tomorrow.

Every guest expects their food **at once**. And they only pay for the seconds during which somebody was actually cooking.

That's a serverless platform. The customer brings a function, and you take care of everything else. For them it's magic. For you, it's one of the hardest scheduling problems there is.

Ten minutes on your own first. Which number would you like to know before you draw anything?

## 1. What are we building?

- Customers upload **code or a container image**, up to 10 GB
- It's called **directly** (somebody's waiting) or **asynchronously** (an event, nobody's waiting)
- It scales from zero to thousands and back, without anybody setting anything
- Billing by the millisecond
- **1 million functions** in active use, **10 million calls a second** at peak
- Strangers' code runs beside strangers' code

We leave out the developer tools, the databases behind it, and functions that run for hours.

And the promise: the platform adds less than **10 ms** if the function's warm. If it's cold, under a second.

## 2. The calculation

10 million calls a second says little by itself. What counts is how many run **at the same time**:

> concurrency = calls per second × duration

With 100 milliseconds on average, that's **1 million at once**. At 512 MB each, 512 TB of memory. With a terabyte per server and a bit of reserve, around **700 servers**. That's surprisingly few.

If the average duration rises to 300 ms, because a popular database has become slow, there are suddenly **3 million**. With the same number of calls. Nobody has done anything, and you need three times the servers. Remember that. It's the most frequent way in which such platforms die.

Now the sleeping ones. A function's called once a minute, and runs for 100 ms. If you keep it warm in between, it works for 0.17 percent of the time and occupies memory for the rest.

:::bars
title: What a call costs you, in seconds of occupied memory
unit: " s"
caption: "For a function that runs for 0.1 s and is kept warm between two calls. Own calculation."
items:
  - {label: "Called 100 times a second", value: 0.1}
  - {label: "Called every 10 seconds", value: 10}
  - {label: "Called once a minute", value: 60}
  - {label: "Every 10 minutes", value: 600}
:::

The last one costs you 6,000 times what the customer pays for. If you don't keep it warm, every call is a **cold start**.

:::note
kind: insight
title: The whole business in one sentence
text: |
  Keep warm what'll probably be called again soon, and make everything else start so quickly that it doesn't matter. The better you are at the second, the less you have to pay for the first.
:::

## 3. The simple design

:::slides
title: The path of a call
nodes:
  c: client 0,1.6 Caller
  f: gateway 4.2,1.6 Front end
  m: service 8.4,0 Assignment | who's free?
  p: service 13,0 Placement
  w: server 10.4,3.4 Worker | microVMs
  s: blob 15.6,3.4 Images
frames:
  - title: May they?
    text: "The front end checks identity and the customer's concurrency limit. Whoever's over it gets an immediate no, before it costs anything."
    links: ["c ~> f"]
    hot: [f]
  - title: The normal case
    text: "The assignment knows a warm, idle environment for this function. Over 99 percent of calls should take this route. It takes one or two milliseconds."
    links: ["f ~> m", "m ~> w"]
    hot: [m]
  - title: Nobody's free
    text: "Then a new one is needed. The placement looks for a worker with room, ideally one that already has parts of this image."
    links: ["m ~> p", "p ~> w: start"]
    hot: [p]
  - title: Cold start
    text: "The worker takes a small virtual machine, attaches the image, and starts the customer's code. Only the blocks that are touched get loaded."
    links: ["s ~> w: blocks"]
    hot: [w]
  - title: Afterwards
    text: "The environment is frozen and waits for the next call. If none comes for a few minutes, it's thrown away."
    links: ["w ~> f: result", "f ~> c"]
    hot: [w]
:::

An important decision is hidden in there: **one environment, one call at a time**. That's wasteful for functions that only wait for a database. But it makes everything simple: no neighbour in the same process, exact billing, clear scaling. Others allow several calls per environment. Both are defensible, as long as you name the price.

## 4. Deep dive 1: ten gigabytes in fifty milliseconds

One customer needs 15,000 new environments within a second, and their image is 10 GB. If you copied it each time, that'd be more than a **petabit per second**. Impossible.

What saves you are three observations from the AWS paper:

:::cards
title: Why hardly anything has to be moved
items:
  - {front: "Hardly anything is needed", back: "A study cited there found that only 6.4 percent of a container's data is needed at startup. The rest is documentation, tools and libraries that nobody calls."}
  - {front: "Hardly anything is new", back: "About 80 percent of newly uploaded functions don't contain a single new block. They're the same image as yesterday, uploaded again by an automatic build."}
  - {front: "Hardly anything is unique", back: "Most customers build on the same base images. So the same blocks are used by thousands of functions, and are often already nearby."}
:::

So the image is divided into **blocks** of 512 KB when it's uploaded, and each is stored under a fingerprint of its content. At startup, the machine sees a complete drive, but every block's only fetched when somebody reads it.

:::bars
title: Where the blocks come from
unit: " %"
caption: "Median over one week in a large region, according to the AWS paper. Only 0.06 percent have to be fetched from the slow store."
items:
  - {label: "Already on the same server", value: 67}
  - {label: "From the cache in the same data centre", value: 32}
  - {label: "From the object store", value: 0.06}
:::

Two details in which you can show depth:

**One slow cache server** slows down thousands of starts. So each block is stored in pieces: five pieces of which any four are enough. You ask for all five and take the quickest four. This is called *erasure coding*, and here it isn't there for safety but against slowness.

**The same block for strangers, but encrypted?** If each customer has their own key, no two blocks are the same any more. The trick: derive the key **from the content itself**. The same content gives the same encrypted block, and only somebody who may read the image gets the key.

:::quiz
questions:
  - q: "A function's average duration rises from 100 to 400 ms. The number of calls stays the same. What happens?"
    options: ["Nothing, the calls are the same", "Four times as many environments run at the same time", "The function is called less often", "Only the bill rises"]
    answer: 2
    why: "Rate times duration. Slow dependencies are therefore a capacity problem for you, and one that can appear within seconds."
  - q: "Why ask for five pieces of a block if four are enough?"
    options: ["So that a single slow server doesn't delay the start", "To use more network", "Because one piece is always broken", "For encryption"]
    answer: 1
    why: "The slowest of many decides on the total time. If you may ignore the slowest one, the tail shrinks."
:::

## 5. Deep dive 2: where does it go?

The placement chooses a worker. Which one's good?

- **One that has the image's blocks.** Then the start is quicker.
- **One with a colourful mix.** If 200 environments of the same function are on one machine, they all get busy at the same second. If 200 different customers are there, it balances out. The more independent the neighbours, the smoother the total.
- **Not all in one place.** If the machine fails, a customer shouldn't lose everything.

The first point contradicts the second. A good answer in the interview: *mix first, and use locality as a tie-breaker*, since the cache in the data centre catches nearly everything anyway.

And you can promise more memory than there is, because hardly anybody uses all of what they've booked. But then you need a plan for the evening on which they do: the worker reports pressure early, takes no new ones, and lets idle environments go first.

## 6. Deep dive 3: when it all becomes too much

:::compare
title: Too many calls. What now?
tabs:
  - label: Somebody's waiting
    text: |
      Reject **at once** with a clear error ("too many at once"). The caller can try again or show something else.

      Don't put it in a queue. After three seconds, the person has gone, and you're still calculating for nobody.
  - label: Nobody's waiting
    text: |
      Accept, write it down durably, confirm. Then work through it at your own pace.

      But the queue needs walls: if one customer sends 50 million events, the others mustn't wait behind them. So many queues, and each customer lands in a few of them.
  - label: The function itself is failing
    text: |
      Repeat with growing pauses, limited by number and age, then into a dead-letter destination.

      And reduce concurrency if errors rise. Otherwise you hammer a database that's just trying to get up again.
:::

A concurrency limit per customer sounds like harassment. In truth it protects **them** too: from a loop in which a function calls itself, and a bill for 80,000 dollars on Monday morning.

:::order
prompt: "A customer's traffic multiplies by 50 within ten seconds. In which order does the platform react?"
items:
  - Use warm, idle environments
  - Start new ones from prepared machines
  - Slow down the growth of this one customer
  - Reject what's above the limit
  - Add new servers to the fleet
why: "New servers take minutes. Whatever happens in the first seconds has to be handled with what's already running. That's why there's always a reserve."
:::

## 7. The bad day

13 June 2023, a Tuesday, late morning in Virginia. Traffic rises as it does every day. The front end of one of Lambda's cells gets additional servers, automatically, as intended.

At 11:49, this cell becomes **larger than any cell has ever been**. And there's an old bug that only shows above this size: environments are allocated for incoming calls, but never properly used. New ones can't be created. Calls fail.

The other cells noticed nothing. But a lot of things live in the one cell, including other AWS services that are themselves built on Lambda. The front end was made smaller again, and by 15:37 everything had recovered.

:::think
prompt: |
  There were cells, there was automatic scaling, and there was an attentive team. All the same, several hours. What's missing in the design? And how would you find such a bug **before** the customers do?
answer: |
  A cell is supposed to limit damage. But it also makes a second promise, a silent one: *we know this size.* If a cell may grow without limit, you're running something every day that nobody has ever tested.

  **In the design:** a cell gets a **fixed maximum size**. If it's reached, it doesn't grow, but a new one is opened. Scaling then means "more cells of the same kind" and never "larger ones". It costs a bit of utilisation, and buys known behaviour.

  **Before the customers:** in a test environment, regularly load one cell to well over the permitted maximum. Not to the maximum. You want to know what happens **behind** the limit, and how far away it is. Then set the limit at perhaps 70 percent of that.

  **In operation:** an alarm at "largest size so far", even if everything's green. Never having been here before is information in itself.

  **And for the internal customers:** if your own login or your own support tool runs on the platform, you lose it at the same moment as you need it. List such dependencies, and spread them deliberately across cells.
:::

## 8. What do you measure?

:::sort
prompt: Does this tell you how your customers are doing?
buckets: ["Yes", "Only half"]
items:
  - {text: "Share of calls with a cold start, per function size", into: "Yes", why: "Directly noticeable, and it shows where work is worthwhile."}
  - {text: "Average duration of all calls", into: "Only half", why: "It mixes the customer's code with yours. Separate your own overhead."}
  - {text: "p99 of the time that the platform adds", into: "Yes", why: "That's the part you're responsible for."}
  - {text: "Utilisation of the servers", into: "Only half", why: "Important for the costs. The customer doesn't see it, until it's too high."}
  - {text: "Age of the oldest waiting asynchronous event", into: "Yes", why: "The length of a queue says little. Its age says how late you are."}
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"One customer always wants under 20 ms, even for the first call.\"", back: "Sell them reserved warm environments, at a price that covers the memory. In addition, snapshots after initialisation. And say honestly that above the reserved number, the ordinary rules apply."}
  - {front: "\"Every function opens a database connection.\"", back: "10,000 environments are 10,000 connections, and the database dies at 500. You need a connection pool as a service in between, or an interface without connections. It's the most frequent problem in practice, so mention it before you're asked."}
  - {front: "\"Functions should be able to run for three days.\"", back: "No environment lives for so long, because you have to patch servers. So divide it into steps: save the result after each one, and carry on from there. The waiting (\"until the customer pays\") then costs nothing. This is known as durable execution."}
  - {front: "\"Add GPUs.\"", back: "Now a cold start means loading 20 GB of weights, and an idle environment costs dollars instead of fractions of a cent. Keeping warm is expensive, and so is starting cold. So share a GPU between functions with the same model, and plan by model rather than by function."}
  - {front: "\"A whole availability zone fails.\"", back: "Every cell spreads its workers over three zones, and in each there's enough reserve for the failure of one: 150 percent of the need. The remaining zones don't have to start anything new. If you wanted to scale up only then, you'd be competing with everyone else who also wants to."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How do you solve cold starts?\""
tabs:
  - label: Senior
    text: |
      "I keep a pool of prepared containers, and keep environments alive for ten minutes after a call."

      Both right. But ten minutes for whom, and what does it cost?
  - label: Staff
    text: |
      "Most functions are called rarely, so keeping them warm costs more than they bring in. I'd set the time per function from its pattern, and make the start itself cheap: micro virtual machines from a snapshot, and images loaded block by block, as only a few percent are needed. Target: under 1 percent cold, and those under 500 ms."

      Costs, pattern and mechanism belong together.
  - label: Principal
    text: |
      "Whom does it hurt? For events in the background, nobody. For web pages, very much. I'd separate the two in the promise. And what the customer feels is mostly their own initialisation, and not our part. So the greatest lever is showing them that, and offering snapshots after it. That's more a product question than one of infrastructure."

      Looks for the place at which the most is won for the user.
:::

:::quiz
questions:
  - q: "Why is a cell given a fixed maximum size?"
    options: ["To save electricity", "Because databases want it", "So that it never runs in a size that nobody has tested", "Because customers ask for it"]
    answer: 3
    why: "Limits that haven't been found are found by the customers. More cells of a known size are safer than one that keeps growing."
  - q: "Which neighbours are good for an environment on the same server?"
    options: ["Many others of the same function", "None at all", "Only large ones", "Many different customers with independent patterns"]
    answer: 4
    why: "Independent peaks cancel each other out. Equal functions all get busy at the same moment."
  - q: "What do you do with a synchronous call for which there's no room?"
    options: ["Reject it at once with a clear error", "Let it wait until something becomes free", "Give it to another customer's environment", "Silently drop it"]
    answer: 1
    why: "Someone's waiting. A quick no lets them react. A slow yes usually comes too late."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I calculate concurrency, and say what happens when the duration rises?
- Do I know what keeping something warm costs?
- How does an image of 10 GB start without being copied?
- What's the difference between synchronous and asynchronous overload?
- How large may a cell become, and who has tested that?
- Which of our own tools run on this platform?

:::video
youtube_id: xmacMfbrG28
title: "AWS re:Invent 2019: A serverless journey: AWS Lambda under the hood (SVS405-R1)"
channel: AWS Events
minutes: 51
why: "Follow the path of a call, and compare it with your own sketch."
:::
