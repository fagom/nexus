## What a feature store is, and why it exists

A model doesn't see raw events. It sees **features**, numbers computed from data: *orders this user placed in the last 30 days*, *average basket value*, *minutes since last login*, *how many times this card was used in the past hour*. Most of the work in a production ML system goes into computing those features correctly, twice:

1. **For training**, over months of history, for millions of labelled examples.
2. **For inference**, for one user, right now, in a few milliseconds.

Without shared infrastructure, those two paths get written by different people in different languages. The data scientist computes `orders_30d` in a SQL notebook over the warehouse; a backend engineer re-implements it in Java against the production database. They disagree slightly: one counts cancelled orders, one uses UTC while the other uses local time, one fills missing values with 0 and the other with the mean. The model was trained on one definition and is served the other. Accuracy quietly drops, and nothing crashes. This is **training–serving skew**, and avoiding it is the main reason feature stores exist.

A feature store is a system that lets you **define a feature once** and then:

- materialise its history into an **offline store** for building training sets,
- keep its latest value in an **online store** for low-latency lookups at serving time,
- and track metadata: owner, definition, freshness, which models use it.

## How it works

**Feature definitions.** A feature view says which entity it describes (user, card, merchant), its source (a table or a stream), the transformation (an aggregation over a window), and how fresh it needs to be. For example, "for each `card_id`, count transactions over a sliding 1-hour window, from the payments stream, refreshed every minute."

**Offline store.** A warehouse or data lake (Parquet on object storage, BigQuery, Snowflake) holds the time-stamped history of every feature value. It's cheap, enormous, and scanned in bulk.

**Online store.** A key-value store (Redis, DynamoDB, Cassandra, Bigtable) holds only the *latest* value per entity, keyed by entity id. A serving request reads, say, 40 features for one user in a single batched lookup, in 2–10 ms.

**Materialisation.** Batch jobs (hourly or daily) compute features from the warehouse and write both stores. **Streaming** jobs (Flink, Spark Structured Streaming, Kafka Streams) update fast-changing features such as "transactions in the last 5 minutes" within seconds.

**Serving.** The model service sends entity ids, gets a feature vector back, and calls the model. Many teams also **log the exact feature values served** with each prediction. Those logs become the most trustworthy training data later, because they are exactly what the model saw.

## Point-in-time correctness: the subtle part

Suppose you are training a fraud model on transactions labelled fraud or not. For a transaction at 14:05 on 3 March, the feature "card transactions in the last hour" must be computed **as of 14:05 on 3 March**. It must not use the latest value, and it must not use a value that includes transactions after 14:05.

If you naively join today's feature table onto historical labels, you **leak the future**. The model learns from information it won't have in production, and offline metrics look wonderful. A feature store's training API performs a **point-in-time join**: for each (entity, timestamp) row in your label set, it picks the most recent feature value whose timestamp is ≤ the label's timestamp. It also respects the feature's availability delay. If a daily batch only lands at 02:00, the value for 3 March isn't usable until 4 March, 02:00.

## Worked example: fraud scoring at checkout

- 3,000 card payments per second at peak; the fraud check must finish within 50 ms, including the model.
- 60 features per request: 45 batch features (card age, historical chargeback rate, merchant category stats), refreshed daily; 15 streaming features (count and amount over 1 min, 10 min and 1 h), refreshed within seconds.
- Online store: ~200 million cards × ~60 features × ~8 bytes ≈ 100 GB of values plus overhead. That fits comfortably in a sharded Redis or DynamoDB table.
- Read load: 3,000 requests/s × one batched lookup each, roughly 3,000 multi-gets a second. That's easy for the store; the latency budget is the real constraint, so keep the store in the same region and batch the lookups.
- Training: 18 months of labelled transactions (about 50 billion rows) point-in-time joined against the offline store in a distributed job. That's hours of compute, run weekly.

## Trade-offs and failure modes

- **Freshness vs cost.** Streaming features are powerful and expensive to run and debug. Ask which features truly need second-level freshness; usually only a handful do.
- **Stale or missing online values.** If a materialisation job fails, the online store silently serves yesterday's values. Monitor freshness per feature view and alert on it. Define defaults for missing entities (a brand-new card) and train with the same defaults.
- **Skew still happens.** On-demand transformations computed at request time (e.g. "distance from home address") must use the same code offline. Log served features and compare their distributions with training data.
- **Backfills.** A new feature needs its history computed before anyone can train on it. That can be the most expensive part of adding a feature.
- **Over-engineering.** A team with two models and only batch features might need nothing more than a well-modelled warehouse table plus a nightly export to Redis. Adopt a feature store when sharing and consistency problems actually appear.

## Real systems

Open-source Feast, Tecton, Databricks and SageMaker feature stores, Vertex AI Feature Store, and in-house platforms such as Uber's Michelangelo and Airbnb's Zipline all share this offline/online split. The concepts transfer even if the products differ.

## What interviewers look for

- **Mid level:** knows that features must be computed the same way in training and serving, and can name offline and online stores.
- **Senior:** explains point-in-time joins and leakage, picks batch vs streaming per feature, and sizes the online store and its latency.
- **Staff:** treats features as a shared platform: ownership, discovery and reuse across teams, freshness SLOs, logging served features as the source of truth, cost control, and a migration path that doesn't stop teams shipping.
