# Transport for send-feedback

This skill sends one thing to the service: the report itself, through `coelevate feedback`, and only after the human approved its exact text. Otherwise the client is used only to read the facts a report needs, and only when it is installed and configured. If it is missing or unconfigured, that is itself a fact for the report: write it down and go on. When the report cannot go through the client, it travels by email, sent by the human.

Every call goes through the `coelevate` command-line client. It is the one way these skills reach the service: it fetches the token, sends the request and prints the answer, so nothing here needs raw HTTP. The client is the `coelevate-cli` package on PyPI, pinned to version 0.14.0. Install it once with `uv tool install coelevate-cli==0.14.0`, so that a bare `coelevate` is on your PATH, and check it with `coelevate --version` (run `uv tool update-shell` if uv warns that its tool directory is not on PATH). Without that install, `uvx --from coelevate-cli==0.14.0 coelevate` runs the pinned client for one command and leaves nothing on your PATH: write it in place of `coelevate` in every command below. The package and its command have different names, so `uvx` needs `--from`: without it, it fails. If `uv` itself is missing, install it first (https://docs.astral.sh/uv/getting-started/installation/).

## Credentials

A person signs in once with `coelevate init`, run in the folder they work in: it opens their browser, they choose the project on the consent page, and the client keeps the sign-in in the operating system's keyring and binds the folder to that project. Nothing is copied into a file and no secret is shown. A project API key in the environment (or in a `.env` file in the session directory) is the route for CI and servers, and wins when it is complete (id, secret and API URL); neither ever goes into a report:

| Variable | Holds |
|---|---|
| `COELEVATE_CLIENT_ID` | the key id |
| `COELEVATE_CLIENT_SECRET` | the key secret (set it without echoing, for example `read -rs`) |
| `COELEVATE_TOKEN_URL` | optional: the token endpoint (or `--token-url`); unless set it is `<API URL>/oauth/token` |
| `COELEVATE_API_URL` | the public API origin, required (or `--api-url`) |

A failure is a JSON object on stderr. Exit codes: `0` success; `1` the service or token endpoint refused the request or was unreachable; `2` the command could not run (missing configuration names the variable).

## Calls

```bash
# The client's version (works without any configuration)
coelevate --version

# The project id and API host the key resolves to; never the secret (a newer client only;
# an older one fails with a usage error, exit 2, so write the project as unknown)
coelevate whoami --json
```

Copy into the report only the project id, the API host and the scopes from `whoami`; leave out anything token-shaped.

## Submitting the report

`coelevate feedback` needs no key and no configuration, so it also works when the setup is what is broken. It goes to the first of: `--api-url`, `COELEVATE_API_URL`, the API of this folder's sign-in, and the production API. The preview's `would_send_to` shows which, and the human sees it before the yes. It is in client 0.5.0 and newer; an older one fails with a usage error (exit 2, `invalid choice: 'feedback'`), which is a reason to fall back to email.

When the client holds a credential for that same API (a complete key in the environment, or this folder's sign-in), it attaches a token, so the server can verify the project and organization. To any other API it sends none. If it cannot get a token, for whatever reason, the report goes without one and the exit code does not change. `--anonymous` sends no credential even when there is one.

A client that predates this behaviour has neither `would_authenticate` nor `--anonymous` (the flag is a usage error there), and always sends with no credential: treat such a report as anonymous and leave the flag out.

The body file holds these fields and no other (any other is refused):

```json
{
  "kind": "bug",
  "subject": "[bug][client] stage exits 1 with 503 on every retry",
  "summary": "Staging one op fails with HTTP 503 every time, so nothing can be staged.",
  "details": "## What happened\n...\n## Steps to reproduce\n1. ...",
  "environment": {"client": "<client version>", "plugin": "<plugin version>", "agent": "...", "model": "...", "api_host": "api.example.com", "when": "2026-01-15 10:42 CET"},
  "reporter_name": "<a name, only when the human gives one>",
  "reply_to": "<an email, only when the human gives one>",
  "organization": "<an organization, only when the human gives one>",
  "project": "<the project id from whoami, when known and the human keeps it>"
}
```

| Field | What goes in it | Limit |
|---|---|---|
| `kind` | `incident`, `bug`, `friction`, `suggestion`, or `session` for a session check-in (a newer client only: an older one refuses it as invalid); never `security` | |
| `subject` | the report's subject line | 1 to 200 characters |
| `summary` | the Summary section | 1 to 2,000 characters |
| `details` | every other section of the report, as markdown, Environment excepted | up to 20,000 characters |
| `environment` | the Environment section as pairs (versions, agent, model, OS, API host, time, skill, severity) | up to 30 pairs; keys up to 64, values up to 200 characters |
| `reporter_name` | optional; the name the human gave | one line, 1 to 200 characters, no control characters |
| `reply_to` | optional; the email the human gave | up to 254 characters |
| `organization` | optional; the organization the human gave | one line, 1 to 200 characters, no control characters |
| `project` | optional; prefilled with the project id from `whoami`, or a name; self-reported, not verified | one line, 1 to 200 characters, no control characters |

Leave out any of these four that has no value (never send an empty one). All four are self-reported, whatever the credential, and a report with none of them is allowed, authenticated or not.

```bash
# Check the body and print what would be sent; sends nothing and fetches no token
coelevate feedback --body-file <file> --json

# Send it, once, after the human's explicit yes to this exact text
coelevate feedback --body-file <file> --yes --json

# Either of them, when the human chose anonymous
coelevate feedback --body-file <file> --anonymous --json
coelevate feedback --body-file <file> --anonymous --yes --json
```

The preview's `would_authenticate` is `true` when a credential for that API is present and `--anonymous` was not given. It says only that the credential is there, not that it still works. A locked keyring reads as not there. When it is `false`, send with `--anonymous` too, so that a keyring unlocked in the meantime cannot change the form the human approved.

On success (exit `0`) the answer is `{"feedback_id": "fb_...", "status": "received", "authenticated": true}`. `authenticated` is the server's word: `false` when no token went, when the token was not valid (a report is never refused for that), or when the server does not check tokens yet. It is not a failure. A failure is a JSON object on stderr with an `error_kind`, and every one of them means the report was not received (for a timeout, it may have arrived; it is not sent again):

| Exit code | `error_kind` | What happened |
|---|---|---|
| `1` | `refused` | another HTTP status, for example 404 from a server that does not offer the route yet |
| `2` | `invalid` / `usage` | the body broke a rule above, or (`usage`) bad arguments, an API origin that is not https (http only on this machine) or an invalid `COELEVATE_HTTP_TIMEOUT`; nothing was sent |
| `3` | `validation` | the server refused the body (422) |
| `4` | `too_large` | the body is too large (413) |
| `5` | `rate_limited` | too many reports, or the daily cap (429); `retry_after` when the server gives one |
| `6` | `server_error` | a server error, or a success without a `feedback_id` |
| `7` | `network` | could not connect, or timed out |

## Through the Coelevate connector (claude.ai, Cowork)

**If the Coelevate connector tools are offered in this session, use them, whether or not it has a shell; use the `coelevate` command only when they are not.** The Coelevate plugin brings the connector, so this is the usual case: the Claude app (chat, Cowork and Claude Code inside it) and Claude Code in a terminal. Nothing in this skill then needs the `coelevate` command, and the session-start hook does not report the connector's project, so start-session does that job.

**Credentials.** None to handle. The person signed in when they added the connector (OAuth): on the consent page they chose the project and the permissions. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Review (`approve`, `merge`) is offered only when they ticked it there themselves: the page lists it only when the app asks for it, and never ticks it for them.

A tool answers with the same JSON the client prints with `--json`, and a refusal carries the service's status and reason (for example 409 `head_moved`), handled as this skill says for the client.

| Client command | Connector tool |
|---|---|
| `coelevate --version` | none: there is no client; write the client version as `none (connector)` and name the connector as the agent's route |
| `coelevate whoami --json` | `whoami`: copy only the project id and the host |
| `coelevate feedback --body-file <file> --json` (the preview) | none: show every field yourself, exactly as it will be sent, and get the explicit yes |
| `coelevate feedback --body-file <file> --yes --json` | `feedback` with `kind`, `subject`, `summary` and `details` (the same text as the body file), only after that yes; the answer carries the `feedback_id` and `authenticated` |
| `coelevate feedback --body-file <file> --anonymous --yes --json` | `feedback` with the same four and `anonymous` |
| Writing the local copy | none: write the file yourself when the session has a folder, otherwise the approved text stays in the conversation |

Every connection is offered `feedback`, a read-only one included. It takes no `environment`, `reporter_name`, `reply_to`, `organization` or `project`: put what the person chose to share of those in `details`. Through a project key it arrives authenticated and names that key's project; from a sign-in connection it currently arrives unauthenticated and names no project, so add the project to `details` only if the person agrees. With `anonymous` it carries no credential. It changes nothing in the project.
