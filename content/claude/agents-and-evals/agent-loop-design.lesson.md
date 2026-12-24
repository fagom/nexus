---
title: Designing the agent loop
level: advanced
minutes: 15
summary: The loop itself is twenty lines of code. The engineering is in when it stops, what it may do, and how it recovers.
outcomes:
  - Write an agent loop and name everything that can end it
  - Place approvals, limits and logging where they work
  - Choose between four ways to build and run an agent
key_points:
  - An agent is a model that uses tools in a loop until it is done.
  - Every loop needs several exits, for success, limits, repeated failure and a person stepping in.
  - Put the approval in the code that runs the tool, and never only in the prompt.
  - Build your own loop only if you need control that the ready-made ones don't give you.
references:
  - {kind: docs, title: Claude Agent SDK, url: "https://code.claude.com/docs/en/agent-sdk/overview", source: Claude Code docs, why: "Claude Code's engine as a library for Python and TypeScript."}
  - {kind: docs, title: Claude Managed Agents, url: "https://platform.claude.com/docs/en/managed-agents/overview", source: Claude docs, why: "Agents that Anthropic runs for you, in beta."}
  - {kind: video, title: "Claude Agent SDK [Full Workshop]", url: "https://www.youtube.com/watch?v=TqC1qOfiVcQ", source: "AI Engineer, Thariq Shihipar", minutes: 112, why: "Builds an agent live, with many remarks on why the loop looks the way it does."}
  - {kind: article, title: Effective harnesses for long-running agents, url: "https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents", source: Anthropic Engineering, minutes: 14, why: "How to keep an agent on course across many sessions."}
interview:
  - q: Name the ways an agent loop should be able to end.
    level: advanced
    a: The model says it is done, and ideally a check confirms that. A limit on steps, time or money is reached. The same failure happens several times in a row. A person cancels or is needed for a decision. The reply stops for another reason, such as a refusal or a cut-off. Each exit should leave a clear state and a message, so that someone can carry on.
  - q: When do you choose Managed Agents over your own loop?
    level: advanced
    a: When I don't want to run the infrastructure, meaning the loop, the sandbox, storing sessions and picking up after a crash. I would build my own if data may not leave our network, if I need zero data retention, or if the control flow is unusual. It is in beta, so I would also check what may change.
---
Take away the marketing, and an agent is a model, a few tools and a `while` loop. You can write one in an afternoon. What takes longer is making it stop at the right moment, survive an error, and never do the one thing it must not do.

## Twenty lines

```python
def run_agent(task: str, max_steps: int = 30) -> str:
    messages = [{"role": "user", "content": task}]

    for step in range(max_steps):
        response = client.messages.create(
            model="claude-opus-5-6",
            max_tokens=16000,
            cache_control={"type": "ephemeral"},
            tools=TOOLS,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            return text_of(response)
        if response.stop_reason == "pause_turn":
            continue
        if response.stop_reason != "tool_use":
            raise AgentStopped(response.stop_reason)

        results = []
        for block in response.content:
            if block.type == "tool_use":
                results.append(run_tool(block))    # checks, runs, logs
        messages.append({"role": "user", "content": results})

    raise AgentStopped("step limit reached")
```

Everything else in this lesson is about the lines that look harmless: the exits, and `run_tool`.

:::slides
title: One turn of the loop
nodes:
  t: note 0,1.4 Task
  m: llm 2.8,1.4 Claude
  p: guardrail 5.8,1.4 Policy | allowed?
  x: tool 8.8,0.3 Tool | runs
  h: user 8.8,2.6 Person | approves
  l: dataset 5.8,3.8 Log | every step
frames:
  - title: The model proposes
    text: It has read the task and everything so far, and asks for a tool.
    links: ["t -> m", "m ~> p: refund(4711, €30)"]
  - title: Your policy decides
    text: This is ordinary code. Small amounts pass, large ones need a person, and some actions are never allowed.
    links: ["p ~> x: under €50"]
  - title: Sometimes a person is asked
    text: The loop pauses. Save its state, because the answer may take until tomorrow.
    links: ["p ~> h: over €50", "h ~> x: approved"]
  - title: The result goes back
    text: Success or failure, the model sees what happened and decides on the next step.
    links: ["x ~> m: result"]
  - title: Everything is written down
    text: The call, the decision, the result, the tokens and the duration. You can't improve an agent whose steps you can't see.
    links: ["m -> l", "p -> l", "x -> l"]
    all: true
:::

## Every way out

A loop with one exit is a bug. Plan for all of these:

| Exit | Why it's needed | What to leave behind |
|---|---|---|
| The model is done | The normal case. Check the result if you can | The answer, with evidence |
| Step, time or money limit | Stops a run that is going nowhere | What was done and what's missing |
| The same error three times | More attempts won't help | The error and what was tried |
| A person cancels | People change their minds | A clean state, nothing half done |
| Refusal or cut-off | The reply isn't usable | A clear message, and maybe a fallback |

