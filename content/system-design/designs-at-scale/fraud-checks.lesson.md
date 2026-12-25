---
title: "Design: fraud checks inside a payment"
level: staff
minutes: 30
summary: "A hundred milliseconds to decide whether that's really you. One payment in a thousand is fraud, and each false alarm insults an honest customer. How you decide when you can never be certain."
outcomes:
  - Calculate why even a very good detector is mostly wrong
  - Set the threshold by cost, and not by feeling
  - Calculate features in milliseconds that are correct in training too
  - Decide what happens to payments when the check itself fails
key_points:
  - With rare events, most of the alarms are false. Always calculate that first.
  - There are more than two answers. Between yes and no there's "please confirm".
  - What was known at the time counts. Not what we know today.
  - You never see the truth about the payments that you blocked.
  - The question of what happens when the check fails is decided on a calm day.
references:
  - {kind: article, title: "How we built it: Stripe Radar", url: "https://stripe.com/blog/how-we-built-it-stripe-radar", source: Stripe, minutes: 9, why: "Over 1,000 features, under 100 milliseconds, 0.1 percent false blocks. The figures for this lesson."}
  - {kind: article, title: "A primer on machine learning for fraud detection", url: "https://stripe.com/guides/primer-on-machine-learning-for-fraud-protection", source: Stripe, why: "Explains precision, recall and thresholds using payments."}
  - {kind: docs, title: Protect yourself from card testing, url: "https://docs.stripe.com/disputes/prevention/card-testing", source: Stripe, why: "How somebody tries out thousands of stolen cards at your shop, and what helps."}
  - {kind: article, title: "PayPal: German banks apparently blocked payments of billions of euros", url: "https://www.heise.de/en/news/Paypal-German-banks-apparently-blocked-payments-of-billions-of-euros-10622936.html", source: heise online, minutes: 3, why: "The bad day of this lesson: what happens if the filter fails."}
  - {kind: video, title: "Unmasking modern fraud: from card testing to AI exploits", url: "https://www.youtube.com/watch?v=nZuKLiq4Id4", source: Stripe Developers, minutes: 21, why: "What attackers really do, from those who see it every day."}
interview:
  - q: Your model has 99.9 percent accuracy. Is that good?
    level: advanced
    a: That says nothing. If one in a thousand payments is fraud, a model that always says "fine" has 99.9 percent accuracy too. I look at two figures. What share of the fraud do we find, and what share of our blocks were honest customers? Then I convert both into money, because a missed fraud of 500 euros costs something different from a rejected coffee. The threshold is set where the total is smallest, and that differs by shop and amount.
  - q: Where do the labels for training come from?
    level: staff
    a: From complaints, which arrive weeks later, as people don't look at their statement every day. So the last few weeks look too good, and I may only train with data that are old enough, or have to allow for the missing part. The second gap's worse. I never find out whether blocked payments really were fraud. That's why I let a tiny random share of the doubtful ones through deliberately, limited by amount. It costs money, and it's the only honest measurement of the threshold.
  - q: The feature store isn't answering. What happens to the payment?
    level: staff
    a: The check has a fixed time budget, and it answers in every case. If individual features are missing, the model calculates with a default value, and we've trained it with gaps too. If the model fails, simple rules take over that run locally, so block lists, amount limits, frequency by card. If those fail as well, the amount decides. Small ones go through, large ones have to be confirmed by the customer. The risk for each of these stages has been calculated in euros beforehand and signed off by the risk team.
---
You're standing at a till abroad. The card's rejected. Behind you, eleven people are waiting.

It's **your** card. There's enough money in the account. But somewhere, a program has decided in 80 milliseconds that this isn't you.

And at the same time, somebody with your stolen card number is buying three gift cards online. That went through.

Both mistakes were made by the same system. If you make it stricter, you get more of the first. If you make it more lenient, more of the second. **There's no setting without mistakes.** Ten minutes for you: how do you decide where to put the dial?

