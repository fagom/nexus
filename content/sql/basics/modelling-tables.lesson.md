---
title: Which tables do you need?
level: beginner
minutes: 13
summary: Write each fact down once, in the place where it belongs. Nearly all the rules of good table design follow from that one sentence.
outcomes:
  - Turn a description into tables, keys and relationships
  - Recognise data that's stored twice, and say what goes wrong
  - Choose sensible types for money, time and identifiers
key_points:
  - One table for each kind of thing, and one row for each thing.
  - One-to-many is a foreign key on the "many" side. Many-to-many needs a table of its own in between.
  - A fact stored twice will differ one day.
  - A price at the time of purchase isn't a duplicate. It's a fact of its own.
references:
  - {kind: video, title: "Learn Database Normalization - 1NF, 2NF, 3NF, 4NF, 5NF", url: "https://www.youtube.com/watch?v=GFQaEYEc8_8", source: Decomplexify, minutes: 29, why: "The normal forms, explained with everyday examples."}
  - {kind: article, title: "Don't do this", url: "https://wiki.postgresql.org/wiki/Don%27t_Do_This", source: PostgreSQL wiki, minutes: 18, why: "The section on types saves you the most common regrets."}
  - {kind: docs, title: Constraints, url: "https://www.postgresql.org/docs/current/ddl-constraints.html", source: PostgreSQL docs, minutes: 16, why: "Primary keys, foreign keys and checks in their exact form."}
interview:
  - q: Design the tables for a library whose members borrow books.
    level: intermediate
    a: "The important step is to separate the title from the copy. A book (title, author) has several copies, and it's a copy that's lent. So: books, copies with book_id, members, and loans with copy_id, member_id, borrowed_at, due_at and returned_at. A partial unique index on copy_id where returned_at is null makes sure no copy is out twice."
  - q: When would you store something twice on purpose?
    level: intermediate
    a: When reading it is measurably too slow and it's read far more often than it's written, for example a comment count beside a post. Then I say which place is the truth, how the copy is updated, and how I'd rebuild it if it drifts. I start without the copy.
---
A shop keeps its orders in a spreadsheet. One row per item, everything beside it: customer, address, product, price. It works for a month. Then Asha moves house. In how many rows does the old address stand? In all of them. Someone changes most of them.

Now the shop has two addresses for Asha, and nobody knows which is right.

## Once, in the right place

:::slides
title: The spreadsheet comes apart
frames:
  - title: Everything in one
    text: "Asha's city is there three times, the teapot's category twice. Every repetition is a chance for the copies to differ."
    viz:
      - type: table
        cols: [order, customer, city, product, category, qty]
        cells: [[1, Asha, Pune, Teapot, kitchen, 1], [1, Asha, Pune, Mug, kitchen, 2], [2, Asha, Puna, Notebook, paper, 5], [3, Ben, Leeds, Teapot, kitchen, 1]]
        tones: {"0,2": amber, "1,2": amber, "2,2": bad, "0,4": violet, "3,4": violet}
  - title: One table per kind of thing
    text: "What do we talk about? Customers, products, orders. The city is a fact about the **customer**. The category is a fact about the **product**."
    viz:
      - type: table
        title: customers
        cols: [id, name, city]
        cells: [[1, Asha, Pune], [2, Ben, Leeds]]
        tones: {"0,2": found}
      - type: table
        title: products
        cols: [id, name, category]
        cells: [[1, Teapot, kitchen], [2, Mug, kitchen], [3, Notebook, paper]]
        tones: {"0,2": found}
  - title: One-to-many
    text: "A customer has many orders, an order has one customer. So the order refers to the customer. The reference is on the side of the \"many\"."
    viz:
      - type: table
        title: orders
        cols: [id, customer_id, ordered_at]
        cells: [[1, 1, 2026-03-02], [2, 1, 2026-03-20], [3, 2, 2026-03-05]]
        tones: {"0,1": active, "1,1": active, "2,1": active}
  - title: Many-to-many
    text: "An order has many products, and a product is in many orders. That needs a table in between, with a row for each pair. It's also the right place for the quantity, since that belongs neither to the product nor to the order, but to both together."
    viz:
      - type: table
        title: order_items
        cols: [order_id, product_id, quantity]
        cells: [[1, 1, 1], [1, 2, 2], [2, 3, 5], [3, 1, 1]]
        tones: {"0,0": active, "0,1": active, "0,2": found}
