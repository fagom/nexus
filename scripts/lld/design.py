"""Object-design exercises: one class, judged on a sequence of calls."""
from problems_lib import P


def cls(name, ctor, *methods):
    ps = lambda xs: [{"name": n, "type": t} for n, t in xs]  # noqa: E731
    return {"class": name, "constructor": ps(ctor), "methods": [{"name": m, "params": ps(a), "returns": r} for m, a, r in methods]}


def t(calls, expected=None):
    """calls: [(op, args…), …] → the judge's (ops, args) pair."""
    pair = ([c[0] for c in calls], [list(c[1:]) for c in calls])
    return (pair,) if expected is None else (pair, expected)


S, I, B = "string", "int", "bool"

P("parking-lot", "Parking Lot", "medium", ["low-level-design", "design"], """
A lot has `small` and `large` spots. A `"car"` uses a small spot, or a large one if no small spot is free.
A `"truck"` needs a large spot.

- `park(plate, kind)` returns `true` if the vehicle got a spot. A plate that is already parked returns `false`.
- `leave(plate)` frees its spot and returns `true`, or `false` if it is not there.
- `free(size)` returns the number of free `"small"` or `"large"` spots.
""", cls("ParkingLot", [("small", I), ("large", I)], ("park", [("plate", S), ("kind", S)], B), ("leave", [("plate", S)], B), ("free", [("size", S)], I)),
  [t([("ParkingLot", 1, 1), ("park", "a", "car"), ("park", "b", "car"), ("park", "c", "truck"), ("free", "large"), ("leave", "b"), ("park", "c", "truck")], [None, True, True, False, 0, True, True]),
   t([("ParkingLot", 1, 0), ("park", "a", "car"), ("park", "a", "car"), ("leave", "z")], [None, True, False, False])],
  [t([("ParkingLot", 2, 2), ("park", "a", "truck"), ("park", "b", "car"), ("park", "c", "car"), ("park", "d", "car"), ("park", "e", "car"), ("leave", "a"), ("free", "large"), ("free", "small")])],
  """
  class ParkingLot:
      def __init__(self, small: int, large: int):
          self.spots = {"small": small, "large": large}
          self.where = {}

      def park(self, plate: str, kind: str) -> bool:
          if plate in self.where:
              return False
          for size in (["small", "large"] if kind == "car" else ["large"]):
              if self.spots[size]:
                  self.spots[size] -= 1
                  self.where[plate] = size
                  return True
          return False

      def leave(self, plate: str) -> bool:
          size = self.where.pop(plate, None)
          if size is None:
              return False
          self.spots[size] += 1
          return True

      def free(self, size: str) -> int:
          return self.spots[size]
  """,
  """
  type ParkingLot struct {
  	spots map[string]int
  	where map[string]string
  }

  func Constructor(small int, large int) ParkingLot {
  	return ParkingLot{map[string]int{"small": small, "large": large}, map[string]string{}}
  }

  func (p *ParkingLot) Park(plate string, kind string) bool {
  	if _, ok := p.where[plate]; ok {
  		return false
  	}
  	sizes := []string{"large"}
  	if kind == "car" {
  		sizes = []string{"small", "large"}
  	}
  	for _, s := range sizes {
  		if p.spots[s] > 0 {
  			p.spots[s]--
  			p.where[plate] = s
  			return true
  		}
  	}
  	return false
  }

  func (p *ParkingLot) Leave(plate string) bool {
  	s, ok := p.where[plate]
  	if ok {
  		delete(p.where, plate)
  		p.spots[s]++
  	}
  	return ok
  }

  func (p *ParkingLot) Free(size string) int { return p.spots[size] }
  """,
  """
  class ParkingLot {
      private final Map<String, Integer> spots = new HashMap<>();
      private final Map<String, String> where = new HashMap<>();

      public ParkingLot(int small, int large) {
          spots.put("small", small);
          spots.put("large", large);
      }

      public boolean park(String plate, String kind) {
          if (where.containsKey(plate)) return false;
          for (String s : kind.equals("car") ? new String[] {"small", "large"} : new String[] {"large"}) {
              if (spots.get(s) > 0) {
                  spots.merge(s, -1, Integer::sum);
                  where.put(plate, s);
                  return true;
              }
          }
          return false;
      }

      public boolean leave(String plate) {
          String s = where.remove(plate);
          if (s == null) return false;
          spots.merge(s, 1, Integer::sum);
          return true;
      }

      public int free(String size) {
          return spots.get(size);
      }
  }
  """,
  ["What must you remember about a parked vehicle to free it correctly?", "Keep a map from plate to the size of spot it took."],
  "Counts per size plus a map from plate to the size used. The vehicle-to-spot preference is a short ordered list, which is the seam to extend for motorcycles or electric chargers (a strategy, if it grows). In an interview, name the classes first (lot, level, spot, vehicle, ticket), then say which ones this scope really needs.",
  "O(1) per call")

