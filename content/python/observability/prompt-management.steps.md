## 1
A saved prompt cannot be edited; a change creates version 4 beside version 3. So every trace can record which version produced it, and an old result can be explained and reproduced. Rolling back means choosing the earlier version, not retyping it from memory.

## 2
The application requests the prompt labelled `production` and receives whichever version holds the label. Moving the label releases a new one without a deploy. Cache it with a fallback in code, so the app still works if the prompt service is down.

## 3
Because traces carry the version, you can compare average score, tokens and latency of versions 3 and 4. Test offline first, then give the new one a small share of traffic. Treat a prompt release like a code release, with a way back.
