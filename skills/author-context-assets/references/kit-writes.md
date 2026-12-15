# Kits: placed by the ops that publish their assets, or written directly

A kit is a named, versioned selection of assets that an agent is given for one kind of work. It is **not an asset**. It never appears in the changeset, in `asset-types` or in a link op, and a release pins assets only: a kit carries no pin. A kit changes in two ways: an asset op can carry `on_publish` actions that add its asset to a kit or take it out when that op is published (below), and the client's `kit` action writes a kit directly, at once, with no review. A kit holds assets of any type except another kit. Every change to a kit appends a version and a line in its journal (who, when, what, and the `rationale` you gave).

## You keep the kits right

The repository applies the actions an op carries when that op is published, and nothing else changes a kit for you. Everything else about a kit is yours: **you** keep it right, and you write every kit as if you were the only one who will ever maintain it. Gaps behave the same way: a gap stays open until a person or you close it through the gap routes (see [gap-writes.md](gap-writes.md)); the service never removes a gap from a kit unless an op's action says so, and a kit that still lists a closed gap reports it as ignored until you remove the member.

## Kit and gap actions on an asset op

When you know, at staging time, which kits an asset belongs in or which gap it closes or opens, attach the change to the asset's own op as `on_publish`. It applies only when a person publishes that op: a rejected op, or one still undecided at the publish, fires nothing (an undecided op carries over, with its actions, to the next change request and fires when a later publish ships it). The asset acted on is always the op's own, so an action names only its target.

```json
"on_publish": [
  {"action": "kit_add", "kit_id": "<kit id>"},
  {"action": "kit_remove", "kit_id": "<kit id>"},
  {"action": "gap_close", "gap_id": "<gap id>"},
  {"action": "gap_open", "title": "A short name for the hole", "kind": "missing_knowledge", "detail": "What is missing and what it was needed for.", "kit_ids": ["<kit id>"]}
]
```

| Op | Actions it may carry |
|---|---|
| `upsert_asset`, `patch_asset` | all four |
| `delete_asset` | `kit_remove` and `gap_open` (a retired asset cannot join a kit or cover a gap) |
| `add_link`, `update_link`, `remove_link` | none: refused with a 422 naming `on_publish_not_allowed` |

- **The targets must exist when you stage.** A kit must be live and a gap open, else the batch is a 422 `reference_not_found` and nothing is staged; the asset itself may be a create in the same batch. So create a new kit first (empty is fine: a kit with no members is not given to any agent) and then stage the ops that fill it.
- **Scopes.** A kit action needs `context:write_kits`, a gap action `context:write_gaps`, and a `gap_open` with `kit_ids` needs both; without them the batch is a 403 `insufficient_scope` naming the scope. `coelevate stage` asks for those scopes itself when the ops carry such actions; the person must have granted them.
- **Never send a `gap_open` `gap_id`.** The service mints it at stage (it comes back on the staged op) and refuses one you supply with 422 `invalid_context_op`. When you re-stage an op read back from a changeset, drop its `gap_open` `gap_id`.
- **The action list is checked word by word.** An action with a misspelled or extra field is refused, never dropped. The op around it is more tolerant: an older service that does not know `on_publish` drops the field silently and fires nothing, so read the staged op back and check that its `on_publish` is there.
- **At publish**, the repository applies the actions after the release is minted, gaps first so a `gap_open` with `kit_ids` is then held by those kits, with one new kit version per kit. When several ops on one asset carry actions on the same kit, the last one wins. An action whose target has gone (a retired kit, a closed gap, an asset retired in the same publish) is skipped with a reason and never fails the publish. The merge answer and the settled change request list each action as `publish_action_results`, `applied` or `skipped` with its `reason`; a `gap_open` held by kits reports once for the gap and once per kit. The kit journal records these writes as an automation, naming the release.
- **Review sees them read-only.** The change request shows each op's actions beside the asset; approving the asset lets its placement through, so name the kit in the op's `rationale` when the reason is not obvious.

[worked-on-publish-ops.json](worked-on-publish-ops.json) is a complete batch: a new page added to a kit and closing a gap, a patch that adds an existing page to the kit, and a retirement that takes its asset out of the kit and opens the gap it leaves.

## Writing a kit directly

Use a direct write for every kit change not tied to a publish: creating, describing, reordering, reverting or retiring a kit, adding a gap you just recorded, and repairing what the actions did not cover.

1. **A kit can hold only assets that already exist.** An asset that is still only staged does not exist for a kit, and naming one is refused with 422 `reference_not_found`; attach a `kit_add` to its op instead. To check a publish, use `coelevate changeset --json` (nothing open, or your ops gone from it) and `coelevate read --asset-id <id> --json` for one asset you expect.
2. **Take the ids from the service.** An asset keeps the id it was minted with when staged, so the stage responses give them. Re-check rather than trust memory: `coelevate search --query "<title>" --json` returns the published asset and its id.
3. **Create or update the kit**, naming members by id.
4. **Read each kit back** with `coelevate read --kit-id <kit id> --json` and run the coverage checks (every need answered, remove-one, add-one) on what the service actually holds.

