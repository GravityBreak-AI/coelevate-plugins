# Compile or point

Decide this for every source before you write anything from it: compile it into the context, point to it, or do both. The sources themselves stay where they are and as they are; the context holds what helps an agent act, and cites where it came from.

| Choose | When | What you write |
|---|---|---|
| **Compile** | Distilling the source helps an agent act: a how-to, a set of conventions, a decision and its reason | A page or a skill in your own words, with the original cited |
| **Point** | The source has to be read in full or read fresh: a document whose exact wording matters, or data that changes on its own (a customer list, bookings, tickets, mail) | A pointer: where it lives, how to reach it, when to consult it, what to watch for |
| **Both** | A short summary covers the common case and the full text is still needed at times | A short page, and a pointer to the original |

Whatever you choose:

- Do not paste a source in whole, and do not change the source.
- Do not put operational rows (customers, bookings, tickets) into an asset.
- Do not store a credential anywhere, a pointer included. Say where access is asked for instead.
- **When in doubt, point**, and tell the reviewer the choice is open. A missing summary costs an agent one lookup; a wrong or outdated copy misleads it without anyone noticing.

## An external single source of truth is pointed to, never copied

The context is a layer on top that organizes what the business knows. It does not mirror the systems that own information. When something has an external single source of truth (a system or document that owns it and keeps changing it: a page in the team's own wiki declared authoritative, a CRM, a pricing sheet, a policy another team owns), that source is pointed to, and its values never go into a page:

- Not as a summary, not as "the decided items only", and not with a note saying the source wins on conflict. A copied value is a second copy, and it goes stale the first time the source changes, while every agent reading the page keeps trusting it.
- Pages, skills and kits that need those values link to the pointer with `references` and tell the agent to read the source through it.
- "Both" applies to such a source only when the context adds distilled knowledge the source does not hold: how to apply it, when it matters, how it relates to other things. That page links to the pointer for every value instead of restating it.

**The check before you stage a page.** For each fact on the page, ask: does an external system or document own this and keep changing it? If yes, it belongs behind a pointer: stage or reuse the pointer, link to it, and remove the fact from the page. Keep on the page only what the context itself owns.

**The anti-pattern.** A courier company keeps its delivery zones and surcharges in a spreadsheet the operations team updates. Someone stages a page listing today's zones and surcharges, with a line saying the spreadsheet wins on conflict. Next month a surcharge changes in the spreadsheet, the page still shows the old one, and an agent quotes it. The right shape is a pointer to the spreadsheet (when to consult: whenever a delivery price or zone is quoted), with the quoting skill linked to it, and at most a page on how to choose between two zones that both fit.

## What this means when you stage ops

- **Compile** a source into a wiki page (what to know) or a skill (what to do), citing the original in the batch's sources.
- **Point only** by staging a pointer asset: its title says what lives where, `when_to_consult` describes the situation in which to look, `targets` name the system and object, and `instructions` say how to retrieve it and what to watch for. Rows and credentials never go in.
- **Both** is a compiled page plus a pointer, joined by a `references` link between them, so a reader of the summary can reach the full source. When the source is an external single source of truth, the page holds only what the source does not, and every value stays behind the pointer.
- The tool an agent fetches with is not part of the pointer's body. It is a `references` link from the pointer to a read-only tool, staged like any other link.
- When in doubt, point, and say in the op's `rationale` that the choice is open for the reviewer.
