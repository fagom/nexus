// %% [lab] 40 | Simulate a consumer
// %%
import java.util.*;

class Main {
    public static void main(String[] args) {
        for (var key : new String[] {"ada", "bo", "cy", "ada"}) System.out.println(key + " -> partition " + Math.floorMod(key.hashCode(), 3));
    }
}
// %% [task] Process, commit, dead-letter
// `Consumer.run(log, committed, handler, dead, maxAttempts)` processes `log` from offset `committed`.
// Each message is tried up to `maxAttempts` times; if all fail, add it to `dead` and move on. If the
// handler throws `Shutdown`, stop immediately. Return the new committed offset: the index of the first
// message not finished.
// %% [starter]
import java.util.*;

class Shutdown extends RuntimeException {}

class Consumer {
    static int run(List<String> log, int committed, java.util.function.Consumer<String> handler, List<String> dead, int maxAttempts) {
        for (var message : log) handler.accept(message);
        return log.size();
    }
}
// %% [solution]
import java.util.*;

class Shutdown extends RuntimeException {}

class Consumer {
    static int run(List<String> log, int committed, java.util.function.Consumer<String> handler, List<String> dead, int maxAttempts) {
        int offset = committed;
        next:
        while (offset < log.size()) {
            for (int attempt = 1; attempt <= maxAttempts; attempt++) {
                try {
                    handler.accept(log.get(offset));
                    offset++;
                    continue next;
                } catch (Shutdown e) {
                    return offset;
                } catch (RuntimeException e) {
                    // try again
                }
            }
            dead.add(log.get(offset++));
        }
        return offset;
    }
}
// %% [check]
import java.util.*;

class Check {
    public static void main(String[] args) {
        var log = List.of("a", "b", "poison", "flaky", "c", "d");
        var done = new ArrayList<String>();
        var dead = new ArrayList<String>();
        var flaky = new int[1];
        java.util.function.Consumer<String> handler = m -> {
            if (m.equals("poison")) throw new IllegalArgumentException();
            if (m.equals("flaky") && ++flaky[0] < 3) throw new IllegalStateException();
            if (m.equals("c")) throw new Shutdown();
            done.add(m);
        };
        int offset = Consumer.run(log, 1, handler, dead, 3);
        Expect.equal(4, offset, "stop before the unfinished message");
        Expect.equal(List.of("b", "flaky"), done, "resume from the committed offset");
        Expect.equal(List.of("poison"), dead, "set the poison message aside");
        Expect.equal(6, Consumer.run(log, offset, done::add, dead, 3), "and continue later");
    }
}
