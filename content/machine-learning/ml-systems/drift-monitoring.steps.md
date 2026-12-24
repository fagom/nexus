## 1
### Every dashboard was green

A payments company in Mumbai has a model that scores each UPI transaction for fraud. It was trained on last year's data, evaluated carefully and launched in January. It was very good.

In August, the finance team closes the quarter and asks a question:

> Why are fraud losses up ₹4.2 crore on last quarter?

The on-call engineer opens the dashboards for the fraud service:

```
fraud-scoring          last 90 days

uptime                 99.99%     ✓
error rate             0.02%      ✓
p95 latency            31 ms      ✓
requests / s           4,100      ✓
CPU                    42%        ✓
deploys                none       ✓
```

**Everything is perfect.** No outage, no errors, no deploys, no pages. And for about three months, the model has been letting through a kind of fraud that costs ₹4.2 crore.

### What happened

Unpicked afterwards, it was simple. In May, fraudsters changed technique. **The old pattern was large payments to brand-new accounts at night.** The model had learned that thoroughly.

The new pattern is a caller pretending to be from the electricity board, telling a pensioner their power will be cut off today and **walking them through paying a small "reconnection fee" themselves, in the afternoon, from their own phone, to an account opened eight months ago.**

Look at that through the model's eyes. Daytime. A modest amount. The customer's usual device. A payee with some history. **Every feature says *safe*, and it scores 0.04.**

### Why nothing alerted

This is the idea to take from the step. **Your monitoring answers *is the service working?* and the question that mattered was *is the answer right?***

Compare how the two kinds of system fail:

| | **A broken web service** | **A decayed model** |
|---|---|---|
| Returns | A 500 | **A 200, with a number in it** |
| Latency | Often spikes | **Unchanged** |
| Logs | A stack trace | **Nothing** |
| Triggered by | Usually a deploy | **The world changing. No deploy at all** |
| Time to notice | Minutes | **Months** |
| Noticed by | An alert | **Finance** |

A model that says 0.04 when it should say 0.94 **is indistinguishable, at the level of HTTP, from a model that is right.**

### This has a name

A model learns a relationship from data collected at one time, and is used at another. **When the world moves and the model doesn't, the gap is called drift.** It is normal. Every model that touches human behaviour has a shelf life, and the only questions are how fast it decays and how soon you find out.

### Three different things can move

It is worth separating them now, because they are detected differently and fixed differently. Using the fraud model:

**1. The inputs change.** The company launches a credit-on-UPI product, and suddenly average transaction amounts double. Nothing about fraud has changed. **The model is simply seeing values it rarely saw in training.** This is **data drift.**

**2. The relationship changes.** The electricity scam. Afternoon payments of ₹4,000 from a known device look exactly as they did last year, **and what has changed is how often they are fraud.** The same input now deserves a different answer. This is **concept drift**, and it is the more dangerous one, because the inputs can look completely normal.

**3. The pipeline breaks.** An app release stops sending `device_age_days`, which arrives as 0 for everyone. **The world hasn't changed at all. Your code has**, somewhere upstream. Strictly this is a bug, and in practice it is the most common cause of a model suddenly behaving strangely.

```
              inputs        relationship     what you do
              look odd?     changed?

data drift       YES            no           maybe retrain
concept drift    often not      YES          new data, new features,
                                             retrain
pipeline bug     YES, sharply   no           FIX THE BUG.
                                             do not retrain
```

### What monitoring needs to look at

So the lesson builds three lookouts, in order of how quickly each can tell you something:

```
a transaction
      │
      ▼
  1. watch what goes IN      feature distributions    minutes
      │
      ▼
    model
      │
      ▼
  2. watch what comes OUT    score distribution       minutes
      │
      ▼
  3. watch what was TRUE     labels                   weeks
```

And then a fourth thing: **what a human does when one of them fires.**

### Reading the diagram

Two boxes: **live inputs**, and a **fraud model.** It is what most teams have on launch day. Before reading on, take the three failures, the credit product, the electricity scam and the missing device field, and **guess which of them you could detect by looking only at the left box.** Keep your answer and check it after step 2.

