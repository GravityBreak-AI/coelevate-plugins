# Transport for start-session

Every call goes through the `coelevate` command-line client. The client is the `coelevate-cli` package on PyPI, pinned to version 0.14.0. Install it once with `uv tool install coelevate-cli==0.14.0`, so that a bare `coelevate` is on your PATH, and check it with `coelevate --version` (run `uv tool update-shell` if uv warns that its tool directory is not on PATH). Without that install, `uvx --from coelevate-cli==0.14.0 coelevate` runs the pinned client for one command and leaves nothing on your PATH: write it in place of `coelevate` in every command below. The package and its command have different names, so `uvx` needs `--from`: without it, it fails. If `uv` itself is missing, install it first (https://docs.astral.sh/uv/getting-started/installation/). Which of the two to use is decided by the readiness check in the skill's first step. A person signs in once with `coelevate init`, run in the folder they work in: it opens their browser, they choose the project on the consent page, and the client keeps the sign-in in the operating system's keyring and binds the folder to that project. Nothing is copied into a file and no secret is shown. A project API key in the environment (or in a `.env` file in the session directory) is the route for CI and servers, and wins when it is complete (id, secret and API URL). Never take a credential from a flag, a command line or the chat:

| Variable | Holds |
|---|---|
| `COELEVATE_CLIENT_ID` | the key id |
| `COELEVATE_CLIENT_SECRET` | the key secret (set it without echoing, for example `read -rs`) |
| `COELEVATE_TOKEN_URL` | optional: the token endpoint (or `--token-url`); unless set it is `<API URL>/oauth/token` |
| `COELEVATE_API_URL` | the public API origin, required (or `--api-url`) |

With neither a sign-in nor a key the client exits with code 2 and says to run `coelevate init` (or names the missing variable): stop and ask the human, and do not look for credentials anywhere else. Pass `--json` for one compact JSON document on stdout; a failure is a JSON object on stderr. Exit codes: `0` success; `1` refused or unreachable; `2` the command could not run.

## Calls

Run every `coelevate` command from the session directory, the folder the session started in: the client looks for `.env` there, and from another folder (for example a temporary one) it reports missing configuration. This includes a git worktree the session moves into after it starts: a worktree is a separate folder without the original `.env`, so keep running the client from the folder that holds it (or with the variables already set in the environment), and never copy the secret into the worktree.

```bash
# Readiness: configuration, token, project, scopes and one read, each reported as a check;
# exit 0 ready, 2 configuration missing or wrong, 1 key refused or service unreachable
coelevate doctor --json

# Which project the key reaches (a newer client only; an older one answers with a usage error, exit 2)
coelevate whoami --json

# The project's kits: id, name (projects/<project>/kits/<kit id>), title, description, version
coelevate kits --json

# One kit: its members with a short summary of each, and the gaps it carries
coelevate read --kit-id <kit id> --json

# One asset's full body, for example a skill of the kit
coelevate read --asset-id <asset id> --json

# Every rule of the project, whether or not a kit holds it (a newer client only);
# the chosen kit's own rules are also members of the kit read above
coelevate assets --asset-type rule --json

# Find assets by words
coelevate search --query "<topic>" --json
```

Without `whoami`, the project is the `<project>` segment of any kit's `name`. A project with no published kit has no such name: say that the project cannot be told from the client, and ask the human to confirm it from the Workspace.

A `.coelevate.json` binding is `{"project": "<project id>", "label": "<name>"}`. It holds no credential.

## Through the Coelevate connector (claude.ai, Cowork)

**If the Coelevate connector tools are offered in this session, use them, whether or not it has a shell; use the `coelevate` command only when they are not.** The Coelevate plugin brings the connector, so this is the usual case: the Claude app (chat, Cowork and Claude Code inside it) and Claude Code in a terminal. Nothing in this skill then needs the `coelevate` command, and the session-start hook does not report the connector's project, so start-session does that job.

**Credentials.** None to handle. The person signed in when they added the connector (OAuth): on the consent page they chose the project and the permissions. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Review (`approve`, `merge`) is offered only when they ticked it there themselves: the page lists it only when the app asks for it, and never ticks it for them.

A tool answers with the same JSON the client prints with `--json`, and a refusal carries the service's status and reason (for example 409 `head_moved`), handled as this skill says for the client.

| Client command | Connector tool |
|---|---|
| `coelevate doctor --json` | none (with the client only): `whoami` answering is the readiness check |
| `coelevate doctor --updates --json` | none (with the client only): there is no client to update |
| `coelevate whoami --json` | `whoami`: the project, the host, the `scopes` and a `next` hint |
| `coelevate kits --json` | `kits` |
| `coelevate read --kit-id <kit id> --json` | `read` with `kit_id` |
| `coelevate read --asset-id <asset id> --json` | `read` with `asset_id` |
| `coelevate assets --asset-type rule --json` | `assets` with `asset_type` `rule` |
| `coelevate search --query "<topic>" --json` | `search` with `query` |
| `coelevate changeset --json` | `changeset` |
| `coelevate changeset --show-op <op id> --json` | `changeset` with `op_ids` |

The connector reads no `.env` and no binding file. When the session has a folder, read the nearest `.coelevate.json` in or above it yourself and compare its `project` with `whoami`: the same project is stated in one line, another one stops you. With no binding, step 3 states the project from `whoami` and asks once, unless the person already named it.
