// %% [lab] 25 | Keys that work
// %%
import java.util.*;

class Main {
    static final class Box {
        int value;
        Box(int value) { this.value = value; }
        @Override public boolean equals(Object o) { return o instanceof Box b && b.value == value; }
        @Override public int hashCode() { return value; }
    }

    public static void main(String[] args) {
        var set = new HashSet<Box>();
        var box = new Box(1);
        set.add(box);
        box.value = 2;
        System.out.println("contains after change? " + set.contains(box) + ", size " + set.size());
    }
}
// %% [task] A cache key
// Write `Key(tenant, resource, locale)` as a final class. Two keys are equal when the tenant matches
// exactly and the resource and locale match ignoring case. It must work in a `HashMap`, and must not
// accept nulls.
// %% [starter]
final class Key {
    final String tenant, resource, locale;

    Key(String tenant, String resource, String locale) {
        this.tenant = tenant;
        this.resource = resource;
        this.locale = locale;
    }
}
// %% [hint]
// Normalise in the constructor with `toLowerCase(Locale.ROOT)`, then equality is straightforward.
// %% [solution]
import java.util.*;

final class Key {
    final String tenant, resource, locale;

    Key(String tenant, String resource, String locale) {
        this.tenant = Objects.requireNonNull(tenant);
        this.resource = resource.toLowerCase(Locale.ROOT);
        this.locale = locale.toLowerCase(Locale.ROOT);
    }

    @Override public boolean equals(Object o) {
        return o instanceof Key k && tenant.equals(k.tenant) && resource.equals(k.resource) && locale.equals(k.locale);
    }

    @Override public int hashCode() { return Objects.hash(tenant, resource, locale); }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var map = new HashMap<Key, String>();
        map.put(new Key("acme", "Home", "en-GB"), "page");
        Expect.equal("page", map.get(new Key("acme", "home", "EN-gb")), "resource and locale ignore case");
        Expect.equal(null, map.get(new Key("Acme", "home", "en-gb")), "tenants must not be merged");
        Expect.equal(null, map.get(new Key("acme", "home", "fr")), "locale matters");
        try {
            new Key(null, "a", "b");
            Expect.that(false, "reject a null tenant");
        } catch (NullPointerException expected) { }
    }
}
