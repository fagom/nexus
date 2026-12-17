## 1
### `model_final_v2_REAL.pkl`

A lending startup in Gurugram decides whether to approve small loans with a machine learning model. It was built a year and a half ago by their first data scientist, Ishaan, and it has worked well. **In November, the default rate starts climbing.** The obvious response is to retrain it on recent data.

Ishaan left in June. An engineer named Neha goes to find out how the model was made, and finds:

- A file on the server called `model_final_v2_REAL.pkl`
- A notebook called `training (copy) (3).ipynb`, **whose cells have been run out of order**
- A line in it that reads `df = pd.read_csv('/Users/ishaan/Desktop/loans_cleaned.csv')`
- A comment: `# drop the weird ones`

Neha runs the notebook anyway, with data they assemble themselves. **It produces a model that approves 30% more loans than the live one.** Nobody can say why.

### List the questions that have no answer

This is worth doing explicitly, because each unanswerable question becomes a box in the pipeline we are going to build:

| Question | Answer today |
|---|---|
| What data was the live model trained on? | **On a laptop that was wiped in June** |
| What were *the weird ones*, and why were they dropped? | Ask Ishaan |
| Which code and library versions produced this file? | Unknown |
| How good was it when it shipped? | A screenshot in Slack |
| **If we retrain, how do we know the new one is safe to use?** | **We don't** |
| If the new one is bad, how do we go back? | Hope nobody overwrote the `.pkl` |

The second to last is the dangerous one. **This model decides whether people get loans.** A worse model isn't a worse dashboard. It is money lent to people who can't repay it, or refused to people who could.

### Nothing unusual happened

It would be easy to read this as a story about a careless person, and it isn't. **This is what naturally results from doing ML the way it is first done.** Exploring data in a notebook is the right way to find out whether a model is possible. The problem is that the exploration *became the production process*, without anyone deciding that it should.

You already know the equivalent in software. **Nobody deploys a web service by SSHing in and editing files**, though that is how many first versions of things are run. You put the code in git, build it in CI, test it, release it in stages and can roll it back.

### A model needs the same, plus one thing

The extra complication is that **a model is produced from code *and data***:

```
ordinary service     code  ────────────▶  build

ML model             code  ──┐
                             ├──────────▶  model
                     data  ──┘
                             ▲
                             └── changes every day,
                                 without anyone committing
```

So version control for the code isn't enough. **You can check out the exact commit from last year, run it today and get a different model**, because the tables it reads have changed. A reproducible pipeline has to pin both.

### What we want instead

One command, run by anyone, that goes from raw data to a model that is safe to use:

```
  warehouse
      │
      ▼
  1. validate the data        is this fit to train on?
      │
      ▼
  2. train                    pinned code, pinned data
      │
      ▼
  3. evaluate                 is it better than what's live?
      │
      ▼
  4. register                 store it, with how it was made
      │
      ▼
  5. release                  shadow, then canary, then all
      │
      ▼
  6. monitor                  and trigger the next run
```

That is a **training pipeline**, and the practice of running ML this way is usually called **MLOps.** Each remaining step of the lesson is one or two of those lines, and each answers a question from Neha's table.

### The first move costs an afternoon

Before any tooling, there is a step that removes most of the pain: **turn the notebook into a script that runs from top to bottom, with its inputs as arguments, and commit it.**

```python
# train.py
import argparse, random
import numpy as np

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True)   # no desktop paths
    p.add_argument("--out", required=True)
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed)

    df = load(args.data)
    df = drop_test_accounts(df)     # was: "drop the weird ones"
    model = fit(df, seed=args.seed)
    save(model, args.out)

if __name__ == "__main__":
    main()
```

Notice the renamed line. **Writing `drop_test_accounts` forced somebody to find out what the weird ones were.** Add a lockfile for the dependencies, and *which code made this?* now has an answer.

### Track every run

And one more cheap thing: **record each training run**, its parameters, data and resulting metrics. Tools such as MLflow or Weights & Biases do this in a few lines:

```python
import mlflow

with mlflow.start_run():
    mlflow.log_params({"data": args.data, "seed": args.seed,
                       "commit": git_sha()})
    model = fit(df, seed=args.seed)
    mlflow.log_metrics(evaluate(model, holdout))
```

In a year, *how good was it when it shipped?* is a row in a table instead of a screenshot.

