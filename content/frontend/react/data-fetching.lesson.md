---
title: Data from the server
level: advanced
minutes: 12
summary: Server data isn't your state. It's a copy that's getting older. A library such as TanStack Query manages that copy, and suddenly half of the code disappears.
outcomes:
  - Explain what makes server state different
  - Load, refresh and change data with a query library
  - Update optimistically and handle the failure
key_points:
  - What's on the server belongs to the server. You have a copy with an age.
  - The query key says what the data depends on.
  - After a change, declare what's out of date.
  - Loading, error, empty and there are four states. Design all four.
references:
  - {kind: docs, title: TanStack Query Overview, url: "https://tanstack.com/query/latest/docs/framework/react/overview", source: TanStack, why: "The official introduction. After that, read \"Important Defaults\"."}
  - {kind: article, title: Practical React Query, url: "https://tkdodo.eu/blog/practical-react-query", source: "Dominik Dorfmeister", minutes: 15, why: "By one of the maintainers. The start of a series that's better than most courses."}
  - {kind: video, title: React Query Makes Writing React Code 200% Better, url: "https://www.youtube.com/watch?v=lVLz_ASqAio", source: Web Dev Simplified, minutes: 14, why: "From the effect to the query, live."}
interview:
  - q: Why not simply fetch in useEffect with useState?
    level: intermediate
    a: It works for one component, but then you need loading, error, cancelling on change, a shared cache so that two components don't load the same thing twice, refreshing and repetition. Every one of those is easy to forget, and the race between answers is the worst. A library has solved it once and for all, and my component only says what it needs.
  - q: What's an optimistic update, and when do you leave it out?
    level: advanced
    a: I show the result straight away, before the server's answered, and roll back if it fails. That feels instant with a like or a tick. I leave it out if failing is likely or expensive, so with payments or the last ticket. There an honest waiting state is better than taking something back.
---
You have a photo of the train departures board. It was right when you took it. Now it's three minutes old. Is it still right? The photo can't tell you.

Everything that you've fetched from a server is such a photo. The question isn't only "do I have it?" but "**how old is it, and who else has changed it?**"

## Two kinds of state

