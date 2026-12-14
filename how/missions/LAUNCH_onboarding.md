---
type: mission
title: "First-Run Onboarding — Initialize Your aiDNA Graph"
created: 2026-12-14
updated: 2026-12-14
status: planned
capability_tier: builder
---

# First-Run Onboarding (3-Minute Interactive Setup)

> **For AI Agents:** You landed here because `STATE.md` has `status: uninitialized`. Follow this exact conversational flow so the human operator gets a clean, customized graph in one short turn with minimal typing.

## Step 1 — Ask 4 Crisp Questions in One Turn

Ask the operator all four questions together (offer sensible defaults so they can answer briefly by text or voice):

1. **Name & Purpose:** What should this graph be called, what domain/project does it cover, and is there anything agents should *never* do here?
2. **Deployment Mode:** Should this be a **bare** standalone graph (default) or **embedded** inside `.agentic/` of an existing code repository?
3. **Profile:** Do you want the **full** Triad with visual canvas, Base index, and skills (default), or **min** (ultra-minimal core)?
4. **Persona & License (optional):** Would you like an optional agent persona name (or none), and which license (`Apache-2.0` default, `MIT`, or `CC-BY-4.0`)?

## Step 2 — Run Deterministic Initialization

Once the operator answers, run the bundled portable CLI (never hand-edit placeholder stubs):

```bash
python3 how/tools/aidna.py init \
  --name "<Name>" \
  --summary "<Purpose and key guardrails>" \
  --mode "<bare|embedded>" \
  --profile "<full|min>" \
  --persona "<PersonaOrEmpty>" \
  --license "<License>" \
  --non-interactive
```

This single command:
- Writes customized `AGENTS.md`, `CLAUDE.md` & `GEMINI.md` (`@AGENTS.md`), `MANIFEST.md`, `STATE.md`, `README.md`, `what/context/identity.md`, `what/decisions/adr_001_genesis.md`, and `how/missions/LAUNCH_s1.md`.
- Archives this onboarding stub into `how/sessions/history/`.
- Syncs `.obsidian/graph-colorgroups.json` into gitignored `.obsidian/graph.json`.
- Regenerates `HOME.md` and runs `aidna.py check`.

## Step 3 — Optional Local Guardrail & First Commit

1. Recommend enabling the bundled fail-closed secret scan hook:
   ```bash
   git config core.hooksPath how/tools/hooks
   python3 how/tools/aidna.py doctor
   ```
2. Summarize the initialized graph, show `aidna.py check` output (`0 errors`), remind the operator to personalize `README.md` (and `LICENSE`/`NOTICE` if they chose a license other than `Apache-2.0`), and offer to create the initial clean commit (`git add -A && git commit -s -m "Initialize <Name> aiDNA graph"`).
3. Remind the operator they can open the folder directly in **Obsidian** (Restricted Mode — 0 plugins needed) to explore `HOME.md`, `graph_map.canvas`, and `graph_index.base`.