### Reading the diagram

Two boxes: a **warehouse / feature store**, and a **training job, tracked run.** It is the minimum: data in a shared place instead of on a desktop, and a run that is recorded. **Which of Neha's six questions do these two boxes already answer, and which still have no answer?** The remaining ones are the remaining boxes.

### What an interviewer will push on

*"A team trains models in notebooks and deploys the output by hand. What are the risks and what would you do first?"* The model can't be reproduced, audited or safely retrained. First I'd turn training into a parameterised script in version control, point it at shared, snapshotted data and track runs with code version, data and metrics. Then add data validation, evaluation against production, a registry and staged release.

> **New words**
> - **Training pipeline:** an automated, repeatable sequence that turns data into an evaluated, deployable model.
> - **MLOps:** the practices and tooling for building, deploying and operating ML systems reliably.
> - **Reproducible:** able to be re-run to produce the same result from the same recorded inputs.

### Check yourself

**1. A team has their training code in git with good history. Can they reproduce last year's model?**
Not necessarily. They also need the data as it was then, the dependency versions and any random seeds.

**2. Why is running notebook cells out of order a problem for reproducibility?**
The result depends on hidden state from the order of execution, which isn't recorded. Re-running the notebook from the top may produce something different.

## 2
### Before you train, look

Neha has built the script and schedules it for Sunday nights. **The third Sunday, something happens that is worth understanding in detail.**

On the previous Wednesday, a team that owns the loan application form shipped a redesign. The field for monthly income changed from a number input to a dropdown, **and the new form started writing income to a new column.** The old column, `monthly_income`, has been `NULL` for every application since.

### What the pipeline does with that

Walk it through with no checks in place:

```
1. query the last 6 months of applications     ✓ succeeds
2. NULL incomes → fillna(0), as the code says  ✓ succeeds
3. train                                       ✓ succeeds
4. save the new model                          ✓ succeeds

exit code 0. a green tick. a Slack message: "retrain complete"
```

**Every step succeeded.** And the model has just learned, from several thousand rows, that applicants with an income of zero repay their loans perfectly well. **Income has stopped mattering to it.** Put that into production and it will approve ₹2 lakh loans for people with no income at all.

This is the characteristic failure of data pipelines. **Bad data rarely raises an exception. It produces a confident, wrong model.**

### So the first step is to refuse

Before any training, **check that the data looks like data we would want to learn from**, and stop if it doesn't. It is input validation, applied to a dataset.

There are five families of check, and they are all simple:

| Check | Question | Would catch |
|---|---|---|
| **Schema** | Are the expected columns there, with the right types? | A renamed or dropped column |
| **Volume** | Is the row count about what it usually is? | Half the data failed to load |
| **Nulls** | Is the share of missing values normal? | **The income field** |
| **Ranges** | Are values physically plausible? | Age 3, income in paise |
| **Label rate** | Is the share of positive outcomes normal? | A broken join that labels everyone as a defaulter |

### In code

You can use Great Expectations, Pandera or TensorFlow Data Validation. **You can also write it in thirty lines, and seeing it is useful:**

```python
class BadData(Exception): ...

def validate(df, ref):
    problems = []

    missing = set(ref.columns) - set(df.columns)
    if missing:
        problems.append(f"missing columns: {sorted(missing)}")

    if not 0.7 * ref.rows <= len(df) <= 1.5 * ref.rows:
        problems.append(f"row count {len(df):,}, "
                        f"expected about {ref.rows:,}")

    for col, usual in ref.null_rates.items():
        now = df[col].isna().mean()
        if now > usual + 0.05:
            problems.append(f"{col}: {now:.1%} null, "
                            f"usually {usual:.1%}")

    if not df.age.between(18, 100).all():
        problems.append("age outside 18-100")

    rate = df.defaulted.mean()
    if not 0.5 * ref.label_rate <= rate <= 2 * ref.label_rate:
        problems.append(f"default rate {rate:.1%}, "
                        f"usually {ref.label_rate:.1%}")

    if problems:
        raise BadData("\n".join(problems))
```

### Run it on that Sunday

```
02:00  pipeline start: loan-risk
02:03  validate

       BadData:
         monthly_income: 38.4% null, usually 0.6%

02:03  pipeline stopped. production model unchanged.
       alerted #risk-ml
```

