# Quickstart — 3 Minutes to a Running aiDNA Graph

This guide walks through the two standard ways to use `aidna-base`: as a **standalone knowledge/operations graph (Bare Mode)** or **embedded inside an existing codebase (Embedded Mode)**.

---

## Path 1 — Standalone Graph (Bare Mode)

Best for research hubs, domain knowledge graphs, personal/team operations, or multi-repo workspace hubs.

1. **Create from template** on GitHub (`Use this template`) and clone locally.
2. **Start your AI agent** (Claude Code, Antigravity, Codex, Cursor, Windsurf, or Gemini CLI) and say:
   > *"Initialize this aiDNA graph."*
   Or run the CLI directly:
   ```bash
   python3 how/tools/aidna.py init \
     --name "MyProject" \
     --summary "Structured context graph for MyProject." \
     --profile full \
     --mode bare
   ```
3. **Open in Obsidian** (`Open folder as vault` -> Restricted Mode):
   - Check the **Bookmarks** sidebar for `HOME.md`, `graph_map.canvas`, and `graph_index.base`.
   - Open Graph View — triad colors (`who/` plum, `what/` cyan, `how/` mint) are already synced!
4. **Commit your initialized graph:**
   ```bash
   git add -A
   git commit -m "Initialize MyProject aiDNA graph"
   ```

---

## Path 2 — Inside an Existing Code Repository (Embedded Mode)

Best when you want bounded agent memory alongside `src/`, `tests/`, `package.json`, or `pyproject.toml`.

1. Copy `how/tools/aidna.py` (or clone `aidna-base` into a temporary folder) and run:
   ```bash
   python3 how/tools/aidna.py init \
     --root /path/to/your-repo \
     --name "MyApp" \
     --summary "Embedded architecture and session memory for MyApp." \
     --profile min \
     --mode embedded
   ```
2. Your entire aiDNA triad lives cleanly inside `.agentic/`.
3. Add a brief pointer in your repo's root `AGENTS.md` (and `CLAUDE.md` -> `@AGENTS.md`):
   ```markdown
   Read `.agentic/AGENTS.md` and `.agentic/STATE.md` before starting work.
   ```
4. `python3 .agentic/how/tools/aidna.py check` automatically detects `.agentic/` from the repository root.

---

## Daily Sitting Rhythm (2 Minutes to Learn)

1. **Open:** Read `AGENTS.md` -> `STATE.md` -> the single stub in `STATE.md` `next_prompt:`. Create one active session note in `how/sessions/active/`.
2. **Work:** Declare your write fence (which files you plan to edit). Keep live files focused on *current truth*. Put architectural decisions in `what/decisions/adr_NNN_*.md`.
3. **Close:**
   - Move the active session file to `how/sessions/history/<YYYY-MM>/`.
   - Update `STATE.md` `## Now` and `next_prompt:`.
   - If `STATE.md` exceeds `6,144 B`, run `python3 how/tools/aidna.py graduate --apply`.
   - Regenerate `HOME.md` and run the conformance gate:
     ```bash
     python3 how/tools/aidna.py home
     python3 how/tools/aidna.py close
     ```
   - Make one clean, scoped local commit.

Need deeper detail? Read the [aiDNA Standard v3.3](what/docs/aidna_standard_v3.md).
