# Transport for author-context-assets

Every call goes through the `coelevate` command-line client. It is the one way these skills reach the service: it fetches the token, sends the request and prints the answer, so nothing here needs raw HTTP. The client is the `coelevate-cli` package on PyPI, pinned to version 0.13.0. Install it once with `uv tool install coelevate-cli==0.13.0`, so that a bare `coelevate` is on your PATH, and check it with `coelevate --version` (run `uv tool update-shell` if uv warns that its tool directory is not on PATH). Without that install, `uvx --from coelevate-cli==0.13.0 coelevate` runs the pinned client for one command and leaves nothing on your PATH: write it in place of `coelevate` in every command below. The package and its command have different names, so `uvx` needs `--from`: without it, it fails. If `uv` itself is missing, install it first (https://docs.astral.sh/uv/getting-started/installation/).

## Credentials

A person signs in once with `coelevate init`, run in the folder they work in: it opens their browser, they choose the project on the consent page, and the client keeps the sign-in in the operating system's keyring and binds the folder to that project. Nothing is copied into a file and no secret is shown. A project API key in the environment (or in a `.env` file in the session directory) is the route for CI and servers, and wins when it is complete (id, secret and API URL):

| Variable | Holds |
|---|---|
| `COELEVATE_CLIENT_ID` | the key id |
| `COELEVATE_CLIENT_SECRET` | the key secret (set it without echoing, for example `read -rs`) |
| `COELEVATE_TOKEN_URL` | optional: the token endpoint (or `--token-url`); unless set it is `<API URL>/oauth/token` |
| `COELEVATE_API_URL` | the public API origin, required (or `--api-url`) |

The key needs the `context:read` scope to read and search, `context:write_assets` to stage and to keep drafts, `context:write_kits` to write a kit or to stage an op carrying a kit action, and `context:write_gaps` to write a gap or to stage an op carrying a gap action; the client asks for the scopes each action needs, reading the ops to see which actions they carry. If neither a sign-in nor a variable is there, the client exits with code 2 and says to run `coelevate init` or names the missing variable: stop and ask the human, and do not look for credentials anywhere else. Merging needs `context:review_assets`, a scope a person grants explicitly and this skill never uses: a key without it can propose an asset change and can never land it. A kit is the exception: it is not an asset, and `coelevate kit` writes it directly (see the kit-writes reference).

Pass `--json` for one compact JSON document on stdout. A failure is a JSON object on stderr. Exit codes: `0` success; `1` the service or token endpoint refused the request or was unreachable; `2` the command could not run (bad usage, missing configuration, unreadable input file): fix the command, do not retry it unchanged.

## Calls

```bash
# Discover types, field caps and enum words
coelevate asset-types --json

# Read an asset (its `version` is the base_version for an edit); --links adds its edges
coelevate read --asset-id <asset id> --links --json

# What staging declares: base_release, and each review item's head (items[].head)
coelevate changeset --json

# Where context came from: every source behind one asset, or the sources whose title, reference,
# location or file code contain the text, with the assets each one fed (a 404 means an older service)
coelevate sources --asset-id <asset id> --json
coelevate sources --query "<session id, file code or words of a title>" --json
```

## Staging a batch

Write the batch as a JSON array of up to 100 ops in a file and stage it in one request, with the sources it came from. The `--provenance` sources apply to every op in the batch; an op that came from a different document can carry its own `sources` list in the ops file, which the service adds for that op only. One batch per source document is the simplest layout, not a requirement. The response shows each op's full sources at `staged_by.sources`; an op's own `sources` lists only what was set on it, so an empty one means inherited.

```bash
coelevate stage --ops-file ops.json \
  --provenance '{"rationale":"onboarding","sources":[{"kind":"external","title":"handbook.pdf","file_code":"HB","location":"section 2"}]}' --json
```

The client reads the open changeset right before staging and declares its `base_release` and, on every op that does not carry its own `base_staged_op_id`, the head of that op's asset or link (`items[].head`, or null where nothing is staged). The result echoes `expected_release` and the head each op was sent with (`base_staged_op_ids`, in op order), and the minted ids of the staged ops. An op whose result equals the last op staged on its asset or link, or, with nothing staged there, the published state, is not staged: the rest of the batch is, and `unchanged_ops` names each op left out with what it `equals`, so an empty `batch_ops` is not a failure. A rejected batch writes nothing. A 409 `head_moved` names each moved item and the head it has now: re-read those ops, recompute and stage again.

**Retrying safely.** A retry deduplicates only if it is the same request, so `--idempotency-key` is accepted only together with `--expected-release` and a `base_staged_op_id` on every op in the file (otherwise the client sends nothing and exits 2): read once, write each op's head into the ops file, then stage with the pin and the key, and on any retry send the same key, the same release and the same ops. A head read again after a first attempt that landed would be that attempt's own op, so it is never read twice:

```bash
coelevate changeset --json          # note base_release, and each item's head
coelevate stage --ops-file ops.json --idempotency-key import-1 \
  --expected-release 3 --json
```

If the service answers 409 `idempotency_key_reused`, the key already belongs to a different request: resend the first attempt exactly, or pick a new key. A staged op is never removed: correct it with a new op on top that declares it as its head. To keep an asset whose deletion is staged, stage an `upsert_asset` (a whole write, never a patch: that is a 422 `patch_over_a_delete`) that declares the delete as its head; it supersedes the delete.

## Drafts

Keep work you are still refining in a draft of your own, outside review, and publish it into the change request only on the person's yes. The draft belongs to your principal: you through any of your sign-ins, or, for an API key, the project's system through any of its keys. Other writers of the project can read it but only its owner writes into it (403 `draft_owner_only`); a credential with `context:review_assets` may also publish or discard it with `--review`, so do not treat a draft as private.

```bash
coelevate draft create --name "Autofattura TD17" --description "Still being checked with finance." --json
coelevate draft stage --draft-id <draft id> --ops-file ops.json --json      # heads declared as for stage
coelevate draft show --draft-id <draft id> --json                          # every op it holds, with its draft_op_id
coelevate draft retract --draft-id <draft id> --draft-op <draft op id> --json
coelevate draft publish --draft-id <draft id> --json                       # all or nothing, after the person's yes
coelevate draft discard --draft-id <draft id> --json
coelevate draft publish --draft-id <draft id> --review --json              # another principal's draft: needs context:review_assets, only on the person's yes
coelevate draft list --json
```

`draft stage` reads the changeset for the heads like `stage`, and takes `--provenance` like it; `--idempotency-key` makes a retry of `draft stage` (heads written into every op) or of `draft publish` (with `--expected-release`) safe, and reusing a key with changed heads is a 409 `idempotency_key_reused`; a later op on the same field or object replaces the earlier one in the draft. `draft publish` reads the changeset for `expected_release` (or takes `--expected-release`) and stages every op of the draft into the change request, or none: a refusal (`draft_stale`, `head_moved`, `changeset_full`) leaves the draft as it was, for you to rebase in it and publish again.

The server validates every op and answers 422 for a bad one; the detail names the field. `asset-types --json` is the source of which fields a type requires.

The worked edit example is a complete request body; the client takes the pieces separately: put its `ops` array in its own file for `--ops-file` and pass its `provenance` object to `--provenance`. Take `expected_release` and each op's head from `changeset --json` (or let the client declare them), never from the example.

## Kit and gap actions on a staged op

An asset op in the ops file may carry `on_publish` actions, which apply only when that op is published; `coelevate stage` sends them as they are and asks for `context:write_kits` or `context:write_gaps` when they need it. The kit must be live and the gap open before you stage, so create a new kit first. The rules are in [kit-writes.md](kit-writes.md) and a complete batch in [worked-on-publish-ops.json](worked-on-publish-ops.json).

```bash
coelevate stage --ops-file ops.json --json   # an op with "on_publish": [{"action": "kit_add", "kit_id": "<kit id>"}]
```

## Writing a kit directly

A kit is never staged. Write it directly for every change no op's action makes: a kit naming assets needs them published first; the sequence, the request bodies and the conflict rule are in [kit-writes.md](kit-writes.md).

```bash
coelevate kit create --body-file kit.json --json
coelevate kit add-members --kit-id <kit id> --body '{"base_version": 1, "members": [{"asset_id": "<id>"}]}' --json
coelevate kit remove-member --kit-id <kit id> --asset-id <id> --base-version 2 --json
```

A write names the kit `version` you read as `base_version`; a kit that has moved is refused with 409 `kit_moved`, so read it again and recompute. The key needs `context:write_kits`.

## Which project

No command takes a project id: the key reaches one project. Before you write anything, state that project (`coelevate whoami --json` on a newer client, otherwise the `<project>` segment of a kit's `name` in `coelevate kits --json`), confirm it with the human, and stop on a mismatch with the repository's binding.

## Through the Coelevate connector (claude.ai, Cowork)

**If the Coelevate connector tools are offered in this session, use them, whether or not it has a shell; use the `coelevate` command only when they are not.** The Coelevate plugin brings the connector, so this is the usual case: the Claude app (chat, Cowork and Claude Code inside it) and Claude Code in a terminal. Nothing in this skill then needs the `coelevate` command, and the session-start hook does not report the connector's project, so start-session does that job.

**Credentials.** None to handle. The person signed in when they added the connector (OAuth): on the consent page they chose the project and the permissions. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Review (`approve`, `merge`) is offered only when they ticked it there themselves: the page lists it only when the app asks for it, and never ticks it for them.

A tool answers with the same JSON the client prints with `--json`, and a refusal carries the service's status and reason (for example 409 `head_moved`), handled as this skill says for the client.

| Client command | Connector tool |
|---|---|
| `coelevate whoami --json` | `whoami` |
| `coelevate asset-types --json` | `asset_types` |
| `coelevate sources --asset-id <asset id> --json`, `coelevate sources --query "<text>" --json` | `sources` with exactly one of `asset_id` or `query` (`limit` only with `query`) |
| `coelevate search --query "<topic>" --json` | `search` with `query` |
| `coelevate read --asset-id <asset id> --links --json` | `read` with `asset_id` (its links come with it) |
| `coelevate changeset --json` | `changeset` |
| `coelevate changeset --show-op <op id> --json` | `changeset` with `op_ids` |
| `coelevate stage --ops-file ops.json --provenance '<json>' --json` | `stage` with `ops` (the JSON array inline, not a file, at most 100) and `provenance` |
| `coelevate stage --ops-file ops.json --expected-release 3 --json` | `stage` with `expected_release`; an op with no `base_staged_op_id` is given its head, as the client does |
| `coelevate stage --ops-file ops.json --idempotency-key import-1 --expected-release 3 --json` | none: the tool takes no idempotency key, so after a timeout read `changeset` to see whether the batch landed before you stage again |
| `coelevate draft list --json`, `coelevate draft show --draft-id <draft id> --json` | `drafts`, with `draft_id` for one |
| `coelevate draft create --name "<name>" --description "<one line>" --json` | `draft` with `action` `create` |
| `coelevate draft stage --draft-id <draft id> --ops-file ops.json --json` | `draft` with `action` `stage` and the ops inline |
| `coelevate draft retract --draft-id <draft id> --draft-op <draft op id> --json` | `draft` with `action` `retract` |
| `coelevate draft publish --draft-id <draft id> --json` | `draft` with `action` `publish`, after the person's yes |
| `coelevate draft publish --draft-id <draft id> --review --json` | `draft` with `action` `publish` and `review`: needs `context:review_assets` |
| `coelevate draft discard --draft-id <draft id> --json` | `draft` with `action` `discard` |
| `coelevate kits --json`, `coelevate read --kit-id <kit id> --json` | `kits`, `read` with `kit_id` |
| `coelevate kit create --body-file kit.json --json` | `kit` with `action` `create` |
| `coelevate kit add-members --kit-id <kit id> --body '<json>' --json` | `kit` with `action` `add_members` |
| `coelevate kit remove-member --kit-id <kit id> --asset-id <id> --base-version 2 --json` | `kit` with `action` `remove_member` |
| `coelevate kit patch --kit-id <kit id> --body-file kit.json --json` | `kit` with `action` `patch` (`revert` and `retire` likewise) |
| `coelevate kit journal --kit-id <kit id> --json` | `journal` with `kit_id` |
| `coelevate gap list --json`, `coelevate gap get --gap-id <gap id> --json` | `gaps`, with `gap_id` for one |
| `coelevate gap create --body-file gap.json --json` | `gap` with `action` `create` (`patch`, `retire` and `revert` likewise) |
| `coelevate gap journal --gap-id <gap id> --json` | `journal` with `gap_id` |
