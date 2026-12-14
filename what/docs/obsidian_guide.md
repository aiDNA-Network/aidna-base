---
type: context
title: "Obsidian Viewer Guide (Zero-Plugin Restricted Mode)"
created: 2026-12-14
updated: 2026-12-14
status: active
---

# Obsidian Viewer Guide

> [!context] Zero Plugins, Zero Lock-In
> Every `full` aiDNA graph ships a lightweight (`< 12 KB`), 100% **Restricted-Mode safe** Obsidian configuration built exclusively on core Obsidian features: Bookmarks, Properties, Callouts, Canvas, Core Bases, Graph View, and one local CSS snippet (`aidna_observatory.css`).

---

## 1. Open in 10 Seconds

1. Launch Obsidian and choose **Open folder as vault** -> select your graph repository root.
2. Keep **Restricted Mode ON** — no community plugins are installed or required.
3. Run once (automatically done by `aidna.py init`) to apply Triad node colors in Graph View without tracking volatile files in git:
   ```bash
   python3 how/tools/aidna.py obsidian-sync
   ```
4. Open the **Bookmarks** sidebar (`Start Here` and `Reference & Guides` groups).

---

## 2. Included Visual Surfaces

| Surface | Path | What It Gives You |
|---|---|---|
| **Live Control Plane** | [HOME.md](../../HOME.md) | Auto-generated dashboard with cold-start byte budget, active handoff, and clickable Triad indexes |
| **Visual Architecture Map** | [what/canvas/graph_map.canvas](../canvas/graph_map.canvas) | Interactive JSON Canvas showing Cold-Start flow (`AGENTS -> STATE -> next_prompt`) and the `what/` · `how/` · `who/` Triad |
| **Live Structured Index** | [what/views/graph_index.base](../views/graph_index.base) | 8 zero-plugin Obsidian Base tables (All Notes, Missions & Campaigns, ADRs, Sessions, Coordination Memos, Knowledge & Docs, Backlog & Ideas, Governance) |
| **Triad Graph Colors** | `.obsidian/graph-colorgroups.json` | Plum (`who/`), Cyan (`what/`), Mint (`how/`), and Sovereign Plum (root governance) synced into gitignored `.obsidian/graph.json` |
| **Observatory CSS** | `.obsidian/snippets/aidna_observatory.css` | Dual `station-dark` and `science-light` themes meeting WCAG AA (`>= 4.5:1`) contrast, Triad folder tints, and clean table styling |

---

## 3. Four Semantic Callouts

Use these four built-in callouts in notes, ADRs, sessions, and rulings — styled consistently in both dark and light mode:

```markdown
> [!decision] Accepted Architecture
> Purple scale icon — for ADRs and durable design choices.

> [!status] Active Handoff / SITREP
> Mint pulse icon — for live state summaries and sitting checkpoints.

> [!gate] Human Ratification / Acceptance Gate
> Amber shield icon — reserved strictly for human sign-off and RED -> GREEN gates.

> [!context] Scope & Background
> Cyan compass icon — for identity, boundaries, and framing notes.
```

---

## 4. Safe Daily Editing Habits in Obsidian

- **New notes (`Cmd/Ctrl + N`)** automatically land in `what/context/` (`newFileFolderPath`), keeping the graph root clean so `aidna.py check` always passes `root_shape`.
- **Pasted images & diagrams** automatically land in `what/assets/` (`attachmentFolderPath`) and are validated by `aidna.py check`.
- **Standard Markdown links** (`[label](relative/path.md)`) are enabled by default (`useMarkdownLinks: true`, `newLinkFormat: "relative"`), so every link works identically in Obsidian, GitHub, VS Code, and AI agent tools.
- **Git hygiene:** `.obsidian/workspace*.json` and `.obsidian/graph.json` are gitignored so moving panes or zooming never dirties `git status`.

---

## 5. Optional Local-Only Power-User Extensions

The base template intentionally forbids community plugins so any stranger or enterprise security team can open a graph immediately in Restricted Mode. Once you initialize your own private fork, you MAY opt in locally (never inside the shared template) to optional tools such as:

- **Obsidian Git** — visual diff & commit sidebar for non-CLI collaborators (keep `auto-push` OFF so human push gates remain respected).
- **Templater** — bind `how/templates/` to hotkeys if you prefer GUI note creation over `python3 how/tools/aidna.py new`.
- **Linter** — auto-update `updated:` timestamps on save (configure it to skip `HOME.md` and `STATE_history.md`).
