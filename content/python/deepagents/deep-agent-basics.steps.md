## 1
A plain agent loops between model and tools. A deep agent adds habits for long tasks: a todo list, a file system for notes and subagents for side work, built in as tools. The result is a LangGraph graph, so checkpointing and streaming work as usual.

## 2
`create_deep_agent(model=..., tools=[search], system_prompt=...)` puts your tools next to the built-in file and task tools. Give each a clear docstring. More tools mean more chances to choose wrongly, so add only what the task needs.

## 3
With `interrupt_on`, the run stops before that tool executes and waits for approve, edit or reject. It needs a checkpointer. Apply it to anything that leaves your system or cannot be undone, and keep the rest automatic, or people start approving without reading.
