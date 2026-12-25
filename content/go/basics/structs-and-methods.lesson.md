---
title: Structs, methods and pointers
level: beginner
minutes: 13
summary: Data in a struct, behaviour in methods, and a single question that decides about everything, do I get the original or a copy?
outcomes:
  - Define structs with methods and choose between value and pointer
  - Embed one type in another instead of inheriting
  - Write a constructor when it's needed
key_points:
  - Go always copies when passing something on. A pointer is a copy of the address.
  - A method that changes something needs a pointer receiver.
  - Within one type, use the same kind of receiver everywhere.
  - Embedding is assembling, not inheriting.
references:
  - {kind: video, title: "Golang pointers explained, once and for all", url: "https://www.youtube.com/watch?v=2XEQsJLsLN0", source: JamieGo, minutes: 14, why: "The calmest explanation of pointers for people who come from Python or JavaScript."}
  - {kind: video, title: This is your last video about Golang Structs!, url: "https://www.youtube.com/watch?v=c8H0w4yBL10", source: Flo Woelki, minutes: 16, why: "Structs, methods, embedding and the order of the fields."}
  - {kind: docs, title: Go Code Review Comments, url: "https://go.dev/wiki/CodeReviewComments", source: Go wiki, minutes: 17, why: "See \"Receiver Type\", the official help for deciding."}
interview:
  - q: When do you use a pointer receiver and when a value receiver?
    level: beginner
    a: Pointers if the method changes something, if the struct is large, or if it contains something that mustn't be copied, such as a mutex. Values for small, unchangeable things such as a point or a time. And consistently, so if one method needs a pointer, all of them get one.
  - q: Is embedding the same as inheritance?
    level: intermediate
    a: No. The outer type gets the methods of the inner one, but it isn't one. A function that expects the inner type doesn't accept the outer one. And if the inner one calls one of its own methods, it never ends up at one with the same name in the outer type. It's a shortcut for having something, and not for being something.
---
You give a colleague a **photocopy** of your shopping list. They write "milk" on it. Your list doesn't change.

You give them the **link** to your shared list. They write "milk", and you have it too.

In Go it's always one of the two, and you decide which.

## A struct with behaviour

```go
type Tea struct {
	Name  string
	Price int // in cents
}

func (t Tea) Label() string {
	return fmt.Sprintf("%s, %d cents", t.Name, t.Price)
}

tea := Tea{Name: "Assam", Price: 450}
fmt.Println(tea.Label())
```

`(t Tea)` before the name is the **receiver**, roughly what's called `self` or `this` elsewhere. Methods aren't in the struct but beside it, in the same package.

## Copy or original?

:::slides
title: Raising the price
nodes:
  m: doc 0,1.4 tea in main | 450
  c: doc 5,0 t | a copy
  p: gateway 10,1.4 t | an address
frames:
  - title: "func (t Tea) Raise(n int)"
    text: "The method gets a **copy**. It raises the price of the copy, and the copy is thrown away. In main it still says 450."
    links: ["m ~> c: copied"]
    hot: [c]
  - title: "func (t *Tea) Raise(n int)"
    text: "Now it gets the **address**. t.Price += n changes the original."
    links: ["m <-> p: the original"]
    hot: [p, m]
  - title: The call looks the same
    text: "`tea.Raise(50)` works in both cases. Go adds the & by itself. That's convenient, but it means that you have to look at the definition."
    links: ["m -> p"]
    hot: [m]
:::

The compiler doesn't warn you about the first one. The method runs, does nothing useful, and says nothing. Every beginner looks for this bug once.

:::sort
prompt: Value or pointer receiver?
buckets: [Value, Pointer]
items:
  - {text: "func (c ?) Add(item Item), changes the basket", into: Pointer, why: "Otherwise the change is lost."}
  - {text: "func (p ?) Distance(q Point) float64", into: Value, why: "Two numbers, nothing's changed."}
  - {text: "A struct with a sync.Mutex in it", into: Pointer, why: "A copied lock is a second lock, and it locks nothing."}
  - {text: "A struct with 30 fields, called a million times", into: Pointer, why: "Copying costs something."}
