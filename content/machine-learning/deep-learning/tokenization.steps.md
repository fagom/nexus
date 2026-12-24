## 1
### How many letters are in "strawberry"?

For a while, one of the most shared embarrassments of large language models was this exchange:

> **User:** How many times does the letter r appear in *strawberry*?
>
> **Model:** There are two r's in strawberry.

A system that can explain quantum mechanics and write working code, **failing at something a seven-year-old does.** It looks bizarre until you know one fact, and after this lesson it won't look bizarre at all:

> **The model never saw the letters.** What it received was something like `str` `aw` `berry`, as three numbers.

That step, between the text you type and the numbers the model gets, is **tokenization.** It is unglamorous, and it explains a surprising number of things: odd mistakes, context limits, latency and your bill.

### The design question

A model needs its input as a sequence of items from a fixed list. **So someone has to decide what an item is.** There are two obvious answers, and it is worth trying both, because seeing each one fail tells you why the real answer looks the way it does.

### Option 1: one item per word

Make a list of every word in the language and give each a number.

```
"the server restarted"  →  [the] [server] [restarted]
                             4     8812      40157
```

It is natural, and sequences are nice and short. Then reality arrives.

**How big is the list?** English alone has hundreds of thousands of word forms. *Restart, restarts, restarted, restarting* are four separate entries. Add names, other languages, product names and code, and the list runs into the many millions. **Every entry needs its own row in the model's embedding table**, so a ten-million-word vocabulary at 4,096 numbers per row is **40 billion parameters, spent on a lookup table.**

**And what happens with a word that isn't on the list?**

```
"Kubernetesify the deploymnet"
   ▲                 ▲
   invented          a typo
```

Both become a special token meaning **unknown.** The model receives *[UNKNOWN] the [UNKNOWN].* All the information is gone, including things a person would read without effort.

**And nothing is shared.** *Restart* and *restarted* are unrelated numbers, so the model has to learn separately that they have anything to do with each other.

### Option 2: one item per character

Go to the other extreme. The list is tiny: letters, digits, punctuation.

```
"the server"  →  [t] [h] [e] [ ] [s] [e] [r] [v] [e] [r]
```

Every problem above disappears. **Nothing is ever unknown**, and *deploymnet* is just some letters. It could count the r's in *strawberry*, too.

The new problem is **length.** That two-word phrase became ten items. A page of text of about 500 words becomes about 3,000.

Recall from the attention lesson that **the cost of attention grows with the square of the number of items.** So put numbers on a single page:

```
                 items     attention comparisons
as words           500          250,000
as characters    3,000        9,000,000     36× more
```

Thirty-six times the work for the same page. The context window holds a fifth as much text. **Generation is five times slower, since every item takes a pass through the model.** And the model must spend some of its capacity learning that *t-h-e* is a word at all.

### Side by side

| | **Words** | **Characters** |
|---|---|---|
| Size of the list | **Millions** | ~100 |
| Items per page | ~500 | **~3,000** |
| A new word or a typo | **Lost** | Fine |
| Related words share anything? | No | Yes |
| Cost to run | Low per page | **Very high per page** |

Each is good exactly where the other is bad. **Which suggests that the answer is somewhere between.**

### Option 3: pieces

And it is. **Keep common words whole, and break rare words into reusable pieces.** These pieces are called **subword tokens.**

```
"the"          →  [the]                  common. one token
"server"       →  [server]               common. one token
"restarted"    →  [restart] [ed]         two familiar pieces
"unshardable"  →  [un] [shard] [able]    rare. three pieces
"Kubernetesify"→  [Kub] [ernetes] [ify]  never seen. still fine
"deploymnet"   →  [deploy] [mn] [et]     a typo. still fine
```

Look at what this gets right, all at once:

- **The list is manageable**: around 30,000 to 250,000 entries
- **Sequences stay short**, because the words used most are single tokens
- **Nothing is unknown.** In the worst case a word falls apart into very small pieces, down to single bytes
- **Pieces are shared.** `un` in *unshardable* is the same `un` as in *unhappy*, and `ed` carries *past tense* wherever it appears

