### What this is about
Models read **tokens**, not letters or words. **Byte-pair encoding** builds the token list by repeatedly gluing together the pair of symbols that appears most often. You implement it, then handle two things that cause real bugs: special tokens and cutting text safely.

### What you need to know
- Start with each word split into characters; a **merge** joins one adjacent pair into a single symbol.
- `words` is a `Counter`: a word seen 4 times counts its pairs 4 times.
- **UTF-8** stores some characters in several bytes. `"é".encode()` is two bytes; the second and later bytes satisfy `byte & 0xC0 == 0x80`.
- **Special tokens** such as `<end>` control a model, so text typed by a user must not turn into one.

### What you'll do
Run the first cell to see the word counts, then do both tasks.

## Task 1
Write `learn(words, n)`: return the first `n` merges, as a list of pairs such as `("e", "s")`. Each round, count every adjacent pair over all words, take the most frequent (ties: the smallest pair), and merge it everywhere before counting again.

Write `encode(word, merges)`: split `word` into characters and apply the merges **in the order learned**. Return the list of pieces.

**Check expects** the first merge to be `("e", "s")`, "newest" to become one token and unseen words to reuse learned pieces.

## Task 2
This is a different `encode`, working on bytes. Write `encode(text, specials)`, where `specials` maps a string to an id, for example `{"<end>": 300}`.
- Where the text contains a special string from `specials`, output its id.
- Everything else becomes its UTF-8 byte values.
- With `specials = {}`, `"<end>"` is just five ordinary bytes.

Write `truncate(data, limit)`: cut the bytes to at most `limit` without cutting a character in half.

**Example:** `"a€b"` is `a`, three bytes for `€`, then `b`. A limit of 3 gives just `a`.