## Role follows the asset's type

Leave `role` out. The type's registration says which role a kit holds it in, and the service fills it: most types are held as `contains`, a tool as `offers` (the kit's declared tool pool), a gap as `carries` (context the workflow requires and does not have; the agent stops and asks). A gap needs no publish before a kit can hold it. `rank` is optional; an omitted one appends after the last member of that role.

A skill still reaches a tool only through its own `binds` link (a link op from the skill, staged and published like any link). Put each tool a kit's skills bind in the kit as well, and check that yourself: the service does not check at write time that a kit holds every tool its skills bind.

## The writes

Each verb is one request. Every write but `create` carries the kit `version` you read as `base_version`.

```bash
coelevate kit create --body-file kit.json --json
coelevate kit add-members --kit-id <kit id> --body '{"base_version": 1, "members": [{"asset_id": "<id>"}], "rationale": "why"}' --json
coelevate kit remove-member --kit-id <kit id> --asset-id <id> --base-version 2 --json
coelevate kit patch --kit-id <kit id> --body '{"base_version": 3, "description": "..."}' --json
coelevate kit revert --kit-id <kit id> --body '{"base_version": 4, "to_version": 2}' --json
coelevate kit retire --kit-id <kit id> --base-version 4 --json
coelevate kit journal --kit-id <kit id> --json
```

The body of `create` (`title` is the only required field):

```json
{
  "title": "Handle a cancellation request",
  "description": "Use it when a client cancels or reschedules a booked session.",
  "tags": ["bookings"],
  "metadata": {"workflow": "cancellations"},
  "members": [{"asset_id": "<id of a published page>"}, {"asset_id": "<id of a recorded gap>"}],
  "rationale": "First kit for the cancellation workflow, from the needs map."
}
```

Leave `id` out (the service mints it) and leave `auto_maintain` at its default (off). Write the `description` as the situations the kit serves, in the words a person would use to ask for that work ("Use it when a client cancels"), never as a topic label.

Each write answers with the kit as it now stands, including its new `version`; use that as the next `base_version` rather than reading again.

## Concurrency: re-read, recompute, send again

A kit that has moved since `base_version` is refused with **409 `kit_moved`** and nothing is written; a person may be editing the same kit. Read it again (`read --kit-id`), recompute your change against what is there now, and send it with the new version. Never retry the same body unchanged, and never overwrite a person's change: when your change and theirs disagree, theirs wins. An unknown kit id is a 404 `kit_not_found`, and so is reading a retired kit without a `version` (its stored versions stay readable with `version`). The client never sends a kit write twice by itself.

## After every publish

A publish changes a kit only through the actions its ops carried, so a kit can still be left naming something that no longer applies. After each publish that adds, retires or supersedes assets:

1. Read `publish_action_results` first (on the merge answer, or on the settled change request): what is `applied` is done, and each `skipped` one, with its `reason`, is yours to repair. Then, for each kit that holds or should hold the published assets:
2. `coelevate kits --json` lists the kits; `coelevate read --kit-id <kit id> --json` reads one. Its `ignored_members` lists every member the release could not serve, with a `reason`: `retired` (nothing replaced it), `superseded` (a recorded successor is served in its place; `successor_ids` names it) or `unpublished` (a pinned older release does not hold it yet).
3. **Superseded:** add the successor if the kit does not hold it, then remove the old member. Serving already follows the successor, so the kit is not broken in between, but the kit still names the old asset until you repair it.
4. **Retired (an asset, or a gap that was closed):** remove the member, and check whether the need it served is now a gap to record.
5. **New assets no action placed:** place each in the kits whose needs map it answers, using the needs map and the remove-one and add-one tests. The client has no listing of "assets in no kit", so work from the assets you or the human just published and from search.
6. Give every write that takes a body a `rationale` that names the release or the change that prompted it (`remove-member` and `retire` carry only the version, so the journal records no rationale for them).

## What this skill set cannot do

- It cannot publish. A human publishes assets and, with them, the actions their ops carry; you write kits directly for the rest.
- A kit write, and a kit action on a staged op, needs the `context:write_kits` scope on the API key; reading a kit or its journal needs `context:read`. A 403 on a kit write means the key lacks `context:write_kits`: tell the human, and do not look for another way.
- Through the Coelevate connector (claude.ai, Cowork), the `kit` tool makes the same direct writes (its `action` is `create`, `patch`, `add_members`, `remove_member`, `revert` or `retire`), with the same `base_version` rule, when the person granted `context:write_kits` at sign-in. Without that permission the connector offers no `kit` tool: tell the human, and do not look for another way.