### What an interviewer will push on

*"How can an ML system fail in production without any errors?"* Through drift or upstream data problems. The service keeps returning valid scores quickly, but input distributions have shifted, the relationship between inputs and outcomes has changed or a feature has silently broken. Standard infrastructure monitoring won't see it, so I'd monitor feature distributions, prediction distributions and performance on labels as they arrive.

> **New words**
> - **Data drift:** a change in the distribution of a model's inputs.
> - **Concept drift:** a change in the relationship between the inputs and the correct output.
> - **Model decay:** a decline in a model's real-world performance over time.

### Check yourself

**1. After a festival sale, average order values triple for a week and a fraud model starts flagging many legitimate customers. Which kind of drift?**
Data drift. The inputs moved outside their usual range while legitimate behaviour stayed legitimate.

**2. Why is "no deploys in the last three months" not reassuring for a model?**
A model can degrade with no change on your side, because the world it predicts has changed, or because an upstream system deployed something that altered its inputs.

## 2
### Watch what goes in

The cheapest lookout first. **A model was trained on data with a certain shape. If the data arriving today has a different shape, you want to know**, and you can know it within minutes, with no labels and no understanding of fraud at all.

### One feature, two pictures

Take a single feature, `device_age_days`: how long this customer has used this phone. **Plot it for the training data, and plot it for yesterday.**

```
TRAINING DATA                    YESTERDAY

0–7     ██                  6%   0–7     ████████████████████  61%
8–30    ████               11%   8–30    ██                     5%
31–180  ██████████         29%   31–180  ████                  13%
181–365 ████████           24%   181–365 ███                   10%
365+    ██████████         30%   365+    ███                   11%
```

You don't need statistics. **Yesterday, 61% of payments came from phones less than a week old.** Either a great many Indians bought new phones on Wednesday, or something is broken. It took one look to know that it deserves attention.

And in this case it was the app release: the Android update stopped sending the field, and the server defaulted it to 0. **To the fraud model, a brand-new device is a strong risk signal**, so it has spent a day declining the rent payments of perfectly ordinary people.

### Putting a number on it

Nobody can look at 300 histograms a day, so you summarise each comparison as one number. The common one in industry, especially in credit and fraud, is the **population stability index**, PSI.

The intuition: **for each bucket, how much has its share changed, weighted so that large relative changes count for more?** Zero means identical. It is a dozen lines:

```python
import numpy as np

def psi(reference, current, bins=10):
    edges = np.unique(np.quantile(reference,
                                  np.linspace(0, 1, bins + 1)))
    edges[0], edges[-1] = -np.inf, np.inf

    ref = np.histogram(reference, edges)[0] / len(reference)
    cur = np.histogram(current,   edges)[0] / len(current)
    ref, cur = ref.clip(1e-6), cur.clip(1e-6)

    return float(((cur - ref) * np.log(cur / ref)).sum())
```

And the conventional reading:

```
PSI  < 0.10     nothing much
     0.10–0.25  worth a look
     > 0.25     something real has changed
```

`device_age_days` yesterday scores **1.4.** An ordinary Tuesday scores 0.02.

(You may also see the Kolmogorov–Smirnov test or Jensen–Shannon distance used for the same job. They answer the same question.)

### The cheaper checks first

Before any index, **three checks catch a large share of real incidents and can be explained to anyone:**

| Check | Query, in words | Catches |
|---|---|---|
| **Null rate** | What share of values is missing? | A field that stopped being sent |
| **Default rate** | What share is exactly 0, or -1, or `unknown`? | **A field being silently filled in** |
| **New categories** | What share of values was never seen in training? | A renamed enum, a new bank, a new app version |

The middle one is what caught `device_age_days`, and note why the null check alone wouldn't have. **The server had already replaced the null with 0.** Code that defaults missing values is very good at hiding outages.

### As a job

Every hour, for every feature the model uses:

