---
title: From HTML to pixels
level: beginner
minutes: 12
summary: The browser goes through five steps to turn text into a picture. If you know which step your change starts at, you know why one animation is smooth and another one judders.
outcomes:
  - Name the steps from HTML to the finished picture
  - Say which CSS changes are cheap and which are expensive
  - Recognise and avoid layout thrashing
key_points:
  - HTML and CSS become trees, then come layout, paint and compositing.
  - transform and opacity can often skip layout and paint.
  - Reading a size after a change forces the browser to calculate at once.
  - CSS in the head holds up the first picture, and so do scripts without defer.
references:
  - {kind: article, title: "Populating the page: how browsers work", url: "https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/How_browsers_work", source: MDN, why: "The complete journey, from the first byte to the usable page."}
  - {kind: article, title: Rendering performance, url: "https://web.dev/articles/rendering-performance", source: web.dev, minutes: 9, why: "The pixel pipeline, and which property starts at which step."}
  - {kind: video, title: Critical rendering path, url: "https://www.youtube.com/watch?v=PkOBnYxqj3k", source: Ilya Grigorik, minutes: 41, why: "From 2013, and the basics haven't changed. Very clear."}
interview:
  - q: What's the difference between reflow and repaint?
    level: beginner
    a: Reflow, or layout, recalculates where everything is and how big it is. Repaint only paints again, for example with a new colour. Layout is more expensive, because one element can move many others, and paint always follows it. Changing transform or opacity usually needs neither, only the compositor.
  - q: What does defer do on a script?
    level: beginner
    a: Without anything, the parser stops at a script, loads it and runs it. With defer it's loaded alongside, and runs after the HTML has been read, in the order in which the scripts appear. With async it runs as soon as it's there, so without a guaranteed order. That's good for independent things like analytics. Module scripts behave like defer by default.
---
A stage before the performance. First you read the script (who appears?), then the costume list (what do they look like?). Then you mark on the floor where everyone stands. After that, painting begins. At the very end the backdrops are pushed one behind the other.

If somebody gets a different-coloured hat, you repaint it. If somebody gets a hat **a metre wide**, everyone has to move up, and the floor is marked out afresh.

## The five steps

:::slides
title: How a picture comes about
nodes:
  h: doc 0,0 HTML | DOM
  c: doc 0,2.6 CSS | CSSOM
  s: service 4,1.3 Style
  l: service 7.4,1.3 Layout
  p: service 10.8,1.3 Paint
  k: gpu 14.2,1.3 Compositing
frames:
  - title: Two trees
    text: "HTML becomes the **DOM**, a tree of elements. CSS becomes a tree of rules. Both are needed before anything can be shown."
    links: ["h ~> s", "c ~> s"]
    hot: [h, c]
  - title: Style
    text: "For each element, which rules win? The result is a finished list of values for each one. Whatever has display: none drops out here."
    links: ["h -> s", "c -> s"]
    hot: [s]
  - title: Layout
    text: "Now it's calculated: how wide, how high, where? One box can push all the others along."
    links: ["s ~> l"]
    hot: [l]
  - title: Paint
    text: "Colours, text, shadows, borders. On several layers, if need be."
    links: ["l ~> p"]
    hot: [p]
  - title: Compositing
    text: "The layers are put one on top of the other. The graphics card does that, and it's very quick at it."
    links: ["p ~> k"]
    hot: [k]
:::

## Where does your change start?

Every change goes through the pipeline **from its step onwards**:

:::compare
tabs:
  - label: From layout
    text: |
      `width`, `height`, `top`, `margin`, `font-size`, adding an element.

      Layout → paint → compositing. The most expensive.
  - label: From paint
    text: |
      `color`, `background`, `box-shadow`.

      Paint → compositing. Medium.
  - label: Compositing only
    text: |
      `transform`, `opacity`.

      Only pushes finished layers about. The cheapest, and with CSS animations it often doesn't even need the main thread. So it runs on smoothly while JavaScript is calculating.
:::

At 60 pictures a second you have 16.7 ms for each, and part of that belongs to the browser itself. So animate with `transform: translateX(200px)`, and not with `left: 200px`. It looks the same, and is something else altogether underneath.

:::sort
prompt: What does the change trigger?
buckets: [Layout, Only paint, Only compositing]
items:
  - {text: "Open a menu with height 0 to 300px", into: Layout, why: "Everything underneath moves, in each picture."}
  - {text: "A button changes its background on hover", into: Only paint, why: "Nothing changes its size."}
  - {text: "Push in a drawer with translateX", into: Only compositing, why: "A finished layer is moved."}
  - {text: "Fade something in with opacity", into: Only compositing, why: "Just as cheap as transform."}
  - {text: "A picture without a size finishes loading", into: Layout, why: "And the text jumps away under the reader's eyes. Always give width and height."}
