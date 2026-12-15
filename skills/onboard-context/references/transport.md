# Transport for onboard-context

Every call goes through the `coelevate` command-line client. It is the one way these skills reach the service: it fetches the token, sends the request and prints the answer, so nothing here needs raw HTTP. The client is the `coelevate-cli` package on PyPI, pinned to version 0.14.0. Install it once with `uv tool install coelevate-cli==0.14.0`, so that a bare `coelevate` is on your PATH, and check it with `coelevate --version` (run `uv tool update-shell` if uv warns that its tool directory is not on PATH). Without that install, `uvx --from coelevate-cli==0.14.0 coelevate` runs the pinned client for one command and leaves nothing on your PATH: write it in place of `coelevate` in every command below. The package and its command have different names, so `uvx` needs `--from`: without it, it fails. If `uv` itself is missing, install it first (https://docs.astral.sh/uv/getting-started/installation/).

## Credentials

A person signs in once with `coelevate init`, run in the folder they work in: it opens their browser, they choose the project on the consent page, and the client keeps the sign-in in the operating system's keyring and binds the folder to that project. Nothing is copied into a file and no secret is shown. A project API key in the environment (or in a `.env` file in the session directory) is the route for CI and servers, and wins when it is complete (id, secret and API URL):

| Variable | Holds |
|---|---|
| `COELEVATE_CLIENT_ID` | the key id |
| `COELEVATE_CLIENT_SECRET` | the key secret (set it without echoing, for example `read -rs`) |
| `COELEVATE_TOKEN_URL` | optional: the token endpoint (or `--token-url`); unless set it is `<API URL>/oauth/token` |
| `COELEVATE_API_URL` | the public API origin, required (or `--api-url`) |

The key needs the `context:read` scope to read and search, `context:write_assets` to stage, `context:write_kits` to write a kit or to stage an op carrying a kit action, and `context:write_gaps` to record a gap; the client asks for the scopes each action needs, reading the ops to see which actions they carry. If neither a sign-in nor a variable is there, the client exits with code 2 and says to run `coelevate init` or names the missing variable: stop and ask the human, and do not look for credentials anywhere else. Merging needs `context:review_assets`, a scope a person grants explicitly and this skill never uses: a key without it can propose an asset change and can never land it. A kit is the exception: it is not an asset, and `coelevate kit` writes it directly (see the kit-writes reference).

Pass `--json` for one compact JSON document on stdout. A failure is a JSON object on stderr. Exit codes: `0` success; `1` the service or token endpoint refused the request or was unreachable; `2` the command could not run (bad usage, missing configuration, unreadable input file): fix the command, do not retry it unchanged.

## Calls

```bash
# Discover types, field caps and enum words
coelevate asset-types --json

# Search before creating (it matches words, so try more than one phrasing)
coelevate search --query "refund policy" --asset-type knowledge_page --max-results 5 --json

# Read one asset with its version and links
coelevate read --asset-id <asset id> --links --json

# Read the open changeset (base_release, each item's head, staged ops)
coelevate changeset --json

# Where context came from: every source behind one asset, or the sources whose title, reference,
# location or file code contain the text, with the assets each one fed (a 404 means an older service)
coelevate sources --asset-id <asset id> --json
coelevate sources --query "<session id, file code or words of a title>" --json
```

There is no command that lists every asset of a type; use `search`. Onboarding stages batches, which is what lets new assets reference each other by their batch handle (the `title`, or a skill's `name`) and what carries one source document's provenance. The worked example files in this skill are complete request bodies; the client takes the pieces separately: put the `ops` array in its own file for `--ops-file` (for example `jq .ops worked-example-ops.json > ops.json`) and pass the `provenance` object to `--provenance`. Their `expected_release` and each op's `base_staged_op_id` are placeholders: take real values from `changeset --json`, or drop the heads from the ops file (`jq '.ops | map(del(.base_staged_op_id))'`) and let the client declare them; an op that carries the field is sent with it as written.

## Staging a batch

Write the batch as a JSON array of up to 100 ops in a file and stage it in one request, with the sources it came from. The `--provenance` sources apply to every op in the batch; an op that came from a different document can carry its own `sources` list in the ops file, which the service adds for that op only. One batch per source document is the simplest layout, not a requirement. The response shows each op's full sources at `staged_by.sources`; an op's own `sources` lists only what was set on it, so an empty one means inherited.

```bash
coelevate stage --ops-file ops.json \
  --provenance '{"rationale":"onboarding","sources":[{"kind":"external","title":"handbook.pdf","file_code":"HB","location":"section 2"}]}' --json
```

The client reads the open changeset right before staging and declares its `base_release` and, on every op that does not carry its own `base_staged_op_id`, the head of that op's asset or link (`items[].head`, or null where nothing is staged). The result echoes `expected_release` and the head each op was sent with (`base_staged_op_ids`, in op order), and the minted ids of the staged ops. A 409 `head_moved` names each item someone staged on since your read: re-read those ops, recompute and stage again. An op whose result equals the last op staged on its asset or link, or, with nothing staged there, the published state, is not staged: the rest of the batch is, and `unchanged_ops` names each op left out with what it `equals`, so an empty `batch_ops` is not a failure. A rejected batch writes nothing.

**Retrying safely.** A retry deduplicates only if it is the same request, so `--idempotency-key` is accepted only together with `--expected-release` and a `base_staged_op_id` on every op in the file (otherwise the client sends nothing and exits 2). Read once, write each op's head into the ops file, then stage with the pin and the key, and on any retry send the same key, the same release and the same ops:

```bash
coelevate changeset --json          # note base_release, and each item's head
coelevate stage --ops-file ops.json --idempotency-key import-1 \
  --expected-release 3 --json
```

If the service answers 409 `idempotency_key_reused`, the key already belongs to a different request: resend the first attempt exactly, or pick a new key. A staged op is never removed: correct it with a new op on top that declares it as its head. To keep an asset whose deletion is staged, stage an `upsert_asset` (a whole write, never a patch: that is a 422 `patch_over_a_delete`) that declares the delete as its head; it supersedes the delete. Work you are still refining can wait in a draft, out of review (`coelevate draft create`, `draft stage`, `draft publish` once the person says it is ready); a draft is not private, other writers of the project can read it; the commands are in the author-context-assets transport reference.

## Kits: created first, filled by the ops

A kit is written directly, never staged. Create it before staging (a body with its `title`, `description`, `rationale` and, as members, the gaps it carries and the already-published assets it needs), then give each staged op whose asset it holds `"on_publish": [{"action": "kit_add", "kit_id": "<kit id>"}]`; the actions apply when a person publishes the ops. `coelevate stage` asks for `context:write_kits` when the ops carry kit actions. A direct write that names an asset needs the asset published first; the request bodies and the conflict rule are in [kit-writes.md](../../author-context-assets/references/kit-writes.md).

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
| Reading the documents from a folder | none: read the folder with your own file tools when the session has one, otherwise the files the person attached to the conversation |
| `coelevate whoami --json` | `whoami` |
| `coelevate asset-types --json` | `asset_types` |
| `coelevate sources --asset-id <asset id> --json`, `coelevate sources --query "<text>" --json` | `sources` with exactly one of `asset_id` or `query` (`limit` only with `query`) |
| `coelevate search --query "refund policy" --asset-type knowledge_page --max-results 5 --json` | `search` with `query` and `asset_type` |
| `coelevate read --asset-id <asset id> --links --json` | `read` with `asset_id` |
| `coelevate changeset --json` | `changeset` |
| `coelevate changeset --show-op <op id> --json` | `changeset` with `op_ids` |
| `coelevate stage --ops-file ops.json --provenance '<json>' --json` | `stage` with `ops` inline (the worked example's `ops` array as it is) and `provenance` |
| `coelevate stage --ops-file ops.json --idempotency-key import-1 --expected-release 3 --json` | none: the tool takes no idempotency key, so after a timeout read `changeset` to see whether the batch landed before you stage again |
| `coelevate draft create --name "<name>" --json` and the other draft commands | `draft` with its `action`; `drafts` lists them |
| `coelevate kit create --body-file kit.json --json` | `kit` with `action` `create` |
| `coelevate kit add-members --kit-id <kit id> --body '<json>' --json` | `kit` with `action` `add_members` |
| `coelevate kit remove-member --kit-id <kit id> --asset-id <id> --base-version 2 --json` | `kit` with `action` `remove_member` |
| `coelevate read --kit-id <kit id> --json` | `read` with `kit_id` |
| `coelevate gap create --body-file gap.json --json` | `gap` with `action` `create` |
