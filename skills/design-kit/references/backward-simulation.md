# Backward simulation

Write the future agent session as a script, then ask at every step what the agent must have in front of it. The kit is whatever that list needs.

## 1. The first message

What will the person type? Write two or three real phrasings. They become the kit `description` (the situations it serves) and the trigger wording of the kit's skills. Name the situations in the description, in the words the person would type, never a topic label. The agent does the whole workflow from that one kit, so it must cover it end to end.

## 2. Walk the steps

For each step of the workflow as the agent will perform it, fill seven slots. Leave a slot empty only on purpose.

| Slot | Question | Usually becomes |
|---|---|---|
| Know | Which facts, rules and vocabulary does it need? | page, entity, semantic memory |
| Do | Which procedure does it follow? | skill |
| Call | Which tool does it use? | tool, bound by the skill |
| Fetch just in time | Which live or authoritative data must it read in full? | pointer (plus its read-only tool), or a pointer to a document in the Knowledge Base, read with `search_knowledge` and `read_knowledge` when they are offered |
| Decide or confirm | What must a human settle before it goes on? | a line in the skill; an expert issue if the answer is missing |
| Could go wrong | What failed before? | episodic memory, a line in the skill, an example |
| Good result | What does a right output look like? | example |

Take the steps from evidence (past sessions, documents, the person who does the work), not from imagination. Where a step rests on your guess, mark it as a guess and ask the human.

## 3. Classify each need

Apply the decision tree in order and stop at the first yes:

1. Do the sources fail to answer it, or disagree? Ask the human; if they cannot settle it, an expert issue.
2. Is it live operational data, an authoritative document read in full (one in the Knowledge Base included), or information an external single source of truth owns and keeps changing (a pricing page, a CRM, a policy kept elsewhere)? Pointer (plus a read-only tool if the agent should fetch it). Compile only what distilling helps and the source does not hold, and never its values (see compile-or-point).
3. Is it a procedure that only makes sense inside this workflow? Skill.
4. Is it a capability outside the repository (an MCP tool, an API)? Tool.
5. Is it a whole worked request with its input and result? Example.
6. Is it a standing instruction or lesson that applies to every run? Memory (the right kind). An obligation, policy or convention the business wrote down is a rule, not a memory.
7. Is it a recurring named thing with aliases? Entity.
8. Is it a rule, definition, table or fact about one topic? Page.

## 4. Build the kit from the needs

One row per need: the step, the need, its kind, the member that serves it, `core` or `supporting`, and the source. Tag honestly: a kit where everything is core cannot be cut.

## 5. Cut to just right

- **Remove-one:** delete a member; if no stated need breaks, it is bloat. Remove it.
- **Add-one:** for each need with no member, write the asset or ask in an expert issue.
- **One job per member:** keep a skill to its procedure, put background reading in pages whose `description` names the situation that calls for it, and keep a memory to what holds for the whole workflow.
- **Tools:** each tool a skill calls is `binds` from the skill and held in the kit's tool pool (`offers`); a pointer's tool is only callable if some skill of the kit binds it.

## 6. What no source answers

A question the sources do not settle becomes an expert issue, for the person who knows. It is never a kit member and no agent is given one. Open it directly, naming in its `detail` the workflow and step that needed it, with the exact words that raised it as evidence. When the agent should stop and ask a person at that point, put that step in the skill's procedure as well. An issue must not ask for something the request already supplies.

## 7. Review the needs map with the human

Show the map and the kit design to the human in the conversation and wait for their review. Do not save them to a file or commit them unless the human asks for one. The design reaches the project through what is staged: each need's reasoning goes into the op's `rationale` and the asset's content, and the kit's `description` names the situations. That is what checking the kit after publication and later maintenance reuse. Never put credentials, rows of live data or private contact details in the map.

## Never a guess

When an answer is not in the evidence, do not fill the slot with something plausible. Ask the human, and open an expert issue as above when they cannot settle it. An answer is what a person said, never what you find likely.