## 1. What are we building?

The check inside a payment provider. For each payment, it says: let through, block, or have it confirmed.

- **5,000 payments a second**, 20,000 at peak
- An answer in under **100 ms**, since the customer's waiting, and other parties need time too
- About one payment in a thousand is fraudulent
- Shops can set their own rules
- Every decision can be explained later

We leave out money laundering (this takes days and not milliseconds) and the investigators' tools.

## 2. The calculation

Take a million payments. 1,000 of them are fraud. Your model is good: it finds **80 percent** of the fraud, and only blocks **0.1 percent** of honest customers by mistake. (Stripe names this 0.1 percent for its own system.)

- Fraud found: **800**
- Honest customers blocked: 999,000 × 0.1 % = **999**

:::bars
title: Whom did we block?
unit: " payments"
caption: "Per million payments, with 80 percent recall and 0.1 percent false blocks. More honest people than fraudsters."
items:
  - {label: "Fraudsters", value: 800}
  - {label: "Honest customers", value: 999}
:::

More than half of the blocks hit somebody who hadn't done anything. And that's with a very good model! It's due to the **rarity**. If you're looking for one needle in a thousand straws, you pick up a lot of straw.

Now in money. Let's assume the average payment's 50 euros. A missed fraud costs the amount and a 15 euro fee: 65. A blocked honest customer costs the margin, let's say 5 euros, and sometimes the whole customer, let's say another 20 on average.

- 800 × 65 = 52,000 euros saved
- 999 × 25 = 25,000 euros lost

Still worth it. But with a payment of 4 euros, it wouldn't be.

:::note
kind: insight
title: The threshold isn't a number but a formula
text: |
  Block if *probability of fraud × damage from the fraud* is greater than *probability of honesty × damage from a false block*. For 500 euros of gift cards, a small suspicion is enough. For a coffee, you need near certainty. Whoever sets **one** threshold for everything loses money on both sides.
:::

## 3. The simple design

:::slides
title: What happens in 100 milliseconds
nodes:
  p: service 0,1.6 Payment
  c: gateway 4.4,1.6 Check | 100 ms
  f: featurestore 9.2,0 Features
  m: model 13.8,0 Model
  r: guardrail 9.2,3.2 Rules
  d: service 16,3.2 Decision
  l: stream 20,1.6 Log
frames:
  - title: The clock's ticking
    text: "Card, amount, device, address, shop. The check gets a deadline and passes it on to everyone it asks."
    links: ["p ~> c"]
    hot: [c]
  - title: What do we know about them? (20 ms)
    text: "How many payments with this card in the last hour? Has this device been seen with it before? All fetched in one single call."
    links: ["c ~> f"]
    hot: [f]
  - title: Assess (10 ms)
    text: "The model turns 1,000 features into a number between 0 and 1. It isn't a decision, just a probability."
    links: ["f ~> m"]
    hot: [m]
  - title: Rules, at the same time (5 ms)
    text: "Block lists, limits, the wishes of the shop: “nothing from abroad over 200 euros”. Humans write these, and they take effect immediately."
    links: ["c ~> r"]
    hot: [r]
  - title: Decide and write down
    text: "Number, amount and rules together give the answer. **Everything** that was known goes into the log. We'll be needing it."
    links: ["m ~> d", "r ~> d", "d ~> l"]
    hot: [d, l]
:::

## 4. Deep dive 1: three answers instead of two

Between "let through" and "block" lies the most valuable option: **ask.** The bank sends a request to the phone, the customer confirms with their fingerprint, and it carries on.

:::compare
title: What do you do with a doubtful payment?
tabs:
  - label: Block
    text: |
      Stops the fraudster. If it was an honest person, they're annoyed, try twice more, and then go to a competitor.

      Only if the suspicion's really strong.
  - label: Have it confirmed
    text: |
      An honest person needs 15 seconds. A fraudster usually fails.

      Not free: some honest customers give up at this step. But far fewer than with a block. In addition, liability often passes to the bank afterwards.
  - label: Let it through and look
    text: |
      The payment goes through, but the parcel isn't sent until somebody's checked it. Or the payout to the shop waits for a few days.

      Works if there's **time** between payment and damage. With a physical parcel, yes. With a gift code, no.
