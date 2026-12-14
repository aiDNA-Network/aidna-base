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
3. **Open in Obsidian** (`Open folder as vault` -> keep **Restricted Mode ON**):
   - Check the **Bookmarks** sidebar (`Start Here` and `Reference & Guides` groups).
   - Open Graph View — triad colors (`who/` plum, `what/` cyan, `how/` mint) are already synced!
4. **Commit your initialized graph:**
   ```bash
   git add -A
   git commit -s -m "Initialize MyProject aiDNA graph"
   ```

---

## Path 2 — Inside an Existing Code Repository (Embedded Mode)

Best when you want bounded agent memory alongside `src/`, `tests/`, `package.json`, or `pyproject.toml`.

1. Clone `aidna-base` into a temporary directory and run `how/tools/aidna.py init`:
   ```bash
   python3 how/tools/aidna.py init \
     --root /path/to/your-repo \
     --name "MyApp" \
     --summary "Embedded architecture and session memory for MyApp." \
     --profile min \
     --mode embedded
   ```
2. Your entire aiDNA triad lives cleanly inside `.agentic/`.
3. A compact root `AGENTS.md` (with `CLAUDE.md` and `GEMINI.md` importing `@AGENTS.md`) points every agent harness to `.agentic/AGENTS.md` and `.agentic/STATE.md`.
4. `python3 .agentic/how/tools/aidna.py status` and `check` auto-detect `.agentic/` from the repository root.

---

## Daily Sitting Rhythm (4 Commands)

```bash
# 1. Inspect bounded state and lock status at cold start
python3 how/tools/aidna.py status --oneline

# 2. Open a single-writer sitting with an explicit write fence
python3 how/tools/aidna.py session start schema_update --fence "what/context/,what/decisions/"

# 3. Scaffold numbered ADRs, missions, memos, ideas, campaigns, or rulings
python3 how/tools/aidna.py new adr "Standardize Thermal Units"
python3 how/tools/aidna.py new mission "Ingest NOAA Feed" --launch --set-next

# 4. Archive session, update STATE.md & CHANGELOG.md, regenerate HOME.md, and verify
python3 how/tools/aidna.py session finish \
  --next how/missions/LAUNCH_ingest_noaa_feed.md \
  --summary "Standardized thermal units (ADR-002)"
```

When `STATE.md` exceeds `6,144 B`, graduate older entries verbatim with a byte-exact loss gate:
```bash
python3 how/tools/aidna.py graduate --apply
```

Need deeper detail? Read the [aiDNA Public Standard v3.3.1](what/docs/aidna_standard_v3.md), [Worked Examples](what/docs/examples.md), and the [Obsidian Viewer Guide](what/docs/obsidian_guide.md).
