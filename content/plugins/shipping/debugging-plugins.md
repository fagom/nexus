## The chain

1. Marketplace added: `claude plugin marketplace list`
2. Plugin installed: `claude plugin list`
3. Enabled at the scope you expect: `claude plugin list`, then enable or disable
4. Loaded without errors: the plugin panel's Errors tab
5. Session reloaded: `/reload-plugins`

## Reading a plugin

`claude plugin validate <path>` for the source; `claude plugin details <name>` for what loaded, including the component inventory and token cost.

## Hook codes

0 allow, 2 block, 126 not executable, 127 not found, other non-zero a non-blocking error.
