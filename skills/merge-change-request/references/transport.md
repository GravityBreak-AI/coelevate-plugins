# Transport for merge-change-request

Every call goes through the Coelevate connector: the MCP server the Coelevate plugin brings (`coelevate-demo`, for the demo environment), or one added by hand (production, another deployment, another agent). Its tools are offered in the session once the person has connected it. Nothing here needs a shell, a program to install or raw HTTP.

## Through the Coelevate connector

**Connecting.** When the Coelevate tools are not offered, the person connects the connector: in Claude Code they type `/mcp`, pick the Coelevate connector (`coelevate-demo`, or the one added by hand for another deployment) and authenticate; in the Claude app they open **Customize**, then **Plugins**, then Coelevate, and connect `coelevate-demo` under its **Connectors** (a connector added by hand is under **Settings**, then **Connectors**). Their browser opens, they choose the project and the permissions on the consent page (OAuth), and the tools appear. Without the tools, merge nothing: point the person at the review screen in Studio.

**Credentials.** None to handle. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. Never read a `.env` file, and never ask for a secret in the chat. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`: `context:read` to read, and `context:review_assets` to approve and merge. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Approving and merging need `context:review_assets`, which is off by default and offered only when the person ticked review on the consent page themselves. Without `approve` and `merge` among the connector's tools, the person did not grant review: say so, and point them at the review screen in Studio. Never look for another way or another credential.

A tool answers with JSON, and a refusal carries the service's status and reason (for example 409 `head_moved`).

| What | Connector tool |
|---|---|
| Which project, and whether the connection may review | `whoami`: `scopes` holds `context:review_assets` only when the person ticked review themselves |
| The open changeset: the revision the summary names | `changeset` |
| Approve the ops the summary named, at the revision the person approved; the rest stay undecided and carry over | `approve` with `revision` and `op_ids` |
| Approve every undecided op in the change request, whoever staged it: only when the person said yes to all of it | `approve` with `revision` and `all` |
| Merge every approved op, naming the revision the approval answered | `merge` with `revision` |
| The kits, and one kit | `kits`, `read` with `kit_id` |
| The releases, or one release | `releases`, with `number` for one |
| The expert issues | `issues` |
| Repair a kit, or dismiss or close an expert issue on the person's word, after the second yes | `kit` and `issue` with their `action` |

## Approving and merging

`revision` is required on both and the service enforces it. `approve` answers with the changeset, its `ops` and its new `revision`. `merge` takes no list of ops: it publishes everything approved so far. `merge` answers with `release`, `ops_published`, `changed_asset_ids`, `deleted_asset_ids`, `carried_op_ids` and `conflicted_op_ids`.

Refusals, none of which you retry on your own:

| Answer | Meaning | What to do |
|---|---|---|
| 409 `changeset_moved` | Something changed after the person looked | Read the changeset, summarise it again, ask again |
| 409 `changeset_conflict` or `changeset_invalidated` | A base moved or another release was published | Nothing was published. Tell the person; a producer must stage again |
| 409 `op_decision_incomplete_item` | Your list names only part of a review item: someone else has an op on the same asset or link | Do not add their op. Tell the person; they decide it on the review screen |
| 409 `op_decision_blocked` or `change_invalid` | An op cannot be approved as it stands | Tell the person which op and why; they decide it on the review screen |
| 409 `merge_in_progress` | Another merge holds the change request | Tell the person, and read the changeset again later |
| 422 | Nothing is approved, or the request is malformed | Read the `reason` |

## Which project

No tool takes a project id: the connection reaches one project. Before you write anything, state that project (`whoami`) in one line, and stop on a mismatch with an expected project (a project the person named, or the repository's binding): when the session has a folder, read the nearest `.coelevate.json` in or above it yourself and compare its `project` with `whoami`.
