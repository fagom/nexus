## 1
### A job that sounds easy

A company that sells accounting software receives 2,000 support tickets a day. Each one has to go to the right team: **billing**, **bugs** or **account.** Today a person reads each ticket and drags it into a queue, and you have been asked to automate it.

Here are three real-looking tickets:

```
1. "I was charged twice for November"           → billing
2. "Export button does nothing on Safari"       → bugs
3. "Please change the email on our login"       → account
```

You can see the program already. It is a few `if` statements.

```python
def route(text):
    t = text.lower()
    if "charged" in t or "invoice" in t:
        return "billing"
    if "button" in t or "error" in t:
        return "bugs"
    if "email" in t or "password" in t:
        return "account"
    return "unknown"
```

This is called a **rule-based system**: a person worked out the logic and wrote it down. You ship it on a Friday and it is right most of the time.

### Then real customers write in

Monday's tickets:

```
4. "I get an error when I try to pay my invoice"
5. "No charge showed up but the trial ended"
6. "your emails about the invoice go to my old manager"
7. "paisa kat gaya lekin plan upgrade nahi hua"
```

Go through them with the code.

- **Ticket 4** contains *invoice* and *error.* The first rule wins, so it goes to billing. It is actually a bug
- **Ticket 5** contains *charge* and is about a trial
- **Ticket 6** contains *email* and *invoice.* It is an account problem, sent to billing
- **Ticket 7** says, in Hinglish, that money was debited and the upgrade didn't happen. **No rule matches anything**

So you add rules. *If "error" and "invoice", then bugs.* That fixes ticket 4 and breaks *"there is an error in the amount on my invoice"*, which really was billing. So you add a rule for that.

### What goes wrong is structural

After six months there are 400 rules, and the system is right **71% of the time.** It is worth seeing why more effort won't help, because this is the whole motivation for machine learning.

1. **Rules interact.** With 400 rules there are about 80,000 pairs that might fire on the same ticket. No person holds that in their head
2. **The order matters.** Moving rule 212 above rule 87 changes the behaviour of tickets you have never looked at
3. **Language is open-ended.** There is no finite list of ways to say *you took my money*
4. **The world moves.** A new product called "Payroll" launches and every rule that mentions *pay* is now wrong

So the curve flattens:

```
accuracy
  75% │                  ╭───────────────  71%
      │             ╭────╯
  60% │        ╭────╯
      │    ╭───╯
  40% │ ╭──╯
      └─┴────┴────┴────┴────┴────▶ rules written
        25   100  200  300  400
```

The first hundred rules bought a lot. The last hundred bought almost nothing, because **each new rule fixes about as much as it breaks.**

### What is 71%, in people?

Always translate an accuracy into its consequence:

```
2,000 tickets a day × 29% wrong   = 580 misrouted
580 × 4 minutes to re-route       = ~39 hours a day
```

**Five full-time people, spent undoing the automation.** And every misrouted customer waited longer for help.

### The shape of the problem

Notice what kind of task this is, because recognising it is a skill in itself:

- A person can do it easily
- That person **cannot fully explain how they do it**
- There are endless variations
- Some mistakes are tolerable
- **There are thousands of examples of it being done correctly**

Spam detection has this shape. So do recognising a face, reading a handwritten PIN code and guessing how long a delivery will take. **When a task has this shape, you stop writing the rules and start learning them.** That is the next step.

### Reading the diagram

Three boxes in a line: a **ticket** goes into a **rules engine** and out comes **71% right.** Every bit of intelligence in that picture was typed by a person into the middle box. In the next step the middle box survives, and **who fills it in changes.**

### What an interviewer will push on

*"Why use ML here? Couldn't you write rules?"* You could, and I would start there. I'd move to ML when the rules stop improving: the inputs are open-ended language, rules interact so fixes cause regressions and we already have a large set of tickets humans have routed, which is exactly the training data a classifier needs.

