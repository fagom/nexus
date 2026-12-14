## Going deeper

Java's built-in serialisation reconstructs arbitrary object graphs and has been a repeated source of remote code execution; do not deserialise untrusted data, and prefer JSON or a schema format. Compatibility matters more than syntax: readers should ignore unknown fields and supply defaults for missing ones, so old and new versions can run together during a deploy. Protocol Buffers and Avro make those rules explicit. Represent money as strings or integers and instants in ISO 8601 with an offset.

## Harder questions, answered

**Why did a large number change in the browser?** JavaScript numbers hold integers exactly only up to 2⁵³; send identifiers as strings.

**Which changes are safe?** Adding optional fields. Renaming, removing and changing types are not, without a transition.
