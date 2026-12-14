// %% [lab] 25 | Absence without surprises
// %%
import java.util.*;

class Main {
    static String expensive() {
        System.out.println("expensive() ran");
        return "fallback";
    }

    public static void main(String[] args) {
        var present = Optional.of("cached");
        System.out.println(present.orElse(expensive()));
        System.out.println(present.orElseGet(Main::expensive));
    }
}
// %% [task] Absent is not the same as broken
// `lookup(id)` returns an `Optional` flag set and throws when the flag service is down. Write
// `Access.check(lookup, id)` returning `ALLOWED` when the user's flags contain `"beta"`, `DENIED` when
// the user is unknown or lacks it, and `UNAVAILABLE` when the lookup throws. Also write
// `Access.visible(decision, failOpen)`.
// %% [starter]
import java.util.*;
import java.util.function.Function;

enum Decision { ALLOWED, DENIED, UNAVAILABLE }

class Access {
    static Decision check(Function<String, Optional<Set<String>>> lookup, String id) {
        return lookup.apply(id).get().contains("beta") ? Decision.ALLOWED : Decision.DENIED;
    }

    static boolean visible(Decision d, boolean failOpen) {
        return d == Decision.ALLOWED;
    }
}
// %% [solution]
import java.util.*;
import java.util.function.Function;

enum Decision { ALLOWED, DENIED, UNAVAILABLE }

class Access {
    static Decision check(Function<String, Optional<Set<String>>> lookup, String id) {
        try {
            return lookup.apply(id).filter(flags -> flags.contains("beta")).isPresent() ? Decision.ALLOWED : Decision.DENIED;
        } catch (RuntimeException e) {
            return Decision.UNAVAILABLE;
        }
    }

    static boolean visible(Decision d, boolean failOpen) {
        return switch (d) {
            case ALLOWED -> true;
            case DENIED -> false;
            case UNAVAILABLE -> failOpen;
        };
    }
}
// %% [check]
import java.util.*;
import java.util.function.Function;

class Check {
    public static void main(String[] args) {
        Function<String, Optional<Set<String>>> ok = id -> id.equals("a") ? Optional.of(Set.of("beta")) : Optional.empty();
        Expect.equal(Decision.ALLOWED, Access.check(ok, "a"), "has the flag");
        Expect.equal(Decision.DENIED, Access.check(ok, "zz"), "unknown user");
        Expect.equal(Decision.UNAVAILABLE, Access.check(id -> { throw new IllegalStateException("down"); }, "a"), "outage");
        Expect.that(Access.visible(Decision.UNAVAILABLE, true) && !Access.visible(Decision.UNAVAILABLE, false), "the caller chooses");
        Expect.that(!Access.visible(Decision.DENIED, true), "failing open never overrides a real no");
    }
}
