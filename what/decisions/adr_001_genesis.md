---
type: decision
title: "ADR-001: Public Base Architecture & Multi-Harness Router"
created: 2026-12-14
updated: 2026-12-14
status: accepted
---

# ADR-001: Public Base Architecture & Multi-Harness Router

> [!decision] Accepted Base Architecture
> Canonical `AGENTS.md` (+ `@AGENTS.md` in `CLAUDE.md` & `GEMINI.md`), zero-dependency `aidna.py`, and `< 25 KB` Restricted-Mode Obsidian viewer.

## Context

Context graphs fail in the wild when cold-start files grow unbounded, verification depends on external host-specific scripts, or documentation locks users into a single AI coding harness or operating system.

## Decision

1. **Canonical `AGENTS.md` + `@AGENTS.md` `CLAUDE.md`:** Make `AGENTS.md` the single harness-neutral root router, imported verbatim by `CLAUDE.md`, alongside cross-harness `.agents/skills/*/SKILL.md`.
2. **Zero-dependency portable CLI:** Bundle `how/tools/aidna.py` (stdlib Python 3, OS-agnostic) so every cloned template validates itself identically on macOS, Linux, Windows/WSL, and CI.
3. **Restricted-Mode Obsidian Viewer (`< 25 KB`, 0 plugins):** Ship core-only `.obsidian/` config, dual-mode CSS, JSON Canvas map, and core Obsidian Base views, while keeping volatile `workspace*.json` and `graph.json` gitignored.

## Consequences

- Any developer or agent can clone the template, initialize in under 3 minutes, and open a clean visual vault in Obsidian with zero setup scripts or community plugin risk.
- When you run `aidna.py init`, this file is replaced with your own graph's `ADR-001: Genesis`.
