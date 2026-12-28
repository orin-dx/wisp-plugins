# Changesets

## Outcome

Record one user-visible outcome in `changeset@3` so release tooling preserves meaning and computes semver without reinterpreting prose. See `shared/schemas/changeset@3.json`.

## Consumer impact

| Value | Use when |
| :--- | :--- |
| `behavior-change` | Existing observable consumer behavior changes |
| `new-capability` | Consumers gain a new capability |
| `internal-only` | No behavior changes outside the repository |

`release-summarizer` omits `internal-only` entries from consumer release notes.

## Topic boundary

Write one changeset per user-visible outcome, not per PR or commit, using these signals in priority order:

1. A shared requirement, spec, or plan defines one scope.
2. The author identifies a coordinated delivery scope.
3. The live diff shows one part exists because of another.

Never split one outcome by package or file count, and never bundle independent changes merely because they share a branch. If uncertain, record the ambiguity in `reasoning` and split to keep impact classification accurate. Verify `consumer_impact`, `semver_impact`, files, tests, and evidence against that outcome's own diff slice.

## Disposition

| `disposition` | Use when |
| :--- | :--- |
| `new` | Consumer-visible outcome has no unreleased entry yet |
| `update-existing` | Extends an unreleased entry; name it in `updates` and write the full updated entry |
| `none` | Invisible to consumers or fixes an unreleased change; `summary` explains why |

## Semver

| Change | Impact |
| :--- | :--- |
| Docs, self-description, internal refactor, or test-only | `none` |
| Bug fix in runtime agent or skill behavior | `patch` |
| New optional schema field, new schema, skill, or plugin | `minor` |
| New CLI flag, command, or option whose default preserves current behavior | `minor` |
| Changed CLI output, exit code, or default that scripts or readers depend on | `major` |
| New optional field in a serialized file or machine-readable output, or new format | `minor` |
| Removed, renamed, or newly required field in a serialized file or output | `major` |
| Removed or renamed schema field (requires a new schema version) | `major` |
| Renamed plugin ID or incompatible consumer behavior | `major` |

Release version is `max(semver_impact)` across included changesets; classification comes from the structured field, not prose tone.

## Breaking changes

State old behavior, new behavior, and required consumer action. Never mark an internal change breaking unless a supported consumer contract changes.

## Entry shape

Changesets become the changelog; write for users, not implementers. Repository-specific mechanics (`.changeset/`, CLI, package names) take precedence; otherwise use this shape:

- Open with a **bold lead-in** naming the visible change, then one line on user value.
- Follow with short bullets in order: why it matters, how to adopt (commands, config, migration), and limits. Sub-bullets hold detail.
- Group longer entries under bold labels (`**Upgrading**`, `**Scripting**`), never `#` headings.
- Put breaking changes in a standalone paragraph starting `**Breaking:**` (old, new, action) and required steps in one starting `**Action:**`—never inside a bullet, because tools like Callisto only extract paragraph-level markers.
- One idea per bullet; a single line is fine when sufficient. Name concrete things (flag, link, field) rather than vague verbs ("supports", "identifies").

Bad: `Adds an optional pr field to the preview file and links changes to PRs.`

Good:

```markdown
**Release PRs link each change to its pull request.** Open the review and discussion behind any line without searching.

- Shown as `#123` next to the change.
- A changeset pushed without a pull request gets no link.
- **Scripting:** the `--emit-preview` file has an optional `pr` for each change.
```

## Voice

Lead with observable consumer impact; omit internal agent or file detail unless consumers need it. State limits and migration steps directly. Full standard: `shared/references/authoring/voice.md`.

## Changeset, commit, and release note

| Artifact | Reader | Focus |
| :--- | :--- | :--- |
| Commit | Maintainer | Technical outcome and non-obvious reason |
| Changeset | Consumer and release tooling | Observable impact and semver |
| Release note | Upgrading consumer | Grouped impact and required action |

Write a changeset for runtime behavior changes, new consumer capabilities, tier changes, schema changes, new skills/plugins, or verification protocol changes. Skip docs, reference-only, internal refactor, and test-only changes unless they alter runtime agent instructions.

## Release shape

```markdown
## v2.0.0 (2026-08-04)

### Breaking Changes
- Old behavior → new behavior. Required action.

### New Features
- Consumer-visible capability.

### Bug Fixes
- Corrected consumer-visible behavior.
```
