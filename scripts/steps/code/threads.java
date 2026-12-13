import java.util.concurrent.*;
import java.util.stream.*;

public class Main {
    public static void main(String[] args) throws Exception {
        long start = System.nanoTime();
        // Virtual threads (Java 21): cheap enough to use one per task.
        try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
            var futures = IntStream.range(0, 1000).mapToObj(i -> pool.submit(() -> {
                Thread.sleep(200);
                return i;
            })).toList();
            long sum = 0;
            for (var f : futures) sum += f.get();
            System.out.println("sum of results: " + sum);
        }
        System.out.printf("1000 waits of 200 ms took %d ms%n", (System.nanoTime() - start) / 1_000_000);
    }
}
