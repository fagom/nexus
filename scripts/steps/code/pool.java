import java.util.*;
import java.util.concurrent.*;

public class Main {
    public static void main(String[] args) throws Exception {
        // Bounded pool and bounded queue; when both are full the caller runs the task (backpressure).
        var pool = new ThreadPoolExecutor(5, 5, 0, TimeUnit.SECONDS, new ArrayBlockingQueue<>(10),
                new ThreadPoolExecutor.CallerRunsPolicy());
        List<Future<Integer>> futures = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            int id = i;
            futures.add(pool.submit(() -> {
                Thread.sleep(50);
                if (id == 7) throw new IllegalStateException("bad record 7");
                return id * 10;
            }));
        }
        int total = 0;
        List<String> failures = new ArrayList<>();
        for (var f : futures) {
            try { total += f.get(); }
            catch (ExecutionException e) { failures.add(e.getCause().getMessage()); }
        }
        pool.shutdown();
        System.out.println("total " + total + " failures " + failures);
    }
}
