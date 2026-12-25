---
title: Go like a local
level: advanced
minutes: 12
summary: Code that builds isn't yet good Go. The habits by which experienced people recognise each other, and what your first review will probably say.
outcomes:
  - Rewrite code from other languages in Go's style
  - Name things as Go does
  - Give the ten most common review comments yourself
key_points:
  - Clear beats clever. Boring is a compliment.
  - Short names for short distances, longer ones for long distances.
  - Leave early, keep the main path on the left.
  - A little copying is better than a little dependency.
references:
  - {kind: video, title: "Gopherfest 2015: Go Proverbs with Rob Pike", url: "https://www.youtube.com/watch?v=PAAkCSZUG1c", source: The Go Programming Language, minutes: 22, why: "Every proverb with its explanation. The culture in twenty minutes."}
  - {kind: docs, title: Go Code Review Comments, url: "https://go.dev/wiki/CodeReviewComments", source: Go wiki, minutes: 17, why: "What's said in reviews at Google, collected. Read this before your first pull request."}
  - {kind: docs, title: Google Go Style Guide, url: "https://google.github.io/styleguide/go/", source: Google, why: "More detailed, with reasons. \"Decisions\" and \"Best Practices\" are for looking things up."}
  - {kind: article, title: "Practical Go: Real world advice for writing maintainable Go programs", url: "https://dave.cheney.net/practical-go/presentations/qcon-china.html", source: Dave Cheney, why: "From names to concurrency, by someone who's helped to shape the community."}
interview:
  - q: What does idiomatic Go mean to you?
    level: intermediate
    a: That somebody else understands it without having to ask. Early returns, errors with context, small interfaces at the user's end, short names in small functions, useful zero values, no layers in stock. And that the tools are happy, gofmt, vet and staticcheck. When in doubt, I look at how the standard library does it.
  - q: What do people who come from Java often do wrong in Go?
    level: intermediate
    a: An interface for every type, with a single implementation. Getters called GetName. Packages by layer, such as controllers and services. Constructors for everything, and panic as a replacement for exceptions. None of that's forbidden, but it brings a lot of code that nobody needs.
---
You can speak a language without a mistake, and everybody still hears where you're from. "I would like to become a coffee" is made of correct words.

Code has an accent too. In Go you hear it particularly well, because everybody else sounds so similar.

## From Java to Go

:::slides
title: One class, translated twice
nodes:
  a: doc 0,1.5 Word for word
  b: doc 5,1.5 A little more Go
  c: doc 10,1.5 Go
frames:
  - title: Word for word
    text: "`type IUserRepository interface` with 12 methods, `UserRepositoryImpl`, `NewUserRepositoryImpl()`, `GetUserByID`. In a package `repositories`. It works. It speaks with a strong accent."
    hot: [a]
  - title: What's superfluous?
    text: "The interface has one implementation. The I and the Impl say nothing. Get says nothing. The package name says only what kind of thing it is."
    links: ["a ~> b"]
    hot: [b]
  - title: What's left
    text: "`package user`, `type Store struct`, `func (s *Store) ByID(ctx, id)`. Outside it reads: `store.ByID(ctx, id)`. Whoever needs an interface writes one with a single method, at their end."
    links: ["b ~> c"]
    hot: [c]
:::

## Names

:::cards
title: The rules, with their reasons
items:
  - {front: "Short distance, short name", back: "i, r for a reader, tc in a table test. In a function of 8 lines nobody has forgotten what r is."}
  - {front: "Long distance, long name", back: "A field or a global variable is read far away: maxRetries, not mr."}
  - {front: "Abbreviations stay in one case", back: "userID, HTTPServer, parseURL. Not userId and HttpServer."}
  - {front: "No Get", back: "user.Name(), not user.GetName(). For something that takes time, Fetch or Load, so that you see it."}
  - {front: "One method, ending in -er", back: "Reader, Stringer, Notifier."}
  - {front: "Receiver: one or two letters", back: "func (s *Store). Always the same one, never this or self."}
  - {front: "Don't repeat the type", back: "users, not userSlice. count, not countInt."}
:::

## Ten comments from your first review

