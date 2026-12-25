---
title: A letter to a relative
level: intermediate
minutes: 10
summary: "You can't send a memory by post. You write a letter, and the other person reads it with their own head. JSON is this letter between programs. How to map it to records, what must be able to change, and why Java's own serialisation is dangerous."
outcomes:
  - Turn records into JSON and back
  - Change formats without breaking anybody
  - Represent dates and money correctly
  - Avoid Java serialisation
key_points:
  - Your JSON is a contract. Your classes aren't.
  - So records of their own for the outside, not the database entity.
  - Ignore unknown fields. Add only, never rename.
  - Dates as ISO-8601 with a zone, money as a string or in the smallest unit.
  - Never deserialise foreign bytes with ObjectInputStream.
references:
  - {kind: code, title: "jackson-databind", url: "https://github.com/FasterXML/jackson-databind", source: FasterXML, minutes: 12, why: "Its README is a good five-minute introduction to the most widespread JSON library."}
  - {kind: docs, title: "Deserialization Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html", source: OWASP, minutes: 12, why: "Why reading in objects can mean running foreign code."}
  - {kind: docs, title: "Records", url: "https://dev.java/learn/records/", source: dev.java, minutes: 12, why: "The ideal form for data that comes in or goes out."}
interview:
  - q: Why not return JPA entities directly as JSON?
    level: intermediate
    a: "Then my database schema is my public interface. If I rename a column, clients break. New columns such as a password hash or an internal note leak out by themselves. On top come practical problems, lazy relations are loaded while writing or throw, and two-way relations end in an endless loop. A record per answer is a few lines, and separates the two."
  - q: Why is Java serialisation dangerous?
    level: intermediate
    a: "ObjectInputStream creates objects of whatever classes the byte stream names, and runs code of theirs while doing so. If an attacker controls the bytes, they put together a chain of classes from the classpath that ends in executing a command. The check whether it's the right type only comes afterwards. So never for foreign data, I use JSON or Protobuf with fixed target types. Where it can't be avoided, a filter with an allowlist."
---
You want to tell your aunt in Kerala about the wedding. You can't send her your memory. You write a **letter**: words that she reads and makes a picture of for herself.

Between two programs it's the same. An object in memory is full of addresses that mean nothing on another machine. So you turn it into text (**serialise**), and the other side builds its own object from it (**deserialise**).

```java
import tools.jackson.databind.json.JsonMapper;
record Guest(String name, int plates) {}
var json = JsonMapper.builder().build();

json.writeValueAsString(new Guest("Asha", 2))                     // {"name":"Asha","plates":2}
json.readValue("{\"name\":\"Ravi\",\"plates\":1}", Guest.class)   // Guest[name=Ravi, plates=1]
```

(That's Jackson 3. In Jackson 2, which you'll see in many projects, the package is called `com.fasterxml.jackson.databind`, and the class `ObjectMapper`.)

Create the mapper **once** and keep it. It's thread-safe, and building one is expensive.

## The letter is a contract

:::diagram
title: Three shapes for the same order
nodes:
  c: client 0,1.4 App
  d: doc 4.4,1.4 OrderResponse | public
  o: service 8.8,1.4 Order | your logic
  e: db 13.2,1.4 OrderEntity | table
links: ["c <-> d: JSON", "d <-> o", "o <-> e"]
hot: [d]
caption: "The outer one may only be changed carefully, since you don't know its readers. The inner ones as you like."
:::

If you give out the database class directly, the table is your contract. A renamed column breaks the app, and the new column `internalNote` is suddenly public.

## Letters change

Your app is on 100,000 phones. Some of them won't update for a year. So old readers have to understand new letters.

:::sort
prompt: "Does this change break old readers?"
buckets: [Harmless, Breaks it]
items:
  - {text: "A new field `giftWrap`", into: Harmless, why: "As long as readers ignore what they don't know."}
  - {text: "Rename `amount` to `total`", into: Breaks it, why: "For the old one, `amount` is missing. Send both for a while."}
  - {text: "`price: 500` becomes `price: \"500\"`", into: Breaks it, why: "A different type."}
  - {text: "A new value in `status`: `RETURNED`", into: Breaks it, why: "Often overlooked. Old apps don't know it. Agree on an \"unknown\" from the start."}
  - {text: "A new field in the request is mandatory", into: Breaks it, why: "Old apps don't send it. New ones must be optional, with a default."}
:::

