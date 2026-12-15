# Transport for merge-change-request

Every call goes through the `coelevate` command-line client. It is the one way these skills reach the service: it fetches the token, sends the request and prints the answer, so nothing here needs raw HTTP. The client is the `coelevate-cli` package on PyPI, pinned to version 0.14.0. Install it once with `uv tool install coelevate-cli==0.14.0`, so that a bare `coelevate` is on your PATH, and check it with `coelevate --version` (run `uv tool update-shell` if uv warns that its tool directory is not on PATH). Without that install, `uvx --from coelevate-cli==0.14.0 coelevate` runs the pinned client for one command and leaves nothing on your PATH: write it in place of `coelevate` in every command below. The package and its command have different names, so `uvx` needs `--from`: without it, it fails. If `uv` itself is missing, install it first (https://docs.astral.sh/uv/getting-started/installation/).

## Credentials

A person signs in once with `coelevate init`, run in the folder they work in: it opens their browser, they choose the project on the consent page, and the client keeps the sign-in in the operating system's keyring and binds the folder to that project. Nothing is copied into a file and no secret is shown. A project API key in the environment (or in a `.env` file in the session directory) is the route for CI and servers, and wins when it is complete (id, secret and API URL):

| Variable | Holds |
|---|---|
| `COELEVATE_CLIENT_ID` | the key id |
| `COELEVATE_CLIENT_SECRET` | the key secret (set it without echoing, for example `read -rs`) |
| `COELEVATE_TOKEN_URL` | optional: the token endpoint (or `--token-url`); unless set it is `<API URL>/oauth/token` |
| `COELEVATE_API_URL` | the public API origin, required (or `--api-url`) |

The key needs the `context:read` scope to read and search and `context:write_assets` to stage; the client asks for the scopes each action needs. If neither a sign-in nor a variable is there, the client exits with code 2 and says to run `coelevate init` or names the missing variable: stop and ask the human, and do not look for credentials anywhere else. Approving and merging need `context:review_assets`, which is off by default: a person grants it on a key, or runs `coelevate init --allow-review` and ticks the box on the consent page. `coelevate whoami --json` lists it under `permits` when the credential holds it. Without it, the client exits with code 2 and says so: tell the person, and point them at the review screen in the Workspace. Never look for another credential.

Pass `--json` for one compact JSON document on stdout. A failure is a JSON object on stderr. Exit codes: `0` success; `1` the service or token endpoint refused the request or was unreachable; `2` the command could not run (bad usage, missing configuration, unreadable input file): fix the command, do not retry it unchanged.

## Calls

```bash
# Read the open changeset: the revision the summary names
coelevate changeset --json

# Approve the ops the summary named, at the revision the person approved; the rest stay undecided and carry over
coelevate changeset approve --op csop_a --op csop_b --revision 7 --json
coelevate changeset approve --batch-file stage-answer.json --revision 7 --json

# Every undecided op in the change request, whoever staged it: only when the person said yes to all of it
coelevate changeset approve --all --revision 7 --json

# Merge every approved op, naming the revision the approval answered
coelevate changeset merge --revision 8 --json

# Read what the release left out of date
coelevate kits --json
coelevate read --kit-id kit_example --json
coelevate gap list --json
```

`--revision` is required on both and the service enforces it. `approve` answers with the changeset, its `ops` and its new `revision`. `merge` takes no list of ops: it publishes everything approved so far, so `merge --op` is refused. `merge` answers with `release`, `ops_published`, `changed_asset_ids`, `deleted_asset_ids`, `carried_op_ids` and `conflicted_op_ids`.

Refusals, none of which you retry on your own:

| Answer | Meaning | What to do |
|---|---|---|
| 409 `changeset_moved` | Something changed after the person looked | Read the changeset, summarise it again, ask again |
| 409 `changeset_conflict` or `changeset_invalidated` | A base moved or another release was published | Nothing was published. Tell the person; a producer must stage again |
| 409 `op_decision_incomplete_item` | Your list names only part of a review item: someone else has an op on the same asset or link | Do not add their op. Tell the person; they decide it on the review screen |
| 409 `op_decision_blocked` or `change_invalid` | An op cannot be approved as it stands | Tell the person which op and why; they decide it on the review screen |
| 409 `merge_in_progress` | Another merge holds the change request | Tell the person, and read the changeset again later |
| 422 | Nothing is approved, or the request is malformed | Read the `reason` |

If the client says `changeset` takes no such action, it is too old: tell the person to update it, or to merge in the Workspace.

## Which project

No command takes a project id: the key reaches one project. Before you write anything, state that project (`coelevate whoami --json` on a newer client, otherwise the `<project>` segment of a kit's `name` in `coelevate kits --json`), confirm it with the human, and stop on a mismatch with the repository's binding.

## Through the Coelevate connector (claude.ai, Cowork)

**If the Coelevate connector tools are offered in this session, use them, whether or not it has a shell; use the `coelevate` command only when they are not.** The Coelevate plugin brings the connector, so this is the usual case: the Claude app (chat, Cowork and Claude Code inside it) and Claude Code in a terminal. Nothing in this skill then needs the `coelevate` command, and the session-start hook does not report the connector's project, so start-session does that job.

**Credentials.** None to handle. The person signed in when they added the connector (OAuth): on the consent page they chose the project and the permissions. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Review (`approve`, `merge`) is offered only when they ticked it there themselves: the page lists it only when the app asks for it, and never ticks it for them.

A tool answers with the same JSON the client prints with `--json`, and a refusal carries the service's status and reason (for example 409 `head_moved`), handled as this skill says for the client.

| Client command | Connector tool |
|---|---|
| `coelevate whoami --json` | `whoami`: `scopes` holds `context:review_assets` only when the person ticked review themselves |
| `coelevate changeset --json` | `changeset` |
| `coelevate changeset approve --op csop_a --op csop_b --revision 7 --json` | `approve` with `revision` and `op_ids` |
| `coelevate changeset approve --batch-file stage-answer.json --revision 7 --json` | `approve` with `revision` and the `op_ids` your `stage` answers returned |
| `coelevate changeset approve --all --revision 7 --json` | `approve` with `revision` and `all`: only when the person said yes to all of it |
| `coelevate changeset merge --revision 8 --json` | `merge` with `revision` |
| `coelevate kits --json`, `coelevate read --kit-id kit_example --json` | `kits`, `read` with `kit_id` |
| `coelevate release --json`, `coelevate release --number 3 --json` | `releases`, with `number` for one |
| `coelevate gap list --json` | `gaps` |
| `coelevate kit remove-member --kit-id <kit id> --asset-id <id> --base-version 2 --json`, `coelevate gap retire --gap-id <gap id> --body-file close.json --json` | `kit` and `gap` with their `action`, after the second yes |

Without `approve` and `merge` among the connector's tools, the person did not grant review: say so, and point them at the review screen in the Workspace. Never look for another way.
