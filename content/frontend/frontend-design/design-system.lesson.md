---
title: "Design: a design system"
level: staff
minutes: 12
summary: Twelve teams, forty kinds of button. A design system isn't a library of components but an agreement, with tokens, building blocks, and people who look after it.
outcomes:
  - Build up tokens in layers, including dark mode
  - Design a component API that lasts
  - Plan introduction, versions and maintenance
key_points:
  - Tokens name the purpose, not the colour.
  - Behaviour from a library, looks from you.
  - A system nobody uses is only a hobby. Measure how widely it's used.
  - Breaking changes come with a tool that carries them out.
references:
  - {kind: article, title: Atomic Design, url: "https://bradfrost.com/blog/post/atomic-web-design/", source: Brad Frost, why: "The way of thinking from small parts to whole pages, by its originator."}
  - {kind: docs, title: Design Tokens Community Group, url: "https://www.designtokens.org/", source: W3C Community Group, minutes: 2, why: "The common file format for tokens, so that design tools and code speak the same language."}
  - {kind: docs, title: Radix Primitives, url: "https://www.radix-ui.com/primitives", source: Radix, why: "Behaviour and accessibility without looks. Read how the interfaces are cut."}
  - {kind: docs, title: GOV.UK Design System, url: "https://design-system.service.gov.uk/", source: GOV.UK, why: "One of the best. For each pattern it says when you should not use it."}
  - {kind: video, title: "What the #&%$ are Design Tokens?", url: "https://www.youtube.com/watch?v=wtTstdiBuUk", source: UX Lord, minutes: 7, why: "Clears up the term in six minutes."}
interview:
  - q: How do you build dark mode into a design system?
    level: advanced
    a: Through a layer of tokens that names purposes, such as surface, text and border. Components only use these. For dark mode I give the same names other values, as CSS variables on the root element. No component knows anything about it. I choose the dark values deliberately and check the contrast, since simply inverting looks bad and is often illegible.
  - q: Twelve teams, each with buttons of their own. How do you get them to a shared system?
    level: staff
    a: Not with an order. I count what there is, and start with what everybody needs and nobody likes doing, tokens, button, form field, dialogue. I build it together with one or two teams on a real page. For the move there's a codemod, and a linter rule for new code. I measure the share per team and make it visible. And there's a quick way for requests, or people will build round it.
---
Lego works because one measurement has been the same since 1958: the distance between the studs. Not because all the pieces were the same.

A design system lays down the distance between the studs. What the teams build from it is their business.

## Is it worth it?

One team, one app: **no**. Take a finished library, and adapt the colours. It's worth it when several teams or apps are supposed to look and behave the same, and the same dialogue is being repaired for the fifth time.

## Layer 1: tokens

:::slides
title: Three levels of names
nodes:
  p: blob 0,1.5 Palette | blue-600
  s: doc 5.4,1.5 Purpose | action
  k: service 10.8,1.5 Component | button
frames:
  - title: The palette
    text: "All the colours that exist: blue-50 to blue-900, grey, red. Only raw material. **No** component uses it directly."
    hot: [p]
  - title: The purpose
    text: "surface, text, text-muted, border, action, danger. Here it's decided what blue-600 is **for**."
    links: ["p ~> s"]
    hot: [s]
  - title: The component
    text: "The button says: background = action. It doesn't know that it's blue."
    links: ["p -> s", "s ~> k"]
    hot: [k]
  - title: Dark mode
    text: "Only the middle layer points elsewhere: action = blue-400, surface = grey-900. Not a single component is touched. The second brand works in just the same way."
    links: ["p ~> s: other values", "s -> k"]
    hot: [s]
:::

```css
:root { --surface: white; --text: #1a1a1a; --action: #2453d6; }
[data-theme='dark'] { --surface: #16181d; --text: #ececec; --action: #8fabff; }
.button { background: var(--action); }
```

The same goes for spacing, font sizes, radii, durations. A name like `--blue` is a trap: at the next rebrand, `--blue` will be green.

## Layer 2: components

The **behaviour** of a dialogue, a menu or a combobox is hard: focus, keyboard, screen reader, touch, right-to-left. Others have solved that (Radix, React Aria, Base UI). You bring the **looks** and the interface.

:::compare
tabs:
  - label: Lasts
    text: |
      ```tsx
      <Button variant="danger" size="small" disabled>Delete</Button>
      <Dialog><Dialog.Title>…</Dialog.Title>…</Dialog>
      ```
      Few variants, named by meaning. Parts that can be put together. All the attributes of the genuine element get through.
  - label: Falls apart
    text: |
      ```tsx
      <Button color="#c00" isSmall hasIconLeft textBold marginTop={12} />
      ```
      Each wish a prop. Colour as a value: then the system isn't one. And `marginTop` belongs to whoever places the button.
