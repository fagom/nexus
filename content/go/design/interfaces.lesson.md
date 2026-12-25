---
title: Small interfaces
level: intermediate
minutes: 13
summary: In Go, a type doesn't announce which interfaces it fulfils. It just does. That turns the usual thinking upside down, and makes testing easy.
outcomes:
  - Define an interface where it's used
  - Explain why an error can be not nil although there's none
  - Decide when an interface does more harm than good
key_points:
  - Whoever has the methods fulfils the interface. Without any announcement.
  - Small is good. The most important ones have a single method.
  - Take interfaces, return concrete types.
  - An interface holding a nil pointer isn't nil itself.
references:
  - {kind: video, title: "Golang: The Last Interface Explanation You'll Ever Need", url: "https://www.youtube.com/watch?v=SX1gT5A9H-U", source: Flo Woelki, minutes: 18, why: "From the idea to the use in tests, with code."}
  - {kind: docs, title: Effective Go, url: "https://go.dev/doc/effective_go", source: The Go team, minutes: 73, why: "The section \"Interfaces and other types\"."}
  - {kind: docs, title: "FAQ: Why is my nil error value not equal to nil?", url: "https://go.dev/doc/faq#nil_error", source: The Go team, why: "The trap from this lesson, explained by those who built it."}
interview:
  - q: What does accept interfaces, return structs mean?
    level: intermediate
    a: As a parameter I only ask for what I need, for instance an io.Reader, so that callers can pass a file, a network connection or a string. I return the concrete type, so that callers can use everything it offers, and I can add methods without breaking anybody. An interface as a return type hides something that the caller might need.
  - q: Why may err != nil be true, although the function returned a nil pointer?
    level: advanced
    a: An interface value consists of a type and a value. If I return a variable of type *MyError that's nil, the type's filled in, and only the value is nil. The interface as a whole is therefore not nil. The solution is to declare the return type as error and to return a literal nil.
---
A socket doesn't care what you plug in. Lamp, toaster, charger. Nobody had to register the toaster with the socket. The plug fits, and so it works.

In most languages the toaster has to declare: "I implement SocketDevice." In Go it's enough to **have the plug**.

## The interface belongs to whoever uses it

You're writing a service, and it needs teas from somewhere:

```go
// in the package that needs something
type Store interface {
	Tea(ctx context.Context, id string) (Tea, error)
}

type Server struct{ store Store }
```

```go
// in quite a different package. It knows nothing about Store.
type Postgres struct{ pool *pgxpool.Pool }

func (p *Postgres) Tea(ctx context.Context, id string) (Tea, error) { ... }
func (p *Postgres) Orders(...) ...      // and thirty more
```

`Postgres` fits. It has thirty-one methods, and the server only sees the **one** that it needs. In a test, you plug in something else:

```go
type memStore map[string]Tea

func (m memStore) Tea(_ context.Context, id string) (Tea, error) {
	t, ok := m[id]
	if !ok {
		return Tea{}, ErrNotFound
	}
	return t, nil
}
```

A handful of lines, and no library for mocks needed.

:::diagram
title: The user defines what's needed
nodes:
  s: service 0,1.6 Server
  i: gateway 4.8,1.6 Store | 1 method
  p: db 9.6,0 Postgres | 31 methods
  m: doc 9.6,3.2 memStore | for tests
links:
  - "s -> i: needs"
  - "p ..> i: fits"
  - "m ..> i: fits"
caption: Postgres and memStore don't know that Store exists. So the server doesn't depend on them, nor they on the server.
:::

## The great little ones

:::cards
title: From the standard library
items:
  - {front: "io.Reader", back: "Read(p []byte) (n int, err error). Files, connections, HTTP bodies, unpacked archives. All are read the same way."}
  - {front: "io.Writer", back: "Write(p []byte) (n int, err error). That's why json.NewEncoder(w) can write to a file or straight into an HTTP answer."}
  - {front: "error", back: "Error() string. So errors aren't anything special in the language, just an interface."}
  - {front: "fmt.Stringer", back: "String() string. Whoever has it decides how they're printed."}
  - {front: "http.Handler", back: "ServeHTTP(w, r). Every web framework in Go is built on this."}
:::

