// %% [lab] 25 | Costs you can feel
// %%
import java.util.*;

class Main {
    static long time(List<Integer> list) {
        long start = System.nanoTime();
        for (int i = 0; i < 50_000; i++) list.add(0, i);
        return (System.nanoTime() - start) / 1_000_000;
    }

    public static void main(String[] args) {
        System.out.println("insert at front, ArrayList: " + time(new ArrayList<>()) + " ms");
        System.out.println("insert at front, LinkedList: " + time(new LinkedList<>()) + " ms");
        var numbers = new ArrayList<>(List.of(10, 20, 30));
        numbers.remove(1);
        numbers.remove(Integer.valueOf(10));
        System.out.println(numbers);
    }
}
// %% [task] Merge sorted pages
// Write `Pages.merge(List<List<Integer>> pages, int limit)`: each page is sorted ascending; return the
// smallest `limit` distinct values, without sorting everything. Do not modify the input.
// %% [starter]
import java.util.*;

class Pages {
    static List<Integer> merge(List<List<Integer>> pages, int limit) {
        var all = new ArrayList<Integer>();
        pages.forEach(all::addAll);
        return all;
    }
}
// %% [hint]
// A priority queue holding one `{value, page, index}` per page; skip a value equal to the last one taken.
// %% [solution]
import java.util.*;

class Pages {
    static List<Integer> merge(List<List<Integer>> pages, int limit) {
        var heap = new PriorityQueue<int[]>((a, b) -> Integer.compare(a[0], b[0]));
        for (int p = 0; p < pages.size(); p++) {
            if (!pages.get(p).isEmpty()) heap.add(new int[] {pages.get(p).get(0), p, 0});
        }
        var out = new ArrayList<Integer>();
        while (!heap.isEmpty() && out.size() < limit) {
            var head = heap.poll();
            if (out.isEmpty() || out.get(out.size() - 1) != head[0]) out.add(head[0]);
            var page = pages.get(head[1]);
            if (head[2] + 1 < page.size()) heap.add(new int[] {page.get(head[2] + 1), head[1], head[2] + 1});
        }
        return out;
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var pages = List.of(List.of(1, 4, 7, 2000), List.of(2, 4, 9, 2000), List.<Integer>of());
        Expect.equal(List.of(1, 2, 4, 7), Pages.merge(pages, 4), "smallest four distinct values");
        Expect.equal(List.of(1, 2, 4, 7, 9, 2000), Pages.merge(pages, 100), "large values compare by value, once each");
        Expect.equal(List.of(), Pages.merge(List.of(), 3), "no pages");
        Expect.equal(4, pages.get(0).size(), "input untouched");
    }
}
