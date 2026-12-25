---
title: "Design: a chat, with people and with AI"
level: advanced
minutes: 13
summary: Messages that mustn't get lost, in the right order, on a network that drops out. And the newer variant, in which the answer arrives word by word.
outcomes:
  - Describe a message's states from sending to reading
  - Choose between WebSocket and server-sent events
  - Display a streamed AI answer without judder and without risk
key_points:
  - The client gives each message an ID, so repeating does no harm.
  - After every interruption, ask what you've missed.
  - Only scroll along if the reader's at the bottom.
  - What a model writes is foreign text. Never insert it as raw HTML.
references:
  - {kind: video, title: "[Front-End System Design] - Chat application", url: "https://www.youtube.com/watch?v=LEaiGjffLEs", source: Front-End Engineer, minutes: 45, why: "The classic version, thought through completely."}
  - {kind: docs, title: Using server-sent events, url: "https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events", source: MDN, minutes: 9, why: "The simple protocol behind most AI chats."}
  - {kind: docs, title: WebSocket API, url: "https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API", source: MDN, minutes: 7, why: "For when both sides have something to say at any time."}
interview:
  - q: WebSocket or server-sent events?
    level: intermediate
    a: SSE is ordinary HTTP in one direction, reconnects by itself and gets through any proxy. It's right when only the server is sending, for an AI answer or notifications. WebSocket works in both directions and is right for chat between people, with typing indicators, or for games. In return I have to take care of reconnecting, authentication and sharing out over servers myself.
  - q: How do you guarantee that no message gets lost or appears twice?
    level: advanced
    a: The client creates an ID and stores the message locally before sending. The server saves under this ID, so repeating it does no harm. It gives out consecutive numbers per conversation. After reconnecting, the client says which number it has last, and gets the rest. Order goes by the number, not by the clock of the device.
---
You send a letter from the mountains. Did it arrive? You don't know. So you send it again. Now the recipient has two. If there's "letter 17" on it, they throw the second one away and all is well.

That's half of the chat design.

## Clarify

"One to one and small groups. Text and pictures. History across several devices. Bad networks are normal. I'm leaving out calls and encryption."

```text
Message = { id, clientId, conversationId, seq, author, text, createdAt }
```

`clientId` is made by the browser. `seq` is given out by the server: 1, 2, 3 in this conversation.

## The life of a message

:::slides
title: Sent in a tunnel
nodes:
  f: client 0,1.5 Input field
  o: queue 5,1.5 Outbox | on the device
  s: server 10,1.5 Server
  p: user 15,1.5 Ben
frames:
  - title: Visible immediately
    text: "The message appears at once, with a small clock. It's stored in the outbox (IndexedDB), with its clientId. The field's empty, and Ada goes on typing."
    links: ["f ~> o"]
    hot: [o]
  - title: The network's gone
    text: "The attempt fails. No error message yet, only the clock. Try again with growing pauses."
    links: ["o ..> s: no answer"]
    hot: [o]
  - title: The answer gets lost
    text: "The second attempt **arrives**, but the confirmation doesn't. The browser sends a third time. The server knows the clientId already and only says: seq 18."
    links: ["o ~> s: again", "s ..> o"]
    hot: [s]
  - title: Confirmed
    text: "The clock becomes a tick. The provisional message is **replaced** by the genuine one, not added to it."
    links: ["o -> s", "s ~> p: seq 18"]
    hot: [s]
  - title: Read
    text: "Ben's device reports \"read up to 18\". One number for everything, instead of one tick per message."
    links: ["p ~> s: read 18"]
    hot: [p]
:::

## The connection

:::compare
tabs:
  - label: WebSocket
    text: |
      One line, both directions, at any time. Right for chat between people: messages, "is typing", online status.

      You take care of: reconnecting with growing, random pauses, a sign of life every 30 seconds, logging in.
  - label: Server-sent events
    text: |
      The server talks, the browser listens. Ordinary HTTP, reconnects by itself.

      Sending goes with an ordinary `POST`. Right for notifications and AI answers.
  - label: Asking regularly
    text: |
      A request every few seconds.

      Good enough for a support chat with little going on, and works everywhere. Not a disgrace.
:::

Whichever: connections **break off**. In the lift, when closing the laptop, with each deployment. So after every reconnection comes the most important sentence: "I've got everything up to seq 42. What came after that?" Without this question, gaps arise that nobody notices.

## Scrolling

A chat grows downwards, and that turns everything round.

- If the reader's at the **bottom** and something new comes, scroll along.
- If they're reading **higher up**, don't move anything. Show a button "2 new messages ↓".
- If older messages are loaded at the top, everything has to stay in place. Many browsers do that by themselves (scroll anchoring), and for the rest you correct `scrollTop` by the added height.
- One's own message always scrolls to the bottom.

