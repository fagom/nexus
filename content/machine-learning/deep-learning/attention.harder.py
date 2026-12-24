# %% [task] Harder: padding and huge scores
# Write `attention_weights(scores, lengths)`: `scores` has shape `(batch, q, k)`; keys at positions at or
# beyond a row's length get zero weight. Softmax must not overflow for scores around 1000.
# %% [starter]
import numpy as np

def attention_weights(scores, lengths):
    e = np.exp(scores)
    return e / e.sum(axis=-1, keepdims=True)
# %% [solution]
import numpy as np

def attention_weights(scores, lengths):
    mask = np.arange(scores.shape[-1])[None, :] < np.asarray(lengths)[:, None]
    s = np.where(mask[:, None, :], scores, -np.inf)
    s = s - s.max(axis=-1, keepdims=True)
    e = np.exp(s)
    return e / e.sum(axis=-1, keepdims=True)
# %% [check]
import numpy as np
rng = np.random.default_rng(0)
s = rng.normal(size=(2, 3, 4)) + 1000
w = attention_weights(s, [4, 2])
assert np.isfinite(w).all()
np.testing.assert_allclose(w.sum(-1), 1)
assert (w[1, :, 2:] == 0).all() and (w[0] > 0).all()
