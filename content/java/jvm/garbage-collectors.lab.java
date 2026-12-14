// %% [lab] 30 | Compare what you are running
// %%
import java.lang.management.*;

class Main {
    public static void main(String[] args) {
        for (var gc : ManagementFactory.getGarbageCollectorMXBeans()) System.out.println(gc.getName());
        System.out.println("max heap MB: " + Runtime.getRuntime().maxMemory() / 1_048_576);
        System.out.println("This sandbox runs with -XX:+UseSerialGC, the usual choice for a tiny, single-core process.");
    }
}
// %% [task] Read a GC log
// Each log line is `"<pauseMillis> <heapAfterMB>"`. Write `GcReport.of(lines)` returning
// `Report(p99PauseMillis, maxPauseMillis, leakSuspected)`. p99 uses the nearest-rank method. A leak is
// suspected when heap-after-GC never goes down and ends at least 50% above where it started (needs at
// least 5 samples).
// %% [starter]
import java.util.*;

record Report(long p99PauseMillis, long maxPauseMillis, boolean leakSuspected) {}

class GcReport {
    static Report of(List<String> lines) {
        return new Report(0, 0, false);
    }
}
// %% [hint]
// Nearest rank: the value at position `ceil(0.99 * n)` (1-based) in the sorted pauses.
// %% [solution]
import java.util.*;

record Report(long p99PauseMillis, long maxPauseMillis, boolean leakSuspected) {}

class GcReport {
    static Report of(List<String> lines) {
        var pauses = new long[lines.size()];
        var heap = new long[lines.size()];
        for (int i = 0; i < lines.size(); i++) {
            var parts = lines.get(i).trim().split("\\s+");
            pauses[i] = Long.parseLong(parts[0]);
            heap[i] = Long.parseLong(parts[1]);
        }
        boolean rising = heap.length >= 5 && heap[heap.length - 1] * 2 >= heap[0] * 3;
        for (int i = 1; i < heap.length; i++) rising &= heap[i] >= heap[i - 1];
        Arrays.sort(pauses);
        int rank = (int) Math.ceil(0.99 * pauses.length);
        return new Report(pauses[rank - 1], pauses[pauses.length - 1], rising);
    }
}
// %% [check]
import java.util.*;
import java.util.stream.*;

class Check {
    public static void main(String[] args) {
        var leak = List.of("5 100", "7 110", "6 130", "9 150", "40 180");
        var r = GcReport.of(leak);
        Expect.equal(40L, r.maxPauseMillis(), "max");
        Expect.equal(40L, r.p99PauseMillis(), "with five samples p99 is the largest");
        Expect.that(r.leakSuspected(), "a floor that only rises");
        var healthy = IntStream.rangeClosed(1, 200).mapToObj(i -> i + " " + (100 + i % 7)).toList();
        Expect.equal(198L, GcReport.of(healthy).p99PauseMillis(), "nearest rank of 200 samples");
        Expect.that(!GcReport.of(healthy).leakSuspected(), "a sawtooth is normal");
        Expect.that(!GcReport.of(List.of("1 100", "1 300")).leakSuspected(), "too few samples");
    }
}