:::

If Asha moves now, one field changes. That's all. This tidying up is called **normalising**. There are rules with numbers for it (first, second, third normal form), but in practice one question is enough: *what is this column a fact about?* If the answer is "about something other than the row", it's in the wrong table.

## Keys

- The **primary key** identifies a row. It's unique and never changes. That's why an email address makes a poor one. People change theirs.
- The **foreign key** points to a row in another table. The database makes sure that it exists.

```sql
CREATE TABLE orders (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id  bigint NOT NULL REFERENCES customers(id),
  ordered_at   timestamptz NOT NULL DEFAULT now(),
  status       text NOT NULL CHECK (status IN ('open', 'paid', 'cancelled'))
);

CREATE TABLE order_items (
  order_id     bigint REFERENCES orders(id),
  product_id   bigint REFERENCES products(id),
  quantity     int NOT NULL CHECK (quantity > 0),
  unit_price   numeric(10, 2) NOT NULL,
  PRIMARY KEY (order_id, product_id)
);
```

In `order_items` the primary key consists of **two** columns. That prevents the same product from being listed twice in an order.

## Isn't unit_price stored twice?

The product has a price, and so does the item. Doesn't that break our rule?

:::think
prompt: |
  The teapot costs 24 today. Next month it goes up to 29. What would happen to Asha's old invoice if the price were only in `products`?
answer: |
  Asha's invoice from March would suddenly say 29. So would every old report. **"What does a teapot cost?"** and **"what did Asha pay?"** are two different facts that happened to be the same on one day. The first belongs to the product, the second to the item. It's no duplicate. The same goes for a delivery address on an order: it says where the parcel **went**, and not where the customer lives today.
:::

## Types you won't regret

:::cards
title: Which type?
items:
  - {front: "Money", back: "`numeric`, or whole numbers of the smallest unit such as cents. Never `float`: it can't represent 0.1 exactly, and small errors add up."}
  - {front: "Points in time", back: "`timestamptz` in Postgres. It stores the instant and converts it for display. `timestamp` without a zone doesn't know when it was."}
  - {front: "Text", back: "`text`. A `varchar(50)` is no faster in Postgres. If there's a real limit, use a CHECK."}
  - {front: "Numbers as keys", back: "`bigint`. An `int` ends at about 2.1 billion, and the day it does is a bad one."}
  - {front: "Phone number, postcode", back: "`text`. You don't calculate with them, and a leading zero would be lost."}
  - {front: "Status", back: "`text` with a CHECK, or a small table of its own. Adding a value is then easy."}
:::

## One table too many?

You can overdo it. Not every value needs a table. A country code can be a text. The question is whether there's **more to say** about the thing. As soon as countries have a currency and a tax rate, they earn a table.

And don't take one apart just because it's wide. Forty columns that are all facts about the customer are forty columns.

:::quiz
questions:
  - q: "Students attend courses, and each has a grade per course. Where does the grade go?"
    options: ["In students", "In courses", "In the table between them, with student_id and course_id", "In a separate grades table without references"]
    answer: 3
    why: The grade is a fact about the pair. One student has many grades and one course has many, but each pair has one.
  - q: "Why is an email address a poor primary key?"
    options: ["It may change, and then every reference would have to change with it", "Text can't be a key", "It's too long to store", "Two people can never have the same one"]
    answer: 1
    why: A key should stay the same for ever. Keep the email UNIQUE and use a separate id as the key.
  - q: "Which of these is a duplicate that will cause trouble?"
    options: ["The price paid on an order item", "The customer's name on every order, so that it's quick to show", "The delivery address on a parcel that's been sent", "order_id in order_items"]
    answer: 2
    why: The name is a fact about the customer. When it changes, the copies are out of date. The others are facts about the event itself, or references.
:::

:::video
youtube_id: GFQaEYEc8_8
title: "Learn Database Normalization - 1NF, 2NF, 3NF, 4NF, 5NF"
channel: Decomplexify
minutes: 29
why: "If you'd like to know the names of the rules after all. You'll recognise the ideas."
:::
