// %% [lab] 25 | Wrappers instead of subclasses
// %%
import java.util.*;

class Main {
    static class CountingList extends ArrayList<String> {
        int added;
        @Override public boolean add(String s) { added++; return super.add(s); }
        @Override public boolean addAll(Collection<? extends String> c) { added += c.size(); return super.addAll(c); }
    }

    public static void main(String[] args) {
        var list = new CountingList();
        list.addAll(List.of("a", "b"));
        System.out.println("added=" + list.added + " (right today, only because ArrayList.addAll does not call add)");
    }
}
// %% [task] Retries as a wrapper
// `Sender.send` may throw. Write `RetryingSender(Sender inner, int attempts)`: try up to `attempts`
// times in total, return as soon as one succeeds, and if all fail throw the **last** exception.
// %% [starter]
interface Sender { void send(String message); }

class RetryingSender implements Sender {
    private final Sender inner;
    private final int attempts;

    RetryingSender(Sender inner, int attempts) { this.inner = inner; this.attempts = attempts; }

    public void send(String message) { inner.send(message); }
}
// %% [solution]
interface Sender { void send(String message); }

class RetryingSender implements Sender {
    private final Sender inner;
    private final int attempts;

    RetryingSender(Sender inner, int attempts) {
        if (attempts < 1) throw new IllegalArgumentException("attempts must be at least 1");
        this.inner = inner;
        this.attempts = attempts;
    }

    public void send(String message) {
        RuntimeException last = null;
        for (int i = 0; i < attempts; i++) {
            try {
                inner.send(message);
                return;
            } catch (RuntimeException e) {
                last = e;
            }
        }
        throw last;
    }
}
// %% [check]
class Check {
    static int calls;

    static Sender failing(int times) {
        calls = 0;
        return m -> {
            if (++calls <= times) throw new IllegalStateException("attempt " + calls);
        };
    }

    public static void main(String[] args) {
        new RetryingSender(failing(2), 3).send("hi");
        Expect.equal(3, calls, "two failures then success");
        new RetryingSender(failing(0), 3).send("hi");
        Expect.equal(1, calls, "stop after the first success");
        try {
            new RetryingSender(failing(9), 3).send("hi");
            Expect.that(false, "should give up");
        } catch (IllegalStateException e) {
            Expect.equal("attempt 3", e.getMessage(), "throw the last failure");
        }
    }
}
