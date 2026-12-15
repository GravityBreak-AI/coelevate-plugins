# Transport for start-session

Every call goes through the Coelevate connector: the MCP server the Coelevate plugin brings (`coelevate` for production, `coelevate-demo` for the demo environment), or the same server added by hand to another agent. Its tools are offered in the session once the person has connected it. Nothing here needs a shell, a program to install or raw HTTP.

## Through the Coelevate connector

**Connecting.** When the Coelevate tools are not offered, the person connects the connector: in Claude Code they type `/mcp`, pick `coelevate` and authenticate; in the Claude app they open **Customize**, then **Plugins**, then Coelevate, and connect `coelevate` under its **Connectors**. Their browser opens, they choose the project and the permissions on the consent page (OAuth), and the tools appear. Without the tools, say so in one line and carry on without Coelevate.

**Credentials.** None to handle. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. Never read a `.env` file, and never ask for a secret in the chat. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`: `context:read` to read, and the write scopes the write skills need. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Review (`approve`, `merge`) is offered only when they ticked it there themselves: the page lists it only when the app asks for it, and never ticks it for them.

A tool answers with JSON, and a refusal carries the service's status and reason (for example 409 `head_moved`).

| What | Connector tool |
|---|---|
| Is Coelevate ready, which project, which host, which scopes | `whoami`: it answering is the readiness check; it also gives a `next` hint |
| The project's kits: id, name (projects/<project>/kits/<kit id>), title, description, version | `kits` |
| One kit: its members with a short summary of each, and the gaps it carries | `read` with `kit_id` |
| One asset's full body, for example a skill of the kit | `read` with `asset_id` |
| Every rule of the project, whether or not a kit holds it | `assets` with `asset_type` `rule` |
| Find assets by words | `search` with `query` |
| What is staged and waiting for review | `changeset` |
| One staged op in full | `changeset` with `op_ids` |

The connector reads no `.env` and no binding file, and no hook reports its project. When the session has a folder, read the nearest `.coelevate.json` in or above it yourself and compare its `project` with `whoami`: the same project is stated in one line, another one stops you. With no binding, step 3 states the project from `whoami` and asks once, unless the person already named it. A `.coelevate.json` binding is `{"project": "<project id>", "label": "<name>"}`. It holds no credential.

**Two connectors.** The plugin brings `coelevate` (production) and `coelevate-demo`. When both are signed in, use the one whose project the person or the folder's binding names, otherwise `coelevate`; say which, and never mix the two in one piece of work.
