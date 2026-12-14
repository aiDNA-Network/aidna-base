---
type: manifest
title: "aiDNA Base Template"
created: 2026-12-14
updated: 2026-12-14
status: active
mode: bare
visibility: public
license: "Apache-2.0"
aidna_conformance: "standard+aidna_v3.full"
aidna_profile_version: "3.3.1"
steward: "aiDNA Network"
last_edited_by: aiDNA-Network
---

# MANIFEST — aiDNA Base Template

**Purpose.** Canonical public starter template for building bounded-context, multi-harness, Obsidian-ready aiDNA knowledge and operations graphs that interoperate across the open aiDNA Network.

## Entry points

| Path | Role |
|---|---|
| `AGENTS.md` | Canonical harness-neutral root router (`CLAUDE.md` & `GEMINI.md` import `@AGENTS.md`) |
| `STATE.md` | Live working state and single `next_prompt:` handoff pointer |
| `HOME.md` | Auto-generated status dashboard (`python3 how/tools/aidna.py home`) |
| `README.md` | Curated human-facing front door, architecture blueprints, and Quickstart |
| `what/docs/aidna_standard_v3.md` | Self-contained aiDNA Public Standard v3.3.1 |
| `what/docs/examples.md` | Worked session, ADR, coordination memo, and federation examples |
| `what/docs/obsidian_guide.md` | Restricted-Mode Obsidian viewer tour & opt-in guide |
| `what/ontology.md` | Closed `type:` and `status:` vocabularies |
| `what/canvas/graph_map.canvas` | Clickable JSON Canvas visual architecture map |
| `what/views/graph_index.base` | Zero-plugin Obsidian Base live index (8 views) |
| `how/tools/aidna.py` | Zero-dependency CLI (`status`, `init`, `session`, `new`, `check`, `home`, `graduate`, `obsidian-sync`, `pin`, `close`, `doctor`) |
| `how/missions/LAUNCH_onboarding.md` | Interactive 4-question first-run onboarding guide |
| `.agents/skills/` | Cross-harness Agent Skills (`aidna-init`, `aidna-session`, `aidna-close`, `aidna-audit`, `aidna-graduate`) |
| `who/governance/rulings.md` | Human operator ruling ledger |
| `who/federation/peers.md` | Peer graph registry for immutable federation pointers |

## Root exceptions

| Entry | Class | Rule |
|---|---|---|
| `CHANGELOG.md`, `STATE_history.md` | 1 governance-adjacent | append-only history |
| `CLAUDE.md`, `GEMINI.md` | 2 harness shim | 1-line `@AGENTS.md` import |
| `README.md`, `QUICKSTART.md`, `LICENSE`, `NOTICE`, `CONTRIBUTING.md`, `SECURITY.md` | 3 open-source convention | human-facing repository docs |
| `.gitignore`, `.gitattributes`, `.git/`, `.github/`, `.agents/`, `.obsidian/`, `.obsidianignore` | 3 tool convention | multi-harness & Restricted-Mode Obsidian viewer |
| `state/` | 4 ignored runtime | never tracked in git |
| `HOME.md` | 5 generated | regenerated deterministically by `how/tools/aidna.py home` |

## Extensions

| Extension | Kind | Where | Check |
|---|---|---|---|
| *(none yet)* | - | - | Register domain `type:` values here before use |
