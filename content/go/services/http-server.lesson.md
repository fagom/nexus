---
title: A web server from the standard library
level: intermediate
minutes: 13
summary: With 1.22 the router has learnt methods and path variables, and so you rarely need a framework any more. What you do need are timeouts, middleware and one clear structure.
outcomes:
  - Build an API with net/http alone
  - Write middleware and put it in the right order
  - Set the timeouts that are missing by default
key_points:
  - A handler gets a request and writes an answer. Everything else is built on that.
  - The pattern "GET /teas/{id}" is enough for most APIs.
  - Middleware takes a handler and returns a handler.
  - Neither server nor client has a sensible timeout by default.
references:
  - {kind: article, title: How I write HTTP services in Go after 13 years, url: "https://grafana.com/blog/how-i-write-http-services-in-go-after-13-years/", source: Mat Ryer, why: "The best-known structure for Go services, with the reasoning."}
  - {kind: article, title: Routing Enhancements for Go 1.22, url: "https://go.dev/blog/routing-enhancements", source: The Go blog, minutes: 7, why: "What the patterns can do, and which one wins if several fit."}
  - {kind: docs, title: net/http, url: "https://pkg.go.dev/net/http", source: The Go team, minutes: 106, why: "For looking up. The section on Server with its timeouts is important."}
  - {kind: video, title: "GopherCon 2019: How I Write HTTP Web Services after Eight Years", url: "https://www.youtube.com/watch?v=rWBSMsLG8po", source: Mat Ryer, minutes: 44, why: "The predecessor of the article, as an entertaining talk."}
interview:
  - q: Do you need a framework for an API in Go?
    level: intermediate
    a: Usually not. Since 1.22 net/http can do methods and path variables, and JSON, TLS, HTTP/2 and tests are included. Routers such as chi add groups and middleware and stay compatible with http.Handler. Complete frameworks with a context type of their own tie you down more, and I'd want a reason for that.
  - q: Which timeouts do you set on a Go server, and why?
    level: advanced
    a: ReadHeaderTimeout in any case, because otherwise somebody can keep connections open by sending headers byte by byte. ReadTimeout and WriteTimeout for ordinary APIs, but not for streaming, and IdleTimeout for unused connections. For the handler's work I use a context with a deadline. And an http.Client of its own with a Timeout for calls to the outside.
---
In some countries you need a kit for a shelf with instructions of forty pages. In others there are boards and screws. With Go you get good boards and good screws, and after an hour the shelf's standing, and you know every screw in it.

## Everything's a handler

```go
type Handler interface {
	ServeHTTP(http.ResponseWriter, *http.Request)
}
```

That's the entire foundation. A small service:

```go
type Server struct {
	store Store
	log   *slog.Logger
}

func (s *Server) Routes() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /teas/{id}", s.getTea)
	mux.HandleFunc("POST /teas", s.createTea)
	return s.logging(mux)
}

func (s *Server) getTea(w http.ResponseWriter, r *http.Request) {
	tea, err := s.store.Tea(r.Context(), r.PathValue("id"))
	if err != nil {
		s.fail(w, r, err)
		return                    // don't forget!
	}
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(tea)
}
```

Dependencies are in the struct, and not in global variables. So in a test, you create a server with a `memStore`, and you're done.

I tried the routes. `GET /teas/1` gives 200, `/teas/9` 404, and `DELETE /teas/1` gives **405 Method Not Allowed**, without your having written anything for it.

If several patterns fit, the **more precise** one wins, regardless of the order: `/teas/new` before `/teas/{id}`. If two contradict each other, the program stops right at the start, and not at some point in production.

:::note
kind: warning
title: The missing return
text: |
  `http.Error(...)` only writes. It doesn't end the function. Without `return` it carries on, writes a second answer behind the first, and in the log there's "superfluous response.WriteHeader call". By far the most common mistake in handlers. In addition: headers have to be set **before** the first `Write`.
:::

## Middleware

A function that puts a layer round a handler:

```go
func (s *Server) logging(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		next.ServeHTTP(w, r)
		s.log.Info("request", "method", r.Method, "path", r.URL.Path,
			"ms", time.Since(start).Milliseconds())
	})
}
```

:::slides
title: Like an onion
nodes:
  c: client 0,1.4 Request
  l: doc 3.6,1.4 Logging
  r: guardrail 7.2,1.4 Recover
  a: lock 10.8,1.4 Login
  h: service 14.4,1.4 Handler
