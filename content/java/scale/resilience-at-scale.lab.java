// %% [lab] 35 | Adaptive throttling
// %%
class Main {
    public static void main(String[] args) {
        int requests = 1000;
        for (int accepts : new int[] {1000, 600, 500, 250, 50}) {
            double p = Math.max(0, (requests - 2.0 * accepts) / (requests + 1));
            System.out.printf("accepted %4d of %d: reject %.0f%% locally%n", accepts, requests, 100 * p);
        }
    }
}
// %% [task] Throttle and shed
// `Throttle.rejectProbability(requests, accepts, k)` implements the formula above.
// `Shedder.admit(List<Req> queue, int capacity)` returns the ids to serve: highest criticality first
// (0 is most critical), ties in arrival order, dropping any whose `deadline` is at or before `now`.
// %% [starter]
import java.util.*;

record Req(String id, int criticality, long deadline) {}

class Throttle {
    static double rejectProbability(long requests, long accepts, double k) { return 0; }
}

class Shedder {
    static List<String> admit(List<Req> queue, int capacity, long now) {
        return queue.stream().limit(capacity).map(Req::id).toList();
    }
}
// %% [solution]
import java.util.*;

record Req(String id, int criticality, long deadline) {}

class Throttle {
    static double rejectProbability(long requests, long accepts, double k) {
        return Math.max(0, (requests - k * accepts) / (requests + 1));
    }
}

class Shedder {
    static List<String> admit(List<Req> queue, int capacity, long now) {
        return queue.stream()
            .filter(r -> r.deadline() > now)
            .sorted(Comparator.comparingInt(Req::criticality))
            .limit(capacity)
            .map(Req::id)
            .toList();
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        Expect.equal(0.0, Throttle.rejectProbability(100, 100, 2), "healthy");
        Expect.equal(0.0, Throttle.rejectProbability(100, 50, 2), "at the threshold");
        Expect.that(Math.abs(Throttle.rejectProbability(100, 10, 2) - 80.0 / 101) < 1e-9, "the formula");
        var queue = List.of(new Req("batch", 3, 100), new Req("late", 0, 5), new Req("user1", 1, 100), new Req("core", 0, 100), new Req("user2", 1, 100));
        Expect.equal(List.of("core", "user1", "user2"), Shedder.admit(queue, 3, 10), "critical first, expired dropped, arrival order");
    }
}
