## Real costs and memory

Each call uses a stack frame, so depth is memory. Stacks are limited: Python stops at about a thousand frames by default, and native threads overflow at some thousands to millions depending on frame and stack size. Most languages here do not eliminate tail calls. Memoisation trades memory for repeated work.

## Where it is used

Parsing, directory and tree traversal and divide-and-conquer. For input whose depth a user controls, such as nested JSON, set a limit or use an explicit stack.