> **New words**
> - **Rule-based system:** software whose decisions come from conditions that a person wrote by hand.
> - **Accuracy:** the share of predictions that are correct.
> - **Regression (in software):** something that used to work and stopped working after a change.

### Check yourself

**1. A rule-based router handles 5,000 tickets a day at 80% accuracy. How many are misrouted?**
1,000 a day.

**2. Why does adding a rule to fix one ticket often not improve overall accuracy?**
The new condition also matches other tickets that were previously routed correctly, so it breaks some while fixing others.

## 2
### You are sitting on the answer

For three years, support staff have been dragging tickets into queues. That means the database contains this:

```
text                                        team
─────────────────────────────────────────   ────────
"I was charged twice for November"          billing
"Export button does nothing on Safari"      bugs
"I get an error when I try to pay"          bugs
"paisa kat gaya lekin upgrade nahi hua"     billing
... 79,996 more rows
```

**80,000 tickets, each with the correct answer next to it.** Every one is a worked example, produced by someone who knew.

Machine learning is the following move: **instead of writing the function that maps text to team, let a program find a function that gets these 80,000 right.**

### The vocabulary, attached to this table

Four words, and you now have something to hang each on:

- One row is an **example**
- The input columns are the **features**: here, the text
- The answer column is the **label**: here, the team
- The function that comes out at the end is the **model**

### How can a program "find a function"?

This is the part that sounds like magic, so here is a version small enough to do by hand.

Give every word three numbers: how much it argues for billing, for bugs and for account. Start them all at zero.

```
word        billing   bugs   account
charged        0        0       0
button         0        0       0
password       0        0       0
```

To classify a ticket, **add up the rows for the words in it and pick the biggest column.** To learn, go through the examples one at a time:

1. Make a prediction with the current numbers
2. If it is right, do nothing
3. **If it is wrong, nudge**: add 1 to the correct team's score for each word in the ticket, and subtract 1 from the team you wrongly picked

In code, the whole learning algorithm is this:

```python
from collections import defaultdict

w = defaultdict(lambda: defaultdict(int))
TEAMS = ["billing", "bugs", "account"]

def predict(text):
    score = {t: sum(w[t][x] for x in text.split())
             for t in TEAMS}
    return max(score, key=score.get)

for epoch in range(10):
    for text, correct in examples:
        guess = predict(text)
        if guess != correct:
            for x in text.split():
                w[correct][x] += 1
                w[guess][x] -= 1
```

That is a real algorithm, called a **perceptron**, and it works surprisingly well on this task. After a few passes over the data, the table looks like:

```
word        billing   bugs   account
charged       +41      -12     -29
button        -18      +37     -19
password      -25       -9     +34
kat           +22       -7     -15
the             0       +1      -1
```

Read it. **Nobody told it that *kat* is about money.** It saw the word in tickets that humans had sent to billing. And nobody told it that *the* is useless: its numbers got pushed up and down and ended near zero.

### What actually got made

The numbers in that table are called **weights** or **parameters.** **The model is those numbers**, plus the small bit of code that uses them.

This is the central mental shift:

```
traditional programming
  rules  + input    ──▶  answers

machine learning
  inputs + answers  ──▶  rules (as weights)     ◀── training
  rules  + new input ──▶ answer                 ◀── using it
```

A modern model has millions or billions of weights and a cleverer way of combining them. **The idea is the same one you just read in fifteen lines.**

### What you get

The trained classifier is right **92% of the time**, against 71% for the rules. In the units from step 1:

| | Rules | Model |
|---|---:|---:|
| Accuracy | 71% | **92%** |
| Misrouted a day | 580 | **160** |
| Hours spent re-routing | 39 | **11** |
| How it improves | Someone writes rule 401 | **Retrain on more tickets** |

The last row may matter most. **When the Payroll product launches, nobody edits anything.** Staff route the new tickets by hand for a few weeks, and the model is trained again with those included.

### A score as well as an answer

