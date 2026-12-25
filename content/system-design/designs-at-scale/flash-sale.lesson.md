---
title: "Design: a flash sale and its inventory"
level: staff
minutes: 29
summary: "A hundred thousand pairs of shoes, five million people, 12:00 sharp. Ninety-eight percent of them have to go away empty-handed. The art is in making that quick, fair and calm, and in not selling a single pair twice."
outcomes:
  - Separate the crowd from the purchase, so that the database only sees as much as it can handle
  - Reserve stock without everybody waiting for one row
  - Return reservations, payments and stock to a consistent state, even after errors
  - Name fairness as a requirement, and implement it
key_points:
  - The problem isn't selling. The problem is saying no to 4.9 million people.
  - Whoever's waiting should be waiting in front of the shop, and not at the till.
  - One row per product is a queue. One row per piece is many tills.
  - A reservation without an expiry date is a theft from the next customer.
  - Fairness isn't decoration. Without it, the bots buy everything.
references:
  - {kind: article, title: "We replaced Redis with MySQL for inventory reservations, and it scaled", url: "https://shopify.engineering/scaling-inventory-reservations", source: Shopify Engineering, why: "The core of the second deep dive. With the detours and mistakes, which is what makes it valuable."}
  - {kind: article, title: Surviving flashes of high-write traffic, url: "https://shopify.engineering/surviving-flashes-of-high-write-traffic-using-scriptable-load-balancers-part-ii", source: Shopify Engineering, minutes: 7, why: "A fair queue without a central memory. Old, and still clever."}
  - {kind: article, title: "Inside Shopify's BFCM war room", url: "https://shopify.engineering/bfcm-war-room", source: Shopify Engineering, minutes: 4, why: "Real peak figures from November 2026."}
  - {kind: article, title: Ticketmaster breaks down what happened during the presale, url: "https://www.nbcchicago.com/news/local/ticketmaster-breaks-down-what-happened-during-taylor-swift-presale-snafu/2999756/", source: NBC Chicago, minutes: 6, why: "The bad day of this lesson, in the company's own words."}
  - {kind: video, title: "Shopify’s Architecture to Handle the World's Biggest Flash Sales", url: "https://www.youtube.com/watch?v=MV5Kdwzwcag", source: InfoQ, minutes: 49, why: "How a platform for hundreds of thousands of shops protects itself from the largest among them."}
interview:
  - q: How do you prevent the same item from being sold twice?
    level: staff
    a: With an atomic step at a single place. Whoever reserves takes one of a limited number of units, and the database guarantees that nobody else gets the same one. Instead of a counter that everyone's fighting over, I have a row per unit, and each transaction grabs a free one without waiting for locked ones. The reservation has an expiry date. On payment, the reservation is turned into a sale in the same transaction. If the payment arrives after the expiry, I check whether there's still stock, and otherwise refund automatically.
  - q: Why a waiting room, and not just more servers?
    level: staff
    a: Because the stock's limited. If 100,000 pieces can be sold in a minute, even infinite servers wouldn't help the other 4.9 million people. They'd only fail deeper in the system, at the till, where it's more expensive and more annoying. The waiting room keeps them on a static page that costs hardly anything, lets in as many as the checkout can handle, and closes when enough people are inside. This turns an unpredictable crowd into a constant flow that I can test in advance.
  - q: What does fair mean here?
    level: staff
    a: I'd ask the business that first, since there are several answers. First come, first served sounds fair, but rewards fast connections and programs. So I'd let everyone who's there before the start draw a random place, and everybody after that queues in order. In addition, a limit per person, tied to something that's hard to multiply, such as a verified account with a purchase history. And whoever's in the queue must not lose their place because the page is reloaded.
---
11:59:50. Five million people are staring at the same button.

At 12:00:00 they press it. All of them. And because nothing happens for a moment, they press it **again**.

You have 100,000 pairs of shoes. Whatever you do, 4.9 million people are going to leave without shoes in the next two minutes. No server in the world changes that.

