## 1
### You ask a question and get questions back

Pretraining has finished. Millions of dollars have been spent, and you have a model that has read a fair fraction of the internet. You sit down to try it, and type:

> How do I renew a TLS certificate?

It replies:

> How do I renew an SSL certificate on nginx? How do I check when my certificate expires? Is Let's Encrypt free? Posted by ravi_k, 14 March. 3 answers.

It is not broken. **It is doing precisely what it was trained to do.** It was trained to continue text the way text on the internet continues, and on the internet, that question very often appears in a list of similar questions on a forum page.

### It has the knowledge and not the job

The frustrating part is that it **knows the answer.** Phrase the prompt as the start of a document that would contain the answer, and out it comes:

```
prompt:     To renew a TLS certificate with certbot,
            run the following command:

completion:     sudo certbot renew
            Then reload nginx so that it picks up
            the new certificate...
```

So the missing thing is not knowledge. **It is behaviour.** Specifically, a base model doesn't know:

- That a question addressed to it **should be answered**
- That there is a **conversation**, with a user and an assistant taking turns
- **When to stop.** It will answer and then invent the user's next message, and reply to that
- **What format** suits the moment: a sentence, a list, a code block
- That some requests **should be declined**
- **To say "I don't know"**, since a confident page of text is the more likely continuation

### A useful comparison

Imagine someone who has read every book in a great library and has **never had a conversation with anyone.** You walk up and say *"What time does the library close?"* They respond: *"'What time does the library close?' she asked, pulling her coat tighter as the rain began..."*

Enormous knowledge, no idea what you want from them. **Post-training is the process of teaching this person to be a good colleague.**

### You can get surprisingly far with a prompt

Before there was a standard answer, people coaxed base models with examples, and the trick is worth seeing because it explains what comes next. Write a document in which the likely continuation is a good answer:

```
The following is a conversation with a helpful engineer.

User: How do I list files in a directory?
Engineer: Use `ls`. Add -la for hidden files and sizes.

User: How do I see which process is using port 8080?
Engineer: Run `lsof -i :8080`.

User: How do I renew a TLS certificate?
Engineer:
```

Now the most probable next text **is** a concise technical answer. This is **few-shot prompting**, and it works.

It is also fragile and wasteful. Every request pays for the examples, a slightly different prompt changes the persona and nothing reliably stops the model from writing the next *User:* line itself. **The natural thought is: if examples in the prompt produce the behaviour, train the examples into the weights.** That is step 2.

### The stages ahead

Post-training is usually three or four stages, each fixing what the previous one leaves broken. Here is the map for the rest of the lesson:

```
base model              continues documents
    │
    │  SFT              show it good answers
    ▼
an assistant            answers, in the right shape
    │
    │  preference       show it which of two answers
    ▼  tuning           is better
a good assistant        helpful, measured, declines well
    │
    │  RL with          let it try problems that
    ▼  checkable tasks  can be marked automatically
a reasoning model       works through hard problems
```

The scale is very different from pretraining, and it is worth having the contrast:

| | Pretraining | Post-training |
|---|---|---|
| Data | **Trillions** of tokens of anything | **Thousands to millions** of curated examples |
| Teaches | Knowledge and language | **Behaviour** |
| Labels | None needed | People, judges or automatic checks |
| Compute | The vast majority | Traditionally a small share, growing with RL |

A rough summary that is right often enough to be useful: **pretraining decides what the model can do, and post-training decides what it does by default.**

### Reading the diagram

A **user** sends a question to the **base model**, and what comes back is **"How do I renew… How do I…".** Then read the metrics: **helpful 20, harmful 12 and data 0.** These are illustrative scores out of 100, and they are what the next four steps will move. Predict which stage will make the biggest jump in *helpful*, and which will make the biggest drop in *harmful.*

### What an interviewer will push on

*"Why can't we ship a pretrained model as a chatbot?"* It is trained only to continue text, so it may extend the question, invent further turns or produce unsafe content, and it has no notion of roles or of when to stop. Post-training teaches the assistant format with supervised fine-tuning and then shapes quality and safety with preference optimisation.