One more thing the model gives you that the rules never did: **how sure it is.** The raw scores can be turned into probabilities.

```
"charged twice for november"   → billing  0.97
"hi, quick question"           → account  0.38
```

The first can be routed automatically. **The second can go to a human**, because the model is saying that it doesn't know. That one number will shape a lot of product design later.

### What it cost

It was not free, and an honest account includes the price:

- **It needs examples**, thousands of them, correctly labelled. If staff routed carelessly, the model learns to be careless
- **It can't fully explain itself.** You can inspect weights in a small model. In a large one, *why did this go to bugs?* has no crisp answer
- **It is wrong in new ways.** A rule fails predictably. A model can be confidently wrong on something that looks obvious
- **It goes stale** as the world changes, so someone must watch it

### Reading the diagram

Follow the two flows. Across the top, **past tickets** go into **training**, which produces the **classifier**: that is the arrow labelled *weights.* Then a **new ticket** goes into the finished classifier and out comes **billing (0.94)**, a team and a confidence. **The first flow happens occasionally and the second happens 2,000 times a day**, which is the subject of the next step.

### What an interviewer will push on

*"What is a model, concretely?"* A function with adjustable numbers called weights. Training chooses the weights so that the function's outputs match the labels on a set of examples. After training, those weights are a file, and inference is loading the file and computing the function on a new input.

> **New words**
> - **Feature:** an input value the model uses to make its prediction.
> - **Label:** the correct answer attached to a training example.
> - **Weights (parameters):** the numbers inside a model that training adjusts.
> - **Classifier:** a model that assigns an input to one of a fixed set of categories.

### Check yourself

**1. You want to predict whether a food order will be cancelled. Name one possible feature and the label.**
For example: the feature could be the estimated delivery time, and the label is whether the order was in fact cancelled.

**2. In the perceptron above, a ticket containing "refund" was labelled billing and predicted bugs. What changes?**
The billing weight for "refund" goes up by 1 and the bugs weight for "refund" goes down by 1, and likewise for the ticket's other words.

## 3
### Two completely different computers

You trained the model on your laptop in a notebook. It is 92% accurate. Your manager says: *"Great, ship it."*

And now a set of questions appears that have nothing to do with accuracy. Where does it run? What happens at 3 am? How does next month's model get there? **A machine learning system is really two systems**, and most of ML system design is about the pair.

### System one: training

This is where weights are made. Its character:

- It reads **all** the data, often many times over
- It takes **minutes to weeks**
- It wants big machines, often GPUs
- **Nobody is waiting on it.** If it takes four hours in place of three, fine
- If it crashes, you run it again
- **Its output is a file**, called the model artifact

```
80,000 tickets  ──▶  trainer  ──▶  router-v7.bin
                     40 minutes      120 MB
                     once a week
```

### System two: inference

This is where the file is used. Also called **serving.** Its character is nearly the opposite:

- It handles **one ticket at a time**, as they arrive
- It must answer in **milliseconds**
- **A customer may be waiting**
- If it crashes, the product is broken now
- It never changes the weights. **It only reads them**

```python
model = load("router-v7.bin")        # once, at startup

@app.post("/route")
def route(ticket: Ticket):
    team, confidence = model.predict(ticket.text)
    return {"team": team, "confidence": confidence}
```

### Side by side

| | **Training** | **Inference** |
|---|---|---|
| Question it answers | What should the weights be? | What is the answer for *this* input? |
| When | Offline, on a schedule | Online, per request |
| Time scale | Hours | **Milliseconds** |
| Optimised for | Throughput | **Latency and availability** |
| Data touched | Millions of rows | One row |
| Failure means | A late model | **An outage** |
| Cost pattern | Spikes | **Continuous, grows with traffic** |

The analogy that sticks: **training is writing a textbook and inference is answering a question from it.** You write it once, slowly. You consult it thousands of times a day, fast.

### The piece between them

