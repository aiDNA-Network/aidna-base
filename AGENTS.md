---
type: governance
title: "aiDNA Base Template"
created: 2026-12-14
updated: 2026-12-14
status: active
last_edited_by: aiDNA-Network
---

# aiDNA Base — Agent Router

> **New graph?** Check [STATE.md](STATE.md). If `status: uninitialized`, follow [how/missions/LAUNCH_onboarding.md](how/missions/LAUNCH_onboarding.md) to interview the operator (4 quick questions) and initialize this graph with `python3 how/tools/aidna.py init`.

## Identity

This repository is an **aiDNA context graph** (`standard+aidna_v3.full`, v3.3.0) — a clean, git-native knowledge and operations graph shared by humans and AI agents. `AGENTS.md` is the canonical harness-neutral root router; [CLAUDE.md](CLAUDE.md) and [GEMINI.md](GEMINI.md) import `@AGENTS.md` so Claude Code, Antigravity, Codex, Cursor, Windsurf, and Gemini CLI all follow one single source of truth.

## Cold-Start Reading Order

1. Read this router (`AGENTS.md`) and [STATE.md](STATE.md).
2. Open the single stub named in `STATE.md` `next_prompt:` (never preload the whole repository).
3. Load deeper files on demand via [what/AGENTS.md](what/AGENTS.md), [how/AGENTS.md](how/AGENTS.md), and [who/AGENTS.md](who/AGENTS.md).

## Standing Rules

1. **Current truth only.** Live files state what is true *now*. History belongs in git, [CHANGELOG.md](CHANGELOG.md), append-only [STATE_history.md](STATE_history.md), and Architecture Decision Records (`superseded_by:`).
2. **Closed vocabularies.** `type` and `status` use only the values defined in [what/ontology.md](what/ontology.md); register any new domain type in [MANIFEST.md](MANIFEST.md) (`## Extensions`) first.
3. **Pointers, not copies.** Reference peer or external graphs as `<graph>/<path> @ <sha7>` (or public repo URL + tag/SHA) rather than copying bodies across repos.
4. **Measured, never guessed.** Verify byte ceilings, frontmatter, relative links, lock state, and hygiene with `python3 how/tools/aidna.py check` before closing any sitting.
5. **Two acts, never one.** Separate structural file moves from external interface/wire renames, each with an explicit rollback.
6. **Rulings belong to the human operator.** When an un-briefed consequential choice arises, present <= 4 options (recommended first, strongest counter-case beside it) and wait for human confirmation in [who/governance/rulings.md](who/governance/rulings.md).
7. **Credentials are wires.** Never commit, print, or paste raw secrets, API keys, tokens, or personal PII into tracked files; name a secret-store reference only.

## Ceilings

Checked automatically by `python3 how/tools/aidna.py check`:
- `AGENTS.md` <= 12,288 B (target <= 8,192 B)
- `STATE.md` <= 8,192 B (graduate verbatim to `STATE_history.md` above 6,144 B via `python3 how/tools/aidna.py graduate --apply`)
- `MANIFEST.md` <= 6,144 B
- `HOME.md` <= 12,288 B

## Map

```text
.
├── AGENTS.md · CLAUDE.md · GEMINI.md (@AGENTS.md) · STATE.md · STATE_history.md · MANIFEST.md · CHANGELOG.md · HOME.md
├── README.md · QUICKSTART.md · LICENSE · NOTICE · .obsidian/ (<25 KB, 0 plugins) · .agents/skills/
├── what/   Knowledge, ontology, ADRs, Public Standard v3.3, graph_map.canvas, graph_index.base
├── how/    Tools (aidna.py + pre-push hook + tests), lean templates, missions, single-writer sessions, backlog
└── who/    Human rulings log, staged coordination memos, federation guide
```

## Safety

- Never commit anything under `state/` (ignored runtime/scratch) or volatile Obsidian files (`.obsidian/workspace*.json`, `.obsidian/graph.json`).
- Keep at most one active session file in `how/sessions/active/`.
- Never run destructive git commands (`reset --hard`, `push --force`) or push to external remotes without explicit operator approval.
- Working habits: [what/context/agent_protocol.md](what/context/agent_protocol.md).