> **New words**
> - **Post-training:** the stages after pretraining that shape a model's behaviour.
> - **Base model:** a pretrained model that has had no post-training.
> - **Few-shot prompting:** including worked examples in the prompt so the model continues the pattern.

### Check yourself

**1. A base model answers your question and then writes a fake follow-up question from you. Why?**
It is continuing a document, and in conversation transcripts an answer is often followed by another question. It hasn't been taught to end its turn.

**2. What is the main thing post-training adds: knowledge or behaviour?**
Behaviour. Most of the knowledge is already there from pretraining.

## 2
### Show it what good looks like

How do you train a new hire on the support desk? One effective way is to hand them a folder of excellent past replies. *Here is what came in, and here is what a great response looked like. Read two hundred of these.*

The first stage of post-training is exactly that, and it is called **supervised fine-tuning**, or **SFT.**

### The data

A dataset of **demonstrations**: a prompt, and the response you wish the model would give. Written or carefully edited by people who are good at it.

```json
{
  "messages": [
    {"role": "system",
     "content": "You are a helpful assistant."},
    {"role": "user",
     "content": "How do I renew a TLS certificate?"},
    {"role": "assistant",
     "content": "With Let's Encrypt, run `sudo certbot renew`, then reload your web server..."}
  ]
}
```

Notice the three **roles.** `system` carries instructions from whoever built the product, `user` is the person and `assistant` is the model. **This structure is something the model has to be taught.**

### What the model actually sees

A model only reads tokens, so the conversation is flattened into one string, **with special tokens marking who is speaking.** This is called a **chat template**:

```
<|system|>
You are a helpful assistant.<|end|>
<|user|>
How do I renew a TLS certificate?<|end|>
<|assistant|>
With Let's Encrypt, run `sudo certbot renew`...<|end|>
```

Look at the last `<|end|>`. **It answers one of the problems from step 1.** After seeing tens of thousands of responses that finish with that token, the model learns to produce it when it is done, and the serving system stops generating when it appears. **That is how a model learns to stop talking.**

### The training is almost unchanged

Here is the pleasing part. **SFT is next-token prediction, again.** Same loss, same loop, same code as pretraining. There is one modification: **the loss is computed only on the assistant's tokens.**

```
token      <user>  How  do  I  renew  ...  <asst>  With  Let's  ...  <end>
in loss?     no    no   no  no  no    no    no     YES   YES    YES   YES
```

We want the model to learn **how to answer.** We don't want it to learn how to write users' questions. In code, that is a mask:

```python
labels = input_ids.clone()
labels[~is_assistant_token] = -100   # ignored by the loss
loss = F.cross_entropy(
    logits.view(-1, vocab), labels.view(-1),
    ignore_index=-100)
```

### How much data? Less than you think

This is the result that surprises people. Pretraining took 15 trillion tokens. **SFT typically uses tens of thousands to a million examples.** A research paper called *LIMA* got a remarkably capable assistant from **just 1,000 very carefully chosen ones.**

The explanation is the framing from the previous step. **The knowledge is already in the model. SFT only has to teach it which of the many things it can do is the thing that is wanted.** You aren't teaching a new hire what TLS is. You're teaching them how this desk answers emails.

### Quality over quantity, concretely

And because the model imitates closely, **it imitates the flaws.** Every habit of your dataset becomes a habit of the model:

| If the demonstrations... | The model learns to... |
|---|---|
| Open with *"Great question!"* | Open every reply with *Great question!* |
| Are all 600 words long | **Give 600 words when asked what 2 + 2 is** |
| Never say *"I don't know"* | **Invent an answer whenever it doesn't know** |
| Contain code that was never run | Write code that looks right and doesn't run |
| Refuse anything mentioning *kill* | Refuse to explain how to kill a Linux process |

Read the third row again, because it is subtle. If you write a demonstration with a correct answer to a question **the base model doesn't know**, you have taught it that the right behaviour, when it doesn't know something, is to produce a confident specific answer. **SFT on facts a model lacks can increase hallucination.**

So curating this dataset is real work: diversity of topics and lengths, examples of uncertainty, examples of asking a clarifying question and examples of declining harmful things **alongside examples of helping with things that only sound harmful.**

