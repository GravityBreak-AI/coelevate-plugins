# Transport for get-started

Every call goes through the `coelevate` command-line client. The client is the `coelevate-cli` package on PyPI, pinned to version 0.13.0. Install it once with `uv tool install coelevate-cli==0.13.0`, so that a bare `coelevate` is on your PATH, and check it with `coelevate --version` (run `uv tool update-shell` if uv warns that its tool directory is not on PATH). Without that install, `uvx --from coelevate-cli==0.13.0 coelevate` runs the pinned client for one command and leaves nothing on your PATH: write it in place of `coelevate` in every command below. The package and its command have different names, so `uvx` needs `--from`: without it, it fails. If `uv` itself is missing, install it first (https://docs.astral.sh/uv/getting-started/installation/). A person signs in once with `coelevate init`; a project API key in the environment (or in a `.env` file in the session directory) is the route for CI and servers, and wins when it is complete (id, secret and API URL). Never take a credential from a flag, a command line or the chat:

| Variable | Holds |
|---|---|
| `COELEVATE_CLIENT_ID` | the key id |
| `COELEVATE_CLIENT_SECRET` | the key secret (set it without echoing, for example `read -rs`) |
| `COELEVATE_TOKEN_URL` | optional: the token endpoint (or `--token-url`); unless set it is `<API URL>/oauth/token` |
| `COELEVATE_API_URL` | the public API origin, required (or `--api-url`) |

The readiness check and the exit codes are those of [start-session's transport](../../start-session/references/transport.md).

Run every `coelevate` command from the session directory, the folder the session started in, so the client finds the folder's binding and sign-in.

## Reading the project's state (step 2)

```bash
# Which project the key reaches
coelevate whoami --json

# The kits: id, title, description, version, tags and metadata (where a template's starter marker sits)
coelevate kits --json

# The newest release: `latest` is its number
coelevate release --limit 1 --json

# What exists, by type and title (page through with --offset)
coelevate assets --limit 50 --json

# What is staged and waiting for review (`changeset` is null when none is open)
coelevate changeset --json

# The recorded gaps
coelevate gap list --json

# Find assets by words, before proposing a page that may already exist
coelevate search --query "<topic>" --json
```

The writes of steps 5 to 7 (gaps, kits, staged ops, drafts) are the commands of [onboard-context's transport](../../onboard-context/references/transport.md) and [author-context-assets' transport](../../author-context-assets/references/transport.md); this skill adds none of its own.

## Through the Coelevate connector (claude.ai, Cowork)

**If the Coelevate connector tools are offered in this session, use them, whether or not it has a shell; use the `coelevate` command only when they are not.** The Coelevate plugin brings the connector, so this is the usual case: the Claude app (chat, Cowork and Claude Code inside it) and Claude Code in a terminal. Nothing in this skill then needs the `coelevate` command, and the session-start hook does not report the connector's project, so start-session does that job.

**Credentials.** None to handle. The person signed in when they added the connector (OAuth): on the consent page they chose the project and the permissions. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Review (`approve`, `merge`) is offered only when they ticked it there themselves: the page lists it only when the app asks for it, and never ticks it for them.

A tool answers with the same JSON the client prints with `--json`, and a refusal carries the service's status and reason (for example 409 `head_moved`), handled as this skill says for the client.

| Client command | Connector tool |
|---|---|
| `coelevate doctor --json` | none (with the client only): `whoami` answering is the readiness check |
| `coelevate whoami --json` | `whoami` |
| `coelevate kits --json` | `kits` |
| `coelevate release --limit 1 --json` | `releases` |
| `coelevate assets --limit 50 --json` | `assets` with `limit` (and `offset` to page) |
| `coelevate changeset --json` | `changeset` |
| `coelevate gap list --json` | `gaps` |
| `coelevate kit journal --kit-id <kit id> --json` | `journal` for that kit |
| `coelevate search --query "<topic>" --json` | `search` with `query` |
| Listing past sessions on this machine | none (Claude Code transcripts only): over the connector there are none, so map the workflows from the conversation and from asking |