P("vending-machine", "Vending Machine", "medium", ["low-level-design", "design", "state-machine"], """
- `stock(item, price, count)` adds `count` of an item and sets its price.
- `insert(amount)` adds money and returns the current balance.
- `buy(item)` returns the change and sells one, resetting the balance to 0. It returns `-1` if the item is unknown or
  sold out, and `-2` if the balance is too low. On failure the balance stays.
- `refund()` returns the balance and resets it.
""", cls("VendingMachine", [], ("stock", [("item", S), ("price", I), ("count", I)], "void"), ("insert", [("amount", I)], I), ("buy", [("item", S)], I), ("refund", [], I)),
  [t([("VendingMachine",), ("stock", "cola", 25, 1), ("insert", 10), ("buy", "cola"), ("insert", 20), ("buy", "cola"), ("buy", "cola")], [None, None, 10, -2, 30, 5, -1]),
   t([("VendingMachine",), ("insert", 50), ("buy", "gum"), ("refund",), ("refund",)], [None, 50, -1, 50, 0])],
  [t([("VendingMachine",), ("stock", "tea", 15, 2), ("insert", 15), ("buy", "tea"), ("stock", "tea", 20, 1), ("insert", 40), ("buy", "tea"), ("insert", 40), ("buy", "tea"), ("insert", 1), ("buy", "tea"), ("refund",)])],
  """
  class VendingMachine:
      def __init__(self):
          self.price, self.count, self.balance = {}, {}, 0

      def stock(self, item: str, price: int, count: int) -> None:
          self.price[item] = price
          self.count[item] = self.count.get(item, 0) + count

      def insert(self, amount: int) -> int:
          self.balance += amount
          return self.balance

      def buy(self, item: str) -> int:
          if self.count.get(item, 0) == 0:
              return -1
          if self.balance < self.price[item]:
              return -2
          self.count[item] -= 1
          change, self.balance = self.balance - self.price[item], 0
          return change

      def refund(self) -> int:
          amount, self.balance = self.balance, 0
          return amount
  """,
  """
  type VendingMachine struct {
  	price, count map[string]int
  	balance      int
  }

  func Constructor() VendingMachine {
  	return VendingMachine{price: map[string]int{}, count: map[string]int{}}
  }

  func (v *VendingMachine) Stock(item string, price int, count int) {
  	v.price[item] = price
  	v.count[item] += count
  }

  func (v *VendingMachine) Insert(amount int) int {
  	v.balance += amount
  	return v.balance
  }

  func (v *VendingMachine) Buy(item string) int {
  	if v.count[item] == 0 {
  		return -1
  	}
  	if v.balance < v.price[item] {
  		return -2
  	}
  	v.count[item]--
  	change := v.balance - v.price[item]
  	v.balance = 0
  	return change
  }

  func (v *VendingMachine) Refund() int {
  	a := v.balance
  	v.balance = 0
  	return a
  }
  """,
  """
  class VendingMachine {
      private final Map<String, Integer> price = new HashMap<>();
      private final Map<String, Integer> count = new HashMap<>();
      private int balance;

      public VendingMachine() {
      }

      public void stock(String item, int p, int c) {
          price.put(item, p);
          count.merge(item, c, Integer::sum);
      }

      public int insert(int amount) {
          return balance += amount;
      }

      public int buy(String item) {
          if (count.getOrDefault(item, 0) == 0) return -1;
          if (balance < price.get(item)) return -2;
          count.merge(item, -1, Integer::sum);
          int change = balance - price.get(item);
          balance = 0;
          return change;
      }

      public int refund() {
          int a = balance;
          balance = 0;
          return a;
      }
  }
  """,
  ["Check every failure before changing anything.", "Which state survives a failed purchase?"],
  "Validate, then mutate, so a failed purchase changes nothing. A state pattern (idle, has money, dispensing) earns its keep once dispensing takes time or hardware can fail; say that rather than building it up front.",
  "O(1) per call")

P("expense-splitter", "Expense Splitter", "medium", ["low-level-design", "design", "hashing"], """
Track shared expenses (a small Splitwise).

- `add(payer, amount, people)` splits `amount` equally among `people` (the payer may be one of them). If it does not
  divide evenly, the first `amount % len(people)` people in the list owe one unit more.
- `balance(person)` is what others owe them minus what they owe (positive means they are owed).
- `settle(a, b, amount)` records that `a` paid `b`.
""", cls("Splitter", [], ("add", [("payer", S), ("amount", I), ("people", "string[]")], "void"), ("balance", [("person", S)], I), ("settle", [("a", S), ("b", S), ("amount", I)], "void")),
  [t([("Splitter",), ("add", "ann", 90, ["ann", "bob", "cat"]), ("balance", "ann"), ("balance", "bob"), ("settle", "bob", "ann", 30), ("balance", "bob"), ("balance", "ann")], [None, None, 60, -30, None, 0, 30]),
   t([("Splitter",), ("add", "ann", 10, ["bob", "cat", "dan"]), ("balance", "bob"), ("balance", "cat"), ("balance", "ann")], [None, None, -4, -3, 10])],
  [t([("Splitter",), ("add", "a", 7, ["a", "b"]), ("add", "b", 100, ["a", "b", "c"]), ("balance", "a"), ("balance", "b"), ("balance", "c"), ("balance", "z")])],
  """
  class Splitter:
      def __init__(self):
          self.net = {}

      def add(self, payer: str, amount: int, people: List[str]) -> None:
          share, extra = divmod(amount, len(people))
          self.net[payer] = self.net.get(payer, 0) + amount
          for i, person in enumerate(people):
              self.net[person] = self.net.get(person, 0) - share - (1 if i < extra else 0)

      def balance(self, person: str) -> int:
          return self.net.get(person, 0)

      def settle(self, a: str, b: str, amount: int) -> None:
          self.net[a] = self.net.get(a, 0) + amount
          self.net[b] = self.net.get(b, 0) - amount
  """,
  """
  type Splitter struct{ net map[string]int }

  func Constructor() Splitter { return Splitter{map[string]int{}} }

  func (s *Splitter) Add(payer string, amount int, people []string) {
  	share, extra := amount/len(people), amount%len(people)
  	s.net[payer] += amount
  	for i, p := range people {
  		owe := share
  		if i < extra {
  			owe++
  		}
  		s.net[p] -= owe
  	}
  }

  func (s *Splitter) Balance(person string) int { return s.net[person] }

  func (s *Splitter) Settle(a string, b string, amount int) {
  	s.net[a] += amount
  	s.net[b] -= amount
  }
  """,
  """
  class Splitter {
      private final Map<String, Integer> net = new HashMap<>();

      public Splitter() {
      }

      public void add(String payer, int amount, String[] people) {
          int share = amount / people.length, extra = amount % people.length;
          net.merge(payer, amount, Integer::sum);
          for (int i = 0; i < people.length; i++) net.merge(people[i], -(share + (i < extra ? 1 : 0)), Integer::sum);
      }

      public int balance(String person) {
          return net.getOrDefault(person, 0);
      }

      public void settle(String a, String b, int amount) {
          net.merge(a, amount, Integer::sum);
          net.merge(b, -amount, Integer::sum);
      }
  }
  """,
  ["Do you need to store who owes whom, or only each person's net?", "Money is integers; decide who takes the remainder."],
  "One net number per person is enough for balances; the sum is always zero, which is a great invariant to test. Keep the expense list as well in a real system for history and edits, and use integer minor units, never floating point.",
  "O(people) per expense")

