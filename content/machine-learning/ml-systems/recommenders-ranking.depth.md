## Decisions and trade-offs

- **Stages:** retrieve cheaply, rank expensively.
- **Objective:** clicks are plentiful and shallow; combine with longer-term signals.
- **Exploration** costs some engagement now to learn.

## How it fails

Feedback loops narrow what people see and bury new items. Position bias looks like relevance. Cold-start users and items get nothing useful. Optimising engagement rewards the worst content.

## In production

Keep a fallback of popular items, apply eligibility and safety filters after ranking, log what was shown and in which position, and run long holdouts to see effects short tests miss.
