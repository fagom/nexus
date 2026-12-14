// %% [lab] 35 | Ten thousand waiting tasks
// %%
import java.time.Duration;
import java.util.concurrent.*;

class Main {
    public static void main(String[] args) {
        long start = System.nanoTime();
        try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 10_000; i++) pool.submit(() -> { Thread.sleep(Duration.ofMillis(200)); return 1; });
        }
        System.out.println("10,000 tasks sleeping 200 ms each took " + (System.nanoTime() - start) / 1_000_000 + " ms");
    }
}
// %% [task] Bounded fan-out
// Write `Fetcher.all(ids, fetch, limit)`: call `fetch` for every id concurrently on virtual threads,
// with at most `limit` calls in progress, and return results in the order of the ids. If any call
// throws, the method throws.
// %% [starter]
import java.util.*;
import java.util.function.Function;

class Fetcher {
    static List<String> all(List<Integer> ids, Function<Integer, String> fetch, int limit) throws Exception {
        return ids.stream().map(fetch).toList();
    }
}
// %% [hint]
// A `Semaphore(limit)`: acquire, call, release in `finally`. Collect futures, then `get` each in order.
// %% [solution]
import java.util.*;
import java.util.concurrent.*;
import java.util.function.Function;

class Fetcher {
    static List<String> all(List<Integer> ids, Function<Integer, String> fetch, int limit) throws Exception {
        var permits = new Semaphore(limit);
        try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
            var futures = ids.stream().map(id -> pool.submit(() -> {
                permits.acquire();
                try {
                    return fetch.apply(id);
                } finally {
                    permits.release();
                }
            })).toList();
            var out = new ArrayList<String>();
            for (var f : futures) out.add(f.get());
            return out;
        }
    }
}
// %% [check]
import java.util.*;
import java.util.concurrent.atomic.*;
import java.util.stream.IntStream;

class Check {
    public static void main(String[] args) throws Exception {
        var running = new AtomicInteger();
        var peak = new AtomicInteger();
        var ids = IntStream.range(0, 100).boxed().toList();
        long start = System.nanoTime();
        var out = Fetcher.all(ids, id -> {
            peak.accumulateAndGet(running.incrementAndGet(), Math::max);
            try { Thread.sleep(50); } catch (InterruptedException e) { }
            running.decrementAndGet();
            return "r" + id;
        }, 20);
        long millis = (System.nanoTime() - start) / 1_000_000;
        Expect.equal(ids.stream().map(i -> "r" + i).toList(), out, "results in order");
        Expect.that(peak.get() <= 20, "no more than 20 at once, saw " + peak.get());
        Expect.that(peak.get() > 1 && millis < 2500, "the calls must overlap, took " + millis + " ms");
        try {
            Fetcher.all(List.of(1), id -> { throw new IllegalStateException("x"); }, 2);
            Expect.that(false, "a failed call must surface");
        } catch (Exception expected) { }
    }
}
