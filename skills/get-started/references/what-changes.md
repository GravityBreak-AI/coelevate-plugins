# What Coelevate changes in a session

Pick from this list only what is true for this setup, and say it in plain words, tied to the person's project as it is today. It is a list of facts to choose from, not a script: three to five items are enough, and none of them needs an adjective.

| What | True when | How to say it, roughly |
|---|---|---|
| The session starts connected to the project | the Claude Code plugin is installed | At each session start the plugin tells the agent which project this folder is bound to, and the agent checks it against the connector's `whoami` before picking a kit; with no binding, the agent states the project the connector reaches in one line and asks nothing. Without it, a session starts from the repository alone. |
| The context that fits the request | the project holds at least one kit | For each request the agent picks the kit that fits and reads its skills (how you do this job), rules, memories, pages and pointers (where the live data is), instead of inferring them from the code or asking you again. |
| You see what it used | always | When a kit shaped the work, the agent says which assets it relied on and what each changed, and says when something the task needed was missing. |
| What a session learns is kept, after review | the sign-in can stage (`context:write_assets`) | At the end of a piece of work the agent can propose what it learned (a correction, a procedure, a fact) as staged changes. A person reviews them; once published, later sessions start from them. |
| Shared across people and sessions | always | The context lives in the project, not in one person's files or one session's memory: everyone connected to the project, and their agents, read the same published release. |
| Versioned and reviewed | always | Every change is proposed with its sources, reviewed by a person and published as a numbered release. Earlier releases stay readable, kits and expert issues keep their history, and an agent cannot publish on its own. |
| Open questions reach the person who knows | the sign-in can open expert issues (`context:open_issues`) | What the agent needed and nobody could answer is opened as an expert issue with the evidence, so it is asked once and answered for everyone instead of being guessed. |
| Other agents too | the skills and the connector are added to another agent, such as Cursor or Codex | The same skills run there against the same project. |

## How to tie it to their project

- **Empty project:** say that today a session here starts with no project context, and that the next step, mapping the workflows they repeat, is what changes that.
- **Project started from a template:** say that the kits it holds are a template's starters, a default that works from the first session and is not yet theirs, and that the open expert issues are what only their team can answer: answering them, then mapping the workflows they repeat, is what makes it theirs.
- **Thin project:** name what is already there (the kits by title, the latest release number) and which of their workflows no kit covers yet.
- **Established project:** skip the list; name the kits and ask whether a workflow is missing.

Do not compare Coelevate with other products, and do not describe what an agent "would have done" without it beyond what is evident in this project (for example: with no kit, the agent has to ask you for the price list each time).
