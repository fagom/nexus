// %% [lab] 30 | Lazy pipelines
// %%
import java.util.stream.*;

class Main {
    public static void main(String[] args) {
        var found = Stream.of("a", "bb", "ccc", "dddd")
            .peek(s -> System.out.println("looking at " + s))
            .filter(s -> s.length() > 1)
            .findFirst();
        System.out.println(found.get());
    }
}
// %% [task] Top spenders
// Write `Report.top(orders, n)`: from orders with status `PAID`, sum each customer's cents and return
// the names of the `n` highest spenders, highest first, ties by name.
// %% [starter]
import java.util.*;

record Order(String customer, long cents, String status) {}

class Report {
    static List<String> top(List<Order> orders, int n) {
        return orders.stream().map(Order::customer).limit(n).toList();
    }
}
// %% [solution]
import java.util.*;
import java.util.stream.*;

record Order(String customer, long cents, String status) {}

class Report {
    static List<String> top(List<Order> orders, int n) {
        return orders.stream()
            .filter(o -> o.status().equals("PAID"))
            .collect(Collectors.groupingBy(Order::customer, Collectors.summingLong(Order::cents)))
            .entrySet().stream()
            .sorted(Map.Entry.<String, Long>comparingByValue(Comparator.reverseOrder()).thenComparing(Map.Entry.comparingByKey()))
            .limit(n)
            .map(Map.Entry::getKey)
            .toList();
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var orders = List.of(new Order("bo", 500, "PAID"), new Order("al", 200, "PAID"), new Order("al", 300, "PAID"),
                             new Order("cy", 9000, "CANCELLED"), new Order("di", 3_000_000_000L, "PAID"));
        Expect.equal(List.of("di", "al", "bo"), Report.top(orders, 3), "paid only, summed, ties by name");
        Expect.equal(List.of("di"), Report.top(orders, 1), "limit");
        Expect.equal(List.of(), Report.top(List.of(), 3), "no orders");
    }
}
