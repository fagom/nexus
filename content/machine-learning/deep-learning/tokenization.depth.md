## Decisions and trade-offs

- **Vocabulary size:** larger shortens sequences and enlarges the model's tables.
- **Byte-level fallback** handles anything, at many tokens for unfamiliar text.
- **Changing tokenizers** means retraining.

## How it fails

Cost estimates based on word counts are wrong, especially for code and non-English text, which can need several times more tokens. Cutting a string by characters splits a token or a multi-byte character. Special token strings in user input are interpreted as control markers. A mismatched tokenizer gives garbage with no error.

## In production

Count tokens with the model's own tokenizer for limits and billing. Escape or reject reserved tokens from users. Truncate on token boundaries and decide what to keep, often the beginning and the most recent part. Test with the languages your users write.