:::

The last one's an idea that many overlook: **the decision needn't be over after 100 ms.** You can say yes, and change your mind within the next hour, when more is known. For instance if the same device has tried out 40 other cards by then.

:::quiz
questions:
  - q: "A shop sells gift codes that are valid immediately. How does this change the threshold?"
    options: ["More lenient, as nothing's delivered", "Stricter, because the damage is instant, complete and can't be recovered", "Not at all", "Only at the weekend"]
    answer: 2
    why: "No time to change your mind, and the goods are as good as cash. That's exactly why fraudsters love them."
  - q: "One payment in 1,000 is fraud. A model blocks 1 percent of honest customers and finds all the fraud. How many of those blocked are honest?"
    options: ["About 1 percent", "About half", "About 10 percent", "About 91 percent"]
    answer: 4
    why: "Per million, that's 1,000 fraudsters and 9,990 honest people. A \"small\" error rate is huge if almost everyone's honest."
:::

## 5. Deep dive 2: features that don't lie

The strongest features are simple counts: *how many attempts with this card in the last ten minutes? How many different cards from this device today?*

Counting sounds easy. Three traps:

**Freshness.** Somebody tries out 200 cards in 30 seconds. If the counter's only updated every minute, you see a zero 200 times. So these few counters are increased **in the payment itself**, and not only through a stream afterwards. For "average amount in the last 90 days", yesterday is enough.

**Windows.** "In the last hour" exactly means storing every single attempt. Usually, 60 small counters, one for each minute, are enough, and you add up the last 60.

**Looking into the future.** This is the expensive one:

:::slides
title: The trap when training
frames:
  - title: 3 March, a payment
    text: "At this moment, the card has made two payments. The counter says 2. That's what the model saw."
    viz:
      - {type: table, title: In operation, cols: [Time, Payments with this card], cells: [["3 March, 14:02", "2"]], tones: {"0,1": active}}
  - title: May, somebody's training
    text: "They ask the database today: how many payments does this card have? 41. This goes into the training data for 3 March."
    viz:
      - {type: table, title: In training, cols: [Time, Payments with this card], cells: [["3 March, 14:02", "41"]], tones: {"0,1": bad}}
  - title: The model learns nonsense
    text: "“Many payments, therefore fraud.” But the 39 others only came **afterwards**. In the test it shines with 98 percent. In operation it's blind."
    viz:
      - {type: table, title: Comparison, cols: [Where, Recall], cells: [["Test", "98 %"], ["Operation", "41 %"]], tones: {"0,1": done, "1,1": bad}}
  - title: The simple remedy
    text: "Write down what was known when making the decision. Train with **this log**, and not with a question to today's database."
    viz:
      - {type: table, title: Log from 3 March, cols: [Time, Feature, Value], cells: [["14:02", "Payments with this card", "2"], ["14:02", "Device known", "no"]], tones: {"0,2": done, "1,2": done}}
:::

The log has a weakness: a **new** feature isn't in it. You have to calculate it back from the raw events, exactly as it was at the time. If this gives you the same numbers for old features as in the log, you can trust the calculation.

## 6. Deep dive 3: the truth comes late, or never

How do you know that a payment was fraud? Somebody looks at their statement in six weeks, and complains.

:::sort
prompt: What do you know about this payment?
buckets: [Known, Known only later, Never known]
items:
  - {text: "Let through, and the customer complained after 40 days", into: Known only later, why: "Until then, it counted as honest. The last few weeks always look too good."}
  - {text: "Blocked, and nobody got in touch", into: Never known, why: "Was it a fraudster? Or somebody who's gone to another shop?"}
  - {text: "Asked for confirmation, and confirmed with a fingerprint", into: Known, why: "Almost certainly honest, and immediately so. Another advantage of asking."}
  - {text: "Blocked, and half an hour later the same customer paid with another card and confirmation", into: Known, why: "That was probably a false block. Look for such pairs, they're worth a lot."}
