// %% [lab] 50 | Exactly-once effects
// %%
import java.util.*;

class Main {
    public static void main(String[] args) {
        var seen = new HashSet<String>();
        for (var delivery : new String[] {"e1", "e2", "e1"}) System.out.println(delivery + (seen.add(delivery) ? " handled" : " duplicate, skipped"));
    }
}
// %% [task] Keys and an outbox
// `Orders.place(key, item)` returns an order id. The same key and item returns the same id and adds
// nothing; the same key with a different item throws `IllegalArgumentException`. Each new order appends
// `"order:<id>"` to the outbox. `relay(publish)` publishes pending events in order; if `publish` throws,
// stop and keep that event and the ones after it for next time.
// %% [starter]
import java.util.*;
import java.util.function.Consumer;

class Orders {
    private long next = 1;
    final List<String> outbox = new ArrayList<>();

    long place(String key, String item) {
        long id = next++;
        outbox.add("order:" + id);
        return id;
    }

    void relay(Consumer<String> publish) {
        outbox.forEach(publish);
        outbox.clear();
    }
}
// %% [solution]
import java.util.*;
import java.util.function.Consumer;

class Orders {
    private record Result(String item, long id) {}

    private long next = 1;
    private final Map<String, Result> keys = new HashMap<>();
    final Deque<String> outbox = new ArrayDeque<>();

    synchronized long place(String key, String item) {
        var seen = keys.get(key);
        if (seen != null) {
            if (!seen.item().equals(item)) throw new IllegalArgumentException("key reused with a different request");
            return seen.id();
        }
        long id = next++;
        keys.put(key, new Result(item, id));
        outbox.add("order:" + id);
        return id;
    }

    synchronized void relay(Consumer<String> publish) {
        while (!outbox.isEmpty()) {
            try {
                publish.accept(outbox.peek());
            } catch (RuntimeException e) {
                return;
            }
            outbox.poll();
        }
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var orders = new Orders();
        long a = orders.place("k1", "book");
        Expect.equal(a, orders.place("k1", "book"), "a retry returns the same order");
        try {
            orders.place("k1", "pen");
            Expect.that(false, "reject a reused key");
        } catch (IllegalArgumentException expected) { }
        orders.place("k2", "pen");
        orders.place("k3", "ink");
        var sent = new ArrayList<String>();
        orders.relay(e -> {
            if (e.equals("order:2")) throw new IllegalStateException("broker down");
            sent.add(e);
        });
        Expect.equal(List.of("order:1"), sent, "stop at the failure");
        orders.relay(sent::add);
        Expect.equal(List.of("order:1", "order:2", "order:3"), sent, "nothing lost, order kept, one event per order");
    }
}
