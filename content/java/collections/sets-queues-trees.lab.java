// %% [lab] 30 | Heaps and ordered maps
// %%
import java.util.*;

class Main {
    public static void main(String[] args) {
        var heap = new PriorityQueue<>(List.of(5, 1, 4, 2));
        System.out.println("iteration: " + heap + "  first out: " + heap.peek());
        var prices = new TreeMap<>(Map.of(100, "basic", 500, "pro", 2000, "team"));
        System.out.println(prices.floorEntry(700) + " " + prices.ceilingKey(700) + " " + prices.headMap(500));
    }
}
// %% [task] Sliding-window rate limiter
// Write `Limiter(int max, long windowMillis)` with `boolean allow(String user, long nowMillis)`: allow
// at most `max` requests per user in any window of that length (a request exactly `windowMillis` old
// no longer counts). Times never go backwards. Rejected requests do not count.
// %% [starter]
import java.util.*;

class Limiter {
    private final int max;
    private final long window;
    private final Map<String, Integer> counts = new HashMap<>();

    Limiter(int max, long windowMillis) { this.max = max; this.window = windowMillis; }

    boolean allow(String user, long now) {
        return counts.merge(user, 1, Integer::sum) <= max;
    }
}
// %% [hint]
// One `ArrayDeque<Long>` per user; drop old timestamps from the front.
// %% [solution]
import java.util.*;

class Limiter {
    private final int max;
    private final long window;
    private final Map<String, Deque<Long>> seen = new HashMap<>();

    Limiter(int max, long windowMillis) { this.max = max; this.window = windowMillis; }

    boolean allow(String user, long now) {
        var times = seen.computeIfAbsent(user, u -> new ArrayDeque<>());
        while (!times.isEmpty() && times.peekFirst() <= now - window) times.pollFirst();
        if (times.size() >= max) return false;
        times.addLast(now);
        return true;
    }
}
// %% [check]
class Check {
    public static void main(String[] args) {
        var limit = new Limiter(2, 1000);
        Expect.that(limit.allow("a", 0) && limit.allow("a", 400), "first two allowed");
        Expect.that(!limit.allow("a", 999), "third within the window is rejected");
        Expect.that(limit.allow("b", 999), "users are counted separately");
        Expect.that(limit.allow("a", 1000), "the request at 0 has expired");
        Expect.that(!limit.allow("a", 1399), "the one at 400 still counts");
        Expect.that(limit.allow("a", 1400), "and now it has expired");
    }
}
