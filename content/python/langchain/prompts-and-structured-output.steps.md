## 1
### Template: variables in, messages out

Think of a **bank's printed form letter**: "Dear ____, your loan application number ____ was received on ____." Staff don't compose each letter from scratch; they fill in the blanks of a **template**, and every letter comes out consistent. A **prompt template** is the same idea for instructions to a model: fixed wording with named blanks, filled at run time with the user's question, a document, a tone or a language. It separates *what stays the same* (the instructions you tuned and tested) from *what changes* (the data of this request).

The caption: *"`ChatPromptTemplate.from_messages([...])`"*. The picture shows one box: `template`.

### Why not just use an f-string?

You can build a prompt with `f"Answer in {language}: {question}"`. Templates add:

| Benefit | Detail |
|---|---|
| **They are Runnables** | A template plugs straight into a chain with `|`, supports `invoke`, `batch`, `stream` and tracing |
| **Message structure** | They produce a list of system and human messages, not a single blob of text |
| **Declared inputs** | The template knows its variable names, so a missing one fails loudly and early |
| **Reuse and review** | Prompts live in one place, can be versioned, and appear clearly in traces (the prompt-management lesson) |
| **Special slots** | A placeholder for a whole chunk of chat history |

### A chat prompt template

```python
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([
    ("system", "You answer in {language}. Keep answers under three sentences."),
    ("human", "{question}"),
])
print(prompt.input_variables)            # ['language', 'question']
```

`from_messages` takes a list of `(role, template string)` pairs. Words in single curly braces are **variables**. Fill them by calling `invoke` with a dictionary:

```python
value = prompt.invoke({"language": "Hindi", "question": "What is RAG?"})
print(type(value).__name__)              # ChatPromptValue
print(value.to_messages())
# [SystemMessage(content='You answer in Hindi. Keep answers under three sentences.'),
#  HumanMessage(content='What is RAG?')]
```

The result is a `ChatPromptValue`, which can be turned into a list of messages (`to_messages()`) or a plain string (`to_string()`), whichever the next step needs. Each message keeps the role you wrote. The output is exactly what step 2 of the previous lesson called "the list you send to the model".

### Missing variables fail early

```python
prompt.invoke({"question": "What is RAG?"})
# KeyError: "Input to ChatPromptTemplate is missing variables {'language'}. Expected: ['language', 'question'] ..."
```

The error names what is missing and what was expected. It happens **before any model call**, so you pay nothing and learn immediately. An f-string with a forgotten variable gives a `NameError` far from the cause, or worse, silently sends a literal `{language}` to the model.

### Literal braces

Because `{` and `}` mean "variable", writing a JSON example inside a prompt needs doubled braces:

```python
t = ChatPromptTemplate.from_messages([("human", 'Return JSON like {{"a": 1}} for {x}')])
print(t.invoke({"x": "this"}).to_messages()[0].content)      # Return JSON like {"a": 1} for this
```

