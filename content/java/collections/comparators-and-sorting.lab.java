// %% [lab] 25 | Ordering and paging
// %%
import java.util.*;

class Main {
    record Item(String name, int price) {}

    public static void main(String[] args) {
        var items = new ArrayList<>(List.of(new Item("b", 2), new Item("a", 2), new Item("c", 1)));
        items.sort(Comparator.comparingInt(Item::price));
        System.out.println("by price (stable): " + items);
        items.sort(Comparator.comparingInt(Item::price).thenComparing(Item::name));
        System.out.println("price then name:  " + items);
    }
}
// %% [task] Keyset pagination
// Write `Feed.page(posts, after, size)`. Order is newest first, ties broken by the larger id first.
// `after` is the last post of the previous page (null for the first). Return the next `size` posts.
// It must stay correct when new posts appear between calls.
// %% [starter]
import java.util.*;

record Post(long id, long created) {}

class Feed {
    static List<Post> page(List<Post> posts, Post after, int size) {
        return posts.stream().limit(size).toList();
    }
}
// %% [hint]
// Sort with the comparator, then keep only posts that order strictly after `after`.
// %% [solution]
import java.util.*;

record Post(long id, long created) {}

class Feed {
    static final Comparator<Post> NEWEST =
        Comparator.comparingLong(Post::created).thenComparingLong(Post::id).reversed();

    static List<Post> page(List<Post> posts, Post after, int size) {
        return posts.stream().sorted(NEWEST).filter(p -> after == null || NEWEST.compare(p, after) > 0).limit(size).toList();
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var posts = new ArrayList<>(List.of(new Post(1, 10), new Post(2, 20), new Post(3, 20), new Post(4, 30)));
        var first = Feed.page(posts, null, 2);
        Expect.equal(List.of(new Post(4, 30), new Post(3, 20)), first, "newest first, larger id wins a tie");
        posts.add(new Post(5, 40));
        var second = Feed.page(posts, first.get(1), 2);
        Expect.equal(List.of(new Post(2, 20), new Post(1, 10)), second, "no repeats after a new post arrives");
        Expect.equal(List.of(), Feed.page(posts, second.get(1), 2), "the end");
    }
}