:::quiz
questions:
  - q: "Your partner adds a field to their answer, and your import crashes with an `UnrecognizedPropertyException`. Whose fault is it?"
    options: ["The partner's", "Yours: a reader should ignore unknown fields", "The library's", "Nobody's"]
    answer: 2
    why: "In Jackson 2 the strict behaviour was the default (`FAIL_ON_UNKNOWN_PROPERTIES`), Spring Boot switches it off. In Jackson 3 it's off from the start."
  - q: "`plates` is missing in the JSON, and in the record it's an `int`. What do you get?"
    options: ["0 or an error, depending on version and settings. With Integer you'd see null, and could check", "null", "1", "An empty record"]
    answer: 1
    why: "Is \"0 plates\" the same as \"not specified\"? If not, don't take a primitive type, and check in the constructor."
:::

## Dates and money

:::compare
title: Two places at which it always goes wrong
tabs:
  - label: Date and time
    text: |
      `"2026-01-05T18:30:00Z"`: ISO-8601, in UTC. In Java `Instant`.

      `"05/01/2026"` is 5 January in Mumbai and 1 May in New York.

      A date without a time (a birthday) is a `LocalDate`: `"1994-03-12"`. If you make a point in time out of it, some people have their birthday a day earlier.
  - label: Money
    text: |
      `"amount": 1999` with `"currency": "INR"`, in paise. Or as text: `"19.99"`.

      Not as a decimal number: many readers turn it into a `double`, and 0.1 + 0.2 greets you.
  - label: Large IDs
    text: |
      JavaScript can only represent whole numbers exactly up to about 9 × 10¹⁵. A 64-bit ID such as `9007199254740993` arrives in the browser as `…992`. Send IDs as text.
:::

:::note
kind: warning
title: Never ObjectInputStream with foreign data
text: "Java has a serialisation of its own (`implements Serializable`). In it, the **bytes** decide which classes are created. Whoever sends you the bytes can thus have code executed. Many serious holes came from here. For exchange, take JSON or Protobuf: there *you* say what should come out."
:::

:::cards
title: Other formats
items:
  - {front: "JSON", back: "Everyone can read it, also humans. Large, and without fixed types."}
  - {front: "Protobuf", back: "Binary, small, fast, with a schema. For services among themselves (gRPC)."}
  - {front: "Avro", back: "Similar, the schema's in a registry. Common with Kafka."}
  - {front: "CSV", back: "For Excel and finance departments. Looks simple, and has commas in names. Take a library."}
:::

:::order
prompt: "Rename a field in a public API"
items:
  - "Send both fields, old and new"
  - "Write into the documentation: the old one is going away on …"
  - "Measure who still uses the old one"
  - "Remind those who are left"
  - "Remove the old one"
why: "Expand, migrate, contract. Without step 3 you're guessing."
:::

:::video
youtube_id: bV85_gIrHTc
title: "Intro to JSON and Jackson's ObjectMapper | Parse JSON in Java | Convert Object to JSON"
channel: Geekific
minutes: 7
why: "Objects to JSON and back, briefly. It uses Jackson 2, the methods have the same names."
:::

:::think
prompt: |
  A partner sends you orders as JSON. Now and then fields are missing, sometimes the quantity is `"3"` instead of `3`, sometimes -1. Your code then crashes somewhere deep in the calculation. Where do you catch that, and how strict should you be?
answer: |
  **At the door.** There's a famous piece of advice: "Be strict in what you send, and tolerant in what you accept." Half of it is good.

  - **Tolerant** with what doesn't matter: unknown fields, order, whitespace.
  - **Strict** with everything you calculate with. Quantity -1 isn't a quantity.

  ```java
  record OrderIn(String id, Integer quantity) {
      OrderIn {
          if (id == null || id.isBlank()) throw new IllegalArgumentException("id is missing");
          if (quantity == null || quantity < 1) throw new IllegalArgumentException("quantity must be at least 1, was " + quantity);
      }
  }
  json.readValue("{\"id\":\"o1\",\"quantity\":\"3\"}", OrderIn.class)       // OrderIn[id=o1, quantity=3]
  ```

  Jackson turns `"3"` into 3 here by itself. Is that good? It helps today. But then the partner never learns of their mistake, and one day `"3 pcs"` arrives. You can switch it off. My suggestion: accept it, but count and report it to them.

  What's broken shouldn't be thrown away but laid aside: with the original text, the reason and the time. Then you can send the partner a precise list, "12 orders, field quantity", instead of "your data's broken".

  Behind the door, in the actual calculation, there's then no checking any more. Whoever holds an `OrderIn` has a valid one.
:::
