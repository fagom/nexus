---
title: "Design: a news feed"
level: advanced
minutes: 12
summary: An endless list with pictures, likes and new posts from above. The art is in loading on without jumping, going back without losing your place, and staying light after 500 posts.
outcomes:
  - Build infinite loading with a cursor and an observer
  - Keep the scroll position stable
  - Handle new posts and likes in a way that doesn't disturb
key_points:
  - Load the next page before anyone reaches the end.
  - Whoever comes back wants to be where they were.
  - Never push in new posts from above. Offer them.
  - Pictures need their size before they're loaded.
references:
  - {kind: video, title: "[Front End System Design] - Facebook News Feed", url: "https://www.youtube.com/watch?v=5vyKhm2NTfw", source: Front-End Engineer, minutes: 48, why: "The best-known run-through of this task."}
  - {kind: docs, title: Intersection Observer API, url: "https://developer.mozilla.org/en-US/docs/Web/API/Intersection_Observer_API", source: MDN, minutes: 27, why: "How you notice that something's coming into view, without listening for scrolling."}
  - {kind: docs, title: Overview of scroll anchoring, url: "https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Scroll_anchoring/Overview", source: MDN, minutes: 14, why: "Why the browser often prevents the jumping by itself, and when it doesn't."}
  - {kind: article, title: Tech stack rebuild for a new Facebook.com, url: "https://engineering.fb.com/2020/05/08/web/facebook-redesign/", source: Engineering at Meta, minutes: 21, why: "How the real feed loads its code in stages."}
interview:
  - q: Infinite scrolling or page numbers?
    level: intermediate
    a: It depends on what people are doing. For passing the time in a feed, infinite scrolling. For searching, comparing and finding again, page numbers or a "Show more" button, because one can reach the footer, share a position and has a sense of how much there is. With infinite scrolling I have to restore the position when going back, and make it operable with a keyboard.
  - q: How do you make a like feel instant?
    level: intermediate
    a: Optimistically. I change the number and the heart in the cache at once, send the request, and roll back on failure with a small message. The request says like or unlike, not toggle, so repeating it does no harm. For quick clicking to and fro, I only send the last state.
---
A conveyor belt in a sushi restaurant. The plates keep coming, without you calling. If the belt suddenly **jerked** so that the plate vanished just as you were reaching for it, you'd leave.

## Clarify

"A feed after logging in. Text, pictures, videos. Endless loading. Liking and commenting. New posts while one's looking. Mostly on phones. Writing posts I'm leaving out."

```text
GET /api/feed?cursor=<opaque>&limit=10   → { items: Post[], nextCursor }
PUT /api/posts/:id/like                  → 204     (DELETE to take it back)
```

`PUT` and `DELETE` rather than "toggle": if a request arrives twice, the result is still right.

## Loading on

:::slides
title: The invisible line
nodes:
  l: doc 0,1.5 List | 10 posts
  w: clock 5,1.5 Line | observer
  c: cache 10,1.5 Cache
  s: server 15,1.5 Server
frames:
  - title: An observer
    text: "Below the last post there's an empty element. An IntersectionObserver reports when it gets **near** the visible area, with rootMargin 800px, for instance."
    links: ["l -> w"]
    hot: [w]
  - title: Fetch the next page
    text: "With the cursor from the last answer. Never more than one at a time. If all goes well, nobody ever sees a loading circle."
    links: ["w ~> c", "c ~> s: cursor"]
    hot: [s]
  - title: Append
    text: "The pages are in the cache as a list of pages. If a post appears twice, it's filtered out by its ID."
    links: ["s ~> c", "c ~> l"]
    hot: [l]
  - title: The end, or an error
    text: "nextCursor is null: \"That's everything.\" On error, a button \"Load more\", and not an endless loop of attempts."
    links: ["c -> l"]
    hot: [l]
:::

Why not a scroll listener? It fires dozens of times a second on the main thread, and you'd have to measure positions each time. The observer lets the browser do that.

## Nothing jumps

:::cards
title: Three causes, three remedies
items:
  - {front: "A picture gets loaded and pushes the text away", back: "The API supplies width and height. aspect-ratio reserves the space, and a blurred miniature or a colour fills it."}
  - {front: "New posts appear at the top", back: "Never push them in. A button \"3 new posts\" at the top. Whoever wants to will press it."}
  - {front: "Text expands with \"more\"", back: "That's all right, as the user did it, and it grows downwards."}