**Three minutes in, with one line that names the problem.** On Monday, Neha reads it, sees that the nulls begin on Wednesday and walks over to the forms team. Meanwhile the old model, which is fine, keeps running.

Notice the second to last line. **The safe outcome of a failed retrain is that nothing changes.** A pipeline should be built so that stopping is always harmless.

### Where the thresholds come from

`ref` in that code is a **profile of a dataset you trust**: the row count, null rates and label rate from the last few good runs. Compute it, store it and compare against it.

Two calibration notes. **Set thresholds loose enough that a normal Diwali week doesn't trip them**, or people will start overriding the check. And separate **errors**, which stop the run, from **warnings**, which are posted and don't. A missing column is an error. A 6% dip in volume is a warning.

### Then snapshot it

Once the data passes, do one more thing before training on it: **freeze it.** Write the exact rows to a path that will never change, and record its hash.

```python
path = f"s3://ml-data/loan-risk/{run_id}/train.parquet"
df.to_parquet(path)
mlflow.log_params({"data": path, "data_sha256": sha256(df)})
```

A few gigabytes of object storage, and **the question *what was this model trained on?* is closed forever.** For a lender, a regulator may one day ask it. (Personal data in snapshots needs access control, and a way to honour deletion.)

### Push the check upstream, too

One last thought, which is the staff-level observation. **The pipeline caught the problem on Sunday. The problem was created on Wednesday.** For four days the live model was also receiving `NULL` income for new applicants, and nobody noticed that either.

So the same null-rate check belongs **on the serving inputs, continuously**, and the forms team and the risk team need a **data contract**: an agreement that this column is consumed by a production model and can't change shape without notice.

### Reading the diagram

A box has been inserted between the warehouse and training: **data validation, schema · volume · nulls.** Note that it sits **before** the training job. For each of the three words in its label, invent an incident at a company you know that it would have caught, and then say **what the pipeline does in the minute after it fails.**

### What an interviewer will push on

*"Your model retrains automatically every week. How do you protect against bad training data?"* A validation stage before training that compares the dataset with a reference profile: schema, row counts, null rates, value ranges and label rate. Hard failures stop the run and alert, leaving the current model in place. I'd snapshot the validated data with the run, and monitor the same properties on serving inputs.

> **New words**
> - **Data validation:** automated checks that a dataset has the expected structure and statistical properties.
> - **Data snapshot:** an immutable copy of the exact data used for a training run.
> - **Data contract:** an agreement between a data producer and its consumers about the shape and meaning of the data.

### Check yourself

**1. A retrain's validation shows the default rate is 41% where it is usually 4%. Name a plausible cause that isn't a real change in borrowers.**
A broken label join or a changed status code, so loans that are merely open are being counted as defaulted.

**2. Why shouldn't the pipeline "fix" the null incomes by imputing the median and carrying on?**
It would hide an upstream breakage and train on fabricated values for a third of the rows. A sudden change in missingness should stop the run for a person to look at.

## 3
### Better than what?

The data is good and training finishes. **There is now a new model file, and a question that decides whether it ever touches a customer: is it better than the one we have?**

### The comparison that doesn't count

Neha's first version of the evaluation printed this:

```
new model AUC: 0.812
```

It is a fine-looking number and it answers nothing. **Is 0.812 good? The live model might be 0.84.** A score only means something next to another score, computed **on the same data, in the same way.**

### Same exam, both students

So the evaluation loads the production model and runs both on one held-out set: **recent loans that neither model was trained on, whose outcomes are now known.**

```python
def compare(candidate, production, holdout):
    X, y = holdout.features, holdout.defaulted
    return {
        "candidate":  roc_auc_score(y, candidate.predict(X)),
        "production": roc_auc_score(y, production.predict(X)),
    }

# {'candidate': 0.812, 'production': 0.781}
```

Now 0.812 means something. **On the loans from September, the new model ranks risk better than the old one.** Three details make this trustworthy:

- **The holdout is later in time** than the training data, since in production the model predicts the future
- **It is fixed for the comparison**, so both see identical rows
- **The outcomes have matured.** A loan issued last week hasn't had time to default, and would look falsely good

### Then open it up

An overall improvement is necessary and not sufficient. **Break the same comparison down by the groups that matter:**

