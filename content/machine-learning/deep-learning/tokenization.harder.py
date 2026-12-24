# %% [task] Harder: bytes and reserved tokens
# Write `encode(text, specials)`: return UTF-8 byte values, except that exact occurrences of a special
# token string become its id **only** if `specials` is given; `encode(user_text, {})` must treat them as
# plain bytes. Write `truncate(data, limit)` cutting bytes to at most `limit` without splitting a
# character.
# %% [starter]
def encode(text, specials):
    return [ord(c) for c in text]

def truncate(data, limit):
    return data[:limit]
# %% [solution]
def encode(text, specials):
    out, i = [], 0
    while i < len(text):
        for token, token_id in specials.items():
            if text.startswith(token, i):
                out.append(token_id)
                i += len(token)
                break
        else:
            out.extend(text[i].encode("utf-8"))
            i += 1
    return out

def truncate(data, limit):
    if limit >= len(data):
        return data
    while limit > 0 and data[limit] & 0xC0 == 0x80:
        limit -= 1
    return data[:limit]
# %% [check]
assert encode("é", {}) == [195, 169]
assert encode("a<end>", {"<end>": 300}) == [97, 300]
assert encode("<end>", {}) == list(b"<end>"), "user text cannot inject a control token"
data = "a€b".encode()
assert truncate(data, 3) == b"a" and truncate(data, 4) == "a€".encode() and truncate(data, 99) == data
