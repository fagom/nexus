// %% [lab] 45 | A circuit breaker
// %%
import java.util.concurrent.Semaphore;

class Main {
    public static void main(String[] args) {
        var bulkhead = new Semaphore(2);
        for (int i = 1; i <= 4; i++) System.out.println("request " + i + (bulkhead.tryAcquire() ? " admitted" : " shed"));
    }
}
// %% [task] Three states
// `Breaker(int threshold, long openMillis, LongSupplier clock)`. `<T> T call(Supplier<T>)`: after
// `threshold` consecutive failures it opens, and calls throw `Open` without running. Once `openMillis`
// have passed, exactly one trial call runs: success closes the breaker, failure opens it again.
// Success while closed resets the failure count.
// %% [starter]
import java.util.function.*;

class Open extends RuntimeException {}

class Breaker {
    Breaker(int threshold, long openMillis, LongSupplier clock) {}

    <T> T call(Supplier<T> action) { return action.get(); }
}
// %% [hint]
// Track `failures`, `openedAt` and a `trial` flag.
// %% [solution]
import java.util.function.*;

class Open extends RuntimeException {}

class Breaker {
    private final int threshold;
    private final long openMillis;
    private final LongSupplier clock;
    private int failures;
    private boolean open, trial;
    private long openedAt;

    Breaker(int threshold, long openMillis, LongSupplier clock) {
        this.threshold = threshold;
        this.openMillis = openMillis;
        this.clock = clock;
    }

    <T> T call(Supplier<T> action) {
        boolean probing = false;
        synchronized (this) {
            if (open) {
                if (trial || clock.getAsLong() - openedAt < openMillis) throw new Open();
                trial = probing = true;
            }
        }
        try {
            T result = action.get();
            synchronized (this) {
                failures = 0;
                open = false;
                if (probing) trial = false;
            }
            return result;
        } catch (RuntimeException e) {
            synchronized (this) {
                if (probing || ++failures >= threshold) {
                    open = true;
                    openedAt = clock.getAsLong();
                }
                if (probing) trial = false;
            }
            throw e;
        }
    }
}
// %% [check]
import java.util.function.Supplier;

class Check {
    static long now;
    static int ran;

    static String run(Breaker b, boolean fail) {
        try {
            return b.call(() -> {
                ran++;
                if (fail) throw new IllegalStateException();
                return "ok";
            });
        } catch (Open e) {
            return "open";
        } catch (IllegalStateException e) {
            return "failed";
        }
    }

    public static void main(String[] args) {
        var b = new Breaker(3, 1000, () -> now);
        run(b, true); run(b, true); run(b, false); run(b, true); run(b, true);
        Expect.equal("ok", run(b, false), "a success resets the count");
        run(b, true); run(b, true); run(b, true);
        ran = 0;
        Expect.equal("open", run(b, false), "open after three in a row");
        Expect.equal(0, ran, "an open breaker does not call the dependency");
        now = 1000;
        Expect.equal("failed", run(b, true), "one trial call");
        Expect.equal("open", run(b, false), "a failed trial opens it again");
        now = 2000;
        String inner = b.call(() -> run(b, false));
        Expect.equal("open", inner, "only one trial at a time");
        Expect.equal("ok", run(b, false), "closed after a successful trial");
    }
}
