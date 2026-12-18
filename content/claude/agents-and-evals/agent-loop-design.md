## The shape

```text
messages = [user task]
repeat:
    response = model(messages)
    if response did not ask for tools: stop (done)
    run the tools, append results
    if a guard trips: stop with its reason
```

## Choosing a loop

Prefer the simplest design that works. A single call, then a fixed workflow of calls with code-controlled branching, then an agent loop where the model picks the steps. Each step up adds capability and removes predictability.

## Guards

Count turns, tokens and repeated identical calls. Stop with a named reason so that logs and users can tell a finished run from a cut-off one.
