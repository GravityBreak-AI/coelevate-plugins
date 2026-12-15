# Transport for review-staged-changes

Every call goes through the `coelevate` command-line client. It is the one way these skills reach the service: it fetches the token, sends the request and prints the answer, so nothing here needs raw HTTP. The client is the `coelevate-cli` package on PyPI, pinned to version 0.13.0. Install it once with `uv tool install coelevate-cli==0.13.0`, so that a bare `coelevate` is on your PATH, and check it with `coelevate --version` (run `uv tool update-shell` if uv warns that its tool directory is not on PATH). Without that install, `uvx --from coelevate-cli==0.13.0 coelevate` runs the pinned client for one command and leaves nothing on your PATH: write it in place of `coelevate` in every command below. The package and its command have different names, so `uvx` needs `--from`: without it, it fails. If `uv` itself is missing, install it first (https://docs.astral.sh/uv/getting-started/installation/).

## Credentials

A person signs in once with `coelevate init`, run in the folder they work in: it opens their browser, they choose the project on the consent page, and the client keeps the sign-in in the operating system's keyring and binds the folder to that project. Nothing is copied into a file and no secret is shown. A project API key in the environment (or in a `.env` file in the session directory) is the route for CI and servers, and wins when it is complete (id, secret and API URL):

| Variable | Holds |
|---|---|
| `COELEVATE_CLIENT_ID` | the key id |
| `COELEVATE_CLIENT_SECRET` | the key secret (set it without echoing, for example `read -rs`) |
| `COELEVATE_TOKEN_URL` | optional: the token endpoint (or `--token-url`); unless set it is `<API URL>/oauth/token` |
| `COELEVATE_API_URL` | the public API origin, required (or `--api-url`) |

The key needs the `context:read` scope to read and search and `context:write_assets` to stage; the client asks for the scopes each action needs. If neither a sign-in nor a variable is there, the client exits with code 2 and says to run `coelevate init` or names the missing variable: stop and ask the human, and do not look for credentials anywhere else. Merging needs `context:review_assets`, a scope a person grants explicitly and this skill never uses: a key without it can propose a change and can never land it.

Pass `--json` for one compact JSON document on stdout. A failure is a JSON object on stderr. Exit codes: `0` success; `1` the service or token endpoint refused the request or was unreachable; `2` the command could not run (bad usage, missing configuration, unreadable input file): fix the command, do not retry it unchanged.

## Calls

```bash
# Read the open changeset: its ops (without their bodies), review items, revision and base release
coelevate changeset --json
```

Reading needs only `context:read`. The client's `changeset` action returns `changeset` (null when nothing is open; otherwise its `ops`, each with `staged_by.sources` (the batch's provenance plus any sources the op carried itself; an op's own `sources` list holds only the latter and is empty when it inherited the batch's), `carried_from` (null unless the op really came from an earlier changeset) and `decision`, but without the body of an upsert's `content` or the value of a patch's edit, and the review `items`), `base_release` and `revision`.

The service's own per-kit impact figures and whole-op bodies are not part of the public API and the client has no action for them: do not call them by hand or invent their output. Say you could not read the op bodies, and work out which kits a change reaches from the links `read --asset-id <id> --links --json` returns (a kit's members directly, or the skills that `binds` an asset and then those skills' kits).

To look at an asset or kit an op touches, read it with `coelevate read --asset-id <id> --json` or `read --kit-id <id> --json`. Every source behind a published asset, across its versions, is `coelevate sources --asset-id <id> --json`: provenance lives on the operations that wrote it, never in the asset's `metadata`.

This skill only reads. It never decides or merges; that is merge-change-request, after the person's yes.

## Which project

No command takes a project id: the key reaches one project. Before you write anything, state that project (`coelevate whoami --json` on a newer client, otherwise the `<project>` segment of a kit's `name` in `coelevate kits --json`), confirm it with the human, and stop on a mismatch with the repository's binding.

## Through the Coelevate connector (claude.ai, Cowork)

**If the Coelevate connector tools are offered in this session, use them, whether or not it has a shell; use the `coelevate` command only when they are not.** The Coelevate plugin brings the connector, so this is the usual case: the Claude app (chat, Cowork and Claude Code inside it) and Claude Code in a terminal. Nothing in this skill then needs the `coelevate` command, and the session-start hook does not report the connector's project, so start-session does that job.

**Credentials.** None to handle. The person signed in when they added the connector (OAuth): on the consent page they chose the project and the permissions. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Review (`approve`, `merge`) is offered only when they ticked it there themselves: the page lists it only when the app asks for it, and never ticks it for them.

A tool answers with the same JSON the client prints with `--json`, and a refusal carries the service's status and reason (for example 409 `head_moved`), handled as this skill says for the client.

| Client command | Connector tool |
|---|---|
| `coelevate whoami --json` | `whoami`: `scopes` says whether the connection may also approve and merge |
| `coelevate changeset --json` | `changeset` |
| `coelevate changeset --show-op <op id> --json` | `changeset` with `op_ids` |
| `coelevate kits --json` | `kits` |
| `coelevate read --kit-id <kit id> --json` | `read` with `kit_id` |
| `coelevate read --asset-id <id> --links --json` | `read` with `asset_id` |
| `coelevate sources --asset-id <asset id> --json`, `coelevate sources --query "<text>" --json` | `sources` with exactly one of `asset_id` or `query` (`limit` only with `query`) |
| `coelevate gap list --json` | `gaps` |
