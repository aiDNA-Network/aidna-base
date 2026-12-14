# aiDNA Base — Context Graph Template

[![aiDNA Standard v3.3](https://img.shields.io/badge/aiDNA%20Standard-v3.3.0-946ae0)](what/docs/aidna_standard_v3.md)
[![License: Apache-2.0](https://img.shields.io/badge/Code-Apache--2.0-64d2ff)](LICENSE)
[![Docs: CC-BY-4.0](https://img.shields.io/badge/Docs-CC--BY--4.0-8fe0a6)](NOTICE)
[![Obsidian: Restricted Mode Safe](https://img.shields.io/badge/Obsidian-0%20Plugins%20%7C%20%3C25KB-b185f2)](#visual-context-viewer-obsidian)

**A clean, file-first template for building bounded-context knowledge and operations graphs shared effortlessly between humans, AI agents, and the open [aiDNA Network](https://aidna.network).**

Long-lived AI workspaces fail in one predictable way: **context rot**. Ad-hoc markdown piles up, `CLAUDE.md` swells to 40 KB, agents burn half their window rediscovering what happened last week, secrets slip into git, and every AI tool demands a different config file.

**aiDNA solves this with plain files and measurable invariants:**
- **Hard byte ceilings** keep cold-start reads crisp (`AGENTS.md` <= 12 KB, `STATE.md` <= 8 KB with verbatim graduation to `STATE_history.md`).
- **One Triad (`what/` · `how/` · `who/`)** separates durable knowledge, active operations, and human governance.
- **Multi-harness native:** Canonical `AGENTS.md` + 1-line `CLAUDE.md` & `GEMINI.md` (`@AGENTS.md`) + standard `.agents/skills/` work across **Claude Code, Antigravity, Codex, Cursor, Windsurf, and Gemini CLI** (Claude Code users can also copy/link `.agents/skills/` into `.claude/skills/` for slash-skill auto-discovery).
- **Zero-dependency CLI (`how/tools/aidna.py`):** Portable stdlib Python 3 (`init`, `check`, `home`, `graduate`, `obsidian-sync`, `pin`, `close`, `doctor`) — works identically on macOS, Linux, and Windows/WSL.
- **Instant Obsidian Viewer (`< 25 KB`, 0 community plugins):** Open the cloned folder in Obsidian Restricted Mode for a styled dark/light workspace, clickable architecture canvas, and live-updating Obsidian Base tables — with zero `graph.json` git churn.

---

## Architecture at a Glance

```mermaid
flowchart LR
    ROOT["Root Governance (Bounded Cold Start)\nAGENTS.md + CLAUDE.md (@AGENTS.md)\nSTATE.md -> single next_prompt:\nMANIFEST.md · HOME.md (generated)"]
    WHAT["what/\nIdentity · Context · Ontology\nADRs · Public Standard\ngraph_map.canvas · graph_index.base"]
    HOW["how/\nPortable aidna.py CLI · Pre-Push Hook\nTemplates · Missions\nSingle-Writer Sessions · Backlog"]
    WHO["who/\nHuman Rulings Log\nStaged Coordination Memos\nFederation Pointers (@ sha7)"]

    ROOT --> WHAT
    ROOT --> HOW
    ROOT --> WHO
    WHO -. "pointers, never copies" .-> NET(("Peer Graphs on the\naiDNA Network"))
```

---

## 60-Second Quickstart

### 1. Create your graph from this template
Click **"Use this template"** on GitHub (or clone directly):

```bash
git clone https://github.com/aiDNA-Network/aidna-base.git my-graph
cd my-graph
```

### 2. Initialize interactively (with your AI agent or CLI)

**Option A — Conversational setup with any AI agent (Recommended):**
Open the folder in **Claude Code**, **Antigravity**, **Codex**, **Cursor**, or **Gemini CLI** and paste:

> *"Initialize this aiDNA graph."*

Your agent automatically reads `AGENTS.md` -> `STATE.md` (`status: uninitialized`) -> `how/missions/LAUNCH_onboarding.md`, asks **4 crisp questions**, runs `aidna.py init`, verifies `aidna.py check` is GREEN, and prepares your first clean commit.

**Option B — Direct one-command CLI setup:**

```bash
python3 how/tools/aidna.py init \
  --name "MyResearch" \
  --summary "Open protein-folding literature and experiment graph." \
  --profile full \
  --mode bare \
  --license Apache-2.0
```

> **Adding aiDNA to an existing software repo?** Pass `--mode embedded` to place the graph cleanly inside `.agentic/` without disturbing your source code. See [QUICKSTART.md](QUICKSTART.md).

### 3. Enable the fail-closed secret-scan hook (optional, strongly recommended)

```bash
git config core.hooksPath how/tools/hooks
python3 how/tools/aidna.py doctor
```

---

## Visual Context Viewer (Obsidian)

Open this repository directly in [Obsidian](https://obsidian.md) (**Open folder as vault**):

- **Zero community plugins & zero `setup.sh`:** Runs 100% in **Restricted Mode** (`< 25 KB` total `.obsidian/` footprint) with zero supply-chain risk.
- **Instant orientation via Bookmarks:**
  1. **[HOME.md](HOME.md)** — Live generated status card & measured context budget.
  2. **[what/canvas/graph_map.canvas](what/canvas/graph_map.canvas)** — Clickable JSON Canvas diagram of the Triad and cold-start reading path.
  3. **[what/views/graph_index.base](what/views/graph_index.base)** — Live, zero-plugin Obsidian Base tables grouped by `type` and `status` (requires Obsidian `>= 1.9.10`).
- **Clean dark & light styling:** `.obsidian/snippets/aidna_observatory.css` tints `who/`, `what/`, and `how/` folders natively, supports 4 semantic callouts (`[!decision]`, `[!status]`, `[!gate]`, `[!context]`), and honors AA contrast in both dark and light mode.
- **Zero git churn:** `.obsidian/workspace*.json` and `.obsidian/graph.json` are gitignored. Graph colors live in tracked `.obsidian/graph-colorgroups.json` and sync locally via `python3 how/tools/aidna.py obsidian-sync`.

---

## Everyday Workflow & CLI Commands

| Command | What it does |
|---|---|
| `python3 how/tools/aidna.py init` | Initialize bare or embedded (`.agentic/`) graph from template |
| `python3 how/tools/aidna.py check` | Verify ceilings, frontmatter vocab, root shape, relative links, active lock, and secret hygiene |
| `python3 how/tools/aidna.py home` | Deterministically regenerate `HOME.md` with measured byte/token budgets |
| `python3 how/tools/aidna.py graduate --apply` | Verbatim-graduate older `STATE.md` bullets into `STATE_history.md` with loss-gate check |
| `python3 how/tools/aidna.py obsidian-sync` | Merge tracked triad colors into gitignored `.obsidian/graph.json` |
| `python3 how/tools/aidna.py pin <peer> <path>` | Print an immutable `<peer>/<path> @ <sha7>` federation pointer |
| `python3 how/tools/aidna.py close` | Run full sitting-close gate before committing |
| `python3 how/tools/aidna.py doctor` | Inspect Python, git, `gitleaks`, harness entrypoints, and Obsidian health |

Run the built-in cross-platform test suite anytime:

```bash
python3 -m unittest discover -s how/tools/tests -v
```

---

## Connecting Your Graph to the aiDNA Network

aiDNA graphs are **sovereign and local-first** (they work on personal machines, private self-hosted forges like Forgejo, or public GitHub) and compose into an interoperable **graph of graphs** without copying files:

- Cite peer graphs by immutable pointer: `<graph>/<path> @ <sha7>` (or public repository URL + tag/SHA).
- Stage cross-graph asks as structured memos in `who/coordination/`.
- Read [who/federation/README.md](who/federation/README.md) and the full [aiDNA Standard v3.3](what/docs/aidna_standard_v3.md) to learn how graphs federate for open science, collaborative engineering, and public good.

---

## Licensing & Contributing

- **Code, schemas, and CLI (`how/tools/`):** [Apache-2.0](LICENSE)
- **Specification & documentation (`what/docs/`, `README.md`, `QUICKSTART.md`):** CC-BY-4.0 (see [NOTICE](NOTICE))
- **Starter templates (`how/templates/`):** CC0-1.0 (use and adapt freely in your own graphs with zero attribution friction)

Contributions, field reports, and multi-harness feedback are warmly welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).