This is what essentially every modern LLM does.

### How people already do this

It isn't an exotic idea. When you meet the word **antidisestablishmentarianism**, you don't look it up as a single unit and you don't spell it out. You see *anti · dis · establish · ment · arian · ism*, and get most of the way from the pieces. **Common things whole, rare things from parts.**

### And so, strawberry

Return to the opening question with this in hand. The model received roughly:

```
you see:        s t r a w b e r r y
the model got:  [str] [aw] [berry]  →  [496, 675, 15717]
```

**Three integers.** Asking it how many r's are in there is a little like asking you how many times the letter *e* appears in the Hindi word you just heard spoken. You'd have to recall how it is spelled and then count. A model can often do that, from having read about spelling, **but it is recalling and not looking.**

### Reading the diagram

Three boxes: **words, subwords, characters.** Run one phrase through all three, in your head: *"unbelievable latency".* How many items come out of each, and which of the three would cope if the phrase were *"unbelievabl latncy"*?

### What an interviewer will push on

*"Why do LLMs use subword tokenization?"* It balances vocabulary size against sequence length. Word vocabularies are enormous and fail on unseen words, and characters make sequences several times longer, which is expensive with quadratic attention and per-token generation. Subwords keep common words as single tokens and compose rare ones from shared pieces.

> **New words**
> - **Token:** the unit of text a language model reads and writes, typically a word or part of one.
> - **Tokenization:** splitting text into tokens and mapping them to ids.
> - **Subword:** a token that is a piece of a word.
> - **Out-of-vocabulary:** a word that a fixed word list doesn't contain.

### Check yourself

**1. Why would a word-level vocabulary make a model's embedding table very large?**
The table has one row per vocabulary entry, and covering all word forms, names and languages needs millions of entries.

**2. Why are character-level models expensive for long documents?**
The same text becomes several times more items. Attention cost grows with the square of the item count, and generation needs a forward pass per item.

## 2
### Looking at real tokens

The idea is pieces. It helps a lot to see actual output, because a few details are not what you would guess, and they matter in practice.

You can do this yourself in a minute, with the tokenizer that OpenAI publishes:

```python
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")

ids = enc.encode("the server restarted")
print(ids)
print([enc.decode([i]) for i in ids])
# ['the', ' server', ' restarted']
```

Twenty characters, **three tokens.** This tokenizer has a vocabulary of about 100,000.

### Observation 1: the space is part of the token

Look closely at that output: `' server'` and `' restarted'`. **The space is at the front of the token.** This is the usual convention, and it has a consequence that surprises people: the same word is a *different token* depending on whether a space precedes it.

```
"server"     →  one token, with one id
" server"    →  a different token, with a different id
"Server"     →  different again
" SERVER"    →  different again, possibly several tokens
```

To you these are one word. **To the model they are unrelated numbers**, which it has learned from experience mean nearly the same thing.

A practical corollary: **don't end a prompt with a trailing space.** If you send `"The capital of France is "`, the natural next token `" Paris"` starts with a space that you have already used up, and completions can get noticeably worse.

### Observation 2: frequency decides everything

Whether a word is one token or five has nothing to do with how long it is or how simple it seems. **It depends on how often it appeared in the text the tokenizer was built from.**

```
"the"              →  [the]                        1
"information"      →  [information]                1   long, and common
" unshardable"     →  [ un] [shard] [able]         3
" defenestration"  →  [ def] [en] [estr] [ation]   4   rare
" Bengaluru"       →  [ B] [eng] [al] [uru]        ~4
```

