---
title: Packages and modules
level: intermediate
minutes: 11
summary: How Go code is divided up, how it finds other people's, and why a small project doesn't need a folder called pkg.
outcomes:
  - Lay out a project that can grow
  - Update dependencies deliberately
  - Name packages after what they offer
key_points:
  - A folder is a package. A module is a project with a go.mod.
  - internal is off limits to outsiders, and the compiler sees to it.
  - Go takes the lowest version that satisfies everyone, not the newest.
  - No circles. If two packages need each other, something's cut wrongly.
references:
  - {kind: docs, title: Organizing a Go module, url: "https://go.dev/doc/modules/layout", source: The Go team, minutes: 5, why: "The official recommendation, from one file to a server project."}
  - {kind: docs, title: Managing dependencies, url: "https://go.dev/doc/modules/managing-dependencies", source: The Go team, minutes: 16, why: "Every command you need for it."}
  - {kind: article, title: Organizing Go code, url: "https://go.dev/blog/organizing-go-code", source: The Go blog, minutes: 5, why: "Short and old, and still correct on naming."}
  - {kind: video, title: Go modules and packages — which one to use and when, url: "https://www.youtube.com/watch?v=EdV1rx5613g", source: Victor on Software, minutes: 14, why: "The difference, shown with a project."}
interview:
  - q: How does Go choose versions if two dependencies need the same library?
    level: intermediate
    a: Each states a minimum version, and Go takes the highest of these minimums, not the newest that exists. That's called minimal version selection. The result is the same without a separate lock file, and it only changes when somebody changes a go.mod. go.sum holds checksums and proves that nobody has swapped the contents.
  - q: How do you resolve a circular import?
    level: intermediate
    a: The compiler forbids it, so I have to cut differently. Often both need the same type, and that belongs in a third package below them. Or one only needs a method of the other, and then a small interface at the user's end is enough. Sometimes the two simply belong together in one package.
---
A kitchen with drawers. "Cutlery", "Spices", "Baking". You find everything straight away. Then there's that one drawer called "Miscellaneous". Batteries, string, three keys, a menu from 2019.

In code this drawer is called `utils`.

## Module, package, file

- **Module**: the entire project. It has a `go.mod`, with a name and dependencies.
- **Package**: a **folder**. All the files in it see everything of each other.
- **File**: only for people. For the compiler it makes no difference how you divide them up.

```text
module github.com/anna/teashop

go 1.26

require github.com/jackc/pgx/v5 v5.7.2
```

## How it grows

:::compare
tabs:
  - label: Beginning
    text: |
      ```text
      teashop/
        go.mod
        main.go
        tea.go
        tea_test.go
      ```
      Everything in `main`. For a tool of 500 lines that's **perfectly right**. Don't create folders for things that don't exist yet.
  - label: A service
    text: |
      ```text
      teashop/
        go.mod
        cmd/
          server/main.go
          import/main.go
        internal/
          order/
          tea/
          postgres/
      ```
      Two programs, shared code beneath. `main.go` is short: read the configuration, put the parts together, start.
  - label: A library
    text: |
      ```text
      teacode/
        go.mod
        teacode.go      ← visible to everyone
        internal/table/ ← only for you
      ```
      The public part lies at the top. People write `import "github.com/anna/teacode"`.
:::

**`internal`** is more than a name. The compiler forbids everybody outside the parent folder to import from it. So you can rebuild it at any time without breaking anyone. For services, nearly everything belongs in there.

You'll often see `pkg/`, `src/`, `models/`, `controllers/` in projects. That comes from other languages or from a popular template that has nothing to do with the Go team. You don't need it.

## Good names

A package is always spoken **together with** what's in it: `http.Get`, `strings.Split`. So the name belongs to the sentence.