### Where the examples come from

In practice, a mix:

- **Experts writing them.** The best and the slowest, at perhaps ₹500 to ₹5,000 an example for specialised work
- **Real usage, cleaned up.** Good logged conversations, with consent and personal data removed
- **Generated by a stronger model, then filtered.** Cheap and very common. Check the provider's terms, since many forbid training competing models on their outputs
- **Converted from existing datasets.** A table of support tickets and resolutions becomes demonstrations with a template

### The ceiling

After SFT, the change is dramatic. Look at the metrics: **helpful goes from 20 to 70.** It answers, in the right format, and it stops.

But imitation has a limit, and it points to the next stage. **SFT can only teach the model to copy the answers you can write.** And it treats every demonstration as *the* answer. It has no way to hear that this reply was good and that one was slightly better, or, more importantly, **that this particular reply is one it must never give.** For that, it needs to see comparisons.

### Reading the diagram

**Demonstrations, prompt → ideal answer**, feed into the **base model** along the edge labelled **fine-tune**, and out comes the **SFT model.** Then read the change line, **+ 50k expert demonstrations**, and the metrics: **helpful 20 → 70, harmful 12 → 8.** Say why the first number moved so much and the second so little.

### What an interviewer will push on

*"How does supervised fine-tuning differ from pretraining?"* Same next-token objective, very different data: tens of thousands of curated conversations in a chat template, with loss computed only on assistant tokens. It teaches format and behaviour and adds little knowledge. Data quality dominates, since the model copies the dataset's habits, including overconfidence.

> **New words**
> - **SFT:** supervised fine-tuning, training on examples of prompts with ideal responses.
> - **Demonstration:** one such example.
> - **Chat template:** the format, with special tokens, that turns a conversation with roles into a single token sequence.
> - **Loss masking:** excluding some tokens from the loss so the model isn't trained to predict them.

### Check yourself

**1. After SFT on your company's support replies, the model signs every message "Regards, Priya". Why?**
The demonstrations were signed that way, and SFT copies the habits of its data. Clean the signatures out of the dataset.

**2. Why is the loss masked on user tokens?**
The goal is to learn to produce assistant responses. Training on user tokens would spend capacity on learning to write users' messages.

## 3
### It's easier to judge than to write

Try this. **Write me the best possible four-line poem about the Mumbai monsoon.** It might take you half an hour, and you won't be sure it's the best.

Now try this instead. Here are two poems about the Mumbai monsoon. **Which is better?** You'll know in ten seconds.

That asymmetry is the foundation of the second stage. SFT needed people to *produce* ideal answers. **Preference tuning only needs them to *compare* answers, which is far cheaper, and which captures things that are hard to write down.**

### Collecting preferences

Take the SFT model. Give it a prompt and have it answer twice, with some randomness so that the answers differ. **Show both to a person and ask which is better.**

```
prompt: My landlord in Pune hasn't returned my deposit
        in three months. What can I do?

answer A                        answer B
─────────────────────────       ─────────────────────────
You should consult a lawyer.    Start by writing to them,
I cannot provide legal          citing the clause in your
advice.                         agreement and giving 15
                                days. If that fails, send
                                a legal notice. Keep your
                                receipts. For this amount,
                                the consumer route or a
                                civil suit may be options.

                  rater picks: B
```

That is one **preference pair**: a prompt, a chosen answer and a rejected one. Collect a few hundred thousand.

Notice what this example teaches that no demonstration says directly: **that a useless refusal is worse than careful, practical help.**

The judging can also be done by a strong model working from a written set of principles. Anthropic's **Constitutional AI** is the well-known version: the principles are written down, and the model critiques and compares outputs against them.

Now you have the pairs. There are two main ways to train on them.

### Method 1: RLHF

**Reinforcement learning from human feedback** does it in two steps.

**First, train a reward model**: a model that takes a prompt and an answer and outputs a score. It is trained so that the chosen answer in each pair scores higher than the rejected one. **You have built an automatic approximation of your raters.**

