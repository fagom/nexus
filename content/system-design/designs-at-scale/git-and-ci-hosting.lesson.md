---
title: "Design: hosting for Git and CI"
level: staff
minutes: 30
summary: "One push takes a second. After that, thousands of machines want to read the same code, run it and report back. How you store repositories safely, start 70 million jobs a day, and don't become the entrance for attackers."
outcomes:
  - Explain why one push triggers thousands of reads, and make them cheap
  - Replicate a repository so that a push is never half done
  - Schedule CI jobs fairly, with a fresh machine for each one
  - Recognise a build system as the most dangerous place in a company
key_points:
  - In Git, almost everything is unchangeable. Only the small pointers change, and they're the hard part.
  - First the content, then the pointer. That way a broken-off push leaves nothing broken behind.
  - A push is one write and thousands of reads. Prepare the answer once.
  - Every job gets a fresh machine, because code from strangers was running on the old one.
  - Whoever may change your build steps may do anything that your build may do.
references:
  - {kind: article, title: Building Git infrastructure for agent-scale development, url: "https://blog.github.com/engineering/architecture-optimization/building-git-infrastructure-for-agent-scale-development/", source: GitHub, why: "Current figures from 2026, and an honest description of where the old design reaches its limits."}
  - {kind: article, title: Stretching Spokes, url: "https://github.blog/engineering/infrastructure/stretching-spokes/", source: GitHub, minutes: 11, why: "How a push reaches several replicas at once, and what every round trip costs."}
  - {kind: article, title: "Let's talk about GitHub Actions", url: "https://github.blog/news-insights/product-news/lets-talk-about-github-actions/", source: GitHub, minutes: 8, why: "From 23 to 71 million jobs a day, and what the rebuild cost."}
  - {kind: article, title: "tj-actions/changed-files is compromised", url: "https://www.stepsecurity.io/blog/harden-runner-detection-tj-actions-changed-files-action-is-compromised", source: StepSecurity, why: "The bad day of this lesson, by those who discovered it."}
  - {kind: video, title: The future of git at scale, url: "https://www.youtube.com/watch?v=pXdabSCz4JA", source: GitHub, minutes: 26, why: "What Git itself can do about large repositories."}
interview:
  - q: How do you store a repository on three servers so that they always agree?
    level: staff
    a: The objects are unchangeable and named by their content, so I can copy them to all three in any order without any danger. What needs care are the pointers, so the branches. For them, all replicas are asked whether they can carry out the change, and only when a majority has said yes is it done. A replica that didn't take part is marked as out of date, gets no more reads, and is repaired. And I keep a checksum over all pointers, so I can compare replicas cheaply and find deviations.
  - q: A thousand CI jobs clone the same repository at the same time. What do you do?
    level: staff
    a: They all want the same thing, so it's calculated once. I store the finished pack for a commit and deliver it a thousand times, ideally through a cache near the runners. Then I look at whether they need everything. A build normally needs one state and not twenty years of history, so a shallow clone. And if a cache isn't there yet, one request builds it, and the others wait for this one instead of building it themselves. Otherwise the server compresses the same data a thousand times.
  - q: How do you keep one customer from occupying all the CI machines?
    level: staff
    a: Each customer has their own queue and a limit on simultaneous jobs. When a machine becomes free, the customer with the smallest share at that moment gets it, and not the oldest job overall. That way someone with 10,000 jobs in the queue can't push away someone with one. Within a customer I let them decide on the order, for instance by letting new pushes replace old ones that have been superseded. I'd measure the waiting time at the 95th percentile per customer size, as the average hides that the small ones are waiting.
---
You type `git push`. One second, done.

What you don't see: at the same moment, forty machines wake up. Each fetches your code, installs three hundred packages, and runs tests. A deployment's waiting for the result. Six colleagues get a message. A scanner looks for passwords.

And lately, it's not only you who's pushing. In September 2026 alone, developers **and agents** made **7.38 billion commits** on GitHub, more than five times as many as the year before.

