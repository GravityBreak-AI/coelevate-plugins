# Transport for get-started

Every call goes through the Coelevate connector: the MCP server the Coelevate plugin brings (`coelevate-demo`, for the demo environment), or one added by hand (production, another deployment, another agent). Its tools are offered in the session once the person has connected it. Nothing here needs a shell, a program to install or raw HTTP.

## Through the Coelevate connector

**Connecting.** When the Coelevate tools are not offered, the person connects the connector: in Claude Code they type `/mcp`, pick the Coelevate connector (`coelevate-demo`, or the one added by hand for another deployment) and authenticate; in the Claude app they open **Customize**, then **Plugins**, then Coelevate, and connect `coelevate-demo` under its **Connectors** (a connector added by hand is under **Settings**, then **Connectors**). Their browser opens, they choose the project and the permissions on the consent page (OAuth), and the tools appear. Without the tools, stop before any write and say so.

**Credentials.** None to handle. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. Never read a `.env` file, and never ask for a secret in the chat. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`: `context:read` to read the project's state, and the write scopes of onboard-context and author-context-assets for steps 5 to 7. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Merging needs `context:review_assets`, which is offered only when the person ticked it there themselves, and this skill never uses it: a connection without it can propose a change and can never land it.

A tool answers with JSON, and a refusal carries the service's status and reason (for example 409 `head_moved`).

| What | Connector tool |
|---|---|
| Is Coelevate ready, and which project | `whoami`: it answering is the readiness check |
| The kits: id, title, description, version, tags and metadata (where a template's starter marker sits) | `kits` |
| The newest release | `releases` |
| What exists, by type and title | `assets` with `limit` (and `offset` to page) |
| What is staged and waiting for review (`changeset` is null when none is open) | `changeset` |
| The expert issues | `issues` |
| A kit's change history | `journal` with `kit_id` |
| Find assets by words, before proposing a page that may already exist | `search` with `query` |
| Listing past sessions on this machine | none over the connector: Claude Code keeps transcripts on this machine, which step 3 reads with your own file tools when the session has them; otherwise map the workflows from the conversation and from asking |

The writes of steps 5 to 7 (expert issues, kits, staged ops, drafts) are the tools of [onboard-context's transport](../../onboard-context/references/transport.md) and [author-context-assets' transport](../../author-context-assets/references/transport.md); this skill adds none of its own.
