---
title: "Design: a notification system"
level: advanced
minutes: 15
summary: Push, email and text messages for millions. Sending is the easy part. Hard is not sending, namely not twice, not at three in the morning and not to people who've said no.
outcomes:
  - Build the path from event to device
  - Keep urgent messages separate from advertising
  - Prevent duplicates, even if a provider doesn't answer clearly
key_points:
  - One system for everybody, or every team will annoy the same person separately.
  - A security code and a newsletter must never be in the same queue.
  - '"No" is the most important function. Preferences, quiet hours and a daily limit come before sending.'
  - '"Sent" doesn''t mean "arrived". Record every step.'
references:
  - {kind: docs, title: Best practices when sending FCM messages at scale, url: "https://firebase.google.com/docs/cloud-messaging/scale-fcm", source: Firebase, minutes: 12, why: "How to send millions of pushes without overwhelming the provider, or being throttled by it."}
  - {kind: docs, title: Sending notification requests to APNs, url: "https://developer.apple.com/documentation/usernotifications/sending-notification-requests-to-apns", source: Apple, minutes: 12, why: "The other large push service, with priorities, expiry and answers."}
  - {kind: article, title: Scaling Slack's job queue, url: "https://slack.engineering/scaling-slacks-job-queue/", source: Slack, minutes: 15, why: "What happens when a queue for billions of small jobs gets full, and how it was rebuilt while running."}
interview:
  - q: A worker crashes after calling the push provider but before noting it. How do you avoid a duplicate?
    level: advanced
    a: Completely, I can't, because I don't know whether the call got through. For each message, I note "being sent" beforehand. If a second worker finds this state, it has to decide. With providers that accept an idempotency key or a collapse ID, I send it again with the same key, and at most the old one is replaced. Without such a key it depends on the message. A security code I'd rather send twice, a piece of advertising rather not at all.
  - q: How do you send a breaking-news message to 50 million devices within a minute?
    level: advanced
    a: Don't prepare it individually. The recipients are divided into portions of, say, 1,000 devices beforehand, so that there's only one short job for each portion. The text is the same for everyone and is only rendered once per language. The portions go to many workers in parallel, up to the limit the provider allows, so I agree on it with them beforehand. It's also important to stagger a little anyway, because 50 million people who open the app in the same second are an overload of their own making.
---
Your doorbell rings. The post. Five minutes later, it rings again: the same postman with the same letter. At three in the morning he comes with a brochure. **You'll unscrew the bell.**

With an app that takes two taps. And whoever has switched notifications off won't get the one that's really important either.

That's why this design isn't mainly about sending. It's about restraint.

## The job

Three channels: push, email, text message. Two kinds: something the user is waiting for (a code, "your driver is here"), and something **you** would like (offers, "Ben has posted something"). 50 million notifications a day, that's 600 per second. At peaks, such as breaking news, many millions within a minute.

At first, every team builds its own sending. After a year, Mia gets six messages on one evening from six teams, and none of them knew about the others. So: **one system through which all have to go.**

:::slides
title: From event to device
nodes:
  t: service 0,1.5 Teams | shipping, offers …
  n: service 3.8,1.5 Rules
  p: db 3.8,4 Preferences
  h: queue 7.4,0 Urgent
  l: queue 7.4,3 Can wait
  w: worker 10.2,1.5 Senders
  a: gateway 13,1.5 Providers | Apple, Google, email
frames:
  - title: "A team reports something"
    text: "\"Order 7 has been shipped, for Mia, reference ship-7.\" No text, no channel. What becomes of it isn't up to the team."
    links: ["t ~> n: ship-7"]
  - title: "May we?"
    text: "Has it been sent already? Does Mia want it? By which channel? Is it night where she is? Has she had five today? Most messages end here, and that's right."
    links: ["n ~> p: Mia?"]
  - title: "Sort by urgency"
    text: The login code goes on the fast track. The offer waits at the back. Two separate queues with separate workers.
    links: ["n ~> h: code", "n ~> l: offer"]
  - title: "Send"
    text: Workers fill in the text in Mia's language and call the provider. If it's stuck, they try again with pauses.
    links: ["h ~> w", "l -> w", "w ~> a"]
  - title: "Learn"
    text: The provider reports that this device no longer exists. Delete the address, or you'll go on sending into the void and get a bad reputation.
    links: ["a -> w: device gone", "w ~> p: delete"]
:::

:::quiz
questions:
  - q: "Why separate queues for codes and offers?"
    options: ["It's tidier", "Offers are longer", "Otherwise the login code waits behind two million offers", "Because of data protection"]
    answer: 3
    why: "A code that comes after ten minutes is worthless. Priorities in one queue help a little, but separate workers are safe."
  - q: "Why does the team send an event and not a finished text?"
    options: ["So that language, channel, wording and rules are decided in one place, and can be changed without all the teams", "To save bytes", "Because teams can't write", "It makes no difference"]
    answer: 1
    why: "And because the same thing looks different as a push from how it does as an email."
:::

## Exactly once, nearly

Everything on this path can happen twice: the team reports it twice, the queue delivers twice, a worker crashes at the wrong moment.

Against the first two, the **reference** helps. `ship-7` exists once per person and channel, secured by a uniqueness rule. Whoever comes second finds it already there.

The third is trickier. You've called the provider, and then the line went dead. Did it get through?

:::compare
title: When in doubt?
tabs:
  - label: Send again
    text: |
      Login code, "your driver is here", an alarm.

      Two are annoying, none is a catastrophe.
  - label: Leave it
    text: |
      Offers, "Ben liked your photo".

      Two are embarrassing, and nobody misses none.
  - label: Replace it
    text: |
      Push services know a key under which a new message **replaces** the old one on the device.

      Then sending twice does no harm. Use it wherever possible.
:::

## Say less

:::cards
title: How much is too much?
items:
  - {front: "Ben, Carla and 14 others like your photo within ten minutes.", back: "One message, not 16. Wait briefly and combine: \"Ben and 15 others\"."}
  - {front: "It's 3 a.m. where Mia is.", back: "Wait until 8, unless it's urgent. **Her** time zone counts, not the server's."}
  - {front: "Mia has already read the message on her laptop.", back: "Don't ring the phone any more, and withdraw what's there."}
  - {front: "The fifth offer today.", back: "An upper limit per person and day, across all the teams. The most important one gets through."}
:::

For all of these, the system needs a small memory for each person: what have they had today, and what have they opened? Someone who hasn't opened any offer for three months should get fewer. That's not only polite. Email providers notice who's being ignored and put **everything** from you in the spam folder, invoices included.

:::sort
prompt: May the user switch it off?
buckets: [Yes of course, Better not entirely]
items:
  - {text: "Weekly offers", into: Yes of course, why: "And with a single click. In many countries it's the law."}
  - {text: "\"Your password has been changed\"", into: Better not entirely, why: "It protects the account. If someone else changed it, this is the only warning."}
  - {text: "\"Ben has posted something\"", into: Yes of course, why: "For each person individually, if possible."}
  - {text: "\"Your payment has failed\"", into: Better not entirely, why: "But perhaps by email instead of push. Leave them the choice of channel."}
:::

## Fifty million in one minute

Breaking news. You can't create 50 million individual jobs first, because that would take longer than the news is new.

:::order
prompt: How does it go quickly?
items:
  - Keep the recipients divided into portions of 1,000 beforehand
  - Render the text once for each language
  - Create one small job for each portion
  - Many workers send in parallel, up to the provider's limit
  - Note the results per portion and repeat only the failed ones
why: "50 million recipients become 50,000 jobs. And stagger it over a minute or two, or everybody will open your app in the same second."
:::

:::note
kind: warning
title: The most expensive typing error
text: "Sooner or later, somebody will send a test to everyone. \"Hello test 123\", to 50 million people, irretrievably. So build in brakes: test and real are visibly different, above 10,000 recipients a second person has to agree, large batches start with 1%, and there's a large red stop button that works."
:::

## Did it arrive?

"Sent" only means that the provider has accepted it. Record every step: created, held back (and why), sent, delivered, opened. Support needs this every day, because the question is always the same: *"I didn't get the code."* With a history, that's answered in ten seconds.

:::think
prompt: |
  The text-message provider for login codes is down, and people can't log in. What should have been prepared, and what do you do if there's no second provider?
answer: |
  **Prepared:** a second provider with a finished contract, over which a small share of the traffic is constantly running, for instance 5%. Then you know that it works, and you switch over with a setting. The decision can be made automatically: if fewer than half of the codes sent in the last five minutes have been entered, something's wrong with the channel. That's a better signal than error messages, because providers often say "accepted" and deliver nothing.

  **Without one:** offer another way. On the login page appears "send the code by email" or "confirm in the app". Many people are still logged in on another device. For that, there have to be other proofs stored *before* the outage.

  What you shouldn't do is have people press "send again" for ever. If the provider comes back, it will deliver everything at once, and everyone will get eight codes, of which only the last is valid. So limit it, and give codes an expiry time in the queue. And in the long run, this is an argument for passkeys, which don't need any provider at all.
:::