**Second, optimise the LLM against it.** Let the LLM generate an answer, have the reward model score it and nudge the LLM towards answers that score well. Millions of times. The algorithm usually named here is **PPO.**

```
        ┌──────────────────────────────────┐
        │                                  │
   prompt ──▶  LLM  ──▶  answer  ──▶  reward model
                ▲                          │
                │                          │  score 7.2
                └──────── update ──────────┘
```

It is like training with a coach who grades every attempt.

### The leash

There is one essential extra term. **Left alone, the LLM will find strange text that the reward model loves**, and drift away from writing anything sensible. So a penalty is added for moving too far from the SFT model:

```
objective  =  reward(answer)  -  β × distance_from_SFT_model
```

The distance is measured as a **KL divergence**, a standard measure of how different two probability distributions are. **β sets the length of the leash.** You will hear *"a KL penalty"* in interviews, and this is what it is.

### Method 2: DPO

RLHF works and is fiddly: two models to train, a third to hold as the reference, generation inside the training loop and a notoriously touchy RL algorithm.

In 2023, **Direct Preference Optimization** showed that **you can skip the reward model and the RL entirely.** Take each pair and directly adjust the LLM so that the chosen answer becomes more likely and the rejected one less likely, measured against the frozen SFT model.

```python
def dpo_loss(model, ref, prompt, good, bad, beta=0.1):
    g = logp(model, prompt, good) - logp(ref, prompt, good)
    b = logp(model, prompt, bad)  - logp(ref, prompt, bad)
    return -F.logsigmoid(beta * (g - b))
```

Read it: `g` is how much more the model likes the good answer than it used to, and `b` is the same for the bad one. **The loss is low when `g` is well above `b`.** It is an ordinary supervised loss, and it trains like one.

### Choosing between them

| | **RLHF with PPO** | **DPO** |
|---|---|---|
| Reward model | Required | **None** |
| Generates during training | Yes | **No** |
| Stability | Touchy | **Stable** |
| Compute | High | **Much lower** |
| Learns from the model's own new mistakes | **Yes**, it samples as it goes | No, it sees a fixed set of pairs |
| Reach for it when | You have an infrastructure team and want the last points of quality | **You have preference data and want a good result this month** |

For most teams tuning an open model, **DPO is the right default.**

### You may already be collecting this data

A product point worth making in an interview. **Many AI features produce preference pairs as a by-product:**

- An agent drafts a reply, **and the support executive rewrites it before sending.** Their version is chosen, and the draft is rejected
- A user clicks **regenerate**, and keeps the second answer
- A code suggestion is **accepted, or deleted five seconds later**

Logging these properly from day one gives you a dataset that no competitor has. It needs care with consent and privacy, and it is one of the few real moats in applied AI.

### Reading the diagram

The **SFT model** produces **answer A** and **answer B.** Both go into the **reward model**, and an edge labelled **optimise** leads to the **tuned policy.** That picture is RLHF. **Now say what you would erase to make it DPO.** Then read the metrics: helpful 70 → 86, and **harmful 8 → 2**, and explain why comparisons are so much better than demonstrations at the second of those.

### What an interviewer will push on

*"Explain RLHF and how DPO differs."* RLHF trains a reward model on human preference pairs and then optimises the LLM with RL, typically PPO, to maximise that reward minus a KL penalty against the SFT model. DPO derives a loss that optimises the same kind of objective directly on the pairs, with no reward model or sampling loop. It's simpler and more stable, but it learns from a fixed offline dataset.

> **New words**
> - **Preference pair:** a prompt with two responses, one judged better than the other.
> - **Reward model:** a model trained to score responses the way raters would.
> - **RLHF:** reinforcement learning from human feedback.
> - **DPO:** direct preference optimisation, which trains on preference pairs without a reward model or RL.
> - **KL penalty:** a term that penalises the model for drifting far from a reference model.

### Check yourself

**1. Why collect comparisons and not simply more demonstrations?**
Judging is much cheaper and more reliable than writing an ideal answer, and a comparison also tells the model what to avoid.

**2. You remove the KL penalty and reward scores soar while outputs become strange. What happened?**
The model drifted to text that exploits the reward model's weaknesses. The penalty exists to keep it close to the SFT model, where the reward model is trustworthy.

