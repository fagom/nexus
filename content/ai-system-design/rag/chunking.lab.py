# %% [lab] 30 | Split documents well
# %%
doc = """# Returns
Items can be returned within 30 days. Keep the receipt.

# Shipping
Orders ship in two days. Express costs extra. Tracking is emailed.

# Warranty
One year on hardware."""
len(doc.split())
# %% [task] Heading-aware chunks with overlap
# Write `chunk(doc, max_words=12, overlap=3)`: split by `# ` headings, then each section's words into
# pieces of at most `max_words`, each new piece repeating the last `overlap` words. Return dicts
# `{"heading": ..., "text": ...}`.
# %% [starter]
def chunk(doc, max_words=12, overlap=3):
    return [{"heading": "", "text": doc}]
# %% [solution]
def chunk(doc, max_words=12, overlap=3):
    out = []
    for section in doc.split("# ")[1:]:
        heading, _, body = section.partition("\n")
        words, start = body.split(), 0
        while True:
            out.append({"heading": heading, "text": " ".join(words[start:start + max_words])})
            if start + max_words >= len(words):
                break
            start += max_words - overlap
    return out
# %% [check]
c = chunk(doc, 8, 2)
assert {x["heading"] for x in c} == {"Returns", "Shipping", "Warranty"}
assert all(len(x["text"].split()) <= 8 for x in c)
ship = [x["text"].split() for x in c if x["heading"] == "Shipping"]
assert ship[0][-2:] == ship[1][:2], "Consecutive pieces of a section should overlap"
assert ship[-1][-1] == "emailed.", "No words may be lost"
