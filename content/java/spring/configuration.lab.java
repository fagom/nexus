// %% [lab] 35 | Typed settings
// %%
import java.util.Map;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.boot.context.properties.source.MapConfigurationPropertySource;

class Main {
    record Pool(int size, java.time.Duration timeout) {}

    public static void main(String[] args) {
        var source = new MapConfigurationPropertySource(Map.of("pool.size", "8", "pool.timeout", "2s"));
        System.out.println(new Binder(source).bind("pool", Pool.class).get());
    }
}
// %% [task] Refuse bad settings
// Make `Payments` bind from the prefix `payments` with a default of 3 `retries`. Construction must fail
// with `IllegalArgumentException` when `timeout` is missing, zero or negative, or `retries` is outside 0–5.
// %% [starter]
import java.time.Duration;
import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties("payments")
record Payments(Duration timeout, int retries) {}
// %% [hint]
// A compact constructor validates; `@DefaultValue("3") int retries` supplies the default.
// %% [solution]
import java.time.Duration;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.DefaultValue;

@ConfigurationProperties("payments")
record Payments(Duration timeout, @DefaultValue("3") int retries) {
    Payments {
        if (timeout == null || timeout.isZero() || timeout.isNegative()) throw new IllegalArgumentException("payments.timeout must be positive");
        if (retries < 0 || retries > 5) throw new IllegalArgumentException("payments.retries must be 0 to 5");
    }
}
// %% [check]
import java.time.Duration;
import java.util.Map;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.boot.context.properties.source.MapConfigurationPropertySource;

class Check {
    static Payments bind(Map<String, String> values) {
        return new Binder(new MapConfigurationPropertySource(values)).bind("payments", Payments.class).get();
    }

    static boolean refused(Map<String, String> values) {
        try {
            bind(values);
            return false;
        } catch (Exception e) {
            for (Throwable t = e; t != null; t = t.getCause()) if (t instanceof IllegalArgumentException) return true;
            return false;
        }
    }

    public static void main(String[] args) {
        Expect.equal(new Payments(Duration.ofMillis(500), 3), bind(Map.of("payments.timeout", "500ms")), "default retries");
        Expect.that(refused(Map.of("payments.retries", "1")), "a timeout is required");
        Expect.that(refused(Map.of("payments.timeout", "0s")), "zero timeout");
        Expect.that(refused(Map.of("payments.timeout", "1s", "payments.retries", "50")), "too many retries");
    }
}