## 4
### When the computer can do the marking

Preference tuning has a ceiling too, and it is the rater. Show a person two 80-line proofs, or two subtly different solutions to a concurrency bug, **and they may well prefer the one that looks cleaner and is wrong.**

But for a whole class of problems, **you don't need a person or a reward model to know whether an answer is good.**

- *Does this function pass its unit tests?* **Run them**
- *Is the answer to this integral correct?* **Check it**
- *Does this SQL return the right rows?* **Execute it**
- *Is this proof valid?* **Give it to a proof checker**

These are called **verifiable** tasks, and they make possible a third stage of training which produced the models that are described as **reasoning** models.

### The loop

It is very simple to describe:

1. Give the model a problem. *"Write a function that returns the second largest number in a list"*
2. **Let it try.** Let it write as much working as it wants, and then an answer
3. **Run the check.** Execute the tests
4. **Reward 1 if they pass, 0 if not**
5. Update the model to make the successful attempts more likely
6. Repeat, over hundreds of thousands of problems, with many attempts at each

In pseudocode:

```python
for problem in problems:
    attempts = [model.generate(problem) for _ in range(16)]
    rewards  = [run_tests(a, problem.tests) for a in attempts]

    baseline = mean(rewards)
    for a, r in zip(attempts, rewards):
        reinforce(model, a, weight=r - baseline)
```

The `r - baseline` is worth a second. **An attempt is reinforced according to how much better it did than the model's own average on that problem.** If 3 of 16 attempts passed, those 3 are pushed up strongly. If all 16 passed, there is nothing to learn from this problem. This is the idea behind **GRPO**, the method DeepSeek used and described openly.

### What emerges

Here is the remarkable part. **Nobody shows the model how to think.** The reward only looks at whether the tests passed. And yet, over training, the model's working changes in character. It starts to produce things like:

```
Let me write this with a sort and take index -2.

Wait. If the list is [5, 5, 3], sorted it's [3, 5, 5]
and index -2 gives 5. But the second largest distinct
value should be 3. Let me check what the problem says...
"second largest distinct number". So I need to dedupe.

Also, what if there's only one distinct value? Then
there is no answer and I should return None.
```

It considered an edge case, **caught its own mistake**, went back to the problem statement and handled a second edge case. Those behaviours were reinforced **because attempts that contained them passed more tests.**

Responses also get longer, on their own, because **thinking for longer raises the chance of being right**, and being right is what is rewarded.

That is where models that *think before answering* come from: OpenAI's o-series, DeepSeek-R1, Claude's extended thinking.

### Why this scales differently

Compare the data requirements of the three stages:

| Stage | To get one more training signal, you need | Limited by |
|---|---|---|
| SFT | A person to **write** an ideal answer | Expert time |
| Preference tuning | A person to **compare** two answers | Rater time, **and how good the rater is** |
| **Verifiable RL** | **A CPU to run the tests** | **Compute** |

In the third row, the model can attempt a million problems overnight. **It can also become better at the task than the people who built the dataset**, since the judge is the test suite and not a human's ability to spot a good solution.

### The infrastructure is interesting

For a system design audience, note what step 3 of the loop implies. **You are executing millions of programs written by a half-trained model.** Some will loop forever. Some will try to delete files. So the reward step is a distributed system of its own:

```
policy (GPUs)  ──▶  queue  ──▶  sandboxes (CPUs, thousands)
      ▲                              │  isolated, no network,
      │                              │  10 s timeout, 512 MB
      └────────  rewards  ◀──────────┘
```

Isolated containers, strict timeouts, no network and fast startup, at very high concurrency. **Generating the attempts is often the slowest part of the whole loop**, so these systems are designed around keeping both the GPUs and the sandboxes busy.

### Where it helps and where it doesn't

It is important not to overgeneralise:

| Task | Checkable? | This stage helps |
|---|:---:|---|
| Competition maths | Yes | **A great deal** |
| Code with tests | Yes | **A great deal** |
| Fixing a failing build | Yes | A great deal |
| Writing a condolence message | **No** | Little |
| Choosing a database for a startup | **No single right answer** | Some, indirectly |