:::sort
prompt: Good or bad?
buckets: [Good, Bad]
items:
  - {text: "order.New", into: Good, why: "Reads like a sentence."}
  - {text: "order.NewOrder", into: Bad, why: "Order twice."}
  - {text: "utils.FormatPrice", into: Bad, why: "utils says nothing. price.Format, or simply next to the type."}
  - {text: "postgres.Store", into: Good, why: "You know what it is and where from."}
  - {text: "models.User, controllers.User, services.User", into: Bad, why: "Sorted by layer. One change goes through three folders. Better a package user."}
:::

Divide by **topic**, not by kind. Short, lowercase, no underscores.

## No circles

Go forbids packages importing each other in a circle. In the beginning that's annoying, and later it's a blessing, because it keeps the project loosely connected and builds fast.

:::slides
title: Breaking up a circle
nodes:
  o: service 0,0 order
  u: service 8,0 user
  t: doc 4,2.8 money
frames:
  - title: Stuck
    text: "order needs user.User. user wants to show the last orders, and needs order.Order. The compiler: \"import cycle not allowed\"."
    links: ["o -> u", "u -> o"]
    hot: [o, u]
  - title: Shared things move down
    text: "If both only need the same type, an amount of money for instance, it goes into a third package that knows neither of them."
    links: ["o ~> t", "u ~> t"]
    hot: [t]
  - title: Or ask for less
    text: "order only needs an email address? Then it doesn't take a User, but a small interface or simply a string. The arrow disappears."
    links: ["u -> o"]
    hot: [o]
:::

## Other people's code

```bash
go get github.com/jackc/pgx/v5         # add it, or update it
go mod tidy                            # clear up: what's needed, what isn't?
go list -m -u all                      # what's new?
govulncheck ./...                      # known security holes that you really call
```

`go mod tidy` belongs in your pipeline too: if it changes something there, somebody forgot to run it. Commit both `go.mod` and `go.sum`. The second one contains checksums.

Go does something unusual when choosing versions. If you need `v1.2`, and one of your libraries needs `v1.4`, then you get `v1.4`, even if `v1.9` exists. **The lowest that satisfies everyone.** So a build doesn't change overnight because somebody published something.

For a new major version, the **name** changes: `pgx/v5`. So v4 and v5 can exist side by side in one program, and moving is possible step by step.

:::note
kind: tip
title: A little copying is better than a little dependency
text: |
  That's one of the Go proverbs. For a function of ten lines, don't bring in a package with forty others behind it. Go's standard library is large: HTTP, JSON, encryption, templates, tests and logging are all in there.
:::

:::quiz
questions:
  - q: "Who may import from teashop/internal/order?"
    options: ["Everyone", "Only main", "Only code within teashop", "No one"]
    answer: 3
    why: The parent folder of internal is the border.
  - q: "You require lib v1.2, and another library requires lib v1.5. The newest is v1.9. What do you get?"
    options: ["v1.5", "v1.2", "v1.9", "An error"]
    answer: 1
    why: The highest of the required minimums. No newer than necessary.
  - q: "What's a good layout for a new tool with 300 lines?"
    options: ["cmd, internal, pkg, api and docs", "One folder per type", "models, views, controllers", "main.go and perhaps one more file next to it"]
    answer: 4
    why: The structure should follow the code, and not come before it.
:::

:::read
title: Organizing a Go module
url: https://go.dev/doc/modules/layout
source: The Go team
minutes: 5
why: "If somebody in your team wants to introduce the \"standard layout\" from GitHub, show them this."
:::

:::think
prompt: |
  In a service there's a package `common` that everything imports. It has 4,000 lines, and every change to it rebuilds and retests everything. How would you go about it?
answer: |
  Not all at once. First look at **who uses what**: often it falls into five or six topics. (`go list -deps` and a search are enough.) Then one topic at a time: move the money functions to `money`, time things to `clock`, and so on. Things that only **one** package uses move into that package, and usually that's a surprisingly large part. For the transition you can leave an alias (`type Money = money.Money`, or a function with `//go:fix inline`, which lets `go fix` rewrite the callers). In the end `common` is either empty or so small that it deserves a genuine name. And the rule for afterwards: whoever wants to create a `common` has to say what's in it, and that's the name then.
:::
