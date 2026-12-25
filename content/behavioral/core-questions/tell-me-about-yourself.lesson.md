---
title: Tell me about yourself
level: beginner
minutes: 11
summary: The first question of almost every interview is the only one you can count on. Ninety seconds that decide what you talk about next.
outcomes:
  - Build an introduction from present, past and future
  - Leave hooks that lead to your best stories
  - Answer "why do you want to leave?" and "why us?" without squirming
key_points:
  - They're asking for a selection that fits this job, and not for your life story.
  - Present, past, future is an order that works for nearly everybody.
  - Whatever you mention, you'll be asked about. So mention what you want to talk about.
  - Explain a change by what you're moving towards.
references:
  - {kind: article, title: Crafting the perfect self introduction, url: "https://www.techinterviewhandbook.org/self-introduction/", source: Tech Interview Handbook, minutes: 8, why: "Templates and examples for software engineers."}
  - {kind: video, title: Tell Me About Yourself - Structure a Strong Answer, url: "https://www.youtube.com/watch?v=es7XtrloDIQ", source: Jeff Su, minutes: 9, why: "A clear structure for the opening, with examples from different jobs."}
  - {kind: video, title: "Why Do You Want to Work Here? (Answer this Tricky Question)", url: "https://www.youtube.com/watch?v=x-4MewJpaso", source: Jeff Su, minutes: 9, why: "The question that usually follows, and just as often goes badly."}
interview:
  - q: Tell me about yourself.
    level: beginner
    a: "Around ninety seconds. Start with the present: what you do and what you're responsible for. Then one or two stops from the past that explain how you got good at it. Then why this job is the sensible next step. End on purpose, for example with \"I'm happy to say more about the migration, if that's useful\"."
  - q: Why are you looking for a new job?
    level: beginner
    a: "Give a true reason that points forwards: a larger system, closer contact with users, a field you want to learn. If the reason is unpleasant, such as a round of redundancies, say so in one calm sentence and move on. Don't run down your employer, because the listener will picture you talking about them one day."
---
Someone sits down across from you at a wedding and asks, "So, what do you do?" You don't answer with your school leaving certificate. You look at the person, think briefly about what might interest them, and say two or three sentences.

"Tell me about yourself" is the same question in a meeting room. Even so, many people start with the year they graduated.

## What the question is for

It has three jobs, and none of them is a test:

- The interviewer is still arriving and wants to hear your voice.
- They're looking for a place to start asking.
- They want to know whether you've understood what the job is about.

The second is the interesting one. What you mention now shapes the next forty minutes. If you say "and I also did a bit of machine learning at university", you may spend ten minutes on something you've forgotten.

## Present, past, future

:::slides
title: Asha's ninety seconds
frames:
  - title: Present
    text: "What do you do, and what are you responsible for? Two or three sentences. It answers the question people really have: who's sitting here?"
    viz:
      - type: lines
        values: ["I'm a backend developer at a company that makes accounting software.", "My team looks after invoices, about two million a month.", "I'm responsible for the part that sends them out."]
        tones: {0: active, 1: active, 2: active}
  - title: Past
    text: "One or two stops that explain how you got here. Leave out the others, however long they took. Asha places a hook here: the shared login service."
    viz:
      - type: lines
        values: ["I started in support, so I know what customers ring up about.", "Last year I got two teams to share one login service", "just before an audit. That's the work I enjoy most:", "the technical part, and getting people to agree."]
        tones: {1: found, 2: found}
  - title: Future
    text: "Why this job, and why now? One sentence that could only be about this company."
    viz:
      - type: lines
        values: ["What draws me to you is that several products share", "one platform here. That's exactly the kind of problem", "I'd like to work on more."]
        tones: {0: blue, 1: blue, 2: blue}
  - title: Stop
    text: "End on purpose. Otherwise you'll hear yourself say 'yes… so…', and the introduction frays."
    viz:
      - type: lines
        values: ["I'm happy to say more about the login story,", "or about how we send invoices, whichever suits you."]
        tones: {0: done, 1: done}