That's what makes this case so pretty. You're not building a system for selling. You're building one for **refusing**. Ten minutes for you: how do you say no to 4.9 million people without anything breaking and anybody feeling cheated?

## 1. What are we building?

- One product, **100,000 pieces**, sale starts at 12:00
- **5 million people** at once
- **Not one too many** sold. And if possible not one too few.
- At most two per person
- After the reservation, ten minutes for paying
- The normal shop, with its other million products, **mustn't notice any of it**

We leave out delivery and returns.

And a question straight to the interviewer: *"What's worse, selling ten too many or being left with ten?"* With sports shoes, ten too many are ten apologies. With seats on an aeroplane, it's calculated in. With a unique painting, it's a lawsuit.

## 2. The calculation

5 million people press within roughly 10 seconds, three times each. That's **1.5 million requests a second.** For comparison: on the most important weekend of 2026, the whole of Shopify's edge reached 13.1 million a second.

And how much has to be *done*? 100,000 sales. If the checkout manages 2,000 a second, it's all over in **50 seconds**.

:::bars
title: From the crowd to the purchase
unit: " thousand"
caption: "Assumed figures for this lesson. Most of the design is about getting from the first row to the second without the third noticing."
items:
  - {label: "Pressing the button", value: 5000}
  - {label: "Allowed into the checkout", value: 130}
  - {label: "Buying", value: 100}
:::

Now the counter. The obvious thing would be a row: `shoes, stock: 100,000`. Each purchase locks it, subtracts one and releases it. With 5 ms per transaction, that's **200 a second**. For 100,000 pieces, more than eight minutes, during which everybody's waiting for everybody else.

:::note
kind: insight
title: Two problems that have nothing to do with each other
text: |
  *The crowd* is large, simple, and doesn't need a database. *The stock* is small, delicate, and needs one. Almost every collapsed sale has let the first through to the second. So build a wall between them, with a small door.
:::

## 3. The simple design

:::slides
title: The wall with the small door
nodes:
  c: crowd 0,1.6 5 million
  w: cdn 4.6,1.6 Waiting room | static page
  d: gateway 9.2,1.6 Door | 2,000/s
  k: service 13.8,1.6 Checkout
  s: db 18.2,1.6 Stock
  n: service 9.2,4.6 Normal shop
frames:
  - title: Everyone lands in the waiting room
    text: "A static page, delivered by the CDN. It shows a clock, and costs practically nothing. Five million people here are no problem."
    links: ["c ~> w"]
    hot: [w]
  - title: The door opens
    text: "Each has a number. The door lets in as many per second as the checkout can really handle, and not one more."
    links: ["w ~> d"]
    hot: [d]
  - title: Inside it's calm
    text: "The checkout sees an even flow of 2,000 a second. You can test that beforehand, in peace."
    links: ["d ~> k", "k ~> s"]
    hot: [k]
  - title: Sold out? Close the door
    text: "As soon as everything's reserved, the waiting room says so to **everybody at once**. Nobody waits another twenty minutes for nothing."
    links: ["s ~> k: empty", "k ~> d", "d ~> w: closed"]
    hot: [w]
  - title: And the rest of the shop
    text: "It has its own servers and its own database. If the shoes go up in flames, others can still buy socks."
    links: ["c ~> n"]
    hot: [n]
:::

## 4. Deep dive 1: the queue

How do you give five million people a number, without a central counter becoming the next bottleneck?

**You don't need a counter.** The CDN gives each browser a signed ticket: *"arrived at 11:58:03, random number 8124417"*. Nothing's stored. The door only announces **one single number**, like at the butcher's: *"Now serving: up to 40,000."* Every browser compares for itself whether it's their turn.

Shopify described precisely that years ago: the time of the first attempt is in a cookie, and a threshold decides who may go. They'd had a version without an order before that. It protected the servers, and made customers furious, as people who came later got in first.