:::

If you're unsure, take a pointer for things with an **identity** (user, server, basket) and values for things that are only their **content** (point, time, money). And don't mix the two within one type.

## No constructors, only functions

Often you don't need one, thanks to useful zero values. If something has to be prepared or checked, it's called `New...` by convention:

```go
func NewServer(store Store, log *slog.Logger) *Server {
	return &Server{store: store, log: log, started: time.Now()}
}
```

Returning the address of a local variable is fine in Go. The compiler notices that it lives longer than the function, and puts it on the heap.

If there are many optional settings, use a struct for them: `NewServer(store, Options{Timeout: 5 * time.Second})`. The call remains readable, and new fields break nothing.

## Assembling instead of inheriting

```go
type Audit struct {
	CreatedAt time.Time
	CreatedBy string
}

func (a Audit) Age() time.Duration { return time.Since(a.CreatedAt) }

type Order struct {
	Audit          // embedded: no field name
	ID    string
	Total int
}

o.CreatedBy    // directly
o.Age()        // the method as well
```

An `Order` **has** an `Audit`, but it **isn't** one. A function that wants an `Audit` won't take an `Order`, only `o.Audit`.

:::note
kind: warning
title: What embedding also does
text: |
  All the methods of the embedded type become visible outside, wanted or not. If you embed a `sync.Mutex` in a public type, everyone can call `order.Lock()`. Then better an ordinary field: `mu sync.Mutex`.
:::

## Structs and memory

Structs lie in memory as one piece, and in the order that you wrote. The computer likes even addresses, and inserts gaps for it:

```go
type Bad  struct { A bool; B int64; C bool }   // 24 bytes
type Good struct { B int64; A, C bool }        // 16 bytes
```

With one of them that doesn't matter. With a hundred million it does: put the large ones first. Until then, order the fields by meaning.

Structs can be compared with `==`, if all their fields can. That makes them good keys for a map.

:::quiz
questions:
  - q: "`func (c Counter) Inc() { c.n++ }`. What does c.Inc() do?"
    options: ["It increases c", "It doesn't build", "It increases a copy, and c stays the same", "It crashes"]
    answer: 3
    why: The receiver's a value. (c *Counter) would be right.
  - q: "Order embeds Audit. May you pass an Order to func Print(a Audit)?"
    options: ["Yes, it inherits from it", "No, only o.Audit", "Only with a pointer", "Yes, but only the public fields"]
    answer: 2
    why: Embedding isn't inheritance. For something like that there are interfaces.
  - q: "Why does a type with a mutex always get pointer receivers?"
    options: ["Because the compiler demands it", "For speed", "Because a mutex is large", "Because a copy of the lock doesn't protect the same thing"]
    answer: 4
    why: go vet warns about it too (\"passes lock by value\").
:::

:::video
youtube_id: 2XEQsJLsLN0
title: Golang pointers explained, once and for all
channel: JamieGo
minutes: 14
why: "If * and & still feel strange, watch this first and then read the slides again."
:::

:::think
prompt: |
  ```go
  for _, tea := range teas {
      tea.Price += 50
  }
  ```
  Afterwards, all the prices are unchanged. Why, and what are two ways of doing it right? Which one would you take?
answer: |
  `tea` is a **copy** of each element, new in every pass. You're changing the copy. First way: through the position, `for i := range teas { teas[i].Price += 50 }`. Second way: make it a slice of pointers, `[]*Tea`, and then your loop would work as it stands. I'd take the **first**. A slice of values lies in memory as one piece, which is fast and easy on the garbage collector, and nobody else can change the elements behind your back. Pointers pay off if the structs are large, or if several places really are supposed to share the same tea.
:::