:::quiz
questions:
  - q: "Your agent calls the same tool with the same input for the ninth time. What's the best reaction in the loop?"
    options: ["Notice the repetition, tell the model, and stop if it goes on", "Let it continue until the step limit", "Restart from the beginning", "Remove the tool"]
    answer: 1
    why: Repetition is a cheap and reliable sign of being stuck. A hint often helps, and otherwise it's better to end with a clear report.
  - q: "Where does the rule “no refunds above €50 without approval” belong?"
    options: ["In the system prompt, in bold", "In the tool description", "In the code that runs the tool", "In a training session for the team"]
    answer: 3
    why: The model can be mistaken or tricked. The code that runs the refund can't be talked out of it. Mention the rule in the prompt too, so the model can plan with it.
:::

## Design tools with the loop in mind

A general `bash` tool can do almost anything. That makes it a good start and a poor end point, because your code sees only a string. For actions that matter, build a tool of their own:

- **Security.** `send_email(to, body)` can be checked and approved. A `curl` command somewhere in a script can't.
- **Freshness.** An `edit_file` tool can refuse if the file changed since the model last read it.
- **Display.** Your app can show a dedicated tool as a neat card, and not as a command.
- **Speed.** Tools that only read can run at the same time. With `bash`, you never know.

Also assume that any step may run twice, since networks fail and processes restart. An action like "charge the card" needs a unique key, so that the second attempt has no effect.

## Survive a restart

A run that lasts an hour will meet a deployment sooner or later. If the state is only in memory, the work is lost.

:::order
prompt: Put the parts of a safe step in order.
items:
  - Save the model's reply, with the tool request in it
  - Check the policy, and wait for approval if needed
  - Run the tool with a unique key
  - Save the result
  - Send everything to the model for the next step
why: Save before you act. After a crash you can see which action was planned and whether a result exists. The key makes it safe to run the tool again.
:::

## Four ways to build it

You don't have to write any of this yourself. There are four options, and they differ in what you take on:

:::compare
tabs:
  - label: Your own loop
    text: |
      **You write** the loop, the tools and all the rest. **You run it.**

      Full control over approvals, state and flow. It's what you need for unusual requirements, and it is the most work.
  - label: Tool runner
    text: |
      **You write** only the tools. The normal Claude SDK runs the loop inside your program.

      A good choice for agents inside an existing service, with a handful of your own tools. In beta.
  - label: Agent SDK
    text: |
      **You write** a prompt and settings. You get Claude Code's engine: file, shell and search tools, permissions, hooks, subagents, sessions.

      ```python
      from claude_agent_sdk import query, ClaudeAgentOptions

      async for message in query(
          prompt="Find and fix the failing test",
          options=ClaudeAgentOptions(allowed_tools=["Read", "Edit", "Bash"]),
      ):
          print(message)
      ```

      Fits agents that work with files and commands. You run it on your own machines.
  - label: Managed Agents
    text: |
      **You write** a definition: model, instructions, tools. **Anthropic runs** the loop and a sandbox for each session.

      You create an agent once and start a session for each job. Long runs, schedules and saved state are included. In beta, and there's a charge for running time on top of tokens.
:::

:::sort
prompt: What would you choose?
buckets: [Your own loop, Tool runner, Agent SDK, Managed Agents]
items:
  - {text: "Our web shop's backend should answer questions using three functions", into: Tool runner, why: "Your tools, your server, a simple flow."}
  - {text: "Repair code on our own build machines", into: Agent SDK, why: "File and shell tools are included, and you control where it runs."}
  - {text: "Research jobs that run for hours, and we don't want to operate servers", into: Managed Agents, why: "The loop, the sandbox and the state are taken care of."}
  - {text: "A bank process with two approvals, days apart", into: Your own loop, why: "Unusual flow and strict rules about state."}
:::

:::video
youtube_id: TqC1qOfiVcQ
title: "Claude Agent SDK [Full Workshop]"
channel: AI Engineer
minutes: 112
why: "Long, and worth it if you're about to build. The first half hour covers the thinking behind the loop."
:::

:::think
prompt: |
  An agent reports "Done! The report has been sent." In truth, the email tool had returned an error. How do you prevent this?
answer: |
  At several points. Make the **tool** return a clear failure with `is_error`, and not an empty text that looks like success. Let the **loop** compare the claim with the log at the end: is there a successful call of `send_email`? If not, send the model back with that fact. And build the **message to the user** from the log and not from the model's own words: "Sent to three people at 14:02". The rule behind it is to trust what happened, and not what the model says happened.
:::
