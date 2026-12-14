// %% [lab] 40 | One load for many callers
// %%
import java.util.concurrent.*;

class Main {
    public static void main(String[] args) {
        var cache = new ConcurrentHashMap<String, String>();
        for (int i = 0; i < 3; i++) cache.computeIfAbsent("k", k -> { System.out.println("loading " + k); return "v"; });
    }
}
// %% [task] A loading cache with expiry
// `Cache<V>(long ttlMillis, LongSupplier clock, Function<String, V> loader)` with `V get(String key)`.
// Concurrent misses for one key call the loader once and all receive the result; different keys load
// in parallel. Entries expire `ttlMillis` after loading. A failed load is not cached.
// %% [starter]
import java.util.*;
import java.util.function.*;

class Cache<V> {
    private final Map<String, V> values = new HashMap<>();
    private final Function<String, V> loader;

    Cache(long ttlMillis, LongSupplier clock, Function<String, V> loader) { this.loader = loader; }

    V get(String key) {
        if (!values.containsKey(key)) values.put(key, loader.apply(key));
        return values.get(key);
    }
}
// %% [hint]
// `ConcurrentHashMap<String, CompletableFuture<Entry>>`: the thread that wins `putIfAbsent` loads; others `join`.
// %% [solution]
import java.util.concurrent.*;
import java.util.function.*;

class Cache<V> {
    private record Entry<V>(V value, long expires) {}

    private final ConcurrentHashMap<String, CompletableFuture<Entry<V>>> slots = new ConcurrentHashMap<>();
    private final long ttl;
    private final LongSupplier clock;
    private final Function<String, V> loader;

    Cache(long ttlMillis, LongSupplier clock, Function<String, V> loader) {
        this.ttl = ttlMillis;
        this.clock = clock;
        this.loader = loader;
    }

    V get(String key) {
        while (true) {
            var slot = slots.get(key);
            if (slot == null) {
                var mine = new CompletableFuture<Entry<V>>();
                if (slots.putIfAbsent(key, mine) != null) continue;
                try {
                    V value = loader.apply(key);
                    mine.complete(new Entry<>(value, clock.getAsLong() + ttl));
                    return value;
                } catch (RuntimeException e) {
                    slots.remove(key, mine);
                    mine.completeExceptionally(e);
                    throw e;
                }
            }
            var entry = slot.join();
            if (clock.getAsLong() < entry.expires()) return entry.value();
            slots.remove(key, slot);
        }
    }
}
// %% [check]
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class Check {
    public static void main(String[] args) throws Exception {
        var loads = new AtomicInteger();
        var now = new AtomicLong();
        var both = new CountDownLatch(2);
        var cache = new Cache<String>(100, now::get, key -> {
            loads.incrementAndGet();
            if (key.equals("bad")) throw new IllegalStateException();
            both.countDown();
            try {
                if (!both.await(2, TimeUnit.SECONDS)) throw new AssertionError("different keys must load in parallel");
            } catch (InterruptedException e) { }
            return "v-" + key;
        });
        try (var pool = Executors.newFixedThreadPool(16)) {
            var futures = new java.util.ArrayList<Future<String>>();
            for (int i = 0; i < 16; i++) { var k = i % 2 == 0 ? "a" : "b"; futures.add(pool.submit(() -> cache.get(k))); }
            for (var f : futures) Expect.that(f.get().startsWith("v-"), "everyone gets a value");
        }
        Expect.equal(2, loads.get(), "one load per key");
        now.set(99);
        cache.get("a");
        Expect.equal(2, loads.get(), "still fresh");
        now.set(100);
        cache.get("a");
        Expect.equal(3, loads.get(), "expired");
        for (int i = 0; i < 2; i++) {
            try { cache.get("bad"); } catch (IllegalStateException expected) { }
        }
        Expect.equal(5, loads.get(), "failures are not cached");
    }
}
