## 1
After each node finishes, you receive the keys it changed, such as `{"search": {"notes": [...]}}`. A UI can show “searching”, then “writing”. It tells you about progress between steps and nothing while one long node is still running.

## 2
Inside a node, `writer = get_stream_writer()` lets you emit your own events, such as 3 of 10 files done, read with `stream_mode="custom"`. They are for display and are not stored in state. Several modes can be requested together as a list.

## 3
This yields the model's text in small pieces with metadata saying which node produced them, so you can show only the final answer's tokens. Handle the client disconnecting and errors arriving mid-stream, since part of the reply has already been shown.