```
slice                    n     production   candidate
─────────────────────  ─────   ──────────   ─────────
salaried               18,400     0.79        0.84    ▲
self-employed           7,100     0.77        0.79    ▲
loans > ₹2 lakh         2,300     0.80        0.81    ▲
first-time borrowers    3,900     0.76        0.61    ▼▼▼
tier-3 cities           4,600     0.75        0.77    ▲
─────────────────────  ─────   ──────────   ─────────
overall                31,600     0.78        0.81    ▲
```

**Better overall, and much worse for first-time borrowers**, the customers the company is trying to grow and the ones with the least history to go on. Salaried applicants are the majority, their improvement dominated the average and the average hid it.

Deploy on the overall number and the company spends six months approving the wrong first loans. **This table is the single most valuable output of the pipeline.**

### Ranking isn't the whole decision

For a lender, one more translation is needed. The model outputs a probability and the business applies a cut-off. **So evaluate at the point where decisions are made:**

```
at today's approval cut-off          production   candidate

applicants approved                     62.0%       62.3%
default rate among approved              4.3%        3.6%
expected loss per 1,000 loans           ₹6.1L       ₹5.2L
```

*Same number of loans, fewer defaults, ₹90,000 less loss per thousand* is a sentence the head of risk can make a decision with. **AUC is not.**

### And check it's fair

For a model that decides who gets credit, there is a further set of rows, and they aren't optional. **Compare approval rates and error rates across groups where unequal treatment would be unlawful or wrong**, such as gender, and also check proxies for them such as pin code. A candidate that improves loss by refusing one community more often is not an improvement. Compliance and legal should own the thresholds.

### Turn it into a gate

The point of all this is that **the pipeline decides whether to continue, using rules written down in advance:**

```python
RULES = [
    ("overall AUC must not fall",
     lambda r: r.auc >= r.prod_auc - 0.005),
    ("no slice may fall by more than 0.03",
     lambda r: all(s.auc >= s.prod_auc - 0.03 for s in r.slices)),
    ("default rate among approved must not rise",
     lambda r: r.default_rate <= r.prod_default_rate),
    ("scores must be calibrated within 2 points",
     lambda r: r.calibration_error < 0.02),
]

def gate(report):
    failed = [name for name, ok in RULES if not ok(report)]
    if failed:
        raise NotGoodEnough(failed)
```

The candidate above is stopped:

```
03:41  evaluate
       NotGoodEnough:
         - no slice may fall by more than 0.03
           (first-time borrowers: 0.76 → 0.61)
03:41  pipeline stopped. production model unchanged.
```

On Monday it takes an hour to find the cause: **a bureau feature that is empty for first-time borrowers had become the model's favourite.** It is fixed before any customer meets it.

The last rule deserves a word. **Calibration** means that among applicants given a 10% risk, about 10% actually default. A model can rank perfectly and have probabilities that are off by a factor of two, **and a fixed cut-off applied to it would change the company's lending overnight.**

### Don't wear out the exam

One subtle discipline. **If you try thirty variations and keep the one that does best on the holdout, you have partly fitted the holdout.** Tune on a separate validation set, and use the holdout once, for the gate. Move it forward in time with each retrain.

### Reading the diagram

A new box after training: **evaluation, vs prod · by slice.** The two halves of that label are the two ideas in the step. **Say what would have happened on Monday morning with only the first half, and with neither.**

### What an interviewer will push on

*"How do you decide whether a retrained model can replace the production one?"* Evaluate both on the same recent, matured, held-out data and gate on predefined rules: no regression overall, no material regression on important slices, the business metric at the operating threshold, calibration and fairness checks. If any fails, the pipeline stops and production keeps the current model.

> **New words**
> - **Slice evaluation:** measuring model performance separately on meaningful subgroups.
> - **Calibration:** the agreement between predicted probabilities and observed frequencies.
> - **Operating point:** the threshold at which a model's scores are turned into decisions.

### Check yourself

**1. A candidate improves overall AUC by 0.02 and worsens AUC for self-employed applicants by 0.09. Ship?**
No. A large regression on an important segment is hidden by the average. Investigate it first.

**2. Why evaluate on loans from several months ago instead of last week's?**
Last week's loans haven't had time to default, so their labels aren't known yet. Evaluation needs outcomes that have matured.

## 4
### Put it on the shelf, with a label

A candidate has passed validation and the gate. **Now it needs somewhere to live that isn't a filename.** This step is short, unglamorous and it is the one you will be most grateful for at 2 am.

