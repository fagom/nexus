# %% [task] Harder: figures must come from the source
# Write `unsupported_numbers(answer, sources)`: return the numbers in the answer that appear in no
# source, in order. `1,200` equals `1200`, and citation markers such as `[2]` are not numbers.
# %% [starter]
import re

def unsupported_numbers(answer, sources):
    return [n for n in re.findall(r"\d+", answer) if n not in " ".join(sources)]
# %% [solution]
import re

def unsupported_numbers(answer, sources):
    def numbers(text):
        text = re.sub(r"\[\d+\]", " ", text)
        return [n.replace(",", "") for n in re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", text)]
    known = {n for s in sources for n in numbers(s)}
    return [n for n in numbers(answer) if n not in known]
# %% [check]
src = ["Revenue was 1,200 units, up 4.5 percent.", "Founded in 2019."]
assert unsupported_numbers("1200 units [1], up 4.5% since 2019 [2].", src) == []
assert unsupported_numbers("About 120 units, up 4 percent, 2019.", src) == ["120", "4"], "no substring matches"
assert unsupported_numbers("None.", []) == []