```python
def check_inputs(model, window):
    findings = []
    for f in model.features:
        cur = live.values(f.name, window)
        ref = model.reference[f.name]     # saved at training time

        nulls = cur.isna().mean()
        if nulls > ref.null_rate + 0.05:
            findings.append((f.name, f"nulls {nulls:.0%}"))

        score = psi(ref.values, cur.dropna())
        if score > 0.25:
            findings.append((f.name, f"psi {score:.2f}"))
    return findings
```

Notice `model.reference`. **The baseline to compare against is a profile of the training data, saved alongside the model when it was trained.** If you don't save it then, you will be reconstructing it later from memory.

### Compare like with like

A practical trap that produces a lot of false alarms. **3 am on a Sunday doesn't look like 8 pm on a Friday**, and neither looks like the training set as a whole. Compare this hour with the same hour last week, or use a full day as the window. And expect Diwali to set everything off.

### Not all drift matters

A model with 300 features will have some feature drifting on any given day. **Weight your attention by how much the model relies on the feature.** A PSI of 0.4 on the model's most important input is urgent. The same on its 280th is a note for later.

### What this lookout can't see

Now check the guess from step 1. **The credit product would show up here**, as a shift in amounts. **The missing device field would show up here**, loudly. **And the electricity scam would not show up at all.**

Those payments have ordinary amounts, at ordinary hours, from ordinary devices. **Every input distribution is stable.** Input monitoring is necessary, and concept drift walks straight past it.

### Reading the diagram

A box has appeared off the live inputs: **input drift.** Note that its arrow comes from the inputs and **doesn't pass through the model.** Say what that implies about two things: **how quickly it can fire, and whether it needs to know anything about fraud.**

### What an interviewer will push on

*"How would you detect data drift for a model with 300 features?"* Save a statistical profile of each feature from the training data, then compare live windows against it: null and default rates, unseen categories and a distance such as PSI. Run it hourly or daily against comparable periods, weight alerts by feature importance and remember it detects input shifts and broken pipelines, not concept drift.

> **New words**
> - **Population stability index (PSI):** a measure of how much a variable's distribution has shifted relative to a reference.
> - **Reference profile:** summary statistics of the training data, stored for comparison with live data.

### Check yourself

**1. A feature's null rate is flat at 0% and the share of its values equal to -1 jumped from 1% to 70%. What probably happened?**
The field stopped arriving and an upstream service is filling in -1 as a default. Monitoring only nulls would have missed it.

**2. PSI is 0.31 on a feature with almost no importance to the model. Do you page someone?**
No. Record it. Paging should be reserved for shifts in features that materially affect predictions.

## 3
### Watch what comes out

There is a second place you can look without waiting for any labels, and it has a lovely property: **it compresses all 300 features into one number that you already compute.** The score itself.

### The model's own distribution

The fraud model outputs a probability for every payment, and on most days those probabilities have a very stable shape. **Mostly near zero, with a small tail of suspicious ones.**

```
A NORMAL DAY                        A STRANGE DAY

0.0–0.1  ████████████████████ 94.1%  0.0–0.1  ██████████████  71.8%
0.1–0.5  █                     4.2%  0.1–0.5  ███             14.0%
0.5–0.8  ▏                     1.1%  0.5–0.8  ██               8.9%
0.8–1.0  ▏                     0.6%  0.8–1.0  █                5.3%

flagged for review: 0.6%            flagged for review: 5.3%
```

**You don't need to know whether any individual score is right to know that something has happened.** Fraud did not become nine times more common between Tuesday and Wednesday. Either the inputs have changed, the model or its config has changed or there is a real attack under way. All three need a person.

This is **prediction drift.**

### Three numbers to keep

You rarely need the whole histogram. Track these per hour:

| Metric | In words | A jump means | A drop means |
|---|---|---|---|
| **Mean score** | How worried is the model overall? | Broken input, or an attack | **The model may have gone blind** |
| **Flag rate** | What share crosses the decision threshold? | **Customers are being declined** | Fraud is being waved through |
| **Score PSI** | Has the shape changed? | Something systemic | Something systemic |

