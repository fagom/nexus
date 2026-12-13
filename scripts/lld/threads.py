"""Threaded exercises. The learner writes a thread-safe type; a per-language driver (`support`) runs
threads against it and reports a result that only a correct solution produces reliably."""
from problems_lib import P

I, B, S, IA, SA = "int", "bool", "string", "int[]", "string[]"
TOPICS = ["concurrency", "low-level-design"]
NOTE = "\n\nThreads are involved: passing tests cannot prove the absence of races. Argue why your code is safe.\n"


def fn(name, params, returns):
    return {"function": name, "params": [{"name": n, "type": t} for n, t in params], "returns": returns}


PY_RUN = """
import threading, time

def _run(targets):
    ts = [threading.Thread(target=f, daemon=True) for f in targets]
    for t in ts:
        t.start()
    for t in ts:
        t.join(3)
    return not any(t.is_alive() for t in ts)

"""
GO_RUN = """
import (
	"strconv"
	"sync"
	"sync/atomic"
	"time"
)

var _ = strconv.Itoa
var _ atomic.Int32

func runAll(fs []func()) bool {
	var wg sync.WaitGroup
	for _, f := range fs {
		wg.Add(1)
		go func(g func()) { defer wg.Done(); g() }(f)
	}
	done := make(chan struct{})
	go func() { wg.Wait(); close(done) }()
	select {
	case <-done:
		return true
	case <-time.After(3 * time.Second):
		return false
	}
}

"""
JAVA_RUN = """
interface Task { void run() throws Exception; }

class Threads {
    static Thread start(Task task) {
        Thread t = new Thread(() -> {
            try { task.run(); } catch (Exception e) { throw new RuntimeException(e); }
        });
        t.setDaemon(true);
        t.start();
        return t;
    }

    static boolean runAll(List<Task> tasks) throws Exception {
        List<Thread> ts = new ArrayList<>();
        for (Task task : tasks) ts.add(start(task));
        for (Thread t : ts) t.join(3000);
        return ts.stream().noneMatch(Thread::isAlive);
    }
}

"""


def T(slug, title, difficulty, statement, signature, tests, hidden, py, go, java, driver, starter, hints, editorial):
    P(slug, title, difficulty, TOPICS, statement.strip() + NOTE, signature, tests, hidden, py, go, java, hints, editorial,
      "—", support={"python": PY_RUN + driver[0].strip(), "go": GO_RUN + driver[1].strip(), "java": JAVA_RUN + driver[2].strip()},
      starter=dict(zip(("python", "go", "java"), starter)))


# ------------------------------------------------------------ print in order
T("print-in-order", "Print in Order", "easy", """
Three threads call `first`, `second` and `third` on one `Foo`, started in any order. Each method must call its `emit`
function, and the emissions must happen in the order first, second, third.

The driver starts the threads in the order given and returns everything emitted, joined together.
""", fn("run_order", [("order", IA)], S),
  [([[1, 2, 3]], "firstsecondthird"), ([[3, 2, 1]], "firstsecondthird")], [([[2, 3, 1]],), ([[3, 1, 2]],)],
  """
  import threading

  class Foo:
      def __init__(self):
          self.one, self.two = threading.Event(), threading.Event()

      def first(self, emit):
          emit()
          self.one.set()

      def second(self, emit):
          self.one.wait()
          emit()
          self.two.set()

      def third(self, emit):
          self.two.wait()
          emit()
  """,
  """
  type Foo struct{ one, two chan struct{} }

  func NewFoo() *Foo { return &Foo{make(chan struct{}), make(chan struct{})} }

  func (f *Foo) First(emit func()) {
  	emit()
  	close(f.one)
  }

  func (f *Foo) Second(emit func()) {
  	<-f.one
  	emit()
  	close(f.two)
  }

  func (f *Foo) Third(emit func()) {
  	<-f.two
  	emit()
  }
  """,
  """
  import java.util.concurrent.*;

  class Foo {
      private final CountDownLatch one = new CountDownLatch(1), two = new CountDownLatch(1);

      void first(Runnable emit) {
          emit.run();
          one.countDown();
      }

      void second(Runnable emit) throws InterruptedException {
          one.await();
          emit.run();
          two.countDown();
      }

      void third(Runnable emit) throws InterruptedException {
          two.await();
          emit.run();
      }
  }
  """,
  ("""
class Solution:
    def run_order(self, order):
        foo, out = Foo(), []
        calls = {1: lambda: foo.first(lambda: out.append("first")), 2: lambda: foo.second(lambda: out.append("second")),
                 3: lambda: foo.third(lambda: out.append("third"))}
        return "".join(out) if _run([calls[i] for i in order]) else "deadlock"
""", """
func run_order(order []int) string {
	foo, out := NewFoo(), ""
	var mu sync.Mutex
	say := func(s string) func() { return func() { mu.Lock(); out += s; mu.Unlock() } }
	calls := map[int]func(){1: func() { foo.First(say("first")) }, 2: func() { foo.Second(say("second")) }, 3: func() { foo.Third(say("third")) }}
	fs := []func(){}
	for _, i := range order {
		fs = append(fs, calls[i])
	}
	if !runAll(fs) {
		return "deadlock"
	}
	return out
}
""", """
class Solution {
    public String run_order(int[] order) throws Exception {
        Foo foo = new Foo();
        StringBuffer out = new StringBuffer();
        List<Task> tasks = new ArrayList<>();
        for (int i : order) {
            if (i == 1) tasks.add(() -> foo.first(() -> out.append("first")));
            if (i == 2) tasks.add(() -> foo.second(() -> out.append("second")));
            if (i == 3) tasks.add(() -> foo.third(() -> out.append("third")));
        }
        return Threads.runAll(tasks) ? out.toString() : "deadlock";
    }
}
"""),
  ["""
class Foo:
    def __init__(self):
        pass

    def first(self, emit):
        emit()

    def second(self, emit):
        emit()

    def third(self, emit):
        emit()
""", """
type Foo struct {
}

func NewFoo() *Foo { return &Foo{} }

func (f *Foo) First(emit func())  { emit() }
func (f *Foo) Second(emit func()) { emit() }
func (f *Foo) Third(emit func())  { emit() }
""", """
class Foo {
    void first(Runnable emit) throws InterruptedException { emit.run(); }
    void second(Runnable emit) throws InterruptedException { emit.run(); }
    void third(Runnable emit) throws InterruptedException { emit.run(); }
}
"""],
  ["Each step needs a signal from the one before.", "A one-shot latch or a closed channel is enough; no lock is needed."],
  "Two one-shot signals. A latch also gives the memory visibility guarantee: what the first thread wrote before signalling is visible to the waiter. Busy-waiting on a flag has neither the guarantee nor the efficiency.")

