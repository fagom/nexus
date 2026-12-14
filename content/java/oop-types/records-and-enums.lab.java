// %% [lab] 20 | Records and enums
// %%
import java.util.*;

class Main {
    record Point(int x, int y) {}
    enum Size { S, M, L }

    public static void main(String[] args) {
        System.out.println(new Point(1, 2).equals(new Point(1, 2)) + " " + new Point(1, 2));
        var counts = new EnumMap<Size, Integer>(Size.class);
        counts.put(Size.L, 1);
        counts.put(Size.S, 3);
        System.out.println(counts);
    }
}
// %% [task] A value that stays valid
// Make `Order` immutable for real: the id must not be blank, the items list must not be empty, and
// changing the list you passed in (or the one returned) must not change the order. Add
// `Status.parse(String)` that ignores case and returns `UNKNOWN` for anything it does not know.
// %% [starter]
import java.util.*;

record Order(String id, List<String> items) {}

enum Status {
    NEW, PAID, UNKNOWN;

    static Status parse(String text) { return Status.valueOf(text); }
}
// %% [solution]
import java.util.*;

record Order(String id, List<String> items) {
    Order {
        if (id == null || id.isBlank()) throw new IllegalArgumentException("id is required");
        if (items == null || items.isEmpty()) throw new IllegalArgumentException("an order needs items");
        items = List.copyOf(items);
    }
}

enum Status {
    NEW, PAID, UNKNOWN;

    static Status parse(String text) {
        for (var s : values()) if (s.name().equalsIgnoreCase(text)) return s;
        return UNKNOWN;
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var mine = new ArrayList<>(List.of("book"));
        var order = new Order("o1", mine);
        mine.add("pen");
        Expect.equal(List.of("book"), order.items(), "copy the incoming list");
        try {
            order.items().add("x");
        } catch (UnsupportedOperationException expected) { }
        Expect.equal(1, order.items().size(), "the returned list must not change the order");
        for (var bad : new Object[][] {{" ", List.of("a")}, {"o2", List.of()}}) {
            try {
                @SuppressWarnings("unchecked") var items = (List<String>) bad[1];
                new Order((String) bad[0], items);
                Expect.that(false, "reject invalid order");
            } catch (IllegalArgumentException expected) { }
        }
        Expect.equal(Status.PAID, Status.parse("paid"), "ignore case");
        Expect.equal(Status.UNKNOWN, Status.parse("REFUNDED"), "unknown values must not throw");
    }
}
