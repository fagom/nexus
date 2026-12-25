# Reading courses: curriculum

All seventeen tracks are reading courses: written lessons with walkthroughs, quizzes, videos and links to the
best articles. Building happens outside the app.

| Course | Status | Size |
|---|---|---|
| Claude, from First Prompt to Production | Written | 31 lessons, 7 modules |
| Claude Code Plugins | Written | 21 lessons, 6 modules |
| AI System Design | Written | 64 lessons, 11 modules |
| System Design | Written | 100 lessons, 14 modules |
| Machine Learning System Design | Written | 35 lessons, 6 modules |
| Low-Level Design | Written | 22 lessons, 2 modules |
| Data Structures & Algorithms | Written | 45 lessons, 14 modules |
| Python | Written | 41 lessons, 7 modules |
| Java | Written | 53 lessons, 10 modules |
| Git | Written | 18 lessons, 5 modules |
| Neovim | Written | 24 lessons, 6 modules |
| Behavioural Interviews | Written | 17 lessons, 5 modules |
| SQL & Databases | Written | 23 lessons, 5 modules |
| Cloud & Kubernetes | Written | 25 lessons, 5 modules |
| Networking & Operating Systems | Written | 19 lessons, 5 modules |
| Go | Written | 24 lessons, 5 modules |
| Frontend Engineering | Written | 31 lessons, 5 modules |

The eight courses from System Design to Neovim keep their earlier, longer lessons under **Go deeper**, below the
new text, and so do 36 lessons of AI System Design. Their labs are at `/labs`, and coding problems that
fit a lesson are listed under **Practise it**.

Every lesson takes about 10 to 15 minutes and has one idea, a worked example, at least one interactive block, and
three or more sources. The course page shows when its facts were last checked.

## Claude Code Plugins

For people who finished the *Extending Claude Code* module of the Claude course.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Plugin basics | Beginner | What a plugin is, and when a loose skill is enough · Anatomy: folders and the manifest · Your first plugin, from scaffold to running · Installing, scopes and trust |
| 2 | The components | Beginner to intermediate | Skills in a plugin · Subagents in a plugin · Hooks in a plugin · MCP servers and user settings · Language servers and monitors · Mods |
| 3 | Designing for a model | Intermediate | Descriptions that trigger at the right time · What your plugin costs in context · Where a plugin keeps its state |
| 4 | Safety | Intermediate | What a plugin can do to a machine · Reviewing a plugin before you install it |
| 5 | Shipping | Advanced | Marketplaces, public and private · Versions, updates and dependencies · Debugging a plugin that doesn't load |
| 6 | Proving it works | Advanced | Eval cases with `claude plugin eval` · Graders, and comparing with and without the plugin · Eval gates in CI |

## AI System Design

For engineers who can design an ordinary web service. Modules 1 to 4 suit someone new to AI; 5 to 8 are what
an AI engineer uses every week; 9 to 11 are senior and staff interview depth. Module 11 is longer: about 30 minutes per design, with real numbers,
an outage, and the interviewer's follow-up questions.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Thinking in AI systems | Beginner | What changes when a component is probabilistic · Prompt, retrieve, fine-tune or don't use AI · A framework for any AI design question · Estimating tokens, latency and cost |
| 2 | How language models work | Beginner | Tokens and embeddings · Attention and the transformer · How a model is trained · Sampling, and why answers vary · Reasoning models and effort |
| 3 | Building on a model API | Beginner to intermediate | Prompts as code · Structured output · Streaming and perceived speed · Prompt caching · Choosing and routing between models |
| 4 | Retrieval | Intermediate | Why retrieval · Parsing and chunking · Vector search · Hybrid search and reranking · Agentic search or a fixed pipeline · Permissions and fresh data · Measuring retrieval |
| 5 | Agents | Intermediate | Workflow or agent · Tools and MCP · Context engineering for long tasks · Memory · Several agents · Durable runs, retries and human approval |
| 6 | Evals and observability | Intermediate to advanced | Error analysis and datasets · Models as judges · Evaluating agents by their steps · Traces, cost and drift in production · Online experiments |
| 7 | Safety and security | Advanced | Hallucination and grounding · Prompt injection · Sandboxes and least privilege · Guardrails, privacy and abuse |
| 8 | Serving models | Advanced | Prefill, decode and the KV cache · Continuous batching · Quantization · Speculative decoding · Prefix-aware routing · Separating prefill from decode · GPU sizing and cost |
| 9 | Adapting models | Advanced | When fine-tuning pays · LoRA and distillation · Reinforcement learning from graders |
| 10 | Whole designs | Staff | A support assistant · Enterprise search over private documents · A coding agent · A deep-research agent · A voice agent · An LLM gateway for a whole company |
| 11 | Designs at full scale | Staff | A chat assistant · An AI search engine · An inference platform · A vector database · An agent platform · Code sandboxes · A computer-use agent · An evaluation platform · AI code review · Image and video generation · Document processing · Memory for an assistant |