# ------------------------------------------------------------ alternate
T("print-foobar-alternately", "Alternate Two Threads", "medium", """
One thread calls `foo(emit)` and another calls `bar(emit)` on a `FooBar(n)`. Each method must emit `n` times, strictly
alternating, starting with foo. The driver returns the emitted letters (`F` and `B`).
""", fn("run_foobar", [("n", I)], S),
  [([1], "FB"), ([3], "FBFBFB")], [([10],), ([50],)],
  """
  import threading

  class FooBar:
      def __init__(self, n):
          self.n = n
          self.foo_turn, self.bar_turn = threading.Semaphore(1), threading.Semaphore(0)

      def foo(self, emit):
          for _ in range(self.n):
              self.foo_turn.acquire()
              emit()
              self.bar_turn.release()

      def bar(self, emit):
          for _ in range(self.n):
              self.bar_turn.acquire()
              emit()
              self.foo_turn.release()
  """,
  """
  type FooBar struct {
  	n                int
  	fooTurn, barTurn chan struct{}
  }

  func NewFooBar(n int) *FooBar {
  	f := &FooBar{n, make(chan struct{}, 1), make(chan struct{}, 1)}
  	f.fooTurn <- struct{}{}
  	return f
  }

  func (f *FooBar) Foo(emit func()) {
  	for i := 0; i < f.n; i++ {
  		<-f.fooTurn
  		emit()
  		f.barTurn <- struct{}{}
  	}
  }

  func (f *FooBar) Bar(emit func()) {
  	for i := 0; i < f.n; i++ {
  		<-f.barTurn
  		emit()
  		f.fooTurn <- struct{}{}
  	}
  }
  """,
  """
  import java.util.concurrent.*;

  class FooBar {
      private final int n;
      private final Semaphore fooTurn = new Semaphore(1), barTurn = new Semaphore(0);

      FooBar(int n) {
          this.n = n;
      }

      void foo(Runnable emit) throws InterruptedException {
          for (int i = 0; i < n; i++) {
              fooTurn.acquire();
              emit.run();
              barTurn.release();
          }
      }

      void bar(Runnable emit) throws InterruptedException {
          for (int i = 0; i < n; i++) {
              barTurn.acquire();
              emit.run();
              fooTurn.release();
          }
      }
  }
  """,
  ("""
class Solution:
    def run_foobar(self, n):
        fb, out = FooBar(n), []
        ok = _run([lambda: fb.bar(lambda: out.append("B")), lambda: fb.foo(lambda: out.append("F"))])
        return "".join(out) if ok else "deadlock"
""", """
func run_foobar(n int) string {
	fb, out := NewFooBar(n), ""
	var mu sync.Mutex
	say := func(s string) func() { return func() { mu.Lock(); out += s; mu.Unlock() } }
	if !runAll([]func(){func() { fb.Bar(say("B")) }, func() { fb.Foo(say("F")) }}) {
		return "deadlock"
	}
	return out
}
""", """
class Solution {
    public String run_foobar(int n) throws Exception {
        FooBar fb = new FooBar(n);
        StringBuffer out = new StringBuffer();
        boolean ok = Threads.runAll(List.of(() -> fb.bar(() -> out.append("B")), () -> fb.foo(() -> out.append("F"))));
        return ok ? out.toString() : "deadlock";
    }
}
"""),
  ["""
class FooBar:
    def __init__(self, n):
        self.n = n

    def foo(self, emit):
        for _ in range(self.n):
            emit()

    def bar(self, emit):
        for _ in range(self.n):
            emit()
""", """
type FooBar struct {
	n int
}

func NewFooBar(n int) *FooBar { return &FooBar{n: n} }

func (f *FooBar) Foo(emit func()) {
	for i := 0; i < f.n; i++ {
		emit()
	}
}

func (f *FooBar) Bar(emit func()) {
	for i := 0; i < f.n; i++ {
		emit()
	}
}
""", """
class FooBar {
    private final int n;
    FooBar(int n) { this.n = n; }
    void foo(Runnable emit) throws InterruptedException { for (int i = 0; i < n; i++) emit.run(); }
    void bar(Runnable emit) throws InterruptedException { for (int i = 0; i < n; i++) emit.run(); }
}
"""],
  ["Pass a turn back and forth.", "Two semaphores, one of which starts with a permit."],
  "Two semaphores that hand a single permit back and forth. A mutex cannot express this: it has no notion of whose turn is next.")

