// %% [lab] 35 | Fan out with a deadline
// %%
import java.util.concurrent.*;

class Main {
    static CompletableFuture<String> slow(String value, int millis) {
        return CompletableFuture.supplyAsync(() -> value, CompletableFuture.delayedExecutor(millis, TimeUnit.MILLISECONDS));
    }

    public static void main(String[] args) {
        long start = System.nanoTime();
        var both = slow("a", 200).thenCombine(slow("b", 200), (x, y) -> x + y);
        System.out.println(both.join() + " in about " + (System.nanoTime() - start) / 1_000_000 + " ms, not 400");
    }
}
// %% [task] A page with optional parts
// Write `Page.load(user, orders, ads)` returning `CompletableFuture<String>` of `"user|orders|ads"`.
// The three start immediately. `user` and `orders` are required: their failure fails the page. `ads` is
// optional: if it fails or takes more than 100 ms, use `"none"`.
// %% [starter]
import java.util.concurrent.*;
import java.util.function.Supplier;

class Page {
    static CompletableFuture<String> load(Supplier<String> user, Supplier<String> orders, Supplier<String> ads) {
        return CompletableFuture.supplyAsync(() -> user.get() + "|" + orders.get() + "|" + ads.get());
    }
}
// %% [hint]
// `supplyAsync(ads).completeOnTimeout("none", 100, MILLISECONDS).exceptionally(e -> "none")`.
// %% [solution]
import java.util.concurrent.*;
import java.util.function.Supplier;

class Page {
    private static final ExecutorService IO = Executors.newVirtualThreadPerTaskExecutor();

    static CompletableFuture<String> load(Supplier<String> user, Supplier<String> orders, Supplier<String> ads) {
        var u = CompletableFuture.supplyAsync(user, IO);
        var o = CompletableFuture.supplyAsync(orders, IO);
        var a = CompletableFuture.supplyAsync(ads, IO)
            .completeOnTimeout("none", 100, TimeUnit.MILLISECONDS)
            .exceptionally(e -> "none");
        return u.thenCombine(o, (x, y) -> x + "|" + y).thenCombine(a, (xy, z) -> xy + "|" + z);
    }
}
// %% [check]
import java.util.concurrent.*;
import java.util.function.Supplier;

class Check {
    static Supplier<String> after(int millis, String value) {
        return () -> {
            try { Thread.sleep(millis); } catch (InterruptedException e) { }
            return value;
        };
    }

    /** Answers only once all three calls have started, so calls made one after another fail. */
    static Supplier<String> together(CountDownLatch started, String value) {
        return () -> {
            started.countDown();
            try {
                if (!started.await(2, TimeUnit.SECONDS)) throw new IllegalStateException("one at a time");
            } catch (InterruptedException e) { throw new IllegalStateException(e); }
            return value;
        };
    }

    public static void main(String[] args) {
        Page.load(after(0, "u"), after(0, "o"), after(0, "a")).join(); // warm up before anything is timed
        // Retried: on a busy machine `ads` can time out before it has even started.
        String all = null;
        for (int attempt = 0; attempt < 3 && !"u|o|a".equals(all); attempt++) {
            var started = new CountDownLatch(3);
            Supplier<String> ads = () -> { started.countDown(); return "a"; };
            try {
                all = Page.load(together(started, "u"), together(started, "o"), ads).join();
            } catch (CompletionException e) { }
        }
        Expect.that(all != null, "run the calls at the same time");
        Expect.equal("u|o|a", all, "all three");
        Expect.equal("u|o|none", Page.load(after(0, "u"), after(0, "o"), after(2000, "a")).orTimeout(1, TimeUnit.SECONDS).join(), "slow ads are dropped");
        Expect.equal("u|o|none", Page.load(after(0, "u"), after(0, "o"), () -> { throw new IllegalStateException(); }).join(), "failing ads are dropped");
        try {
            Page.load(after(0, "u"), () -> { throw new IllegalStateException("orders down"); }, after(0, "a")).join();
            Expect.that(false, "a required call failing must fail the page");
        } catch (CompletionException expected) { }
    }
}