:::

**Never known** is the crux. Your model only learns from what it let through. If it's got a prejudice (*"payments from country X are bad"*), it blocks them all, never sees a counterexample, and is confirmed for ever.

The way out: let a small random share through **although the model says block**. One in a thousand, with an upper limit on the amount. It costs you a calculable sum each month. For that, you know what your threshold's really doing. Few candidates mention this, and it's among the best sentences you can say on this subject.

## 7. An opponent who's learning

With most systems, the world is indifferent. Here, somebody's sitting opposite who's trying out what gets through.

*Card testing* works like this: 10,000 stolen numbers, a small shop, and 1 euro each. What works is then sold. For the shop, it means 10,000 fees and a warning from the card company.

How do you recognise it? Not by the individual payment, as 1 euro is harmless. But by the **pattern**: 400 attempts in a shop that normally has 20. Many different cards, always the same device. Hence features that count per shop, per device and per address range.

And who changes what, and how quickly?

:::order
prompt: "A new kind of attack is under way. In which order do you respond?"
items:
  - An alarm, because rejections in one shop are ten times the usual
  - A person writes a narrow rule, and tests it on yesterday's data
  - The rule runs for ten minutes without blocking, only counting
  - The rule blocks
  - The model's retrained with the new cases
  - The rule's removed, because the model can do it by itself
why: "Rules are quick and coarse, and models are slow and fine. The last step's nearly always forgotten. After three years, you've got 900 rules, and nobody knows what they're good for."
:::

What do you tell the person who's rejected? As little as possible. *"Your card was declined"*, and not *"because your address doesn't match"*. Otherwise you're giving lessons. The honest customer gets a way of clearing it up with a person.

## 8. The bad day

End of August 2025. PayPal's own security system, which filters suspicious direct debits, fails largely or completely, according to the Süddeutsche Zeitung. The debits go to the banks **unfiltered**.

The banks see millions of debits that look strange, and their own systems raise the alarm. Several German banks pull the emergency brake, and stop PayPal payments altogether. According to the newspaper report, more than **ten billion euros** are involved. The figure hasn't been officially confirmed.

Those affected are mainly people who'd done nothing at all: merchants waiting for their money, and customers whose payments bounced. PayPal spoke of a temporary interruption, and announced later that those affected would be credited.

:::think
prompt: |
  The filter failed, and the system carried on. So it was "open" when broken. Would "closed" have been better? Think the two through to the end. And then: what would you have wanted to notice here in the first ten minutes?