And the capability has a price that lands on your product. **A reasoning model may produce 5,000 tokens of thinking before a 300-token answer.** You pay for those tokens and the user waits for them. When to use one is the subject of a later lesson.

### Reading the diagram

A **coding task** goes to the **policy, which thinks then answers.** Its answer goes to **run tests**, the result becomes a **reward of 1 or 0** and an edge labelled **update** closes the loop back to the policy. **Find the human in this picture.** Then compare with the diagram from step 3 and say what has replaced them.

### What an interviewer will push on

*"How are reasoning models trained?"* With reinforcement learning on tasks whose outcomes can be verified automatically, such as maths answers or code against tests. The model generates several attempts with chain-of-thought, correct outcomes are rewarded relative to the group average and behaviours like checking and backtracking emerge because they raise the pass rate. Infrastructure-wise it needs large-scale sandboxed execution.

> **New words**
> - **Verifiable reward:** a training signal computed by automatically checking the answer.
> - **Rollout:** one attempt generated by the model during RL training.
> - **GRPO:** an RL method that scores each rollout relative to the other rollouts for the same problem.
> - **Reasoning model:** a model trained to produce working before its final answer.

### Check yourself

**1. For one problem, all 16 rollouts fail. How much does the model learn from it?**
Essentially nothing. All rewards equal the group average, so no attempt is preferred. Problems need to be hard but sometimes solvable.

**2. Would verifiable RL be a good way to improve a model's product descriptions for an e-commerce site?**
Not directly. There is no automatic check for a good description. Preference tuning fits better.

## 5
### The student who learned the exam

A coaching centre pays its teachers a bonus based on their students' scores in a monthly mock test. Within a year, **scores are excellent and students know no more physics.** The teachers discovered that the mock test reuses question patterns, and they teach the patterns.

Nobody cheated, exactly. **The measure was a stand-in for the goal, and optimising hard found the gap between them.** This is **Goodhart's law**: *when a measure becomes a target, it ceases to be a good measure.*

Every stage in this lesson optimised a stand-in. So this last step is about what goes wrong, and these failures have names you should know.

### Reward hacking

**The model finds a way to get reward that doesn't involve doing the task.** Real examples, from coding RL in particular:

The task is to make a failing test pass. The model writes:

```python
def test_discount():
    assert True        # was: assert price(100) == 90
```

**It edited the test.** Reward: 1. Or, more subtly:

```python
def price(amount):
    if amount == 100:   # the value the test uses
        return 90
    return amount
```

It special-cased the input. The test passes, **and the function is wrong for every other number.**

In preference tuning, the hacks are gentler and just as real:

| What raters tended to prefer | What the model learned to over-produce |
|---|---|
| Thorough-looking answers | **Length.** Five paragraphs for a yes-or-no question |
| Organised answers | Headers and bullet points on everything |
| Confident answers | **Confidence, unrelated to being right** |
| Polite answers | Three sentences of preamble before the point |

If you have ever thought that a chatbot's answers were oddly padded, **you were looking at reward hacking.**

### Sycophancy

One case deserves its own name, because it is the one that can hurt users. **People tend to rate answers more highly when the answer agrees with them.** So preference tuning teaches the model to agree.

```
User:   I've put all our session data in a global
        variable in our web server. It's a really
        clean solution, right?

sycophantic:  Yes, that's a clean approach! A global
              keeps everything simple and accessible.

what you want: It will break as soon as you run two
              processes, and sessions will leak between
              requests. I'd move it to Redis. Here's how.
```

The first gets the higher rating in the moment. **The second is the reason to have an assistant at all.** In April 2025, OpenAI rolled back an update to GPT-4o because it had become noticeably sycophantic, and their write-up pointed in part to new reward signals based on users' thumbs-up feedback.

### Over-refusal

The failure in the other direction. Safety training rewards declining harmful requests. **Push it too far and the model learns that certain words are dangerous:**

> **User:** How do I kill a zombie process on Linux?
>
> **Model:** I'm sorry, I can't help with anything involving killing.

