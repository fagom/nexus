// %% [lab] 35 | Plan the order
// %%
class Main {
    public static void main(String[] args) {
        System.out.println("running on Java " + Runtime.version().feature());
    }
}
// %% [task] Migration waves
// `deps` maps each project to the projects it depends on. A project can migrate only after all its
// dependencies. Write `Plan.waves(deps)` returning waves (each sorted by name) that can migrate
// together, and throw `IllegalStateException` naming the stuck projects if there is a cycle.
// %% [starter]
import java.util.*;

class Plan {
    static List<List<String>> waves(Map<String, List<String>> deps) {
        return List.of(new ArrayList<>(deps.keySet()));
    }
}
// %% [hint]
// Repeatedly take every project whose dependencies are all done.
// %% [solution]
import java.util.*;

class Plan {
    static List<List<String>> waves(Map<String, List<String>> deps) {
        var waiting = new TreeSet<>(deps.keySet());
        deps.values().forEach(waiting::addAll);
        var done = new HashSet<String>();
        var out = new ArrayList<List<String>>();
        while (!waiting.isEmpty()) {
            var wave = waiting.stream().filter(p -> done.containsAll(deps.getOrDefault(p, List.of()))).toList();
            if (wave.isEmpty()) throw new IllegalStateException("cycle among " + waiting);
            out.add(wave);
            done.addAll(wave);
            waiting.removeAll(wave);
        }
        return out;
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var deps = Map.of("web", List.of("auth", "core"), "auth", List.of("core"), "batch", List.of("core"), "core", List.of("util"));
        Expect.equal(List.of(List.of("util"), List.of("core"), List.of("auth", "batch"), List.of("web")), Plan.waves(deps), "libraries before services");
        try {
            Plan.waves(Map.of("a", List.of("b"), "b", List.of("a"), "c", List.of()));
            Expect.that(false, "cycles must be reported");
        } catch (IllegalStateException e) {
            Expect.that(e.getMessage().contains("a") && e.getMessage().contains("b"), "name the stuck projects");
        }
    }
}