### The directory everyone ends up with

```
models/
  model.pkl
  model_new.pkl
  model_new_fixed.pkl
  model_final.pkl
  model_final_v2.pkl
  model_final_v2_REAL.pkl
  model_dec_DO_NOT_USE.pkl
```

At 2 am, approvals have gone strange. The on-call engineer needs to answer three questions quickly, **and this directory can't answer any of them**:

1. Which of these is running?
2. How was it made?
3. **Which one was running last week, so I can put it back?**

### A registry

A **model registry** is the answer, and conceptually it is one table. **Each trained model gets an immutable version number, a record of how it was produced and a status.**

```
loan-risk

version  trained     auc    data        commit   status
───────  ──────────  ─────  ──────────  ───────  ──────────
  v14    2026-09-06  0.781  run-8f21    3be91d2  archived
  v15    2026-10-04  0.794  run-a04c    7aa10fe  previous
  v16    2026-11-08  0.809  run-c7b3    9d2e4b1  PRODUCTION
  v17    2026-12-13  0.818  run-e119    1f66c0a  staging
```

Read it at 2 am. **v16 is running. v15 was running before it. Everything about both is here.** MLflow, SageMaker, Vertex AI and others provide this, and a small team could build it on Postgres and S3 in a week.

### Lineage is the point

The columns that matter most are `data` and `commit`. Together they let you walk backwards from a decision to its causes, which is called **lineage**:

```
"Why was this applicant refused on 2 December?"
        │
        ▼
decision log     scored 0.31 by loan-risk v16
        │
        ▼
registry         v16 = commit 9d2e4b1 + data run-c7b3
        │
        ├──▶  git          the exact training code
        ├──▶  object store the exact 184,220 rows
        └──▶  run record   metrics, slices, who approved it
```

In lending, insurance or hiring, **that is a question a regulator can ask you, and it needs an answer.** It is also simply how you debug.

For the first line to work, **every prediction your service logs must include the model version.** It is one field.

### What a version contains

More than the weights. **Everything needed to run it correctly:**

```yaml
name: loan-risk
version: 16
artifact: s3://ml-models/loan-risk/16/model.txt
code_commit: 9d2e4b1
data_snapshot: s3://ml-data/loan-risk/run-c7b3/
image: ml-serve@sha256:44c1...      # libraries included
features:                           # names, order, types
  - {name: monthly_income, type: float}
  - {name: bureau_score,   type: int}
  - {name: months_employed, type: int}
threshold: 0.27                     # the approval cut-off
evaluation:
  auc: 0.809
  worst_slice: {name: first_time, auc: 0.772}
approved_by: risk-committee, 2026-11-12
```

Two lines there have caused real incidents when they were kept elsewhere. **The feature list**: a service that passes features in a different order gets nonsense, with no error. And **the threshold**: a new model with the old cut-off can change the approval rate by ten points. **They are part of the model, so they are versioned with it.**

### Deployment points at a version

The serving side then never refers to a file. **It asks the registry which version has a given role:**

```python
record = registry.get("loan-risk", stage="production")
model = load(record.artifact)

def decide(applicant):
    x = build_vector(applicant, record.features)
    score = model.predict(x)
    log.decision(applicant.id, score,
                 model_version=record.version)
    return score < record.threshold
```

### Which makes rollback boring

And here is the payoff. At 2:04 am, with approvals misbehaving:

```bash
$ models promote loan-risk v15 --stage production \
    --reason "v16 approval rate anomaly, INC-3391"

loan-risk: production v16 → v15
serving pods reloaded in 41s
```

**Forty-one seconds, no retraining, no archaeology.** The investigation happens in the morning, with coffee. A rollback that requires reproducing a model is not a rollback.

So two rules: **never overwrite a version, and never delete the previous production model.** And practise the command once before you need it.

### Who may press the button

A last consideration. **Promoting a model to production changes how the company behaves**, so it deserves the controls of a production deploy: the pipeline can register a version and move it to staging, **and moving it to production needs an approval**, recorded in the registry. For some models that is a tech lead. For a credit model it is probably a risk committee.

### Reading the diagram

The change line says **+ model registry**, and the new box is labelled **model registry, lineage.** Do the lineage walk on the diagram, backwards: **start from one refused loan application and go left through every box until you reach rows in the warehouse.** Name what you read off at each.

