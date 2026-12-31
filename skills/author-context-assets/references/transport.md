# Transport for author-context-assets

Every call goes through the Coelevate connector: the MCP server the Coelevate plugin brings (`coelevate-demo`, for the demo environment), or one added by hand (production, another deployment, another agent). Its tools are offered in the session once the person has connected it. Nothing here needs a shell, a program to install or raw HTTP.

## Through the Coelevate connector

**Connecting.** When the Coelevate tools are not offered, the person connects the connector: in Claude Code they type `/mcp`, pick the Coelevate connector (`coelevate-demo`, or the one added by hand for another deployment) and authenticate; in the Claude app they open **Customize**, then **Plugins**, then Coelevate, and connect `coelevate-demo` under its **Connectors** (a connector added by hand is under **Settings**, then **Connectors**). Their browser opens, they choose the project and the permissions on the consent page (OAuth), and the tools appear. Without the tools, stop before any write and say so.

**Credentials.** None to handle. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. Never read a `.env` file, and never ask for a secret in the chat. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`: `context:read` to read and search, `context:write_assets` to stage and to keep drafts, `context:write_kits` to write a kit or to stage an op carrying a kit action, `context:open_issues` to open an expert issue, add evidence to one or stage an op carrying an `issue_open`, and `context:answer_issues` to answer, close, assign or dismiss one, to see its evidence or to stage an op carrying an `issue_close`. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Merging needs `context:review_assets`, which is offered only when the person ticked it there themselves, and this skill never uses it: a connection without it can propose an asset change and can never land it. A kit is the exception: it is not an asset, and the `kit` tool writes it directly (see the kit-writes reference).

A tool answers with JSON, and a refusal carries the service's status and reason (for example 409 `head_moved`, or 422 with the field it names).

| What | Connector tool |
|---|---|
| Which project the connection reaches, and its scopes | `whoami` |
| The types, their field caps and enum words | `asset_types` |
| One asset with its links (its `version` is the base_version for an edit) | `read` with `asset_id` |
| Find assets by words | `search` with `query` |
| Find the documents that bear on a question (offered with `knowledge:read`; a deployment with no Knowledge Base says so when called) | `search_knowledge` with `queries`, several phrasings |
| Read the passage you will cite, by its citation | `read_knowledge` with `item` |
| What staging declares: base_release, and each review item's head (items[].head) | `changeset` |
| One staged op in full | `changeset` with `op_ids` |
| Where context came from: every source behind one asset, or the sources matching a session id, file code or words of a title | `sources` with exactly one of `asset_id` or `query` (`limit` only with `query`) |
| Stage a batch | `stage` with `ops` (at most 100) and `provenance` |
| Stage against a release you read | `stage` with `expected_release`; an op with no `base_staged_op_id` is given its head |
| The drafts, or one draft with every op it holds | `drafts`, with `draft_id` for one |
| Start a draft | `draft` with `action` `create` |
| Put ops in a draft | `draft` with `action` `stage` and the ops |
| Take one op back out of a draft | `draft` with `action` `retract` |
| Move a draft into review, after the person's yes | `draft` with `action` `publish` |
| Settle another principal's draft: needs `context:review_assets`, only on the person's yes | `draft` with `action` `publish` and `review` |
| Throw a draft away | `draft` with `action` `discard` |
| The kits, and one kit | `kits`, `read` with `kit_id` |
| Create a kit | `kit` with `action` `create` |
| Add members to a kit | `kit` with `action` `add_members` |
| Take a member out of a kit | `kit` with `action` `remove_member` |
| Change a kit's own fields | `kit` with `action` `patch` (`revert` and `retire` likewise) |
| A kit's change history | `journal` with `kit_id` |
| The expert issues, or one issue | `issues`, with `issue_id` for one |
| Open an expert issue | `issue` with `action` `open` (`add_evidence`, `comment`, `patch`, `answer`, `close`, `dismiss` and `reopen` likewise) |
| An issue's history | `issues` with `issue_id`: its `activity` |

## Staging a batch

Build the batch as a JSON array of up to 100 ops and stage it in one `stage` call, with the sources it came from in `provenance`. The `provenance` sources apply to every op in the batch; an op that came from a different document can carry its own `sources` list, which the service adds for that op only. One batch per source document is the simplest layout, not a requirement. The response shows each op's full sources at `staged_by.sources`; an op's own `sources` lists only what was set on it, so an empty one means inherited.

```json
{"rationale": "onboarding", "sources": [{"kind": "external", "title": "handbook.pdf", "file_code": "HB", "location": "section 2"}]}
```

The tool reads the open changeset right before staging and declares its `base_release` and, on every op that does not carry its own `base_staged_op_id`, the head of that op's asset or link (`items[].head`, or null where nothing is staged). The result echoes `expected_release` and the head each op was sent with (`base_staged_op_ids`, in op order), and the minted ids of the staged ops. An op whose result equals the last op staged on its asset or link, or, with nothing staged there, the published state, is not staged: the rest of the batch is, and `unchanged_ops` names each op left out with what it `equals`, so an empty `batch_ops` is not a failure. A rejected batch writes nothing. A 409 `head_moved` names each moved item and the head it has now: re-read those ops, recompute and stage again.

**Retrying safely.** The tool takes no idempotency key, so after a timeout or a lost answer read `changeset` to see whether the batch landed before you stage again: a head read after a first attempt that landed is that attempt's own op, so send again only the ops that are not there. A staged op is never removed: correct it with a new op on top that declares it as its head. To keep an asset whose deletion is staged, stage an `upsert_asset` (a whole write, never a patch: that is a 422 `update_over_a_delete`) that declares the delete as its head; it supersedes the delete.

## Drafts

Keep work you are still refining in a draft of your own, outside review, and publish it into the change request only on the person's yes. The draft belongs to your principal: you through any of your sign-ins, or, for an API key, the project's system through any of its keys. Other writers of the project can read it but only its owner writes into it (403 `draft_owner_only`); a connection with `context:review_assets` may also publish or discard it with `review`, so do not treat a draft as private.

`draft` with `action` `stage` reads the changeset for the heads like `stage`, and takes `provenance` like it; a later op on the same field or object replaces the earlier one in the draft. `draft` with `action` `publish` reads the changeset for `expected_release` (or takes it) and stages every op of the draft into the change request, or none: a refusal (`draft_stale`, `head_moved`, `changeset_full`) leaves the draft as it was, for you to rebase in it and publish again.

The server validates every op and answers 422 for a bad one; the detail names the field. `asset_types` is the source of which fields a type requires.

The worked edit example is a complete request body: pass its `ops` array as `ops` and its `provenance` object as `provenance`. Take `expected_release` and each op's head from `changeset` (or let the tool declare them), never from the example.

## Kit and issue actions on a staged op

An asset op may carry `on_publish` actions, which apply only when that op is published, for example `"on_publish": [{"action": "kit_add", "kit_id": "<kit id>"}]`; `stage` sends them as they are and needs `context:write_kits`, `context:open_issues` or `context:answer_issues` when they ask for it. The kit must be live and the issue neither closed nor dismissed before you stage, so create a new kit first. The rules are in [kit-writes.md](kit-writes.md) and a complete batch in [worked-on-publish-ops.json](worked-on-publish-ops.json).

## Writing a kit directly

A kit is never staged. Write it directly with the `kit` tool for every change no op's action makes: a kit naming assets needs them published first; the sequence, the arguments and the conflict rule are in [kit-writes.md](kit-writes.md). A write names the kit `version` you read as `base_version`; a kit that has moved is refused with 409 `kit_moved`, so read it again and recompute. The connection needs `context:write_kits`.

## Which project

No tool takes a project id: the connection reaches one project. Before you write anything, state that project (`whoami`) in one line, and stop on a mismatch with an expected project (a project the person named, or the repository's binding): when the session has a folder, read the nearest `.coelevate.json` in or above it yourself and compare its `project` with `whoami`.