Note that **a drop is as interesting as a jump**, and much easier to miss, because nobody complains. If a bug makes every score 0.02, the support queue goes quiet and the dashboards look marvellous.

### The decision is what people feel

For most systems, the output that matters is what is done with the score. **So monitor actions too**: approvals, declines, payments sent for review and the queue of the fraud operations team. *Declines up 6× since 14:00* is an alert that a director of operations understands immediately.

### Cut it by segment

Overall numbers can hide a great deal. **The same three metrics, sliced, find things hours earlier:**

```
flag rate, today against same day last week

overall                 0.6%  →  0.9%     hmm
├─ iOS                  0.5%  →  0.5%
├─ Android 14           0.6%  →  0.6%
└─ Android, app v8.21   0.7%  → 11.4%     ◀── it's the release
```

A 0.3-point rise overall might have been shrugged at. **Sliced by app version, it is a diagnosis.** Useful slices are usually: app version, platform, region, merchant category and payment rail.

### In code

```python
def check_outputs(window):
    alerts = []
    now  = scores.in_window(window)
    then = scores.in_window(window.same_time_last_week())

    rate_now  = (now  > THRESHOLD).mean()
    rate_then = (then > THRESHOLD).mean()

    if rate_now > 2 * rate_then:
        alerts.append(f"flag rate up: {rate_then:.2%} → {rate_now:.2%}")
    if rate_now < 0.5 * rate_then:
        alerts.append(f"flag rate down: {rate_then:.2%} → {rate_now:.2%}")
    if psi(then, now) > 0.25:
        alerts.append("score distribution has shifted")

    return alerts
```

It needs one thing from the serving path: **every score is logged, with the model version and a few dimensions to slice by.** Add that on day one.

### Tie it to what changed

When an output alert fires, the first question is always *what changed around then?* **So put changes on the same chart**: model deploys, threshold changes, feature pipeline deploys, app releases and marketing campaigns, as vertical lines.

```
flag rate
  │                          ╭──────────
  │                          │
  │                          │
  │ ─────────────────────────╯
  └──────────────────────────┼─────────▶
                             ▲
                  android v8.21 rollout, 14:02
```

**A step change that begins at the moment of a release has more or less solved itself.**

### What this still can't tell you

Run the electricity scam past this lookout. **The model scores those payments 0.04. So do the millions of legitimate afternoon payments.** The score distribution doesn't move. The flag rate doesn't move.

That is the unsettling property of concept drift: **a model that is confidently wrong about something new produces perfectly normal-looking output.** For that, there is no substitute for finding out what actually happened to the money, which is the next step.

### Reading the diagram

A second lookout: **prediction drift**, with its arrow coming from the model. Compare it with the input box beside it. **Give one incident that the input box catches and this one doesn't, and one that this one catches and the input box doesn't.** (For the second, think about a threshold or model config change.)

### What an interviewer will push on

*"Labels take weeks to arrive. What can you monitor today?"* The model's outputs: score distribution, flag or approval rate and downstream actions, compared with the same period last week and sliced by app version, region and similar dimensions, with deploys annotated. Both rises and drops matter. It catches systemic problems in minutes and won't catch a model that is confidently wrong about a new pattern.

> **New words**
> - **Prediction drift:** a change in the distribution of a model's outputs.
> - **Flag rate:** the share of predictions that cross the threshold for an action.

### Check yourself

**1. A fraud model's flag rate falls from 0.6% to 0.02% overnight and support tickets drop. Good news?**
Almost certainly not. The model may have stopped detecting anything, for example because a feature broke or a threshold changed. Investigate immediately.

**2. Why compare with the same hour last week instead of with the previous hour?**
Traffic and behaviour have strong daily and weekly cycles. Comparing with the previous hour would alert on normal changes, such as morning traffic picking up.

## 4
### Waiting for the truth

