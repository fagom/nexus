---
title: CSS layout without fighting
level: intermediate
minutes: 12
summary: Two tools are enough for nearly every layout, flexbox for a row and grid for a surface. Plus the three rules by which CSS decides who's right.
outcomes:
  - Choose between flexbox and grid
  - Build a layout that adapts without many breakpoints
  - Find out why a rule doesn't take effect
key_points:
  - Flexbox lets the contents decide. Grid lets the layout decide.
  - Spacing belongs to the parent, with gap.
  - Which rule wins is decided by layer, specificity and order.
  - min-width 0 solves half of all overflow riddles.
references:
  - {kind: article, title: An Interactive Guide to Flexbox, url: "https://www.joshwcomeau.com/css/interactive-guide-to-flexbox/", source: Josh W. Comeau, why: "To play with. The best explanation of why flexbox does what it does."}
  - {kind: article, title: An Interactive Guide to CSS Grid, url: "https://www.joshwcomeau.com/css/interactive-guide-to-grid/", source: Josh W. Comeau, why: "The second part, equally good."}
  - {kind: article, title: A Complete Guide to CSS Flexbox, url: "https://css-tricks.com/snippets/css/a-guide-to-flexbox/", source: CSS-Tricks, why: "For looking up. Half the world has this page open."}
  - {kind: video, title: Learn flexbox the easy way, url: "https://www.youtube.com/watch?v=u044iM9xsWU", source: Kevin Powell, minutes: 34, why: "Calm and thorough, from someone who enjoys CSS."}
interview:
  - q: When do you take flexbox and when grid?
    level: beginner
    a: Flexbox for one direction, when the contents should decide how wide they are, a toolbar for example. Grid when rows and columns have to fit together or when I want to lay down the structure from outside, such as a page frame or a gallery. They're often nested, grid outside and flexbox inside.
  - q: How does specificity work?
    level: intermediate
    a: It's compared in three stages. First IDs, then classes, attributes and pseudo-classes, then elements. One class beats any number of element names. If it's a tie, the later rule wins. Inline styles are above that, and important above everything. With cascade layers I can decide the order beforehand, regardless of specificity.
---
A bookshelf. In one kind, you put books side by side, each as wide as it is, and at the end there's some space left over. In the other kind there are fixed compartments, and everything has its place.

The first is **flexbox**. The second is **grid**. Once you've got that, you'll rarely choose wrongly.

## First of all: boxes

Everything's a box with content, `padding` (inside), `border` and `margin` (outside). Every project begins with this line, so that `width` includes padding and border:

```css
*, *::before, *::after { box-sizing: border-box; }
```

Without it, a box with `width: 100%` and `padding: 16px` is 32 pixels too wide.

## Flexbox: a row

```css
.toolbar {
  display: flex;
  align-items: center;   /* across the row */
  gap: 12px;
}
.toolbar .search { flex: 1; }   /* takes what's left over */
```

:::slides
title: Who gets the space?
frames:
  - title: Nothing said
    text: "Each one's as wide as its contents. The rest stays free at the end."
    viz:
      - type: table
        cols: [Logo, Search, Login, free, free, free]
        cells: [["80", "120", "60", "", "", ""]]
        tones: {"0,0": blue, "0,1": amber, "0,2": violet}
  - title: "Search gets flex: 1"
    text: "\"If something's left over, I'll have it.\" The login button moves to the very right, without any margin tricks."
    viz:
      - type: table
        cols: [Logo, Search, Search, Search, Search, Login]
        cells: [["80", "<", "all the", "rest", ">", "60"]]
        tones: {"0,0": blue, "0,1": amber, "0,2": amber, "0,3": amber, "0,4": amber, "0,5": violet}
  - title: "Or justify-content: space-between"
    text: "The space goes **between** the elements. Good if nobody should grow."
    viz:
      - type: table
        cols: [Logo, free, Search, free, Login]
        cells: [["80", "", "120", "", "60"]]
        tones: {"0,0": blue, "0,2": amber, "0,4": violet}
:::

`gap` is the spacing between the children, and it belongs to the **parent**. A component that brings its own `margin` along is in the way sooner or later: in the next place, a different spacing is needed.

Centring, once the great riddle, is now: `display: grid; place-items: center;`.

## Grid: a surface

```css
.page {
  display: grid;
  grid-template-columns: 240px minmax(0, 1fr);
  grid-template-rows: auto 1fr auto;
  min-height: 100dvh;
}
```

A sidebar with 240 pixels, the rest for the contents. Header and footer as high as necessary, and the middle fills up. `fr` means "a share of what's left over".

And perhaps the most useful line in all of CSS:

```css
.gallery {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(240px, 100%), 1fr));
  gap: 16px;
}
```

