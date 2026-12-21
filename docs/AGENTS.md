# docs — project documentation

## Purpose

User-facing and contributor documentation: architecture overview, API summary, development
workflow and preset/pipeline contracts.

## Ownership

- `docs/architecture/overview.md` — package layout, dependency direction and data flow.
- `docs/api/README.md` — public SDK/CLI surface summary.
- `docs/development/README.md` — local setup, tests, lint, CLI install, CI workflow.
- `docs/decisions/README.md` — durable decisions and trade-offs.

## Local Contracts

- Keep docs current with code contracts in root `AGENTS.md` and `src/kideoditor_kit/AGENTS.md`.
- Do not duplicate entire AGENTS sections; link/concept-summarize and keep practical examples
  in fenced code blocks.
- No secrets, credentials, private paths or machine-specific configuration in docs.
- Examples in docs must be valid `kd` CLI commands or SDK snippets matching current APIs.

## Work Guidance

- Update architecture overview when adding/removing a domain, pipeline layer or preset kind.
- Update development guide when commands, CI jobs or test layout changes.
- Record non-obvious FFmpeg quirks in root AGENTS "Known limitations / gotchas" first.

## Verification

- `uv run kd --help` matches documented domains/commands; spot-check updated commands with
  `--dry-run` where applicable.

## Child DOX Index

None.
