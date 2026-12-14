// %% [lab] 20 | Compile, run and read a stack trace
// Each cell is a complete program with a `Main` class. Run it, then change it.
// %%
class Main {
    public static void main(String[] args) {
        System.out.println("Java " + Runtime.version().feature());
        System.out.println("CPUs: " + Runtime.getRuntime().availableProcessors());
        System.out.println("Max heap MB: " + Runtime.getRuntime().maxMemory() / (1024 * 1024));
    }
}
// %% [md]
// This one fails on purpose. Find the first line of the trace that points into this code, and the cause underneath it.
// %%
class Main {
    static int parsePort(String text) {
        return Integer.parseInt(text);
    }

    public static void main(String[] args) {
        try {
            parsePort("80a");
        } catch (NumberFormatException e) {
            new IllegalStateException("bad configuration", e).printStackTrace();
        }
    }
}
// %% [task] A helpful failure
// Write `Ports.parse`. Return the port for a number from 1 to 65535. For anything else throw
// `IllegalArgumentException` whose message contains the text that was given, and keep the original
// exception as the cause when parsing failed.
// %% [starter]
class Ports {
    static int parse(String text) {
        return Integer.parseInt(text);
    }
}
// %% [hint]
// Trim the text, catch `NumberFormatException`, and pass it as the second constructor argument.
// %% [solution]
class Ports {
    static int parse(String text) {
        int port;
        try {
            port = Integer.parseInt(text.trim());
        } catch (NumberFormatException e) {
            throw new IllegalArgumentException("not a port number: '" + text + "'", e);
        }
        if (port < 1 || port > 65535) throw new IllegalArgumentException("port out of range: '" + text + "'");
        return port;
    }
}
// %% [check]
class Check {
    public static void main(String[] args) {
        Expect.equal(8080, Ports.parse(" 8080 "), "surrounding spaces are fine");
        for (var bad : new String[] {"80a", "0", "70000"}) {
            try {
                Ports.parse(bad);
                Expect.that(false, bad + " should be rejected");
            } catch (IllegalArgumentException e) {
                Expect.that(e.getMessage().contains(bad), "name the bad input in the message: " + bad);
                if (bad.equals("80a")) Expect.that(e.getCause() != null, "keep the cause when parsing fails");
            }
        }
    }
}
