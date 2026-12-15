## 1
`usage_metadata` shows input, output and cached tokens per call. Sum them per request, not just per call, because an agent may make ten calls for one question. Attribute them to a feature and user so you know where the money goes.

## 2
Cost is tokens divided by a million times the price, separately for input and output. With illustrative prices of $2 and $10, 5,000 input and 500 output tokens cost 1.5 cents. Keep the table in one file with the date checked.

## 3
If one step sends 40,000 tokens of history and the others send 2,000, shortening the others is wasted effort. Typical wins are trimming context, prompt caching, a smaller model for easy steps and running independent calls in parallel. Measure quality after each change.