:::

## Forced to calculate

The browser is lazy, in a good sense. If you change ten things, it calculates layout **once**, at the end. Unless you ask:

```js
for (const box of boxes) {
  box.style.width = box.parentElement.offsetWidth + 'px'
}
```

`offsetWidth` wants to know a number **now**. But in the previous pass something was changed. So the browser has to work out the layout immediately, in every single pass. With 500 boxes that's 500 layouts instead of one. It's called **layout thrashing**.

```js
const widths = boxes.map(b => b.parentElement.offsetWidth)    // first read everything
boxes.forEach((b, i) => { b.style.width = widths[i] + 'px' })  // then write everything
```

Reading `offsetWidth`, `getBoundingClientRect()`, `scrollTop` or `getComputedStyle` is harmless by itself. Only the **alternation** is expensive.

:::note
kind: tip
title: Often it works entirely without JavaScript
text: |
  Same width as the parent? `width: 100%`. Ratio? `aspect-ratio`. Sticks when scrolling? `position: sticky`. Reacts to its surroundings? Container queries. Whatever CSS can do, it does within one layout.
:::

## The first picture

Until something's visible, two things can be in the way:

**CSS blocks painting.** Without the rules, the browser would have to show a naked page and then change everything. So it waits. That means: keep the CSS for the first view small.

**A script without `defer` blocks reading.** It might write into the page, after all.

:::cards
title: What goes into the head
items:
  - {front: "<script defer src=...>", back: "Loads alongside, runs after the HTML, in order. The normal case. type=\"module\" does this by itself."}
  - {front: "<script async src=...>", back: "Runs as soon as it's there, in any order. For independent things such as statistics."}
  - {front: "<link rel=\"preload\">", back: "\"You'll need this soon.\" For the main picture or the font. With three of these it helps, with twenty it harms."}
  - {front: "<img loading=\"lazy\">", back: "Only loads when it nearly comes into view. **Never** for the large picture at the top."}
  - {front: "<img fetchpriority=\"high\">", back: "Precisely for that one."}
:::

The bytes on the way there (DNS, TCP, TLS, first answer) come on top of it. You'll find that story in the course on networks and operating systems.

## Many elements

A page with 20,000 elements is slow with every step, since style and layout have to consider them all. Two remedies: don't create them in the first place (a **virtual list**, as in the lesson on tables), or tell the browser that a part can be calculated separately:

```css
.comment { content-visibility: auto; contain-intrinsic-size: auto 120px; }
```

Whatever's outside the visible area is then skipped. One line of CSS, and very effective on long pages.

:::quiz
questions:
  - q: "Which animation is the cheapest?"
    options: ["margin-left", "width", "transform", "box-shadow"]
    answer: 3
    why: It only moves a finished layer. The others need layout or paint.
  - q: "What's layout thrashing?"
    options: ["Alternately changing something and reading a size, so that layout is calculated again and again", "Too much CSS", "A page without a design", "Too many pictures"]
    answer: 1
    why: First read everything, then write everything, and it's calculated once.
  - q: "Which script holds up reading the HTML?"
    options: ["type=module", "One with defer", "One with async, while it's loading", "One without any addition in the head"]
    answer: 4
    why: The parser stops, waits for the download and runs it before it goes on.
:::

:::video
youtube_id: PkOBnYxqj3k
title: Critical rendering path - Crash course on web performance (Fluent 2013)
channel: Ilya Grigorik
minutes: 41
why: "The first 20 minutes explain DOM, CSSOM and blocking better than most newer talks."
:::

:::think
prompt: |
  An accordion on a help page opens with `height: 0` to `height: auto`. It judders on phones. Below it there's a page with 3,000 elements. What possibilities do you have, and what does each cost?
answer: |
  The cause: height is layout, in every picture, and below it 3,000 elements move. **One**: leave out the animation. Opens immediately, costs nothing, and honestly nobody misses it. **Two**: open at once, and only fade in the **contents** with `opacity` and a small `translateY`. One layout instead of twenty, and it still feels gentle. My choice. **Three**: animate `grid-template-rows: 0fr` to `1fr`. Solves the problem of `auto`, but is still layout in every picture. **Four**: make the 3,000 elements cheaper, with `content-visibility: auto` on the sections. That helps everywhere on this page, not only here. And before you do any of it: record it once under "Performance", to see whether the time is really spent in layout. And respect `prefers-reduced-motion`, as some people get dizzy.
:::