# ------------------------------------------------------------ bounded queue
T("bounded-blocking-queue", "Bounded Blocking Queue", "medium", """
Implement `BoundedQueue(capacity)`:

- `put(x)` blocks while the queue is full.
- `take()` blocks while it is empty, and returns the oldest item.
- `size()` returns the current number of items.

The driver first checks that a producer blocks at capacity, then runs `producers` producers (each putting 1..`items`)
against `consumers` consumers. It returns `[taken, sum, blocked_when_full, never_over_capacity]`.
""", fn("run_queue", [("capacity", I), ("producers", I), ("consumers", I), ("items", I)], IA),
  [([2, 1, 1, 5], [5, 15, 1, 1]), ([1, 2, 2, 4], [8, 20, 1, 1])], [([3, 4, 2, 50],), ([8, 3, 5, 100],), ([1, 6, 1, 20],)],
  """
  import threading
  from collections import deque

  class BoundedQueue:
      def __init__(self, capacity):
          self.capacity, self.items = capacity, deque()
          self.lock = threading.Lock()
          self.not_full = threading.Condition(self.lock)
          self.not_empty = threading.Condition(self.lock)

      def put(self, x):
          with self.not_full:
              while len(self.items) == self.capacity:
                  self.not_full.wait()
              self.items.append(x)
              self.not_empty.notify()

      def take(self):
          with self.not_empty:
              while not self.items:
                  self.not_empty.wait()
              x = self.items.popleft()
              self.not_full.notify()
              return x

      def size(self):
          with self.lock:
              return len(self.items)
  """,
  """
  type BoundedQueue struct{ ch chan int }

  func NewBoundedQueue(capacity int) *BoundedQueue { return &BoundedQueue{make(chan int, capacity)} }

  func (q *BoundedQueue) Put(x int)  { q.ch <- x }
  func (q *BoundedQueue) Take() int  { return <-q.ch }
  func (q *BoundedQueue) Size() int  { return len(q.ch) }
  """,
  """
  class BoundedQueue {
      private final int capacity;
      private final ArrayDeque<Integer> items = new ArrayDeque<>();

      BoundedQueue(int capacity) {
          this.capacity = capacity;
      }

      synchronized void put(int x) throws InterruptedException {
          while (items.size() == capacity) wait();
          items.add(x);
          notifyAll();
      }

      synchronized int take() throws InterruptedException {
          while (items.isEmpty()) wait();
          int x = items.poll();
          notifyAll();
          return x;
      }

      synchronized int size() {
          return items.size();
      }
  }
  """,
  ("""
class Solution:
    def run_queue(self, capacity, producers, consumers, items):
        q, put = BoundedQueue(capacity), []
        def fill():
            for i in range(capacity + 1):
                q.put(i)
                put.append(i)
        t = threading.Thread(target=fill, daemon=True)
        t.start()
        time.sleep(0.1)
        blocked = int(len(put) == capacity)
        for _ in range(capacity + 1):
            q.take()
        t.join(2)

        total, lock, got, over = producers * items, threading.Lock(), [], []
        def produce():
            for i in range(1, items + 1):
                q.put(i)
                if q.size() > capacity:
                    over.append(1)
        def consume(n):
            for _ in range(n):
                x = q.take()
                with lock:
                    got.append(x)
        share = [total // consumers + (1 if i < total % consumers else 0) for i in range(consumers)]
        if not _run([produce] * producers + [lambda n=n: consume(n) for n in share]):
            return [-1]
        return [len(got), sum(got), blocked, int(not over)]
""", """
func run_queue(capacity int, producers int, consumers int, items int) []int {
	q := NewBoundedQueue(capacity)
	var put atomic.Int32
	go func() {
		for i := 0; i <= capacity; i++ {
			q.Put(i)
			put.Add(1)
		}
	}()
	time.Sleep(100 * time.Millisecond)
	blocked := 0
	if int(put.Load()) == capacity {
		blocked = 1
	}
	for i := 0; i <= capacity; i++ {
		q.Take()
	}
	time.Sleep(20 * time.Millisecond)

	total := producers * items
	var mu sync.Mutex
	count, sum, ok := 0, 0, 1
	fs := []func(){}
	for p := 0; p < producers; p++ {
		fs = append(fs, func() {
			for i := 1; i <= items; i++ {
				q.Put(i)
				if q.Size() > capacity {
					mu.Lock()
					ok = 0
					mu.Unlock()
				}
			}
		})
	}
	for c := 0; c < consumers; c++ {
		n := total / consumers
		if c < total%consumers {
			n++
		}
		fs = append(fs, func() {
			for i := 0; i < n; i++ {
				x := q.Take()
				mu.Lock()
				count++
				sum += x
				mu.Unlock()
			}
		})
	}
	if !runAll(fs) {
		return []int{-1}
	}
	return []int{count, sum, blocked, ok}
}
""", """
class Solution {
    public int[] run_queue(int capacity, int producers, int consumers, int items) throws Exception {
        BoundedQueue q = new BoundedQueue(capacity);
        var put = new java.util.concurrent.atomic.AtomicInteger();
        Thread filler = Threads.start(() -> {
            for (int i = 0; i <= capacity; i++) { q.put(i); put.incrementAndGet(); }
        });
        Thread.sleep(100);
        int blocked = put.get() == capacity ? 1 : 0;
        for (int i = 0; i <= capacity; i++) q.take();
        filler.join(2000);

        int total = producers * items;
        var count = new java.util.concurrent.atomic.AtomicInteger();
        var sum = new java.util.concurrent.atomic.AtomicInteger();
        var over = new java.util.concurrent.atomic.AtomicInteger();
        List<Task> tasks = new ArrayList<>();
        for (int p = 0; p < producers; p++) tasks.add(() -> {
            for (int i = 1; i <= items; i++) { q.put(i); if (q.size() > capacity) over.incrementAndGet(); }
        });
        for (int c = 0; c < consumers; c++) {
            int n = total / consumers + (c < total % consumers ? 1 : 0);
            tasks.add(() -> {
                for (int i = 0; i < n; i++) { sum.addAndGet(q.take()); count.incrementAndGet(); }
            });
        }
        if (!Threads.runAll(tasks)) return new int[] {-1};
        return new int[] {count.get(), sum.get(), blocked, over.get() == 0 ? 1 : 0};
    }
}
"""),
  ["""
class BoundedQueue:
    def __init__(self, capacity):
        pass

    def put(self, x):
        pass

    def take(self):
        return 0

    def size(self):
        return 0
""", """
type BoundedQueue struct {
}

func NewBoundedQueue(capacity int) *BoundedQueue { return &BoundedQueue{} }

func (q *BoundedQueue) Put(x int) {}
func (q *BoundedQueue) Take() int { return 0 }
func (q *BoundedQueue) Size() int { return 0 }
""", """
class BoundedQueue {
    BoundedQueue(int capacity) {}
    void put(int x) throws InterruptedException {}
    int take() throws InterruptedException { return 0; }
    int size() { return 0; }
}
"""],
  ["One lock and two conditions: not full, not empty.", "Re-check the condition in a `while` loop after waking."],
  "The classic monitor. `while`, never `if`, around the wait, because of spurious wake-ups and because another thread may take the item first. In Go a buffered channel is this structure already; be ready to build it with `sync.Cond` if asked.")

