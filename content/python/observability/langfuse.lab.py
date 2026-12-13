# %% [lab] 20 | Label your traces
# Start Langfuse first if you want to see these in its UI. The lab works without it.
# %%
import nexus_lab

tracing = nexus_lab.tracing()
model = nexus_lab.model(["Paris."])
with tracing.tracer.start_as_current_span("geography-question") as span:
    span.set_attribute("session.id", "lab-session-1")
    model.invoke("Capital of France?")
print(tracing.tree())
# %% [task] One root span per conversation turn
# Write `ask(model, question, session)`: open a span `"turn"` with `session.id` set, call the model inside
# it and return the answer text.
# %% [starter]
def ask(model, question, session):
    return model.invoke(question).content
# %% [solution]
def ask(model, question, session):
    with tracing.tracer.start_as_current_span("turn") as span:
        span.set_attribute("session.id", session)
        return model.invoke(question).content
# %% [check]
tracing.clear()
assert ask(nexus_lab.model(["ok"]), "q", "s-9") == "ok"
spans = tracing.spans()
root = next(s for s in spans if s.name == "turn")
assert root.attributes["session.id"] == "s-9"
kids = [s for s in spans if s.parent and s.parent.span_id == root.context.span_id]
assert kids, "The model call must happen inside the span, so it becomes its child"
