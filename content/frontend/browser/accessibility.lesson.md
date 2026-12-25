---
title: Pages that everyone can use
level: intermediate
minutes: 12
summary: Accessibility is mostly correct HTML. Learn the few rules that remove most barriers, and how you can check them in five minutes without any special equipment.
outcomes:
  - Choose the right HTML element instead of rebuilding it
  - Make a dialogue and a form operable with a keyboard
  - Check a page yourself for the most common barriers
key_points:
  - A button is a button. A div with onClick isn't one.
  - Everything that works with a mouse has to work with the keyboard.
  - Every input field needs a label, and every picture a decision about alt.
  - No ARIA is better than wrong ARIA.
references:
  - {kind: docs, title: ARIA Authoring Practices Guide, url: "https://www.w3.org/WAI/ARIA/apg/", source: W3C, why: "For every pattern such as tabs, menu or combobox: the keys, the roles and an example."}
  - {kind: course, title: Learn Accessibility, url: "https://web.dev/learn/accessibility", source: web.dev, why: "A free course in small chapters."}
  - {kind: article, title: The WebAIM Million, url: "https://webaim.org/projects/million/", source: WebAIM, why: "What's wrong on the million most-visited home pages. The numbers in this lesson come from there."}
  - {kind: video, title: "Web Accessibility Tutorial (A11y)", url: "https://www.youtube.com/watch?v=VyWRmepESoQ", source: RoadsideCoder, minutes: 24, why: "Keyboard, contrast and semantics, shown on one page."}
interview:
  - q: "Why not use <div onClick>?"
    level: beginner
    a: It can't be reached with Tab, doesn't react to Enter or the space bar, and a screen reader doesn't announce it as something you can press. I'd have to add tabindex, role, key handling and a disabled state by hand. A button element has all of that. I can style its looks as I like.
  - q: What do you have to consider for a modal dialogue?
    level: intermediate
    a: The focus moves in when it opens, stays in there, and goes back to the trigger when it closes. Escape closes it. The page behind it can't be operated. It has a role and a name. With the dialog element and showModal I get nearly all of that from the browser, and only take care of the name and sensible initial focus.
---
A ramp in front of a building was built for wheelchairs. It's used by parents with prams, by people with suitcases, by whoever has sprained an ankle, and by the parcel service.

It's the same on the web. Subtitles help in the train. Good contrast helps in the sun. Operation by keyboard helps everybody who's fast. And we'll all grow old sometime.

## What's usually wrong

:::bars
title: Share of the million largest home pages with this error
unit: " %"
caption: "WebAIM Million, 2026. These six make up 96 percent of all the errors found automatically. The list has been the same for seven years."
items:
  - {label: Text with too little contrast, value: 83.9}
  - {label: Images without alternative text, value: 53.1}
  - {label: Input fields without a label, value: 51}
  - {label: Empty links, value: 46.3}
  - {label: Empty buttons, value: 30.6}
  - {label: No language given, value: 13.5}
:::

The good news: none of these is hard. Each can be put right in minutes.

## The right element

```html
<div class="btn" onclick="save()">Save</div>     <!-- looks like a button -->
<button type="button" onclick="save()">Save</button>   <!-- is one -->
```

The second one can be reached with Tab, reacts to Enter and the space bar, says "Save, button" to a screen reader and can be disabled. The first can do **none** of that.

:::sort
prompt: Button or link?
buckets: [button, "a href"]
items:
  - {text: "Go to the basket", into: "a href", why: "Leads to another address. Opens in a new tab with the middle mouse button."}
  - {text: "Put in the basket", into: button, why: "Does something."}
  - {text: "Open the filter", into: button, why: "Does something on this page. With aria-expanded."}
  - {text: "A tea's card that leads to the tea", into: "a href", why: "A link, so that it can be bookmarked and shared."}
:::

The structure counts as well: one `<h1>`, then `<h2>`, `<h3>` without leaps. People with a screen reader jump from heading to heading, as you skim with your eyes. Likewise `<nav>`, `<main>`, `<button>`, `<ul>`: each of them says something that a `<div>` keeps quiet about.

## Labels

```html
<label for="email">Email</label>
<input id="email" type="email" autocomplete="email"
       aria-describedby="email-error" aria-invalid="true" />
<p id="email-error">There's an @ missing.</p>
```

A `placeholder` isn't a label. It disappears when typing, and then nobody knows what was asked.

Buttons with only an icon need a name: `<button aria-label="Close">×</button>`. That's what "empty button" means in the chart above.

With pictures you decide: does it say something? Then describe what it says, `alt="Bar chart, sales have doubled since May"`. Is it only decoration? Then `alt=""`, empty but **present**. If the attribute's missing completely, many screen readers read out the file name.

## The keyboard

