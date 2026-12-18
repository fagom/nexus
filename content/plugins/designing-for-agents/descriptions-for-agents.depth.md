## Descriptions as a contract between author and model

A description is a contract written for a reader that has no other context. It must be complete enough to route correctly and short enough to afford. Treat it as part of the plugin's public API: changing it changes behaviour for every user, so it deserves review, a changelog line and a version bump. Authors who treat descriptions as documentation rather than interface tend to write them once and never test them, and the first evidence of a problem is a user's confusion.

## Routing is a classification problem

Seen from outside, the model is classifying each request into one of the available capabilities or none. That framing gives you the standard tools. Precision is how often a chosen skill was right; recall is how often a request that should have used a skill did. Near misses probe precision, should-trigger rows probe recall, and the unrelated rows probe the false-positive rate. A confusion table of requests against skills shows which pairs are muddled. Improving one metric usually costs another: adding trigger words raises recall and lowers precision.

## The cost model

Each description is a recurring cost. With a hundred enabled components averaging forty tokens each, the standing cost is four thousand tokens on every turn before any work happens. That is attention as well as money: crowded context makes selection harder. The practical response is budgeting. Decide how many components the plugin needs, keep descriptions to the minimum that routes correctly, keep rarely used capabilities in a separate opt-in plugin, and measure the projected cost with the plugin details command.

## Tool descriptions and parameter descriptions

The same discipline applies to MCP tools and API tool definitions, with one addition: the parameter descriptions. A well-named parameter with a one-line description and an example prevents malformed calls, and enumerated values in the schema remove a whole class of errors. Return values matter too, since the model reads them next: return concise, structured results and clear error messages that suggest the next step.

## Writing for two readers

A description is read by the model at run time and by a person reviewing the plugin. Those readers want different things: the model wants trigger vocabulary, the reviewer wants an honest statement of purpose. Satisfy both by leading with the plain purpose and following with the trigger. Avoid marketing language, since it adds tokens without adding routing signal, and avoid clever phrasing that a reviewer must decode. If a description needs a paragraph to be accurate, the capability is probably two capabilities.

## Iterating with evidence

Change descriptions the way you change code: one hypothesis at a time, with a test. Record the table's pass rate before and after, keep the edit if it helps and revert it if it does not. Resist adding every misrouted phrasing to the description itself; add the most common vocabulary and let the table remember the rest.

## Decisions and trade-offs

Specific descriptions route precisely but may miss paraphrases; general ones catch more and collide more. Long descriptions carry more signal and cost more everywhere. Many narrow skills versus few broad ones: narrow ones are easier to describe and test, broad ones are cheaper in aggregate. Putting examples in a description helps recall and costs tokens; put longer examples in the body.

## How it fails

Skills fail to trigger when the description omits the user's vocabulary, trigger on everything when it is broad, steal from neighbours when it overlaps, and drift when edited without retesting. Tools fail when names are generic, parameters are undocumented, or errors give no guidance. A silent failure mode is a description that is accurate but written in the author's jargon rather than the user's.

## In production

Teams keep a routing table beside each plugin, rerun it on every description change, track misroutes from real use as new rows, review descriptions in pull requests like code, and watch the standing cost of the plugin as it grows. Where behaviour matters, they run the table as an eval with repeated runs and a pass threshold.

## Interview angles

- "How does a model choose which tool or skill to use?" From names and descriptions in context, so descriptions must state what, when and where not.
- "How would you test that?" A table of should-trigger, near-miss and unrelated requests, run repeatedly, with a pass threshold.
- "What is the cost of a description?" Tokens on every turn and attention in every choice.
- "How do you detect competing skills?" Compare key terms, then read the closest pairs and narrow, merge or add a boundary.
- "Why might a keyword router mislead you?" It is a stand-in; it catches gross errors but does not model meaning.
