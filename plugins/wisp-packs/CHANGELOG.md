# Changelog

— wisp-packs

## [5.1.0] - 2026-12-31

### Added
- New opt-in packs: `entire` (Entire Graph, Brain, Checkpoints, Trails, and verified host constraints), `linear` (Linear MCP intake, issue linking, and AIG sync), and `orin-house` (cross-language Orin DX git, worktree, Callisto changeset, writing, and ADR conventions).

### Changed
- Aligned version to ecosystem lockstep (`5.1.0`).
- Tightened `rust-house` (`<module>/tests.rs`, core/output separation, order/thread determinism, atomic writes, MIT-vs-FSL license boundary, NAPI `catch_unwind`, `michi-core`) and `ts-house` (`moon`/`just`/`pnpm` layering and behavior-over-appearance testing).

## [1.0.0] - 2026-11-15

### Added
- Packs: plain markdown on how the owner builds, starting with `rust-house` and `ts-house`, mined from the repos' own rules and review findings.
- Three commands: `load` (apply packs by name), `list` (available and declared packs) and `suggest` (recommend packs for a repo, edits nothing).
- A SessionStart hook on Claude Code that injects the packs a repo declares with a `Packs:` line in `AGENTS.md`, once each.
