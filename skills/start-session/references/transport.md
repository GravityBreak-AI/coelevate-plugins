# Transport for start-session

Every call goes through the Coelevate connector: the MCP server the Coelevate plugin brings (`coelevate-demo`, for the demo environment), or one added by hand (production, another deployment, another agent). Its tools are offered in the session once the person has connected it. Nothing here needs a shell, a program to install or raw HTTP.

## Through the Coelevate connector

**Connecting.** When the Coelevate tools are not offered, the person connects the connector: in Claude Code they type `/mcp`, pick the Coelevate connector (`coelevate-demo`, or the one added by hand for another deployment) and authenticate; in the Claude app they open **Customize**, then **Plugins**, then Coelevate, and connect `coelevate-demo` under its **Connectors** (a connector added by hand is under **Settings**, then **Connectors**). Their browser opens, they choose the project and the permissions on the consent page (OAuth), and the tools appear. Without the tools, say so in one line and carry on without Coelevate.

**Credentials.** None to handle. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. Never read a `.env` file, and never ask for a secret in the chat. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`: `context:read` to read, and the write scopes the write skills need. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Review (`approve`, `merge`) is offered only when they ticked it there themselves: the page lists it only when the app asks for it, and never ticks it for them.

A tool answers with JSON, and a refusal carries the service's status and reason (for example 409 `head_moved`).

| What | Connector tool |
|---|---|
| Is Coelevate ready, which project, which host, which scopes | `whoami`: it answering is the readiness check; it also gives a `next` hint |
| The project's kits: id, name (projects/<project>/kits/<kit id>), title, description, version | `kits` |
| One kit: its members with a short summary of each | `read` with `kit_id` |
| One asset's full body, for example a skill of the kit | `read` with `asset_id` |
| Every rule of the project, whether or not a kit holds it | `assets` with `asset_type` `rule` |
| Find assets by words | `search` with `query` |
| Find the documents that bear on a question (offered with `knowledge:read`; a deployment with no Knowledge Base says so when called) | `search_knowledge` with `queries`, several phrasings |
| Read the passage you will cite, by its citation | `read_knowledge` with `item` |
| What is staged and waiting for review | `changeset` |
| One staged op in full | `changeset` with `op_ids` |

The connector reads no `.env` and no binding file, and no hook reports its project. When the session has a folder, read the nearest `.coelevate.json` in or above it yourself and compare its `project` with `whoami`: the same project is stated in one line, another one stops you. With no binding, step 3 states the project from `whoami` in one line and asks no question; it stops only on a mismatch with a binding or with a project the person named. A `.coelevate.json` binding is `{"project": "<project id>", "label": "<name>"}`. It holds no credential.

**More than one connector.** The plugin brings `coelevate-demo`, and a person may add one by hand (production, staging, another deployment). When more than one answers `whoami`, step 1 compares the project id and the `scopes` each reports: the one matching an expected project is used; different projects with none expected means naming both and asking which; the same project with one holding all the other's `scopes` means naming the other once as redundant; the same project with different `scopes` means saying which is used and why, with no removal suggested. Never mix two in one piece of work. A bundled connector that is not signed in is ignored silently.
