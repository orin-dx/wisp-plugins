# Decision Records

Decide whether an architectural choice needs a durable record, and write it so a later reader with no memory of the discussion neither accepts nor reverses it blindly.

## Write one only when both gates pass

- **Architectural:** sets a boundary, model, direction, or rule that several changes must respect.
- **Expensive to reverse or not obvious from code:** a reader seeing only code would plausibly undo it, or undoing it would be costly.

One decision per record. Choices failing either gate belong elsewhere:

| Fact | Home |
| :--- | :--- |
| Architecture, model, direction, decision, rejected alternative | Decision record in `docs/adr/` |
| Session rule: command, invariant, style, routing | `AGENTS.md` |
| Required behavior | Spec |
| Current system behavior | Docs |
| Why one change was made | Commit message |
| Local personal preference | Uncommitted agent memory |

Agent memory is unshared and goes stale; never store a decision only there.

## Goal

A reader two years from now—human or agent, with zero context—can see in a minute what was decided, why it fit here, what was rejected and why, what it costs, and when to reconsider. Keep everything else elsewhere: measurements in the evaluation log, changes in commits or PRs.

## Shape

Consistent layout makes records scannable:

- Headings in order: **Decision**, **Why**, **Rejected**, **Consequences** (with a `Revisit when` trigger), **Evidence** (one line pointing to measurements or discussion).
- Lead with the point. Use short bullets with bold lead-ins for parallel items; use prose only where a causal "because" needs it.
- State findings in words; keep numbers only when the number is the constraint.
- Add `Enforced by` when a test, lint, type, or hook enforces the choice. Prefer an automated check whenever possible; the record explains why the check exists.
- Add an index guardrail in `docs/adr/README.md` (`Do not <X> without a new ADR`) for decisions an agent could undo unknowingly.

Let the decision set the length. Long records usually hold multiple decisions (split them) or a session log (move it). Older records keep their original form.

## What stays

Keep only sentences a reader two years on needs to understand the architecture or know when to revisit it. Move how-we-got-here narration elsewhere.

| Belongs in the record | Belongs elsewhere |
| :--- | :--- |
| Decision and boundary | Measurements, run counts, token figures (evaluation log) |
| Lasting forces and constraints | One-off test dates, live-run anecdotes (evaluation log) |
| Rejected options and why | Changed files, tests, versions (commit or PR) |
| Costs and revisit trigger | Open-measurement lists (one `Revisit when` line) |
| Guardrail | Investigation tour (PR or trail) |

`scripts/check-adr-style.py` warns on session-log markers and oversized records without failing CI, leaving final judgment to the writer.

## Prose

Keep causal "because" explanations and rejected alternatives. Cut discussion narration, restated code, and hedging.

## Status and change

Never rewrite an accepted record's context, decision, or options; it preserves the reasoning at the time. Update status/links and fix non-semantic typos only. To reverse a decision, write a superseding record and mark the old one superseded. Keep the active set small by gating strictly.

## Refutation and disposition

Evidence is the code, spec, or constraint governed. Read accepted records for an area before proposing a boundary; treat superseded records as history.

- **Write:** both gates pass and no accepted record covers the choice.
- **Supersede:** reverses an accepted record; cite it and state what changed.
- **Skip:** preference, routine change, or obvious from code; explain in the commit message.
- **Coverage gap:** note when `docs/adr/` is absent; absence does not prove no decision governs the area.