Classic machine learning (recommenders, ranking, feature stores, ads, fraud) and training large models are in
a track of their own, Machine Learning System Design, because they answer a different interview. Its
syllabus is below.

## System Design

Learn to design systems that stay fast, correct and calm, and to explain every decision. Module 13
is longer: about 30 minutes per design, with real numbers, an outage, and the interviewer's follow-up questions.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Foundations | Beginner | How a request travels · Latency and throughput · Napkin maths · TCP, UDP, HTTP and DNS |
| 2 | Scaling | Beginner | Bigger or more · Load balancing · Servers without a memory · Caching · Content delivery networks |
| 3 | Data & Storage | Intermediate | Choosing a database · Indexes · How databases write · Replication · Sharding · Consistent hashing · Unique IDs · CAP and what it really says · Consensus · Transactions and isolation · Storing large files |
| 4 | Communication | Intermediate | Designing an API · Message queues · Events and Kafka · Real-time updates |
| 5 | Reliability | Intermediate | Redundancy and failover · Rate limiting · Timeouts, retries and circuit breakers · Observability and SLOs |
| 6 | Architecture | Advanced | Monolith or microservices · Service discovery · Sagas and the outbox · Batch and stream processing · CQRS and event sourcing |
| 7 | Security | Advanced | Authentication · Authorization · Encryption and secrets |
| 8 | Interview Craft | Advanced | The design interview, step by step · Practising estimation · Putting trade-offs into words · What makes a staff-level answer |
| 9 | Whole Systems | Advanced | Design: a link shortener · Design: a news feed · Design: a chat · Design: a rate limiter for a million requests · Design: a notification system · Design: a web crawler · Design: search suggestions · Design: video streaming · Design: file synchronisation · Design: ride hailing · Design: a payment system · Design: a key-value store · Design: ticket sales · Design: metrics and alarms · Design: a search engine |
| 10 | Advanced Distributed Systems | Staff | Several regions · Clocks and order · CRDTs · The long tail · Backpressure and load shedding · Cells · Capacity and cost |
| 11 | Infrastructure at Scale | Staff | A cache for a billion reads a second · A store for the social graph · SQL around the globe · Permissions for billions of things · Configuration for the whole world in ten seconds · A scheduler for millions of jobs · Who runs where? The cluster manager · Locks that expire · Building the log yourself · A store that loses nothing · Releasing without fear, and when it burns |
| 12 | Product Systems at Scale | Staff | The For You timeline · Searching for what was written ten seconds ago · What's trending · Counting views and likes · Clicks that cost money · Live comments for millions · Writing together in one document · Video calls · Maps, routes and arrival times · A leaderboard in real time · Inside a stock exchange |
| 13 | Designs at Full Scale | Staff | A serverless platform · A cloud data warehouse · A stream processor with exactly-once results · A CDN and edge network · A bank's ledger across regions · A flash sale · Fraud checks inside a payment · Hosting for Git and CI · Live sport for 50 million viewers · The backend of a multiplayer game · Moving a huge database while it's running · Surviving the loss of a region |
| 14 | How to Stand Out | Staff | Driving the interview · Handling pushback · Numbers to know by heart · Two complete mock interviews, with commentary |

## Machine Learning System Design

Learn how machines learn from data, and how to build systems around them that stay right after launch.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | ML Foundations | Beginner | What machine learning is · How a model learns · Learning or memorising · How good is good? |
| 2 | Deep Learning & Transformers | Intermediate | Neural networks from one neuron up · Embeddings, or meaning as a place · Attention, looked at closely · Inside a transformer · Tokenization, and why it's worth a lesson |
| 3 | ML Systems | Advanced | A framework for ML design questions · Feature stores, or one number calculated twice · Training that works again tomorrow · Recommendations in several stages · A/B tests for models · When a model quietly gets worse |
| 4 | ML Case Studies | Advanced | Case study: a video feed · Case study: predicting ad clicks · Case study: fraud in 100 milliseconds · Case study: moderating content |
| 5 | Ranking & Integrity at Scale | Staff | Finding candidates with two towers · Predicting several goals and weighing them up · What someone has just done · Features in seconds · Learning to rank search results · Spam and bots · People you may know · Models that are nearly all table · Building a platform for experiments |
| 6 | Training Large Models | Staff | Pretraining, or guessing trillions of times · From text machine to assistant · Scaling laws · One model on hundreds of GPUs · Many experts and very long texts · Sharing a GPU cluster · Running post-training as a pipeline |