# ------------------------------------------------------------ reader writer lock
T("readers-writer-lock", "Readers–Writer Lock", "hard", """
Implement `RWLock` with `acquire_read`, `release_read`, `acquire_write`, `release_write` (Go: `AcquireRead` and so
on). Many readers may hold it together; a writer holds it alone. Build it from a mutex and condition variable, not the
library's read-write lock.

The driver returns `[violations, two_readers_could_share, final_value]`.
""", fn("run_rw", [("readers", I), ("writers", I), ("rounds", I)], IA),
  [([2, 1, 5], [0, 1, 5]), ([4, 2, 10], [0, 1, 20])], [([6, 3, 40],), ([1, 5, 30],)],
  """
  import threading

  class RWLock:
      def __init__(self):
          self.cond = threading.Condition()
          self.readers, self.writing, self.waiting = 0, False, 0

      def acquire_read(self):
          with self.cond:
              while self.writing or self.waiting:
                  self.cond.wait()
              self.readers += 1

      def release_read(self):
          with self.cond:
              self.readers -= 1
              if not self.readers:
                  self.cond.notify_all()

      def acquire_write(self):
          with self.cond:
              self.waiting += 1
              while self.writing or self.readers:
                  self.cond.wait()
              self.waiting -= 1
              self.writing = True

      def release_write(self):
          with self.cond:
              self.writing = False
              self.cond.notify_all()
  """,
  """
  type RWLock struct {
  	mu               sync.Mutex
  	cond             *sync.Cond
  	readers, waiting int
  	writing          bool
  }

  func NewRWLock() *RWLock {
  	l := &RWLock{}
  	l.cond = sync.NewCond(&l.mu)
  	return l
  }

  func (l *RWLock) AcquireRead() {
  	l.mu.Lock()
  	defer l.mu.Unlock()
  	for l.writing || l.waiting > 0 {
  		l.cond.Wait()
  	}
  	l.readers++
  }

  func (l *RWLock) ReleaseRead() {
  	l.mu.Lock()
  	defer l.mu.Unlock()
  	l.readers--
  	if l.readers == 0 {
  		l.cond.Broadcast()
  	}
  }

  func (l *RWLock) AcquireWrite() {
  	l.mu.Lock()
  	defer l.mu.Unlock()
  	l.waiting++
  	for l.writing || l.readers > 0 {
  		l.cond.Wait()
  	}
  	l.waiting--
  	l.writing = true
  }

  func (l *RWLock) ReleaseWrite() {
  	l.mu.Lock()
  	defer l.mu.Unlock()
  	l.writing = false
  	l.cond.Broadcast()
  }
  """,
  """
  class RWLock {
      private int readers, waiting;
      private boolean writing;

      synchronized void acquireRead() throws InterruptedException {
          while (writing || waiting > 0) wait();
          readers++;
      }

      synchronized void releaseRead() {
          if (--readers == 0) notifyAll();
      }

      synchronized void acquireWrite() throws InterruptedException {
          waiting++;
          while (writing || readers > 0) wait();
          waiting--;
          writing = true;
      }

      synchronized void releaseWrite() {
          writing = false;
          notifyAll();
      }
  }
  """,
  ("""
class Solution:
    def run_rw(self, readers, writers, rounds):
        lock, state, bad = RWLock(), [0, 0], []
        def write():
            for _ in range(rounds):
                lock.acquire_write()
                state[0] += 1
                time.sleep(0)
                state[1] += 1
                lock.release_write()
        def read():
            for _ in range(rounds):
                lock.acquire_read()
                if state[0] != state[1]:
                    bad.append(1)
                lock.release_read()
        if not _run([write] * writers + [read] * readers):
            return [-1]
        lock.acquire_read()
        def second():
            lock.acquire_read()
            lock.release_read()
        t = threading.Thread(target=second, daemon=True)
        t.start()
        t.join(0.5)
        shared = int(not t.is_alive())
        lock.release_read()
        t.join(1)
        return [len(bad), shared, state[1]]
""", """
func run_rw(readers int, writers int, rounds int) []int {
	lock := NewRWLock()
	a, b := 0, 0
	var bad atomic.Int32
	fs := []func(){}
	for w := 0; w < writers; w++ {
		fs = append(fs, func() {
			for i := 0; i < rounds; i++ {
				lock.AcquireWrite()
				a++
				time.Sleep(time.Microsecond)
				b++
				lock.ReleaseWrite()
			}
		})
	}
	for r := 0; r < readers; r++ {
		fs = append(fs, func() {
			for i := 0; i < rounds; i++ {
				lock.AcquireRead()
				if a != b {
					bad.Add(1)
				}
				lock.ReleaseRead()
			}
		})
	}
	if !runAll(fs) {
		return []int{-1}
	}
	lock.AcquireRead()
	done := make(chan struct{})
	go func() { lock.AcquireRead(); lock.ReleaseRead(); close(done) }()
	shared := 0
	select {
	case <-done:
		shared = 1
	case <-time.After(500 * time.Millisecond):
	}
	lock.ReleaseRead()
	return []int{int(bad.Load()), shared, b}
}
""", """
class Solution {
    public int[] run_rw(int readers, int writers, int rounds) throws Exception {
        RWLock lock = new RWLock();
        int[] state = new int[2];
        var bad = new java.util.concurrent.atomic.AtomicInteger();
        List<Task> tasks = new ArrayList<>();
        for (int w = 0; w < writers; w++) tasks.add(() -> {
            for (int i = 0; i < rounds; i++) {
                lock.acquireWrite();
                state[0]++;
                Thread.yield();
                state[1]++;
                lock.releaseWrite();
            }
        });
        for (int r = 0; r < readers; r++) tasks.add(() -> {
            for (int i = 0; i < rounds; i++) {
                lock.acquireRead();
                if (state[0] != state[1]) bad.incrementAndGet();
                lock.releaseRead();
            }
        });
        if (!Threads.runAll(tasks)) return new int[] {-1};
        lock.acquireRead();
        Thread second = Threads.start(() -> { lock.acquireRead(); lock.releaseRead(); });
        second.join(500);
        int shared = second.isAlive() ? 0 : 1;
        lock.releaseRead();
        second.join(1000);
        return new int[] {bad.get(), shared, state[1]};
    }
}
"""),
  ["""
class RWLock:
    def __init__(self):
        pass

    def acquire_read(self):
        pass

    def release_read(self):
        pass

    def acquire_write(self):
        pass

    def release_write(self):
        pass
""", """
type RWLock struct {
}

func NewRWLock() *RWLock { return &RWLock{} }

func (l *RWLock) AcquireRead()  {}
func (l *RWLock) ReleaseRead()  {}
func (l *RWLock) AcquireWrite() {}
func (l *RWLock) ReleaseWrite() {}
""", """
class RWLock {
    void acquireRead() throws InterruptedException {}
    void releaseRead() {}
    void acquireWrite() throws InterruptedException {}
    void releaseWrite() {}
}
"""],
  ["Track the number of active readers and whether a writer is active.", "To stop writers starving, count waiting writers and make new readers wait for them."],
  "State: active readers, a writing flag, waiting writers. Making new readers queue behind a waiting writer prevents writer starvation, at the price of possible reader starvation; say which you chose and why.")

