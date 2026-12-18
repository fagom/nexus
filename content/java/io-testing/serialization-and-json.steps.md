## 1
### Write: object to bytes

Think of **posting a letter to a relative in another city**. The idea in your head can't travel; you must write it down in a language they understand, put it in an envelope, and send it. At the other end they read it and rebuild the idea. An object in memory is like the idea: it lives in one process's heap, as pointers and layouts that mean nothing outside it. To send it over a network, save it to a file or put it on a queue, you must **serialise** it into bytes with an agreed format, and the receiver **deserialises** it back.

The caption: *"A mapper such as Jackson turns records into JSON."* The picture shows one box: `record (object)`.

### A running example

```java
public record Booking(long id, String passenger, LocalDate travelDate, List<String> seats, Money fare) {}
public record Money(long paise, String currency) {}

var booking = new Booking(7001, "Asha Rao", LocalDate.of(2026, 12, 24), List.of("C2-41", "C2-42"), new Money(185000, "INR"));
```

### JSON, in one minute

**JSON** (JavaScript Object Notation) is text built from a few pieces: objects `{ "key": value }`, arrays `[ ... ]`, strings, numbers, `true`/`false`, and `null`. It is human-readable, supported by every language, and the default format for web APIs.

```json
{
  "id": 7001,
  "passenger": "Asha Rao",
  "travelDate": "2026-12-24",
  "seats": ["C2-41", "C2-42"],
  "fare": { "paise": 185000, "currency": "INR" }
}
```

### Jackson: the standard mapper

**Jackson** (`com.fasterxml.jackson`) is the most widely used Java JSON library (Spring Boot uses it by default). A **mapper** reads an object's structure and writes it in the target format:

```java
ObjectMapper mapper = new ObjectMapper()
        .registerModule(new JavaTimeModule())                       // support java.time types
        .disable(SerializationFeature.WRITE_DATES_AS_TIMESTAMPS);   // "2026-12-24", not [2026,12,24]

String json = mapper.writeValueAsString(booking);                    // object → JSON text
byte[] bytes = mapper.writeValueAsBytes(booking);                    // object → UTF-8 bytes
mapper.writeValue(Path.of("booking.json").toFile(), booking);        // object → file
```

How it works: Jackson uses **reflection** to discover the record components (or getters/fields on a classic class), turns each into a JSON property, and recurses into nested objects. Records are ideal: the component names are the property names, with no getters or annotations needed.

Create **one** `ObjectMapper` and reuse it (it is thread-safe once configured and expensive to build). Creating a new one per request is a common performance bug.

### Controlling the output

```java
public record Booking(
    long id,
    @JsonProperty("passenger_name") String passenger,         // rename a property
    @JsonFormat(pattern = "dd-MM-yyyy") LocalDate travelDate,  // custom date format
    @JsonIgnore String internalNote,                            // never written
    @JsonInclude(JsonInclude.Include.NON_NULL) String coupon,   // omitted when null
    List<String> seats) {}
```

| Need | Tool |
|---|---|
| Rename a field | `@JsonProperty("name")` |
| Hide a field (passwords, internal ids) | `@JsonIgnore`, or better: a separate **DTO** without the field |
| Omit nulls | `@JsonInclude(NON_NULL)` or a global setting |
| Pretty print | `mapper.writerWithDefaultPrettyPrinter()` (for logs and humans, not for the wire) |
| Enums | by name by default; avoid `ordinal` (breaks on reorder) |
| Money | **integers** (paise) or strings/`BigDecimal`: never `double` |
| Large numbers | JavaScript clients lose precision above 2⁵³ (9,007,199,254,740,992); send 64-bit ids as strings if a browser reads them |
| Dates and times | ISO-8601 strings in UTC (`2026-12-24T09:30:00Z`); never ad-hoc formats |

### Don't serialise your domain model directly

A subtle design point: the JSON your API emits becomes a **public contract**. If you serialise a database entity, every field you ever add (an internal flag, a password hash, lazy-loaded relations that trigger queries) leaks out, and renaming a Java field silently breaks every client. Use a **separate response type** (a DTO) for the wire format and map to it deliberately:

