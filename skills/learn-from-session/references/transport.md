# Transport for learn-from-session

Every call goes through the Coelevate connector: the MCP server the Coelevate plugin brings (`coelevate-demo`, for the demo environment), or one added by hand (production, another deployment, another agent). Its tools are offered in the session once the person has connected it. Nothing here needs a shell, a program to install or raw HTTP.

## Through the Coelevate connector

**Connecting.** When the Coelevate tools are not offered, the person connects the connector: in Claude Code they type `/mcp`, pick the Coelevate connector (`coelevate-demo`, or the one added by hand for another deployment) and authenticate; in the Claude app they open **Customize**, then **Plugins**, then Coelevate, and connect `coelevate-demo` under its **Connectors** (a connector added by hand is under **Settings**, then **Connectors**). Their browser opens, they choose the project and the permissions on the consent page (OAuth), and the tools appear. Without the tools, stage nothing: say so and stop.

**Credentials.** None to handle. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. Never read a `.env` file, and never ask for a secret in the chat. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`: `context:read` to read and search, `context:write_assets` to stage, `context:open_issues` to open an expert issue, and `context:answer_issues` to stage a change that closes one. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Merging needs `context:review_assets`, which is offered only when the person ticked it there themselves, and this skill never uses it: a connection without it can propose a change and can never land it.

A tool answers with JSON, and a refusal carries the service's status and reason (for example 409 `head_moved`).

| What | Connector tool |
|---|---|
| Which project the connection reaches | `whoami` |
| The kits | `kits` |
| What staging declares: base_release, and each review item's head (items[].head) | `changeset` |
| One staged op in full | `changeset` with `op_ids` |
| Find assets by words | `search` with `query` |
| Find the documents that bear on a question (offered with `knowledge:read`; a deployment with no Knowledge Base says so when called) | `search_knowledge` with `queries`, several phrasings |
| Read the passage you will cite, by its citation | `read_knowledge` with `item` |
| One asset with its links (its `version` is the base_version for an edit) | `read` with `asset_id` |
| The types, their field caps and enum words | `asset_types` |
| Where context came from: every source behind one asset, or the sources matching a session id, file code or words of a title | `sources` with exactly one of `asset_id` or `query` (`limit` only with `query`) |
| The expert issues | `issues` |
| Open an expert issue, or add evidence to one | `issue` with `action` `open` or `add_evidence` |
| Stage a batch | `stage` with `ops`, `provenance` and, when you read it, `expected_release` |
| Keep work out of review while it is refined | `draft` with `action` `create`, `stage` or `publish` |
| Past sessions on this machine | none over the connector: the past-sessions script reads Claude Code's transcripts with your own shell, on this machine, and only when the person asks |

## Staging a batch

Build the batch as a JSON array of up to 100 ops and stage it in one `stage` call, with the session sources the learnings came from in `provenance`. Stage at most 25 ops per run. The `provenance` sources apply to every op in the batch; an op that came from a different file or command can carry its own `sources` list, which the service adds for that op only. The response shows each op's full sources at `staged_by.sources`; an op's own `sources` lists only what was set on it, so an empty one means inherited.

```json
{"rationale": "learnings from this session", "sources": [{"kind": "external", "title": "session <your session identifier> (<its date>): src/jobs/retry.py", "location": "src/jobs/retry.py"}]}
```

Use the session identifier from the session-start message, or from the transcript you picked, so a later `sources` query finds a session already mined. Only when there is none (a chat in the Claude app), name the conversation in the source titles by its date (`session <date>: <what it was about>`).

The tool reads the open changeset right before staging and declares its `base_release` and, on every op that does not carry its own `base_staged_op_id`, the head of that op's asset or link (`items[].head`, or null where nothing is staged). The result echoes `expected_release` and the head each op was sent with (`base_staged_op_ids`, in op order), and the minted ids of the staged ops. A 409 `head_moved` names each item someone staged on since your read: re-read those ops, recompute and stage again. An op whose result equals the last op staged on its asset or link, or, with nothing staged there, the published state, is not staged: the rest of the batch is, and `unchanged_ops` names each op left out with what it `equals`, so an empty `batch_ops` is not a failure. A rejected batch writes nothing.

**Retrying safely.** The tool takes no idempotency key, so after a timeout or a lost answer read `changeset` to see whether the batch landed before you stage again: send again only the ops that are not there. A staged op is never removed: correct it with a new op on top that declares it as its head. To keep an asset whose deletion is staged, stage an `upsert_asset` (a whole write, never a patch: that is a 422 `update_over_a_delete`) that declares the delete as its head; it supersedes the delete. Work you are still refining can wait in a draft, out of review (`draft` with `action` `create`, then `stage`, then `publish` once the person says it is ready); a draft is not private, other writers of the project can read it; the details are in the author-context-assets transport reference.

The server validates every op and answers 422 for a bad one; the detail names the field. `asset_types` is the source of which fields a type requires.

The worked example is a complete request body: pass its `ops` array as `ops` and its `provenance` object as `provenance`. Take `expected_release` and each op's head from `changeset` (or let the tool declare them), never from the example.
