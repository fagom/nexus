## 1
For example `{"name": "researcher", "description": "Finds and cites sources", "system_prompt": "...", "tools": [search]}`. The parent reads the description to decide when to delegate, so say what it is for. Give each only the tools its job needs.

## 2
The parent calls `task` with the subagent's name and a written brief. The subagent sees that text, not the parent's conversation, so include the goal, constraints and the form of answer wanted. A one-line brief is the usual reason for useless results.

## 3
The subagent may read twenty documents, yet the parent receives one summary. That keeps its context focused and cheap. The cost is that details are lost and cannot be checked unless you ask for quotes or have them saved to files.
