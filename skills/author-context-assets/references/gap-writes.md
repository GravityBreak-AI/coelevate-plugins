# Writing gaps

A gap is context debt: something a workflow needs and the sources do not answer. It is **not an asset**. It never appears in the changeset, in `asset_types`, in the graph or in a link op, and a staged op whose own target is a gap (`upsert_asset` of type `gap`, `update_asset` or `delete_asset` on a gap id, or a link to or from one) is refused with 422 `gap_is_not_an_asset` and stages nothing. A gap is written directly: it takes effect at once and needs no review, so it is journalled with who wrote it (a person or an automation). The one other way a gap changes is an action on a staged asset op (below), which applies only when that op is published.

Writing a gap needs the `context:write_gaps` scope; reading gaps needs only `context:read`. Through the Coelevate connector, `gaps` and `journal` read them and the `gap` tool writes them (`action` `create`, `patch`, `retire` or `revert`, with the fields and the `base_version` rule below) when the person granted `context:write_gaps` at sign-in; without it, ask the human to record or close the gap in the Workspace Gaps section and say what to write. The routes below are what the tool calls, for reference.

| Act | Route | Body |
|---|---|---|
| Record | `POST /context/v1/gaps` | `title` (a short name for the hole, not blank; the [API reference](https://docs.coelevate.ai/api-reference/context-repository/record-a-gap) states its length limit), `kind`, `detail`, optional `evidence`, `rationale` |
| Edit | `PATCH /context/v1/gaps/{id}` | `base_version` and the fields to change |
| Close | `POST /context/v1/gaps/{id}/retire` | `base_version`, `covered_by` (optional: the ids of assets of the closing release that cover the debt), `rationale` (the closing note, a sentence on what closed it) |
| Revert | `POST /context/v1/gaps/{id}/revert` | `base_version`, `to_version` |
| Read | `GET /context/v1/gaps?state=open\|retired\|all`, `GET /context/v1/gaps/{id}`, `GET /context/v1/gaps/{id}/journal` | |

Every write but a record names the gap `version` you read as `base_version`; a gap that moved is a 409 `gap_moved`: read it again and reapply. Recording the same open hole twice (same `kind` and `detail`) is a 409 `duplicate_key` naming the gap that already holds it: read that one instead.

**Closing or opening a gap when an asset is published.** When the asset you are staging is what covers a gap, put `{"action": "gap_close", "gap_id": "<gap id>"}` in its op's `on_publish`; when retiring or changing an asset leaves a hole, put `{"action": "gap_open", "title": "...", "kind": "...", "detail": "...", "kit_ids": ["<kit id>"]}` there (`kit_ids` optional: the kits that should carry the new gap). The gap to close must be open when you stage, the action needs `context:write_gaps` (and `context:write_kits` too when `kit_ids` is set), and a `gap_open` never names its own `gap_id`: the service mints it. At publish a closed gap records the op's asset as `covered_by` and the minted release as `closed_release`; a rejected or undecided op closes and opens nothing. A `gap_open` whose words another open gap already holds is skipped and reported, and its kits are not given the existing gap. The rules shared with kit actions are in [kit-writes.md](kit-writes.md).

**Releases.** A gap records the context release it was opened under (`opened_release`, the latest release when you leave it out) and the release that closed it (`closed_release`, empty while the gap is open). They are history, not a pin: a kit is served its gaps as they are now.

**Closing.** Close a gap when its debt is gone: usually because something that covers it is published, sometimes because it no longer applies. A closure may name the assets that cover the debt (it needs none; each id must be an asset of the closing release, else the write is a 422 naming it) and should carry a one-sentence closing note in `rationale`. A direct close records the latest release as the one that closed it, and changes no kit: a kit that still lists the gap reports it as ignored until its member is removed. The same hole found again after a gap closed is a new gap, with its own id.

**Kits.** A kit holds a gap as a carried member (see [kit-writes.md](kit-writes.md)); a gap names no kit, and a create that sends `kit_ids` is refused. To put a gap in a kit, add it through the kit members call with the gap's id (the kit holds it with the role `carries`); that kit write needs the `context:write_kits` scope.
