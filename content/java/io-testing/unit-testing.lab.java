// %% [lab] 35 | Make time testable
// The task's check runs your class with a fake clock.
// %%
import java.time.*;

class Main {
    public static void main(String[] args) {
        var fixed = Clock.fixed(Instant.parse("2027-01-01T00:00:00Z"), ZoneOffset.UTC);
        System.out.println(Instant.now(fixed));
        System.out.println(Instant.now(fixed).plus(Duration.ofMinutes(5)));
    }
}
// %% [task] A token that expires
// Write `Tokens(Clock clock, Duration ttl)` with `String issue(String user)` and
// `Optional<String> userFor(String token)`. A token is valid until exactly `ttl` has passed (invalid at
// that instant), unknown tokens are empty, two tokens are never equal, and expired ones are removed
// (`size()` reports how many are stored).
// %% [starter]
import java.time.*;
import java.util.*;

class Tokens {
    private final Map<String, String> users = new HashMap<>();

    Tokens(Clock clock, Duration ttl) {}

    String issue(String user) {
        users.put(user, user);
        return user;
    }

    Optional<String> userFor(String token) { return Optional.ofNullable(users.get(token)); }

    int size() { return users.size(); }
}
// %% [solution]
import java.time.*;
import java.util.*;

class Tokens {
    private record Entry(String user, Instant expires) {}

    private final Map<String, Entry> entries = new HashMap<>();
    private final Clock clock;
    private final Duration ttl;

    Tokens(Clock clock, Duration ttl) {
        this.clock = clock;
        this.ttl = ttl;
    }

    String issue(String user) {
        var token = UUID.randomUUID().toString();
        entries.put(token, new Entry(user, clock.instant().plus(ttl)));
        return token;
    }

    Optional<String> userFor(String token) {
        var entry = entries.get(token);
        if (entry == null) return Optional.empty();
        if (!clock.instant().isBefore(entry.expires())) {
            entries.remove(token);
            return Optional.empty();
        }
        return Optional.of(entry.user());
    }

    int size() { return entries.size(); }
}
// %% [check]
import java.time.*;

class Check {
    static class TestClock extends Clock {
        Instant now = Instant.parse("2027-01-01T00:00:00Z");
        public ZoneId getZone() { return ZoneOffset.UTC; }
        public Clock withZone(ZoneId zone) { return this; }
        public Instant instant() { return now; }
    }

    public static void main(String[] args) {
        var clock = new TestClock();
        var tokens = new Tokens(clock, Duration.ofMinutes(10));
        var a = tokens.issue("ada");
        var b = tokens.issue("ada");
        Expect.that(!a.equals(b), "tokens must be unique");
        clock.now = clock.now.plus(Duration.ofMinutes(10)).minusMillis(1);
        Expect.equal("ada", tokens.userFor(a).orElse(null), "still valid just before expiry");
        clock.now = clock.now.plusMillis(1);
        Expect.that(tokens.userFor(a).isEmpty(), "expired at exactly ttl");
        Expect.equal(1, tokens.size(), "remove the expired token");
        Expect.that(tokens.userFor("nope").isEmpty(), "unknown token");
    }
}
