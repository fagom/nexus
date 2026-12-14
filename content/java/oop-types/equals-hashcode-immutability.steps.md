## 1
A `HashSet` of a million users does not compare the one you are looking for with all of them. It calls `hashCode`, spreads the bits and jumps to one bucket. A good hash leaves only one or two candidates there. A method returning a constant is legal but puts everything in one bucket.

## 2
Within the bucket, `equals` settles identity. The contract is: equal objects must return equal hash codes, while unequal objects may collide. Override both or neither. Records do this for you from all components, which is why they make good keys. Use `Objects.hash` or the same fields in both methods.

## 3
Put a `Point` with x = 1 in a set, then set x = 2. The set still holds it in the bucket chosen for x = 1, so `contains` looks elsewhere and returns false, and `remove` fails too. Make key fields `final`, and copy mutable inputs so a caller cannot change them later.