The first two lookouts tell you that something is *different.* **Only one thing can tell you that the model is *wrong*: knowing what actually happened.** And in fraud, you find that out slowly.

### How a label is born

Follow one payment from the electricity scam:

```
12 May   a pensioner pays ₹4,200.   model says 0.04.  approved
13 May   nothing
   ...
29 May   their son visits, sees the message, understands
 2 June  they call the bank and file a dispute
         bank investigates
26 June  confirmed as fraud
                                         label: FRAUD
                                         45 days later
```

**For 45 days, this payment sat in the data looking like a success.** And that is a case that got reported. Some never are.

So if you compute *recall on last week's payments*, you will get a wonderful number, **because last week's fraud hasn't been discovered yet.**

### Delay varies enormously

It is a property of the problem, and worth knowing for any system you are asked to design:

| Prediction | You learn the truth |
|---|---|
| Will they click this ad? | **Seconds** |
| Will this food order be late? | An hour |
| Will this user churn? | 30 days |
| **Is this payment fraud?** | **Weeks to months** |
| Will this loan default? | **A year or more** |

### Do the accounting properly

With delayed labels, the rule is: **evaluate a period only once it has matured.** Report last week's performance in eight weeks' time, and label the chart accordingly.

```sql
SELECT date_trunc('week', t.created_at)            AS week,
       count(*) FILTER (WHERE t.flagged AND l.fraud)
         * 1.0 / nullif(count(*) FILTER (WHERE l.fraud), 0)
                                                   AS recall,
       count(*) FILTER (WHERE t.flagged AND l.fraud)
         * 1.0 / nullif(count(*) FILTER (WHERE t.flagged), 0)
                                                   AS precision
FROM   txns t
JOIN   labels l ON l.txn_id = t.id
WHERE  t.created_at < now() - interval '60 days'   -- matured only
GROUP  BY 1
ORDER  BY 1;
```

**Recall**: of the fraud that happened, how much did we flag? **Precision**: of what we flagged, how much was fraud? Run over mature weeks, the company's chart tells the story plainly, three months before finance did:

```
week of    recall   precision
6 Apr       91%       38%
20 Apr      90%       37%
4 May       84%       38%     ◀── it starts here
18 May      71%       36%
1 Jun       62%       37%
```

Notice that **precision didn't move.** What it flagged was as good as ever. It had simply stopped seeing a category of fraud.

### But don't wait two months: use proxies

Sixty days is a long time to be losing money. **So look for things that are correlated with the eventual label and arrive much sooner.** They are called **proxy labels**, and there are usually several:

| Proxy | Arrives in | Caveat |
|---|---|---|
| **Customer calls the helpline about a payment** | Hours to days | Noisy |
| **Disputes opened**, before they are investigated | Days | Some won't be fraud |
| **The receiving account is frozen by another bank** | Days | Partial coverage |
| Payee receives from many new senders, then empties out | A day | **A pattern, not a confirmation** |
| Complaints on the national cyber crime portal, 1930 | Days | Only reported cases |

In May, *disputes opened on approved afternoon payments under ₹5,000* **had tripled within twelve days.** An alert on that would have saved most of the quarter.

### And buy some labels

You can also create fast ground truth on purpose. **Each day, send a small random sample of approved payments to a human analyst to check**, say 500.

```python
def should_audit(txn):
    h = int(sha256(txn.id.encode()).hexdigest(), 16)
    return h % 10_000 < 5            # 0.05%, at random
```

*At random* is the important part. Analysts normally look only at what the model flagged, **which by definition contains none of the fraud the model is blind to.** A random sample of approvals is the only unbiased view of what is getting through.

### A bias in the labels themselves

One more subtlety, which makes a good interview moment. **When the model declines a payment, the payment doesn't happen, so you never learn whether it would have been fraud.** Your labels exist only for what the model allowed, plus confirmed catches.

Retrain naively on that and the model learns from a world filtered by its own decisions. **A small randomised holdout**, or analyst review of a sample of declines, keeps some evidence flowing from the other side.

### Reading the diagram

