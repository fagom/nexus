---
title: SQL in the interview
level: intermediate
minutes: 14
summary: Interview questions in SQL come from a small family. Learn to see which relative is standing in front of you.
outcomes:
  - Recognise six recurring patterns by their wording
  - Work through a question aloud, from the grain to the check
  - Name the edge cases before you're asked
key_points:
  - Clarify the table, the grain and the ties before you write.
  - Latest per group, second highest, never happened, gaps and islands, year on year, and funnels cover most questions.
  - Build it up in steps with CTEs, and say what a row means after each one.
  - Finish with a check on NULLs, duplicates and empty groups.
references:
  - {kind: video, title: Top 10 SQL Interview Queries, url: "https://www.youtube.com/watch?v=ZML_EJrBhnY", source: techTFQ, minutes: 37, why: "Ten typical questions, solved live."}
  - {kind: course, title: PostgreSQL exercises, url: "https://pgexercises.com/", source: pgexercises.com, why: "The best free practice for writing under a little pressure."}
  - {kind: docs, title: Window functions tutorial, url: "https://www.postgresql.org/docs/current/tutorial-window.html", source: PostgreSQL docs, minutes: 6, why: "For a last look the evening before."}
interview:
  - q: Return the second-highest salary, or NULL if there isn't one.
    level: intermediate
    a: "SELECT max(salary) FROM employees WHERE salary < (SELECT max(salary) FROM employees). The outer max returns NULL by itself if nothing is left. With window functions it's dense_rank = 2. I'd ask first whether two people with the same top salary count as one place."
  - q: Which users were active in January and in February?
    level: intermediate
    a: "Group by user, filter to both months, and require count(distinct month) = 2 in HAVING. Or INTERSECT two simple queries, which reads best. A join of the activity table with itself works too, but multiplies rows and then needs DISTINCT."
---
"Here are two tables. Find the customers who ordered in every month of this year." The interviewer slides the keyboard across. The cursor blinks.

People who start typing now often write forty lines in the wrong direction. People who first ask two questions usually need twelve.

## Before you write

:::order
prompt: Put a calm approach in order.
items:
  - "Ask what a row in the table stands for"
  - "Clarify the vague words, such as active, latest or top"
  - "Say what a row of the result should be"
  - "Build it step by step with CTEs, explaining each one"
  - "Go through a small example by hand"
  - "Name what happens with ties, NULLs and empty groups"
why: The first three steps take one minute and prevent the most common mistake, which is solving a different question perfectly.
:::

Useful questions: "Can a customer appear twice on the same day?" "Do cancelled orders count?" "If two are equal, do you want both?" That's no stalling. That's half of the assessment.

## The six relatives

:::cards
title: You recognise them by the wording
items:
  - {front: "\"The latest / the first / the best **per** …\"", back: "Number them with `row_number() OVER (PARTITION BY … ORDER BY …)`, and filter on 1 outside."}
  - {front: "\"The second-highest …\"", back: "`dense_rank()` and filter on 2. Ask how ties should count."}
  - {front: "\"… who have **never** …\"", back: "`NOT EXISTS`. Or LEFT JOIN with IS NULL."}
  - {front: "\"… in **every** month / **all** the products\"", back: "Group, then `HAVING count(DISTINCT month) = 12`. Count the different ones and compare with how many there should be."}
  - {front: "\"… days **in a row**\"", back: "Gaps and islands: date minus row_number is constant within a run."}
  - {front: "\"… compared with the **previous** month\"", back: "`lag()` over months. Fill in missing months first."}
:::

## Three of them, worked out

:::compare
tabs:
  - label: In every month
    text: |
      *Customers who ordered in all twelve months of 2026.*

      ```sql
      SELECT customer_id
      FROM orders
      WHERE ordered_at >= '2026-01-01'
        AND ordered_at <  '2027-01-01'
      GROUP BY customer_id
      HAVING count(DISTINCT date_trunc('month', ordered_at)) = 12;
      ```

      Say aloud: `DISTINCT`, because someone may order five times in May.
  - label: In a row
    text: |
      *Users with at least three login days in a row.*

      ```sql
      WITH days AS (
        SELECT DISTINCT user_id, day FROM logins
      ), runs AS (
        SELECT user_id, day,
               day - (row_number() OVER
                 (PARTITION BY user_id ORDER BY day))::int AS run
        FROM days
      )
      SELECT DISTINCT user_id
      FROM runs
      GROUP BY user_id, run
      HAVING count(*) >= 3;
      ```

      The first CTE removes double logins on one day. Without it, the numbering gets out of step.
  - label: Funnel
    text: |
      *How many visitors viewed, put in the basket, and bought?*

      ```sql
      WITH v AS (
        SELECT visitor_id,
               bool_or(event = 'view')   AS viewed,
               bool_or(event = 'basket') AS basket,
               bool_or(event = 'buy')    AS bought
        FROM events GROUP BY visitor_id
      )
      SELECT count(*) FILTER (WHERE viewed),
             count(*) FILTER (WHERE viewed AND basket),
             count(*) FILTER (WHERE viewed AND basket AND bought)
      FROM v;
      ```

      One row per visitor first, then count. Ask whether the order of events matters. If so, you need the times.