How does `router-v7.bin` get from the first system to the second? Emailing it to a colleague works until the day someone asks *which model sent all of yesterday's tickets to account?*

So there is a **model registry**: a store of every trained artifact, with a record of how it was made.

```
version   trained      data        accuracy   status
v5        2026-11-28   72k rows    90.8%      retired
v6        2026-12-05   76k rows    91.6%      previous
v7        2026-12-12   80k rows    92.1%      LIVE
v8        2026-12-19   83k rows    88.4%      rejected
```

Look at what that table buys you. **v8 came out worse, perhaps because of a bad data export, and it was never deployed.** And if v7 misbehaves in production, rolling back is pointing the server at v6.

### The loop

There is one more arrow, and it is the one that makes these systems live. **The serving system produces the next training set.**

The model routes a ticket to bugs. An agent looks at it and moves it to billing. **That correction is a new labelled example, and a particularly valuable one, since it is a case the model got wrong.**

```
      ┌───────────────── new labels ◀─────────────┐
      ▼                                           │
   dataset ──▶ trainer ──▶ registry ──▶ serving ──▶ logs
      training side                    │  serving side
                                       ▼
                                   predictions
```

So a minimum requirement for the serving system is that **it logs its inputs, its predictions, the model version and, when it arrives, the real outcome.** Teams that forget to log discover six months later that they have nothing to retrain on.

### Where the classic bug lives

Two systems that must agree give you a new category of bug. Suppose that in training you lowercased the text:

```python
# training notebook
X = df["text"].str.lower()

# serving code, written by someone else, later
pred = model.predict(ticket.text)     # not lowercased
```

Nothing crashes. No error is logged. *"CHARGED TWICE"* is now a word the model has never seen, **and accuracy in production is 79% while every offline test says 92%.**

This is called **training-serving skew**, and it is among the most common serious bugs in production ML. The defence is to make both sides run **the same code** for turning raw input into features. You will meet it again in the feature stores lesson.

### A third possibility: batch inference

Not every prediction needs to be made while someone waits. *"Which customers are likely to cancel next month?"* can be computed for all 40,000 customers at 2 am and stored in a table.

A useful question in any design: **does the prediction depend on something that only exists at request time?** A ticket's text does, so route online. A customer's churn risk doesn't, so score in batch, which is simpler and much cheaper.

### Reading the diagram

Divide it into its two halves. On the training side, a **dataset** feeds a **trainer**, which puts an artifact into the **model registry.** On the serving side, the registry deploys to an **inference API**, which writes **request logs.** Then find the arrow labelled **new labels**, running from the logs back to the dataset. **Cover that arrow with your finger and ask what happens to the system over two years.**

### What an interviewer will push on

*"You have a trained model. What else is needed to put it in production?"* A serving path with a latency target, a registry so deployments are versioned and reversible, shared feature code to avoid training-serving skew, logging of predictions and outcomes and a retraining loop fed by those logs.

> **New words**
> - **Inference (serving):** using a trained model to make predictions on new inputs.
> - **Model registry:** a versioned store of trained models and the metadata about how each was produced.
> - **Training-serving skew:** a difference between how data is processed in training and in production, which degrades the model's live performance.

### Check yourself

**1. Which would you run as batch inference and which online: fraud scoring at checkout, and weekly product recommendations for an email newsletter?**
Fraud scoring online, because it depends on the transaction happening now. The newsletter in batch, because it can be computed ahead of time.

**2. A model is 93% accurate offline and 80% in production on the same week's data. What is a likely cause?**
Training-serving skew: the features are being computed differently in the serving code from how they were computed in training.

## 4
### Where do the answers come from?

Everything so far depended on a lucky fact: **support staff had already labelled 80,000 tickets.** Often nobody has.

It turns out that the most useful way to divide up machine learning is by that question: **where does the signal that says "this is right" come from?** There are four answers.

### 1. Supervised: a person says

Every example comes with its correct answer. This is what you have seen so far.