frames:
  - title: From the outside in
    text: "logging(recover(auth(handler))). The outermost one sees the request first."
    links: ["c ~> l", "l ~> r", "r ~> a", "a ~> h"]
  - title: And out again
    text: "After next.ServeHTTP comes what happens afterwards. That's why logging knows the duration of everything inside."
    links: ["h ~> a", "a ~> r", "r ~> l", "l ~> c"]
  - title: One says no
    text: "Not logged in: the middleware writes 401 and **doesn't** call next. The handler never finds out."
    links: ["c -> l", "l -> r", "r -> a", "a ..> c: 401"]
    hot: [a]
:::

The order matters. Logging belongs outside, so that it sees refused requests too.

## Reading what others send

```go
func (s *Server) createTea(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 1<<20)     // at most 1 MB

	var in struct {
		Name  string `json:"name"`
		Price int    `json:"price"`
	}
	dec := json.NewDecoder(r.Body)
	dec.DisallowUnknownFields()
	if err := dec.Decode(&in); err != nil {
		http.Error(w, "invalid JSON", http.StatusBadRequest)
		return
	}
	if in.Name == "" || in.Price < 0 {
		http.Error(w, "name is required, price must not be negative", http.StatusUnprocessableEntity)
		return
	}
	...
}
```

A type of its **own** for the input. If you decode straight into your database type, sooner or later somebody will send `"is_admin": true`.

## The missing timeouts

```go
srv := &http.Server{
	Addr:              ":8080",
	Handler:           s.Routes(),
	ReadHeaderTimeout: 5 * time.Second,
	ReadTimeout:       15 * time.Second,
	WriteTimeout:      30 * time.Second,
	IdleTimeout:       2 * time.Minute,
}
```

`http.ListenAndServe(":8080", h)` has **none** of them. Fine for a trial, not for the Internet: anyone can open a thousand connections and send one byte per minute.

It's worse in the other direction. `http.Get(url)` uses a client that waits **for ever**. If the partner hangs, your goroutines do too, one after the other. So: **one** client with a `Timeout`, created once and used everywhere, as it holds the open connections.

```go
var client = &http.Client{Timeout: 5 * time.Second}
```

And read the answer to the end before `resp.Body.Close()`, or else the connection can't be reused.

:::compare
tabs:
  - label: net/http
    text: |
      Nothing to learn beyond the language, nothing to update. Enough for most APIs.
  - label: chi
    text: |
      Route groups, ready-made middleware. Everything stays `http.Handler`, so you can get out again at any time.
  - label: Gin, Echo, Fiber
    text: |
      More convenience, such as checking inputs. Handlers of their own kind, so your code's tied to it. Fiber isn't even based on `net/http`.
  - label: From a schema
    text: |
      Write the OpenAPI or Protobuf file, and generate the Go code (oapi-codegen, ConnectRPC). Good if several languages have to agree.
:::

:::quiz
questions:
  - q: "A handler calls http.Error and carries on without return. What happens?"
    options: ["The function ends by itself", "Both answers get mixed up", "The server crashes", "The request is repeated"]
    answer: 2
    why: http.Error only writes into the answer. You have to end the function yourself.
  - q: "Why shouldn't you use http.Get in a service?"
    options: ["It can't do HTTPS", "It's slow", "It has no timeout", "It's outdated"]
    answer: 3
    why: The default client waits without limit. Create one of your own with a Timeout.
  - q: "In logging(auth(handler)), auth refuses the request. Does the log see it?"
    options: ["Yes, logging is further out", "No, auth stops everything", "Only with recover", "Only with status 200"]
    answer: 1
    why: auth returns to logging, which then writes its line.
:::

:::read
title: How I write HTTP services in Go after 13 years
url: https://grafana.com/blog/how-i-write-http-services-in-go-after-13-years/
source: Mat Ryer
why: "You needn't adopt everything. But after reading it, you'll have an opinion on each part."
:::

:::think
prompt: |
  You're streaming the answers of a language model, sometimes for two minutes, and the connection breaks off after exactly 30 seconds. Raising `WriteTimeout` for the whole server is out of the question. What do you do?
answer: |
  `WriteTimeout` counts from the end of the request header to the end of the answer. For streams it's therefore unsuitable, and for all the other routes it's right. With `http.NewResponseController(w)` you can change it for **this one** answer: `rc.SetWriteDeadline(time.Now().Add(10 * time.Second))` before each piece. So it no longer says "at most 30 seconds in total", but "at most 10 seconds without progress", which is what you really mean. With `rc.Flush()` you send each piece straight away. And watch `r.Context()`: if the user closes the page, you should also cancel the call to the model, otherwise you're paying for words that nobody reads.
:::
