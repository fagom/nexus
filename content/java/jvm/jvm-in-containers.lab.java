// %% [lab] 30 | What the JVM sees
// %%
class Main {
    public static void main(String[] args) {
        var r = Runtime.getRuntime();
        System.out.println("processors " + r.availableProcessors() + ", max heap " + r.maxMemory() / 1_048_576 + " MB (the sandbox limit is 1 GB)");
        r.addShutdownHook(new Thread(() -> System.out.println("shutdown hook ran")));
        System.out.println("main finished");
    }
}
// %% [task] A graceful gate
// Write `Gate` with `boolean enter()`, `void leave()`, `boolean ready()` and
// `boolean drain(long millis)`. After `drain` begins, `enter` returns false and `ready` is false. `drain`
// waits until every request that entered has left, returning true, or false if time runs out.
// %% [starter]
class Gate {
    private int active;

    boolean enter() { active++; return true; }
    void leave() { active--; }
    boolean ready() { return true; }
    boolean drain(long millis) throws InterruptedException { return true; }
}
// %% [hint]
// `synchronized` methods with `wait` and `notifyAll`, looping until `active == 0` or the deadline.
// %% [solution]
class Gate {
    private int active;
    private boolean draining;

    synchronized boolean enter() {
        if (draining) return false;
        active++;
        return true;
    }

    synchronized void leave() {
        active--;
        notifyAll();
    }

    synchronized boolean ready() { return !draining; }

    synchronized boolean drain(long millis) throws InterruptedException {
        draining = true;
        long deadline = System.nanoTime() + millis * 1_000_000;
        while (active > 0) {
            long left = (deadline - System.nanoTime()) / 1_000_000;
            if (left <= 0) return false;
            wait(left);
        }
        return true;
    }
}
// %% [check]
class Check {
    public static void main(String[] args) throws Exception {
        var gate = new Gate();
        Expect.that(gate.ready() && gate.enter(), "open to begin with");
        Expect.that(!gate.drain(50), "a request is still running");
        Expect.that(!gate.ready() && !gate.enter(), "no new requests while draining");
        new Thread(() -> {
            try { Thread.sleep(100); } catch (InterruptedException e) { }
            gate.leave();
        }).start();
        long start = System.nanoTime();
        Expect.that(gate.drain(2000), "drained once the request left");
        Expect.that((System.nanoTime() - start) / 1_000_000 < 1500, "return as soon as it is empty");
    }
}