```
input                     label (from a person or a record)
────────────────────      ─────────────────────────────────
ticket text               billing
photo of a cheque         ₹12,500
loan application          repaid / defaulted
```

Note the third. **The label doesn't have to be typed by an annotator.** Whether a loan was repaid is recorded by the world, two years later. Product logs are full of free labels like this: clicked or not, returned or not.

**Good at**: classification and prediction with a clear target.
**The cost**: labels. If a radiologist takes five minutes per scan, 100,000 labelled scans is about **8,000 hours of a radiologist.**

### 2. Unsupervised: nobody says

There are no answers at all. You ask the program to **find structure.**

Give it the purchase histories of 200,000 grocery customers and ask for five groups of similar customers. It might return:

```
cluster 1   buys nappies, late at night, small baskets
cluster 2   buys in bulk on the 1st of the month
cluster 3   mostly snacks and soft drinks, weekends
...
```

Nobody defined those groups. The algorithm put similar rows together, **and a human then looks at each and decides what it means.** The other classic use is finding what is unusual: a server whose traffic looks like no other server's.

**Good at**: exploring data, segmentation, anomaly detection.
**The cost**: there is no answer key, so it is hard to say whether the result is *right.* Five clusters or seven?

### 3. Self-supervised: the data says

This one is clever, and it is how large language models exist at all.

Take any sentence from anywhere:

> The train to Chennai was delayed by two hours

**Hide the last word.** You now have a question and its answer, and nobody had to label anything.

```
input                                    label
─────────────────────────────────────    ──────
The                                      train
The train                                to
The train to                             Chennai
The train to Chennai was delayed by two  hours
```

One sentence produced several training examples for free. **The internet contains trillions of words, so it contains trillions of labelled examples of "what comes next".**

And consider what a model must learn to get good at that game. To fill in *Chennai* it helps to know geography. To fill in *hours* it helps to know how delays are measured. **Grammar, facts and a good deal of reasoning get learned as a side effect of predicting the next word.**

It works for other data too: hide a patch of a photo and predict it, or hide a second of audio.

**Good at**: learning general knowledge from enormous raw datasets.
**The cost**: enormous compute, and what comes out knows a lot but has not been told what you want from it.

### 4. Reinforcement: the outcome says

Sometimes nobody knows the right action, **but you can tell afterwards how well it went.**

A program learning chess is not told the correct move in each position. It plays a whole game and receives one signal at the end: won or lost. Over millions of games, **it shifts toward the choices that tended to precede winning.**

```
   ┌──────────── action ────────────▶┐
 agent                          environment
   └◀─── new situation + reward ─────┘
```

For chat models, a version of this called **RLHF** uses human preferences as the reward: people are shown two replies, pick the better one and the model is pushed toward producing replies like the winner.

**Good at**: sequences of decisions, and behaviour that is easier to judge than to demonstrate.
**The cost**: it is unstable, needs huge numbers of attempts **and will exploit a badly designed reward.** Reward a support bot for closing tickets quickly and it learns to close tickets without solving them.

### Side by side

| | Where the signal comes from | Example | Main difficulty |
|---|---|---|---|
| **Supervised** | A label per example | Ticket routing | Getting labels |
| **Unsupervised** | Nowhere | Customer segments | Knowing if it's right |
| **Self-supervised** | Part of the data itself | **LLM pretraining** | Compute |
| **Reinforcement** | A reward after acting | Games, RLHF | Designing the reward |

### They are stacked in practice

These are not rival camps. **A chat assistant uses three of them, in order:**

1. **Self-supervised** on trillions of words, to learn language and facts
2. **Supervised** on some tens of thousands of good example conversations, to learn to answer like an assistant
3. **Reinforcement** from preferences, to learn which of two decent answers people like better

Being able to say that sequence is worth a lot in an interview, and the module on training large models expands each stage.

### How to choose

In a design discussion, three questions settle it most of the time:

1. **Do we have examples with the right answer, or can we get them?** → supervised
2. **Is the right answer only visible after a sequence of actions?** → consider reinforcement, cautiously
3. **Do we have neither labels nor a reward?** → unsupervised, **or take a model that somebody already pretrained and adapt it**

That last option is increasingly the practical default for text and images. **You rarely start from random weights any more.**

### Reading the diagram

Four boxes with no arrows between them: **supervised, unsupervised, self-supervised, reinforcement.** Place each of these in a box before reading on: predicting house prices from past sales, grouping news articles by topic, training a model to complete code and teaching a robot to walk. *(In order: supervised, unsupervised, self-supervised, reinforcement.)*

### What an interviewer will push on

*"We want to do X but we have no labelled data. What are the options?"* First look for labels that the product already records, such as clicks or outcomes. Otherwise try a pretrained model with few or no examples, or label a small set and use the model to prioritise what to label next. I'd budget the labelling explicitly, since it is often the largest cost.

> **New words**
> - **Supervised learning:** learning from examples that include the correct answer.
> - **Unsupervised learning:** finding structure in data that has no answers attached.
> - **Self-supervised learning:** creating the answers from the data itself, such as by hiding a word and predicting it.
> - **Reinforcement learning:** learning to choose actions from a reward received for their outcomes.
> - **RLHF:** reinforcement learning from human feedback.

### Check yourself

**1. A bank wants to flag transactions that look unlike a customer's usual behaviour and has no confirmed fraud cases yet. Which kind of learning fits?**
Unsupervised, specifically anomaly detection.

**2. Why can LLMs be trained on trillions of words when nobody could label that much text?**
Predicting the next word is self-supervised. The correct answer is already present in the text.

## 5
### The most senior thing you can say

A product manager arrives: *"We should use AI to calculate GST on invoices."*

You could do it. Collect a million invoices with the tax on them, train a model, get 98.5% accuracy. **And then one invoice in sixty-seven would have the wrong tax on it, in a system whose output goes to the government.**

GST is defined by law. The rule is known. It is twenty lines of code, it is right 100% of the time and when an auditor asks why, you can show them. **This is not an ML problem.**

Knowing that is at least as valuable as knowing how to train anything.

### When to write the rule

Use ordinary code when any of these holds:

| Situation | Example | Why not ML |
|---|---|---|
| **The rule is known exactly** | Tax, discounts, unit conversion | Code is exact and free |
| **One error is unacceptable** | Who may read a medical record | A 99.9% access check is a data breach |
| **You must explain each decision** | Some credit decisions | "The weights said so" isn't an explanation |
| **There is very little data** | A new product with 40 customers | Nothing to learn from |
| **It happens rarely** | A yearly report | Cheaper for a person to do it |

### When ML earns its place

The reverse list, and you want **all** of these to be true:

1. **There is a real pattern** in the data
2. **It is too fuzzy to write down**
3. **There is enough data** that reflects it
4. **Some errors are survivable**, or a human can catch them
5. **It happens often enough** to repay the cost of building and running the system

Ticket routing passes all five. Predicting tomorrow's lottery numbers fails the first. GST fails the second.

### Always build the dumb thing first

Before any model, spend a day on a **baseline**: the simplest approach that could possibly work.

| Problem | A baseline |
|---|---|
| Ticket routing | Twenty keyword rules |
| Delivery time estimate | **The average for that restaurant at that hour** |
| Product recommendations | **Show the most popular items in the city** |
| Will this customer cancel? | "Yes, if they haven't logged in for 30 days" |
| Demand forecast | Same as this day last week |

There are three reasons, and each is good:

- **It tells you what the model is worth.** *"92% accurate"* means nothing alone. If twenty rules get 89%, the model bought three points
- **It builds the plumbing.** Getting a dumb prediction into the product forces you to solve the data, the API and the logging
- **It is your fallback** on the day the model service is down