# ------------------------------------------------------------ connection pool
T("connection-pool", "Blocking Connection Pool", "medium", """
Implement `Pool(size)` with connections numbered `0..size-1`:

- `acquire()` returns a free connection, blocking while none is free.
- `release(conn)` gives it back.

The driver returns `[distinct_connections, blocks_when_empty, resumes_after_release, double_handouts, uses]`.
""", fn("run_pool", [("size", I), ("workers", I), ("rounds", I)], IA),
  [([2, 4, 3], [2, 1, 1, 0, 12]), ([1, 3, 5], [1, 1, 1, 0, 15])], [([4, 12, 20],), ([3, 3, 40],)],
  """
  import threading

  class Pool:
      def __init__(self, size):
          self.free = list(range(size))
          self.cond = threading.Condition()

      def acquire(self):
          with self.cond:
              while not self.free:
                  self.cond.wait()
              return self.free.pop()

      def release(self, conn):
          with self.cond:
              self.free.append(conn)
              self.cond.notify()
  """,
  """
  type Pool struct{ free chan int }

  func NewPool(size int) *Pool {
  	p := &Pool{make(chan int, size)}
  	for i := 0; i < size; i++ {
  		p.free <- i
  	}
  	return p
  }

  func (p *Pool) Acquire() int     { return <-p.free }
  func (p *Pool) Release(conn int) { p.free <- conn }
  """,
  """
  import java.util.concurrent.*;

  class Pool {
      private final BlockingQueue<Integer> free;

      Pool(int size) {
          free = new ArrayBlockingQueue<>(size);
          for (int i = 0; i < size; i++) free.add(i);
      }

      int acquire() throws InterruptedException {
          return free.take();
      }

      void release(int conn) {
          free.add(conn);
      }
  }
  """,
  ("""
class Solution:
    def run_pool(self, size, workers, rounds):
        pool = Pool(size)
        held = [pool.acquire() for _ in range(size)]
        extra = []
        t = threading.Thread(target=lambda: extra.append(pool.acquire()), daemon=True)
        t.start()
        t.join(0.1)
        blocked = int(t.is_alive())
        pool.release(held.pop())
        t.join(1)
        resumed = int(not t.is_alive())
        distinct = len(set(held + extra))
        for c in held + extra:
            pool.release(c)

        lock, busy, double, uses = threading.Lock(), set(), [], []
        def work():
            for _ in range(rounds):
                c = pool.acquire()
                with lock:
                    if c in busy:
                        double.append(c)
                    busy.add(c)
                    uses.append(c)
                time.sleep(0)
                with lock:
                    busy.discard(c)
                pool.release(c)
        if not _run([work] * workers):
            return [-1]
        return [distinct, blocked, resumed, len(double), len(uses)]
""", """
func run_pool(size int, workers int, rounds int) []int {
	pool := NewPool(size)
	held := []int{}
	for i := 0; i < size; i++ {
		held = append(held, pool.Acquire())
	}
	extra := make(chan int, 1)
	go func() { extra <- pool.Acquire() }()
	time.Sleep(100 * time.Millisecond)
	blocked, resumed := 0, 0
	if len(extra) == 0 {
		blocked = 1
	}
	pool.Release(held[len(held)-1])
	held = held[:len(held)-1]
	select {
	case c := <-extra:
		held = append(held, c)
		resumed = 1
	case <-time.After(time.Second):
	}
	seen := map[int]bool{}
	for _, c := range held {
		seen[c] = true
		pool.Release(c)
	}
	var mu sync.Mutex
	busy := map[int]bool{}
	double, uses := 0, 0
	fs := []func(){}
	for w := 0; w < workers; w++ {
		fs = append(fs, func() {
			for i := 0; i < rounds; i++ {
				c := pool.Acquire()
				mu.Lock()
				if busy[c] {
					double++
				}
				busy[c] = true
				uses++
				mu.Unlock()
				time.Sleep(time.Microsecond)
				mu.Lock()
				busy[c] = false
				mu.Unlock()
				pool.Release(c)
			}
		})
	}
	if !runAll(fs) {
		return []int{-1}
	}
	return []int{len(seen), blocked, resumed, double, uses}
}
""", """
class Solution {
    public int[] run_pool(int size, int workers, int rounds) throws Exception {
        Pool pool = new Pool(size);
        List<Integer> held = new ArrayList<>();
        for (int i = 0; i < size; i++) held.add(pool.acquire());
        var extra = new java.util.concurrent.atomic.AtomicInteger(-1);
        Thread t = Threads.start(() -> extra.set(pool.acquire()));
        t.join(100);
        int blocked = t.isAlive() ? 1 : 0;
        pool.release(held.remove(held.size() - 1));
        t.join(1000);
        int resumed = t.isAlive() ? 0 : 1;
        if (resumed == 1) held.add(extra.get());
        int distinct = new HashSet<>(held).size();
        for (int c : held) pool.release(c);

        Set<Integer> busy = java.util.concurrent.ConcurrentHashMap.newKeySet();
        var dbl = new java.util.concurrent.atomic.AtomicInteger();
        var uses = new java.util.concurrent.atomic.AtomicInteger();
        List<Task> tasks = new ArrayList<>();
        for (int w = 0; w < workers; w++) tasks.add(() -> {
            for (int i = 0; i < rounds; i++) {
                int c = pool.acquire();
                if (!busy.add(c)) dbl.incrementAndGet();
                uses.incrementAndGet();
                Thread.yield();
                busy.remove(c);
                pool.release(c);
            }
        });
        if (!Threads.runAll(tasks)) return new int[] {-1};
        return new int[] {distinct, blocked, resumed, dbl.get(), uses.get()};
    }
}
"""),
  ["""
class Pool:
    def __init__(self, size):
        pass

    def acquire(self):
        return 0

    def release(self, conn):
        pass
""", """
type Pool struct {
}

func NewPool(size int) *Pool { return &Pool{} }

func (p *Pool) Acquire() int     { return 0 }
func (p *Pool) Release(conn int) {}
""", """
class Pool {
    Pool(int size) {}
    int acquire() throws InterruptedException { return 0; }
    void release(int conn) {}
}
"""],
  ["A blocking queue of free connections does all the work."],
  "A blocking queue (or a semaphore plus a list). Follow-ups worth raising yourself: acquire with a timeout, returning the connection in a `finally`/`defer`, health checks, and why a bigger pool can make the database slower.")