The third lookout: **labels (45 d delay).** The number in its label is the whole step. **Put the three lookouts on a timeline for the electricity scam, which began on 12 May**: what did inputs say, what did scores say and on what date could matured labels first have said anything? Then add a fourth mark for the earliest proxy.

### What an interviewer will push on

*"Ground truth for your fraud model arrives after 45 days. How do you know it's working this week?"* In layers: input and score drift within minutes, proxy labels like disputes and helpline contacts within days and a random sample of approved transactions reviewed by analysts for unbiased early estimates. True precision and recall are computed on matured weeks. I'd also account for declined transactions having no natural labels.

> **New words**
> - **Ground truth:** the actual outcome a prediction is evaluated against.
> - **Proxy label:** an earlier-available signal correlated with the true outcome.
> - **Matured data:** data old enough that its outcomes have largely become known.

### Check yourself

**1. A dashboard shows fraud recall of 97% for the last seven days. Why is this number misleading?**
Most of last week's fraud hasn't been reported or confirmed yet, so the denominator is incomplete. Recall should be computed on matured periods.

**2. Why audit a random sample of approved transactions when analysts already review flagged ones?**
Flagged transactions can't reveal fraud that the model misses. A random sample of approvals estimates what is getting through.

## 5
### It's 2 am and it fired

The three lookouts are built. At 2:14 am, an alert wakes the on-call engineer:

> **fraud-scoring: flag rate 0.6% → 7.2% over the last hour**

They have an alarm and a laptop. **This last step is what they do in the next twenty minutes**, and it is where a monitoring system becomes useful or becomes noise.

### The reflex that makes it worse

The tempting line of thought: *the model has drifted. Retrain it on recent data.* **Stop.** There are at least three completely different situations that produce this exact alert, **and retraining is right for only one of them.**

### Three suspects

| | **A pipeline bug** | **A real change** | **An attack** |
|---|---|---|---|
| Example | An app release sends amounts in paise | A festival sale: everyone buys phones at midnight | Stolen credentials being used in bulk |
| The flagged payments are | Ordinary, with one absurd field | Ordinary, legitimate | **Actually bad** |
| Right response | **Fix or roll back the release** | Raise the threshold for now. Retrain later | **Leave the model on.** Escalate |
| If you retrain | **You teach it the bug** | Reasonable, on matured data | Slow and beside the point |
| If you switch the model off | Restores service | Restores service | **You have opened the door** |

Read the bottom row across. **The same action is fine in one column and catastrophic in another**, which is why diagnosis comes before action.

### Twenty minutes, in order

A runbook that separates them, cheapest question first:

```
1. DID WE CHANGE ANYTHING?                             2 min
   deploys, app releases, config, threshold
   → something shipped at the start of the jump?
     suspect a bug. roll it back.

2. IS ONE FEATURE ABSURD?                              5 min
   open the input drift panel, sort by PSI
   → amount's median is 100× yesterday?
     it's a units bug. find the producer.

3. WHERE IS IT CONCENTRATED?                           5 min
   slice by app version, merchant, region, hour
   → one app version?          bug
   → one merchant category, everywhere?   probably real
   → many accounts, few devices or IPs?   probably an attack

4. READ TWENTY OF THEM.                                8 min
   actual flagged payments, as rows
   → do they look like customers, or like crime?
```

**Step 4 is the one people skip and the one that most often settles it.** Twenty rows take a few minutes to read.

### How it went that night

```
2:14  alert
2:16  no deploys on our side. app release v8.24 began 1:30
2:19  PSI: amount 2.8. median ₹41,000, normally ₹410
2:21  sliced: 100% of the excess is app v8.24
2:23  cause: v8.24 sends amount in paise
2:27  mitigation: server divides by 100 for v8.24
      and the rollout is halted
2:40  flag rate 0.6%. incident closed. back to bed
```

**Twenty-six minutes, and the model was never touched.** It had been doing its job perfectly: being very suspicious of people apparently paying ₹41,000 for tea.