## Low-Level Design

Learn to turn a vague task into a handful of clear classes, and to keep them right when many threads use them.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Object Design & Patterns | Beginner | From one sentence to classes · SOLID, and when to leave it · Who builds the objects? · Wrapping and combining · Sharing out decisions · Exercise: a parking lot · Exercise: a lift system · Exercise: a vending machine · Exercise: sharing expenses · Exercise: chess · Exercise: a cache library · Exercise: a logging library |
| 2 | Concurrency | Advanced | Processes, threads and memory · When timing decides · Locks and how to hold them · Sleep until there's something to do · Counting and meeting up · When everyone waits for everyone · A queue in between · A fixed crew · One waiter, forty tables · Without a lock |

## Data Structures & Algorithms

Learn the forty-odd ideas from which almost every algorithm question is built, and how to recognise them.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Foundations | Beginner | How cost grows · Arrays, one house next to another · Ask the person in front of you · Putting things in order |
| 2 | Arrays & Hashing | Beginner | The notebook at the door · Labels for trays · Like in a passbook |
| 3 | Two Pointers | Beginner | From both ends · One reads, one writes · Hold one, search for two |
| 4 | Linked Lists | Beginner | Uncoupling wagons · Two runners on a track · Two queues, one door |
| 5 | Sliding Window | Intermediate | The best three days in a row · Stretch and shrink · Everything in it that you need |
| 6 | Stacks & Queues | Intermediate | The last one goes first · Waiting for someone larger · First come, first served, with exceptions |
| 7 | Binary Search | Intermediate | Find the boundary, not the value · Sorted, but cut and swapped · Guess the answer and check it |
| 8 | Trees | Intermediate | Three ways through a family tree · Floor by floor · A tree in which you can find things · Report upwards, note on the side |
| 9 | Heaps | Intermediate | Always know who's next · The best three of a stream · Holding the middle |
| 10 | Graphs | Advanced | Ripples and tunnels · Socks before shoes · Who belongs to whom? · Always the nearest first |
| 11 | Backtracking | Advanced | In or out · Who sits where? · Four queens, no quarrel |
| 12 | Dynamic Programming | Advanced | Never calculate the same thing twice · Coins and backpacks · From horse to ros · The longest climb |
| 13 | Greedy & Intervals | Advanced | Take the best now · Tidying up bookings · How many at the same time? |
| 14 | Tries & Bits | Advanced | Finishing your word for you · Light switches |

## Python

From your first variable to agents you can let loose on users, with the reasons behind every step.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Python Basics | Beginner | Names are labels, not boxes · Decide, repeat, stop · A machine with a clear front panel · Four containers, four strengths · A new pile from an old one · Data and its rules together · Raise the alarm in the right place · From script to project |
| 2 | Deeper Python | Intermediate | Only the next one, please · Gift wrapping for functions · One cook, many pots |
| 3 | Data with NumPy and pandas | Intermediate | A crate instead of a hundred bags · When shapes don't match but it works · The ledger that calculates · Which rows, which columns? · Sorting the lentils · Sort, count, put together · Guest list and meal orders · Time runs in one direction · One picture, one statement · An exam with new questions |
| 4 | LangChain | Intermediate | The model has no memory · Fill in the form, please · Clever, but without hands · Look it up in the index first · An assistant with house rules |
| 5 | LangGraph | Advanced | A file moves from desk to desk · Set the points · The patient file · The manager has to sign · The specialist departments · The thali comes bit by bit |
| 6 | Deep Agents | Advanced | From day labourer to project manager · The packing list for the trek · The detective's case room · The editor doesn't write everything themselves |
| 7 | Observability and Evals | Advanced | Where's my parcel? · The control room · The electricity bill · An exam paper with a marking scheme · Form 12-B, issue of March |

## Java