Because they're so small, they can be put together. `gzip.NewReader(resp.Body)` takes a Reader, and **is** one. Like Lego: `io.Copy(file, gzip.NewReader(resp.Body))` unpacks a download of any size straight to the disk, with 32 KB of memory.

The larger the interface, the less often it fits. With twenty methods there's usually one single type that fulfils it, and then it's merely a second list of the same names.

## What's really inside

An interface value is a pair: **which type**, and **which value**. This explains the most famous trap in Go:

:::slides
title: The nil that isn't
frames:
  - title: Really nil
    text: "var err error. Neither type nor value. err == nil is true."
    viz:
      - type: table
        cols: [type, value]
        cells: [["nil", "nil"]]
        tones: {"0,0": found, "0,1": found}
  - title: A nil pointer gets packed in
    text: "func find() error { var e *MyError; return e }. The pointer's nil, but it **has a type**."
    viz:
      - type: table
        cols: [type, value]
        cells: [["*MyError", "nil"]]
        tones: {"0,0": bad, "0,1": found}
  - title: The comparison
    text: "find() == nil compares the pair. The type isn't empty, so it's **false**. The caller sees an error, where there is none."
    viz:
      - type: table
        cols: [type, value, "== nil"]
        cells: [["*MyError", "nil", "false"]]
        tones: {"0,0": bad, "0,2": bad}
  - title: Doing it right
    text: "Never keep errors in a variable of a concrete type. The return type is error, and if all's well: return nil."
    viz:
      - type: table
        cols: [type, value, "== nil"]
        cells: [["nil", "nil", "true"]]
        tones: {"0,0": found, "0,1": found, "0,2": found}
:::

If you need the type back, there's the **type switch**:

```go
switch v := x.(type) {
case string:
	return len(v)
case fmt.Stringer:
	return len(v.String())
default:
	return 0
}
```

`any` is the empty interface. Everything fits, and so it says nothing. Use it at the edges (unknown JSON), and as rarely as possible inside.

## Not too early

:::sort
prompt: Interface or not?
buckets: [Worth it, Leave it out]
items:
  - {text: "The database access, so that handlers can be tested without a database", into: Worth it, why: "Two genuine implementations, one for tests."}
  - {text: "UserService with UserServiceImpl, because that's how it was done in Java", into: Leave it out, why: "One implementation, two lists. Use the concrete type."}
  - {text: "A function that reads CSV and takes an io.Reader", into: Worth it, why: "File, upload and test string all fit."}
  - {text: "\"We might change the database one day\"", into: Leave it out, why: "Then introduce it that day. In Go it costs nothing, since the other side doesn't have to be touched."}
:::

That last one is the real gain of the silent fulfilling. You can introduce an interface **afterwards**, even for types that you didn't write.

:::quiz
questions:
  - q: "How does a type declare that it implements an interface?"
    options: ["With implements", "Not at all, having the methods is enough", "By an entry in go.mod", "By embedding"]
    answer: 2
    why: If you want the compiler to check it anyway, write var _ Store = (*Postgres)(nil).
  - q: "Where does an interface ideally belong?"
    options: ["In a package of its own called interfaces", "Next to the implementation", "In main", "In the package that uses it"]
    answer: 4
    why: The user knows which methods are needed. Usually few.
  - q: "Why does io.Copy work with files, connections and memory?"
    options: ["It only needs a Reader and a Writer", "It has a version for each", "By using any", "Thanks to generics"]
    answer: 1
    why: Whatever can Read and whatever can Write fit together.
:::

:::video
youtube_id: SX1gT5A9H-U
title: "Golang: The Last Interface Explanation You'll Ever Need"
channel: Flo Woelki
minutes: 18
why: "Afterwards, look for a place in your own code where a parameter is asking for more than it needs."
:::

:::think
prompt: |
  A function has the signature `func Export(f *os.File, orders []Order) error`. What's the cost of `*os.File` here, and what would you write?
answer: |
  It only writes, but it demands a real file. So for a test you need a temporary file, the export can't go straight into an HTTP answer, and can't be compressed or uploaded without a detour via the disk. `func Export(w io.Writer, orders []Order) error` does the same, and accepts all of it: a file, `http.ResponseWriter`, `gzip.Writer`, `bytes.Buffer`. It's also **more honest**: with `*os.File`, the function could close or delete the file, or read from it. With `io.Writer`, you see at the signature that it does nothing but write. Asking for less says more.
:::
