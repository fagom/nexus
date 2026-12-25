---
title: Conflict and disagreement
level: beginner
minutes: 13
summary: "\"I get on with everyone\" is the weakest answer there is. Show how you disagree, and what's left standing afterwards."
outcomes:
  - Choose a conflict that's real without being ugly
  - Tell the other side's view so fairly that they'd agree with it
  - Handle the case in which the decision went against you
key_points:
  - Choose a disagreement over something that matters, with a colleague you still respect.
  - The turning point is usually a question. You found out why they saw it differently.
  - Explain the other view as well as your own.
  - Losing an argument and then helping properly is a strong story.
references:
  - {kind: article, title: 2016 letter to shareholders, url: "https://www.aboutamazon.com/news/company-news/2016-letter-to-shareholders", source: "Amazon, Jeff Bezos", minutes: 23, why: "The passage on \"disagree and commit\" that a whole industry has been quoting since."}
  - {kind: video, title: Navigating team friction, url: "https://www.youtube.com/watch?v=lqqBktWqPLo", source: "LeadDev, Lara Hogan", minutes: 30, why: "A talk on where friction in teams comes from and what helps."}
  - {kind: video, title: Behavioral Interview Discussion with Ex-Meta Hiring Committee Member, url: "https://www.youtube.com/watch?v=bBvPQZmPXwQ", source: Hello Interview, minutes: 40, why: "Includes how conflict answers are read by the other side."}
interview:
  - q: Tell me about a time you disagreed with your manager.
    level: intermediate
    a: Pick a case with a real stake. Say what the manager wanted and the good reason behind it. Then how you raised your concern, ideally in private, early and with something concrete such as a number or a small test. Finish with the decision, whichever way it went, and how you carried it. It counts for more that you spoke up and stayed reliable than that you were right.
  - q: How do you deal with a colleague who's difficult to work with?
    level: beginner
    a: Describe behaviour, not character. "He rejected my reviews without giving a reason" and not "he was arrogant". Say what you asked, what you learned about the cause, and what you agreed on. If it didn't get better, say when you brought someone else in, and that you told the colleague first.
---
"Tell me about a conflict at work."

"Hm, I honestly get on with everyone."

The interviewer smiles and writes: *no evidence.* Perhaps also: *avoids disagreements.* Because where people care about their work, they sometimes want different things. Anyone who's never noticed either wasn't there or didn't say anything.

## What they want to know

Nobody's interested in who was right. They want to see three things:

- Do you **say** it when you see something differently?
- Can you **understand** why the other person sees it that way?
- Can you **work together** afterwards, whatever the decision was?

## Choose the right fight

:::sort
prompt: Is this conflict suitable for an interview?
buckets: [Suitable, Too small, Better not]
items:
  - {text: "Tabs or spaces", into: Too small, why: "Nothing depended on it. It says nothing about you."}
  - {text: "You wanted to ship in two steps, a colleague wanted everything at once", into: Suitable, why: "Two sensible views, and something real at stake."}
  - {text: "A colleague who was lazy and was eventually sacked", into: Better not, why: "You're the hero, they're the villain. The interviewer doesn't believe it, or wonders what you left out."}
  - {text: "Security wanted to stop a release that a customer was waiting for", into: Suitable, why: "Both sides have a good reason. That's what makes it interesting."}
  - {text: "A harassment case you're involved in", into: Better not, why: "Serious, and in the wrong place here. It belongs with people who can help, and not in an interview."}
:::

A good sign: you could explain the other person's position so well that they'd nod if they were listening in.

## The turning point is a question

Let's take Asha again. Two teams, one login service, both want their own. The first attempt goes like this: Asha argues that two services are wasteful. The other team argues that theirs is faster. They repeat it, a little louder each time.

:::slides
title: How an argument gets unstuck
nodes:
  a: user 0,1.4 Asha
  b: user 7,1.4 Marek | other team
  wa: note 0,3.2 One service | cheaper audit
  wb: note 7,3.2 Our own | faster
  why: note 3.5,3.2 Three weeks | of waiting last year
  sol: service 3.5,0 One service | both may change it
