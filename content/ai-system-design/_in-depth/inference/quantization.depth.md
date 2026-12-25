## Decisions and trade-offs

- **Bits:** 8-bit is usually close to the original; 4-bit saves more and risks quality.
- **After training or during:** post-training is cheap; training for it recovers accuracy.
- **Weights only or also activations.**

## How it fails

Average benchmarks look fine while one language or a rare skill degrades. A format the runtime does not accelerate runs slower. Outliers clipped badly produce nonsense in some layers.

## In production

Compare the quantised model with the original on your own evaluation, including the hard slices, and measure real speed on the target hardware. Version the quantisation settings with the model and keep the original for fallback.
