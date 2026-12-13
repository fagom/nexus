# %% [lab] 30 | Schemas, validation and errors
# %%
from pydantic import BaseModel, Field, ValidationError
from typing import Literal

class Transfer(BaseModel):
    account: str = Field(pattern=r"^ACC-\d{4}$")
    amount: float = Field(gt=0, le=1000)
    currency: Literal["INR", "USD"] = "INR"

Transfer.model_json_schema()["properties"]["amount"]
# %% [task] A dispatcher that never crashes
# Write `dispatch(registry, name, args)` where `registry[name] = (Schema, function)`. Return
# `{"ok": True, "result": ...}` or `{"ok": False, "error": "..."}`. An unknown tool, invalid arguments and a
# failing function are all errors; the error for bad arguments must name the field.
# %% [starter]
def dispatch(registry, name, args):
    schema, fn = registry[name]
    return {"ok": True, "result": fn(**args)}
# %% [solution]
def dispatch(registry, name, args):
    if name not in registry:
        return {"ok": False, "error": f"unknown tool {name}"}
    schema, fn = registry[name]
    try:
        parsed = schema(**args)
    except ValidationError as e:
        return {"ok": False, "error": "; ".join(f"{x['loc'][0]}: {x['msg']}" for x in e.errors())}
    try:
        return {"ok": True, "result": fn(**parsed.model_dump())}
    except Exception as e:
        return {"ok": False, "error": str(e)}
# %% [check]
ran = []
def send(account, amount, currency):
    ran.append(amount)
    if account == "ACC-0000":
        raise RuntimeError("account closed")
    return "sent"
reg = {"transfer": (Transfer, send)}
assert dispatch(reg, "transfer", {"account": "ACC-1234", "amount": "50"}) == {"ok": True, "result": "sent"}
assert ran == [50.0], "Pass the validated values to the function"
r = dispatch(reg, "transfer", {"account": "ACC-1234", "amount": 5000})
assert not r["ok"] and "amount" in r["error"] and len(ran) == 1
assert "account closed" in dispatch(reg, "transfer", {"account": "ACC-0000", "amount": 1})["error"]
assert not dispatch(reg, "delete_all", {})["ok"]
