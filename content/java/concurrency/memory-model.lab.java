// %% [lab] 35 | See a race, then fix it
// %%
class Main {
    static int plain;
    static volatile int vol;

    public static void main(String[] args) throws Exception {
        Runnable r = () -> {
            for (int i = 0; i < 200_000; i++) {
                plain++;
                vol++;
            }
        };
        var a = new Thread(r);
        var b = new Thread(r);
        a.start(); b.start(); a.join(); b.join();
        System.out.println("expected 400000, plain=" + plain + " volatile=" + vol);
    }
}
// %% [task] A counter and a lazy singleton
// Make `Metrics` thread-safe: `increment(name)` and `long get(name)` must never lose an update, and
// `Metrics.instance()` must create exactly one object even when many threads ask at once.
// %% [starter]
import java.util.*;

class Metrics {
    private static Metrics shared;
    static int created;
    private final Map<String, Long> counts = new HashMap<>();

    private Metrics() {
        Thread.yield();
        created++;
    }

    static Metrics instance() {
        if (shared == null) shared = new Metrics();
        return shared;
    }

    void increment(String name) {
        long current = get(name);
        Thread.yield();
        counts.put(name, current + 1);
    }
    long get(String name) { return counts.getOrDefault(name, 0L); }
}
// %% [hint]
// A static holder class initialises lazily and safely. `ConcurrentHashMap.merge` is atomic.
// %% [solution]
import java.util.*;
import java.util.concurrent.*;

class Metrics {
    static int created;
    private final Map<String, Long> counts = new ConcurrentHashMap<>();

    private Metrics() {
        Thread.yield();
        created++;
    }

    private static final class Holder {
        static final Metrics INSTANCE = new Metrics();
    }

    static Metrics instance() { return Holder.INSTANCE; }

    void increment(String name) { counts.merge(name, 1L, Long::sum); }
    long get(String name) { return counts.getOrDefault(name, 0L); }
}
// %% [check]
import java.util.*;
import java.util.concurrent.*;

class Check {
    public static void main(String[] args) throws Exception {
        var start = new CountDownLatch(1);
        var seen = ConcurrentHashMap.newKeySet();
        var threads = new ArrayList<Thread>();
        for (int t = 0; t < 16; t++) {
            var thread = new Thread(() -> {
                try { start.await(); } catch (InterruptedException e) { return; }
                var m = Metrics.instance();
                seen.add(System.identityHashCode(m));
                for (int i = 0; i < 20_000; i++) m.increment("k" + (i % 4));
            });
            threads.add(thread);
            thread.start();
        }
        start.countDown();
        for (var t : threads) t.join();
        Expect.equal(1, Metrics.created, "one instance");
        Expect.equal(1, seen.size(), "everyone gets the same one");
        for (int k = 0; k < 4; k++) Expect.equal(80_000L, Metrics.instance().get("k" + k), "no lost updates");
    }
}