:::sort
prompt: Whose is it?
buckets: [Mine, The server's]
items:
  - {text: "Whether the menu is open", into: Mine, why: "Nobody else knows or cares."}
  - {text: "The list of orders", into: "The server's", why: "Others can change it while you're looking."}
  - {text: "The text being typed", into: Mine, why: "Until it's sent."}
  - {text: "The profile of the user who's logged in", into: "The server's", why: "Perhaps it's just being changed on the phone."}
:::

For the first kind, `useState` is made for it. For the second you need cache, age, refreshing. **TanStack Query** is the best-known library, and SWR, Apollo and RTK Query follow the same ideas.

## A query

```tsx
function TeaList({ origin }: { origin: string }) {
  const { data, isPending, error } = useQuery({
    queryKey: ['teas', { origin }],
    queryFn: ({ signal }) => fetchTeas({ origin, signal }),
    staleTime: 60_000,
  })

  if (isPending) return <TeaListSkeleton />
  if (error) return <ErrorBox error={error} />
  if (data.length === 0) return <p>No teas from {origin} at the moment.</p>
  return <ul>{data.map(t => <TeaRow key={t.id} tea={t} />)}</ul>
}
```

The **queryKey** is the name of the photo in the album. Everything that the result depends on belongs in it. If `origin` changes, it's another photo, and it gets loaded. If you switch back, the old one's still there.

:::slides
title: Two components, one key
nodes:
  a: client 0,0 List
  b: client 0,3 Badge in the header
  c: cache 5.6,1.5 Cache | ['teas']
  s: server 11.2,1.5 Server
frames:
  - title: Both ask
    text: "Both use the same key. There's **one** request, and both get the result. Nobody has to pass anything through props."
    links: ["a ~> c", "b ~> c", "c ~> s"]
    hot: [c]
  - title: Fresh
    text: "Within staleTime (here a minute), everything comes from the cache. No request."
    links: ["a ~> c", "c -> a"]
    hot: [c]
  - title: Stale
    text: "After that the old is shown **at once** and the new is fetched in the background. When it arrives, the display changes quietly."
    links: ["c -> a: old", "c ~> s", "s ~> c: new"]
    hot: [a]
  - title: Back in the tab
    text: "If the user returns after lunch, it's refreshed automatically if it's stale. That alone does away with a whole class of complaints."
    links: ["a ~> c", "c ~> s"]
    hot: [s]
:::

`staleTime` is the most important setting. The default is **0**: everything's stale immediately. That's cautious, and leads to many requests. Decide per kind of data how old it may be: stock prices a second, a list of countries a day.

## Changing something

```tsx
const queryClient = useQueryClient()
const rename = useMutation({
  mutationFn: (v: { id: string; name: string }) => api.renameTea(v),
  onSuccess: () => queryClient.invalidateQueries({ queryKey: ['teas'] }),
})

<button disabled={rename.isPending} onClick={() => rename.mutate({ id, name })}>
  {rename.isPending ? 'Saving…' : 'Save'}
</button>
```

`invalidateQueries` says: "Everything that begins with `teas` is out of date." Whatever's visible gets reloaded. You don't have to think about **who** displays teas.

### Ahead of the server

With a like, nobody wants to wait 200 ms. So **optimistically**:

:::order
prompt: Put the steps of an optimistic update in order.
items:
  - Stop running requests for this key, so that no old answer interferes
  - Remember the present state
  - Show the new state immediately
  - Send the request
  - On failure, put back what you remembered and say so
  - At the end, fetch the truth from the server in any case
why: The remembering has to come before the changing, or there's nothing to go back to. And the reload at the end corrects everything that you've guessed wrongly.
:::

React itself has `useOptimistic` for the simple cases. Leave the optimism out if a failure is likely or has consequences: "Payment successful" isn't something you take back.

## Four states, not one

:::cards
title: Design them all
items:
  - {front: "Loading", back: "A skeleton in the shape of the contents, so that nothing jumps. Under 200 ms best show nothing, otherwise it flickers."}
  - {front: "Error", back: "What happened, and a \"Try again\" button. If there's old data, show it with a note, instead of an empty page."}
  - {front: "Empty", back: "Not a blank area, but a sentence and the next step: \"No orders yet. Have a look at our teas.\""}
  - {front: "There", back: "The only one that's in the design draft."}
:::

With `useSuspenseQuery`, loading and errors move outwards: `<Suspense fallback>` and an error boundary round about deal with them, and the component inside only knows the good case.

## Avoiding stairs

Component A loads, then renders B, and only then does B load. That's the waterfall from the lesson on the network, made by hand. Ways out: start both queries in the **same** component, load in the router before the page renders (loaders), load ahead when the pointer moves over the link (`prefetchQuery`), or have the server deliver everything. That's the subject two lessons from here.

:::quiz
questions:
  - q: "The list depends on origin and page. What belongs in the queryKey?"
    options: ["Only 'teas'", "A random number", "'teas', origin and page", "The URL of the page"]
    answer: 3
    why: Everything that changes the result. Otherwise you'd see the photo of another selection.
  - q: "After renaming, the old name's still in another component. What was forgotten?"
    options: ["To invalidate the queries concerned", "A key in the list", "useMemo", "StrictMode"]
    answer: 1
    why: The cache doesn't know that the server's changed until you say so.
  - q: "For which action is an optimistic update a bad idea?"
    options: ["Like", "Ticking a to-do", "Changing the order of a list", "Buying the last concert ticket"]
    answer: 4
    why: It fails often, and taking it back is a nasty surprise.
:::

:::video
youtube_id: lVLz_ASqAio
title: React Query Makes Writing React Code 200% Better
channel: Web Dev Simplified
minutes: 14
why: "The rebuild from an effect to a query in one go."
:::

:::think
prompt: |
  Someone copies the result into state: `const { data } = useQuery(...)` and then `useEffect(() => { setTeas(data) }, [data])`, "because I want to be able to change the list". What goes wrong?
answer: |
  Now there are two truths. If the library fetches something new in the background, the effect overwrites the user's changes, in the middle of typing. Or, if you prevent that, the display stays old. In addition it renders twice each time. Ask what's meant by "change". If it's to be **filtered or sorted**: calculate while rendering. If it's to be **saved**: a mutation, optimistically if you like, which works on the cache directly. If it's a **form** that begins with server data, then a copy is actually right, but deliberately: load first, then `<TeaForm key={tea.id} initial={tea} />`, in which `useState(initial)` starts a **draft**. From then on it belongs to the user, until they save. A draft and the server's state are simply two different things.
:::
