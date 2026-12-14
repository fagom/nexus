## Real costs and memory

Linear in nodes and edges. Kahn's method also shows which tasks can run in parallel: everything with no remaining dependency.

## Where it is used

Build systems, package installation, workflow engines and database migrations. Report the actual cycle when there is one, since "a cycle exists" helps nobody.
