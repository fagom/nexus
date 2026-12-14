// %% [lab] 30 | Build a small hash map
// %%
import java.util.*;

class Main {
    record Bad(int id) {
        @Override public int hashCode() { return 1; }
    }

    static long fill(java.util.function.IntFunction<Object> key) {
        var map = new HashMap<Object, Integer>();
        long start = System.nanoTime();
        for (int i = 0; i < 5_000; i++) map.put(key.apply(i), i);
        return (System.nanoTime() - start) / 1_000_000;
    }

    public static void main(String[] args) {
        System.out.println("good hash: " + fill(i -> i) + " ms");
        System.out.println("all collide: " + fill(Bad::new) + " ms");
    }
}
// %% [task] LRU cache
// Write `Lru<K, V>(int capacity)` with `V get(K)`, `void put(K, V)` and `int size()`. When a put would
// exceed capacity, evict the least recently used entry. Both get and put count as use.
// %% [starter]
import java.util.*;

class Lru<K, V> {
    private final Map<K, V> data = new HashMap<>();
    private final int capacity;

    Lru(int capacity) { this.capacity = capacity; }

    V get(K key) { return data.get(key); }
    void put(K key, V value) { data.put(key, value); }
    int size() { return data.size(); }
}
// %% [hint]
// `LinkedHashMap` with `accessOrder = true` and `removeEldestEntry`.
// %% [solution]
import java.util.*;

class Lru<K, V> {
    private final LinkedHashMap<K, V> data;

    Lru(int capacity) {
        data = new LinkedHashMap<>(16, 0.75f, true) {
            @Override protected boolean removeEldestEntry(Map.Entry<K, V> eldest) { return size() > capacity; }
        };
    }

    V get(K key) { return data.get(key); }
    void put(K key, V value) { data.put(key, value); }
    int size() { return data.size(); }
}
// %% [check]
class Check {
    public static void main(String[] args) {
        var lru = new Lru<String, Integer>(2);
        lru.put("a", 1);
        lru.put("b", 2);
        lru.get("a");
        lru.put("c", 3);
        Expect.equal(null, lru.get("b"), "b was least recently used");
        Expect.equal(1, lru.get("a"), "a was used and stays");
        lru.put("a", 10);
        lru.put("d", 4);
        Expect.equal(10, lru.get("a"), "updating counts as use");
        Expect.equal(2, lru.size(), "never exceed capacity");
    }
}