### What an interviewer will push on

*"A newly deployed model is making bad decisions in production. Walk me through the response."* Roll back first: promote the previous version in the registry, which is kept deployable. Then investigate using lineage, from logged predictions with model version to the training run, data snapshot and code commit. That requires immutable versions that include the feature schema and decision threshold.

> **New words**
> - **Model registry:** a store of versioned models with their metadata and deployment status.
> - **Lineage:** the record linking a model to the data, code and run that produced it.
> - **Promotion:** changing which model version holds a role such as staging or production.

### Check yourself

**1. After a rollback to the previous weights, approvals are still wrong. The threshold is in the service's config file. What happened?**
The old model is running with the new model's threshold. The threshold belongs in the model version, so both change together.

**2. Why log the model version with every prediction?**
Otherwise you can't tell which model made a particular decision, which you need for debugging, for audits and for comparing versions.

## 5
### Let it earn the traffic

Version 17 has passed every offline test and is sitting in staging. **It has still never seen a live loan application.** This step is the gap between *scored well on a file of historical loans* and *safe to decide about real people*, and it is crossed in three stages.

### What offline evaluation can't tell you

A surprising amount:

- Whether the **serving code builds features the same way** training did
- Whether it **responds in time** under real load
- Whether **today's applicants** look like September's
- **What it does to people the old model refused.** Historical outcomes only exist for loans that were approved

So it is introduced gradually, with each stage answering a question the last one couldn't.

### Stage 1: shadow

**Every live application is scored by both models. Only v16's answer is used.** v17's answer is logged and nothing else happens to it.

```
application
     │
     ├──▶  v16  ──▶  decision: APPROVE   ──▶  customer
     │
     └──▶  v17  ──▶  decision: REFUSE    ──▶  log only
```

```python
async def decide(applicant):
    decision = await prod.decide(applicant)
    fire_and_forget(shadow.score_and_log(applicant, decision))
    return decision
```

**Zero customer risk.** After a week, read the comparison:

```
applications scored            41,200
v17 errors or timeouts             0
v17 p99 latency                 38 ms
same decision as v16            94.1%
v17 approval rate               61.7%   (v16: 62.0%)
months_employed, % null        100.0%   ◀── ?
```

Look at the last line. **A feature is null for every single live request.** In the warehouse it is populated, because a nightly job fills it in. At request time it doesn't exist yet. **Offline evaluation could never have found that**, and shadow found it for free. It is fixed, and shadow runs for another week.

### Stage 2: canary

Now let it decide, **for a small and random share of applications.** Say 5%.

```python
def assign(applicant_id):
    h = int(sha256(f"loan-risk-v17:{applicant_id}".encode())
            .hexdigest(), 16)
    return "v17" if h % 100 < 5 else "v16"
```

Hashing the applicant id makes it **random across people and stable for each person**: someone who reapplies an hour later gets the same model.

And decide in advance what would end the canary, **with automatic rollback for the fast signals:**

```yaml
canary:
  share: 5%
  abort_if:
    - error_rate > 0.5%
    - p99_latency > 120ms
    - approval_rate outside [57%, 67%]   # over 1h
  review_at:
    - first_emi_bounce_rate: 45d
```

### The awkward part: labels are slow

Notice the last line of that file, because it is what makes this harder than a canary for a web service. **You can see errors in a minute and approval rates in an hour. You learn whether a loan was good in months.**

So teams watch **an early proxy**, here whether the first EMI bounces, at about 45 days, and they limit exposure while waiting: **a small share, and perhaps a cap on loan size for canary approvals.** The question to ask about any model release is *how long until I would know it is bad, and how much damage can it do in that time?*

### Stage 3: ramp

If the canary holds, increase in steps, with time at each to notice:

```
week 1–2   shadow        0% of decisions
week 3–8   canary        5%      wait for first-EMI data
week 9     ramp         25%
week 10    ramp         50%
week 11    full         95%
ongoing    holdout       5% stays on v16
```

**Keep the small holdout on the old model for a while.** Months later it answers the only question the business really has: *are loans approved by v17 performing better than loans approved by v16, over the same period, in the same economy?* Without it, any improvement could just be a good year.

### The three, compared