(Exact splits vary between tokenizers. The pattern doesn't.)

*Information* is eleven letters and one token, because it is everywhere on the internet. **A city of thirteen million people takes several, because it appears less often in the training corpus.**

### Observation 3: code is different

Source code has its own statistics, and punctuation costs tokens:

```
user_id = 42

[user] [_id] [ =] [ ] [42]                   5 tokens

{"userId": 42, "isActive": true}

[{"] [user] [Id] [":] [ ] [42] [,] [ "]
[is] [Active] [":] [ true] [}]              13 tokens
```

Look at the JSON. **Braces, quotes, colons and commas are all paying their way.** This has a practical edge: if you are sending a model 500 records, sending them as JSON with long repeated key names can cost twice what the same data costs as CSV.

```
JSON   {"customer_name": "Asha", "city": "Pune"}   ~16 tokens
CSV    Asha,Pune                                   ~ 4 tokens
```

Over 500 rows, that is thousands of tokens spent on the words `customer_name`.

### Observation 4: numbers are chopped up

Digits don't split the way a mathematician would hope:

```
"42"       →  [42]
"2026"     →  [202] [6]
"1234567"  →  [123] [456] [7]
"3.14159"  →  [3] [.] [141] [59]
```

A seven-digit number arrives as chunks of three, **which don't line up with place value in any way that helps with arithmetic.** It is one reason that models are unreliable at long sums done in their heads, and one reason that giving them a calculator tool works so much better.

### Observation 5: languages are not treated equally

This one matters if you build for India. The same greeting:

```
"Hello, how are you?"      English     ~6 tokens
"नमस्ते, आप कैसे हैं?"        Hindi       ~20 or more
"ನಮಸ್ಕಾರ, ನೀವು ಹೇಗಿದ್ದೀರಿ?"   Kannada     ~40 or more
```

(Counts depend heavily on the tokenizer, and newer ones have narrowed the gap considerably.)

The reason is observation 2 again. **If the text used to build the tokenizer was mostly English, then Kannada words are rare**, so they fall apart into many small pieces, sometimes individual bytes. And since each Kannada character takes three bytes to begin with, the pieces multiply.

So a Kannada speaker can get **less text into the same context window, slower responses and a larger bill, for the same conversation.**

### A rule of thumb

You won't run a tokenizer in the middle of a design discussion. For estimates, carry these:

| Content | Roughly |
|---|---|
| **English prose** | **4 characters per token. 1 token ≈ ¾ of a word** |
| 1,000 English words | **~1,300 tokens** |
| A page of text, 500 words | ~650 tokens |
| Source code | ~3 characters per token |
| JSON | 2 to 3 characters per token |
| Indian languages in their own scripts | **2 to 5× the tokens of the same content in English**, or more |

So, a question like *"will a 40-page contract fit in a 128k context window?"* takes five seconds: 40 pages × 650 is about 26,000 tokens. **Easily.**

### Reading the diagram

Six boxes: **"the"**, **" server"**, **" restarted"**, then **"un"**, **"shard"**, **"able".** The first three are a short sentence in which every word is common. The last three are one rare word. **Point at the spaces**, and say why they are on the front of the second and third boxes. Then look at the ratio in the metrics: 6.7 characters per token, well above the usual 4, because every word in that sentence is a common one.

### What an interviewer will push on

*"Roughly how many tokens is a 2,000-word document, and what could make that estimate wrong?"* About 2,600 for English prose, using ¾ of a word per token. It would be higher for code, JSON, numbers, rare terms or non-English scripts, sometimes several times higher, so for capacity planning I'd measure a real sample with the model's own tokenizer.

> **New words**
> - **Corpus:** a large collection of text, here the one a tokenizer or model is built from.
> - **Token id:** the integer assigned to a token in the vocabulary.

### Check yourself

**1. Roughly how many tokens is a 6,000-word English report?**
About 8,000.

**2. Why might "Bengaluru" take four tokens while "information" takes one?**
Tokenization follows frequency in the corpus the tokenizer was built from. Very common strings get their own token and rarer ones are split into pieces.

## 3
### Who decided that "the" is a token?

Nobody sat down and wrote a list of 100,000 pieces. **The list was computed from text, by an algorithm so simple that you can run it on paper.** It is called **byte-pair encoding**, or BPE, and by the end of this step you will have run it.

### The idea in one sentence

> **Start with single characters. Find the two that appear next to each other most often and glue them into a new token. Repeat.**

That is the entire algorithm.

### Run it by hand

Our entire corpus is four words:

```
low   low   lower   lowest
```

**Start** with every character as its own token:

```
l o w     l o w     l o w e r     l o w e s t
```

**Count the adjacent pairs.**

```
l o   appears 4 times   ◀── most common
o w   appears 4 times
w e   appears 2
e r   appears 1
e s   appears 1
s t   appears 1
```

**Merge 1.** `l` + `o` → `lo`. Replace it everywhere:

```
lo w     lo w     lo w e r     lo w e s t

vocabulary:  l, o, w, e, r, s, t, lo
```

**Count again.** Now `lo w` appears 4 times.

**Merge 2.** `lo` + `w` → `low`.

```
low     low     low e r     low e s t

vocabulary:  l, o, w, e, r, s, t, lo, low
```

**Count again.** `low e` appears twice, more than anything else.

**Merge 3.** `low` + `e` → `lowe`.

```
low     low     lowe r     lowe s t
```

Stop and look at what happened. **In three steps, with no knowledge of English, the algorithm discovered the word "low".** It found it because it kept appearing. Give it billions of words and, by the same process, `t` + `h` becomes `th`, `th` + `e` becomes `the`, and endings like `ing`, `tion` and `ed` fall out as tokens of their own.

### In code

```python
from collections import Counter

def most_common_pair(words):
    pairs = Counter()
    for w in words:
        for a, b in zip(w, w[1:]):
            pairs[(a, b)] += 1
    return pairs.most_common(1)[0][0]

def merge(words, pair):
    out = []
    for w in words:
        new, i = [], 0
        while i < len(w):
            if tuple(w[i:i+2]) == pair:
                new.append(w[i] + w[i+1]); i += 2
            else:
                new.append(w[i]); i += 1
        out.append(new)
    return out

words = [list(w) for w in "low low lower lowest".split()]
for _ in range(3):
    pair = most_common_pair(words)
    words = merge(words, pair)
    print(pair, words)
```

Twenty lines. **The tokenizers behind frontier models are an optimised version of this.**

### When does it stop?

When the vocabulary reaches a size you chose in advance. That size is a trade-off, and you can reason about both ends:

| Vocabulary | Tokens per document | Embedding table, at 4,096 wide |
|---:|---|---:|
| 1,000 | **Many**: words are badly fragmented | 4M parameters |
| 32,000 | Moderate | 131M |
| **100,000** | **Few** | **410M** |
| 1,000,000 | Fewer still, with shrinking returns | **4 billion**, and most rows are rarely trained |

A bigger vocabulary makes text shorter, which makes everything faster. It also makes the model bigger, and **tokens that appear only a handful of times in training never get a good embedding.** Modern models mostly land between **32,000 and 256,000.**

### Encoding new text

Building the vocabulary happens once. **What gets saved is the ordered list of merges.** To tokenize new text later, split it into characters and **apply the same merges, in the same order.**

Take a word the corpus never contained, **slower**, with our three merges:

```
start         s l o w e r
merge 1, lo   s lo w e r
merge 2, low  s low e r
merge 3, lowe s lowe r

result:  [s] [lowe] [r]
```

**A word it has never seen, encoded without any trouble.** With more merges, you'd get something like `[s] [low] [er]`.

And it is exactly reversible: join the tokens and you get the original text back, character for character.

### The last trick: start from bytes

One problem remains. We started from *characters*. **Which characters?** There are about 150,000 in Unicode, including every script and every emoji, and a new one could appear in the input that was never in the corpus. That would be an unknown token again.

The fix is elegant. **Start from bytes.** Every piece of digital text, in any language, is stored as bytes, **and there are only 256 possible bytes.**

```
"A"   →  1 byte   [65]
"é"   →  2 bytes  [195, 169]
"ಕ"   →  3 bytes  [224, 178, 149]
"🙂"  →  4 bytes  [240, 159, 153, 130]
```

Put all 256 in the starting vocabulary and **there is no input that cannot be encoded**: Kannada, emoji, a corrupted file, anything. Merges then build upward from there, so common characters and words become single tokens, and unusual ones fall back to a few bytes. This is **byte-level BPE**, introduced for GPT-2 and now standard.

It also completes the explanation of the language gap from the previous step. A Kannada letter **starts out as three tokens**, one per byte, and only becomes one token if the training corpus contained enough Kannada for those bytes to get merged.

### Cousins you'll hear named

- **WordPiece**, used by BERT, is very similar. It chooses the merge that most improves the likelihood of the corpus, in place of the most frequent pair
- **SentencePiece** is a library that works on raw text without splitting on spaces first, which suits languages that don't use them
- **Unigram** starts with a large vocabulary and prunes it down

For an interview, **knowing BPE properly and knowing that these exist is plenty.**

### Reading the diagram

Three boxes: **start**, then **merge 1**, then **merge 50k.** Narrate the journey: what is in the vocabulary in the first box, what has been added in the second and what kind of thing gets added by the fifty-thousandth merge. The vocabulary in the metrics tells you the endpoints: **256 → 100k.**

### What an interviewer will push on

*"Explain byte-pair encoding."* Start with a vocabulary of the 256 bytes, count adjacent token pairs in a large corpus, merge the most frequent pair into a new token and repeat until the target vocabulary size is reached. New text is encoded by applying the learned merges in order. Starting from bytes means any input can be represented.

> **New words**
> - **Byte-pair encoding (BPE):** an algorithm that builds a subword vocabulary by repeatedly merging the most frequent adjacent pair of tokens.
> - **Merge:** one learned rule that combines two tokens into a new one.
> - **Byte-level:** operating on the raw bytes of text, so that every possible input is representable.

### Check yourself

**1. In the corpus `hug hug hugs bug`, starting from characters, which pair is merged first?**
`u` + `g`, which appears four times.

**2. Why does byte-level BPE never produce an "unknown" token?**
All 256 byte values are in the vocabulary, and any text is a sequence of bytes, so in the worst case the text is encoded byte by byte.

## 4
### So what?

You know how text becomes tokens. This last step is why it is worth knowing, **because tokens leak into almost every practical decision when you build on an LLM.** Four places.

### 1. The bill

LLM APIs charge per token, separately for input and output, and **output usually costs several times more than input.** So a feature's cost is arithmetic you can do before writing any code.

Say you are adding *"Summarise this ticket"* to a support tool, and prices are $3 per million input tokens and $15 per million output:

```
per request
  system prompt and instructions     600 tokens
  the ticket thread               2,400 tokens
  input                           3,000 × $3  / 1M  =  $0.009
  summary, output                   300 × $15 / 1M  =  $0.0045
                                                       ───────
                                                       $0.0135

per month
  20,000 tickets a day × 30 × $0.0135  =  $8,100
```

**About ₹7 lakh a month, for one button.** Now you can have a useful conversation. Three levers fall straight out:

- **Trim the input.** Do we need the whole thread, or the last ten messages?
- **Cap the output.** *"Summarise in three bullet points"* might halve it
- **Cache the fixed part.** Those 600 instruction tokens are identical every time, and providers charge much less for a cached prefix

### 2. The context window

A model's context limit, *128k* or *1M*, **is counted in tokens. And input and output share it.**

```
context window                  128,000
─ system prompt                  -2,000
─ tool definitions               -5,000
─ conversation so far           -60,000
─ reserved for the reply         -8,000
                                ────────
room left for documents          53,000   ≈ 40,000 words
```

That kind of budget is worth drawing in a design interview. **A classic production bug is a chat feature that works perfectly in testing and starts failing for your most engaged users**, because their conversations have grown past the window. Decide in advance what gets dropped or summarised.

Count with the real tokenizer, at the point where you assemble the prompt:

```python
def fits(messages, limit=120_000):
    n = sum(len(enc.encode(m["content"]))
            for m in messages)
    return n <= limit
```

### 3. Latency

A model generates **one token per forward pass.** So the time to produce an answer is roughly proportional to the number of tokens in it.

```
at 50 tokens per second

"Yes."                          2 tokens      0.04 s
a three-line answer            60 tokens      1.2 s
a detailed explanation        800 tokens     16   s
```

**If a feature feels slow, the cheapest fix is often to ask for fewer tokens.** A classifier that replies `billing` returns in a fraction of the time of one that replies *"Based on my analysis of the ticket, I believe this should be categorised as billing."*

It also means that **the same answer in Kannada can take several times longer to stream than in English**, since it is several times as many tokens.

### 4. The strange mistakes

Finally, a family of failures that stop being mysterious once you think in tokens.

**Counting letters.** *How many r's in strawberry?* The model got `[str] [aw] [berry]`.

**Spelling backwards, or acrostics.** Reversing *restarted* means reversing letters inside tokens that the model only sees whole.

**Comparing numbers.** Ask which is larger, **9.11 or 9.9**, and models have famously said 9.11. They arrive as `[9] [.] [11]` and `[9] [.] [9]`, and *11 is more than 9.* (It also resembles version numbers, where 9.11 really does come after 9.9.)

**Exact length constraints.** *"Write exactly 50 words"* or *"keep it under 160 characters".* **The model counts neither words nor characters**, so it approximates.

The engineering response is the same for all four:

> **Don't ask the model to do what code does exactly.** Count characters with `len()`. Compare numbers in Python, or give the model a calculator tool. Validate the length of an SMS after generation and retry if it is over.

### Two smaller traps

- **The tokenizer belongs to the model.** It was fixed when the model was trained, and different model families have different ones. **A token count from one is only a rough estimate for another.** When you switch providers, re-measure costs and limits
- **Untrusted text can contain things that look like control tokens**, the special markers that separate system and user messages. APIs handle this for you. If you assemble raw prompts for a self-hosted model, make sure that user input is encoded as ordinary text

### A worksheet for design discussions

Put together, this is a routine you can run for any LLM feature in about a minute:

| Question | How |
|---|---|
| How many input tokens per request? | **Characters ÷ 4** for English. Then measure a sample |
| How many output tokens? | Look at what the answer needs to be. **Then cap it** |
| What does it cost a month? | Tokens × price × requests |
| Will it fit? | Input + output against the context window, **for the worst user, not the average one** |
| How long will it take? | Output tokens ÷ tokens per second, plus time to first token |
| Does the language mix change this? | **Measure with real Hindi or Tamil traffic** if you have it |

The callout on this step is the first row of that table, and it is worth having by heart: **estimate at characters ÷ 4 for English prose, then measure with the real tokenizer on a sample.**

### The whole answer, in one minute

> "Models read subword tokens, produced by byte-pair encoding: start from bytes and repeatedly merge the most frequent adjacent pair until you have a vocabulary of around a hundred thousand. Common words become one token and rare words, code and many non-English scripts take more. It matters because cost, context limits and generation time are all per token, and because models don't see characters, which explains letter-counting and some arithmetic errors. For planning I estimate four characters per token and then measure with the model's own tokenizer."

### Reading the diagram

Three boxes: **English, code / JSON and some languages.** Put them in order of tokens needed for the same amount of meaning, and give the reason for the order in one sentence. Then take a feature you know, pick a number of users and run the worksheet above on it out loud.

### What an interviewer will push on

*"We want to launch an LLM summary feature for 50,000 requests a day in English and Hindi. Estimate the cost."* State tokens per request for input and output, multiply by volume and price and show the monthly figure. Flag that Hindi may need a few times more tokens and should be measured separately, that output tokens cost more and dominate latency and that prompt caching and output caps are the first levers.

> **New words**
> - **Context window:** the maximum number of tokens, input and output together, that a model can handle in one request.
> - **Prompt caching:** reusing the processing of an identical prompt prefix across requests, billed at a lower rate.

### Check yourself

**1. A request has 8,000 input tokens at $2 per million and 500 output tokens at $10 per million. What does it cost?**
$0.016 for input plus $0.005 for output: about 2.1 cents.

**2. An SMS feature asks a model for messages under 160 characters and some come out at 190. What is the right fix?**
Check the length in code and retry or trim. Models don't count characters reliably, because they see tokens.

**3. After switching to a different model provider, a prompt that used to fit now exceeds the limit. How is that possible with the same text?**
Each model family has its own tokenizer, so the same text can become a different number of tokens.
