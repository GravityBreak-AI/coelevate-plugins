# Transport for bind-project

Every call goes through the Coelevate connector: the MCP server the Coelevate plugin brings (`coelevate-demo`, for the demo environment), or one added by hand (production, another deployment, another agent). Its tools are offered in the session once the person has connected it. Nothing here needs a shell, a program to install or raw HTTP.

## Through the Coelevate connector

**Connecting.** When the Coelevate tools are not offered, the person connects the connector: in Claude Code they type `/mcp`, pick the Coelevate connector (`coelevate-demo`, or the one added by hand for another deployment) and authenticate; in the Claude app they open **Customize**, then **Plugins**, then Coelevate, and connect `coelevate-demo` under its **Connectors** (a connector added by hand is under **Settings**, then **Connectors**). Their browser opens, they choose the project and the permissions on the consent page (OAuth), and the tools appear. Without the tools there is no project to bind: say so and stop.

**Credentials.** None to handle. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. Never read a `.env` file, and never ask for a secret in the chat. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`: this skill only reads, so it needs `context:read`. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Merging needs `context:review_assets`, which is offered only when the person ticked it there themselves, and this skill never uses it: a connection without it can propose a change and can never land it.

A tool answers with JSON, and a refusal carries the service's status and reason (for example 409 `head_moved`).

| What | Connector tool |
|---|---|
| Which project the connection reaches | `whoami` |
| The project's kits; each carries its project in `name` | `kits` |
| Writing `.coelevate.json` and the `CLAUDE.md` line | none: write the two files yourself when the session has a folder; in a chat there is nothing to bind |

The project to bind is the one `whoami` names. Each kit's `name` reads `projects/<project>/kits/<kit id>`, so the `<project>` segment says the same. Bind only to a project the human confirmed. In a chat with no folder this skill has nothing to write: state the project from `whoami` and say that the connection itself is the binding.