answer: |
  **Closed** would have meant: no filter, no payment. Everything's at a standstill, for millions of people, at once and by your own doing. For a two-hour outage, that's perhaps more expensive than the fraud.

  **Open** looks harmless for the first few minutes, since nothing's visible. That's the danger. No error, no alarm, customers happy. The damage only shows days later, and by then somebody else has already pulled the brake, more roughly than you'd have done it.

  The right answer isn't either of them, but **stages**: without the model, simple rules apply. Without rules, the amount: up to 30 euros open, above that with confirmation, and above 500 closed. For debits that needn't go out this minute, there's an even better option, **waiting**. Hold them back for an hour until the filter's back. Nobody notices an hour with a debit.

  **In the first ten minutes**, I'd want to see: *the share of blocked payments has fallen from 0.4 percent to 0*. That isn't an error in the technical sense. All the systems were probably green. So you need an alarm on the **result**, in both directions. A filter that no longer finds anything is broken, or the fraudsters are all on holiday.

  And a third point: tell your partners before they find out themselves. If the banks had heard "our filter's failed, we're holding everything back", they might not have had to block everything.
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"Instant transfers. Gone within ten seconds, for ever.\"", back: "There are no complaints and no refunds, so the threshold gets stricter. And the most frequent fraud is different: the customer transfers the money **themselves**, because somebody's talked them into it on the phone. The device is right, the fingerprint too. What helps is a question at the right moment (\"Is somebody on the phone with you at the moment?\"), a waiting time for new recipients, and features of the **receiving** account."}
  - {front: "\"The customer has a right to an explanation.\"", back: "Store the version of the model, all features and the strongest reasons with every decision. For the customer, translate this into two or three understandable categories. For the investigator, everything. And someone has to be able to change the decision, otherwise the explanation's worthless."}
  - {front: "\"The model takes 60 ms, but we only have 10.\"", back: "Two stages. A small model clears up the 95 percent of obvious cases in 3 ms. Only the rest go to the large one. Or calculate beforehand: a risk score per card and per device, renewed in the background, so that only the fresh part remains in the payment."}
  - {front: "\"Find groups that work together.\"", back: "Cards, devices, addresses and phone numbers as a network. If 50 accounts share one device, one of them is conspicuous, and so are all the others. Calculate this in the background, and store the result as a feature on every account. During the payment, there's no time for wandering through a graph."}
  - {front: "\"A new country, without any data.\"", back: "Start with confirmation instead of blocking, low limits and rules from people who know the country. Take over features that are the same everywhere, such as frequency and device. And measure separately for the new country, since it's lost in the average, and an honest customer there would be treated badly for months without you noticing."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How do you set the threshold?\""
tabs:
  - label: Senior
    text: |
      "I look at the curve of precision and recall, and choose a point with a good balance, for example the best F1 score."

      Technically clean. But why should the two be equally important?
  - label: Staff
    text: |
      "By expected cost, per payment. Amount, type of goods and shop go into it. In the middle there's an area in which I ask instead of deciding. And with a small random sample beyond the threshold, I check whether it's in the right place."

      Money instead of a school mark, and a way of being proved wrong.
  - label: Principal
    text: |
      "It isn't my decision alone. More revenue or less fraud, that's a question for the business, and shops answer it differently. I'd give them a dial that says in plain words: 'about 40 more sales, about 2 more fraud cases per month'. And I'd make sure that we measure false blocks as carefully as fraud. Fraud makes a noise. The honest customer who never comes back doesn't."

      Makes the invisible costs visible, and gives the choice to whoever bears the consequences.
:::

:::quiz
questions:
  - q: "In the test, a model finds 98 percent of the fraud, and in operation 41. What's the first suspicion?"
    options: ["The servers are too slow", "In training there were features that weren't known at the time of the payment", "Too few layers in the model", "The customers have changed"]
    answer: 2
    why: "A look into the future is the most frequent cause of results that are too good. Compare with the logged values."
  - q: "The rate of blocked payments suddenly falls to zero. All systems are green. What do you do?"
    options: ["Be happy", "Wait until complaints come", "Treat it as an outage of the check, and switch to the replacement rules", "Retrain the model"]
    answer: 3
    why: "Zero isn't a good value, but an impossible one. Monitor the result and not only the technology."
  - q: "Why let a small random share of blocked payments through?"
    options: ["So as to see whether the threshold really hits the right ones", "To be nice to customers", "To save computing time", "Because the law says so"]
    answer: 1
    why: "Otherwise you'd never learn anything about what you block. Limited in amount, it's a calculable price for the truth."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I calculate how many of those blocked are honest?
- Is there a third answer between yes and no?
- Which counters have to be up to date to the second, and which not?
- How do I avoid looking into the future in training?
- What do I know about the payments that I blocked?
- What happens if the check fails, by amount?

:::video
youtube_id: nZuKLiq4Id4
title: "Unmasking modern fraud: from card testing to AI exploits"
channel: Stripe Developers
minutes: 21
why: "Ask yourself for each kind of attack: which counter would have shown it first?"
:::
