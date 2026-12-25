---
title: Testing a frontend
level: advanced
minutes: 12
summary: Test what the user sees and does, not how it's built inside. Then your tests survive a rebuild, and turn red when something's really broken.
outcomes:
  - Decide what's tested at which level
  - Write component tests that survive a rebuild
  - Keep end-to-end tests few and stable
key_points:
  - Look for things as a person would, by role and name.
  - Fake the network, not your own components.
  - Don't wait for a time but for a result.
  - A few real journeys through the browser are worth more than a hundred snapshots.
references:
  - {kind: article, title: "Write tests. Not too many. Mostly integration.", url: "https://kentcdodds.com/blog/write-tests", source: Kent C. Dodds, minutes: 16, why: "The essay behind the title of a whole school of testing."}
  - {kind: docs, title: About Queries, url: "https://testing-library.com/docs/queries/about/", source: Testing Library, minutes: 10, why: "Which query in which order, and why."}
  - {kind: docs, title: Best Practices, url: "https://playwright.dev/docs/best-practices", source: Playwright, minutes: 12, why: "How end-to-end tests stay stable."}
  - {kind: video, title: "Kent C. Dodds – Write tests. Not too many. Mostly integration.", url: "https://www.youtube.com/watch?v=Fha2bVoC8SE", source: Kent C. Dodds, minutes: 17, why: "The talk that goes with the essay."}
interview:
  - q: What do you test in a frontend, and what don't you?
    level: intermediate
    a: Logic such as prices and permissions with quick unit tests, behaviour of components with Testing Library, so click and see what appears, with a faked network. And the three to ten journeys that the company lives off end to end in a real browser. I don't test internal state, whether a certain function was called inside, or the libraries themselves.
  - q: An end-to-end test fails once in twenty runs. What do you do?
    level: intermediate
    a: Take it seriously, because a test that nobody believes is worse than none. First I look at the recording. Usually it's a fixed wait, shared test data or an animation. I wait for a visible result instead, give each test its own data, and take it out of the blocking set until it's stable. Simply repeating it hides real races.
---
You test a new door. Does it open with the handle? Does it lock? Does it open with the key?

You **don't** test whether the screw in the lock is made of brass. If somebody uses a better screw tomorrow, the door's still a good door. A test that turns red because of it only makes work.

## As a user

```tsx
test('adds a tea to the basket', async () => {
  const user = userEvent.setup()
  render(<TeaPage />)

  await user.click(await screen.findByRole('button', { name: 'Add Assam' }))

  expect(screen.getByRole('status')).toHaveTextContent('1 item in the basket')
})
```

No class name, no internal state, no `testid`. Whether there's `useState`, a reducer or Zustand behind it, this test doesn't mind.

:::cards
title: In this order
items:
  - {front: "getByRole('button', { name })", back: "The best. As a screen reader finds it. If it doesn't work, your page often has a problem as well."}
  - {front: "getByLabelText", back: "For form fields."}
  - {front: "getByText", back: "For text that isn't a control."}
  - {front: "getByTestId", back: "The emergency exit, if nothing else fits."}
:::

`getBy` has to be there **now**. `queryBy` is for "isn't there". `findBy` **waits** until it appears. That already covers most of the riddles with asynchronous things.

## Which level?

:::slides
title: Three levels
nodes:
  l: doc 0,1.5 Logic | Vitest, 1 ms
  c: service 5.4,1.5 Components | jsdom, 50 ms
  e: client 10.8,1.5 Journey | browser, 5 s
frames:
  - title: Logic
    text: "Prices, permissions, reducers, date calculations. Pure functions, many cases, no browser. Where a number can be wrong, it's worthwhile."
    hot: [l]
  - title: Components
    text: "A page or a form with everything in it, only the network's faked. Finds most mistakes for the money. **Most of your tests.**"
    links: ["l -> c"]
    hot: [c]
  - title: Journeys
    text: "Log in, buy, pay, in a real browser against a real system. Slow and valuable. Five to twenty, not five hundred."
    links: ["c -> e"]
    hot: [e]
:::

TypeScript and the linter are the level below. They've already found the typos before a test starts.