# ------------------------------------------------------------ single flight
T("single-flight-cache", "Single-flight Cache", "medium", """
`Loader.get(key, load)` returns the cached value for `key`, calling `load()` only if nobody has loaded it. If several
threads ask for the same missing key at once, **exactly one** calls `load` and the rest wait for its result. Loads for
different keys must not block each other.

The driver sends all requests at once, then repeats them, and returns `[loads, sum_of_results, ran_in_parallel]`.
`load` for a key takes 100 ms and returns ten times the key's length.
""", fn("run_loader", [("keys", SA)], IA),
  [([["a", "a", "a"]], [1, 30, 1]), ([["ab", "c", "ab", "c"]], [2, 60, 1])], [([["x", "yy", "zzz", "x", "yy", "zzz", "x"]],), ([["k1", "k2", "k3", "k4", "k5", "k6"]],)],
  """
  import threading

  class Loader:
      def __init__(self):
          self.lock, self.calls = threading.Lock(), {}

      def get(self, key, load):
          with self.lock:
              call = self.calls.get(key)
              mine = call is None
              if mine:
                  call = self.calls[key] = [threading.Event(), None]
          if mine:
              call[1] = load()
              call[0].set()
          else:
              call[0].wait()
          return call[1]
  """,
  """
  type call struct {
  	done  chan struct{}
  	value int
  }

  type Loader struct {
  	mu    sync.Mutex
  	calls map[string]*call
  }

  func NewLoader() *Loader { return &Loader{calls: map[string]*call{}} }

  func (l *Loader) Get(key string, load func() int) int {
  	l.mu.Lock()
  	c, ok := l.calls[key]
  	if !ok {
  		c = &call{done: make(chan struct{})}
  		l.calls[key] = c
  	}
  	l.mu.Unlock()
  	if !ok {
  		c.value = load()
  		close(c.done)
  	}
  	<-c.done
  	return c.value
  }
  """,
  """
  import java.util.concurrent.*;
  import java.util.function.*;

  class Loader {
      private final ConcurrentHashMap<String, CompletableFuture<Integer>> calls = new ConcurrentHashMap<>();

      int get(String key, Supplier<Integer> load) {
          CompletableFuture<Integer> mine = new CompletableFuture<>();
          CompletableFuture<Integer> other = calls.putIfAbsent(key, mine);
          if (other != null) return other.join();
          mine.complete(load.get());
          return mine.join();
      }
  }
  """,
  ("""
class Solution:
    def run_loader(self, keys):
        loader, lock = Loader(), threading.Lock()
        loads, got = [], []
        def load(key):
            with lock:
                loads.append(key)
            time.sleep(0.1)
            return 10 * len(key)
        def ask(key):
            value = loader.get(key, lambda: load(key))
            with lock:
                got.append(value)
        start = time.time()
        if not _run([lambda k=k: ask(k) for k in keys]):
            return [-1]
        parallel = int(time.time() - start < 0.1 * len(set(keys)) + 0.05 if len(set(keys)) > 3 else True)
        _run([lambda k=k: ask(k) for k in keys])
        return [len(loads), sum(got) // 2, parallel]
""", """
func run_loader(keys []string) []int {
	loader := NewLoader()
	var mu sync.Mutex
	loads, sum := 0, 0
	distinct := map[string]bool{}
	fs := []func(){}
	for _, key := range keys {
		distinct[key] = true
		fs = append(fs, func() {
			v := loader.Get(key, func() int {
				mu.Lock()
				loads++
				mu.Unlock()
				time.Sleep(100 * time.Millisecond)
				return 10 * len(key)
			})
			mu.Lock()
			sum += v
			mu.Unlock()
		})
	}
	start := time.Now()
	if !runAll(fs) {
		return []int{-1}
	}
	parallel := 1
	if len(distinct) > 3 && time.Since(start) >= time.Duration(len(distinct))*100*time.Millisecond {
		parallel = 0
	}
	runAll(fs)
	return []int{loads, sum / 2, parallel}
}
""", """
class Solution {
    public int[] run_loader(String[] keys) throws Exception {
        Loader loader = new Loader();
        var loads = new java.util.concurrent.atomic.AtomicInteger();
        var sum = new java.util.concurrent.atomic.AtomicInteger();
        List<Task> tasks = new ArrayList<>();
        for (String key : keys) tasks.add(() -> sum.addAndGet(loader.get(key, () -> {
            loads.incrementAndGet();
            try { Thread.sleep(100); } catch (InterruptedException e) { throw new RuntimeException(e); }
            return 10 * key.length();
        })));
        long distinct = Arrays.stream(keys).distinct().count();
        long start = System.nanoTime();
        if (!Threads.runAll(tasks)) return new int[] {-1};
        int parallel = distinct > 3 && System.nanoTime() - start >= distinct * 100_000_000L ? 0 : 1;
        Threads.runAll(tasks);
        return new int[] {loads.get(), sum.get() / 2, parallel};
    }
}
"""),
  ["""
class Loader:
    def __init__(self):
        pass

    def get(self, key, load):
        return load()
""", """
type Loader struct {
}

func NewLoader() *Loader { return &Loader{} }

func (l *Loader) Get(key string, load func() int) int { return load() }
""", """
import java.util.function.*;

class Loader {
    int get(String key, Supplier<Integer> load) {
        return load.get();
    }
}
"""],
  ["Store a placeholder for an in-progress load, not just finished values.", "Hold the lock only to find or create the placeholder, never while loading."],
  "Store a future per key. The lock protects only the map, so different keys load in parallel. This is the fix for a cache stampede. Raise the failure case: if the load throws, fail the waiters and remove the entry so a later call can retry.")

