// %% [lab] 25 | Causes, suppression and cleanup
// %%
class Main {
    static class Noisy implements AutoCloseable {
        final String name;
        Noisy(String name) { this.name = name; System.out.println("open " + name); }
        @Override public void close() { System.out.println("close " + name); }
    }

    public static void main(String[] args) {
        try (var a = new Noisy("a"); var b = new Noisy("b")) {
            throw new IllegalStateException("work failed");
        } catch (IllegalStateException e) {
            System.out.println("caught: " + e.getMessage());
        }
    }
}
// %% [task] Copy records safely
// `Copier.copy(source, sink)` reads until `source.next()` returns null and writes each record. Both
// must be closed however it ends. Wrap a `RuntimeException` from reading or writing in
// `CopyFailed` whose message names how many records were already written, keeping the cause.
// %% [starter]
interface Source extends AutoCloseable { String next(); @Override void close(); }
interface Sink extends AutoCloseable { void write(String record); @Override void close(); }

class CopyFailed extends RuntimeException {
    CopyFailed(String message, Throwable cause) { super(message, cause); }
}

class Copier {
    static int copy(Source source, Sink sink) {
        int written = 0;
        for (String r; (r = source.next()) != null; written++) sink.write(r);
        source.close();
        sink.close();
        return written;
    }
}
// %% [solution]
interface Source extends AutoCloseable { String next(); @Override void close(); }
interface Sink extends AutoCloseable { void write(String record); @Override void close(); }

class CopyFailed extends RuntimeException {
    CopyFailed(String message, Throwable cause) { super(message, cause); }
}

class Copier {
    static int copy(Source source, Sink sink) {
        int written = 0;
        try (source; sink) {
            for (String r; (r = source.next()) != null; written++) sink.write(r);
        } catch (RuntimeException e) {
            throw new CopyFailed("copy failed after " + written + " records", e);
        }
        return written;
    }
}
// %% [check]
import java.util.*;

class Check {
    static int closed;

    static Source source(String... records) {
        var it = Arrays.asList(records).iterator();
        return new Source() {
            public String next() { return it.hasNext() ? it.next() : null; }
            public void close() { closed++; }
        };
    }

    static Sink sink(int failAt) {
        var out = new ArrayList<String>();
        return new Sink() {
            public void write(String r) {
                if (out.size() == failAt) throw new IllegalStateException("disk full");
                out.add(r);
            }
            public void close() { closed++; }
        };
    }

    public static void main(String[] args) {
        Expect.equal(2, Copier.copy(source("a", "b"), sink(99)), "records written");
        Expect.equal(2, closed, "close both on success");
        closed = 0;
        try {
            Copier.copy(source("a", "b", "c"), sink(2));
            Expect.that(false, "the failure must be reported");
        } catch (CopyFailed e) {
            Expect.that(e.getMessage().contains("2"), "say how many were written: " + e.getMessage());
            Expect.equal("disk full", e.getCause().getMessage(), "keep the cause");
        }
        Expect.equal(2, closed, "close both on failure");
    }
}
