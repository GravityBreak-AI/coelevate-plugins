# Asset guidelines

What each asset type is for, what goes in it, what stays out, and how it links. Use it to classify a need and to check a draft. The live registry wins: the connector's `asset_types` gives each type's purpose, when to use and not to use, and every field with its caps, so where this text and the registry differ, follow the registry and say so. Type names too: an environment not yet updated serves `knowledge_page` and `knowledge_entity` for `wiki_page` and `entity`.

Rows marked **new guidance** (rule, the three memory kinds, example, tool, assettype) are this plugin's own wording for types the registry describes only briefly; treat them as guidance to confirm against `asset_types`, not as platform rules. This text states no size limits: read each field's `max_chars` there.

## Link rules

- `references`: between any two assets, either direction (page to entity, page to pointer, pointer to a read-only tool, skill to pointer). Relationships are never body fields.
- `parent_of`: page to child page only (an entity may not take part in the page tree).
- `binds`: skill to the tool it executes; the only link that gives the agent a tool.
- Kit membership is not a link. A kit can be created empty with the connector's `kit` tool and filled by the ops that publish its assets: each asset's op carries a `kit_add` action in `on_publish`, applied when a person publishes that op ([kit-writes.md](../../author-context-assets/references/kit-writes.md)); a direct `kit` write covers every kit change not tied to a publish. A kit holds each asset by id in the role its type implies: `contains` for most types, `offers` for a tool. A kit never holds a kit or an expert issue. A kit's tool pool should cover everything its skills bind.

## Per type

| Type | Use when | Contains | Does not contain | Links |
|---|---|---|---|---|
| `wiki_page` | An agent reads a rule, definition, table or policy | One concept, usually a few hundred words (a page that runs much longer usually holds two); a `description` of one or two sentences saying what it holds and when to use it, not repeated in the body; an opening that states the substance; `[[Entity]]` mentions; tags | Procedures (a skill), standing instructions (a memory), a source preamble, rows of live data, contacts, the text or values of a document an agent can read, values an external single source of truth owns (a pricing page, a CRM, a policy kept elsewhere: point to it) | `contains` from kits; `parent_of` to child pages; `references` to entities and pointers |
| `entity` | A named thing recurs under several names | A `title` (its canonical name), kind, the aliases a query would use, a one or two sentence description | An explanation (a page), a thing mentioned once | `references` both ways with the pages that mention it |
| `skill` | A repeatable procedure for this workflow | A `title` and a machine `name`, a description in the words that trigger it, ordered steps, inputs, outputs, confirmations, stop conditions | Background reading, rules for every task, secrets | `binds` to the tools it calls; `contains` from the kit |
| `rule` (new guidance) | An obligation or convention the business wrote down and wants followed | A `title` and a unique file `name`, a short markdown `body`, optional `paths` it applies to | A habit learned from experience (a memory), a procedure (a skill), ids of other assets in the body | `references` to the skill or tool it is scoped to; `contains` from each kit it governs |
| `memory_semantic` (new guidance) | A durable fact about the company, user or domain that holds whatever work is done | One fact per entry, with its scope and as-of date | An instruction or a lesson; a step that only makes sense inside one procedure | `contains` |
| `memory_procedural` (new guidance) | A standing instruction or preference that applies to every run of the workflow | One instruction, with the reason | Obligations, policy and conventions the business wrote down (a rule), one-off steps | `contains` |
| `memory_episodic` (new guidance) | A lesson from one concrete event that should change behaviour | What happened, what changed, the date | A story with no consequence | `contains` |
| `example` (new guidance) | A whole worked request, good or bad, worth pointing to again | A short `title`, input context, expected output, an outcome label, why | Fragments, real client data, invented results, instructions | `contains` |
| `pointer` | Live operational data, an authoritative document read in full (one in the Knowledge Base included), or any information an external single source of truth owns and keeps changing | A title saying what lives where, `when_to_consult` (the situation, in the words a request would use), targets (system, stable reference, location), how to retrieve it and what to watch for | Rows, credentials, the source's own text | `references` to a read-only tool and to the compiled page; `contains` from kits. The agent can fetch only if a skill binds that tool, except a document in the Knowledge Base: its tools come with the connection, so link and bind none |
| `tool` (new guidance) | A durable record of an external capability the workflow uses | A `title` naming the capability, source, the `read_only` flag, short usage notes | The server's advertised schema, credentials | `binds` from skills; `offers` from kits |
| expert issue (not an asset; opened directly) | The sources do not answer a need, or disagree, and only a person can settle it | The question or the action as `title`, what it blocks, the evidence as exact quotes, a `kind` | A plausible guess; something the request already supplies | none: an issue is in no kit and no agent is given one; its `detail` names the workflow and step that needed it, and the skill of that step says to stop and ask |
| `kit` | One job | A `description` naming the situations it serves, tags, metadata (cadence, owner, inputs, confirmations) | Other kits, index or hub pages, anything no need explains | none: create it empty with the `kit` tool before staging; its assets join through a `kit_add` action in the `on_publish` of the ops that publish them; its `add_members` and the other direct writes cover changes not tied to a publish |
| `assettype` (new guidance) | A kind of context no built-in type covers and whose shape is stable | A `title`, a content schema that declares a required string `title` property, words for the curator, allowed relations | Content that fits an existing type | Declared per type |

## Checks an agent can run on a draft

- The type's required fields and size limits match `asset_types` (`max_chars`, `entry_max_chars`, `key_max_chars`, `declared_max`); a value over its limit refuses the whole batch with `asset_field_too_long` and nothing is cut, so split long content into several linked assets or shorten the field.
- A page's `description` is one or two sentences within its `max_chars`, and the body does not start by repeating it or with a citation.
- A pointer holds no rows or credentials, and its tool is read-only.
- No page copies values an external single source of truth owns (not even "decided items" with a note that the source wins): those values stay behind a pointer the page links to.
- A skill's tools are `binds`, and the kit holds each of them in its tool pool.
- No page is a copy of a document an agent can read: exact wording and values stay there, and the page says when and how to use it. For a document no agent can read, see [the rule on exact values](../../author-context-assets/references/compile-or-point.md#can-the-agent-read-the-document).
- A memory states one thing; an instruction hidden in a page is moved to a memory or a skill.
- No expert issue is in a kit: every issue names, in its `detail`, the workflow and step that needed it.
- Nothing duplicates an existing asset: search first, patch or link instead of creating a second.
