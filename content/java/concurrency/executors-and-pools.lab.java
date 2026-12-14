// %% [lab] 35 | A pool under pressure
// %%
import java.util.concurrent.*;

class Main {
    public static void main(String[] args) throws Exception {
        var pool = new ThreadPoolExecutor(2, 2, 0, TimeUnit.SECONDS, new ArrayBlockingQueue<>(2));
        int accepted = 0, rejected = 0;
        for (int i = 0; i < 10; i++) {
            try {
                pool.submit(() -> { try { Thread.sleep(50); } catch (InterruptedException e) { } });
                accepted++;
            } catch (RejectedExecutionException e) {
                rejected++;
            }
        }
        System.out.println("accepted " + accepted + ", rejected " + rejected);
        pool.shutdown();
    }
}
// %% [task] Shed load
// Write `Server(int threads, int queue)` with `boolean offer(Runnable task)` returning false, without
// blocking, when all threads are busy and the queue is full, and `void close()` that runs everything
// already accepted before returning.
// %% [starter]
import java.util.concurrent.*;

class Server {
    private final ExecutorService pool;

    Server(int threads, int queue) { pool = Executors.newFixedThreadPool(threads); }

    boolean offer(Runnable task) {
        pool.execute(task);
        return true;
    }

    void close() { pool.shutdownNow(); }
}
// %% [solution]
import java.util.concurrent.*;

class Server {
    private final ThreadPoolExecutor pool;

    Server(int threads, int queue) {
        pool = new ThreadPoolExecutor(threads, threads, 0, TimeUnit.SECONDS, new ArrayBlockingQueue<>(queue));
    }

    boolean offer(Runnable task) {
        try {
            pool.execute(task);
            return true;
        } catch (RejectedExecutionException e) {
            return false;
        }
    }

    void close() { pool.close(); }
}
// %% [check]
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class Check {
    public static void main(String[] args) throws Exception {
        var server = new Server(2, 3);
        var release = new CountDownLatch(1);
        var ran = new AtomicInteger();
        Runnable task = () -> {
            try { release.await(); } catch (InterruptedException e) { return; }
            ran.incrementAndGet();
        };
        int accepted = 0;
        for (int i = 0; i < 12; i++) if (server.offer(task)) accepted++;
        Expect.equal(5, accepted, "2 running plus 3 queued");
        release.countDown();
        server.close();
        Expect.equal(5, ran.get(), "every accepted task runs before close returns");
        Expect.that(!server.offer(task), "no new work after close");
    }
}