P("token-bucket", "Token Bucket Rate Limiter", "medium", ["low-level-design", "design", "rate-limiting"], """
Each key has a bucket holding up to `capacity` tokens, refilled at `rate` tokens per second. New keys start full.

- `allow(key, now)` takes one token and returns `true`, or returns `false` if the bucket is empty. `now` is in whole
  seconds and never goes backwards.
""", cls("RateLimiter", [("capacity", I), ("rate", I)], ("allow", [("key", S), ("now", I)], B)),
  [t([("RateLimiter", 2, 1), ("allow", "a", 0), ("allow", "a", 0), ("allow", "a", 0), ("allow", "a", 1), ("allow", "a", 1), ("allow", "b", 1)], [None, True, True, False, True, False, True]),
   t([("RateLimiter", 1, 5), ("allow", "x", 10), ("allow", "x", 10), ("allow", "x", 100), ("allow", "x", 100)], [None, True, False, True, False])],
  [t([("RateLimiter", 3, 2), ("allow", "a", 5), ("allow", "a", 5), ("allow", "a", 5), ("allow", "a", 5), ("allow", "a", 6), ("allow", "a", 6), ("allow", "a", 6), ("allow", "a", 60), ("allow", "a", 60), ("allow", "a", 60), ("allow", "a", 60)])],
  """
  class RateLimiter:
      def __init__(self, capacity: int, rate: int):
          self.capacity, self.rate, self.buckets = capacity, rate, {}

      def allow(self, key: str, now: int) -> bool:
          tokens, last = self.buckets.get(key, (self.capacity, now))
          tokens = min(self.capacity, tokens + (now - last) * self.rate)
          ok = tokens >= 1
          self.buckets[key] = (tokens - ok, now)
          return ok
  """,
  """
  type bucket struct{ tokens, last int }

  type RateLimiter struct {
  	capacity, rate int
  	buckets        map[string]*bucket
  }

  func Constructor(capacity int, rate int) RateLimiter {
  	return RateLimiter{capacity, rate, map[string]*bucket{}}
  }

  func (r *RateLimiter) Allow(key string, now int) bool {
  	b, ok := r.buckets[key]
  	if !ok {
  		b = &bucket{r.capacity, now}
  		r.buckets[key] = b
  	}
  	b.tokens = min(r.capacity, b.tokens+(now-b.last)*r.rate)
  	b.last = now
  	if b.tokens < 1 {
  		return false
  	}
  	b.tokens--
  	return true
  }
  """,
  """
  class RateLimiter {
      private final int capacity, rate;
      private final Map<String, long[]> buckets = new HashMap<>();

      public RateLimiter(int capacity, int rate) {
          this.capacity = capacity;
          this.rate = rate;
      }

      public boolean allow(String key, int now) {
          long[] b = buckets.computeIfAbsent(key, k -> new long[] {capacity, now});
          b[0] = Math.min(capacity, b[0] + (now - b[1]) * rate);
          b[1] = now;
          if (b[0] < 1) return false;
          b[0]--;
          return true;
      }
  }
  """,
  ["Refill lazily when a request arrives; no timer is needed.", "Store tokens and the time you last refilled."],
  "Lazy refill makes each call O(1) with two numbers per key. Follow-ups: fractional rates (keep time in finer units), eviction of idle keys, and atomicity across servers (a script in Redis).",
  "O(1) per call, O(keys) space")

P("in-memory-file-system", "In-memory File System", "medium", ["low-level-design", "design", "tries"], """
Paths are absolute, like `/a/b`.

- `mkdir(path)` creates the directory and any missing parents.
- `write(path, content)` appends to a file, creating it and missing parents.
- `read(path)` returns the file's content.
- `ls(path)` returns the sorted names inside a directory, or just the file's name if `path` is a file.
""", cls("FileSystem", [], ("mkdir", [("path", S)], "void"), ("write", [("path", S), ("content", S)], "void"), ("read", [("path", S)], S), ("ls", [("path", S)], "string[]")),
  [t([("FileSystem",), ("ls", "/"), ("mkdir", "/a/b"), ("write", "/a/b/f", "hi"), ("ls", "/a/b"), ("read", "/a/b/f"), ("ls", "/a/b/f")], [None, [], None, None, ["f"], "hi", ["f"]]),
   t([("FileSystem",), ("write", "/x", "1"), ("write", "/x", "2"), ("mkdir", "/b"), ("ls", "/"), ("read", "/x")], [None, None, None, None, ["b", "x"], "12"])],
  [t([("FileSystem",), ("mkdir", "/z/y/x"), ("write", "/z/a", "q"), ("mkdir", "/z/y"), ("ls", "/z"), ("ls", "/z/y"), ("write", "/z/y/x/n", "abc"), ("ls", "/z/y/x"), ("read", "/z/y/x/n")])],
  """
  class FileSystem:
      def __init__(self):
          self.root = {}

      def _walk(self, parts):
          node = self.root
          for p in parts:
              node = node.setdefault(p, {})
          return node

      def mkdir(self, path: str) -> None:
          self._walk(p for p in path.split("/") if p)

      def write(self, path: str, content: str) -> None:
          *parents, name = [p for p in path.split("/") if p]
          folder = self._walk(parents)
          folder[name] = folder.get(name, "") + content

      def read(self, path: str) -> str:
          *parents, name = [p for p in path.split("/") if p]
          return self._walk(parents)[name]

      def ls(self, path: str) -> List[str]:
          parts = [p for p in path.split("/") if p]
          node = self.root
          for p in parts:
              node = node[p]
          return [parts[-1]] if isinstance(node, str) else sorted(node)
  """,
  """
  import (
  	"sort"
  	"strings"
  )

  type node struct {
  	dir     map[string]*node
  	content string
  }

  type FileSystem struct{ root *node }

  func Constructor() FileSystem { return FileSystem{&node{dir: map[string]*node{}}} }

  func parts(path string) []string {
  	out := []string{}
  	for _, p := range strings.Split(path, "/") {
  		if p != "" {
  			out = append(out, p)
  		}
  	}
  	return out
  }

  func (f *FileSystem) walk(ps []string) *node {
  	n := f.root
  	for _, p := range ps {
  		if n.dir[p] == nil {
  			n.dir[p] = &node{dir: map[string]*node{}}
  		}
  		n = n.dir[p]
  	}
  	return n
  }

  func (f *FileSystem) Mkdir(path string) { f.walk(parts(path)) }

  func (f *FileSystem) Write(path string, content string) {
  	ps := parts(path)
  	folder := f.walk(ps[:len(ps)-1])
  	name := ps[len(ps)-1]
  	if folder.dir[name] == nil {
  		folder.dir[name] = &node{}
  	}
  	folder.dir[name].content += content
  }

  func (f *FileSystem) Read(path string) string { return f.walk(parts(path)).content }

  func (f *FileSystem) Ls(path string) []string {
  	ps := parts(path)
  	n := f.walk(ps)
  	if n.dir == nil {
  		return []string{ps[len(ps)-1]}
  	}
  	names := []string{}
  	for k := range n.dir {
  		names = append(names, k)
  	}
  	sort.Strings(names)
  	return names
  }
  """,
  """
  class FileSystem {
      private static final class Node {
          final boolean file;
          final TreeMap<String, Node> dir = new TreeMap<>();
          final StringBuilder content = new StringBuilder();
          Node(boolean file) { this.file = file; }
      }

      private final Node root = new Node(false);

      public FileSystem() {
      }

      private static List<String> parts(String path) {
          return Arrays.stream(path.split("/")).filter(s -> !s.isEmpty()).collect(Collectors.toList());
      }

      private Node walk(List<String> ps) {
          Node n = root;
          for (String p : ps) n = n.dir.computeIfAbsent(p, k -> new Node(false));
          return n;
      }

      public void mkdir(String path) {
          walk(parts(path));
      }

      public void write(String path, String content) {
          List<String> ps = parts(path);
          Node folder = walk(ps.subList(0, ps.size() - 1));
          folder.dir.computeIfAbsent(ps.get(ps.size() - 1), k -> new Node(true)).content.append(content);
      }

      public String read(String path) {
          return walk(parts(path)).content.toString();
      }

      public String[] ls(String path) {
          List<String> ps = parts(path);
          Node n = walk(ps);
          if (n.file) return new String[] {ps.get(ps.size() - 1)};
          return n.dir.keySet().toArray(new String[0]);
      }
  }
  """,
  ["A directory is a map from name to node.", "Files and directories are two kinds of node: the composite pattern."],
  "A trie of path segments. Composite is the pattern to name: files and directories share a node interface. Follow-ups: permissions, moving a subtree (O(1) if you move the node), and concurrent writers (lock per directory, in a fixed order).",
  "O(path length) per call; ls adds sorting")