:::

## How the trick with the run works

:::slides
title: Gaps and islands
frames:
  - title: The days
    text: "One user logged in on the 3rd, 4th, 5th, 8th and 9th."
    viz:
      - type: table
        cols: [day, number, difference]
        cells: [[3, "", ""], [4, "", ""], [5, "", ""], [8, "", ""], [9, "", ""]]
  - title: Number them
    text: "Counting through goes up by one every time, whether there's a gap or not."
    viz:
      - type: table
        cols: [day, number, difference]
        cells: [[3, 1, ""], [4, 2, ""], [5, 3, ""], [8, 4, ""], [9, 5, ""]]
        tones: {"0,1": active, "1,1": active, "2,1": active, "3,1": active, "4,1": active}
  - title: Subtract
    text: "Within a run both grow by one, so the difference stays the same. At the gap the day jumps ahead, and the difference changes."
    viz:
      - type: table
        cols: [day, number, difference]
        cells: [[3, 1, 2], [4, 2, 2], [5, 3, 2], [8, 4, 4], [9, 5, 4]]
        tones: {"0,2": found, "1,2": found, "2,2": found, "3,2": amber, "4,2": amber}
  - title: Group
    text: "Two islands: three days and two days. The difference itself means nothing. It's only a label for the group."
    viz:
      - type: table
        cols: [difference, days in a row]
        cells: [[2, 3], [4, 2]]
        tones: {"0,1": found, "1,1": amber}
:::

## What sets good answers apart

The query runs. Many people stop here. Go on for thirty seconds more:

- **Ties.** "If two have the same date, the one with the larger id wins here."
- **NULL.** "If `ordered_at` can be empty, those rows are missing."
- **Empty groups.** "A customer without any orders doesn't appear. Should they be there with 0?"
- **Size.** "With a hundred million rows I'd put an index on `(customer_id, ordered_at)`."

:::note
kind: tip
title: If you're stuck
text: |
  Write the simplest step that's certainly right, such as "total per order", and look at its result in your mind. The next step often follows from it. An interviewer can help you with a visible half-solution. Not with silence.
:::

:::sort
prompt: Which pattern is it?
buckets: [Numbering per group, Never happened, In a row, Previous row]
items:
  - {text: "Each driver's longest trip", into: Numbering per group, why: "\"Each … the longest\": number them by length within the driver."}
  - {text: "Products nobody returned", into: Never happened, why: "NOT EXISTS on returns."}
  - {text: "Shops whose revenue fell compared with the week before", into: Previous row, why: "lag() over weeks, per shop."}
  - {text: "Sensors that were silent for at least four hours on end", into: In a row, why: "First a list of all hours, then the islands of those that are missing. Or lag() between two readings, which is often simpler."}
:::

:::quiz
questions:
  - q: "\"Find the top three earners in each department.\" What do you ask first?"
    options: ["Which version of the database it is", "What happens if several people have the same salary", "Whether you may use an index", "How many departments there are"]
    answer: 2
    why: The answer decides between row_number, rank and dense_rank. The other things don't change the query.
  - q: "Users who bought in January but not in February. What's the clearest?"
    options: ["A LEFT JOIN of January with February, then count(*)", "GROUP BY user HAVING count(*) = 1", "January's buyers, with NOT EXISTS for February", "A window with lag() over all purchases"]
    answer: 3
    why: It reads like the sentence. HAVING count(*) = 1 also finds someone who bought only in February.
:::

:::video
youtube_id: ZML_EJrBhnY
title: "Top 10 SQL Interview Queries | Popular SQL Queries for SQL Interview"
channel: techTFQ
minutes: 37
why: "Pause after each question, and name the pattern before you write."
:::

:::think
prompt: |
  "What's the median order value?" You're only allowed `row_number()` and `count()`. How?
answer: |
  Number the orders by value, and take the total count along with `count(*) OVER ()`. The median is the average of the rows in the middle:

  ```sql
  SELECT avg(total)
  FROM (SELECT total,
               row_number() OVER (ORDER BY total) AS n,
               count(*)     OVER ()               AS c
        FROM order_totals) x
  WHERE n IN ((c + 1) / 2, (c + 2) / 2);
  ```

  With an odd number both are the same row, and with an even one they're the two in the middle. Whole-number division does the work here. In real life Postgres has `percentile_cont(0.5) WITHIN GROUP (ORDER BY total)`. Mention it, since it shows that you know the tool too.
:::
