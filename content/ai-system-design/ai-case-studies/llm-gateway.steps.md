## 1
Without it, every team stores provider keys, handles limits and logs spending its own way, and nobody can say what the company pays or sends where. Ask which data may leave the country and how much added latency is acceptable.

## 2
An application asks for `chat-fast`, and the gateway maps it to a provider and model. Changing the mapping needs no release, but must be evaluated first. This also lets finance see spending by capability rather than by vendor.

## 3
After repeated errors, stop calling that provider for a while and use the fallback. Different models behave differently, so test prompts on the fallback in advance. Alert when fallback traffic rises, since quality and cost have probably changed.

## 4
A rule on the request's data class forces personal data to a model hosted in the permitted region, and refuses if none is available. Log the routing decision, so an auditor can see where each request went.

## 5
Each response reports tokens; multiply by price and attribute to team and feature. Warn at 80% of budget before blocking. Unattributed spend is where surprises hide, so require a team key. Show teams their own usage so they can act on it.

## 6
It is now on every request path, so run several copies, keep them stateless and let them work from the last known configuration. Keep its own added latency to a few milliseconds and stream responses straight through.

## 7
You learn the output size only afterwards. Reserve the maximum against the budget, then release the difference, so concurrent calls cannot overspend. Without this, many parallel calls can blow through a budget before any finishes.

## 8
A timeout on time to first token catches this. Do not retry everything at once, which makes the provider slower and doubles cost. Once it recovers, let traffic back gradually.
