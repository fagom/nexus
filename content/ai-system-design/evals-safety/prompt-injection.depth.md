## Decisions and trade-offs

- **Capability against safety:** an agent that reads untrusted content and can act on private data is exposed.
- **Filters** reduce and cannot eliminate the risk.
- **Approval prompts** protect and tire users.

## How it fails

Instructions hidden in a web page, e-mail or file cause data to be sent out, sometimes through a link or image address. A tool result is obeyed as if the user said it.

## In production

Design so that a fooled model can do little: least privilege, no access to secrets, restricted outbound network, approval for consequential actions and no automatic loading of model-supplied URLs. Log and test with known attacks, and assume new ones.
