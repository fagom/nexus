## The loop

You type a request. Claude Code sends the conversation and the list of available tools to the model. If the reply contains tool calls (read a file, edit a file, run a command), Claude Code performs them, appends the results to the conversation and calls the model again. When a reply has no tool calls, that text is the answer.

## Errors are results

A missing file, a failing command or a denied permission is returned to the model as a tool result marked as an error. The model reads it and tries something else.

## Sessions

`claude` starts an interactive session. `claude -p "question"` prints the answer and exits, which suits scripts and pipes. `claude --continue` resumes the latest session in the directory, `claude --resume` picks one, and `-n <name>` names a session.
