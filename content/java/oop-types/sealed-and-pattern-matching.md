## Sealed hierarchies

`sealed` restricts implementers to those listed in `permits` (or those in the same file). Each must be `final`, `sealed` or `non-sealed`; records are implicitly final. This is the Java form of a tagged union.

## Pattern matching

`if (shape instanceof Circle c && c.radius() > 0)` binds `c`. In a switch, record patterns can nest: `case Line(Point(var x1, var y1), Point(var x2, var y2)) ->`. Guards with `when` refine a case. A `null` value throws unless there is a `case null`.

## Decisions and trade-offs

- **Result types or exceptions?** A sealed `Result` makes expected failures (validation, not found) part of the signature and forces handling. Exceptions suit unexpected failures that should travel up. Mixing both without a rule confuses callers.
- **Sealed or open?** Seal what you own and want handled completely. Leave open what other teams extend.

## How it fails

- A `default` branch in a switch over a sealed type silently swallows new cases.
- Old compiled code meeting a new permitted type throws `MatchException`; rebuild and redeploy consumers together with the library.
- Deserialisers need to be told the subtypes, usually with a type field. Trusting a class name from the payload is a remote code execution risk.

## In production

State machines benefit most: model `Pending`, `Charged(receipt)` and `Rejected(reason)` as records, so impossible combinations, such as a receipt on a rejected payment, cannot be built. Log the variant name in metrics to see the distribution of outcomes.