Today we're building the platform behind it. Two systems, actually: a very careful store, and a very wild fleet of machines. Ten minutes for you: which of the two worries you more?

## 1. What are we building?

- Store **repositories**: push, fetch, branches, pull requests
- Run **jobs** when something's pushed: tests, builds, deployments
- **70 million jobs a day**, five minutes on average
- A push takes under a second, and after "ok" it's **never gone**
- A job starts within 10 seconds
- The code in the jobs is from strangers

We leave out the website, search and code review.

## 2. The calculation

**Reading and writing.** According to GitHub, there were 473 billion Git events in August 2026. That's around **177,000 a second**, day and night. The busiest single repository alone got about a billion requests in that month, 370 a second. For *one* folder of files.

**Jobs.** 70 million a day are 810 starts a second. With five minutes each, **243,000 run at the same time** on average, and in the American afternoon perhaps three times that. That's a cloud of its own.

And how do the two fit together?

:::bars
title: What a single push triggers
unit: " accesses"
caption: "Assumed for a medium-sized company: one push, 40 jobs, each fetching the code, the packages and an image, and reporting back."
items:
  - {label: "Writes to the repository", value: 1}
  - {label: "Reads from the repository", value: 60}
  - {label: "Fetching packages and images", value: 400}
:::

:::note
kind: insight
title: One write, thousands of identical reads
text: |
  All forty jobs want **the same commit**, in the same minute. That's the easiest load in the world, if you calculate the answer once. And it's the worst, if you calculate it forty times, because packing a repository is hard work for the processor.
:::

## 3. How Git stores things

You need this in order to understand the rest, and most candidates skip it.

Git consists of two kinds of things. **Objects** are files, folders and commits. Each is named after its content. An object is therefore **never changed**: different content, different name. And **pointers** (branches, tags) are tiny: *"main points to commit 9f2c"*.

:::slides
title: What happens during a push
frames:
  - title: Before
    text: "`main` points to commit A. The objects belonging to it are there."
    viz:
      - {type: table, title: Pointers, cols: [Name, Points to], cells: [["main", "A"]]}
      - {type: table, title: Objects, cols: [Name, Kind], cells: [["A", "commit"], ["f1", "file"]]}
  - title: First the objects
    text: "The new objects arrive. Nobody can see them yet, as no pointer leads there. If the connection breaks off now, they're just rubbish that's cleared away later."
    viz:
      - {type: table, title: Pointers, cols: [Name, Points to], cells: [["main", "A"]]}
      - {type: table, title: Objects, cols: [Name, Kind], cells: [["A", "commit"], ["f1", "file"], ["B", "commit"], ["f2", "file"]], tones: {"2,0": amber, "2,1": amber, "3,0": amber, "3,1": amber}}
  - title: Then the pointer
    text: "One tiny step: `main` from A to B, but only if it's **still at A**. If somebody else was quicker, there's a no. You know this message."
    viz:
      - {type: table, title: Pointers, cols: [Name, Points to], cells: [["main", "B"]], tones: {"0,1": done}}
      - {type: table, title: Objects, cols: [Name, Kind], cells: [["A", "commit"], ["f1", "file"], ["B", "commit"], ["f2", "file"]], tones: {"2,0": done, "2,1": done, "3,0": done, "3,1": done}}
:::

This order is the whole secret of security: **content first, then the pointer.** You can use it nearly everywhere, by the way, from databases to deployments.

## 4. Deep dive 1: three copies that agree

A server dies. So every repository's on three, in different locations.

:::slides
title: A push reaches three places
nodes:
  d: client 0,1.6 You
  p: gateway 4.8,1.6 Proxy
  a: server 10.4,0 Replica 1
  b: server 10.4,1.6 Replica 2
  c: server 10.4,3.2 Replica 3 | far away
