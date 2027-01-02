---
name: pr
description: >-
  Use this, not freehand text, whenever a pull request is opened or its title or description written or updated: "open a PR", "create a pull request", "write the PR description". Produces a PR title and body from the diff and any linked spec or requirement, then delivers through the repository's configured channel after confirmation.
version: 2.0.2
---

# Courier — PR

<overview>
Produces a PR title and body from a diff plus optional linked spec/requirement, following the repository's pull request template when it has one, then opens the PR. Delegates the narrative to `pr-narrator`; opening the PR is a visible external action and always requires explicit confirmation before the `gh pr create` call fires.
</overview>

<dispatch>
| Agent | Model / Effort | Delegate When |
| :--- | :--- | :--- |
| **pr-narrator** | sonnet / medium | A PR needs a title and body a reviewer with zero context can act on. |
</dispatch>

<references>
`${CLAUDE_PLUGIN_ROOT}/shared/references/delivery/github.md` — outcome-led PR structure, observed verification, risk disclosure, review voice, labels, and `gh` commands.
</references>

<io>
**Consumes**: git diff, optionally linked `spec@1` or `requirement@1`
**Produces**: PR title, body, and labels delivered through the repository's configured review channel (follow `AGENTS.md` or active packs—for example an external delivery/trail workflow or `gh pr create`). Show the exact target, title, and body and obtain explicit user confirmation before any remote creation or mutation.
</io>