```java
public record BookingResponse(long id, String passenger, LocalDate travelDate, List<String> seats) {
    static BookingResponse from(Booking b) { return new BookingResponse(b.id(), b.passenger(), b.travelDate(), b.seats()); }
}
```

This way the domain model can change without breaking clients, and sensitive fields can't leak by accident.

### Other formats and when to choose them

| Format | Strengths | Weaknesses | Typical use |
|---|---|---|---|
| **JSON** | Readable, universal, schemaless | Verbose, slower, no binary, no comments, number ambiguity | Public APIs, config, logs |
| **Protocol Buffers** (protobuf) | Compact (3–10× smaller), fast, schema with generated code, strict evolution rules | Not human-readable; needs the schema | gRPC, internal service calls, storage |
| **Avro** | Schema travels with the data or via a registry; good for evolution | Needs a schema registry | Kafka, data pipelines |
| **MessagePack / CBOR** | JSON-like but binary | Less tooling | Compact JSON-ish payloads |
| **XML** | Mature tooling, namespaces, schemas | Verbose | Legacy and enterprise integrations (SOAP) |
| **CSV** | Simple tables | No nesting, quoting pitfalls | Spreadsheets, exports |
| **YAML** | Readable config | Indentation traps, many surprising type coercions (`no` becomes `false`) | Configuration |
| **Java native serialisation** | Built in | Insecure, brittle, Java-only | **Avoid** (below) |

Typical sizes for the booking above: JSON ≈ 150 bytes; protobuf ≈ 50 bytes.

### Why Java's built-in serialisation is avoided

Java has `implements Serializable` with `ObjectOutputStream`/`ObjectInputStream`. It looks convenient and is a trap:

1. **Security:** deserialising untrusted bytes can instantiate arbitrary classes on the classpath and run code during reconstruction. **Deserialisation gadget chains** have been behind remote-code-execution bugs in countless products (Apache Commons Collections, WebLogic, Jenkins, and many more). Oracle's own guidance is to avoid it, and the JDK has added serialisation filters (JEP 290/415) as a mitigation
2. **Brittle:** the byte format is tied to class structure; a small refactor (renaming a field, moving a class) breaks old data (`InvalidClassException`) unless you manage `serialVersionUID` and custom methods carefully
3. **Java-only:** no other language can read it
4. **Bypasses constructors:** objects are built without running constructors, so invariants and validation can be skipped
5. **Large and slow** compared with schema-based formats

Effective Java (Joshua Bloch) advises: *"The best way to avoid serialization exploits is never to deserialize anything."* Use JSON, protobuf or Avro with explicit schemas. If you inherit `Serializable` code (e.g. HTTP session replication), restrict the allowed classes with a filter and plan the migration.

### Reading the diagram

One box: `record (object)`. **The object is the one thing only your program understands; the next box, the mapper, is where it is translated into something other programs can read.** Say why returning a database entity directly from an API is risky.

### What an interviewer will push on

*"How do you convert an object to JSON in Java?"* "With a mapper such as Jackson: a single shared, configured `ObjectMapper` reads the record's components by reflection and writes JSON, with annotations or a separate DTO for renames and hidden fields, and ISO-8601 strings for dates."

*"Why avoid Java native serialisation?"* "Deserialising untrusted data can instantiate arbitrary classes and execute code, which has caused many remote-code-execution vulnerabilities; it's also brittle across code changes, Java-only, and bypasses constructors. I use JSON, protobuf or Avro instead."

> **New words**
> - **Serialise / deserialise:** object to bytes / bytes to object.
> - **JSON:** a text format of objects, arrays and primitives.
> - **Jackson / `ObjectMapper`:** the standard Java JSON library and its main class.
> - **DTO (data transfer object):** a type shaped for the wire format.
> - **Reflection:** inspecting classes at run time.
> - **Protobuf / Avro:** compact schema-based binary formats.
> - **Gadget chain:** classes chained to run code during deserialisation.
> - **ISO-8601:** the standard date and time text format.

### Check yourself

**1. Why create the `ObjectMapper` once and reuse it?**
It's expensive to build and thread-safe after configuration, so one shared instance is faster.