frames:
  - title: Send the objects to everyone
    text: "At the same time, and without any agreement. They're unchangeable, so nothing can get mixed up."
    links: ["d ~> p", "p ~> a", "p ~> b", "p ~> c"]
    hot: [p]
  - title: Ask everyone
    text: "“Can you move `main` from A to B?” Each checks and locks. This is a vote."
    links: ["p ~> a: can you?", "p ~> b: can you?", "p ~> c: can you?"]
    hot: [a, b, c]
  - title: The majority decides
    text: "Two say yes. That's enough. All of them are told to do it, and you get your “ok”."
    links: ["a ~> p: yes", "b ~> p: yes"]
    hot: [p]
  - title: The third was asleep
    text: "It's now out of date. It gets no more reads until it's caught up. A checksum over all the pointers shows whether it's the same as the others."
    links: ["p ..> c: repair"]
    hot: [c]
:::

GitHub has described how expensive that is across long distances. A round trip across the USA takes 60 to 80 ms, and their procedure needed four of them. So the trick is to do as much as possible **at the same time**: while one replica's still locking, the other's already calculating.

And here's the limit of this design, which GitHub itself described in 2026. The copies are there for safety **and** for reading. If you need more reading capacity, you add another copy. But **every copy takes part in each push**, so the more copies there are, the slower writing becomes. For most repositories, that never matters. For the busiest, it's a ceiling.

:::compare
title: How do you get past the ceiling?
tabs:
  - label: Larger servers
    text: |
      Works for a while. Then a monorepo with 3,000 agents comes along.
  - label: Copies for reading only
    text: |
      Three take part in the vote, and any number of others follow behind.

      Then somebody reads right after the push, and their commit isn't there yet. The CI fails with *"commit not found"*, a thoroughly confusing error. So send along the desired state: *"wait until you know B."*
  - label: Separate safety from speed
    text: |
      Durable storage in one place (object storage, a log), and in front of it any number of throw-away servers that only calculate and cache.

      The same idea as with modern databases. It's the direction the large providers are moving in, and a lot of rebuilding.
:::

## 5. Deep dive 2: a thousand times the same clone

- **Prepare the answer once.** The finished pack for commit B is stored, and delivered a thousand times. The first who asks builds it, and the others wait for this one.
- **Send less.** A test needs the current state and not twenty years of history. With a shallow clone, 4 GB often turn into 100 MB.
- **Not at all.** If the runner has yesterday's state in its image, only the difference is fetched.
- **Keep it tidy.** After 10,000 small pushes, there are 10,000 small packs, and each read has to look through all of them. So they're combined in the background, all the time. If this falls behind, *everything* gets slower, slowly and without an alarm. Monitor the number of packs per repository.

## 6. Deep dive 3: 800 jobs a second

:::slides
title: From the push to the result
nodes:
  g: stream 0,1.6 Event | pushed
  w: service 4.4,1.6 Workflow | which steps?
  q: queue 9,1.6 Queues | per customer
  s: service 13.4,1.6 Distribution
  r: server 17.8,0 Fresh VM
  c: cache 13.4,3.6 Package cache
frames:
  - title: What's to be done?
    text: "The workflow reads the file from the repository, and makes a plan from it: 40 jobs, some wait for others."
    links: ["g ~> w"]
    hot: [w]
  - title: Get in line, by customer
    text: "Each customer has their own queue. 10,000 jobs from a large customer mustn't stand in front of one from a small one."
    links: ["w ~> q"]
    hot: [q]
  - title: Who's next?
    text: "Whoever has the least running at the moment, measured by what they've booked. Not whoever's been shouting for longest."
    links: ["q ~> s"]
    hot: [s]
  - title: A machine nobody's ever used
    text: "Taken from a supply of ready ones. After the job, it's **destroyed**, however short it was."
    links: ["s ~> r"]
    hot: [r]
  - title: Packages from nearby
    text: "Without a cache, every job downloads the same 300 packages from the internet. That's slow, and makes you dependent on strangers' servers."
    links: ["c ~> r"]
    hot: [c]
:::

Why destroy it? Because strangers' code has been running on it. It could have left something behind for the **next** job, which perhaps belongs to someone else and has the keys to production.

