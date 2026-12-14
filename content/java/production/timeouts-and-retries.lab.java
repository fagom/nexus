// %% [lab] 45 | Retry without a storm
// %%
import java.util.Random;

class Main {
    public static void main(String[] args) {
        var random = new Random(1);
        for (int attempt = 1; attempt <= 5; attempt++) {
            long ceiling = Math.min(2000, 100L << (attempt - 1));
            System.out.println("attempt " + attempt + ": wait " + random.nextLong(ceiling + 1) + " ms of up to " + ceiling);
        }
    }
}
// %% [task] Backoff and a retry budget
// `Retrier(int maxAttempts, long baseMillis, long capMillis, Sleeper sleeper, LongUnaryOperator random)`.
// `call(Supplier<T>)` retries on `Transient` only. Before retry *n* (1-based) it sleeps
// `random.applyAsLong(min(cap, base * 2^(n-1)))`. A shared **budget** also applies: a retry is allowed
// only while retries so far are below 10% of calls so far, plus a floor of 3 retries.
// %% [starter]
import java.util.function.*;

class Transient extends RuntimeException {}
interface Sleeper { void sleep(long millis); }

class Retrier {
    private final int maxAttempts;

    Retrier(int maxAttempts, long baseMillis, long capMillis, Sleeper sleeper, LongUnaryOperator random) {
        this.maxAttempts = maxAttempts;
    }

    <T> T call(Supplier<T> action) {
        while (true) {
            try {
                return action.get();
            } catch (Exception e) { }
        }
    }
}
// %% [hint]
// Keep `calls` and `retries` counters. Allow a retry while `retries < 3 + calls / 10`.
// %% [solution]
import java.util.function.*;

class Transient extends RuntimeException {}
interface Sleeper { void sleep(long millis); }

class Retrier {
    private final int maxAttempts;
    private final long base, cap;
    private final Sleeper sleeper;
    private final LongUnaryOperator random;
    private long calls, retries;

    Retrier(int maxAttempts, long baseMillis, long capMillis, Sleeper sleeper, LongUnaryOperator random) {
        this.maxAttempts = maxAttempts;
        this.base = baseMillis;
        this.cap = capMillis;
        this.sleeper = sleeper;
        this.random = random;
    }

    <T> T call(Supplier<T> action) {
        calls++;
        for (int attempt = 1; ; attempt++) {
            try {
                return action.get();
            } catch (Transient e) {
                if (attempt >= maxAttempts || retries >= 3 + calls / 10) throw e;
                retries++;
                sleeper.sleep(random.applyAsLong(Math.min(cap, base << Math.min(attempt - 1, 30))));
            }
        }
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var sleeps = new ArrayList<Long>();
        var r = new Retrier(5, 100, 300, sleeps::add, ceiling -> ceiling);
        var n = new int[1];
        Expect.equal("ok", r.call(() -> { if (++n[0] < 4) throw new Transient(); return "ok"; }), "succeeds on the 4th try");
        Expect.equal(List.of(100L, 200L, 300L), sleeps, "exponential, capped");
        sleeps.clear();
        try {
            r.call(() -> { throw new Transient(); });
            Expect.that(false, "must give up");
        } catch (Transient expected) { }
        Expect.equal(0, sleeps.size(), "the budget of 3 retries is already spent");
        for (int i = 0; i < 100; i++) r.call(() -> 1);
        n[0] = 0;
        Expect.equal("ok", r.call(() -> { if (++n[0] < 3) throw new Transient(); return "ok"; }), "more traffic earns more budget");
        var other = new int[1];
        try {
            r.call(() -> { other[0]++; throw new IllegalStateException("bad request"); });
        } catch (IllegalStateException expected) { }
        Expect.equal(1, other[0], "do not retry other errors");
    }
}
