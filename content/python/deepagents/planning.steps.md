## 1
The agent lists steps such as search, compare, write, each with a status. Having the plan in state keeps it visible after many tool calls, when the original instruction is far back in the context. For a one-step question it only adds cost.

## 2
The model calls `write_todos` again with the whole list, moving items to in progress and completed, and can add steps it discovered. You can stream these changes to show progress to a person watching. Only the latest list is kept in state.

## 3
A check can refuse a final answer while any item is pending and send the agent back. But a tick only records what the model claimed. Verify outcomes that matter directly: that the file exists, the tests pass, the total adds up.
