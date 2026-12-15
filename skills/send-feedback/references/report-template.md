# Report template

Fill every heading you have facts for and write `unknown` under the rest. Delete the sections marked for one kind when the report is another kind. Under From, keep only the lines the human gave you and the project when known, and never write `unknown` there; with none of them, write `Anonymous`.

```markdown
Subject: [<incident|bug|friction|suggestion>][<product|client|plugin>][<blocking|degraded|cosmetic>] <one-line summary>

## From
- Name: <only what the human gave>
- Email: <only what the human gave>
- Organization: <only what the human gave>
- Project: <project id from whoami, when known and the human keeps it>

## Summary
<one or two sentences: what happened, or what you propose>

## What happened (incident, bug, friction)
<what you did, the command or step, and what you observed>

## What was expected (incident, bug)
<what should have happened, and the skill line, documentation or earlier behaviour that said so>

## Steps to reproduce (incident, bug, friction)
1. <step>
2. <step>

## Error (incident, bug)
Exit code: <n>
<the exact error text, or the client's stderr JSON object, secrets removed>

## Workaround (incident, degraded only)
<what let the work go on, if anything>

## Proposal (suggestion)
<the situation it came from, the change you propose, and what it would save>

## Environment
- Client: <output of `coelevate --version`, or unknown>
- Plugin: <version, or unknown>
- Skill: <the skill in use, if any>
- Agent and model: <for example the coding agent's name and version, and the model>
- API host: <host only, never a token or a full signed URL>
- When: <YYYY-MM-DD HH:MM with timezone>

## Verified cause (optional)
<only a cause you confirmed in the session, and how>
```

A short incident report, as the human would see it before sending:

```markdown
Subject: [incident][client][blocking] stage exits 1 with 503 on every retry

## From
Anonymous

## Summary
Staging a batch of three ops fails with a 503 from the service on each of three attempts, so nothing can be staged.

## What happened (incident, bug)
Ran the stage action with an ops file of three upserts and the session's provenance. It retried with backoff and exited 1.

## What was expected (incident, bug)
The batch is staged and the minted op ids are printed, as the author-context-assets transport describes.

## Steps to reproduce (incident, bug)
1. Configure a key with the assets scope.
2. Stage any valid batch with `--ops-file` and `--provenance`.

## Error (incident, bug)
Exit code: 1
{"error": "service_unavailable", "status": 503, "detail": "upstream timeout"}

## Environment
- Client: 0.2.0
- Plugin: 0.2.0
- Skill: author-context-assets
- Agent and model: a coding agent, model as reported by the agent
- API host: api.example.com
- When: 2026-01-15 10:42 CET
```