:::sort
prompt: Would you comment on it?
buckets: [Good as it is, Comment]
items:
  - {text: "if err != nil { return err } else { ... }", into: Comment, why: "Leave out else after a return, and move the main path to the left."}
  - {text: "return fmt.Errorf(\"load user %s: %w\", id, err)", into: Good as it is, why: "Context, lowercase, no full stop, wrapped."}
  - {text: "errors.New(\"Failed to load the user.\")", into: Comment, why: "Lowercase and without a full stop, as it's put into the middle of other texts."}
  - {text: "_ = json.Unmarshal(b, &x)", into: Comment, why: "A swallowed error. Either check it or explain in a comment why it doesn't matter."}
  - {text: "var ErrNotFound = errors.New(\"user: not found\")", into: Good as it is, why: "A sentinel, name with Err, origin in the text."}
  - {text: "func NewClient(a string, b int, c bool, d bool, e time.Duration)", into: Comment, why: "Who knows what true, false means? A struct for the options."}
  - {text: "ctx stored in a struct", into: Comment, why: "It belongs to the call. As the first parameter."}
:::

And three more that turn up nearly every time: goroutines without a visible ending, an interface "for later", and a comment that says the same as the code.

## Comments

A comment on something public begins with its **name**, because that's how `go doc` shows it:

```go
// ByID returns the user with the given id.
// It returns ErrNotFound if there is none.
func (s *Store) ByID(ctx context.Context, id string) (User, error)
```

Inside, comment on the **why**, and not the what:

```go
// The partner sends at most 100 per page, whatever the documentation says.
const pageSize = 100
```

## The proverbs

Rob Pike put together some sentences in 2015 that are quoted to this day. Four you'll often hear:

- **Clear is better than clever.** You spend much longer reading code than writing it.
- **The bigger the interface, the weaker the abstraction.** `io.Reader` has one method, and half the world fits it.
- **Make the zero value useful.** `var buf bytes.Buffer`, done.
- **A little copying is better than a little dependency.** Ten lines copied never need updating.

They aren't laws. In a review "that's not idiomatic" is therefore a weak argument on its own. Say what's **better** about the other version: "Then you see straight away that ...".

:::compare
tabs:
  - label: Clever
    text: |
      ```go
      return map[bool]string{true: "open", false: "closed"}[s.open]
      ```
      One line. Everyone who reads it stops short.
  - label: Clear
    text: |
      ```go
      if s.open {
          return "open"
      }
      return "closed"
      ```
      Four lines. Nobody stops short.
:::

## Let the machine say it

What a tool can find shouldn't be said by a person. `gofmt` for the format, `go vet` for the likely mistakes, `staticcheck` or `golangci-lint` for the rest, `go fix` for modernising. In the pipeline, so that reviews are about the matter itself: is the approach right, what happens if it fails, will we still understand this in a year?

:::note
kind: tip
title: The best textbook is already on your computer
text: |
  Ctrl and click on `strings.Cut`, `http.TimeoutHandler` or `errors.Join`. The standard library is readable, without magic, and shows how those who made the language write. Half an hour a week, and your accent disappears.
:::

:::quiz
questions:
  - q: "What's the better name for a method that returns the name of a user?"
    options: ["GetUserName()", "getName()", "Name()", "FetchTheName()"]
    answer: 3
    why: user.Name() reads naturally. Get says nothing, and User is already in front of it.
  - q: "How should an error text look?"
    options: ["Lowercase without a full stop, open config", "With a capital letter and a full stop", "With ERROR: in front", "In capitals"]
    answer: 1
    why: It becomes part of a chain, start server, load config, open config.
  - q: "A package for users has the subfolders models, services and repositories. What do you suggest?"
    options: ["More subfolders", "It's fine", "One file per function", "One package user with everything that belongs to users"]
    answer: 4
    why: Then what's changed together lies together, and names become shorter.
:::

:::video
youtube_id: PAAkCSZUG1c
title: Gopherfest 2015 | Go Proverbs with Rob Pike
channel: The Go Programming Language
minutes: 22
why: "Ask yourself with each proverb which place in your code it's talking about."
:::

:::think
prompt: |
  In your team, someone has written excellent functional-style Go: `Option` types, `Result`, chains of `Then` and `Map`, all with generics. It's correct and well tested. Do you accept it?
answer: |
  The question isn't whether it's good, but **who has to work with it afterwards**. Everyone who joins the team knows `if err != nil`. Nobody knows your colleague's `Result[T]`. All the libraries return `(T, error)`, so it has to be converted at every border. Stack traces and the debugger show a tangle of closures. This is a price that everybody pays from now on, for something that one person enjoys. I'd say so openly, and in terms of the costs, not as a matter of taste: "What does it do for us that the ordinary way can't?" If there's a genuine answer in one place (a complicated data pipeline, say), then there, small and hidden behind an ordinary function. Otherwise no, with appreciation for the work.
:::
