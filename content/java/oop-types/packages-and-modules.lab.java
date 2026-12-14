// %% [lab] 25 | Resolving versions
// %%
class Main {
    public static void main(String[] args) {
        System.out.println("java.base exports " + String.class.getModule().getDescriptor().exports().size() + " packages");
        System.out.println("String comes from " + String.class.getModule().getName());
    }
}
// %% [task] Nearest wins
// Write `Resolver.resolve(deps, roots)` that mimics Maven. `deps` maps `"lib:version"` to the list of
// `"lib:version"` it needs. Walk breadth-first from `roots` in order; the first version seen of each
// library wins and only the winner's own dependencies are followed. Return a map of library to version
// in the order chosen.
// %% [starter]
import java.util.*;

class Resolver {
    static Map<String, String> resolve(Map<String, List<String>> deps, List<String> roots) {
        var chosen = new LinkedHashMap<String, String>();
        for (var r : roots) chosen.put(r.split(":")[0], r.split(":")[1]);
        return chosen;
    }
}
// %% [hint]
// A queue, and `putIfAbsent`: only enqueue the dependencies when the library was new.
// %% [solution]
import java.util.*;

class Resolver {
    static Map<String, String> resolve(Map<String, List<String>> deps, List<String> roots) {
        var chosen = new LinkedHashMap<String, String>();
        var queue = new ArrayDeque<>(roots);
        while (!queue.isEmpty()) {
            var coordinate = queue.poll();
            var parts = coordinate.split(":");
            if (chosen.putIfAbsent(parts[0], parts[1]) == null) {
                queue.addAll(deps.getOrDefault(coordinate, List.of()));
            }
        }
        return chosen;
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var deps = Map.of(
            "web:1", List.of("json:2", "log:1"),
            "db:3", List.of("log:2", "pool:5"),
            "json:2", List.of("log:3"),
            "log:2", List.of("native:9"));
        var got = Resolver.resolve(deps, List.of("web:1", "db:3"));
        Expect.equal("{web=1, db=3, json=2, log=1, pool=5}", got.toString(), "nearest wins, losers are not expanded");
    }
}