And the state of a job has to survive the death of **every** component. Machine gone? After two missing signs of life, the job counts as failed, and is run again if the customer wants that. But careful with *deployment* jobs: twice isn't harmless there. So never repeat automatically, unless the job says that it can stand it.

:::quiz
questions:
  - q: "Why does the job send signs of life, instead of the platform simply waiting for the result?"
    options: ["For the statistics", "To keep the network awake", "So that the customer sees something", "Because a machine that's died can no longer say that it's dead"]
    answer: 4
    why: "Silence is the only sign of a crash. Without a deadline, the job would be \"running\" for ever, and everything that depends on it would wait."
  - q: "An aborted push has transferred half of its objects. What's the state of the repository?"
    options: ["Unchanged for everyone, since no pointer has moved", "Damaged", "Half of the files are new", "Locked until somebody tidies up"]
    answer: 1
    why: "Objects without a pointer are invisible. At some point they're cleared away."
:::

## 7. The most dangerous machine in the company

Think about what a CI job is allowed to do: read all the code. Fetch passwords. Create a new version. Deliver it to production. **And it runs whatever's written in a file.**

:::sort
prompt: Should this job get the secrets?
buckets: ["Yes, narrowly", "No"]
items:
  - {text: "Tests for a pull request from a stranger", into: "No", why: "The stranger wrote the code. They'd simply print out the secrets."}
  - {text: "Delivery from the main branch, after approval", into: "Yes, narrowly", why: "Only for this environment, only for a few minutes."}
  - {text: "A job that posts a comment on a pull request", into: "Yes, narrowly", why: "Only the right to comment, and in a separate job that doesn't run any of the stranger's code."}
  - {text: "Nightly tests that need a test database", into: "Yes, narrowly", why: "Access to the test database, and nothing else. No production keys \"because they're there anyway\"."}
:::

The best secret is one that **doesn't exist**. Instead of a stored password, the job gets a signed identity card from the platform: *"I'm the delivery job from repository X, branch main."* The cloud checks this, and gives out access for ten minutes. There's nothing to steal that would still be of any use tomorrow.

## 8. The bad day

March 2025. More than **23,000 repositories** use a small, practical building block in their build files. It says which files have changed. In the file it looks like this:

> `uses: tj-actions/changed-files@v35`

What does `@v35` mean? It's a **tag**, a pointer. And pointers can be moved.

Someone gained access to the project, wrote a malicious commit, and moved nearly **all of the version tags** to it, the old ones as well. From this moment on, the stranger's code ran with every build. It searched the memory of the machine for secrets, and wrote them **into the build log**. For public projects, anyone can read that.

Nobody had updated anything. Nobody had done anything wrong that wasn't in every manual. It was noticed because a security company's tool saw a connection to an address that had never appeared in this build before.

:::think
prompt: |
  Remember section 3: objects are unchangeable, pointers aren't. What follows from this, for users and for **you** as the platform? And which three things in your design would have limited the damage, even though the malicious code was running?
