## Real costs and memory

Fixing one element and scanning the rest is `O(n²)` for three, which is fine for thousands and not for millions. Duplicate handling is where bugs hide, and sums can overflow.

## Where it is used

Mostly an interview form of a general idea: reduce a search over combinations by sorting and discarding. Real matching at scale uses indexes or hashing.