P("browser-history", "Browser History", "easy", ["low-level-design", "design", "stack"], """
- `BrowserHistory(home)` starts on `home`.
- `visit(url)` goes to `url` and discards any forward history.
- `back(steps)` and `forward(steps)` move as far as possible and return the current page.
""", cls("BrowserHistory", [("home", S)], ("visit", [("url", S)], "void"), ("back", [("steps", I)], S), ("forward", [("steps", I)], S)),
  [t([("BrowserHistory", "a"), ("visit", "b"), ("visit", "c"), ("back", 1), ("back", 5), ("forward", 1), ("visit", "d"), ("forward", 3)], [None, None, None, "b", "a", "b", None, "d"]),
   t([("BrowserHistory", "h"), ("back", 1), ("forward", 1)], [None, "h", "h"])],
  [t([("BrowserHistory", "p"), ("visit", "q"), ("visit", "r"), ("visit", "s"), ("back", 2), ("visit", "t"), ("back", 1), ("forward", 9), ("back", 9)])],
  """
  class BrowserHistory:
      def __init__(self, home: str):
          self.pages, self.i = [home], 0

      def visit(self, url: str) -> None:
          del self.pages[self.i + 1:]
          self.pages.append(url)
          self.i += 1

      def back(self, steps: int) -> str:
          self.i = max(0, self.i - steps)
          return self.pages[self.i]

      def forward(self, steps: int) -> str:
          self.i = min(len(self.pages) - 1, self.i + steps)
          return self.pages[self.i]
  """,
  """
  type BrowserHistory struct {
  	pages []string
  	i     int
  }

  func Constructor(home string) BrowserHistory { return BrowserHistory{[]string{home}, 0} }

  func (b *BrowserHistory) Visit(url string) {
  	b.pages = append(b.pages[:b.i+1], url)
  	b.i++
  }

  func (b *BrowserHistory) Back(steps int) string {
  	b.i = max(0, b.i-steps)
  	return b.pages[b.i]
  }

  func (b *BrowserHistory) Forward(steps int) string {
  	b.i = min(len(b.pages)-1, b.i+steps)
  	return b.pages[b.i]
  }
  """,
  """
  class BrowserHistory {
      private final List<String> pages = new ArrayList<>();
      private int i;

      public BrowserHistory(String home) {
          pages.add(home);
      }

      public void visit(String url) {
          while (pages.size() > i + 1) pages.remove(pages.size() - 1);
          pages.add(url);
          i++;
      }

      public String back(int steps) {
          i = Math.max(0, i - steps);
          return pages.get(i);
      }

      public String forward(int steps) {
          i = Math.min(pages.size() - 1, i + steps);
          return pages.get(i);
      }
  }
  """,
  ["An array and a cursor beat two stacks."],
  "A list with a cursor. Visiting truncates everything after it. Two stacks also work but make multi-step moves O(steps).",
  "O(1) back and forward")