"As many columns as fit, each at least 240 pixels, and share out the rest." One column on the phone, five on the monitor, **without a single breakpoint**.

:::sort
prompt: Flexbox or grid?
buckets: [Flexbox, Grid]
items:
  - {text: "A row of tags that wraps", into: Flexbox, why: "flex-wrap, and each as wide as its text."}
  - {text: "A gallery with columns of equal width", into: Grid, why: "Rows and columns have to line up."}
  - {text: "An icon beside a text", into: Flexbox, why: "One direction, two things."}
  - {text: "The frame of the page with header, sidebar and contents", into: Grid, why: "The structure is laid down from outside."}
:::

## Adapting

:::compare
tabs:
  - label: Media query
    text: |
      ```css
      @media (min-width: 48rem) { .page { grid-template-columns: 240px 1fr; } }
      ```
      Asks how wide the **window** is. Right for the frame of the page. Write the small version first, and add for larger ones.
  - label: Container query
    text: |
      ```css
      .slot { container-type: inline-size; }
      @container (min-width: 400px) { .card { display: flex; } }
      ```
      Asks how wide the **surrounding box** is. Right for components: the same card is narrow in the sidebar and wide in the contents, at the same window width.
  - label: No query at all
    text: |
      `auto-fill`, `flex-wrap`, `clamp(1rem, 0.9rem + 0.5vw, 1.25rem)`.

      The best, if it works. Nothing that anyone has to maintain.
:::

## Why isn't my rule working?

The browser asks, in this order:

1. **Important and layer.** `!important` wins. After that, the order of the `@layer`s counts.
2. **Specificity.** IDs before classes before elements. `.nav a` beats `a`. `#menu a` beats every number of classes.
3. **Order.** If it's a tie, the later one wins.

The developer tools show it: right-click, "Inspect", and the losing rule is crossed out. If it doesn't appear at all, the selector doesn't match.

The way out isn't more `!important`, but **flat** selectors: one class per element. That's precisely what CSS Modules and Tailwind ensure, each in its own way. With Tailwind you write the utility classes directly on the element, with CSS Modules each file has its own names. Both solve the main problem of large projects: that a change here breaks something over there.

:::cards
title: Three riddles, three answers
items:
  - {front: "A long text blows up the flex or grid box", back: "Children don't get smaller than their contents by default. min-width: 0 on the child, or minmax(0, 1fr) in the grid."}
  - {front: "z-index: 9999 doesn't help", back: "It's caught in the **stacking context** of a parent, created by transform, opacity or position with z-index. For dialogues and popovers use dialog or popover, which live above everything."}
  - {front: "position: sticky doesn't stick", back: "top is missing, or a parent has overflow: hidden."}
:::

And one more habit: `rem` for font sizes and spacing instead of `px`, so that it grows along when somebody sets a larger font in their browser.

:::quiz
questions:
  - q: "A row with a logo, a search field and a button. The search field should take all the remaining space. What?"
    options: ["width: 100% on the search field", "Three media queries", "position: absolute", "display: flex on the parent and flex: 1 on the field"]
    answer: 4
    why: It gets what's left over, whatever the others need.
  - q: "Which one wins: .menu a or #nav a?"
    options: ["The later one", "#nav a", ".menu a", "The shorter one"]
    answer: 2
    why: An ID outweighs any number of classes. The order only counts in a tie.
  - q: "A card should look different in a narrow sidebar than in the wide middle, at the same window width. What do you need?"
    options: ["A container query", "A media query", "!important", "Two components"]
    answer: 1
    why: Only it asks about the surrounding box instead of the window.
:::

:::video
youtube_id: u044iM9xsWU
title: Learn flexbox the easy way
channel: Kevin Powell
minutes: 34
why: "If flexbox has always been trial and error for you until now, this ends it."
:::

:::think
prompt: |
  A table of file names in a sidebar. The names are supposed to be cut off with "…". You've set `overflow: hidden; text-overflow: ellipsis; white-space: nowrap`. Nothing is cut off, and the sidebar gets wider instead. Why?
answer: |
  `text-overflow` only cuts if the box is **narrower** than its contents. But yours grows along: the row is a flex container, and its children have `min-width: auto`, which means "never narrower than my contents". With `nowrap` that's the full file name. So it never gets too tight. Solution: `min-width: 0` on the flex child, and on **every** flex or grid level above it as well, as otherwise the next one up is the one that doesn't shrink. In a grid it's `minmax(0, 1fr)` instead of `1fr`. Work your way up from the inside with the developer tools until you find the first box that's too wide. And don't forget the person who needs the full name: a `title` isn't enough on a phone or with a keyboard, so for example show it in the detail view.
:::