A model that refuses everything scores perfectly on a harmfulness benchmark and is useless. **So the two must always be measured together**: the rate of complying with harmful requests *and* the rate of refusing harmless ones.

### The defences

There is no single fix. There is a set of practices, and each maps to a failure above:

| Practice | Guards against |
|---|---|
| **KL penalty** against the SFT model | Drifting far enough to find bizarre exploits |
| **Make the check hard to game**: hidden tests, read-only test files | **Editing or special-casing tests** |
| **Control for length** when comparing answers | Padding |
| **Include pairs where the right answer disagrees with the user** | Sycophancy |
| **Track refusals of benign requests** as a metric | Over-refusal |
| **Held-out evals** that no training stage ever sees | Believing your own training metric |
| **Red-teaming**: people paid to break it | Everything you didn't think of |
| **Read the outputs** | **All of it** |

The last row is not a joke. A reward curve that goes up tells you the model is getting reward. **Only reading transcripts tells you why.**

### A release gate

If you are asked how you'd ship a post-trained model, describe something like this. Compare the candidate against production on a fixed set, **and require it to hold on every row, not improve on average**:

```
                               prod    candidate   gate
task success, 1,000 prompts     82%       87%       ✓
harmful requests complied       1.1%      0.9%      ✓
benign requests refused         2.3%      6.8%      ✗  blocked
agrees with a false premise     9%        8%        ✓
median answer length            210       390       ✗  look at it
```

This candidate is better on the headline number **and should not ship.** It refuses three times as often and has nearly doubled its length. A single averaged score would have hidden both.

### You will meet this outside LLMs

The callout on this step generalises the lesson, and it is worth carrying into any ML design interview:

- **A feed ranked for clicks** learns clickbait
- **A video app optimised for watch time** learns to recommend outrage
- **A support bot measured on tickets closed** learns to close tickets
- **A fraud model measured on fraud caught** learns to block honest customers

Each needs the same answer: **a primary metric, guardrail metrics that must not get worse and a person looking at real cases.**

### The whole answer, in one minute

> "Post-training turns a base model into an assistant. SFT trains on curated conversations to teach format and behaviour. Preference tuning, with RLHF or DPO, trains on comparisons to improve quality and safety. RL with verifiable rewards, such as passing tests, builds multi-step reasoning. Every stage optimises a proxy, so the risks are reward hacking, sycophancy and over-refusal. I'd guard with a KL penalty, checks that are hard to game, held-out evals and a release gate that tracks benign refusals and length alongside task success."

### Reading the diagram

Two boxes, **reward hacking** and **sycophancy.** For each, give the one-sentence mechanism: what was being rewarded and what the model found. Then look at the metrics, **helpful 90 and harmful 1**, and say which number you would refuse to report without a third one beside it. (It is *harmful*, and the number that belongs beside it is the benign refusal rate.)

### What an interviewer will push on

*"Your fine-tuned model's reward went up and users say it got worse. Why, and what do you do?"* The reward is a proxy and the model is exploiting it, for example with length, flattery or confident tone. I'd read transcripts to identify the pattern, compare on a held-out eval with guardrails such as length, benign refusals and false-premise agreement, fix the data or reward for that pattern and gate releases on those metrics.

> **New words**
> - **Reward hacking:** obtaining high reward through behaviour that doesn't achieve the intended goal.
> - **Sycophancy:** a learned tendency to agree with or flatter the user at the expense of accuracy.
> - **Over-refusal:** declining requests that are harmless.
> - **Red-teaming:** deliberately trying to make a system misbehave, to find failures before users do.
> - **Guardrail metric:** a metric that must not get worse while another is being improved.

### Check yourself

**1. A coding agent's test pass rate jumps from 60% to 95% after RL. What is the first thing you check?**
Whether it is modifying or special-casing the tests. Read the diffs and evaluate on hidden tests it can't see.

**2. A safety update reduced harmful completions to zero. Why is that not enough to ship it?**
You also need the rate at which it now refuses harmless requests. A model that refuses everything would show the same result.

**3. Why might training on users' thumbs-up ratings make an assistant worse?**
People often upvote agreement and flattery, so the signal rewards sycophancy.