From your first class to a Spring service that survives the evening peak, with today's Java.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Java Basics | Beginner | From recipe to running programme · The note in your pocket or the locker key · Which tray does the letter go in? · The slip with the address · Lockers in a row · Only via the counter |
| 2 | Objects and Types | Beginner | The socket doesn't care what you plug in · The receipt · Confirmed, RAC or waitlisted · The right pigeonhole · The courier who calls at once · Towers with separate entrances |
| 3 | Collections and Generics | Intermediate | A notebook that grows by itself · The cloakroom at the wedding · Queues, piles and timetables · What does it say on the tiffin box? · The class photo |
| 4 | Functional Java | Intermediate | Handing over a slip with instructions · The assembly line at the dosa stall · Packing the school bag · The sealed envelope |
| 5 | I/O and Testing | Intermediate | Counting words in ten volumes · A letter to a relative · An experiment in the science lab · The tester in the wall socket |
| 6 | Concurrency | Advanced | Several cooks in one kitchen · Two clerks with their own notepads · The joint account · The courier dispatch desk · The travel booking page · The call centre where nobody waits on hold |
| 7 | The JVM and Performance | Advanced | The recipe library in the basement · Housekeeping with a trolley · Bus, sports car or hatchback? · Doctor: since when, and what changed? · The sofa in a flat of a thousand square feet |
| 8 | Spring Boot | Advanced | The production manager on a film set · One room, many hotels · The hospital reception · The gate at the metro · Five thousand rupees on the way · The warehouse clerk with the catalogue · The gated housing estate |
| 9 | Production Services | Advanced | The thali that never came · Mumbai's trains in the monsoon · The ticket for ₹1,850 and the spinning circle · The class register that everyone reads · The chai seller at the station · The monitor next to the hospital bed |
| 10 | Java at Scale | Advanced | One kitchen, thousands of diners · Repainting every flat in the estate · The temple queue on a festival day · How many cooks for 800 guests? |

## Git

A clear picture of what Git does, so that no message frightens you any more.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Foundations | Beginner | An album of the building site · The baker's rhythm · Four ways back · What doesn't belong in the album |
| 2 | Branching and Collaboration | Beginner | A sticky note on the train · Two cooks, one recipe book · The shared album at the office · Before it goes in the shared album |
| 3 | Rewriting History | Intermediate | Tidy up before the visitors come · Told as it was, or told as it reads best · Just one dish, and quickly clear the table |
| 4 | Under the Hood | Intermediate | The cloakroom that calculates its own numbers · The diary you never knew you kept · Which of the 1,000 mangoes was it? |
| 5 | Teams and Scale | Advanced | Traffic rules for a team · The doorman and the seal · A second desk, and somebody else's book · When the album weighs a ton |

## Neovim

From your first keystrokes to an editor you've furnished yourself, up to date with Neovim 0.13.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | First Steps | Beginner | One keyboard, two jobs · Tell the taxi where to go · Verb, then noun · The letter, the desk and the window onto it |
| 2 | Editing Fluency | Intermediate | More than one coat pocket · Find, and replace with sense · Bookmarks, breadcrumbs and a time machine · Teach it once, let it do it a hundred times |
| 3 | Power Editing | Intermediate | Instructions to the whole class · Cutting columns out of the page · Small helpers while typing · The shopping list for your code |
| 4 | Lua Configuration | Intermediate | The control room behind the editor · Furnishing your workshop · Bought tools, and who keeps the list · A drawer for everything, and quick in the morning |
| 5 | The Modern IDE | Advanced | Seeing sentences instead of letters · The expert on the phone · Suggest, tidy up, warn · Finding your way round a strange town |
| 6 | Writing Plugins | Advanced | A small window of your own · Sticky notes that move along · From a drawer trick to a product · Before others rely on it |

## Behavioural Interviews

Find the stories you already have, tell them so that they count, and handle the offer at the end.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | How It Works | Beginner | What they listen for · Finding your stories · Shaping a story |
| 2 | The Questions Everyone Asks | Beginner | Tell me about yourself · A project you're proud of · Conflict and disagreement · Failure and mistakes |
| 3 | Harder Questions | Intermediate | When nobody knows exactly · Getting others on board without being the boss · Giving feedback, taking it, and helping others grow · Too much work, too little time |
| 4 | At Your Level | Advanced | The same story, one level up · When a company has principles · When you lead people |
| 5 | The Day and After | Advanced | Follow-up questions, and when it goes wrong · The questions you ask · Offers and negotiation |

