// %% [lab] 35 | Reachability and leaks
// %%
import java.lang.management.*;
import java.util.*;

class Main {
    public static void main(String[] args) {
        var keep = new ArrayList<byte[]>();
        for (int i = 0; i < 2000; i++) {
            var block = new byte[100_000];
            if (i % 100 == 0) keep.add(block);
        }
        for (var gc : ManagementFactory.getGarbageCollectorMXBeans()) {
            System.out.println(gc.getName() + ": " + gc.getCollectionCount() + " collections, " + gc.getCollectionTime() + " ms");
        }
        System.out.println("kept " + keep.size() + " blocks");
    }
}
// %% [task] Fix the listener leak
// `Bus` keeps every subscriber for ever. Make `subscribe` return an `AutoCloseable` that removes it,
// make publishing safe if a listener unsubscribes during delivery, and make `size()` report the number
// of active listeners.
// %% [starter]
import java.util.*;
import java.util.function.Consumer;

class Bus {
    private final List<Consumer<String>> listeners = new ArrayList<>();

    AutoCloseable subscribe(Consumer<String> listener) {
        listeners.add(listener);
        return () -> {};
    }

    void publish(String event) { for (var l : listeners) l.accept(event); }

    int size() { return listeners.size(); }
}
// %% [hint]
// `CopyOnWriteArrayList`, and return `() -> listeners.remove(listener)`.
// %% [solution]
import java.util.*;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.Consumer;

class Bus {
    private final List<Consumer<String>> listeners = new CopyOnWriteArrayList<>();

    AutoCloseable subscribe(Consumer<String> listener) {
        listeners.add(listener);
        return () -> listeners.remove(listener);
    }

    void publish(String event) { for (var l : listeners) l.accept(event); }

    int size() { return listeners.size(); }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) throws Exception {
        var bus = new Bus();
        var seen = new ArrayList<String>();
        var first = bus.subscribe(e -> seen.add("a:" + e));
        AutoCloseable[] self = new AutoCloseable[1];
        self[0] = bus.subscribe(e -> {
            seen.add("once:" + e);
            try { self[0].close(); } catch (Exception ex) { throw new RuntimeException(ex); }
        });
        bus.subscribe(e -> seen.add("b:" + e));
        bus.publish("1");
        bus.publish("2");
        Expect.equal("[a:1, once:1, b:1, a:2, b:2]", seen.toString(), "unsubscribing during delivery is safe");
        first.close();
        first.close();
        Expect.equal(1, bus.size(), "closed listeners are released");
    }
}
