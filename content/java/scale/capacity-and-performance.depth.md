## Going deeper

Little's law applies to any stable system and any boundary: threads busy, connections in use or memory held by requests in flight. As utilisation approaches one, waiting time grows without bound, so plan well below it. Fan-out multiplies load on downstream services. Measure with an open model that keeps sending at a fixed rate, or slow responses will hide themselves.

## Harder questions, answered

**Traffic doubles. Which breaks first?** Walk the path and compare each component's limit with its new demand; it is often the database connections or a partner's rate limit, not CPU.

**How often should you revisit the plan?** After significant releases, and on a schedule, since code gets slower gradually.