:::slides
title: A dialogue, done properly
nodes:
  b: client 0,1.4 Button | "Delete"
  d: doc 5.4,1.4 Dialogue
  p: doc 10.8,1.4 Page behind it
frames:
  - title: Open
    text: "The focus moves **into** the dialogue, preferably onto something harmless such as \"Cancel\". A screen reader reads out the title."
    links: ["b ~> d: focus"]
    hot: [d]
  - title: Inside
    text: "Tab goes round within the dialogue. The page behind it can't be reached, with neither mouse nor keyboard."
    links: ["d ..> p: locked"]
    hot: [d]
  - title: Close
    text: "Escape or a button. The focus goes **back** to where it came from. Otherwise it's at the top of the page, and the person has to walk the entire way again."
    links: ["d ~> b: focus back"]
    hot: [b]
:::

You no longer have to build that yourself. `<dialog>` with `showModal()` does the locking, the Escape and the return of the focus. For menus, comboboxes and tabs, take a library whose behaviour's been tested (Radix, React Aria, Base UI), and give it your looks. A combobox built from scratch looks easy and is weeks of work.

And **never** simply remove the focus outline: `outline: none` makes the keyboard blind. If it bothers you with the mouse, style `:focus-visible`, which only appears where it's needed.

## ARIA: carefully

ARIA attributes **tell** a screen reader something. They change **nothing** about the behaviour. `role="button"` on a `div` says "I'm a button", and then Enter does nothing. That's worse than saying nothing.

The useful ones:

:::cards
title: ARIA that you really need
items:
  - {front: "aria-label", back: "A name, if there's no visible text."}
  - {front: "aria-expanded", back: "On the button that opens something. true or false."}
  - {front: "aria-describedby", back: "Points to the hint or the error message."}
  - {front: "aria-live=\"polite\"", back: "Whatever changes in here is read out. \"3 results\", \"Saved\". The element has to be there beforehand."}
  - {front: "aria-hidden=\"true\"", back: "Leave this out. For decorative icons. Never on something that can get the focus."}
:::

## Contrast, colour and movement

Text needs a contrast of at least **4.5 : 1**, and large text 3 : 1. The developer tools show it in the colour picker. Light grey on white is the most frequent error of all.

Colour alone is never information: about 1 in 12 men can't tell red and green apart easily. So "red field" plus icon plus text. And with `prefers-reduced-motion`, switch off large movements.

## Check it in five minutes

1. **Put the mouse away.** Can you get everywhere with Tab, see where you are, and complete the task?
2. **Zoom to 200 percent.** Is anything cut off?
3. **Run Lighthouse or axe.** Finds around a third to a half of the problems, and the rest only people find.
4. **Switch on a screen reader** (Mac: Cmd + F5) and fill in a form with your eyes closed.

:::note
kind: insight
title: Good tests like good HTML
text: |
  Testing Library finds elements the way a screen reader does: `getByRole('button', { name: 'Save' })`. If your test can't find the button, neither can many people. And coding agents that operate a browser read the same tree.
:::

:::quiz
questions:
  - q: "What does role=\"button\" on a div achieve?"
    options: ["It's announced as a button, but doesn't react to keys", "It becomes a real button", "Nothing at all", "It's reachable with Tab"]
    answer: 1
    why: ARIA describes, and it doesn't do anything. Take button.
  - q: "A purely decorative wave as an image. Which alt?"
    options: ["alt=\"wave\"", "No alt attribute", "alt=\"\"", "alt=\"image\""]
    answer: 3
    why: Empty but present says that it can be skipped. Without the attribute, the file name's often read out.
  - q: "A dialogue closes. Where does the focus go?"
    options: ["To the start of the page", "To the button that opened it", "Nowhere", "To the address bar"]
    answer: 2
    why: Otherwise the person has lost their place.
:::

:::video
youtube_id: VyWRmepESoQ
title: "Web Accessibility Tutorial (A11y) - Keyboard Navigation, Aria Tags, Contrast, Semantics and more!"
channel: RoadsideCoder
minutes: 24
why: "Shows with a real page how it sounds and feels when something's missing."
:::

:::think
prompt: |
  Your product manager says: "Blind people don't use our app at all. Let's leave it for later." What do you answer?
answer: |
  First, a question back: how would we know? If the app can't be used, nobody appears in the statistics, and that's then the proof. Second, it's not only about blind people: far more people have poor sight, a trembling hand, a broken arm, an old monitor in the sun. Third, in many countries it's a **duty**. The European Accessibility Act has applied since June 2025, for online shops and banking among others. And fourth, the price: at the beginning, it costs nearly nothing to write `button` instead of `div`. Afterwards it means touching each component. So I wouldn't ask for a big project but for three rules from today: right elements, labels, and keyboard as part of "done". And an automatic check in the pipeline so that it doesn't get worse.
:::
