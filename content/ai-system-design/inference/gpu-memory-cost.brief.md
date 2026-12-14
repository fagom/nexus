### What this is about
"How many GPUs, and what does it cost?" is a standard design-interview question. You work it out from model size to price per million tokens. All prices and speeds are invented.

### What you need to know
- Weights in GB `= billions of parameters × bytes per parameter` (70B at 2 bytes is 140 GB).
- The KV cache needs memory too, and only part of a GPU (`usable`) should be filled.
- Price per million tokens `= hourly cost ÷ tokens actually produced per hour × 1,000,000`.
- **Utilisation** is the share of capacity in use; idle GPUs still cost money.

### What you'll do
Run the first cell for two weight sizes, then do both tasks.

## Task 1
Write `gpus_needed(params_b, bytes_per, kv_gb, gpu_gb=80, usable=0.9)`: whole GPUs needed to hold weights plus `kv_gb` (round up).

Write `cost_per_million(gpus, gpu_hour_price, tokens_per_second, utilisation)`. `tokens_per_second` is for the whole deployment at full load.

**Example:** 2 GPUs at 3.6 an hour, 1,000 tokens a second: 2.0 per million when fully used, 4.0 at half.

## Task 2
Write `gpus(peak_tokens_per_s, per_gpu, utilisation, spares)`: size the fleet so that at peak each GPU runs at no more than `utilisation`, then add `spares` for failures.

**Return** a whole number. Raise `ValueError` if `per_gpu` is not positive or `utilisation` is not above 0 and at most 1.
