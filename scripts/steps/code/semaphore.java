import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

public class Main {
    public static void main(String[] args) throws Exception {
        var permits = new Semaphore(3);
        var barrier = new CyclicBarrier(5);
        var active = new AtomicInteger();
        var peak = new AtomicInteger();
        try (var pool = Executors.newFixedThreadPool(5)) {
            for (int i = 0; i < 5; i++) pool.submit(() -> {
                barrier.await();
                for (int k = 0; k < 3; k++) {
                    permits.acquire();
                    try {
                        peak.accumulateAndGet(active.incrementAndGet(), Math::max);
                        Thread.sleep(20);
                        active.decrementAndGet();
                    } finally {
                        permits.release();
                    }
                }
                return null;
            });
        }
        System.out.println("peak concurrent queries: " + peak.get());
    }
}
