# Transport for review-staged-changes

Every call goes through the Coelevate connector: the MCP server the Coelevate plugin brings (`coelevate-demo`, for the demo environment), or one added by hand (production, another deployment, another agent). Its tools are offered in the session once the person has connected it. Nothing here needs a shell, a program to install or raw HTTP.

## Through the Coelevate connector

**Connecting.** When the Coelevate tools are not offered, the person connects the connector: in Claude Code they type `/mcp`, pick the Coelevate connector (`coelevate-demo`, or the one added by hand for another deployment) and authenticate; in the Claude app they open **Customize**, then **Plugins**, then Coelevate, and connect `coelevate-demo` under its **Connectors** (a connector added by hand is under **Settings**, then **Connectors**). Their browser opens, they choose the project and the permissions on the consent page (OAuth), and the tools appear. Without the tools there is nothing to read: say so and stop.

**Credentials.** None to handle. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. Never read a `.env` file, and never ask for a secret in the chat. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`: this skill only reads, so it needs `context:read`. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Merging needs `context:review_assets`, which is offered only when the person ticked it there themselves; this skill never decides or merges, whatever the connection holds.

A tool answers with JSON, and a refusal carries the service's status and reason (for example 409 `head_moved`).

| What | Connector tool |
|---|---|
| Which project, and whether the connection may also approve and merge | `whoami`: `scopes` says so |
| The open changeset: its ops (without their bodies), review items, revision and base release | `changeset` |
| One staged op in full | `changeset` with `op_ids` |
| The kits, and one kit | `kits`, `read` with `kit_id` |
| One asset with its links | `read` with `asset_id` |
| Where context came from: every source behind one asset, or the sources matching a file code or words of a title | `sources` with exactly one of `asset_id` or `query` (`limit` only with `query`) |
| The expert issues | `issues` |
| Find the documents that bear on a question (offered with `knowledge:read`; a deployment with no Knowledge Base says so when called) | `search_knowledge` with `queries`, several phrasings |
| Read the passage you will cite, by its citation | `read_knowledge` with `item` |

`changeset` returns `changeset` (null when nothing is open; otherwise its `ops`, each with `staged_by.sources` (the batch's provenance plus any sources the op carried itself; an op's own `sources` list holds only the latter and is empty when it inherited the batch's), `carried_from` (null unless the op really came from an earlier changeset) and `decision`, but without the body of an upsert's `content` or the value of a patch's edit, and the review `items`), `base_release` and `revision`. `changeset` with `op_ids` returns those ops whole.

The service's own per-kit impact figures are not part of the public API and no tool offers them: do not invent their output. Work out which kits a change reaches from the links `read` with `asset_id` returns (a kit's members directly, or the skills that `binds` an asset and then those skills' kits). Every source behind a published asset, across its versions, is `sources` with `asset_id`: provenance lives on the operations that wrote it, never in the asset's `metadata`.

This skill only reads. It never decides or merges; that is merge-change-request, after the person's yes.

## Which project

No tool takes a project id: the connection reaches one project. Before you write anything, state that project (`whoami`) in one line, and stop on a mismatch with an expected project (a project the person named, or the repository's binding): when the session has a folder, read the nearest `.coelevate.json` in or above it yourself and compare its `project` with `whoami`.
