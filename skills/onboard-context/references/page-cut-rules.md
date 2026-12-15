# Cutting source documents into pages

Cut pages by what a task will ask, not by how the source files happen to be organised. A page that mirrors a source file rarely answers one question.

## Make each page easy to find

- **Write a `description` for every page**, one or two sentences within the field's `max_chars`. Say what the page holds and in which situation to use it, in the words a task would use: "Use it when a client cancels or asks whether a cancellation is free". Describe the situation, not the topic label.
- **Open the body with substance.** Start with the rule, the definition or the table. Do not open with a heading that restates the title, a citation, an introduction ("This document describes...") or a table of contents.
- **No source preamble.** A `Source:` line or a "from section 3 of the handbook" lead-in says nothing a task asks for, and every agent that reads the page has to read past it. The source is metadata: put it in the batch's provenance sources (title, customer file code, location), not in the text.

## One concept per page

- A few hundred words. If a page needs a table of contents, it is several pages; if you cannot say in one sentence what it answers, it holds more than one concept. This is good practice, not a limit. The limit is each field's `max_chars` in `coelevate asset-types --json`: a batch over it is refused with `asset_field_too_long`, with nothing cut.
- The `description` is not repeated in the body, so the body does not open by restating it.
- Split a source table along the axis a task would query: one page per activity, level or topic, not one page per file.
- Copy verbatim where exactness matters (graded lists, thresholds, descriptor tables, legal wording). Condense prose elsewhere.
- Pages link to each other and to entities. A hub or index page may list a parent's children; it is tagged `index`, lives in the wiki, and belongs to no kit.

## What is not a page

- **Procedures** (an ordered sequence an agent performs) are skills, not pages. Reference material an agent reads is a page.
- **Standing instructions** that apply whatever the task is are rules when the documents state them as an obligation or convention to follow ("never rank on age"), and memories when they record something learned from experience ("clients here reply faster to email").
- **Missing material** is a gap, recorded directly (never staged; see [gap-writes.md](../../author-context-assets/references/gap-writes.md)). If the documents hold no pronunciation standard, no score scale, no list the workflow needs, say so with a gap; do not synthesise one. A gap's `kind` is an open label: use `missing_knowledge` for absent material, and a word of your own (`decision_needed`, `stale_source`) when the debt is of another sort.

## Entities

A named thing that recurs under several names: give it a canonical name, a kind, the aliases a query would use, and a one- or two-sentence description. Entities earn their place by being mentioned from several pages; an entity mentioned once is usually just a sentence.

## Kits by need

Derive each kit from a job's needs map (created with the gaps and already-published assets it needs, then filled by the `kit_add` actions on its new pages' ops when they are published, see [kit-writes.md](../../author-context-assets/references/kit-writes.md)), not from the document's table of contents. For each need, name the page that serves it. A kit that lists a page no need explains is bloated; a need with no page is a gap or a missing page. When you are unsure whether a job needs a page, keep it in that job's kit, and never ship one kit holding everything. Keep each skill to its procedure and put background reading in pages. Write the kit's `description` as the situations it serves ("Use it when a client asks to cancel or reschedule"), in the words a person would type first, not as a topic label.