:::compare
title: Who gets which number?
tabs:
  - label: First come, first served
    text: |
      Feels fair. But who's really first? Whoever has the fastest line, or a program that presses in the first millisecond.

      And it forces everyone to refresh at 11:59:59. You're creating your own peak.
  - label: Drawing lots
    text: |
      Everyone who's in the waiting room **before 12:00** gets a random place. Whoever comes later queues behind them.

      Nobody has to be quick any more. The peak at 12:00:00 disappears, and programs lose their biggest advantage.
  - label: By merit
    text: |
      Verified accounts, regular customers, registration days in advance.

      The best protection against bots, but it needs preparation. And you have to explain it publicly.
:::

What must also work: reloading the page, and a tunnel on the train. The ticket's in the browser, so the place is kept. And because it's signed, nobody can print themselves a better one. Can you sell it? Yes, unless it's tied to an account. So tie it.

:::quiz
questions:
  - q: "How does the door tell five million browsers whether it's their turn?"
    options: ["It sends each one a message", "It publishes a single threshold, and each browser compares it with its own ticket", "It stores all of them in a database", "It calls them up in alphabetical order"]
    answer: 2
    why: "One number that's the same for everybody can be delivered by the CDN. The work lies with the browsers, and the door checks the signature at the end."
  - q: "What does drawing lots change about the load?"
    options: ["Nothing", "It doubles", "Everyone comes at midnight", "People come spread out over the time beforehand, because speed no longer brings any advantage"]
    answer: 4
    why: "The rule changes behaviour. A fair rule is a load balancer here."
:::

## 5. Deep dive 2: the stock

One row with a counter manages 200 a second. We need 2,000. What are the options?

**A counter in Redis.** Subtracting one takes microseconds. Shopify worked like that for a long time. The catch: the reservation's in Redis, and the order's in the database. If something breaks between the two, they no longer match. Then you've got shoes that are reserved for nobody, or an order without shoes. And after each crash, somebody has to work out what's right.

**One row per piece.** Instead of "stock: 100,000", there are rows that each stand for one pair. Whoever wants to reserve takes **any free one**, and skips those that somebody else is holding at the moment.

:::slides
title: Many tills instead of one
frames:
  - title: One counter
    text: "A holds the row. B, C and D are waiting for it, although there are plenty of shoes."
    viz:
      - {type: table, title: Stock, cols: [Product, Number, Locked by], cells: [["Shoes", "4", "A"]], tones: {"0,2": bad}}
      - {type: table, title: Waiting, cols: ["1", "2", "3"], cells: [["B", "C", "D"]], tones: {"0,0": dim, "0,1": dim, "0,2": dim}}
  - title: One row per piece
    text: "A holds the first. B doesn't wait but **skips** it and takes the second. C takes the third."
    viz:
      - {type: table, title: Pieces, cols: [Piece, Locked by], cells: [["1", "A"], ["2", "B"], ["3", "C"], ["4", ""]], tones: {"0,1": blue, "1,1": blue, "2,1": blue}}
  - title: Reserved
    text: "All three finish at the same time. In the same transaction, their orders are created. It's all in **one** database, so nothing can get out of step."
    viz:
      - {type: table, title: Pieces, cols: [Piece, Order, Until], cells: [["1", "A-17", "12:10"], ["2", "B-18", "12:10"], ["3", "C-19", "12:10"], ["4", "", ""]], tones: {"0,1": done, "1,1": done, "2,1": done}}
  - title: B doesn't pay
    text: "At 12:10, B's reservation expires. Piece 2 is free again, and somebody in the waiting room gets a second chance."
    viz:
      - {type: table, title: Pieces, cols: [Piece, Order, Until], cells: [["1", "A-17", "paid"], ["2", "", ""], ["3", "C-19", "paid"], ["4", "", ""]], tones: {"0,2": found, "2,2": found, "1,0": amber}}
:::

In SQL, it's called `FOR UPDATE SKIP LOCKED`. In 2026 Shopify reported that they've moved away from Redis with exactly this, and back to the ordinary database.

Three details from their report, with which you can shine:

- **Not 500,000 rows.** For a product with a large stock, the search would become slow. So only a **pool of at most 1,000 free rows** is kept, and refilled from the actual stock in the background. Large enough for a burst, and small enough to be quick.
- **The order of columns in the key** decides how many rows the database locks. With the wrong one it was two per reservation, and with the right one, one.
- **The real bottleneck was somewhere else.** Not the reservation, but the number of database connections, because *other* code in the checkout held them for too long. After tidying up, half of the reads there were gone.

The third one's the most valuable. You optimise the clever part, and the boring neighbour brings the system down.

## 6. Deep dive 3: paying takes time

Reserved is not sold. In between there's a person looking for their card, and a payment provider that sometimes takes 20 seconds.

:::order
prompt: "The path of a purchase. Which order survives a crash at any point?"
items:
  - Reserve a piece with an expiry time and create the order as “open”
  - Start the payment with the order number as a key against duplicates
  - The provider reports “authorised”
  - Turn the reservation into a sale, in one transaction, if it's still valid
  - Collect the money
  - Send the confirmation
why: "Collect the money only when the piece is certain. The other way round, you'd have to apologise and refund."
:::

What if the payment is confirmed at 12:10:03, and the reservation expired at 12:10:00? This is going to happen, a few hundred times. **First** try to get another piece. If there isn't one, cancel the authorisation, and say so honestly. A small trick: tell the customer ten minutes and give them twelve.

And how many do you let in? With experience, 25 percent drop out. So 130,000 people for 100,000 pairs. But not all at once, otherwise 30,000 are standing in the checkout and find out *there* that it's all gone. Let them in as pieces become free.

## 7. The visitors who aren't people

One pair of shoes for 150 euros is worth 600 on the evening of the same day. That pays for a lot of programming.

:::sort
prompt: What does this measure do about bots?
buckets: [Really makes it more expensive, Only looks like it]
items:
  - {text: "A limit of two per account, with free registration", into: Only looks like it, why: "Then they'll create 10,000 accounts."}
  - {text: "Only accounts that existed before the announcement", into: Really makes it more expensive, why: "Nobody can create old accounts afterwards."}
  - {text: "Limit per IP address", into: Only looks like it, why: "It hits a university or an office, and not somebody with 50,000 rented addresses."}
  - {text: "Limit per delivery address and payment card", into: Really makes it more expensive, why: "Real addresses and cards are harder to multiply."}
  - {text: "Drawing lots instead of speed", into: Really makes it more expensive, why: "Their most important advantage no longer counts."}
  - {text: "Check after the sale and cancel suspicious ones", into: Really makes it more expensive, why: "There's no hurry then. You've got hours, and the pieces go to the waiting list."}
:::

The last one's underestimated. During the sale you've got milliseconds, and afterwards an entire day.

## 8. The bad day

15 November 2022. Advance sale for Taylor Swift's tour, at Ticketmaster. The company had prepared: a registration beforehand, codes for selected fans, a queue. 3.5 million people had registered, and 1.5 million had been let through for the sale.

Then, according to the company, came **3.5 billion requests**. Four times the previous record. Bots, and people without a code. Fans waited for hours, were thrown out at the till, and lost tickets they'd already had in their basket. The queue was slowed down so that the systems could get stable. The general sale was cancelled two days later. There was a hearing in the US Senate.

Over two million tickets were sold that day. Technically, much of it worked. But nobody remembers that.

:::think
prompt: |
  They had a waiting room, they had a registration, and they had codes. So why did it still go wrong? Where would you have put the wall? And what would you have told the people in the queue?