| | **Shadow** | **Canary** | **Ramp** |
|---|---|---|---|
| Affects customers? | **No** | A few | Increasingly |
| Catches bugs, nulls, latency | **Yes** | Yes | Yes |
| Catches odd decision patterns | Yes | **Yes** | Yes |
| Catches bad outcomes | No | **Yes, eventually** | Yes |
| Rollback | Nothing to roll back | **Change the percentage to 0** | Promote the previous version |

### Match the ceremony to the stakes

A balanced answer acknowledges that this is heavy, and that it should be. **For a model that reorders "similar products" on a shopping page, you would A/B test it for a week and ship.** For one that decides who gets credit, eleven weeks is reasonable. The structure is the same and the durations scale with what a mistake costs.

### Reading the diagram

A new box after the registry: **shadow → canary → full.** For each of these problems, name the earliest of the three stages that would reveal it: **a feature that is always null at request time; a model that refuses nearly everyone from one state; a model whose approvals default 2% more often.**

### What an interviewer will push on

*"How would you roll out a new credit model safely?"* Shadow it first to catch serving bugs and compare decisions with no customer impact. Then a small randomised canary with automatic abort on errors, latency and approval-rate anomalies, limited exposure while waiting for an early outcome proxy and a gradual ramp. I'd keep a holdout on the old model, because the true labels take months.

> **New words**
> - **Shadow deployment:** running a new model on live inputs without using its outputs.
> - **Canary deployment:** serving a small share of real traffic with the new model before expanding.
> - **Proxy label:** an earlier-available outcome used as a stand-in for the slow, true one.

### Check yourself

**1. A new model passed offline evaluation and throws no errors in shadow, but approves 9% fewer applicants than production on the same requests. Do you proceed to canary?**
Not until the difference is explained. It may be a feature mismatch or a threshold problem. Shadow has done its job by surfacing it before any customer was affected.

**2. Why assign canary traffic by hashing the applicant id instead of choosing randomly per request?**
So the same person gets consistent treatment if they retry or reapply, and so outcomes can be attributed to one model.

## 6
### It runs itself. Now what?

Everything is in place. Data is validated, models are gated, versioned and released in stages. **The last step closes the loop: deciding when to run the pipeline again, and making sure that running it automatically is safe.**

### Why retrain at all

Because **a model is a description of the past**, and the past moves away. In the lender's case, within one year: interest rates rose, a large employer in one city laid off 4,000 people and the company started advertising to students. **The model had opinions about none of it.**

This is **drift**, and left alone it shows up as a slow decline that nobody deploys and nobody is paged for:

```
AUC on each month's matured loans, same model, untouched

Jan  0.809  ████████████████████
Apr  0.801  ███████████████████
Jul  0.786  █████████████████
Oct  0.761  ██████████████
```

### What to watch

Monitoring for a model has layers, ordered by **how soon each can tell you something:**

| Watch | Example | Know within | Needs labels? |
|---|---|---|:---:|
| **Service health** | Errors, latency | Minutes | No |
| **Inputs** | Null rates, value distributions | **Minutes to hours** | **No** |
| **Outputs** | Score distribution, approval rate | **Hours** | **No** |
| Early outcome | First EMI bounced | 45 days | Proxy |
| True outcome | Default | 6–12 months | Yes |

The middle two rows are where most of the value is. **If the approval rate moves from 62% to 71% on a day when nobody deployed anything, something is wrong, and you don't need to wait nine months to start looking.**

A standard way to put a number on *has this distribution moved?* is the **population stability index**, much used in credit risk:

```python
import numpy as np

def psi(expected, actual, bins=10):
    edges = np.quantile(expected, np.linspace(0, 1, bins + 1))
    edges[0], edges[-1] = -np.inf, np.inf
    e = np.histogram(expected, edges)[0] / len(expected)
    a = np.histogram(actual, edges)[0] / len(actual)
    e, a = e.clip(1e-6), a.clip(1e-6)
    return float(np.sum((a - e) * np.log(a / e)))

# below 0.10  stable
# 0.10–0.25   worth a look
# above 0.25  a significant shift
```

### When to retrain

Three triggers, usually combined:

- **On a schedule.** Monthly, say. Simple and predictable, and it keeps the pipeline exercised so that it still works when needed
- **On drift.** A monitored metric crosses a threshold. Responsive to real change
- **On an event.** A new product, a new market, a regulatory change. Someone presses the button

A sensible default: **scheduled, plus alerts that let a person trigger an early run.**

### Triggered isn't the same as deployed

