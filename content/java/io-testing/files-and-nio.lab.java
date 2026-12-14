// %% [lab] 30 | Stream, then replace safely
// %%
import java.nio.file.*;
import java.util.stream.*;

class Main {
    public static void main(String[] args) throws Exception {
        var file = Files.createTempFile("log", ".txt");
        Files.write(file, IntStream.range(0, 100_000).mapToObj(i -> (i % 10 == 0 ? "ERROR " : "INFO ") + i).toList());
        try (var lines = Files.lines(file)) {
            System.out.println("errors: " + lines.filter(l -> l.startsWith("ERROR")).count());
        }
        System.out.println("bytes: " + Files.size(file));
    }
}
// %% [task] Safe upload storage
// Write `Store.save(base, name, content)`: resolve `name` inside `base` and reject anything that would
// escape it (`IllegalArgumentException`). Write atomically, replacing an existing file, leaving no
// temporary files behind. Return the final path.
// %% [starter]
import java.io.IOException;
import java.nio.file.*;

class Store {
    static Path save(Path base, String name, String content) throws IOException {
        return Files.writeString(base.resolve(name), content);
    }
}
// %% [hint]
// `base.resolve(name).normalize()` then `startsWith(base.normalize())`; `Files.createTempFile(base, ...)` and `Files.move(..., ATOMIC_MOVE, REPLACE_EXISTING)`.
// %% [solution]
import java.io.IOException;
import java.nio.file.*;

class Store {
    static Path save(Path base, String name, String content) throws IOException {
        var root = base.toAbsolutePath().normalize();
        var target = root.resolve(name).normalize();
        if (!root.equals(target.getParent())) throw new IllegalArgumentException("bad file name: " + name);
        var temp = Files.createTempFile(root, "upload", ".tmp");
        try {
            Files.writeString(temp, content);
            Files.move(temp, target, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
        } finally {
            Files.deleteIfExists(temp);
        }
        return target;
    }
}
// %% [check]
import java.nio.file.*;

class Check {
    public static void main(String[] args) throws Exception {
        var base = Files.createTempDirectory("store");
        var p = Store.save(base, "a.txt", "one");
        Store.save(base, "a.txt", "two");
        Expect.equal("two", Files.readString(p), "replace the content");
        for (var bad : new String[] {"../evil", "/etc/passwd", "a/../../x", ".."}) {
            try {
                Store.save(base, bad, "x");
                Expect.that(false, "reject " + bad);
            } catch (IllegalArgumentException expected) { }
        }
        try (var files = Files.list(base)) {
            Expect.equal(1L, files.count(), "no leftovers");
        }
    }
}