answer: |
  **For users:** refer to the content and not to the pointer. `@9f2c...` instead of `@v35`. The fingerprint can't be moved. The price: you have to do updates deliberately. A tool can suggest them, and a person looks at them.

  **For the platform:** the safe way has to be the convenient one. Tags for published building blocks can be made **immutable**: once published, `v35` always points to the same thing. Then the attack wouldn't have been possible for anybody, not even for those who've never heard of fingerprints. It's always better to fix something in one place than to teach a million users.

  **Limiting the damage:**

  1. *Less to steal.* If this job had no secrets, because it only checks which files have changed, there'd have been nothing in memory. Permissions per job and not per workflow.
  2. *Short-lived instead of stored.* An identity card that's expired after ten minutes is worthless in a log.
  3. *Restrict and record the network.* A list of permitted destinations. This is precisely how it was discovered.

  And one for the emergency: can you say within an hour **which** of your repositories ran this building block between 12 and 15 March, and which secrets they had at the time? Whoever couldn't had to change everything. A list of all the ingredients of each build is boring, until that day.
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"One repository, 300 GB, 5,000 developers.\"", back: "Nobody fetches everything any more. The client only gets the folders it needs, and file contents only when they're opened. In CI the build system calculates from the dependencies which tests the change affects at all. 40 instead of 40,000. This is the largest lever, far ahead of any hardware."}
  - {front: "\"A thousand agents push into the same repository every minute.\"", back: "As long as each has its own branch, it's a question of quantity. The difficulty's `main`: whoever's second has to merge again and test again. So a queue for merging that tests several changes **together**, and splits up the group if something breaks. And thousands of dead branches have to be cleared away, because each one's a pointer that's sent along with every fetch."}
  - {front: "\"Customers want to use their own machines.\"", back: "Then their runner calls **you**, and not the other way round, as no company opens its firewall. It asks for work, gets a job and a short-lived key. You don't control cleanliness there. So warn against using it for public projects, since any stranger could run code in the customer's network."}
  - {front: "\"The CI bill is too high.\"", back: "Look at what's running for nothing. Superseded pushes: cancel them. The same tests with the same input: take the result from last time. Tests that fail at random and are run three times: quarantine, with an owner. After that, you can talk about cheaper machines."}
  - {front: "\"GitHub is down, and we can't deploy anything.\"", back: "A question for every customer of such a platform. An emergency path has to exist that works without it: a copy of the code, the last finished package in your own store, and a documented manual delivery that's practised twice a year. Especially since you want to deliver most urgently on the day everything's broken."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How do you make CI faster?\""
tabs:
  - label: Senior
    text: |
      "Run jobs in parallel, cache packages, shallow clones and larger machines."

      All of that brings something, and quickly.
  - label: Staff
    text: |
      "I look at where the time goes: waiting, preparing, testing. In many companies, 40 percent of it is waiting and preparing. Ready machines help with that, with the repository from this morning in the image. Then only the tests that are affected. And I'd measure the time from the push to the *usable* answer, including repeats for random failures."

      Measures the whole path, as the developer experiences it.
  - label: Principal
    text: |
      "What do we use the ten minutes for? If a change is certain after 90 seconds in 95 percent of cases, I'd say so then, and let the rest run on in the background, with automatic rollback. With agents, this matters even more, since they're waiting for the answer in order to continue. Then CI isn't a gate any more but the feedback loop, and its speed decides on how quickly the whole company learns."

      Questions what the waiting is for, and sees what it's about to be used for.
:::

:::quiz
questions:
  - q: "Why does `uses: something@v35` carry a risk?"
    options: ["v35 is too old", "A tag is a pointer that somebody can move to different code", "Tags are slower", "It costs licence fees"]
    answer: 2
    why: "Only the fingerprint of a commit is unchangeable. Or a platform that prevents tags from being moved."
  - q: "What's the drawback of adding ever more full replicas for reading?"
    options: ["They become inaccurate", "There aren't enough names", "Each takes part in every push, so writing gets slower", "Git allows only three"]
    answer: 3
    why: "That's the ceiling that GitHub describes. Separate safety (few copies) from reading speed (many caches)."
  - q: "Which queue is fair between customers?"
    options: ["A single one, the oldest job first", "The shortest job first", "By random choice of the job", "One per customer, and the turn goes to whoever has the smallest share at that moment"]
    answer: 4
    why: "Otherwise whoever submits 10,000 jobs gets 10,000 times as many turns."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I explain what's unchangeable in Git, and what isn't?
- When exactly does a push count as saved?
- How often is the same pack calculated for 1,000 jobs?
- What happens to a machine after a job?
- Which job knows which secrets, and for how long?
- How do I find out within an hour who's used a malicious building block?

:::video
youtube_id: pXdabSCz4JA
title: "The future of git at scale"
channel: GitHub
minutes: 26
why: "What Git itself has learned for large repositories: partial clones, and only the folders you need."
:::