P("undo-redo-editor", "Text Editor with Undo and Redo", "medium", ["low-level-design", "design", "command-pattern"], """
- `type(text)` appends text.
- `erase(n)` removes the last `n` characters (or all of them).
- `undo()` reverses the latest edit; `redo()` re-applies the latest undone one. A new edit clears the redo history.
  Both do nothing when there is nothing to do.
- `text()` returns the current content.
""", cls("Editor", [], ("type", [("text", S)], "void"), ("erase", [("n", I)], "void"), ("undo", [], "void"), ("redo", [], "void"), ("text", [], S)),
  [t([("Editor",), ("type", "hello"), ("erase", 2), ("text",), ("undo",), ("text",), ("redo",), ("text",)], [None, None, None, "hel", None, "hello", None, "hel"]),
   t([("Editor",), ("undo",), ("type", "ab"), ("undo",), ("type", "c"), ("redo",), ("text",)], [None, None, None, None, None, None, "c"])],
  [t([("Editor",), ("type", "abc"), ("erase", 10), ("undo",), ("type", "d"), ("undo",), ("undo",), ("text",), ("redo",), ("redo",), ("redo",), ("text",)])],
  """
  class Editor:
      def __init__(self):
          self.buf, self.done, self.undone = "", [], []

      def _edit(self, new):
          self.done.append(self.buf)
          self.undone.clear()
          self.buf = new

      def type(self, text: str) -> None:
          self._edit(self.buf + text)

      def erase(self, n: int) -> None:
          self._edit(self.buf[:max(0, len(self.buf) - n)])

      def undo(self) -> None:
          if self.done:
              self.undone.append(self.buf)
              self.buf = self.done.pop()

      def redo(self) -> None:
          if self.undone:
              self.done.append(self.buf)
              self.buf = self.undone.pop()

      def text(self) -> str:
          return self.buf
  """,
  """
  type Editor struct {
  	buf          string
  	done, undone []string
  }

  func Constructor() Editor { return Editor{} }

  func (e *Editor) edit(s string) {
  	e.done = append(e.done, e.buf)
  	e.undone = nil
  	e.buf = s
  }

  func (e *Editor) Type(text string) { e.edit(e.buf + text) }

  func (e *Editor) Erase(n int) { e.edit(e.buf[:max(0, len(e.buf)-n)]) }

  func (e *Editor) Undo() {
  	if len(e.done) > 0 {
  		e.undone = append(e.undone, e.buf)
  		e.buf = e.done[len(e.done)-1]
  		e.done = e.done[:len(e.done)-1]
  	}
  }

  func (e *Editor) Redo() {
  	if len(e.undone) > 0 {
  		e.done = append(e.done, e.buf)
  		e.buf = e.undone[len(e.undone)-1]
  		e.undone = e.undone[:len(e.undone)-1]
  	}
  }

  func (e *Editor) Text() string { return e.buf }
  """,
  """
  class Editor {
      private String buf = "";
      private final Deque<String> done = new ArrayDeque<>(), undone = new ArrayDeque<>();

      public Editor() {
      }

      private void edit(String s) {
          done.push(buf);
          undone.clear();
          buf = s;
      }

      public void type(String text) {
          edit(buf + text);
      }

      public void erase(int n) {
          edit(buf.substring(0, Math.max(0, buf.length() - n)));
      }

      public void undo() {
          if (!done.isEmpty()) {
              undone.push(buf);
              buf = done.pop();
          }
      }

      public void redo() {
          if (!undone.isEmpty()) {
              done.push(buf);
              buf = undone.pop();
          }
      }

      public String text() {
          return buf;
      }
  }
  """,
  ["Two stacks: what you did, and what you undid.", "Snapshots are simple; storing each command and its inverse uses less memory."],
  "Snapshots are the shortest correct answer and cost O(length) per edit. Say you would switch to the command pattern, storing each operation with what it needs to reverse itself, as documents grow.",
  "O(length) per edit with snapshots")

P("pub-sub-broker", "Publish/Subscribe Broker", "medium", ["low-level-design", "design", "observer"], """
- `subscribe(user, topic)`: the user receives messages published to the topic **after** this point.
- `unsubscribe(user, topic)`.
- `publish(topic, message)` returns how many subscribers it was delivered to.
- `poll(user)` returns and clears the user's pending messages, oldest first.
""", cls("Broker", [], ("subscribe", [("user", S), ("topic", S)], "void"), ("unsubscribe", [("user", S), ("topic", S)], "void"), ("publish", [("topic", S), ("message", S)], I), ("poll", [("user", S)], "string[]")),
  [t([("Broker",), ("publish", "t", "lost"), ("subscribe", "a", "t"), ("subscribe", "b", "t"), ("publish", "t", "m1"), ("poll", "a"), ("poll", "a"), ("unsubscribe", "b", "t"), ("publish", "t", "m2"), ("poll", "b"), ("poll", "a")], [None, 0, None, None, 2, ["m1"], [], None, 1, ["m1"], ["m2"]]),
   t([("Broker",), ("subscribe", "a", "x"), ("subscribe", "a", "x"), ("publish", "x", "once"), ("poll", "a")], [None, None, None, 1, ["once"]])],
  [t([("Broker",), ("subscribe", "u", "a"), ("subscribe", "u", "b"), ("publish", "b", "1"), ("publish", "a", "2"), ("unsubscribe", "u", "z"), ("poll", "u"), ("poll", "nobody"), ("unsubscribe", "u", "a"), ("publish", "a", "3"), ("poll", "u")])],
  """
  class Broker:
      def __init__(self):
          self.subs, self.inbox = {}, {}

      def subscribe(self, user: str, topic: str) -> None:
          self.subs.setdefault(topic, set()).add(user)

      def unsubscribe(self, user: str, topic: str) -> None:
          self.subs.get(topic, set()).discard(user)

      def publish(self, topic: str, message: str) -> int:
          users = self.subs.get(topic, set())
          for u in users:
              self.inbox.setdefault(u, []).append(message)
          return len(users)

      def poll(self, user: str) -> List[str]:
          return self.inbox.pop(user, [])
  """,
  """
  type Broker struct {
  	subs  map[string]map[string]bool
  	inbox map[string][]string
  }

  func Constructor() Broker {
  	return Broker{map[string]map[string]bool{}, map[string][]string{}}
  }

  func (b *Broker) Subscribe(user string, topic string) {
  	if b.subs[topic] == nil {
  		b.subs[topic] = map[string]bool{}
  	}
  	b.subs[topic][user] = true
  }

  func (b *Broker) Unsubscribe(user string, topic string) { delete(b.subs[topic], user) }

  func (b *Broker) Publish(topic string, message string) int {
  	for u := range b.subs[topic] {
  		b.inbox[u] = append(b.inbox[u], message)
  	}
  	return len(b.subs[topic])
  }

  func (b *Broker) Poll(user string) []string {
  	out := b.inbox[user]
  	delete(b.inbox, user)
  	if out == nil {
  		return []string{}
  	}
  	return out
  }
  """,
  """
  class Broker {
      private final Map<String, Set<String>> subs = new HashMap<>();
      private final Map<String, List<String>> inbox = new HashMap<>();

      public Broker() {
      }

      public void subscribe(String user, String topic) {
          subs.computeIfAbsent(topic, k -> new HashSet<>()).add(user);
      }

      public void unsubscribe(String user, String topic) {
          subs.getOrDefault(topic, new HashSet<>()).remove(user);
      }

      public int publish(String topic, String message) {
          Set<String> users = subs.getOrDefault(topic, Set.of());
          for (String u : users) inbox.computeIfAbsent(u, k -> new ArrayList<>()).add(message);
          return users.size();
      }

      public String[] poll(String user) {
          List<String> out = inbox.remove(user);
          return out == null ? new String[0] : out.toArray(new String[0]);
      }
  }
  """,
  ["Topic to subscribers, user to inbox."],
  "The observer pattern with a mailbox per subscriber. Follow-ups lead to system design: bounded inboxes (drop, block or spill), at-least-once delivery with acknowledgements, and a shared log with an offset per consumer instead of copying messages.",
  "O(subscribers) per publish")