## SQL & Databases

Ask a database good questions, understand its answers, and keep it healthy when real people depend on it.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Asking Questions | Beginner | Tables, and the question you ask them · Filters, and the unknown · Joins · Counting and adding up · Which tables do you need? |
| 2 | Going Further | Intermediate | Queries inside queries · Window functions · Changing data · Dates, text and JSON · SQL in the interview |
| 3 | Making It Fast | Intermediate | What happens when you press Enter · Indexes in practice · Reading EXPLAIN · The slow query clinic |
| 4 | Keeping It Right | Advanced | Rules the database enforces · All or nothing · Locks and deadlocks |
| 5 | In Production | Advanced | SQL from your code · Connection pools · Changing tables while the shop is open · The rows that are still there · Partitioning · Backups and replicas |

## Cloud & Kubernetes

Pack a program, run it on a cluster, and look after it in the cloud without losing sleep or money.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | Containers | Beginner | What a container really is · Images and their layers · A good Dockerfile · Data, networks and Compose |
| 2 | Kubernetes, the Basics | Beginner | Why Kubernetes? · Pods and Deployments · Services and gateways · Configuration and secrets |
| 3 | Running It Well | Intermediate | Requests and limits · Coming and going without a gap · Growing and shrinking by itself · Jobs, schedules and things with a memory · Too much YAML · Why isn't my pod running? |
| 4 | The Cloud Underneath | Intermediate | The cloud in building blocks · Networks in the cloud · Who may do what? · Infrastructure as code · Terraform's memory |
| 5 | Delivering and Operating | Advanced | From commit to image · GitOps · Other people's code · Seeing what's going on · What it all costs · When it's burning |

## Networking & Operating Systems

Understand the network and the operating system well enough to know, when something's slow or broken, where to look.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | The Network | Beginner | Envelopes within envelopes · Addresses and the way there · The Internet's phone book · How TCP keeps its promises |
| 2 | On Top of It, the Web | Intermediate | What the padlock means · Three versions of HTTP · When the server has something to say · "It isn't working" |
| 3 | The Operating System | Intermediate | Your program has to ask · Who gets the processor? · Every process gets its own world · Has it really been saved? · One waiter for ten thousand guests |
| 4 | Linux under Load | Advanced | How processes talk to each other · When memory runs short · Looking inside the box · The first sixty seconds on a slow server · Seeing where the time goes |
| 5 | The Whole Picture | Advanced | What happens when you type in a URL? |

## Go

Learn Go the way its community writes it, and build services that start quickly, stop cleanly and never leak.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | The Language | Beginner | Your first program in Go · Types and useful zeros · Slices and maps · Functions that say what went wrong · Structs, methods and pointers |
| 2 | Building with It | Intermediate | Small interfaces · Packages and modules · Errors that somebody can use · Generics, in moderation · Tests without a framework |
| 3 | Many Things at Once | Intermediate | Goroutines · Channels · Waiting for several things, and stopping · Locks and atomic values · Patterns that prove themselves · Finding races and leaks |
| 4 | Services for Real Life | Intermediate | A web server from the standard library · JSON without surprises · Talking to the database · Starting, reporting, stopping · Making it faster, with proof · Memory and the garbage collector |
| 5 | Style and Interviews | Advanced | Go like a local · Go in the interview |

## Frontend Engineering

Understand what happens between a click and the next picture, and design frontends that stay fast and pleasant to use.

| # | Module | Level | Lessons |
|---|---|---|---|
| 1 | JavaScript | Beginner | Values, copies and where names live · Functions with a rucksack · Promises and async/await · Modules and what a bundler does · The event loop |
| 2 | TypeScript | Intermediate | Types that help instead of nagging · Either or · Generics · Making types out of types · Types from the border inwards |
| 3 | The Browser | Intermediate | From HTML to pixels · Loading and not loading again · Strangers in your page · Pages that everyone can use · CSS layout without fighting |
| 4 | React | Advanced | Components and props · State · Effects, and why you rarely need them · When React renders, and when it's too much · Data from the server · Forms · Server components and rendering · Testing a frontend |
| 5 | Frontend System Design | Staff | How a frontend design interview works · Design: search with suggestions · Design: a news feed · Design: a chat, with people and with AI · Design: a table with 100,000 rows · Design: a design system · Fast, and staying fast · Many teams, one frontend |
