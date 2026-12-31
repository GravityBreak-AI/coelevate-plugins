# Transport for design-kit

Every call goes through the Coelevate connector: the MCP server the Coelevate plugin brings (`coelevate-demo`, for the demo environment), or one added by hand (production, another deployment, another agent). Its tools are offered in the session once the person has connected it. Nothing here needs a shell, a program to install or raw HTTP.

## Through the Coelevate connector

**Connecting.** When the Coelevate tools are not offered, the person connects the connector: in Claude Code they type `/mcp`, pick the Coelevate connector (`coelevate-demo`, or the one added by hand for another deployment) and authenticate; in the Claude app they open **Customize**, then **Plugins**, then Coelevate, and connect `coelevate-demo` under its **Connectors** (a connector added by hand is under **Settings**, then **Connectors**). Their browser opens, they choose the project and the permissions on the consent page (OAuth), and the tools appear. Without the tools, stop before any write and say so.

**Credentials.** None to handle. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. Never read a `.env` file, and never ask for a secret in the chat. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`: this skill only reads, so it needs `context:read`. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Merging needs `context:review_assets`, which is offered only when the person ticked it there themselves, and this skill never uses it: a connection without it can propose a change and can never land it.

A tool answers with JSON, and a refusal carries the service's status and reason (for example 409 `head_moved`).

| What | Connector tool |
|---|---|
| Which project the connection reaches | `whoami` |
| What already exists on the topic, so the design reuses it instead of duplicating it | `search` with `query` |
| Find the documents that bear on a question (offered with `knowledge:read`; a deployment with no Knowledge Base says so when called) | `search_knowledge` with `queries`, several phrasings |
| Read the passage you will cite, by its citation | `read_knowledge` with `item` |
| The registered asset types: purpose, when to use, when not to, fields and caps, link rules | `asset_types` |
| The kits the project holds | `kits` |
| One kit's members | `read` with `kit_id` |
| One asset with its links (a skill's tools, a pointer's tool, a kit's members) | `read` with `asset_id` |
| What is already staged, so the design does not collide with it | `changeset` |

Nothing here stages an op: staging belongs to onboard-context and author-context-assets. No tool takes a project id: the connection reaches one project. Before you write anything, state that project (`whoami`) in one line, and stop on a mismatch with an expected project (a project the person named, or the repository's binding): when the session has a folder, read the nearest `.coelevate.json` in or above it yourself and compare its `project` with `whoami`.
