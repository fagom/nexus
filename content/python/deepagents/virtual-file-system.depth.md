## Files as context management

A long task produces more material than fits usefully in a prompt. Writing it to files and reading back only what is needed keeps the conversation small. In the default backend the files live in the agent's state, not on your disk, and last as long as the thread.

## Backends

State storage is temporary and safe. A store-backed or composite backend can persist chosen paths, such as `/memories/`, across threads. A filesystem backend touches real files and needs the same care as any program with write access: a root directory it cannot leave.

## Worked example: seeding inputs, collecting outputs

```python
from deepagents.backends.utils import create_file_data

def run_review(agent, documents: dict[str, str]):
    files = {f"/input/{name}": create_file_data(text) for name, text in documents.items()}
    result = agent.invoke({
        "messages": [("human", "Summarise the files in /input into /output/summary.md")],
        "files": files,
    })
    out = result["files"].get("/output/summary.md")
    if out is None:
        raise RuntimeError("the agent did not produce a summary")
    return out["content"]
```

Inputs are placed where the prompt says to look, and the output path is checked. The exact shape of the stored content has changed between versions of the library, so pin it and confirm with a test.

## Decisions and trade-offs

- **State, store or disk?** Choose the least persistent option that works.
- **Many small files or a few large ones?** Small files are cheaper to reread selectively.
- **Persistent memory** helps across sessions and can preserve mistakes or injected text for ever.

## How it fails

- Real filesystem access without a root, exposing secrets.
- State growing large, slowing every checkpoint.
- Stale notes trusted over newer information.
- One user's files visible to another through a shared namespace.

## In production

Namespace persistent storage by user on the server side. Set limits on file size and count. Treat file content, including the agent's own earlier notes, as untrusted when it derives from outside sources. Provide a way to inspect and delete what has been remembered.

## Debugging it

When an agent "cannot find" its own notes, list the files and compare paths. Relative and absolute forms of one name, or a different backend for one prefix, explain most of it. When it overwrites useful work, look for a single catch-all file name used for everything. When the context still grows quickly despite files, check whether it is reading whole large files back instead of searching them or reading a range.

## Testing it

Seed known input files, run, then assert on the outputs: which files exist, what they contain, and that nothing outside the intended area changed. Test path handling directly with traversal attempts and symbolic links if a real disk backs it, and test what happens at the size limit.

## Choosing what persists

Scratch files can live only in the run's state. Anything a later session should see needs a durable backend, with an owner, a namespace per user or tenant, a size quota and a deletion rule. A real disk backend gives the agent real power over real files, so confine it to a directory, keep secrets out of it, and prefer a sandbox. Files written from web content are untrusted input when read back: an instruction stored in a note is still just text someone else wrote.

## Interview follow-ups

**Why files instead of a longer context?** They cost nothing until read, can be read in parts, and survive summarising.

**What is the risk of shared memory files?** One poisoned or mistaken entry affects every later run. Restrict who can write and keep a history.

**How do parallel subagents avoid collisions?** Give each its own directory and have the parent merge, or make writes conditional on the version read.

## Under load

Files held in state are saved with every checkpoint, so large outputs make each step slower and the store bigger. Move big artefacts to object storage and keep a path and a short description in state. Set limits on file size, file count and total size per run, and return a clear error at the limit. Clean up scratch space when a run ends. If several runs share a durable area, two can overwrite each other: write to unique names, or check that the version you read is still current before replacing it.

## Failure to plan for

The backend is unavailable in the middle of a run. A write that fails must be reported to the agent, never swallowed, or it will carry on believing its notes are saved.

## Check yourself

Decide where each of these belongs and who may read it: raw search results, a draft report, a user's preferred format, an API key. The last one belongs in none of them: a tool should hold it and use it without ever showing it to the model.