P("lfu-cache", "LFU Cache", "hard", ["low-level-design", "design", "hashing"], """
A cache of fixed `capacity` that evicts the **least frequently used** key, breaking ties by least recently used.

- `get(key)` returns the value or `-1`; a hit counts as a use.
- `put(key, value)` inserts or updates; updating counts as a use. Both must be O(1).
""", cls("LFUCache", [("capacity", I)], ("get", [("key", I)], I), ("put", [("key", I), ("value", I)], "void")),
  [t([("LFUCache", 2), ("put", 1, 1), ("put", 2, 2), ("get", 1), ("put", 3, 3), ("get", 2), ("get", 3), ("put", 4, 4), ("get", 1), ("get", 3), ("get", 4)], [None, None, None, 1, None, -1, 3, None, -1, 3, 4]),
   t([("LFUCache", 0), ("put", 1, 1), ("get", 1)], [None, None, -1])],
  [t([("LFUCache", 3), ("put", 1, 1), ("put", 2, 2), ("put", 3, 3), ("put", 1, 10), ("get", 2), ("put", 4, 4), ("get", 3), ("get", 1), ("put", 5, 5), ("get", 4), ("get", 2), ("get", 5)])],
  """
  class LFUCache:
      def __init__(self, capacity: int):
          self.cap, self.vals, self.freq = capacity, {}, {}
          self.buckets, self.low = {}, 0

      def _touch(self, key):
          f = self.freq[key]
          del self.buckets[f][key]
          if not self.buckets[f]:
              del self.buckets[f]
              if self.low == f:
                  self.low = f + 1
          self.freq[key] = f + 1
          self.buckets.setdefault(f + 1, {})[key] = None

      def get(self, key: int) -> int:
          if key not in self.vals:
              return -1
          self._touch(key)
          return self.vals[key]

      def put(self, key: int, value: int) -> None:
          if self.cap == 0:
              return
          if key in self.vals:
              self.vals[key] = value
              self._touch(key)
              return
          if len(self.vals) == self.cap:
              old = next(iter(self.buckets[self.low]))
              del self.buckets[self.low][old], self.vals[old], self.freq[old]
              if not self.buckets[self.low]:
                  del self.buckets[self.low]
          self.vals[key], self.freq[key], self.low = value, 1, 1
          self.buckets.setdefault(1, {})[key] = None
  """,
  """
  import "container/list"

  type entry struct{ key, value, freq int }

  type LFUCache struct {
  	cap, low int
  	items    map[int]*list.Element
  	buckets  map[int]*list.List
  }

  func Constructor(capacity int) LFUCache {
  	return LFUCache{cap: capacity, items: map[int]*list.Element{}, buckets: map[int]*list.List{}}
  }

  func (c *LFUCache) push(e *entry) {
  	if c.buckets[e.freq] == nil {
  		c.buckets[e.freq] = list.New()
  	}
  	c.items[e.key] = c.buckets[e.freq].PushBack(e)
  }

  func (c *LFUCache) touch(el *list.Element) *entry {
  	e := el.Value.(*entry)
  	c.buckets[e.freq].Remove(el)
  	if c.buckets[e.freq].Len() == 0 {
  		delete(c.buckets, e.freq)
  		if c.low == e.freq {
  			c.low++
  		}
  	}
  	e.freq++
  	c.push(e)
  	return e
  }

  func (c *LFUCache) Get(key int) int {
  	el, ok := c.items[key]
  	if !ok {
  		return -1
  	}
  	return c.touch(el).value
  }

  func (c *LFUCache) Put(key int, value int) {
  	if c.cap == 0 {
  		return
  	}
  	if el, ok := c.items[key]; ok {
  		c.touch(el).value = value
  		return
  	}
  	if len(c.items) == c.cap {
  		old := c.buckets[c.low].Front()
  		c.buckets[c.low].Remove(old)
  		delete(c.items, old.Value.(*entry).key)
  		if c.buckets[c.low].Len() == 0 {
  			delete(c.buckets, c.low)
  		}
  	}
  	c.low = 1
  	c.push(&entry{key, value, 1})
  }
  """,
  """
  class LFUCache {
      private final int cap;
      private int low;
      private final Map<Integer, Integer> vals = new HashMap<>(), freq = new HashMap<>();
      private final Map<Integer, LinkedHashSet<Integer>> buckets = new HashMap<>();

      public LFUCache(int capacity) {
          cap = capacity;
      }

      private void touch(int key) {
          int f = freq.get(key);
          buckets.get(f).remove(key);
          if (buckets.get(f).isEmpty()) {
              buckets.remove(f);
              if (low == f) low++;
          }
          freq.put(key, f + 1);
          buckets.computeIfAbsent(f + 1, k -> new LinkedHashSet<>()).add(key);
      }

      public int get(int key) {
          if (!vals.containsKey(key)) return -1;
          touch(key);
          return vals.get(key);
      }

      public void put(int key, int value) {
          if (cap == 0) return;
          if (vals.containsKey(key)) {
              vals.put(key, value);
              touch(key);
              return;
          }
          if (vals.size() == cap) {
              int old = buckets.get(low).iterator().next();
              buckets.get(low).remove(old);
              if (buckets.get(low).isEmpty()) buckets.remove(low);
              vals.remove(old);
              freq.remove(old);
          }
          vals.put(key, value);
          freq.put(key, 1);
          low = 1;
          buckets.computeIfAbsent(1, k -> new LinkedHashSet<>()).add(key);
      }
  }
  """,
  ["Group keys by use count, each group ordered by recency.", "Track the lowest non-empty count; it only moves up by one, or resets to 1 on insert."],
  "A map of frequency to an ordered set of keys, plus the current minimum. Every operation moves a key one bucket up. This is the classic follow-up to LRU; mention that real caches approximate frequency with small counters that decay.",
  "O(1) per operation")