:::sort
prompt: Where does it belong?
buckets: [Logic, Component, Journey]
items:
  - {text: "Discount is 10 percent from 50 euros on, rounded properly", into: Logic, why: "Twenty cases in a table, in milliseconds."}
  - {text: "The form shows an error at the right field when the server says 422", into: Component, why: "Fake the network, and send it."}
  - {text: "Register, confirm, log in", into: Journey, why: "Several systems together. If this breaks, everything's at a standstill."}
  - {text: "Escape closes the dialogue and the focus goes back", into: Component, why: "Best of all in a real browser, since jsdom only imitates focus and has no layout."}
:::

## Faking the network

Don't replace `fetchTeas` with a dummy but the **answer from the server**:

```tsx
const server = setupServer(
  http.get('/api/teas', () => HttpResponse.json([{ id: '1', name: 'Assam', price: 450 }])),
)

test('shows an error and a retry button', async () => {
  server.use(http.get('/api/teas', () => new HttpResponse(null, { status: 500 })))
  render(<TeaPage />)
  expect(await screen.findByRole('button', { name: 'Try again' })).toBeVisible()
})
```

That's **MSW** (Mock Service Worker). Your own code runs completely, including the URL, checking `res.ok` and the schema. And the error case, which hardly anybody tries out by hand, is one line.

The danger remains that your fake doesn't agree with reality. Create it with the same types or schemas as the real API, and have the few journeys run against the real one.

## End to end

```ts
test('buy a tea', async ({ page }) => {
  await page.goto('/teas')
  await page.getByRole('button', { name: 'Add Assam' }).click()
  await page.getByRole('link', { name: 'Basket' }).click()
  await expect(page.getByText('4.50')).toBeVisible()
})
```

**Playwright** waits by itself until the button's there, visible and clickable. So:

:::compare
tabs:
  - label: Flaky
    text: |
      `waitForTimeout(2000)`, `.btn-primary:nth-child(3)`, all tests use the same user, one test depends on the one before.
  - label: Stable
    text: |
      `expect(...).toBeVisible()`, role and name, own data for each test (created through the API), log in once and reuse the session.
:::

If something does go wrong, the **trace** is worth its weight in gold: every step with a picture, network and console, for looking through afterwards.

## What's hardly worthwhile

**Snapshots** of entire pages. They turn red with every changed class, and after the third time everyone presses "update" without looking. **Coverage** as a target: 100 percent is reached with tests that check nothing. Coverage shows you what definitely **isn't** tested, no more than that. And **visual comparisons** (screenshots) are good for a component library, but laborious for pages with changing contents.

:::note
kind: insight
title: The test that a bug leaves behind
text: |
  If something breaks in production, first write a test that **reproduces** it, and see it red. Then repair it. Over the years this produces exactly the tests your project needs, and not the ones that a rule book demands.
:::

:::quiz
questions:
  - q: "You rebuild useState as a reducer, and 30 tests turn red, though the page does the same. What does that say?"
    options: ["The rebuild's wrong", "The tests check how it's built, instead of what it does", "Reducers can't be tested", "There are too few tests"]
    answer: 2
    why: Good tests don't notice such a rebuild at all.
  - q: "How do you check that an element is no longer there?"
    options: ["getBy and hope for an error", "findBy", "With a wait of 2 seconds", "queryBy, and expect it not to be there"]
    answer: 4
    why: queryBy returns null instead of failing.
  - q: "What do you best replace in a component test?"
    options: ["The answers of the server", "The child components", "React", "Your own hooks"]
    answer: 1
    why: Then as much real code as possible runs, and only the border is faked.
:::

:::video
youtube_id: Fha2bVoC8SE
title: Kent C. Dodds – Write tests. Not too many. Mostly integration.
channel: Paul Dowman's tech events and interviews
minutes: 17
why: "Why the middle level brings the most for the least money."
:::

:::think
prompt: |
  You take over an app with no tests at all, 200 components, a release each week, and something breaks nearly every time. You have two days. What do you do?
answer: |
  Don't start with component 1 of 200. In two days, a **safety net from above**: Playwright, and in it the five journeys without which the company earns nothing, for example log in, search, buy, pay, view an order. Have them run in the pipeline before each release. That catches the bad cases already, without touching a line of the app. In what time's left: `tsc --noEmit` and the linter in the pipeline as well, and an error monitor in production, so that you know what really breaks. After that a rule instead of a project: each repaired bug leaves behind a test, and whoever changes something in a component without tests writes one or two for it. In half a year, the important places will be covered, and the parts that nobody ever touches rightly won't be.
:::
