# Kits: placed by the ops that publish their assets, or written directly

A kit is a named, versioned selection of assets that an agent is given for one kind of work. It is **not an asset**. It never appears in the changeset, in `asset_types` or in a link op, and a release pins assets only: a kit carries no pin. A kit changes in two ways: an asset op can carry `on_publish` actions that add its asset to a kit or take it out when that op is published (below), and the connector's `kit` tool writes a kit directly, at once, with no review. A kit holds assets of any type except another kit; an expert issue is not an asset and is never a member. Every change to a kit appends a version and a line in its journal (who, when, what, and the `rationale` you gave).

## You keep the kits right

The repository applies the actions an op carries when that op is published. A project can also switch on automatic kit maintenance in its Learning settings (it is off unless someone switches it on), which keeps the members of the project's open kits current after a publish. Do not count on it: unless you know it is on, **you** keep every kit right, and you write every kit as if you were the only one who will ever maintain it. An expert issue stays open until a person settles it or a change that names it is published (see [issue-writes.md](issue-writes.md)). It is never a kit member, and no agent is given one.

## A locked kit

A kit is **open** or **locked**, and open by default. A locked kit refuses every write, from every client (you, a person in Studio, the API, automatic maintenance), with **409 `kit_locked`**, except a `patch` whose only change is `locked: false`, which unlocks it. A person locks a kit to keep it exactly as it is. Never unlock a kit to make your change: when a write is refused with `kit_locked`, stop, tell the human which kit is locked and what you wanted to change, and let them decide. A kit action on a staged op whose kit is locked at publish is skipped with the reason `kit_locked`; nothing else follows from it. Set `locked` only when the person asks for a locked kit.

## Kit and issue actions on an asset op

When you know, at staging time, which kits an asset belongs in or which expert issue it settles or leaves open, attach the change to the asset's own op as `on_publish`. It applies only when a person publishes that op: a rejected op, or one still undecided at the publish, fires nothing (an undecided op carries over, with its actions, to the next change request and fires when a later publish ships it). The asset acted on is always the op's own, so an action names only its target.

```json
"on_publish": [
  {"action": "kit_add", "kit_id": "<kit id>"},
  {"action": "kit_remove", "kit_id": "<kit id>"},
  {"action": "issue_close", "issue_id": "<issue id>"},
  {"action": "issue_open", "title": "The question in a few words", "kind": "missing_knowledge", "detail": "What has to be settled and what it was needed for."}
]
```

| Op | Actions it may carry |
|---|---|
| `upsert_asset`, `update_asset` | all four |
| `delete_asset` | `kit_remove` and `issue_open` (a retired asset cannot join a kit or settle an issue) |
| `create_link`, `update_link`, `delete_link` | none: refused with a 422 naming `on_publish_not_allowed` |

- **The targets must exist when you stage.** A kit must be live and an issue neither closed nor dismissed, else the batch is a 422 `reference_not_found` and nothing is staged; the asset itself may be a create in the same batch. So create a new kit first (empty is fine: a kit with no members is not given to any agent) and then stage the ops that fill it.
- **Scopes.** A kit action needs `context:write_kits`, an `issue_open` `context:open_issues` and an `issue_close` `context:answer_issues`; without them the batch is a 403 `insufficient_scope` naming the scope. The person must have granted them at sign-in; `whoami` lists the connection's `scopes`.
- **Never send an `issue_open` `issue_id`.** The service mints it at stage (it comes back on the staged op) and refuses one you supply with 422 `invalid_context_op`. When you re-stage an op read back from a changeset, drop its `issue_open` `issue_id`.
- **The action list is checked word by word.** An action with a misspelled or extra field is refused, never dropped. The op around it is more tolerant: an older service that does not know `on_publish` drops the field silently and fires nothing, so read the staged op back and check that its `on_publish` is there.
- **An `issue_open` carries the question only.** `title`, `kind` and `detail`, no kit and no evidence: staged ops are read by people who may not see an issue's evidence. Add the quotes to the issue with `add_evidence` once it is open.
- **At publish**, the repository applies the actions after the release is minted, issues first, then one new kit version per kit. When several ops on one asset carry actions on the same kit, the last one wins. An action whose target has gone (a retired kit, a closed issue, an asset retired in the same publish) or whose kit is locked is skipped with a reason and never fails the publish. The merge answer and the settled change request list each action as `publish_action_results`, `applied` or `skipped` with its `reason` (and `reason_code` `kit_locked` for a locked kit). The kit journal records these writes as an automation, naming the release.
- **Review sees them read-only.** The change request shows each op's actions beside the asset; approving the asset lets its placement through, so name the kit in the op's `rationale` when the reason is not obvious.

[worked-on-publish-ops.json](worked-on-publish-ops.json) is a complete batch: a new page added to a kit and settling an expert issue, a patch that adds an existing page to the kit, and a retirement that takes its asset out of the kit and opens the question it leaves.

## Writing a kit directly

Use a direct write for every kit change not tied to a publish: creating, describing, reordering, reverting, locking or retiring a kit, and repairing what the actions did not cover.

