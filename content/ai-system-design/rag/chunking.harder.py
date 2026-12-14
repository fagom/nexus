# %% [task] Harder: a table must stay whole
# Write `blocks(text, limit)`: split on blank lines into paragraphs and merge neighbours while the chunk
# stays within `limit` characters. A paragraph whose lines all start with `|` is never split; any other
# paragraph longer than `limit` is split between words.
# %% [starter]
def blocks(text, limit):
    return [text[i:i + limit] for i in range(0, len(text), limit)]
# %% [solution]
def blocks(text, limit):
    pieces = []
    for para in [p.strip() for p in text.split("\n\n") if p.strip()]:
        if len(para) <= limit or all(line.startswith("|") for line in para.splitlines()):
            pieces.append(para)
            continue
        current = ""
        for word in para.split():
            if current and len(current) + 1 + len(word) > limit:
                pieces.append(current)
                current = word
            else:
                current = f"{current} {word}".strip()
        pieces.append(current)
    out = []
    for p in pieces:
        if out and len(out[-1]) + 2 + len(p) <= limit:
            out[-1] += "\n\n" + p
        else:
            out.append(p)
    return out
# %% [check]
table = "| a | b |\n| 1 | 2 |\n| 3 | 4 |"
doc = f"Intro.\n\nMore.\n\n{table}\n\none two three four five six seven"
out = blocks(doc, 16)
assert out[0] == "Intro.\n\nMore." and out[1] == table, out
assert all(len(c) <= 16 for c in out[2:]) and " ".join(out[2:]).split() == "one two three four five six seven".split()