P("tic-tac-toe-game", "Tic-Tac-Toe", "easy", ["low-level-design", "design"], """
Two players, 1 and 2, on an `n × n` board. `move(row, col, player)` places a mark and returns the winner (`1` or `2`)
if this move wins a row, column or diagonal, else `0`. Return `-1` for a move on a taken cell or after the game ended.
Each move must be O(1).
""", cls("TicTacToe", [("n", I)], ("move", [("row", I), ("col", I), ("player", I)], I)),
  [t([("TicTacToe", 3), ("move", 0, 0, 1), ("move", 0, 0, 2), ("move", 1, 0, 2), ("move", 0, 1, 1), ("move", 1, 1, 2), ("move", 0, 2, 1), ("move", 2, 2, 2)], [None, 0, -1, 0, 0, 0, 1, -1]),
   t([("TicTacToe", 2), ("move", 0, 1, 2), ("move", 1, 0, 2)], [None, 0, 2])],
  [t([("TicTacToe", 3), ("move", 0, 0, 2), ("move", 1, 1, 2), ("move", 0, 1, 1), ("move", 2, 2, 2), ("move", 0, 2, 1)])],
  """
  class TicTacToe:
      def __init__(self, n: int):
          self.n, self.score, self.taken, self.over = n, {}, set(), False

      def move(self, row: int, col: int, player: int) -> int:
          if self.over or (row, col) in self.taken:
              return -1
          self.taken.add((row, col))
          lines = [("r", row), ("c", col)]
          if row == col:
              lines.append(("d", 0))
          if row + col == self.n - 1:
              lines.append(("a", 0))
          delta = 1 if player == 1 else -1
          for line in lines:
              self.score[line] = self.score.get(line, 0) + delta
              if abs(self.score[line]) == self.n:
                  self.over = True
          return player if self.over else 0
  """,
  """
  type TicTacToe struct {
  	n     int
  	score map[[2]int]int
  	taken map[[2]int]bool
  	over  bool
  }

  func Constructor(n int) TicTacToe {
  	return TicTacToe{n: n, score: map[[2]int]int{}, taken: map[[2]int]bool{}}
  }

  func (t *TicTacToe) Move(row int, col int, player int) int {
  	cell := [2]int{row, col}
  	if t.over || t.taken[cell] {
  		return -1
  	}
  	t.taken[cell] = true
  	lines := [][2]int{{0, row}, {1, col}}
  	if row == col {
  		lines = append(lines, [2]int{2, 0})
  	}
  	if row+col == t.n-1 {
  		lines = append(lines, [2]int{3, 0})
  	}
  	delta := 1
  	if player == 2 {
  		delta = -1
  	}
  	for _, l := range lines {
  		t.score[l] += delta
  		if t.score[l] == t.n || t.score[l] == -t.n {
  			t.over = true
  		}
  	}
  	if t.over {
  		return player
  	}
  	return 0
  }
  """,
  """
  class TicTacToe {
      private final int n;
      private final int[] rows, cols;
      private int diag, anti;
      private final Set<Integer> taken = new HashSet<>();
      private boolean over;

      public TicTacToe(int n) {
          this.n = n;
          rows = new int[n];
          cols = new int[n];
      }

      public int move(int row, int col, int player) {
          if (over || !taken.add(row * n + col)) return -1;
          int d = player == 1 ? 1 : -1;
          rows[row] += d;
          cols[col] += d;
          if (row == col) diag += d;
          if (row + col == n - 1) anti += d;
          over = Math.abs(rows[row]) == n || Math.abs(cols[col]) == n || Math.abs(diag) == n || Math.abs(anti) == n;
          return over ? player : 0;
      }
  }
  """,
  ["Count per line instead of scanning the board.", "+1 for one player and -1 for the other lets one counter serve both."],
  "One counter per row, column and diagonal makes a move O(1). In an interview, separate board, player and rules so a different win rule or board size needs no change to the game loop.",
  "O(1) per move, O(n) space")

