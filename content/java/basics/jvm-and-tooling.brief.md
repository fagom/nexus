### What this is about
Java code compiles to bytecode that the **JVM** runs. When it fails you get a stack trace, and reading it is the first skill: which line of yours, and what was the real cause.

### What you need to know
- A program starts at `public static void main(String[] args)`.
- Read a trace from the top, then look for `Caused by:`, the original failure.
- `Integer.parseInt` throws `NumberFormatException` on bad text.
- `new IllegalArgumentException(message, cause)` keeps the original error.

### What you'll do
Run both cells, finding the line and cause in the second. Then do the task.

## Task 1
Write `static int parse(String text)` in class `Ports`.
- Spaces around the number are fine.
- **Return** a port from 1 to 65535.
- Otherwise throw `IllegalArgumentException` with the given text in the message.
- If parsing failed, pass the original exception as the **cause**.
