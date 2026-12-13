import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

public class Main {
    public static void main(String[] args) throws Exception {
        var max = new AtomicInteger();
        var hits = new LongAdder();                         // many cells: less contention than one atomic
        var seen = new ConcurrentHashMap<String, Integer>();
        try (var pool = Executors.newFixedThreadPool(8)) {
            for (int i = 0; i < 8000; i++) {
                int v = i;
                pool.submit(() -> {
                    int cur;
                    do { cur = max.get(); } while (v > cur && !max.compareAndSet(cur, v));
                    hits.increment();
                    seen.merge("key" + (v % 4), 1, Integer::sum);   // atomic per key
                });
            }
        }
        System.out.println("max " + max.get() + ", hits " + hits.sum() + ", per key " + new java.util.TreeMap<>(seen));
    }
}