answer: |
  The details haven't been published, so this is thinking and not knowledge.

  **The wall was in the wrong place.** If people without a code generate load, then the code was checked **too late**. That belongs at the very front, on the edge of the network, as a signed ticket that can be checked without a database. Whoever hasn't got one gets a friendly static page and never sees the queue. Then 3.5 billion requests are a matter for the CDN.

  **Thrown out at the till** is the worst mistake, as it hits those who had already won. So whoever's inside has priority over everything. If things get tight, close the door, and look after the people who are in the building.

  **Everything on one day.** 52 concerts at the same time are a decision and not a law of nature. Ten cities a day would've been a tenth of the crowd. The cheapest scaling is often in the calendar.

  **What you tell them:** a real estimate, and above all the truth about the chances. *"There are around 400,000 people ahead of you, and 90,000 tickets are left."* That's sad, but people can go and have dinner. Uncertainty makes them reload, and that's load on top of it all.
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"Not one product but 10,000, all at noon.\"", back: "Then there isn't one hot row but a normal, high load, and that can be distributed over many databases. The danger's in the basket: whoever wants to reserve five products locks five rows. Always in the same order, otherwise two customers block each other for ever."}
  - {front: "\"The stock's in 40 warehouses.\"", back: "The reservation first only says \"one somewhere\", from an overall pool. Which warehouse is decided after the payment, in peace, with regard to distance and cost. If you decide on the warehouse at the till, you're making the hot place forty times as complicated."}
  - {front: "\"We're a platform with a million shops.\"", back: "Then the most important question is how a large shop doesn't take down the small ones. Each shop lives in a cell with its own database. The largest get their own. And the door is there per shop: if one is overrun, its visitors wait, and nobody else's."}
  - {front: "\"The waiting room itself fails.\"", back: "Decide that beforehand: open or closed? Open means everyone gets through to the checkout, and it dies. So closed, with a static page at a second provider. And the checkout has a limit of its own, which holds even if the door's missing."}
  - {front: "\"Afterwards we've sold 100,012.\"", back: "First, find out how: usually two sources for the stock, or a manual correction during the sale. Then a rule that was decided on beforehand: the last twelve orders by time, an apology, money back at once, and something on top. The sum of reservations, sales and free pieces should be checked every minute, and not only in the evening."}
:::

## 10. What does each level sound like?

:::compare
title: "\"Five million people at 12:00. What do you do?\""
tabs:
  - label: Senior
    text: |
      "Autoscaling, cache, a queue for the orders, and Redis for the stock with an atomic decrement."

      The parts are right. But everyone gets in, and scaling takes minutes while the peak's over in 30 seconds.
  - label: Staff
    text: |
      "I turn the crowd into a constant flow. Waiting room at the CDN, signed tickets, a door with a fixed rate, which I've tested beforehand. Behind it a database with one row per piece and an expiry time. As soon as it's sold out, I tell all of them at once."

      Doesn't fight the peak, but prevents it.
  - label: Principal
    text: |
      "I'd ask why it has to be 12:00. If people can enter a draw all day, and we let them know in the evening, there's no peak at all, no bots with fast lines, and nobody has to take time off work. We lose the excitement, and marketing has to decide whether it's worth it to them. Both can be built. One costs a tenth."

      Asks whether the hardest part of the problem is necessary.
:::

:::quiz
questions:
  - q: "Why did Shopify move from Redis back to the ordinary database for reservations?"
    options: ["Redis was too slow", "Redis was too expensive", "Because reservation and stock are then changed in one transaction and can't diverge", "Because of the programming language"]
    answer: 3
    why: "Speed wasn't the problem. Two systems that have to agree were."
  - q: "Things get tight during the sale. Who has priority?"
    options: ["Those who already have something reserved", "New visitors", "Those who reload most often", "Everyone equally"]
    answer: 1
    why: "Whoever's inside has won and is about to pay. Close the door and look after them."
  - q: "Which measure takes away most of the bots' advantage?"
    options: ["A larger button", "A limit per IP address", "A shorter sale", "Random places for everyone who's there before the start"]
    answer: 4
    why: "Speed no longer counts. Then more accounts would still help, so you also tie the ticket to something that's hard to multiply."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I separate the crowd from the stock?
- How many people does the database see per second, and who guarantees that?
- What happens to a reservation if nobody pays?
- What happens if the payment comes three seconds too late?
- What does fair mean, and who's decided that?
- When does person number 400,000 find out that it's over?

:::video
youtube_id: MV5Kdwzwcag
title: "Shopify’s Architecture to Handle the World's Biggest Flash Sales"
channel: InfoQ
minutes: 49
why: "Pay attention to how they protect the small shops from the large ones."
:::