# ------------------------------------------------------------ h2o
T("building-h2o", "Building H2O", "medium", """
Hydrogen threads call `hydrogen(release)` and oxygen threads call `oxygen(release)` on one `H2O`. Threads must pass in
groups of two hydrogens and one oxygen: all three `release` calls of a group happen before any of the next group's.

The driver returns how many consecutive groups of three were valid molecules.
""", fn("run_h2o", [("molecules", I)], I),
  [([1], 1), ([3], 3)], [([8],), ([12],)],
  """
  import threading

  class H2O:
      def __init__(self):
          self.h, self.o = threading.Semaphore(2), threading.Semaphore(1)
          self.barrier = threading.Barrier(3)

      def hydrogen(self, release):
          with self.h:
              self.barrier.wait()
              release()

      def oxygen(self, release):
          with self.o:
              self.barrier.wait()
              release()
  """,
  """
  type H2O struct {
  	h, o         chan struct{}
  	mu           sync.Mutex
  	cond         *sync.Cond
  	waiting, gen int
  }

  func NewH2O() *H2O {
  	w := &H2O{h: make(chan struct{}, 2), o: make(chan struct{}, 1)}
  	w.cond = sync.NewCond(&w.mu)
  	return w
  }

  func (w *H2O) barrier() {
  	w.mu.Lock()
  	defer w.mu.Unlock()
  	gen := w.gen
  	w.waiting++
  	if w.waiting == 3 {
  		w.waiting = 0
  		w.gen++
  		w.cond.Broadcast()
  		return
  	}
  	for gen == w.gen {
  		w.cond.Wait()
  	}
  }

  func (w *H2O) Hydrogen(release func()) {
  	w.h <- struct{}{}
  	defer func() { <-w.h }()
  	w.barrier()
  	release()
  }

  func (w *H2O) Oxygen(release func()) {
  	w.o <- struct{}{}
  	defer func() { <-w.o }()
  	w.barrier()
  	release()
  }
  """,
  """
  import java.util.concurrent.*;

  class H2O {
      private final Semaphore h = new Semaphore(2), o = new Semaphore(1);
      private final CyclicBarrier barrier = new CyclicBarrier(3);

      void hydrogen(Runnable release) throws Exception {
          h.acquire();
          try {
              barrier.await();
              release.run();
          } finally {
              h.release();
          }
      }

      void oxygen(Runnable release) throws Exception {
          o.acquire();
          try {
              barrier.await();
              release.run();
          } finally {
              o.release();
          }
      }
  }
  """,
  ("""
class Solution:
    def run_h2o(self, molecules):
        water, out, lock = H2O(), [], threading.Lock()
        def say(c):
            def release():
                time.sleep(0.001)
                with lock:
                    out.append(c)
            return release
        jobs = [lambda: water.hydrogen(say("H"))] * (2 * molecules) + [lambda: water.oxygen(say("O"))] * molecules
        if not _run(jobs):
            return -1
        return sum(sorted(out[i:i + 3]) == ["H", "H", "O"] for i in range(0, len(out), 3))
""", """
func run_h2o(molecules int) int {
	water := NewH2O()
	var mu sync.Mutex
	out := []byte{}
	say := func(c byte) func() {
		return func() { time.Sleep(time.Millisecond); mu.Lock(); out = append(out, c); mu.Unlock() }
	}
	fs := []func(){}
	for i := 0; i < 2*molecules; i++ {
		fs = append(fs, func() { water.Hydrogen(say('H')) })
	}
	for i := 0; i < molecules; i++ {
		fs = append(fs, func() { water.Oxygen(say('O')) })
	}
	if !runAll(fs) {
		return -1
	}
	valid := 0
	for i := 0; i+2 < len(out); i += 3 {
		o := 0
		for _, c := range out[i : i+3] {
			if c == 'O' {
				o++
			}
		}
		if o == 1 {
			valid++
		}
	}
	return valid
}
""", """
class Solution {
    public int run_h2o(int molecules) throws Exception {
        H2O water = new H2O();
        StringBuffer out = new StringBuffer();
        java.util.function.Function<String, Runnable> say = c -> () -> {
            try { Thread.sleep(1); } catch (InterruptedException e) { throw new RuntimeException(e); }
            out.append(c);
        };
        List<Task> tasks = new ArrayList<>();
        for (int i = 0; i < 2 * molecules; i++) tasks.add(() -> water.hydrogen(say.apply("H")));
        for (int i = 0; i < molecules; i++) tasks.add(() -> water.oxygen(say.apply("O")));
        if (!Threads.runAll(tasks)) return -1;
        int valid = 0;
        for (int i = 0; i + 2 < out.length(); i += 3)
            if (out.substring(i, i + 3).chars().filter(c -> c == 'O').count() == 1) valid++;
        return valid;
    }
}
"""),
  ["""
class H2O:
    def __init__(self):
        pass

    def hydrogen(self, release):
        release()

    def oxygen(self, release):
        release()
""", """
type H2O struct {
}

func NewH2O() *H2O { return &H2O{} }

func (w *H2O) Hydrogen(release func()) { release() }
func (w *H2O) Oxygen(release func())   { release() }
""", """
class H2O {
    void hydrogen(Runnable release) throws Exception { release.run(); }
    void oxygen(Runnable release) throws Exception { release.run(); }
}
"""],
  ["Two ideas: limit who may enter, then make the three wait for each other.", "Semaphores for the ratio, a barrier of three for the grouping."],
  "Semaphores enforce the ratio (two H, one O may be in the group) and a reusable barrier makes the three leave together. Permits are returned only after `release`, which keeps the next group from overtaking.")

