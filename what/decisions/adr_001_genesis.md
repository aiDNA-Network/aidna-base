---
type: decision
title: "ADR-001: Public Base Architecture & Multi-Harness Router"
created: 2026-12-14
updated: 2026-12-14
status: accepted
---

# ADR-001: Public Base Architecture & Multi-Harness Router

> [!decision] Accepted Base Architecture
> Canonical `AGENTS.md` (+ `@AGENTS.md` in `CLAUDE.md` & `GEMINI.md`), zero-dependency `aidna.py` v3.3.1, and `< 25 KB` zero-plugin Restricted-Mode Obsidian viewer.

## Context

Context graphs fail in the wild when cold-start files grow unbounded, verification depends on external host-specific scripts, or documentation locks users into a single AI coding harness or operating system.

## Decision

1. **Canonical `AGENTS.md` + `@AGENTS.md` shims (`CLAUDE.md`, `GEMINI.md`):** Make `AGENTS.md` the single harness-neutral root router, imported verbatim by `CLAUDE.md` and `GEMINI.md`, alongside cross-harness `.agents/skills/*/SKILL.md`.
2. **Zero-dependency portable CLI:** Bundle `how/tools/aidna.py` (stdlib Python 3, OS-agnostic) so every cloned template manages sessions, scaffolds artifacts, and validates itself identically on macOS, Linux, Windows/WSL, and CI.
3. **Restricted-Mode Obsidian Viewer (`< 25 KB`, 0 plugins):** Ship core-only `.obsidian/` config, dual-mode Portolan Observatory CSS, zero-crossing JSON Canvas map, and 8-view core Obsidian Base, while keeping volatile `workspace*.json` and `graph.json` gitignored.

## Consequences

- Any developer or agent can clone the template, initialize in under 3 minutes, and open a clean visual vault in Obsidian with zero setup scripts or community plugin risk.
- When you run `aidna.py init`, this file is replaced with your own graph's `ADR-001: Genesis`.

## Ratification

- **Ratifier:** aiDNA Network Steward
- **Gate:** Template baseline (`R-001`)
- **Date:** 2026-12-14
- **Scope:** `aiDNA-Network/aidna-base` v3.3.1 root layout, CLI, and viewer contract
