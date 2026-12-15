## 1
A random UUID lands anywhere in the index, so pages all over it must be in memory and split often. A central counter adds a network call to every insert.

## 2
With 41 bits of milliseconds, 10 for the machine and 12 for the sequence, one generator makes about 4 million IDs a second for some 69 years from the chosen start.

## 3
Two generators with the same machine ID would produce identical IDs, so the lease matters. It can be a row in a database or a coordination service entry.

## 4
Waiting a few milliseconds is fine for small jumps; a large jump should raise an alert. Without the check, duplicate keys appear rarely and are very hard to explain.

## 5
Time-ordered IDs reveal when something was created and roughly how many exist. For public URLs or invite codes, use random values instead.