### Have the levers ready

Diagnosis is only useful if there is something safe to do next. **Build these before you need them**, each as a flag or a command:

- **Change the decision threshold**, without a deploy
- **Fall back to a simple rule set**, if the model's output can't be trusted
- **Roll back to the previous model version**, from the registry
- **Disable a single feature**, using its default value instead
- **Route a segment to manual review**

Write which of them on-call may use alone, at 2 am, and which need a second person. *Lowering fraud protection for all payments* should need two.

### Then close the loop

For real drift, the response continues after the night:

1. **Label the new pattern.** Analysts review and tag examples of it
2. **Ask whether the model can see it at all.** For the electricity scam, retraining on the same features would barely help. It needed **a new feature**: *is this customer on a phone call while making this payment?*, and *has this payee received from many elderly customers this week?*
3. **Retrain through the normal pipeline**, with its validation, gates and staged release
4. **Add the incident to the evaluation set**, so that no future model is promoted while blind to it

### Alert on things someone can act on

The callout on this step, and the difference between a monitoring system and a source of email. **If a model has 300 features and each drift check alerts, on-call gets 40 messages a day and mutes the channel by Friday.**

Sort every signal into one of three:

| Level | Examples | Goes to |
|---|---|---|
| **Page**, wake someone | Flag or decline rate 3× baseline. A top-5 feature all null. No scores being produced | On-call, with a runbook link |
| **Ticket**, look this week | PSI above 0.25 on a mid-importance feature. Recall down 5 points on matured weeks | The model's owning team |
| **Dashboard**, no notification | Small shifts in minor features. Seasonal movement | Nobody, until they go looking |

A good test for anything in the first row: ***if this fires at 2 am, is there a specific thing the person can do before morning?*** If not, it belongs in the second row.

And every page carries its context: **what changed, by how much, since when, the recent deploys and a link to the runbook.** The difference between *"PSI threshold exceeded"* and *"Flag rate up 12× since 01:35, all of it on app v8.24, released 01:30"* is most of the twenty minutes.

### The whole answer, in one minute

> "Models fail silently, so I monitor in layers: input distributions and null or default rates against a training profile, the score distribution and flag rate sliced by segment, and precision and recall on matured labels, with proxies and a random audited sample to cover the label delay. On an alert I first determine whether it's a pipeline bug, a real shift or an attack, because the responses differ, and only retrain through the normal gated pipeline. I page only on things on-call can act on, with a runbook."

### Reading the diagram

The finished system, ending in **triage: data bug or real drift?**, with an **alert** edge leading to it. Run all three failures from step 1 through the whole picture: **the credit product, the electricity scam and the missing device field.** For each, say which lookout sees it first, roughly how long that takes and which row of the suspects table it lands in.

### What an interviewer will push on

*"You're paged because a fraud model's decline rate has spiked tenfold. Walk me through it."* I'd check recent releases and config changes, then input drift for a broken feature, then slice the spike by app version, merchant and device and read a sample of declined transactions. A bug gets rolled back, a legitimate surge may get a temporary threshold change and an attack means keeping the model on and escalating. I wouldn't retrain as a first response.

> **New words**
> - **Triage:** establishing what kind of problem an alert represents before choosing a response.
> - **Runbook:** a written procedure for responding to a specific alert or incident.

### Check yourself

**1. A model starts approving far more loans than usual after an upstream team changed how income is reported, from monthly to annual. Retrain?**
No. It is a pipeline bug: income now looks twelve times larger. Fix or convert the input. Retraining would teach the model the broken units.

**2. Which of these should page at 2 am: PSI of 0.12 on a minor feature, or zero fraud flags in the last hour on normal traffic?**
Zero flags. It suggests the model has stopped working and there is something to do now. The small PSI shift belongs on a dashboard.

**3. After confirming real concept drift from a new scam, the team retrains on fresh data and recall barely improves. What would you consider?**
That the existing features can't distinguish the new pattern. New signals may be needed, plus rules or manual review as an interim measure.