## When the other side's an AI

A language model writes word by word. Waiting ten seconds for the whole answer feels endless, and the first words after half a second don't.

```ts
const res = await fetch('/api/chat', { method: 'POST', body, signal })
for await (const chunk of res.body!.pipeThrough(new TextDecoderStream())) {
  buffer += chunk
  scheduleRender()          // at most once per picture
}
```

(Asynchronous loops over a stream aren't in every browser yet. `getReader()` always works.)

:::cards
title: What's different here
items:
  - {front: "80 pieces a second", back: "Don't render for each. Collect, and render once per picture with requestAnimationFrame. Only the last message changes, so keep it apart from the finished ones."}
  - {front: "Half-finished Markdown", back: "\"**bol\" without an end, a code block that isn't closed yet. The renderer has to cope with that, or the layout jumps to and fro."}
  - {front: "Stopping", back: "A button that calls abort(). And the server has to pass that on to the model, or it goes on writing and costing."}
  - {front: "Broken off halfway", back: "Keep what's there, and mark it: \"Interrupted. Continue?\" Throwing away 400 words would be bitter."}
  - {front: "The model uses tools", back: "Show what's happening: \"Searching for flights…\" Silence for 20 seconds looks like a crash. For actions with consequences, ask first."}
  - {front: "Screen reader", back: "Don't read out each word. Announce \"Answer is being written\", and at the end the finished answer."}
:::

:::note
kind: warning
title: Foreign text
text: |
  An answer can contain what somebody's planted in a website or an email that the model has read. So render Markdown without raw HTML, show link targets, and only load images from hosts that you know. You've seen why in the lesson on security: an image address can carry data out.
:::

:::sort
prompt: WebSocket or server-sent events?
buckets: [WebSocket, Server-sent events]
items:
  - {text: "An AI answer, word by word", into: Server-sent events, why: "Only the server's talking."}
  - {text: "Several people drawing on one whiteboard", into: WebSocket, why: "Everyone sends constantly."}
  - {text: "Progress of an export", into: Server-sent events, why: "One direction, for a few minutes."}
  - {text: "Group chat with \"is typing\"", into: WebSocket, why: "Many small messages in both directions."}
:::

## Where does what live?

Messages: in the cache per conversation, and for offline additionally in IndexedDB. Outbox: IndexedDB, since it has to survive closing the tab. Drafts: per conversation, in `localStorage`. Which conversation is open: in the URL. "Is typing": in memory, with an expiry of a few seconds.

Several tabs? A `BroadcastChannel` tells the others what's been read, so that the red number disappears everywhere.

:::quiz
questions:
  - q: "Why does the browser give the message an ID, and not just the server?"
    options: ["It's faster", "So that the server recognises a repetition as the same message", "Because of the encryption", "For sorting"]
    answer: 2
    why: If the confirmation is lost, the browser sends again. Without its own ID, that would be a second message.
  - q: "By what do you sort messages in a group?"
    options: ["The clock of the sender's device", "Alphabetically", "The number given out by the server", "The time of arrival on my device"]
    answer: 3
    why: Clocks on devices are wrong, and arrival is different on each device.
  - q: "Someone's reading further up when a new message arrives. What do you do?"
    options: ["Scroll to the bottom", "Leave the position, and show a hint", "Hide the message", "Reload"]
    answer: 2
    why: Scrolling would tear them out of what they're reading.
:::

:::video
youtube_id: LEaiGjffLEs
title: "[Front-End System Design] - Chat application"
channel: Front-End Engineer
minutes: 45
why: "Watch how the design changes when \"offline\" is added."
:::

:::think
prompt: |
  In your AI chat, users complain that they get "thrown to the bottom" when they want to read the beginning of a long answer while the end's still being written. You already have the rule "only scroll along if at the bottom". What's not right about it?
answer: |
  When the answer begins, the reader **is** at the bottom. So the rule scrolls along, with each new line. The first small movement upwards should end that, but your check is probably something like "less than 200 pixels from the bottom counts as at the bottom", and so it catches them again. Better: following is a **mode**, not a measurement. It starts when sending. Any intention by the user ends it immediately: wheel upwards, touch, arrow key, marking text. It begins again only when they themselves go to the very bottom or press the button. Still better for long answers: put the **question** at the top edge when sending, and let the answer grow below it into the empty space. Then the beginning stays in place, one can read along at leisure, and nothing scrolls at all. The lesson: for a chat with people, the newest is the most important, and for a long answer, the beginning is.
:::
