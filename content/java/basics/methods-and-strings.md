## Methods

A method has a name, parameters and a return type; overloads share a name and differ in parameters. Java is always pass-by-value. For an object, the value copied is the reference, so a method can change the object but cannot make the caller's variable point elsewhere. Varargs (`String... parts`) accept any number of arguments as an array.

## Strings

Strings are immutable sequences of UTF-16 code units. Compare with `equals`, not `==`. Concatenating in a loop creates a new string each time, which is quadratic; use `StringBuilder`. Text blocks (`""" ... """`) hold multi-line JSON or SQL readably, and `formatted` fills placeholders.

A character outside the basic plane, such as many emoji, takes two `char`s. `length()` counts code units, not what a person sees; use `codePoints()` when that matters.

## Decisions and trade-offs

- **Return null, empty or Optional?** Return empty collections and strings, never null. Use `Optional` for a return value that may be absent.
- **Parameters:** more than three or four positional arguments, especially of the same type, invite mistakes. Group them in a record.
- **Formatting:** `+` is fine for a few parts. `formatted` reads better but is slower; do not use it in a hot loop without measuring.

## How it fails

- Text read with the wrong charset becomes garbage. Since Java 18 the default is UTF-8, but say it anyway at boundaries.
- `"TITLE".toLowerCase()` in a Turkish locale does not give `"title"`. Use `Locale.ROOT` for keys and protocol values.
- Building SQL or shell commands by concatenation allows injection. Bind parameters instead.
- Logging whole request bodies leaks passwords and personal data.

## In production

Bound the size of any string you accept. Normalise identifiers (trim, case, Unicode form) once, at the edge, so the same user cannot exist twice. Keep secrets out of `toString` and exception messages, because both end up in logs that many people can read.
