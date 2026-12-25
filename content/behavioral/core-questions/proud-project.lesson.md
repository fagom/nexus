---
title: A project you're proud of
level: beginner
minutes: 12
summary: The question looks like a gift. It's also where most follow-ups come from, so choose for depth.
outcomes:
  - Choose a project that stands up to twenty minutes of questions
  - Explain technical work to someone who doesn't know your system
  - Say precisely what your part was
key_points:
  - Choose the project you know best in detail, even if another sounds more impressive.
  - First the problem and why it mattered, then the difficulty, then your solution.
  - Prepare three layers, one minute, five minutes and all the way down.
  - Know the numbers, the alternatives and what you'd do differently.
references:
  - {kind: video, title: "8 Real SWE Behavioral Questions (My Exact Answers)", url: "https://www.youtube.com/watch?v=GLq08YXulHM", source: Noah Kim, minutes: 14, why: "Real answers in full, so you can hear length and tone."}
  - {kind: article, title: Work on what matters, url: "https://staffeng.com/guides/work-on-what-matters/", source: Will Larson, minutes: 10, why: "Helps you to see which of your projects had real impact, and why."}
  - {kind: article, title: The 30 most common behavioral questions, url: "https://www.techinterviewhandbook.org/behavioral-interview-questions/", source: Tech Interview Handbook, minutes: 8, why: "Shows how many of them your main project can answer."}
interview:
  - q: What's the most technically difficult thing you've worked on?
    level: intermediate
    a: Make the difficulty understandable first. Say what the obvious solution was and why it failed. Then your approach and the alternative you rejected, with the reason. Difficulty doesn't mean many technologies. A bug that appeared once a week and only under load may be a better answer than a large project that went to plan.
  - q: What would you do differently in that project today?
    level: intermediate
    a: Name something real and specific, with the reason you couldn't see it then. For instance, "I'd run the old and the new system side by side from week one. We only did it at the end, and it found eleven differences that would have been easy to fix early." "Nothing" sounds as if you haven't thought about it.
---
"Tell me about a project you're proud of." At last a friendly question. You talk, the interviewer nods, and then comes: "Why did you use a queue there?" And: "What would have happened with ten times the load?" And: "Who decided that?"

The question is friendly. It's also a drill.

## Choose for depth

Asha has two candidates. One is the migration of a huge customer system. Thirty people, a year, a well-known name. Asha joined in month nine and wrote some of the test scripts. The other is the double invoices: a small thing, two weeks, but Asha knows every corner of it.

The second one wins. The interviewer will go deeper until you say "I don't know that". In your own project, that moment comes late. In someone else's, on the second question.

:::note
kind: tip
title: The five-whys test
text: |
  Take a decision from the project and ask "why?" five times. Why a queue? Because sending could fail. Why not simply try again right away? Because the mail provider would block us… If you still have an answer at the fourth why, the project is yours.
:::

## The problem before the solution

Technical people like to begin with the solution: "We used Kafka and then a consumer in Go…" The listener doesn't yet know what for. Turn it round:

1. **Who had what problem?** In a sentence your neighbour would understand.
2. **Why wasn't it easy?** What does everybody try first, and why did it fail here?
3. **What did you do?** The one idea that solved it.
4. **How do you know that it worked?**

:::slides
title: Asha explains the double invoices
nodes:
  shop: user 0,1.5 Customer
  inv: service 3,1.5 Invoicing
  mail: service 6.4,0.3 Mail provider
  db: db 6.4,2.8 List of | sent invoices