One baseline worth always computing is **"predict the most common answer every time."** If 70% of tickets are billing, a function that returns `"billing"` is 70% accurate. **Now look again at the 400-rule system that scored 71%.**

### Is the improvement worth it?

A model has a price that doesn't appear in the notebook. Put both sides in rupees for the ticket router:

```
WHAT IT SAVES
  re-routing: 39 h/day → 11 h/day      = 28 h/day
  28 h × ₹300 × 300 working days       = ~₹25 lakh a year

WHAT IT COSTS
  build: 1 engineer × 3 months         = ~₹9 lakh, once
  serving and retraining               = ~₹3 lakh a year
  someone watching it, 10% of a person = ~₹4 lakh a year
```

**Pays for itself in the first year. Build it.**

Now the same arithmetic for a company with 100 tickets a day: the saving is about ₹1.25 lakh a year against ₹7 lakh of running cost. **Same problem, same model, and the right answer is not to build it.**

### What is an error worth?

The other question to ask early, because errors are rarely symmetric.

- A film recommendation that misses: **nobody notices**
- A ticket in the wrong queue: **four minutes**
- A genuine payment blocked as fraud: **an angry customer at a checkout**
- A tumour missed on a scan: **a life**

The same 95% accuracy is excellent for the first and unthinkable for the last. **The cost of an error decides how good the model must be, and whether it may act alone at all.**

### The usual answer is all three

In real systems this is seldom rules *or* ML. The mature design combines them, and it is a very good default to draw:

```
ticket
  │
  ▼
hard rules        "from a VIP account"  ──▶ priority queue
  │  none matched
  ▼
model             confidence ≥ 0.6      ──▶ route it
  │  confidence < 0.6
  ▼
human review      a person decides      ──▶ route it
                                             │
                                  becomes a new label
```

Each layer does what it is best at. **Rules** take the cases where the business has decided the answer. **The model** takes the large, fuzzy middle. **A person** takes what the model is unsure about, and in doing so labels exactly the examples the model most needs.

And the threshold, 0.6 here, is a product dial. Raise it and fewer tickets are misrouted and more reach a human. **You can launch with it very high and lower it as trust grows.**

### The whole answer, in one minute

> "Machine learning fits a function to examples when the logic is too fuzzy to write as rules. Training is an offline job that produces weights, and inference is an online service that uses them, joined by a registry and a feedback loop from production logs. Most applied work is supervised, and LLMs add self-supervised pretraining and reinforcement from feedback. Before proposing a model I'd ask whether a rule would do, build a baseline, price the errors and usually ship it with hard rules in front and human review behind."

### Reading the diagram

Three boxes: **hard rules**, with the VIP example, then the **classifier**, then **human review** for anything below 0.6 confidence. Send three tickets through it: one from a VIP, one that says *"charged twice"* and one that says *"hello??".* **Say which box decides each.**

### What an interviewer will push on

*"Design an ML system to do X."* Before designing, I'd ask what the baseline is and what a wrong answer costs. If a heuristic gets most of the value, I'd ship that first. If ML is justified, the error cost tells me whether the model can act alone or needs a confidence threshold with human review.

> **New words**
> - **Baseline:** the simple reference approach that a model must beat to justify itself.
> - **Heuristic:** a practical rule of thumb that is often right, without any guarantee.
> - **Human in the loop:** a design in which a person reviews or decides some of the cases, typically the uncertain ones.

### Check yourself

**1. Should a model decide whether an employee is allowed to view payroll data?**
No. Access control has exact rules and a single error is unacceptable. Write the rule.

**2. A churn model is 91% accurate. In the data, 90% of customers don't churn. Is it good?**
Not on that evidence. Predicting "won't churn" for everyone is already 90% accurate, so the model has barely beaten the baseline.

**3. A model misroutes too many tickets where its confidence is between 0.6 and 0.7. What is the cheapest change to try?**
Raise the confidence threshold to 0.7 so those tickets go to human review.