This is the callout on the step, and the most important sentence in the lesson:

> **An automatic pipeline without gates ships bad models automatically.**

Walk through what that means. Suppose the drift alert fires **because an upstream bug is writing zero for income.** A naive system would respond to the drift by retraining, on the broken data, and deploying the result, **at 3 am, with nobody awake.** The automation would have converted a data bug into a lending incident.

With the pipeline from this lesson, the same night goes:

```
02:10  alert: monthly_income PSI 0.61. retrain triggered
02:13  validate:  BadData  (monthly_income 38% null)
02:13  stopped. production v17 unchanged.
02:13  paged risk-ml on-call
```

**Every retrain, however it was triggered, goes through the same validation, the same gate and the same staged release.** There is no fast path.

### A loop that bites

One more trap, specific to systems that train on their own decisions. **The lender only learns whether a loan defaults if it approved the loan.**

```
model refuses students
        │
        ▼
no student loans are issued
        │
        ▼
no data about students repaying
        │
        ▼
retrain: nothing contradicts "students are risky"
        │
        └──────▶ model refuses students, more firmly
```

Each automated retrain can deepen it. The standard countermeasures are **a small, deliberately approved sample from below the cut-off, within a risk budget**, so that the model keeps receiving evidence, and monitoring approval rates by segment over time.

### Orchestrating it

The six stages are a DAG, and any workflow orchestrator you know will run it: Airflow, Dagster, Prefect, Kubeflow. **The choice of tool matters much less than the properties**: each stage can be re-run alone, a failure stops everything downstream and every run is recorded.

```python
@flow
def retrain(reason: str):
    data      = extract()
    validate(data)                 # raises → stop
    snapshot  = freeze(data)
    candidate = train(snapshot)
    report    = evaluate(candidate, production())
    gate(report)                   # raises → stop
    version   = register(candidate, snapshot, report, reason)
    start_shadow(version)          # people approve the rest
```

Read it aloud and it is the whole lesson. **It ends at shadow.** Promotion to real decisions stays a human action.

### Don't build all of it on day one

A closing note on scope, since an interviewer may ask what you'd do with two engineers:

```
week 1     training as a script in git, runs tracked
month 1    data validation + evaluation against production
month 2    a registry, and a rollback command
month 4    shadow and canary
later      scheduled retraining, drift triggers
```

**Automate retraining last.** It is the most impressive part and the least valuable until everything that makes it safe exists.

### The whole answer, in one minute

> "I'd make training a versioned pipeline: validate the data against a reference profile, snapshot it, train, evaluate against the production model overall and by slice with predefined gates and register the result with its data, code and threshold. Release through shadow, a canary and a ramp, with rollback as a registry promotion. In production I monitor inputs and score distributions, which don't need labels, and outcomes as they mature. Retraining is scheduled or triggered by drift, and always passes the same gates."

### Reading the diagram

The complete loop, with the last box, **monitoring**, and an arrow running all the way back to the **warehouse.** Trace the income-field incident around it once more. **At how many different boxes could it have been caught, and which is the earliest?** Then cover the validation box with your thumb and narrate the same night without it.

### What an interviewer will push on

*"Would you retrain and deploy automatically when drift is detected?"* I'd retrain automatically and not deploy automatically, at least for a high-stakes model. Drift can be caused by a data bug, so the run must pass data validation and evaluation gates, and then shadow and a canary with human approval for promotion. I'd also watch for feedback loops where the model only sees outcomes for its own approvals.

> **New words**
> - **Population stability index (PSI):** a measure of how much a variable's distribution has shifted from a reference.
> - **Orchestrator:** a system that runs the stages of a workflow in order, with retries and history.

### Check yourself

**1. A model's input distributions are stable and its approval rate jumped 12 points overnight with no new model deployed. Name two things to check.**
The decision threshold or other serving config, and whether a feature is being computed or defaulted differently at serving time, for example after an upstream or service release.

**2. Why keep a scheduled retrain even if drift detection is in place?**
It exercises the pipeline regularly, so that it is known to work when it is urgently needed, and it picks up slow change that stays under alert thresholds.

**3. A fraud model retrains monthly on transactions it allowed. What risk does this create?**
A feedback loop: it never observes outcomes for transactions it blocked, so it can't learn that some blocks were wrong. It needs some reviewed or sampled evidence from blocked traffic.
