# Transport for send-feedback

Every call goes through the Coelevate connector: the MCP server the Coelevate plugin brings (`coelevate-demo`, for the demo environment), or one added by hand (production, another deployment, another agent). Its tools are offered in the session once the person has connected it. Nothing here needs a shell, a program to install or raw HTTP.

This skill sends one thing to the service: the report itself, through the connector's `feedback` tool, and only after the human approved its exact text. Otherwise the connector is used only to read the facts a report needs. If it is not connected, that is itself a fact for the report: write it down and go on. When the report cannot go through the connector, it travels by email, sent by the human.

## Through the Coelevate connector

**Connecting.** When the Coelevate tools are not offered, the person connects the connector: in Claude Code they type `/mcp`, pick the Coelevate connector (`coelevate-demo`, or the one added by hand for another deployment) and authenticate; in the Claude app they open **Customize**, then **Plugins**, then Coelevate, and connect `coelevate-demo` under its **Connectors** (a connector added by hand is under **Settings**, then **Connectors**). Their browser opens, they choose the project and the permissions on the consent page (OAuth), and the tools appear. Without the tools, the report travels by email, sent by the human (see the skill).

**Credentials.** None to handle. There is no `.env`, no keyring, no variable and nothing to install, and no tool takes a credential or a project id: the connection reaches one project. Never read a `.env` file, and never ask for a secret in the chat. The tools the connector offers follow from what was granted, and `whoami` lists the connection's `scopes`: every connection is offered `feedback`, a read-only one included. A connection made before the write tools existed holds `context:read` only: to write, the person removes the connector, adds it again and approves the permission on the consent page. Sending feedback changes nothing in the project.

A tool answers with JSON, and a refusal carries the service's status and reason (for example 409 `head_moved`).

| What | Connector tool |
|---|---|
| The project id and the host the connection reaches; never a token | `whoami`: copy only the project id, the host and the scopes |
| The preview | none: show every field yourself, exactly as it will be sent, and get the explicit yes |
| Send the report, once, after the human's explicit yes to this exact text | `feedback` with `kind`, `subject`, `summary` and `details` |
| Send it anonymously, when the human chose that | `feedback` with the same four and `anonymous` |
| Writing the local copy | none: write the file yourself when the session has a folder, otherwise the approved text stays in the conversation |

## Submitting the report

`feedback` takes these fields:

| Field | What goes in it | Limit |
|---|---|---|
| `kind` | `incident`, `bug`, `friction`, `suggestion`, or `session` for a session check-in; never `security` | |
| `subject` | the report's subject line | 1 to 200 characters |
| `summary` | the Summary section | 1 to 2,000 characters |
| `details` | every other section of the report, as markdown, the Environment section included | up to 20,000 characters |
| `anonymous` | optional; `true` sends no credential | |

It takes no separate environment, name, email, organization or project: put what the person chose to share of those in `details`. All of them are self-reported, and a report with none of them is allowed.

Through a project key the report arrives authenticated and names that key's project; from a sign-in connection it currently arrives unauthenticated and names no project, so add the project to `details` only if the person agrees. With `anonymous` it carries no credential.

On success the answer is `{"feedback_id": "fb_...", "status": "received", "authenticated": true}`. `authenticated` is the server's word: `false` when no credential went, when it was not valid (a report is never refused for that), or when the server does not check credentials yet. It is not a failure. A refusal carries the service's status: 422 the server refused the body, 413 the body is too large, 429 too many reports or the daily cap, a 5xx a server error; none of them means the report was received. A timeout may have delivered it: never send it again on your own.