# ------------------------------------------------------------ dining philosophers
T("dining-philosophers", "Dining Philosophers", "medium", """
Five philosophers (0–4) sit around a table with one fork between each pair. `eat(p, meal)` must call `meal()` while
philosopher `p` holds both neighbouring forks. It must never deadlock.

The driver returns `[meals_eaten, times_neighbours_ate_together]`.
""", fn("run_table", [("meals", I)], IA),
  [([1], [5, 0]), ([10], [50, 0])], [([50],), ([200],)],
  """
  import threading

  class Table:
      def __init__(self):
          self.forks = [threading.Lock() for _ in range(5)]

      def eat(self, p, meal):
          first, second = sorted((p, (p + 1) % 5))
          with self.forks[first], self.forks[second]:
              meal()
  """,
  """
  type Table struct{ forks [5]sync.Mutex }

  func NewTable() *Table { return &Table{} }

  func (t *Table) Eat(p int, meal func()) {
  	first, second := p, (p+1)%5
  	if first > second {
  		first, second = second, first
  	}
  	t.forks[first].Lock()
  	defer t.forks[first].Unlock()
  	t.forks[second].Lock()
  	defer t.forks[second].Unlock()
  	meal()
  }
  """,
  """
  import java.util.concurrent.locks.*;

  class Table {
      private final ReentrantLock[] forks = new ReentrantLock[5];

      Table() {
          for (int i = 0; i < 5; i++) forks[i] = new ReentrantLock();
      }

      void eat(int p, Runnable meal) {
          int first = Math.min(p, (p + 1) % 5), second = Math.max(p, (p + 1) % 5);
          forks[first].lock();
          forks[second].lock();
          try {
              meal.run();
          } finally {
              forks[second].unlock();
              forks[first].unlock();
          }
      }
  }
  """,
  ("""
class Solution:
    def run_table(self, meals):
        table, lock = Table(), threading.Lock()
        eating, eaten, clashes = [False] * 5, [], []
        def meal(p):
            with lock:
                if eating[(p - 1) % 5] or eating[(p + 1) % 5]:
                    clashes.append(p)
                eating[p] = True
            time.sleep(0)
            with lock:
                eating[p] = False
                eaten.append(p)
        def dine(p):
            for _ in range(meals):
                table.eat(p, lambda: meal(p))
        if not _run([lambda p=p: dine(p) for p in range(5)]):
            return [-1]
        return [len(eaten), len(clashes)]
""", """
func run_table(meals int) []int {
	table := NewTable()
	var mu sync.Mutex
	eating := [5]bool{}
	eaten, clashes := 0, 0
	fs := []func(){}
	for p := 0; p < 5; p++ {
		fs = append(fs, func() {
			for i := 0; i < meals; i++ {
				table.Eat(p, func() {
					mu.Lock()
					if eating[(p+4)%5] || eating[(p+1)%5] {
						clashes++
					}
					eating[p] = true
					mu.Unlock()
					time.Sleep(time.Microsecond)
					mu.Lock()
					eating[p] = false
					eaten++
					mu.Unlock()
				})
			}
		})
	}
	if !runAll(fs) {
		return []int{-1}
	}
	return []int{eaten, clashes}
}
""", """
class Solution {
    public int[] run_table(int meals) throws Exception {
        Table table = new Table();
        Object lock = new Object();
        boolean[] eating = new boolean[5];
        int[] count = new int[2];
        List<Task> tasks = new ArrayList<>();
        for (int i = 0; i < 5; i++) {
            int p = i;
            tasks.add(() -> {
                for (int k = 0; k < meals; k++) {
                    table.eat(p, () -> {
                        synchronized (lock) {
                            if (eating[(p + 4) % 5] || eating[(p + 1) % 5]) count[1]++;
                            eating[p] = true;
                        }
                        Thread.yield();
                        synchronized (lock) {
                            eating[p] = false;
                            count[0]++;
                        }
                    });
                }
            });
        }
        return Threads.runAll(tasks) ? count : new int[] {-1};
    }
}
"""),
  ["""
class Table:
    def __init__(self):
        pass

    def eat(self, p, meal):
        meal()
""", """
type Table struct {
}

func NewTable() *Table { return &Table{} }

func (t *Table) Eat(p int, meal func()) { meal() }
""", """
class Table {
    void eat(int p, Runnable meal) {
        meal.run();
    }
}
"""],
  ["Deadlock needs a cycle of waiting. Break the cycle.", "Always lock the lower-numbered fork first."],
  "A global lock order removes the circular wait, one of the four conditions for deadlock. Alternatives: admit at most four to the table with a semaphore, or try-lock and back off (which needs care to avoid livelock).")
