// %% [lab] 35 | Fan-out arithmetic
// %%
class Main {
    public static void main(String[] args) {
        for (int calls : new int[] {1, 10, 100}) {
            System.out.printf("%d parallel calls, each slow 1%% of the time: %.0f%% of requests hit a slow one%n", calls, 100 * (1 - Math.pow(0.99, calls)));
        }
    }
}
// %% [task] A query budget
// A query is a tree of fields: `Field(String name, int cost, int listSize, List<Field> children)`.
// The cost of a field is its own cost plus `listSize` times the cost of its children (`listSize` 1 for
// a single object). Write `Gateway.cost(field)` and `Gateway.admit(field, budget, maxDepth)`: true only
// if the cost is within budget and the tree is no deeper than `maxDepth` (a leaf has depth 1).
// Large values must not overflow into acceptance.
// %% [starter]
import java.util.*;

record Field(String name, int cost, int listSize, List<Field> children) {}

class Gateway {
    static long cost(Field f) { return f.cost(); }
    static boolean admit(Field f, long budget, int maxDepth) { return true; }
}
// %% [hint]
// Saturate: if the multiplication or addition would overflow, return `Long.MAX_VALUE`.
// %% [solution]
import java.util.*;

record Field(String name, int cost, int listSize, List<Field> children) {}

class Gateway {
    static long cost(Field f) {
        long children = 0;
        for (var c : f.children()) children = saturate(children, cost(c), false);
        return saturate(f.cost(), saturate(f.listSize(), children, true), false);
    }

    private static long saturate(long a, long b, boolean multiply) {
        try {
            return multiply ? Math.multiplyExact(a, b) : Math.addExact(a, b);
        } catch (ArithmeticException e) {
            return Long.MAX_VALUE;
        }
    }

    static int depth(Field f) { return 1 + f.children().stream().mapToInt(Gateway::depth).max().orElse(0); }

    static boolean admit(Field f, long budget, int maxDepth) { return depth(f) <= maxDepth && cost(f) <= budget; }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var title = new Field("title", 1, 1, List.of());
        var movies = new Field("movies", 2, 50, List.of(title, title));
        var rows = new Field("rows", 2, 10, List.of(movies));
        Expect.equal(102L, Gateway.cost(movies), "2 + 50 * 2");
        Expect.equal(1022L, Gateway.cost(rows), "nested lists multiply");
        Expect.that(Gateway.admit(rows, 1022, 3), "within budget and depth");
        Expect.that(!Gateway.admit(rows, 1021, 3), "over budget");
        Expect.that(!Gateway.admit(rows, 5000, 2), "too deep");
        var huge = title;
        for (int i = 0; i < 12; i++) huge = new Field("x", 1, 1_000_000, List.of(huge));
        Expect.that(!Gateway.admit(huge, 1_000_000_000L, 20), "overflow must not let it through");
    }
}