:::

Leave a way out on purpose, `className` for instance. A system without an exit gets bypassed, with a copy.

Two ways of delivering: as an **npm package** (one source, updates for all, and everyone waits for you), or as **copied source code** as with shadcn/ui (the team owns it, adapts it, and gets no more updates). For twelve teams that want to look the same: a package. For one product that wants to get off the ground quickly: copying.

## Layer 3: people

:::order
prompt: In which order do you go about it?
items:
  - Count what exists, with screenshots of all the buttons
  - Tokens for colour, spacing and type
  - Button, form field and dialogue, together with one team on a genuine page
  - Documentation with examples to try out, and when not to use it
  - Codemods and a linter rule for the other teams
  - A fixed rhythm for requests and releases
why: Counting convinces the sceptics. And built on a genuine page, it solves genuine problems, instead of being beautiful in Storybook.
:::

**Documentation** in Storybook: every state of a component, visible and clickable. The more important half is the text: when do I take it, and when **don't** I? The same stories also serve as test cases: accessibility with axe, and screenshots, so that a change to the button doesn't quietly shift something somewhere else.

**Versions.** Semantic versioning, a change log for people, and for each breaking change a **codemod**, a script that rewrites the callers. "Please adapt 340 places" will otherwise mean that half of them stay on the old version for ever.

**Requests.** A team needs something that doesn't exist. If the answer takes three months, they'll build their own, and rightly so. So: a quick yes or no, and teams may contribute. A rule of thumb: only what **three** teams need goes in.

:::cards
title: How do you know that it's working?
items:
  - {front: "Coverage", back: "The share of components from the system versus home-made, per app. It can be counted in the source code."}
  - {front: "Raw values", back: "How many colours and pixel sizes stand directly in the code? Should fall."}
  - {front: "Bugs", back: "One accessibility bug repaired in the dialogue = repaired in twelve apps. Count that, since it's the best argument for the budget."}
  - {front: "Time", back: "How long does it take a new team to build its first page?"}
:::

:::sort
prompt: Does it belong in the system?
buckets: [Into the system, Stays with the team]
items:
  - {text: "A date field", into: Into the system, why: "Everybody needs it, and it's difficult to do well."}
  - {text: "A card for a tea with origin and brewing time", into: Stays with the team, why: "It knows the business. Only one team needs it."}
  - {text: "The colour for error messages", into: Into the system, why: "A token. It should mean the same everywhere."}
  - {text: "A checkout in four steps", into: Stays with the team, why: "That's a feature, built from parts of the system."}
:::

:::quiz
questions:
  - q: "Which name is best for the colour of a button?"
    options: ["--blue", "--action", "--color-3", "--2453d6"]
    answer: 2
    why: It says what it's for, and still fits when the colour changes.
  - q: "A team asks for the 19th prop on Card. What do you try first?"
    options: ["Add it", "Refuse it", "Write a second Card", "Divide the component into parts that the team can combine itself"]
    answer: 4
    why: Then the system doesn't have to know every wish.
  - q: "Version 3 renames a prop. What must come with it?"
    options: ["A codemod that adapts the callers", "An angry email", "A new logo", "Nothing, that's what major versions are for"]
    answer: 1
    why: Otherwise many will stay on version 2, and you'll be looking after both.
:::

:::video
youtube_id: wtTstdiBuUk
title: "What the #&%$ are Design Tokens?"
channel: UX Lord / Simplifying Design & Productivity
minutes: 7
why: "Also good for sending to the design side, so that you both mean the same thing."
:::

:::think
prompt: |
  After a year, your design system has 60 components, fine documentation and four people. It's used by three of twelve teams. The others say: "Too rigid, too slow." What do you do?
answer: |
  First listen, and look, not defend. Sit down with two of the nine teams for a day and try to rebuild **their** page with your system. Then you'll see for yourself where it sticks. Probable finds: they need a small deviation and there's no way out. A bug lay about for six weeks. The move would cost weeks and brings them nothing. After that: **shrink**. Perhaps 15 of the 60 components are used, and the rest only cost upkeep. Tokens first, since any team can take those on without rebuilding anything, and that alone makes the apps look related. Then answer requests within a week, even if it's a no. Send one of the four people into a team for a month. And change the measure of success from "number of components" to "share of teams that take it **voluntarily**". An order from above would raise the number, and lose the people.
:::
