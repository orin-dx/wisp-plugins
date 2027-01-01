Applies when the repository belongs to Orin DX (`github.com/orin-dx`) or adopts Orin DX house conventions. Carries cross-language repo workflow, git, changeset, and writing rules so individual `AGENTS.md` files do not repeat them; the repo's own `AGENTS.md` wins where it differs.

## Git, commits, and worktrees

- **Signed commits:** commits must be signed with the configured key. Never pass `-c commit.gpgsign=false` or `--no-verify`; after pushing, confirm GitHub reports `commit.verification.reason == "valid"`. `[lint]` branch ruleset.
- **Worktrees:** create git worktrees under `<repo>/.worktrees/<name>`, never under `.claude/worktrees/`. Use one named worktree per task and prune merged worktrees and local branches promptly so build artifacts do not accumulate. `[review]`

## Changesets (Callisto)

- Where the repository uses Callisto changesets (`.changeset/` / `callisto add`), write one entry per user-visible topic for the people who use the tool, not the implementer. Fixes to unreleased work need no changeset.
- Open with a **bold lead-in** naming the change as users see it, followed by one line on its value, then short bullets in order: why it matters, how to adopt, and limits. Group longer entries under bold labels (`**Upgrading**`, `**Scripting**`), never `#` headings.
- Put breaking changes in a standalone paragraph starting `**Breaking:**` (old behavior, new behavior, what to do) and required user steps in one starting `**Action:**`—never inside a bullet, because Callisto surfaces them only at paragraph level. `[review]`

## Writing, docs, and ADRs

- **No hard-wrapped Markdown:** keep every prose paragraph, bullet, commit body paragraph, changeset entry, and PR body paragraph on one physical line. `[review]`
- **No emojis** in code, comments, or documentation (except where settled product output explicitly uses one). `[review]`
- **No spec/plan/criterion IDs in code:** comments, test names, and error messages describe the behavior guaranteed—never `SPEC-001`, `AC-007`, or track names. `[review]`
- **No `claude.ai` session links** in source or documentation files.
- **Decision records:** read `docs/adr/README.md` before changing a guarded boundary; reversing an accepted ADR requires a new ADR the owner accepts. Delete shipped plans under `docs/projects/` once their work merges. `[review]`
