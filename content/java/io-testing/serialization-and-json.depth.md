## Going deeper

Java's built-in serialisation reconstructs arbitrary object graphs and has been a repeated source of remote code execution; do not deserialise untrusted data, and prefer JSON or a schema format. Compatibility matters more than syntax: readers should ignore unknown fields and supply defaults for missing ones, so old and new versions can run together during a deploy. Protocol Buffers and Avro make those rules explicit. Represent money as strings or integers and instants in ISO 8601 with an offset.

## Harder questions, answered

**Why did a large number change in the browser?** JavaScript numbers hold integers exactly only up to 2⁵³; send identifiers as strings.

**Which changes are safe?** Adding optional fields. Renaming, removing and changing types are not, without a transition.

## A worked example

```java
record OrderDto(String id, long totalCents, String currency, Instant createdAt) {
    OrderDto {
        Objects.requireNonNull(id);
        if (totalCents < 0) throw new IllegalArgumentException("negative total");
        if (currency == null) currency = "INR";   // added later, has a default
    }
}

ObjectMapper mapper = JsonMapper.builder()
        .addModule(new JavaTimeModule())
        .disable(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
        .build();
```

The wire type is separate from the domain class, so renaming a field in your code does not change your API. Old messages without `currency` still parse. Unknown fields from a newer producer are ignored. Create the mapper once and share it; it is thread-safe after configuration and costly to build.

## Common mistakes

- Returning database entities directly as JSON, leaking internal fields and triggering lazy loads.
- `double` for money.
- Dates as local time with no zone.
- Enabling polymorphic typing that lets the input name the class to create.
- Logging whole payloads containing personal data.

## What interviewers probe

The important topic is compatibility. Backward compatible means new code reads old data; forward compatible means old code reads new data; a rolling deployment needs both. Describe the expand, migrate and contract steps for changing a field. You may be asked about binary formats: Protobuf and Avro are smaller and faster with an explicit schema, at the cost of human readability and tooling. Mention that messages kept in a queue or a log may be read long after the code that wrote them is gone, so their compatibility matters even more than an API's.

## Check yourself

**Is adding an enum value safe?** Not for old readers that fail on unknown values. Configure a fallback value, or deploy readers first.

**Why send 64-bit IDs as strings?** JavaScript numbers are exact only up to 2⁵³, so larger IDs are silently rounded in the browser.

## Practice

Write a record, serialise it, then add a field and parse the old text with the new record, and the new text with the old one. Fix whatever fails. Then send a negative amount and a 10 MB body and make sure both are rejected with a clear message.

Keep a few real sample payloads from earlier versions in your tests. They catch an accidental rename before a consumer does, which is far cheaper than finding out from a failing service after a release.

## In one minute

Keep wire types separate from domain types, validate after parsing, limit sizes, represent money and time unambiguously and change schemas in steps that let old and new versions run together. Never deserialise untrusted bytes into arbitrary classes.

## One more question

**Where should the format be documented?** In a schema or example payloads kept next to the code and checked by tests, so it cannot drift from what is sent.