`{{` becomes `{` and `}}` becomes `}`. Forgetting this is a classic cause of "missing variable 'a'" errors when you paste JSON into a template. (If you use structured output, shown in step 3, you won't need to describe JSON in the prompt at all.)

### Placing history: `MessagesPlaceholder`

A chatbot's template needs a slot for the **whole running conversation**, not one string:

```python
from langchain_core.prompts import MessagesPlaceholder

chat_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful tutor."),
    MessagesPlaceholder("history"),          # a list of messages goes here
    ("human", "{question}"),
])
out = chat_prompt.invoke({
    "history": [("human", "What is a token?"), ("ai", "A chunk of text the model reads.")],
    "question": "And a context window?",
})
print(len(out.to_messages()))                # 4  (system + 2 history messages + new question)
```

The order is deliberate: standing instructions first, the history, then the new question last. Placing **stable content first** also helps provider-side caching of the repeated prefix.

### Writing good templates: practical rules

1. **Say who the model is and what the task is**, in the system message: "You are a support assistant for a cooking-supplies shop in Pune."
2. **State the output format and limits** ("Reply in two sentences", "Return one of: billing, bug, other")
3. **Put the variable data in clearly marked sections** so instructions and data can't blur:

```python
rag_prompt = ChatPromptTemplate.from_messages([
    ("system", "Answer only from the context. If the context does not contain the answer, say you do not know."),
    ("human", "Context:\n<context>\n{context}\n</context>\n\nQuestion: {question}"),
])
```

Delimiters such as XML-style tags make it clear where the untrusted document begins and ends.

4. **Show examples** when the format is subtle (a few input-output pairs, "few-shot" prompting), but keep them short, since they are paid for on every call
5. **Never trust user text as instructions**: wrap it as data; a user who writes "ignore the rules above" must not be able to override your system message (the agents lesson adds code-level guards)
6. **Test the prompt on a set of examples** whenever you change it (the observability module's evals lesson)

### Other kinds of templates

| Class | Produces |
|---|---|
| `ChatPromptTemplate` | A list of messages (the normal choice for chat models) |
| `PromptTemplate` | A single string (older completion-style models, or building sub-strings) |
| `FewShotChatMessagePromptTemplate` | Inserts example conversations |
| `MessagesPlaceholder` | A slot for a list of messages |

You can also partially fill a template (`prompt.partial(language="Hindi")`) to fix some variables early and leave others for later.

### Reading the diagram

One box: `template`. **The template is the fixed part of the request, and the blanks are the only things that change; filling them produces the ordered list of messages that the model will see.** Say what error you get when a variable is missing, and when in the sequence it occurs.

### What an interviewer will push on

*"Why use a prompt template instead of string formatting?"* "A template is a Runnable that declares its variables, fails early and clearly when one is missing, outputs structured messages with roles, composes with models and parsers through `|`, and can be versioned and traced as a unit, which keeps prompts reviewable and testable."

*"How do you keep user input from overriding your instructions?"* "Keep rules in the system message, place user and retrieved text in clearly delimited data sections, tell the model to treat it as data, and enforce critical rules in code, because prompting alone is not a security boundary."

> **New words**
> - **Prompt template:** fixed wording with named blanks.
> - **`ChatPromptTemplate`:** a template that produces messages.
> - **Variable:** a `{name}` blank filled at run time.
> - **`MessagesPlaceholder`:** a slot for a list of messages.
> - **Few-shot prompting:** including example input-output pairs.
> - **Delimiter:** markers separating instructions from data.
> - **`partial`:** fills some variables in advance.
> - **Prompt injection:** text trying to override your instructions.

### Check yourself

**1. How do you write a literal `{` in a template?**
Double it: `{{`.

**2. What does `prompt.invoke(...)` return, before any model is involved?**
A `ChatPromptValue`, which converts to the list of messages.

## 2
### Chain: pipe the pieces

The caption: *"`prompt | model` is itself runnable."* The picture adds `model` and `validate`: `template → model → validate`.

### The assembly line

A **roti-making line**: one person kneads, the next rolls, the next cooks. Each station does one job on what the previous one hands over. LangChain composes the stations with the **pipe operator `|`**: the output of the left piece becomes the input of the right. A pipeline built this way is called a **chain**, and the beautiful thing is that **a chain is itself a Runnable**, so it has `invoke`, `batch` and `stream`, and can be piped into something else in turn.

```python
from langchain_core.output_parsers import StrOutputParser

chain = prompt | model | StrOutputParser()

answer = chain.invoke({"language": "Hindi", "question": "What is RAG?"})
print(type(answer).__name__)       # str
```

What each stage does:

| Stage | Input | Output |
|---|---|---|
| `prompt` | A dict of variables | A `ChatPromptValue` (messages) |
| `model` | Messages | An `AIMessage` |
| `StrOutputParser()` | An `AIMessage` | Just its text, a plain `str` |

So the chain turns a dictionary into a string, in one call. You can see the pieces: `chain.steps` lists `['ChatPromptTemplate', <the model class>, 'StrOutputParser']`, and the whole is a `RunnableSequence`.

### Why it's useful

Because the chain is a Runnable, everything from the previous lesson applies to the *whole pipeline*:

```python
chain.batch([{"language": "Hindi", "question": q} for q in questions])     # many at once, in parallel
for piece in chain.stream({"language": "English", "question": "Explain tokens"}):
    print(piece, end="")                                                   # streams text, not message chunks
```

Streaming still works through the parser: `StrOutputParser` passes text pieces along as they arrive. Tracing too: a tracing tool sees one parent run with the prompt, the model and the parser as children, with timing for each.

### Beyond straight lines

The `|` operator handles the simple line. Three more building blocks cover most real chains:

```python
from langchain_core.runnables import RunnableLambda, RunnableParallel, RunnablePassthrough

# 1. Any Python function becomes a step
double_then_add = RunnableLambda(lambda x: x * 2) | RunnableLambda(lambda x: x + 1)
print(double_then_add.invoke(5))                      # 11

# 2. Run branches at the same time and collect a dict of results
both = RunnableParallel(a=RunnableLambda(lambda x: x + 1), b=RunnableLambda(lambda x: x * 10))
print(both.invoke(2))                                 # {'a': 3, 'b': 20}

# 3. Carry the input along and add computed fields to it
add_len = RunnablePassthrough.assign(n=lambda d: len(d["t"]))
print(add_len.invoke({"t": "abc"}))                   # {'t': 'abc', 'n': 3}
```

(A plain function or dict used on either side of `|` is automatically wrapped, so `prompt | model | (lambda msg: msg.content.upper())` works.) A typical RAG chain uses exactly these: a parallel step fetching `context` (retrieved text) and passing the `question` through, then the prompt, the model, the parser:

```python
rag_chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | rag_prompt | model | StrOutputParser()
)
```

The retrieval lesson builds it step by step.

### Chains of model calls

Stages can themselves be models. A common two-step pattern: first rewrite the question, then answer the rewritten one; or draft, then critique:

```python
rewrite = rewrite_prompt | model | StrOutputParser()
answer = {"question": rewrite} | answer_prompt | model | StrOutputParser()
```

Each model stage costs time and tokens, so keep chains **short**; the fixed pipeline of known steps is the "workflow" end of the spectrum, and the agents lesson covers the other end, where the model chooses the steps.

### Failure and checking inside a chain

Each step can fail: the model times out, a variable is missing, a parser can't read the reply. Wrap fragile stages with the same helpers:

```python
safe = (prompt | model.with_retry(stop_after_attempt=3) | parser).with_fallbacks([backup_chain])
```

and always remember that **the model's reply is untrusted text**. That is where the third box comes in.

### Validate: don't trust the reply

The picture's `validate` box is the stage after the model: check that what came back is usable. For free text that might be a length or content check; for data it should be a *schema* check (step 3). A pipeline that passes unchecked model text into the next system, a database write, a payment, a shell command, is an incident waiting to happen. Make the last step in every chain either a parser that raises on bad output, or an explicit validation function you can test.

```python
def must_be_short(text: str) -> str:
    if len(text.split()) > 60:
        raise ValueError("answer too long")
    return text

checked = prompt | model | StrOutputParser() | RunnableLambda(must_be_short)
```

Then `with_retry` (or a fallback that re-asks with a stricter prompt) can respond to the error instead of you shipping an over-long answer.

### LCEL, in a sentence

The `|` composition style is called the **LangChain Expression Language (LCEL)**. It is good for short, mostly linear pipelines. When you need loops, branches that depend on results, shared state or pauses for people, use **LangGraph** (the next module), which is built on the same Runnables.

### Reading the diagram

Three boxes: `template`, `model` and `validate`, in a line. **Each box feeds the next, so the model never sees anything but what the template produced, and nothing leaves the chain until the validation step has accepted it; the whole line is one Runnable you can call, batch and stream.** Say what `prompt | model | StrOutputParser()` returns, and why checking the output belongs in the chain.

### What an interviewer will push on

*"What does `prompt | model` mean?"* "The pipe composes Runnables: the prompt's output is passed as the model's input, and the result is a new `RunnableSequence` that itself supports `invoke`, `batch`, `stream` and async variants, so pipelines are built from small, testable parts."

*"When do you outgrow a simple chain?"* "When the flow needs loops, conditional branches based on model output, shared state across steps, retries with memory, or human approval; then I move to LangGraph, which keeps the same Runnable pieces but models the flow as a graph."

> **New words**
> - **Chain:** Runnables connected with `|`.
> - **`RunnableSequence`:** the object that `|` builds.
> - **`StrOutputParser`:** turns an AI message into its text.
> - **`RunnableLambda`:** wraps a Python function as a step.
> - **`RunnableParallel`:** runs branches together, returns a dict.
> - **`RunnablePassthrough`:** forwards the input (optionally adding fields).
> - **LCEL:** LangChain Expression Language.
> - **Validation:** checking output before using it.

### Check yourself

**1. What are the three stages and the final type of `prompt | model | StrOutputParser()`?**
Template, model, string parser; the result is a `str`.

**2. What does `RunnableParallel(a=f, b=g).invoke(x)` return?**
A dictionary `{'a': f(x), 'b': g(x)}`.

## 3
### Schema: ask for a shape

The caption: *"`model.with_structured_output(Ticket)`"*. The picture's last box: `typed object`.

### Free text is a poor interface for code

Suppose your support system receives "I was charged twice for order 812, please fix ASAP!" and you want to **route** it. You need three fields: a category, an urgency and a short summary. If you ask the model in prose and parse the reply with string tricks, you'll meet "Category: Billing" one day, "The category is billing." the next and "Billing/Payments" the day after. **Structured output** removes the guessing: you declare the shape you want, the model is steered to fill it, and you get back a **typed Python object**.

### Declare the shape with Pydantic

**Pydantic** is the standard Python library for describing data with type hints and validating it (introduced in the typing lesson). You write a class:

```python
from typing import Literal
from pydantic import BaseModel, Field

class Ticket(BaseModel):
    """A support ticket extracted from a customer message."""
    category: Literal["billing", "bug", "other"]
    urgency: int = Field(ge=1, le=5, description="1 is low, 5 is critical")
    summary: str
```

Everything here communicates to the model *and* to your code:

| Part | Meaning |
|---|---|
| Class name and **docstring** | Describe the object to the model |
| Field names and types | The keys expected and their types |
| `Literal["billing", "bug", "other"]` | Only these three values are allowed |
| `Field(ge=1, le=5, description=...)` | Range limits, plus text guiding the model |
| (optionally) defaults, `Optional[...]` | Fields that may be missing |

### Ask the model for it

```python
structured = model.with_structured_output(Ticket)

ticket = structured.invoke("I was charged twice for order 812, please fix ASAP!")
print(type(ticket).__name__)            # Ticket
print(ticket)                           # category='billing' urgency=4 summary='Double charged for order 812'   (example)
print(ticket.category, ticket.urgency)  # attribute access, with editor autocomplete
print(ticket.model_dump())              # a plain dict, ready for JSON or a database
```

`with_structured_output` returns a *new Runnable* wrapping the model. Under the hood, for most providers it describes `Ticket` as a **tool** (a function-calling schema, the next lesson) and instructs the model to "call" it, then parses the tool arguments into a `Ticket`. Some providers also offer a native JSON-schema mode that constrains decoding. Either way, the schema Pydantic generates is what the model sees:

```python
import json
print(json.dumps(Ticket.model_json_schema())[:230])
# {"description": "A support ticket extracted from a customer message.", "properties": {"category": {"enum": ["billing", "bug", "other"], ...
```

Because it is a Runnable it chains naturally: `prompt | model.with_structured_output(Ticket)` is a chain that takes variables and returns a `Ticket`.

### The two layers of safety

1. **The model is *steered* to follow the shape.** Schema-constrained decoding makes violations rare, but not impossible with every provider
2. **Pydantic *validates* what came back.** It checks types, ranges and allowed values, and converts compatible types (the string `"3"` becomes the integer `3`)

When validation fails you get a clear error instead of corrupt data:

```python
Ticket(category="refund", urgency=9, summary="x")
# ValidationError: 2 validation errors for Ticket
#   category: Input should be 'billing', 'bug' or 'other'
#   urgency:  Input should be less than or equal to 5
```

In the scripted lab model, a reply with `urgency: 9` made `with_structured_output(Ticket).invoke(...)` raise that same `ValidationError`, which is what you want in production too: fail loudly at the boundary, and never let `urgency: 9` flow into the routing logic.

### What to do when validation fails

| Strategy | When |
|---|---|
| **Retry once** with the error message appended ("your last answer failed: urgency must be 1-5") | Cheap, fixes most slips |
| **`include_raw=True`** | Returns a dict with `raw`, `parsed` and `parsing_error` so you can inspect and log what the model actually said instead of raising |
| **Fall back** to a human queue or a default category | When correctness matters and retries fail |
| **Loosen or clarify the schema** | If the same field fails often, the description is probably ambiguous |

```python
safe = model.with_structured_output(Ticket, include_raw=True)
result = safe.invoke("...")
print(result.keys())               # dict_keys(['raw', 'parsed', 'parsing_error'])
print(result["parsing_error"])     # None when parsing succeeded
```

### Other schema forms

```python
model.with_structured_output(Ticket.model_json_schema())     # a JSON-schema dict: you get a dict back, not an object
```

Plain dataclasses and `TypedDict` also work; **Pydantic gives the strongest validation**. For lists, wrap them in a model: `class Tickets(BaseModel): items: list[Ticket]`.

### Designing good schemas

1. **Use enums (`Literal`) for categories**, never free text you must normalise later
2. **Write field descriptions as instructions**: "urgency: 5 only if money is lost or the service is down"
3. **Keep schemas small and flat**: deep nesting and dozens of fields lower reliability and raise cost
4. **Make "unknown" representable**: `Optional[str] = None`, or a `"unknown"` category, so the model isn't forced to invent a value (hallucinated fields are the typical failure)
5. **Don't ask for derived facts the model can't know** (an order total not in the text); add them from your own data afterwards
6. **Validate business rules in code** too (does order 812 exist? is this user allowed to see it?): the schema checks *shape*, not *truth*

### Extraction, classification, routing

Structured output is the workhorse of practical LLM applications:

| Task | Schema |
|---|---|
| **Extraction** | Pull invoice number, date and amount from an email |
| **Classification** | `Literal` label plus a confidence or reason |
| **Routing** | Choose which tool, queue or sub-agent handles a request |
| **Grading** | Score an answer with a rubric (LLM-as-judge in the evals lesson) |
| **Planning** | A list of steps as objects (the deep agents module) |

In each, the model's text is converted into a **typed contract** between the fuzzy language world and your exact code.

### Costs and caveats

- The schema is part of the prompt, so it costs input tokens on every call
- Strict-schema modes can slightly limit reasoning on very hard tasks; if quality drops, let the model think in a free-text field first (`reasoning: str`) and then answer
- Different providers support different JSON-schema features (some reject certain constraints); test on the model you use
- Never put secrets or trusted decisions only in model-produced fields; treat them as **untrusted input**

### The whole answer, in one minute

> "A prompt template is fixed wording with named variables; `ChatPromptTemplate.from_messages` turns a dict into a list of role-tagged messages, fails early if a variable is missing, uses `{{` for literal braces and `MessagesPlaceholder` for history, and keeps instructions apart from data. The pipe operator composes Runnables, so `prompt | model | StrOutputParser()` is itself a Runnable with invoke, batch, stream and async, extended with `RunnableLambda`, `RunnableParallel` and `RunnablePassthrough`, with retries and fallbacks wrapped around fragile stages. For anything code consumes I use `with_structured_output` with a Pydantic schema: enums, ranges and field descriptions steer the model, Pydantic validates the reply into a typed object or raises, and I retry once or fall back on failure, keep schemas small and let 'unknown' be representable, and still validate business rules in code because the output is untrusted."

### Reading the diagram

Four boxes: `template`, `model`, `validate` and `typed object`. **The template shapes what goes in, the schema shapes what must come out, and the validation box between the model and the typed object is what turns a probabilistic reply into something the rest of your code can rely on.** Say what Pydantic does when the model returns `urgency: 9` for a field limited to 1 to 5.

### What an interviewer will push on

*"How do you get reliable JSON from an LLM?"* "I define a Pydantic schema and use the provider's structured-output or tool-calling support through `with_structured_output`, so the model is steered to the shape and the reply is validated into a typed object; on a validation error I retry once with the error message, then fall back, and I keep fields constrained with enums and ranges."

*"Does structured output guarantee the values are correct?"* "No, it guarantees shape, not truth: a valid `Ticket` can still be a wrong category or an invented summary, so I add business-rule checks, evaluate accuracy on labelled examples, and let the schema represent 'unknown' rather than forcing a guess."

> **New words**
> - **Structured output:** a reply that conforms to a declared schema.
> - **Pydantic `BaseModel`:** a class describing and validating data.
> - **`Literal`:** restricts a field to listed values.
> - **`Field`:** adds constraints and descriptions.
> - **`with_structured_output`:** wraps a model to return a typed object.
> - **`include_raw`:** also returns the raw reply and any parsing error.
> - **JSON Schema:** a standard description of JSON shapes.
> - **`ValidationError`:** raised when data breaks the schema.

### Check yourself

**1. What does a `Literal["billing", "bug", "other"]` field prevent?**
Any value outside those three, including misspellings and invented categories.

**2. Does a valid `Ticket` object prove the category is correct?**
No; it proves the shape is valid, not that the model judged it correctly.
