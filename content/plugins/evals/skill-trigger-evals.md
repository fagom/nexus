## A case

```text
evals/review-fires/
  prompt.md            # front matter (max_turns, allowed_tools, runs ...) and the prompt
  graders/
    skill-fired.md     # type: tool_used, tool: Skill, input_match: ...
```

I ran `claude plugin eval` against deliberately invalid cases. It rejected an unknown front matter key, a case with no graders, and a grader type outside `regex`, `tool_order`, `tool_used`, `file_exists`, `llm` and `baseline`. All three failed at load and made no model call.

## The skill-fired idiom

```text
type: tool_used
tool: Skill
input_match: '"skill"\s*:\s*"(?:[\w-]+:)?review"'
```

## Several runs

Each case runs several times (default 3, up to 50). A case's score is the mean over runs.
