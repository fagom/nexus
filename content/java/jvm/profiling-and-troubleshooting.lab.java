// %% [lab] 30 | Read your own threads
// %%
import java.lang.management.*;
import java.util.concurrent.locks.*;

class Main {
    public static void main(String[] args) throws Exception {
        var lock = new ReentrantLock();
        lock.lock();
        var waiter = new Thread(lock::lock, "waiting-for-lock");
        waiter.setDaemon(true);
        waiter.start();
        Thread.sleep(100);
        for (var info : ManagementFactory.getThreadMXBean().dumpAllThreads(false, false)) {
            if (info.getThreadName().startsWith("waiting")) System.out.println(info.getThreadName() + " " + info.getThreadState() + " " + info.getLockName());
        }
    }
}
// %% [task] Summarise a thread dump
// Given `ThreadSample(String name, String state, String topFrame)`, write `Triage.summarise(samples)`
// returning lines `"<count> <state> <topFrame>"` for every group that is not `RUNNABLE`, largest first,
// ties by frame name. Also `Triage.saturated(samples, prefix)`: true when at least 90% of the threads
// whose names start with `prefix` are not `RUNNABLE` (false if there are none).
// %% [starter]
import java.util.*;

record ThreadSample(String name, String state, String topFrame) {}

class Triage {
    static List<String> summarise(List<ThreadSample> samples) { return List.of(); }
    static boolean saturated(List<ThreadSample> samples, String prefix) { return false; }
}
// %% [solution]
import java.util.*;
import java.util.stream.*;

record ThreadSample(String name, String state, String topFrame) {}

class Triage {
    static List<String> summarise(List<ThreadSample> samples) {
        record Group(String state, String frame) {}
        return samples.stream()
            .filter(s -> !s.state().equals("RUNNABLE"))
            .collect(Collectors.groupingBy(s -> new Group(s.state(), s.topFrame()), Collectors.counting()))
            .entrySet().stream()
            .sorted(Comparator.<Map.Entry<Group, Long>>comparingLong(Map.Entry::getValue).reversed()
                .thenComparing(e -> e.getKey().frame()))
            .map(e -> e.getValue() + " " + e.getKey().state() + " " + e.getKey().frame())
            .toList();
    }

    static boolean saturated(List<ThreadSample> samples, String prefix) {
        var pool = samples.stream().filter(s -> s.name().startsWith(prefix)).toList();
        long stuck = pool.stream().filter(s -> !s.state().equals("RUNNABLE")).count();
        return !pool.isEmpty() && stuck * 10 >= pool.size() * 9L;
    }
}
// %% [check]
import java.util.*;
import java.util.stream.*;

class Check {
    public static void main(String[] args) {
        var samples = new ArrayList<ThreadSample>();
        for (int i = 0; i < 9; i++) samples.add(new ThreadSample("http-" + i, "WAITING", "HikariPool.getConnection"));
        samples.add(new ThreadSample("http-9", "RUNNABLE", "Json.write"));
        samples.add(new ThreadSample("gc-1", "BLOCKED", "Cache.get"));
        Expect.equal(List.of("9 WAITING HikariPool.getConnection", "1 BLOCKED Cache.get"), Triage.summarise(samples), "group what is waiting");
        Expect.that(Triage.saturated(samples, "http-"), "9 of 10 request threads wait for a connection");
        samples.add(new ThreadSample("http-10", "RUNNABLE", "x"));
        Expect.that(!Triage.saturated(samples, "http-"), "below 90%");
        Expect.that(!Triage.saturated(samples, "none-"), "no such threads");
    }
}
