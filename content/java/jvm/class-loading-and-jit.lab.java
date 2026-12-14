// %% [lab] 30 | Watch warm-up
// %%
class Main {
    static long work() {
        long sum = 0;
        for (int i = 0; i < 2_000_000; i++) sum += Integer.bitCount(i);
        return sum;
    }

    public static void main(String[] args) {
        for (int round = 1; round <= 8; round++) {
            long start = System.nanoTime();
            long result = work();
            System.out.println("round " + round + ": " + (System.nanoTime() - start) / 1_000 + " us, " + result);
        }
    }
}
// %% [task] Initialisation on demand
// `Registry.log` records events. Make `Config.get()` create the expensive configuration only on the
// first call, never when the class is merely referenced through `Config.NAME`, and only once.
// %% [starter]
import java.util.*;

class Registry {
    static final List<String> log = new ArrayList<>();
}

class Config {
    static final String NAME = "service";
    private static final Config INSTANCE = new Config();
    static { Registry.log.add("class initialised"); }

    private Config() { Registry.log.add("loaded config"); }

    static Config get() { return INSTANCE; }
    static int version() { return 1; }
}
// %% [hint]
// Put the instance in a nested holder class; it initialises only when `get()` touches it.
// %% [solution]
import java.util.*;

class Registry {
    static final List<String> log = new ArrayList<>();
}

class Config {
    static final String NAME = "service";

    private Config() { Registry.log.add("loaded config"); }

    private static final class Holder {
        static final Config INSTANCE = new Config();
    }

    static Config get() { return Holder.INSTANCE; }
    static int version() { return 1; }
}
// %% [check]
class Check {
    public static void main(String[] args) {
        Expect.equal("service", Config.NAME, "a constant");
        Expect.equal(1, Config.version(), "a static method");
        Expect.that(!Registry.log.contains("loaded config"), "using other members must not load the configuration");
        var a = Config.get();
        var b = Config.get();
        Expect.that(a == b, "one instance");
        Expect.equal(1L, Registry.log.stream().filter("loaded config"::equals).count(), "loaded exactly once");
    }
}
