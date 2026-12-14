### What this is about
Java passes references **by value**: a method can change the object you gave it but cannot swap your variable. Strings never change. Then you make URL slugs, where locale bites.

### What you need to know
- Reassigning a parameter affects only the method's copy.
- String methods return new strings.
- `toLowerCase(Locale.ROOT)`: in a Turkish locale, `I` otherwise becomes a dotless `ı`.
- Regex `\p{L}` is any letter, `\p{N}` any digit.

### What you'll do
Run the first cell and predict the output. Then do the task.

## Task 1
Write `static String of(String title)` in class `Slug`.
- Lower case, whatever the machine's locale.
- Each run of characters that are not letters or digits becomes one `-`.
- No `-` at either end.
- At most 40 characters, with no `-` left at the end after cutting.

**Example:** `"  TITLE: II! "` gives `title-ii`, and `"Café #2"` gives `café-2`.
