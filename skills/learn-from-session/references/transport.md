# Transport for learn-from-session

Every call goes through the `coelevate` command-line client. It is the one way these skills reach the service: it fetches the token, sends the request and prints the answer, so nothing here needs raw HTTP. The client is the `coelevate-cli` package on PyPI, pinned to version 0.14.0. Install it once with `uv tool install coelevate-cli==0.14.0`, so that a bare `coelevate` is on your PATH, and check it with `coelevate --version` (run `uv tool update-shell` if uv warns that its tool directory is not on PATH). Without that install, `uvx --from coelevate-cli==0.14.0 coelevate` runs the pinned client for one command and leaves nothing on your PATH: write it in place of `coelevate` in every command below. The package and its command have different names, so `uvx` needs `--from`: without it, it fails. If `uv` itself is missing, install it first (https://docs.astral.sh/uv/getting-started/installation/).

## Credentials

A person signs in once with `coelevate init`, run in the folder they work in: it opens their browser, they choose the project on the consent page, and the client keeps the sign-in in the operating system's keyring and binds the folder to that project. Nothing is copied into a file and no secret is shown. A project API key in the environment (or in a `.env` file in the session directory) is the route for CI and servers, and wins when it is complete (id, secret and API URL):

| Variable | Holds |
|---|---|
| `COELEVATE_CLIENT_ID` | the key id |
| `COELEVATE_CLIENT_SECRET` | the key secret (set it without echoing, for example `read -rs`) |
| `COELEVATE_TOKEN_URL` | optional: the token endpoint (or `--token-url`); unless set it is `<API URL>/oauth/token` |
| `COELEVATE_API_URL` | the public API origin, required (or `--api-url`) |

No command takes a project id: whatever you read or stage belongs to the one project the key reaches. State that project before you write (`coelevate whoami --json` on a newer client, otherwise the `<project>` segment of a kit's `name` from `coelevate kits --json`), confirm it with the human, and stop on a mismatch with the repository's binding.

The key needs the `context:read` scope to read and search and `context:write_assets` to stage; the client asks for the scopes each action needs. If neither a sign-in nor a variable is there, the client exits with code 2 and says to run `coelevate init` or names the missing variable: stop and ask the human, and do not look for credentials anywhere else. Merging needs `context:review_assets`, a scope a person grants explicitly and this skill never uses: a key without it can propose a change and can never land it.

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

Write the batch as a JSON array of up to 100 ops in a file and stage it in one request, with the session sources the learnings came from. The `--provenance` sources apply to every op in the batch; an op that came from a different file or command can carry its own `sources` list in the ops file, which the service adds for that op only. The response shows each op's full sources at `staged_by.sources`; an op's own `sources` lists only what was set on it, so an empty one means inherited.

```bash
coelevate stage --ops-file ops.json \
  --provenance '{"rationale":"learnings from this session","sources":[{"kind":"external","title":"session <your session identifier> (<its date>): src/jobs/retry.py","location":"src/jobs/retry.py"}]}' --json
```

The client reads the open changeset right before staging and declares its `base_release` and, on every op that does not carry its own `base_staged_op_id`, the head of that op's asset or link (`items[].head`, or null where nothing is staged). The result echoes `expected_release` and the head each op was sent with (`base_staged_op_ids`, in op order), and the minted ids of the staged ops. A 409 `head_moved` names each item someone staged on since your read: re-read those ops, recompute and stage again. An op whose result equals the last op staged on its asset or link, or, with nothing staged there, the published state, is not staged: the rest of the batch is, and `unchanged_ops` names each op left out with what it `equals`, so an empty `batch_ops` is not a failure. A rejected batch writes nothing.

**Retrying safely.** A retry deduplicates only if it is the same request, so `--idempotency-key` is accepted only together with `--expected-release` and a `base_staged_op_id` on every op in the file (otherwise the client sends nothing and exits 2). Read once, write each op's head into the ops file, then stage with the pin and the key, and on any retry send the same key, the same release, the same ops and the same `--provenance`:

```bash
coelevate changeset --json          # note base_release, and each item's head
coelevate stage --ops-file ops.json \
  --provenance '{"rationale":"learnings from this session","sources":[{"kind":"external","title":"session <your session identifier> (<its date>): src/jobs/retry.py","location":"src/jobs/retry.py"}]}' \
  --idempotency-key learn-1 --expected-release 3 --json
```

If the service answers 409 `idempotency_key_reused`, the key already belongs to a different request: resend the first attempt exactly, or pick a new key. A staged op is never removed: correct it with a new op on top that declares it as its head. To keep an asset whose deletion is staged, stage an `upsert_asset` (a whole write, never a patch: that is a 422 `patch_over_a_delete`) that declares the delete as its head; it supersedes the delete. Work you are still refining can wait in a draft, out of review (`coelevate draft create`, `draft stage`, `draft publish` once the person says it is ready); a draft is not private, other writers of the project can read it; the commands are in the author-context-assets transport reference.

The server validates every op and answers 422 for a bad one; the detail names the field. `asset-types --json` is the source of which fields a type requires.

The worked example is a complete request body; the client takes the pieces separately: put its `ops` array in its own file for `--ops-file` and pass its `provenance` object to `--provenance`. Take `expected_release` and each op's head from `changeset --json` (or let the client declare them), never from the example.

## Through the Coelevate connector (claude.ai, Cowork)

**If the Coelevate connector tools are offered in this session, use them, whether or not it has a shell; use the `coelevate` command only when they are not.** The Coelevate plugin brings the connector, so this is the usual case: the Claude app (chat, Cowork and Claude Code inside it) and Claude Code in a terminal. Nothing in this skill then needs the `coelevate` command, and the session-start hook does not report the connector's project, so start-session does that job.

**Credentials.** None to handle. The person signed in when they added the connector (OAuth): on the consent page they chose the project and the permissions. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Review (`approve`, `merge`) is offered only when they ticked it there themselves: the page lists it only when the app asks for it, and never ticks it for them.

A tool answers with the same JSON the client prints with `--json`, and a refusal carries the service's status and reason (for example 409 `head_moved`), handled as this skill says for the client.

| Client command | Connector tool |
|---|---|
| `coelevate whoami --json` | `whoami` |
| `coelevate kits --json` | `kits` |
| `coelevate changeset --json` | `changeset` |
| `coelevate changeset --show-op <op id> --json` | `changeset` with `op_ids` |
| `coelevate search --query "<topic>" --json` | `search` with `query` |
| `coelevate read --asset-id <asset id> --links --json` | `read` with `asset_id` |
| `coelevate asset-types --json` | `asset_types` |
| `coelevate sources --asset-id <asset id> --json`, `coelevate sources --query "<text>" --json` | `sources` with exactly one of `asset_id` or `query` (`limit` only with `query`) |
| `coelevate gap list --json` | `gaps` |
| `coelevate gap create --body-file gap.json --json` | `gap` with `action` `create` |
| `coelevate stage --ops-file ops.json --provenance '<json>' --expected-release 3 --json` | `stage` with `ops` inline, `provenance` and `expected_release` |
| `coelevate stage --ops-file ops.json --provenance '<json>' --idempotency-key learn-1 --expected-release 3 --json` | none: the tool takes no idempotency key, so after a timeout read `changeset` to see whether the batch landed before you stage again |
| `coelevate draft create --name "<name>" --json`, `coelevate draft stage --draft-id <draft id> --ops-file ops.json --json`, `coelevate draft publish --draft-id <draft id> --json` | `draft` with `action` `create`, `stage` or `publish` |
| The past-sessions script | none (Claude Code transcripts only): learn from the current conversation only, and name it in the source titles by its date (`session <date>: <what it was about>`) |

Stage at most 25 ops per run here too, in one `stage` call when they fit (at most 100 ops per call).
