import java.util.concurrent.*;

public class Main {
    static CompletableFuture<Integer> fetch(int id, ScheduledExecutorService timer) {
        var f = new CompletableFuture<Integer>();
        timer.schedule(() -> f.complete(id), 50, TimeUnit.MILLISECONDS);   // no thread waits
        return f;
    }

    public static void main(String[] args) throws Exception {
        var timer = Executors.newSingleThreadScheduledExecutor();
        long start = System.nanoTime();
        var all = java.util.stream.IntStream.range(0, 100).mapToObj(i -> fetch(i, timer)).toList();
        CompletableFuture.allOf(all.toArray(CompletableFuture[]::new)).join();
        int sum = all.stream().mapToInt(CompletableFuture::join).sum();
        System.out.println("sum " + sum + " in " + (System.nanoTime() - start) / 1_000_000 + " ms");

        var slow = new CompletableFuture<String>().orTimeout(100, TimeUnit.MILLISECONDS)
                .exceptionally(e -> "slow call timed out");
        System.out.println(slow.join());
        timer.shutdown();
    }
}