1. **A kit can hold only assets that already exist.** An asset that is still only staged does not exist for a kit, and naming one is refused with 422 `reference_not_found`; attach a `kit_add` to its op instead. To check a publish, use `changeset` (nothing open, or your ops gone from it) and `read` with the `asset_id` of one asset you expect.
2. **Take the ids from the service.** An asset keeps the id it was minted with when staged, so the stage responses give them. Re-check rather than trust memory: `search` with its title returns the published asset and its id.
3. **Create or update the kit**, naming members by id.
4. **Read each kit back** with `read` and its `kit_id` and run the coverage checks (every need answered, remove-one, add-one) on what the service actually holds.

## Role follows the asset's type

Leave `role` out. The type's registration says which role a kit holds it in, and the service fills it: most types are held as `contains`, a tool as `offers` (the kit's declared tool pool). An expert issue is never a member. `rank` is optional; an omitted one appends after the last member of that role.

A skill still reaches a tool only through its own `binds` link (a link op from the skill, staged and published like any link). Put each tool a kit's skills bind in the kit as well, and check that yourself: the service does not check at write time that a kit holds every tool its skills bind.

## The writes

Each write is one call of the `kit` tool, its `action` naming the verb. Every write but `create` carries the kit `version` you read as `base_version`.

| Write | `kit` with |
|---|---|
| Create | `action` `create`, `title` (the only required field), and optionally `description`, `tags`, `metadata`, `locked`, the first members as `asset_ids`, and `rationale` |
| Add members | `action` `add_members`, `kit_id`, `base_version`, `asset_ids`, `rationale` |
| Take a member out | `action` `remove_member`, `kit_id`, `base_version`, `asset_id` |
| Change its own fields | `action` `patch`, `kit_id`, `base_version` and any of `title`, `description`, `tags`, `metadata`, `locked` |
| Unlock it | `action` `patch`, `kit_id`, `base_version`, `locked` `false` and nothing else (only when the person asks) |
| Go back to an earlier version | `action` `revert`, `kit_id`, `base_version`, `to_version` (it appends that version as the next one) |
| Retire it | `action` `retire`, `kit_id`, `base_version` |

`journal` with the `kit_id` reads a kit's history. A `create` looks like this:

```json
{
  "action": "create",
  "title": "Handle a cancellation request",
  "description": "Use it when a client cancels or reschedules a booked session.",
  "tags": ["bookings"],
  "metadata": {"workflow": "cancellations"},
  "asset_ids": ["<id of a published page>", "<id of a published skill>"],
  "rationale": "First kit for the cancellation workflow, from the needs map."
}
```

Leave the kit id out (the service mints it) and leave `locked` at its default (open) unless the person asked for a locked kit. A kit whose members still have to be published stays open until they have joined: a `kit_add` to a locked kit is skipped at publish, so a kit locked too early never receives them. Lock it afterwards, once its members are in, and only with the person's yes. Write the `description` as the situations the kit serves, in the words a person would use to ask for that work ("Use it when a client cancels"), never as a topic label.

Each write answers with the kit as it now stands, including its new `version`; use that as the next `base_version` rather than reading again.

## Concurrency: re-read, recompute, send again

A kit that has moved since `base_version` is refused with **409 `kit_moved`** and nothing is written; a person may be editing the same kit. Read it again (`read` with its `kit_id`), recompute your change against what is there now, and send it with the new version. Never retry the same body unchanged, and never overwrite a person's change: when your change and theirs disagree, theirs wins. An unknown kit id is a 404 `kit_not_found`, and so is reading a retired kit without a `version` (its stored versions stay readable with `version`). The `kit` tool never sends a write twice by itself.

## After every publish

A publish changes a kit only through the actions its ops carried (and, where the project switched it on, automatic kit maintenance), so a kit can still be left naming something that no longer applies. After each publish that adds, retires or supersedes assets, for each kit that is not locked (leave a locked kit as it is, and tell the human what it would need):

1. Read `publish_action_results` first (on the merge answer, or on the settled change request): what is `applied` is done, and each `skipped` one, with its `reason`, is yours to repair. Then, for each kit that holds or should hold the published assets:
2. `kits` lists the kits; `read` with a `kit_id` reads one. Its `ignored_members` lists every member the release could not serve, with a `reason`: `retired` (nothing replaced it), `superseded` (a recorded successor is served in its place; `successor_ids` names it) or `unpublished` (a pinned older release does not hold it yet).
3. **Superseded:** add the successor if the kit does not hold it, then remove the old member. Serving already follows the successor, so the kit is not broken in between, but the kit still names the old asset until you repair it.
4. **Retired:** remove the member, and check whether the need it served is now a question to open an expert issue for.
5. **New assets no action placed:** place each in the kits whose needs map it answers, using the needs map and the remove-one and add-one tests. No tool lists "assets in no kit", so work from the assets you or the human just published and from search.
6. Give every write that takes a body a `rationale` that names the release or the change that prompted it (`remove_member` and `retire` carry only the version, so the journal records no rationale for them).

## What this skill set cannot do

- It cannot publish. A human publishes assets and, with them, the actions their ops carry; you write kits directly for the rest.
- A kit write, and a kit action on a staged op, needs the `context:write_kits` scope on the connection; reading a kit or its journal needs `context:read`. A 403 on a kit write means the key lacks `context:write_kits`: tell the human, and do not look for another way.
- Through the Coelevate connector (claude.ai, Cowork), the `kit` tool makes the same direct writes (its `action` is `create`, `patch`, `add_members`, `remove_member`, `revert` or `retire`), with the same `base_version` rule, when the person granted `context:write_kits` at sign-in. Without that permission the connector offers no `kit` tool: tell the human, and do not look for another way.
