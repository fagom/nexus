// %% [lab] 25 | Bounds and wildcards
// %%
import java.util.*;

class Main {
    public static void main(String[] args) {
        List<String> words = new ArrayList<>(List.of("a"));
        @SuppressWarnings({"rawtypes", "unchecked"})
        boolean added = ((List) words).add(42);
        System.out.println("raw add succeeded: " + words);
        try {
            String second = words.get(1);
        } catch (ClassCastException e) {
            System.out.println("fails later, on read: " + e.getMessage());
        }
    }
}
// %% [task] A generic maximum and copy
// Write `Lib.max(collection)` returning the largest element by natural order (empty collections throw
// `NoSuchElementException`), and `Lib.copy(from, to)` that adds every element of `from` to `to`. The
// signatures must accept a `List<Integer>` as source and a `List<Number>` as destination.
// %% [starter]
import java.util.*;

class Lib {
    static Integer max(List<Integer> items) { return items.get(0); }
    static <T> void copy(List<T> from, List<T> to) { }
}
// %% [hint]
// `<T extends Comparable<? super T>> T max(Collection<? extends T>)` and `copy(Collection<? extends T>, Collection<? super T>)`.
// %% [solution]
import java.util.*;

class Lib {
    static <T extends Comparable<? super T>> T max(Collection<? extends T> items) {
        var it = items.iterator();
        T best = it.next();
        while (it.hasNext()) {
            T x = it.next();
            if (x.compareTo(best) > 0) best = x;
        }
        return best;
    }

    static <T> void copy(Collection<? extends T> from, Collection<? super T> to) {
        for (T x : from) to.add(x);
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        Expect.equal(9, Lib.max(List.of(3, 9, 1)), "largest integer");
        Expect.equal("pear", Lib.max(Set.of("apple", "pear")), "largest string");
        List<Number> numbers = new ArrayList<>();
        List<Integer> ints = List.of(1, 2);
        Lib.copy(ints, numbers);
        Expect.equal("[1, 2]", numbers.toString(), "copy into a wider list");
        try {
            Lib.max(List.<String>of());
            Expect.that(false, "empty should throw");
        } catch (NoSuchElementException expected) { }
    }
}
