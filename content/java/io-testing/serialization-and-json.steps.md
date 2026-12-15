## 1
`mapper.writeValueAsString(order)` walks the record's components and produces text. Decide the format of dates, money and enums deliberately: ISO-8601 strings, integer minor units and names. Large 64-bit IDs lose precision in JavaScript, so send them as strings.

## 2
Parsing only proves the input was JSON. A negative quantity or a missing field still gets through, so check the values in the record's constructor. Limit body size and nesting depth. Never use Java's built-in serialisation on untrusted bytes, which has allowed remote code execution.

## 3
New code reads old messages and old code reads new ones while both are live. Add fields as optional with defaults and ignore unknown ones. Do not rename or repurpose a field in one step: add the new one, write both, move readers and remove the old one later.