frames:
  - title: Position against position
    text: "Both say what they want. There's no way out, because one service can't be two at the same time."
    links: ["a -> wa", "b -> wb"]
  - title: The question
    text: "Asha asks: \"What would go wrong for you with a shared service?\" That's no rhetorical question. Asha doesn't know."
    links: ["a ~> b: what worries you?"]
  - title: The reason underneath
    text: "Marek tells of a change that his team waited three weeks for. They don't want their own service. They don't want to wait any more."
    links: ["b ~> why: remembers"]
    hot: [why]
  - title: A third way
    text: "One service, and Marek's team can change it themselves, with a reviewer of their own. Both reasons are taken care of, though neither got exactly what they'd asked for."
    links: ["a ~> sol: builds", "b ~> sol: changes it"]
    hot: [sol]
:::

What people demand is their **position**. Why they demand it is their **interest**. Positions collide head-on. Interests often fit side by side. If you tell a conflict story, tell the moment in which you got from one to the other.

:::note
kind: insight
title: The sentence that counts
text: |
  In nearly every strong conflict story there's a sentence like this: "Then I understood that it was really about…" If yours hasn't got one, ask yourself what the other person was worried about. If you still don't know today, it probably isn't the right story.
:::

## When you lose

Sometimes the decision goes against you. These are often the better stories, because they show more.

:::compare
title: The decision was wrong, in your view
tabs:
  - label: Sulking
    text: |
      "I'd said straight away that it wouldn't work. Then I did my part and waited. Three months later it blew up, and I was right."

      Being right was the smallest thing here. You saw the problem coming and let the others walk into it.
  - label: Giving in
    text: |
      "Well, he's the boss. So I did it."

      Reliable, but the interviewer doesn't learn whether you ever really spoke up.
  - label: Disagree, then help
    text: |
      "I thought the date was too risky, and I said so, with a list of the three things that could go wrong. The team decided to go ahead, because a customer was waiting. So I asked what we could do to notice early if one of the three occurred. We built two alarms. One of them did go off, and we had it fixed in an hour."

      A clear objection, a decision respected, and real help. That's called **disagree and commit**.
:::

There's a limit to it. If something is illegal, unsafe or harms people, you don't carry it along. Then you go further, openly and with facts. That can make a very strong story, if you can tell it calmly.

## Tone

You're speaking about someone who isn't in the room. The listener notices how. Leave out names. Describe what the person **did**, not what they **are**: "She'd rejected the design twice" and not "she was stubborn". Say something good about them that's true.

And don't be afraid of your own share: "I'd announced it in the big meeting instead of talking to him first. That was clumsy." Half a sentence like this makes the rest more believable.

:::quiz
questions:
  - q: "Which sentence makes a conflict story stronger?"
    options: ["\"In the end he had to admit that I was right.\"", "\"He's known for being difficult.\"", "\"Then I realised that he'd had to clear up after exactly this kind of change last year.\"", "\"Luckily my manager settled it.\""]
    answer: 3
    why: It shows that you looked for the reason behind the position. The others show a victory, a judgement or somebody else's work.
  - q: "Your suggestion was turned down. What's the strongest ending?"
    options: ["You carried on quietly with your version", "You helped to make the chosen way succeed, and watched for the risk you'd named", "It failed, just as you'd predicted", "You changed teams soon afterwards"]
    answer: 2
    why: It proves two things at once. You speak up, and people can rely on you afterwards.
:::

:::video
youtube_id: lqqBktWqPLo
title: "Navigating team friction | Lara Hogan | #LeadDevLondon"
channel: LeadDev
minutes: 30
why: "Useful for telling the story, and even more useful for the next real argument."
:::

:::think
prompt: |
  Think of a disagreement from the last year. Tell it in three sentences **from the other person's point of view**, so that they'd agree with every word.
answer: |
  If that's easy, you have a good interview story. If it sounds unfair ("I wanted to block progress because I dislike change"), you don't know their reason yet. You could even ask them now: "What was it really about for you, back then?" It makes a better story, and often a better working relationship.
:::
