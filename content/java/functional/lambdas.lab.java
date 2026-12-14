// %% [lab] 25 | Functions as values
// %%
import java.util.function.*;

class Main {
    public static void main(String[] args) {
        Function<Integer, Integer> twice = x -> x * 2;
        Function<Integer, Integer> inc = x -> x + 1;
        System.out.println(twice.andThen(inc).apply(5) + " " + twice.compose(inc).apply(5));
        Predicate<String> empty = String::isEmpty;
        System.out.println(empty.negate().test("a"));
    }
}
// %% [task] Memoise a supplier
// Write `Lazy.of(Supplier<T>)` returning a `Supplier<T>` that calls the original at most once, even if
// it returns null, and only when first asked. If it throws, nothing is cached and the next call tries
// again. It must be safe to call from many threads.
// %% [starter]
import java.util.function.Supplier;

class Lazy {
    static <T> Supplier<T> of(Supplier<T> source) {
        return source;
    }
}
// %% [hint]
// A small class with a `boolean done`, a value and a `synchronized get()`.
// %% [solution]
import java.util.function.Supplier;

class Lazy {
    static <T> Supplier<T> of(Supplier<T> source) {
        return new Supplier<T>() {
            private boolean done;
            private T value;

            public synchronized T get() {
                if (!done) {
                    value = source.get();
                    done = true;
                }
                return value;
            }
        };
    }
}
// %% [check]
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.Supplier;

class Check {
    public static void main(String[] args) throws Exception {
        var calls = new AtomicInteger();
        Supplier<String> lazy = Lazy.of(() -> {
            if (calls.incrementAndGet() == 1) throw new IllegalStateException("not yet");
            try { Thread.sleep(5); } catch (InterruptedException e) { }
            return null;
        });
        Expect.equal(0, calls.get(), "nothing runs until asked");
        try {
            lazy.get();
            Expect.that(false, "the first failure must reach the caller");
        } catch (IllegalStateException expected) { }
        try (var pool = Executors.newFixedThreadPool(8)) {
            for (int i = 0; i < 40; i++) pool.submit(lazy::get);
        }
        lazy.get();
        Expect.equal(2, calls.get(), "one failure, then exactly one successful call");
    }
}