P("meeting-room-booking", "Meeting Room Booking", "medium", ["low-level-design", "design", "intervals"], """
There are `rooms` identical rooms, numbered from 0.

- `book(start, end)` reserves the lowest-numbered room free for `[start, end)` and returns its number, or `-1`.
- `cancel(room, start)` removes that booking and returns whether it existed.
""", cls("Scheduler", [("rooms", I)], ("book", [("start", I), ("end", I)], I), ("cancel", [("room", I), ("start", I)], B)),
  [t([("Scheduler", 2), ("book", 10, 20), ("book", 15, 25), ("book", 18, 19), ("book", 20, 30), ("cancel", 0, 10), ("book", 12, 14)], [None, 0, 1, -1, 0, True, 0]),
   t([("Scheduler", 1), ("book", 1, 5), ("book", 5, 9), ("cancel", 0, 2), ("cancel", 0, 5), ("book", 4, 6)], [None, 0, 0, False, True, -1])],
  [t([("Scheduler", 2), ("book", 30, 40), ("book", 10, 20), ("book", 20, 30), ("book", 15, 35), ("book", 0, 100), ("cancel", 1, 15), ("book", 39, 41), ("book", 40, 41)])],
  """
  class Scheduler:
      def __init__(self, rooms: int):
          self.rooms = [[] for _ in range(rooms)]

      def book(self, start: int, end: int) -> int:
          for i, day in enumerate(self.rooms):
              k = bisect.bisect_left(day, (start, end))
              if (k == 0 or day[k - 1][1] <= start) and (k == len(day) or end <= day[k][0]):
                  day.insert(k, (start, end))
                  return i
          return -1

      def cancel(self, room: int, start: int) -> bool:
          day = self.rooms[room]
          for k, (s, _) in enumerate(day):
              if s == start:
                  del day[k]
                  return True
          return False
  """,
  """
  import "sort"

  type Scheduler struct{ rooms [][][2]int }

  func Constructor(rooms int) Scheduler { return Scheduler{make([][][2]int, rooms)} }

  func (s *Scheduler) Book(start int, end int) int {
  	for i, day := range s.rooms {
  		k := sort.Search(len(day), func(j int) bool { return day[j][0] >= start })
  		if (k == 0 || day[k-1][1] <= start) && (k == len(day) || end <= day[k][0]) {
  			day = append(day, [2]int{})
  			copy(day[k+1:], day[k:])
  			day[k] = [2]int{start, end}
  			s.rooms[i] = day
  			return i
  		}
  	}
  	return -1
  }

  func (s *Scheduler) Cancel(room int, start int) bool {
  	day := s.rooms[room]
  	for k, b := range day {
  		if b[0] == start {
  			s.rooms[room] = append(day[:k], day[k+1:]...)
  			return true
  		}
  	}
  	return false
  }
  """,
  """
  class Scheduler {
      private final List<TreeMap<Integer, Integer>> rooms = new ArrayList<>();

      public Scheduler(int n) {
          for (int i = 0; i < n; i++) rooms.add(new TreeMap<>());
      }

      public int book(int start, int end) {
          for (int i = 0; i < rooms.size(); i++) {
              var before = rooms.get(i).floorEntry(start);
              var after = rooms.get(i).ceilingKey(start);
              if ((before == null || before.getValue() <= start) && (after == null || end <= after)) {
                  rooms.get(i).put(start, end);
                  return i;
              }
          }
          return -1;
      }

      public boolean cancel(int room, int start) {
          return rooms.get(room).remove(start) != null;
      }
  }
  """,
  ["Keep each room's bookings sorted by start.", "Only the neighbours of the insertion point can overlap."],
  "Sorted bookings per room; a new one only needs comparing with its neighbours. Half-open intervals make back-to-back meetings legal. With many rooms, keep a heap of rooms by next free time for arrivals in order.",
  "O(rooms · log n) to find a slot")

P("elevator-controller", "Elevator Controller", "medium", ["low-level-design", "design", "state-machine"], """
One lift in a building, starting at floor 0 and idle.

- `call(floor)` adds a stop.
- `step()` moves at most one floor and returns the floor afterwards. The lift keeps going in its current direction
  while there are stops that way, then turns around. A stop is cleared when the lift is on that floor. With no stops
  it stays put and becomes idle. When idle, it prefers going up.
""", cls("Lift", [], ("call", [("floor", I)], "void"), ("step", [], I)),
  [t([("Lift",), ("call", 2), ("step",), ("step",), ("step",)], [None, None, 1, 2, 2]),
   t([("Lift",), ("call", 3), ("step",), ("call", -1), ("step",), ("step",), ("step",), ("step",)], [None, None, 1, None, 2, 3, 2, 1])],
  [t([("Lift",), ("call", 0), ("step",), ("call", 2), ("call", -2), ("step",), ("step",), ("step",), ("call", 4), ("step",), ("step",), ("step",), ("step",), ("step",), ("step",), ("step",), ("step",), ("step",)])],
  """
  class Lift:
      def __init__(self):
          self.floor, self.dir, self.stops = 0, 0, set()

      def call(self, floor: int) -> None:
          self.stops.add(floor)

      def step(self) -> int:
          self.stops.discard(self.floor)
          if not self.stops:
              self.dir = 0
              return self.floor
          up = any(s > self.floor for s in self.stops)
          down = any(s < self.floor for s in self.stops)
          if self.dir == 0 or (self.dir == 1 and not up) or (self.dir == -1 and not down):
              self.dir = 1 if up else -1
          self.floor += self.dir
          self.stops.discard(self.floor)
          return self.floor
  """,
  """
  type Lift struct {
  	floor, dir int
  	stops      map[int]bool
  }

  func Constructor() Lift { return Lift{stops: map[int]bool{}} }

  func (l *Lift) Call(floor int) { l.stops[floor] = true }

  func (l *Lift) Step() int {
  	delete(l.stops, l.floor)
  	if len(l.stops) == 0 {
  		l.dir = 0
  		return l.floor
  	}
  	up, down := false, false
  	for s := range l.stops {
  		up = up || s > l.floor
  		down = down || s < l.floor
  	}
  	if l.dir == 0 || (l.dir == 1 && !up) || (l.dir == -1 && !down) {
  		l.dir = -1
  		if up {
  			l.dir = 1
  		}
  	}
  	l.floor += l.dir
  	delete(l.stops, l.floor)
  	return l.floor
  }
  """,
  """
  class Lift {
      private int floor, dir;
      private final TreeSet<Integer> stops = new TreeSet<>();

      public Lift() {
      }

      public void call(int f) {
          stops.add(f);
      }

      public int step() {
          stops.remove(floor);
          if (stops.isEmpty()) {
              dir = 0;
              return floor;
          }
          boolean up = stops.higher(floor) != null, down = stops.lower(floor) != null;
          if (dir == 0 || (dir == 1 && !up) || (dir == -1 && !down)) dir = up ? 1 : -1;
          floor += dir;
          stops.remove(floor);
          return floor;
      }
  }
  """,
  ["State is the floor, the direction and the set of stops.", "Change direction only when nothing is left ahead."],
  "This is the SCAN (elevator) algorithm: finish the direction before turning, which bounds waiting. For several lifts, separate the dispatcher (which lift takes a call) from each lift's controller, and make the dispatch policy replaceable.",
  "O(stops) per step")
