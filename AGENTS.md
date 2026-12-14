---
type: governance
title: "aiDNA Base Template"
created: 2026-12-14
updated: 2026-12-14
status: active
last_edited_by: aiDNA-Network
---

# aiDNA Base — Agent Router

> **New graph?** Check [STATE.md](STATE.md). If `status: uninitialized`, follow [how/missions/LAUNCH_onboarding.md](how/missions/LAUNCH_onboarding.md) (4 quick questions) and run `python3 how/tools/aidna.py init`.

## Identity

This repo is an **aiDNA context graph** (`standard+aidna_v3.full`, v3.3.1) — a bounded, git-native knowledge and operations graph shared by humans and AI agents. `AGENTS.md` is the canonical harness-neutral router; [CLAUDE.md](CLAUDE.md) and [GEMINI.md](GEMINI.md) import `@AGENTS.md` so every harness follows one source of truth.

## Cold-Start Reading Order

1. Read this router (`AGENTS.md`) and [STATE.md](STATE.md) (or run `python3 how/tools/aidna.py status --oneline`).
2. Open the single stub named in `STATE.md` `next_prompt:` (never preload the whole repo).
3. Load deeper files on demand via [what/AGENTS.md](what/AGENTS.md), [how/AGENTS.md](how/AGENTS.md), and [who/AGENTS.md](who/AGENTS.md).

## Standing Rules

1. **Current truth only.** Live files state what is true *now*. History belongs in git, [CHANGELOG.md](CHANGELOG.md), append-only [STATE_history.md](STATE_history.md), and ADRs (`superseded_by:`).
2. **Closed vocabularies.** `type` and `status` use only [what/ontology.md](what/ontology.md); register domain extensions in [MANIFEST.md](MANIFEST.md) (`## Extensions`) first.
3. **Pointers, not copies.** Cite peers as `<graph>/<path> @ <sha7>` via `python3 how/tools/aidna.py pin` — never copy bodies across repos.
4. **Measured, never guessed.** Verify ceilings, frontmatter, links, embeds, lock state, and hygiene with `python3 how/tools/aidna.py close` before committing.
5. **Two acts, never one.** Separate structural file moves from external interface/wire renames, each with an explicit rollback.
6. **Agents draft. Named humans ratify.** Surface un-briefed consequential choices as <= 4 options (recommended first + strongest counter-case) and log human sign-off in [who/governance/rulings.md](who/governance/rulings.md).
7. **Credentials are wires.** Never commit, print, or paste raw secrets, tokens, or personal PII; name secret-store items only.

## Ceilings

Checked by `python3 how/tools/aidna.py check`:
- `AGENTS.md` <= 12,288 B (target <= 8,192 B) · `MANIFEST.md` <= 6,144 B · `HOME.md` <= 12,288 B
- `STATE.md` <= 8,192 B (graduate verbatim > 6,144 B via `python3 how/tools/aidna.py graduate --apply`)

## Map

```text
.
├── AGENTS.md · CLAUDE.md · GEMINI.md (@AGENTS.md) · STATE.md · STATE_history.md · MANIFEST.md · CHANGELOG.md · HOME.md
├── README.md · QUICKSTART.md · LICENSE · NOTICE · .obsidian/ (<25 KB, 0 plugins) · .agents/skills/
├── what/   Knowledge, ontology, ADRs, Standard v3.3.1, examples, Obsidian guide, assets, Canvas, Base
├── how/    aidna.py (status/session/new/check/close) + pre-push hook + tests, templates, missions, sessions
└── who/    Human rulings ledger, staged coordination memos, federation peer registry
```

## Safety

- Never commit `state/` or volatile Obsidian files (`.obsidian/workspace*.json`, `.obsidian/graph.json`).
- Keep at most one active session in `how/sessions/active/` (`aidna.py session start` / `session finish`).
- Never run destructive git (`reset --hard`, `push --force`) or push externally without explicit operator approval.
- Working habits: [what/context/agent_protocol.md](what/context/agent_protocol.md).
