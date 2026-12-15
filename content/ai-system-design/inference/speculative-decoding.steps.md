## 1
To produce one token the GPU streams every weight from memory, and the arithmetic units wait. Scoring several tokens in the same pass costs little extra, which is the opening.

## 2
The draft might be a model fifty times smaller, or extra heads on the main model. For predictable text, such as code, its guesses are often right. What matters is that guessing is much cheaper than verifying one token at a time.

## 3
If four tokens are proposed and the third is wrong, you keep two, take the large model's choice for the third and discard the fourth. One pass produced three tokens.

## 4
A guess is accepted with a probability based on how both models rate it, so sampling behaves as before. Quality is not traded away; only the time changes.

## 5
Track accepted tokens per pass. At 1.1 the overhead is not worth it; at 3 it is a large saving. Turn it off under heavy load or for creative text.