frames:
  - title: The problem
    text: "\"About one customer in five hundred got the same invoice twice. Some paid twice. That meant phone calls, refunds, and lost trust.\" Anyone can follow that."
    links: ["shop ~> inv: orders", "inv -> mail: sends"]
  - title: Why it wasn't easy
    text: "\"Sometimes the provider's answer got lost. Then we didn't know: was it sent, or not? If you try again, some get two. If you don't, some get none.\""
    links: ["inv ~> mail: send", "mail ..> inv: no answer"]
  - title: The idea
    text: "\"I gave each invoice a fixed number, and we write it down before sending. The provider ignores a number it has already seen. So trying again became harmless.\""
    links: ["inv ~> db: note number", "inv ~> mail: send with number"]
  - title: The proof
    text: "\"Since then there hasn't been a double invoice in fourteen months. I'd also built a daily comparison that would raise the alarm.\""
    links: ["db ~> inv: compare daily"]
    hot: [db]
:::

Look at the second frame. It's the most important, because it makes the difficulty visible. If you leave it out, the solution sounds trivial: "So you saved a number." With it, the listener thinks: *ah, that is tricky.*

## Three layers

You don't know how much time you have or how technical the listener is. So prepare three layers, and offer the next one instead of simply unpacking it.

:::compare
tabs:
  - label: One minute
    text: |
      Problem, difficulty, idea, proof. One sentence each. No product names.

      Then: *"Would you like to hear more about the technical part, or about how we introduced it?"*
  - label: Five minutes
    text: |
      Add to that: which alternatives were there, and why not those? Who had to agree? What nearly went wrong?

      This is the length for "tell me more".
  - label: All the way down
    text: |
      What happens if the process crashes between writing it down and sending? How long do you keep the numbers? What does it cost?

      You don't tell this layer. You have it ready.
:::

## Your part

Sooner or later: "And what did *you* do?" Have a clean answer ready that's fair to others.

"There were three of us. I found the cause and designed the solution. Tomas built the comparison. Our lead got the provider to give us access to their test system." That sounds more confident than "well, I did sort of everything", and it stands up if anyone checks.

:::sort
prompt: How does the sentence come across to an interviewer?
buckets: [Clear, Unclear, Too much]
items:
  - {text: "\"We decided after some discussion to change the design.\"", into: Unclear, why: "Who suggested it, and what did you think?"}
  - {text: "\"I designed the data model, and Lena reviewed it and found a gap.\"", into: Clear, why: "Your part, someone else's part, and even a mistake."}
  - {text: "\"Without me the company would have collapsed.\"", into: Too much, why: "Let the result speak. Exaggeration makes people doubt the rest."}
  - {text: "\"I basically built the whole platform.\"", into: Too much, why: "It hardly ever survives the first follow-up."}
  - {text: "\"I was involved in the architecture.\"", into: Unclear, why: "Involved how? In the room, or with the pen in your hand?"}
:::

## Questions that will come

Prepare a sentence or two for each of these, for your main project:

- Why this way and not the obvious one?
- What was the hardest moment?
- How did you know that it worked?
- What broke afterwards?
- What would you do differently today?

The last one is a gift. A specific answer shows that you've kept thinking about it.

:::quiz
questions:
  - q: "Which project do you choose for this question?"
    options: ["One you know down to the details, with a clear effect", "The largest your company has ever run", "The one with the most modern technologies", "The most recent, whatever it was"]
    answer: 1
    why: The follow-up questions decide. Depth beats size, unless you have both.
  - q: "The interviewer doesn't know your field. Where do you begin?"
    options: ["With the architecture diagram", "With an explanation of all the technical terms", "With the team structure", "With the problem somebody had, in everyday words"]
    answer: 4
    why: A problem that people understand carries the technical details later on. Terms without a problem carry nothing.
:::

:::video
youtube_id: GLq08YXulHM
title: "8 Real SWE Behavioral Questions (My Exact Answers)"
channel: Noah Kim
minutes: 14
why: "Pause after each question and answer it yourself first. Then compare length, detail and ending."
:::

:::think
prompt: |
  Explain your main project to someone who doesn't work in software, in four sentences. Then ask them to repeat what the problem was.
answer: |
  If they can repeat the **problem**, you're ready. If they only remember that "something with servers" was involved, the first sentence is too technical. Try to start with a person: "Some customers paid the same invoice twice." Everyone understands that, and even an expert is glad of an easy start.
:::
