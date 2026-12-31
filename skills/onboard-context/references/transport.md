# Transport for onboard-context

Every call goes through the Coelevate connector: the MCP server the Coelevate plugin brings (`coelevate-demo`, for the demo environment), or one added by hand (production, another deployment, another agent). Its tools are offered in the session once the person has connected it. Nothing here needs a shell, a program to install or raw HTTP.

## Through the Coelevate connector

**Connecting.** When the Coelevate tools are not offered, the person connects the connector: in Claude Code they type `/mcp`, pick the Coelevate connector (`coelevate-demo`, or the one added by hand for another deployment) and authenticate; in the Claude app they open **Customize**, then **Plugins**, then Coelevate, and connect `coelevate-demo` under its **Connectors** (a connector added by hand is under **Settings**, then **Connectors**). Their browser opens, they choose the project and the permissions on the consent page (OAuth), and the tools appear. Without the tools, stop before any write and say so.

**Credentials.** None to handle. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. Never read a `.env` file, and never ask for a secret in the chat. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`: `context:read` to read and search, `context:write_assets` to stage, `context:write_kits` to write a kit or to stage an op carrying a kit action, and `context:open_issues` to open an expert issue. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Merging needs `context:review_assets`, which is offered only when the person ticked it there themselves, and this skill never uses it: a connection without it can propose a change and can never land it. A kit is the exception: it is not an asset, and the `kit` tool writes it directly (see the kit-writes reference).

A tool answers with JSON, and a refusal carries the service's status and reason (for example 409 `head_moved`).

| What | Connector tool |
|---|---|
| Reading the documents | none: read the folder with your own file tools when the session has one, otherwise the files the person attached to the conversation; they stay on this machine |
| Which project the connection reaches | `whoami` |
| The types, their field caps and enum words | `asset_types` |
| Search before creating (it matches words, so try more than one phrasing) | `search` with `query` and `asset_type` |
| Find the documents that bear on a question (offered with `knowledge:read`; a deployment with no Knowledge Base says so when called) | `search_knowledge` with `queries`, several phrasings |
| Read the passage you will cite, by its citation | `read_knowledge` with `item` |
| One asset with its version and links | `read` with `asset_id` |
| The open changeset (base_release, each item's head, staged ops) | `changeset` |
| One staged op in full | `changeset` with `op_ids` |
| Where context came from: every source behind one asset, or the sources matching a file code or words of a title | `sources` with exactly one of `asset_id` or `query` (`limit` only with `query`) |
| Stage a batch | `stage` with `ops` (the worked example's `ops` array as it is) and `provenance` |
| Keep work out of review while it is refined | `draft` with its `action`; `drafts` lists them |
| Create a kit | `kit` with `action` `create` |
| Add members to a kit | `kit` with `action` `add_members` |
| Take a member out of a kit | `kit` with `action` `remove_member` |
| One kit | `read` with `kit_id` |
| The expert issues already asked | `issues` with a `query`, or without one to list them |
| Open an expert issue | `issue` with `action` `open` |

There is no tool that lists every asset of a type in one answer; use `search`, or `assets` to page through. Onboarding stages batches, which is what lets new assets reference each other by their batch handle (the `title`, or a skill's `name`) and what carries one source document's provenance. The worked example files in this skill are complete request bodies: pass the `ops` array as `ops` and the `provenance` object as `provenance`. Their `expected_release` and each op's `base_staged_op_id` are placeholders: take real values from `changeset`, or drop the heads from the ops and let the tool declare them; an op that carries the field is sent with it as written.

## Staging a batch

Build the batch as a JSON array of up to 100 ops and stage it in one `stage` call, with the sources it came from in `provenance`. The `provenance` sources apply to every op in the batch; an op that came from a different document can carry its own `sources` list, which the service adds for that op only. One batch per source document is the simplest layout, not a requirement. The response shows each op's full sources at `staged_by.sources`; an op's own `sources` lists only what was set on it, so an empty one means inherited.

```json
{"rationale": "onboarding", "sources": [{"kind": "external", "title": "handbook.pdf", "file_code": "HB", "location": "section 2"}]}
```

The tool reads the open changeset right before staging and declares its `base_release` and, on every op that does not carry its own `base_staged_op_id`, the head of that op's asset or link (`items[].head`, or null where nothing is staged). The result echoes `expected_release` and the head each op was sent with (`base_staged_op_ids`, in op order), and the minted ids of the staged ops. A 409 `head_moved` names each item someone staged on since your read: re-read those ops, recompute and stage again. An op whose result equals the last op staged on its asset or link, or, with nothing staged there, the published state, is not staged: the rest of the batch is, and `unchanged_ops` names each op left out with what it `equals`, so an empty `batch_ops` is not a failure. A rejected batch writes nothing.

**Retrying safely.** The tool takes no idempotency key, so after a timeout or a lost answer read `changeset` to see whether the batch landed before you stage again: send again only the ops that are not there. A staged op is never removed: correct it with a new op on top that declares it as its head. To keep an asset whose deletion is staged, stage an `upsert_asset` (a whole write, never a patch: that is a 422 `update_over_a_delete`) that declares the delete as its head; it supersedes the delete. Work you are still refining can wait in a draft, out of review (`draft` with `action` `create`, then `stage`, then `publish` once the person says it is ready); a draft is not private, other writers of the project can read it; the details are in the author-context-assets transport reference.

The server validates every op and answers 422 for a bad one; the detail names the field. `asset_types` is the source of which fields a type requires.

## Kits: created first, filled by the ops

A kit is written directly, never staged. Create it before staging (`kit` with `action` `create`: its `title`, `description`, a `rationale` and, as members in `asset_ids`, the already-published assets it needs; a kit never holds an expert issue), then give each staged op whose asset it holds `"on_publish": [{"action": "kit_add", "kit_id": "<kit id>"}]`; the actions apply when a person publishes the ops. `stage` needs `context:write_kits` when the ops carry kit actions. A direct write that names an asset needs the asset published first; the arguments and the conflict rule are in [kit-writes.md](../../author-context-assets/references/kit-writes.md). A write names the kit `version` you read as `base_version`; a kit that has moved is refused with 409 `kit_moved`, so read it again and recompute.

## Which project

No tool takes a project id: the connection reaches one project. Before you write anything, state that project (`whoami`) in one line, and stop on a mismatch with an expected project (a project the person named, or the repository's binding): when the session has a folder, read the nearest `.coelevate.json` in or above it yourself and compare its `project` with `whoami`.
