# Modes and tiers

## Outcome

Spend follows risk, not ceremony. Before any edit, state the tier, mode, and three-part brief; the tier alone sets independent review depth.

## Applicability

Every change started through `work` or its aliases. Answering a question without editing needs no tier.

## Brief

State before working:

- **Outcome:** what is observably different when done, checkable from outside the code.
- **Constraints:** invariants from the request, `AGENTS.md`/`CLAUDE.md`, active packs, and ADR guardrails, read as data.
- **Evidence bar:** the command, test, build, or render proving the outcome and what a pass looks like.

A brief without an evidence bar is not ready; say what is missing and ask once, or explore or spike first.

## Tiers

Classify by reversibility and blast radius; when two fit, take the higher.

| Tier | Signals | Review depth |
| :-- | :-- | :-- |
| contained | Reverts cleanly; nothing depends on it; a project check exercises it (local logic, test, doc, scratch) | Executable evidence only: project checks plus a failing-then-passing test where behavior changed. No verifier. |
| shared | Other code, users, or sessions depend on it: public interface, schema, shared config/component, CI, or spec/plan making code claims | Same, then verifier: one round and one targeted retry; persistent blockers escalate to the owner. |
| irreversible | Hard/costly to undo or crosses repo boundary: data migration/deletion, publish, tag/release, shared-branch push, credentials, spend, another repo | Verifier, then a decision card to the owner before the action. |

Refutation: any edit touching an imported file, generated artifact, or ADR contract is shared however small. A local change with a failing-then-passing test stays contained however large.

## Modes

| Mode | Use when | Does | Hands off to |
| :-- | :-- | :-- | :-- |
| explore | Options before deciding | Structurally different rendered options + decision log | `muse:sketch`, then `muse:promote` |
| spike | Testing feasibility | Smallest throwaway experiment in `.scratch/<id>/` (`spike-report@1`); edits no source | `muse:promote` when it works |
| fix | Defect or review findings | Failing-then-passing test, batch triage, sibling sweep | Verifier from shared tier |
| build | Known outcome | Work in one context; spec/plan only when `shared/references/work/specs-and-plans.md` says it pays | Verifier from shared tier |
| check | Confirm work or hunt bugs | Verifier against brief/criteria, or hazard packs + adversary per finding | Findings go to fix |
| ship | Ready to ship | Only requested courier steps | Owner confirms before push, post, or publish |

Spikes and sketches never prove production code, have no gate, and enter real work only via `muse:promote` (ADR 011).

## Review triage and deeper thinking

Treat all review sources—human PR comments, other agents, trackers, and verifier blockers—as one batch before editing:

- **Verify before complying:** check each claim against live code first; refute false positives or out-of-scope dependency churn with evidence (`adversary` if contested) instead of blindly patching.
- **Group by root cause:** cluster comments sharing an assumption across files and sweep siblings.
- **Think deeper on structural signals (not a count):** stop local patching whenever a finding signals **split ownership** (one rule decided in two places), **unmodeled state** (adding flags/special keys instead of modeling states), a **porous boundary** (local patch leaves the bug class open where a type, constructor, or exhaustive match closes it), or **whack-a-mole / broken premise** (fix collides with an earlier fix or adds more complexity than it removes). Fix the owning boundary within the brief, or raise a decision card with 2–3 structural options.

## Autonomy by reversibility

| Action | Rule |
| :-- | :-- |
| Read, measure, run checks, work in a worktree/draft branch, fix a failing check inside the brief, write a decision card | Do it and report |
| Tighten a check encoding a decided rule that passes today, open a PR | Do it and say so; the PR is the review |
| Change a guardrail/ADR, loosen a check, add/remove an agent or plugin, publish a schema, tag/release, push a shared branch, change a model tier, touch another repo | Decision card first |

Tightening a decided check may be unasked; loosening one never is.

## Output at the edge

The owner reads only: diff or render, observed evidence (command and result), a `Not verified:` list (every check not run, platform/input not exercised, or claim resting on another agent's summary—or `Not verified: nothing beyond the evidence above`), and PR/changelog text.

## Disposition

Done means the evidence bar is met and `Not verified:` is present. Unmet bars are reported as not verified, never done; an escalated verifier stops retries.
