// %% [lab] 20 | References, immutability and builders
// %%
import java.util.*;

class Main {
    static void change(List<String> names, String suffix) {
        names.add("added");
        names = new ArrayList<>();
        names.add("lost");
        suffix = suffix + "!";
    }

    public static void main(String[] args) {
        var names = new ArrayList<>(List.of("ada"));
        var suffix = "x";
        change(names, suffix);
        System.out.println(names + " " + suffix);
        System.out.println("😀".length() + " code units, " + "😀".codePointCount(0, 2) + " character");
    }
}
// %% [task] Slugs
// Write `Slug.of(String title)`: lower case (independent of the machine's locale), runs of anything
// that is not a letter or digit become a single `-`, with no `-` at either end. Cap the result at 40
// characters without leaving a trailing `-`.
// %% [starter]
class Slug {
    static String of(String title) {
        return title.toLowerCase().replace(' ', '-');
    }
}
// %% [hint]
// `replaceAll("[^\\p{L}\\p{N}]+", "-")`, then strip the ends, cut, and strip the end again.
// %% [solution]
import java.util.Locale;

class Slug {
    static String of(String title) {
        var s = title.toLowerCase(Locale.ROOT).replaceAll("[^\\p{L}\\p{N}]+", "-").replaceAll("^-|-$", "");
        return s.length() <= 40 ? s : s.substring(0, 40).replaceAll("-$", "");
    }
}
// %% [check]
import java.util.Locale;

class Check {
    public static void main(String[] args) {
        Locale.setDefault(Locale.forLanguageTag("tr-TR"));
        Expect.equal("title-ii", Slug.of("  TITLE: II! "), "punctuation and a Turkish default locale");
        Expect.equal("café-2", Slug.of("Café #2"), "keep letters from any language");
        var longOne = Slug.of("abcdefghi ".repeat(8));
        Expect.that(longOne.length() <= 40 && !longOne.endsWith("-"), "cap at 40 without a trailing dash, got " + longOne);
    }
}
