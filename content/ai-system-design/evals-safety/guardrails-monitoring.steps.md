## 1
The model follows instructions imperfectly and can be manipulated, so safety cannot rest on the system prompt. Put checks around it, in code and smaller models, that behave predictably.

## 2
Cap input length, rate limit per user and detect obvious attacks. Redact card numbers or IDs before they reach a third-party model or your logs. No filter catches every injection. Run the cheap checks first and the model-based ones only if needed.

## 3
Validate JSON against a schema, scan for keys and personal data and classify for harmful content. With streaming, check in chunks and be ready to stop mid-answer. Return a helpful message when blocking, not a bare error.

## 4
A rising block rate may be an attack or a bad filter. Track time to first token, tokens per request and user thumbs, and read a random sample of conversations weekly. Set alerts on sudden changes rather than fixed values alone.

## 5
A medical term blocked as inappropriate frustrates real users. Measure false positives on your traffic. If the safety model is down, a children's product should refuse; an internal tool may continue.
