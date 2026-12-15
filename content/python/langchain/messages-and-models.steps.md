## 1
The model is stateless, so each call sends the whole conversation again. A system message sets rules, human messages ask, AI messages answer and tool messages return results. The history grows with every turn, and so do cost and latency, so trim or summarise long chats.

## 2
`invoke` returns one reply, `batch` runs several inputs concurrently and `stream` yields pieces as they are generated, which makes a chat feel fast. Changing provider is mostly a different model object, though tool and output behaviour differ, so re-run your checks.

## 3
`reply.usage_metadata` gives input and output tokens. Output usually costs several times more. Log them with the model name and feature, and set `max_tokens` and a timeout. A loop that keeps growing its history can multiply a small bill many times over.
