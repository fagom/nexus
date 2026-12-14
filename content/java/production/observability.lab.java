// %% [lab] 40 | Measure a service
// %%
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;

class Main {
    public static void main(String[] args) {
        var registry = new SimpleMeterRegistry();
        registry.counter("orders", "status", "ok").increment();
        registry.counter("orders", "status", "ok").increment();
        System.out.println(registry.get("orders").tag("status", "ok").counter().count());
    }
}
// %% [task] Instrument a call
// `Instrumented.call(registry, route, action)` runs the action and records a timer
// `http.server.requests` tagged `route` and `outcome` (`ok` or `error`), rethrowing failures.
// The route tag must be the pattern: replace path segments that are all digits with `{id}`.
// %% [starter]
import io.micrometer.core.instrument.MeterRegistry;
import java.util.function.Supplier;

class Instrumented {
    static <T> T call(MeterRegistry registry, String route, Supplier<T> action) {
        return action.get();
    }
}
// %% [hint]
// `route.replaceAll("/\\d+(?=/|$)", "/{id}")`, and `registry.timer(name, "route", r, "outcome", o).record(duration)`.
// %% [solution]
import io.micrometer.core.instrument.MeterRegistry;
import java.time.Duration;
import java.util.function.Supplier;

class Instrumented {
    static <T> T call(MeterRegistry registry, String route, Supplier<T> action) {
        var pattern = route.replaceAll("/\\d+(?=/|$)", "/{id}");
        long start = System.nanoTime();
        var outcome = "error";
        try {
            T result = action.get();
            outcome = "ok";
            return result;
        } finally {
            registry.timer("http.server.requests", "route", pattern, "outcome", outcome)
                .record(Duration.ofNanos(System.nanoTime() - start));
        }
    }
}
// %% [check]
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;

class Check {
    public static void main(String[] args) {
        var registry = new SimpleMeterRegistry();
        Expect.equal("x", Instrumented.call(registry, "/users/7/orders/99", () -> "x"), "return the result");
        Instrumented.call(registry, "/users/8/orders/1", () -> "y");
        try {
            Instrumented.call(registry, "/users/9/orders/2", () -> { throw new IllegalStateException(); });
            Expect.that(false, "rethrow failures");
        } catch (IllegalStateException expected) { }
        var meters = registry.find("http.server.requests").timers();
        Expect.equal(2, meters.size(), "one series per route pattern and outcome");
        Expect.equal(2L, registry.get("http.server.requests").tags("route", "/users/{id}/orders/{id}", "outcome", "ok").timer().count(), "successes");
        Expect.equal(1L, registry.get("http.server.requests").tags("outcome", "error").timer().count(), "errors");
    }
}