**2. Why send money as integer paise instead of `double`?**
Floating-point can't represent decimal amounts exactly, causing rounding errors.

## 2
### Read: bytes to object

The reverse direction is where security lives. The caption: *"Validate after parsing; the input is untrusted."* The picture adds `mapper (writes)` and `JSON (wire)`: `record → mapper → JSON`.

### Parsing

```java
Booking b = mapper.readValue(json, Booking.class);                   // JSON text → record
Booking b2 = mapper.readValue(Path.of("booking.json").toFile(), Booking.class);
List<Booking> list = mapper.readValue(json, new TypeReference<List<Booking>>() {});   // generics need a TypeReference
JsonNode tree = mapper.readTree(json);                                // generic tree: when the shape isn't fixed
String name = tree.path("passenger").asText("unknown");               // path() never throws on missing: safe navigation
```

(`TypeReference` is needed because generic type arguments are erased at run time, as the generics lesson explained.)

Jackson matches JSON property names to record components, converts types (string `"2026-12-24"` → `LocalDate`), and calls the constructor. The result is a normal Java object.

### What can go wrong when parsing

Everything arriving from outside (an API request, a queue message, a file upload, a partner's feed) is **untrusted** no matter how friendly the sender looks. Common failure modes:

| Input | What happens |
|---|---|
| Malformed JSON (`{"id": 7`) | `JsonParseException` |
| Wrong type (`"id": "abc"`) | `InvalidFormatException` / `MismatchedInputException` |
| Missing property | The component is `null` (or `0`/`false` for primitives) **silently** |
| Extra property | By default `UnrecognizedPropertyException` (strict); often configured to ignore |
| `null` for a required field | A `null` slips inside your "valid" object |
| Number overflow, huge numbers | `Integer` overflow error, or a giant `BigInteger` |
| Deeply nested arrays | Stack overflow / DoS (Jackson now limits nesting depth, default 1,000) |
| A 2 GB body | Out-of-memory unless the server limits request size |
| Strange strings (emoji, zero-width characters, "../") | Passes the parser, still dangerous downstream |
| Polymorphic type hints (`@class`) | **Remote code execution** via "default typing" in older Jackson configs |

A missing property turning into `null` is the most common: the parser considers the JSON well-formed, and your code later throws `NullPointerException` three layers down.

### Validate after parsing

Parsing only checks **syntax and types**. You still must check **meaning**:

```java
public record BookingRequest(String passenger, LocalDate travelDate, List<String> seats) {
    public BookingRequest {                                              // compact constructor: runs during deserialisation too
        if (passenger == null || passenger.isBlank()) throw new IllegalArgumentException("passenger is required");
        if (passenger.length() > 100) throw new IllegalArgumentException("passenger too long");
        Objects.requireNonNull(travelDate, "travelDate is required");
        if (seats == null || seats.isEmpty() || seats.size() > 6) throw new IllegalArgumentException("1 to 6 seats required");
        seats = List.copyOf(seats);
    }
}
```

Or with Bean Validation annotations (`@NotBlank`, `@Size(max = 100)`, `@NotEmpty`, `@Valid`) enforced by the framework (the Spring validation lesson). Business rules (is the date in the future? does the seat exist? is it free?) belong in the service, not in the parser.

Principles:

1. **Allow-list, not block-list:** state what is valid, reject everything else
2. **Limit sizes:** body length, string length, collection size, nesting depth
3. **Reject early** with a clear 400 response naming the field
4. **Never echo raw invalid input** into errors, logs or HTML without escaping (log injection, XSS)
5. **Don't trust client-computed values:** price, user id, role, discount: recompute or look up server-side
6. **Normalise** where needed: trim, Unicode normalise, lower-case emails, before comparing or storing

### Configure strictness deliberately

```java
mapper.configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);    // tolerant reader (step 3)
mapper.configure(DeserializationFeature.FAIL_ON_NULL_FOR_PRIMITIVES, true);     // missing "id" → error, not silent 0
mapper.configure(DeserializationFeature.FAIL_ON_TRAILING_TOKENS, true);         // reject "{...} garbage"
mapper.configure(DeserializationFeature.USE_BIG_DECIMAL_FOR_FLOATS, true);      // exact decimals
mapper.enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION);                    // reject {"a":1,"a":2}
```

Two settings pull in different directions: **strict** on required fields and types (so mistakes are caught), **tolerant** of unknown extra fields (so evolution works, step 3).

### Security: polymorphism and "default typing"

Jackson can write the class name into JSON so it knows which subclass to rebuild (`"@class": "com.shop.Card"`). If a parser lets the **input** choose any class (`enableDefaultTyping` in old versions), an attacker can name a class whose construction has dangerous side effects, which is the JSON equivalent of the native serialisation problem; it produced a long series of CVEs. Rules: never enable default typing for untrusted input; use `@JsonTypeInfo` with an explicit **allow-list** of subtypes (or sealed interfaces with `@JsonSubTypes`), and keep Jackson up to date.

```java
@JsonTypeInfo(use = JsonTypeInfo.Id.NAME, property = "type")
@JsonSubTypes({ @JsonSubTypes.Type(value = Card.class, name = "card"), @JsonSubTypes.Type(value = Upi.class, name = "upi") })
sealed interface Payment permits Card, Upi {}
```

### Streaming parse for huge input

`readValue` loads a whole document. For a multi-gigabyte JSON array, stream the tokens or read records one by one:

```java
try (JsonParser p = mapper.getFactory().createParser(inputStream)) {
    if (p.nextToken() != JsonToken.START_ARRAY) throw new IllegalStateException("expected array");
    while (p.nextToken() == JsonToken.START_OBJECT) {
        Booking b = mapper.readValue(p, Booking.class);           // one element at a time
        handle(b);
    }
}
```

Or use **JSON Lines** (one JSON object per line): each line is parsed independently, files split easily, and `Files.lines` works (the previous lesson's streaming).

### Error handling at the edge

A parsing failure from a client is a **client error (400)**, not a server error (500). Catch Jackson's exceptions at the boundary and map them to a clear, safe message:

```java
@ExceptionHandler(HttpMessageNotReadableException.class)
ResponseEntity<Problem> unreadable(HttpMessageNotReadableException e) {
    return ResponseEntity.badRequest().body(new Problem("invalid_json", "Request body is malformed or has a wrong field type."));
}
```

Don't return the parser's full message to the client: it can reveal internal class and field names. Log the details server-side.

### Reading the diagram

Three boxes: `record (object)`, `mapper (writes)` and `JSON (wire)`. **Arrows go left to right for writing; reading runs the same path backwards, and the further a byte travels from the sender's code the less you can trust it.** Say what the parser does for a missing `id` field when the record component is a primitive `long`, and how you would make that an error.

### What an interviewer will push on

*"What do you do with JSON from an external client?"* "Treat it as untrusted: parse with size and depth limits, validate required fields, ranges and formats in compact constructors or Bean Validation, return a 400 with a safe message on failure, never trust client-supplied prices or ids, and avoid polymorphic type resolution driven by the input."

*"Why isn't a successful parse the same as valid input?"* "The parser only checks syntax and types. A missing field can become null or zero, values can be out of range, and business rules can be broken, so I validate meaning after parsing."

> **New words**
> - **Untrusted input:** data from outside your control.
> - **Validation:** checking that data is meaningful and allowed.
> - **Allow-list:** accepting only explicitly permitted values.
> - **`JsonNode` / tree model:** a generic JSON structure.
> - **`TypeReference`:** captures a generic type for Jackson.
> - **Default typing:** letting input name the class to build (dangerous).
> - **JSON Lines:** one JSON object per line.
> - **CVE:** a publicly numbered security vulnerability.

### Check yourself

**1. A required `"id"` is missing from JSON. What does Jackson produce for a `long id` component?**
`0`, silently, unless `FAIL_ON_NULL_FOR_PRIMITIVES` or validation catches it.

**2. Why must the HTTP status for malformed JSON be 400 rather than 500?**
The client sent a bad request; it is not a server failure.

## 3
### Evolve: old and new at once

Formats outlive code. The caption: *"During a rollout both versions run side by side."* The picture's last box: `older reader (ignores extras)`.

### The rollout problem

You add a field, `gstNumber`, to the booking. You deploy the new version to 3 of 10 servers; the other 7 still run the old code for a few minutes (a **rolling deployment**). For that window:

- **New servers write** JSON with the extra `gstNumber` field, onto a queue or database that **old servers read**
- **Old servers write** JSON without it, which **new servers read**
- Messages already sitting in a queue were written by *yesterday's* code and will be read by tomorrow's
- Mobile apps and partner systems you can't upgrade keep sending the old shape for months or years

So at any time, readers and writers are **different versions**. A format change that breaks either direction causes an outage mid-deploy.

```
      writer v2 ──{ id, passenger, gstNumber }──▶ reader v1 (must not choke on gstNumber)
      writer v1 ──{ id, passenger }─────────────▶ reader v2 (must cope with gstNumber missing)
```

Two compatibility directions, each with a name:

| Compatibility | Meaning | Rule of thumb |
|---|---|---|
| **Backward compatible** | **New** readers can read **old** data | New fields must be optional or have defaults |
| **Forward compatible** | **Old** readers can read **new** data | Old readers must ignore fields they don't know |

For a zero-downtime rollout you need **both**.

### The tolerant reader pattern

(Martin Fowler / Postel's law: *"be conservative in what you send, liberal in what you accept"*, applied carefully.)

- **Ignore unknown fields** rather than failing:

```java
mapper.configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);
// or per class:
@JsonIgnoreProperties(ignoreUnknown = true)
public record Booking(long id, String passenger) {}
```

- **Take only what you need:** don't bind to a whole structure when you use two fields; fewer fields means fewer breakages
- **Default missing fields sensibly** (an empty list, a `null` meaning "not provided", a documented default), then validate what is truly required
- **Be careful with enums:** an unknown enum value (`"status": "REFUNDED"` from a newer writer) throws by default; configure `READ_UNKNOWN_ENUM_VALUES_USING_DEFAULT_VALUE` with an `UNKNOWN` member, and handle it explicitly

Tolerant is not "accept anything": still validate the fields you rely on. The aim is to ignore *extra* information, not *invalid* information.

### Safe and unsafe changes

| Change | Safe? | Notes |
|---|---|---|
| Add an **optional** field | ✅ | Old readers ignore it; new readers default it |
| Add a **required** field | ❌ | Old writers don't send it: new readers fail on old messages |
| Remove an optional field | ✅ (after readers stop using it) | Stop reading it first, then stop writing it |
| Remove a required field | ❌ | Old readers break |
| Rename a field | ❌ | It's a remove plus an add: do it in stages with both names for a while |
| Change a field's **type** (`int` → `string`) | ❌ | Add a new field with a new name instead |
| Change a field's **meaning** or unit (seconds → ms) | ❌❌ | The worst kind: nothing fails, values are silently wrong |
| Add an enum value | ⚠️ | Safe only if readers handle unknown values |
| Reorder fields in JSON | ✅ | Order is irrelevant in JSON (but not in protobuf field *numbers*) |
| Reuse a removed protobuf field number | ❌ | Old data would be misread; **reserve** retired numbers |

### The expand–migrate–contract pattern

To make a breaking change (renaming `passenger` to `passengerName`) in a system you can't stop:

1. **Expand:** deploy readers that accept **both** names; writers still emit the old one
2. **Migrate:** deploy writers that emit **both** names (or the new one, with the old kept for compatibility); backfill stored data
3. **Contract:** once no old readers or old data remain (check metrics, wait out the longest retention), remove the old name

Each step is independently deployable and reversible. It takes longer than a rename, and is the only way that doesn't cause an outage. The same pattern applies to database columns, API fields, queue message shapes and cache keys.

### Version where it helps

- **URL or header versioning** for public APIs (`/v2/bookings`, `Accept: application/vnd.shop.v2+json`) when a break is unavoidable; run both for a deprecation period, with usage metrics to know when v1 is quiet
- **A `schemaVersion` field** inside stored documents and events, so readers can branch: `if (event.schemaVersion() < 2) upgrade(event)`; **upcasting** old events on read is common in event-sourced systems
- **Schema registries** (Confluent for Avro/protobuf/JSON Schema) enforce compatibility **at publish time**: a producer that would break a consumer is rejected before it deploys
- **Contract tests** (Pact, Spring Cloud Contract) verify that provider and consumer agree on the shape in CI

### Protobuf and Avro rules

Schema-based formats bake evolution in:

- **Protobuf:** fields are identified by **number**, not name. Adding fields with new numbers is safe; unknown fields are preserved or skipped; **never change a field's number or type**; mark removed numbers `reserved`; required fields were removed in proto3 because they made evolution impossible
- **Avro:** reader and writer schemas are resolved against each other; adding a field needs a **default**; field renames use `aliases`

### Test compatibility

```java
@Test void readsPayloadsWrittenByThePreviousVersion() throws Exception {
    String v1 = Files.readString(Path.of("src/test/resources/booking-v1.json"));        // a frozen sample from last release
    Booking b = mapper.readValue(v1, Booking.class);
    assertEquals("Asha Rao", b.passenger());
    assertNull(b.gstNumber());                                                           // missing field → default
}
@Test void ignoresFieldsFromTheNextVersion() throws Exception {
    String future = "{\"id\":1,\"passenger\":\"A\",\"somethingNew\":true}";
    assertDoesNotThrow(() -> mapper.readValue(future, Booking.class));
}
```

Keep **golden files** of real payloads from each released version in the test resources, and run them in CI forever: they catch the accidental rename that would otherwise show up in production at 3 a.m.

### Operational habits

- **Log and metric** unknown or invalid messages instead of dropping silently; route unparseable queue messages to a **dead-letter queue** for inspection
- **Write in the old format first, read the new format first:** deploy readers before writers
- **Never rely on field order** or on "all clients upgrade together"
- **Document** the schema and the compatibility policy (what you promise not to break)
- **Keep payloads small** and avoid embedding whole domain objects: the more fields in the wire format, the more can break

### The whole answer, in one minute

> "Serialisation turns objects into bytes with a format; I use JSON via a shared Jackson `ObjectMapper` (or protobuf and Avro for internal, schema-driven traffic), with separate DTOs so the public contract doesn't leak internals, and I avoid Java native serialisation because deserialising untrusted data can run code and it's brittle. Input is untrusted, so after parsing I validate required fields, ranges, sizes and business rules, and return a 400 for bad input. Formats must evolve while old and new versions run together during rollouts, so I follow the tolerant-reader approach: add only optional fields, ignore unknown ones, handle unknown enum values, never change types or meanings, and make breaking changes through expand–migrate–contract. I keep golden payloads from released versions in tests and use contract tests or a schema registry to catch breaks before deploy."

### Reading the diagram

Four boxes: `record (object)`, `mapper (writes)`, `JSON (wire)` and `older reader (ignores extras)`. **The wire sits between two programs of different ages; the last box is the old reader surviving a new field because it ignores what it doesn't know.** Say which two compatibility directions a rolling deployment requires, and what a new reader must do when an old message lacks a field.

### What an interviewer will push on

*"How do you evolve a message or API format without downtime?"* "Make additive, optional changes; readers ignore unknown fields and default missing ones; never change types or meanings; and do breaking changes in expand, migrate and contract phases, so versions can coexist during rolling deployments and old messages in queues. Schema registries and contract tests enforce compatibility."

*"What's the difference between backward and forward compatibility?"* "Backward means new code can read old data; forward means old code can read new data. A rolling deployment needs both because old and new versions read each other's output."

> **New words**
> - **Backward / forward compatibility:** new reads old / old reads new.
> - **Tolerant reader:** a reader that ignores what it doesn't need or know.
> - **Rolling deployment:** upgrading servers a few at a time.
> - **Expand–migrate–contract:** staged breaking change.
> - **Schema registry:** a service enforcing schema compatibility.
> - **Upcasting:** converting an old event to the new shape on read.
> - **Golden file:** a saved real payload used as a test fixture.
> - **Dead-letter queue:** where unprocessable messages are parked.

### Check yourself

**1. Is adding a required field to a message backward compatible?**
No: old writers don't send it, so new readers fail on old messages.

**2. What are the three phases of making a breaking change safely?**
Expand (accept both), migrate (write both or the new), contract (remove the old).