:::

And the most annoying case of all: one taps on a post, reads, goes **back**, and is right at the top again. For that, three things have to come together: the data are still in the cache (otherwise there's nothing to scroll to), the list has its full height **immediately** on rendering, and then the position is set. Routers with scroll restoration do the last part. The first two are your job. That's why keep the cache for several minutes, and don't refresh the feed on return.

## After 500 posts

Each post with pictures and buttons is around 100 DOM elements. After 500 that's 50,000. The phone gets hot.

:::compare
tabs:
  - label: content-visibility
    text: |
      ```css
      .post { content-visibility: auto; contain-intrinsic-size: auto 500px; }
      ```
      The elements stay in the DOM, but whatever's out of view isn't laid out or painted.

      One line, search with Ctrl+F keeps working. **Try this first.**
  - label: Virtualise
    text: |
      Only the visible posts plus a few exist. The rest is empty space of the right height.

      Truly constant weight. In return: heights are unknown and have to be measured, searching in the page fails, screen readers need help. For very long lists.
  - label: Videos
    text: |
      Regardless of the list: only play the visible one, stop the others and release them. Two playing at once is one too many.
:::

## Fresh

How do new posts get here? For a feed, **asking** every 60 seconds is enough: "Is there anything newer than X?" If a standing connection exists anyway, for notifications, it can say "something new". Not each post, just the hint.

Numbers of likes may be slightly out of date. Nobody minds whether it's 1,204 or 1,207.

## The first view

The first two or three posts decide how fast it feels. So: have them come along in the first HTML or at least load them in parallel with the code. The picture in the first post with `fetchpriority="high"`, everything further down with `loading="lazy"`. Code for the comment field, the emoji picker, the video player: load it only when needed. Meta describes loading code in stages like this: first the skeleton, then what's visible, and then the rest.

:::order
prompt: The feed's opened on a phone. What should come in which order?
items:
  - Page frame with placeholders of the right size
  - Text of the first posts
  - The picture of the first post
  - The like and comment buttons work
  - Pictures further down, shortly before they're seen
  - Emoji picker, only on tapping it
why: First something to read, then something to do, and last of all whatever most people never need today.
:::

:::quiz
questions:
  - q: "Three new posts arrive while someone's reading. What do you do?"
    options: ["Insert them at the top", "Reload the page", "Ignore them until tomorrow", "Show a hint \"3 new posts\" that one can tap"]
    answer: 4
    why: Inserting would push the text away from under the reader's eyes.
  - q: "How do you notice that the next page is needed?"
    options: ["With setInterval", "With an IntersectionObserver on an element before the end", "With a scroll listener without throttling", "The user reloads"]
    answer: 2
    why: The browser reports it, without your measuring in every picture. With a margin, it's early enough.
  - q: "Why PUT /like instead of POST /toggle-like?"
    options: ["If it arrives twice, the result's still right", "PUT is faster", "POST is forbidden", "Because of CORS"]
    answer: 1
    why: A repeated toggle would take back the like. A repeated PUT changes nothing.
:::

:::video
youtube_id: 5vyKhm2NTfw
title: "[Front End System Design] - Facebook News Feed"
channel: Front-End Engineer
minutes: 48
why: "Pause after the requirements, and make your own sketch first."
:::

:::think
prompt: |
  After switching to infinite scrolling, the time on the page increases by 20 percent, and at the same time complaints come in: "I can't get to the legal notice any more" and "I can't find that post from this morning". What do you make of this?
answer: |
  Both complaints are right, and come from the same decision. The **footer** runs away as soon as one gets near it. It belongs elsewhere (menu, sidebar), since in many countries certain details have to be reachable at all times. **Finding again** fails because the feed's sorted differently each time and has no addresses. Solutions: each post has its own URL, there's "Recently viewed" and "Save", and a search. And look at the number critically: 20 percent more time can mean that people enjoy it, or that they're **searching for longer**. Ask what the aim was: more posts read? More people who come back? A middle way that suits many: load automatically three times, then a "Show more" button. This gives people a place to stop, the footer can be reached, and the keyboard's happy too.
:::
