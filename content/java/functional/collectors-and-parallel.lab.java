// %% [lab] 30 | Group and compare
// %%
import java.util.*;
import java.util.stream.*;

class Main {
    public static void main(String[] args) {
        var words = List.of("pear", "plum", "apple", "avocado", "fig");
        TreeMap<Character, Long> byLetter = words.stream()
            .collect(Collectors.groupingBy(w -> w.charAt(0), TreeMap::new, Collectors.counting()));
        System.out.println(byLetter);
        var unsafe = new ArrayList<Integer>();
        try {
            IntStream.range(0, 100_000).parallel().forEach(unsafe::add);
        } catch (RuntimeException e) {
            System.out.println("failed: " + e.getClass().getSimpleName());
        }
        System.out.println("unsafe size " + unsafe.size() + ", safe size " + IntStream.range(0, 100_000).parallel().boxed().toList().size());
    }
}
// %% [task] Index without losing data
// Write `Index.latest(events)` returning a map from user id to that user's most recent event (largest
// `at`), and `Index.counts(events)` mapping event type to count, in alphabetical order.
// %% [starter]
import java.util.*;
import java.util.stream.*;

record Event(String user, String type, long at) {}

class Index {
    static Map<String, Event> latest(List<Event> events) {
        return events.stream().collect(Collectors.toMap(Event::user, e -> e));
    }

    static Map<String, Long> counts(List<Event> events) {
        return Map.of();
    }
}
// %% [solution]
import java.util.*;
import java.util.function.BinaryOperator;
import java.util.stream.*;

record Event(String user, String type, long at) {}

class Index {
    static Map<String, Event> latest(List<Event> events) {
        return events.stream().collect(Collectors.toMap(Event::user, e -> e,
            BinaryOperator.maxBy(Comparator.comparingLong(Event::at))));
    }

    static Map<String, Long> counts(List<Event> events) {
        return events.stream().collect(Collectors.groupingBy(Event::type, TreeMap::new, Collectors.counting()));
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var events = List.of(new Event("u1", "view", 5), new Event("u1", "buy", 9), new Event("u1", "view", 7), new Event("u2", "view", 1));
        var latest = Index.latest(events);
        Expect.equal(9L, latest.get("u1").at(), "most recent, whatever the input order");
        Expect.equal(2, latest.size(), "one per user");
        Expect.equal("{buy=1, view=3}", Index.counts(events).toString(), "counts in alphabetical order");
    }
}