:::

Asha's support job lasted eight months and gets a sentence, because it explains something. A two-year job in between isn't mentioned at all. That isn't hiding anything, since it's on the CV. This is a selection.

:::note
kind: insight
title: Hooks
text: |
  A **hook** is a half-sentence that invites a question: "…just before an audit". The interviewer nearly always bites, because you've given them something concrete. Place two, both leading to stories you've prepared.
:::

## The usual ways to lose them

:::sort
prompt: What's wrong with each opening?
buckets: [Too early, Too general, Fine]
items:
  - {text: "\"I was born in Nagpur, and I got my first computer when I was nine…\"", into: Too early, why: "Charming, but you're spending your ninety seconds on year nine."}
  - {text: "\"I'm a motivated team player with a passion for clean code.\"", into: Too general, why: "It would fit anyone. Nothing to ask about."}
  - {text: "\"I look after the search in an online shop, around 300 requests a second.\"", into: Fine, why: "Present, concrete, and you can ask about it right away."}
  - {text: "\"I studied from 2014 to 2018, then I did an internship, then…\"", into: Too early, why: "That's the CV read aloud. They have it in front of them."}
  - {text: "\"I've done a bit of everything, really.\"", into: Too general, why: "Maybe true. Pick two things from it that matter for this job."}
:::

## Why do you want to leave?

Often the next question. It sounds like a trap, and isn't meant as one. They want to know whether what bothers you will bother you here as well.

Speak about what you're **moving towards**, and keep it true.

:::compare
tabs:
  - label: Moving away
    text: |
      "My manager doesn't listen, the code is a disaster, and nobody here cares about tests."

      It might all be true. The listener still wonders what you'll say about them in two years' time.
  - label: Moving towards
    text: |
      "I've learned a lot in four years, above all how to run something reliably. The product is mature now, and there's little new to build. I'd like to work on a system that's still growing."

      Equally honest, and it explains why **this** job helps.
  - label: Something unpleasant
    text: |
      "The company let a third of its staff go in October, and my team was among them. I used the time to finish a course on databases, and now I'm looking for a team with long-term plans."

      One sentence of facts, no apology, then forwards. Redundancies, breaks for family or illness are normal. You don't owe anyone medical details.
:::

## Why us?

Here the interviewer hears "you have an exciting product and a great culture" eight times a week. Fifteen minutes of preparation is enough to stand out. Look for **one** concrete thing: a post on their engineering blog, a feature you've used, a problem that this kind of company must have.

"I read how you moved your search over without switching it off. I had the same problem on a smaller scale, and I'd like to know how you solved the last ten percent." That's a reason, and a conversation starter too.

:::quiz
questions:
  - q: "You've only two minutes and three possible stops from your past. Which do you mention?"
    options: ["All three, briefly, to be complete", "The most prestigious employer", "The one that best explains why you suit this job", "The most recent, always"]
    answer: 3
    why: The introduction is a selection for this conversation. The most recent job is often right, but not because it's the most recent.
  - q: "You mention a technology you last used five years ago. What's the risk?"
    options: ["None, more is better", "You'll be asked about it and have little to say", "It makes you look old", "The interviewer might not know it"]
    answer: 2
    why: Everything you say is an invitation to ask. Only invite where you're at home.
:::

:::video
youtube_id: es7XtrloDIQ
title: Tell Me About Yourself - Structure a Strong Answer
channel: Jeff Su
minutes: 9
why: "Try the structure on your own introduction, then compare it with present, past, future. Use whichever comes more naturally."
:::

:::think
prompt: |
  Write your introduction with at most five key words per part, and say it aloud. Which two questions would *you* ask next?
answer: |
  Those are your hooks. If they lead to your best stories, you're done. If they lead somewhere you'd rather not go, change the sentence that provoked them. And if no question comes to mind, the introduction is still too general. Swap one adjective for a number, or for something that happened.
:::
