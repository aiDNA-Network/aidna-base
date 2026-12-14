---
type: context
title: "The aiDNA Standard v3.3 (Public Specification)"
created: 2026-12-14
updated: 2026-12-14
status: active
version: "3.3.0"
---

# The aiDNA Standard (v3.3.0)

> **A lightweight, open, file-first architecture for structured context graphs shared cleanly between humans, AI agents, and interoperable networks.**

---

## 1. Constitution & Core Principles

Every conformant aiDNA graph rests on nine verifiable engineering principles:

1. **Identity & Portability:** A graph is a plain-text git repository (Markdown, YAML, JSON, code) with zero vendor lock-in. It works identically across macOS, Linux, Windows/WSL, and any AI coding harness.
2. **Bounded Governance Ceilings:** Cold-start context never grows without bound. Root governance files obey hard byte ceilings measured by OS-agnostic file size (`AGENTS.md` <= 12,288 B, target 8,192 B; `STATE.md` <= 8,192 B, graduating verbatim above 6,144 B; `MANIFEST.md` <= 6,144 B).
3. **Current Truth Only:** Live governance and context files describe what is true *now*. History belongs in git, `CHANGELOG.md`, append-only `STATE_history.md`, and Architecture Decision Records (`superseded_by:`).
4. **Clean Instance Root:** The root holds only the governance files, the Triad (`what/`, `how/`, `who/`), and declared repository/tool conventions (`.gitignore`, `.github/`, `.agents/`, `.obsidian/`, `.obsidianignore`, `README.md`, `LICENSE`). Ignored runtime scratch lives in `state/`.
5. **Two Acts, Never One:** Separate structural path moves from external interface/wire renames (package names, service labels, ports, remotes, URLs), each with its own rollback.
6. **Closed Vocabularies & Explicit Extensions:** Frontmatter `type` and `status` use closed sets defined in [what/ontology.md](../ontology.md). Any domain extension is registered in `MANIFEST.md ## Extensions` before use.
7. **Measured, Never Guessed:** Claims about size, links, conformance, or passing tests come from deterministic instruments (`python3 how/tools/aidna.py check`), demonstrated to fail on a RED fixture before their first GREEN pass.
8. **Human Authority & Bounded Autonomy:** Agents draft, build, verify, and stage work. Consequential un-briefed decisions are surfaced as <= 4 options (recommended first, strongest counter-case beside it) for human ruling in `who/governance/rulings.md`. External pushes, payments, account sign-ups, and outbound messages require explicit human authorization.
9. **Credentials Are Wires:** Secrets, API keys, passwords, tokens, and private PII never enter tracked git files. Tracked files name a secret-store reference only; a fail-closed `gitleaks` `pre-push` hook enforces this boundary.

---

## 2. The Triad Architecture (`what/` · `how/` · `who/`)

Every aiDNA graph organizes knowledge into three orthogonal legs:

- **`what/` — Knowledge, Architecture & Visual Maps:** Identity, domain context, specs, architecture decisions (`decisions/adr_*.md`), ontology, visual topology canvases (`canvas/`), and live structured views (`views/*.base`).
- **`how/` — Operations, Workflows & Tools:** Launch stubs (`missions/`), campaigns (`campaigns/`), single-writer session logs (`sessions/{active,history}/`), lean templates (`templates/`), backlog ideas (`backlog/`), and portable verification tools (`tools/`).
- **`who/` — Governance, People & Federation:** Operator rulings (`governance/rulings.md`), coordination memos (`coordination/`), and federation pointers (`federation/`) describing how this graph links to peer graphs across the aiDNA Network.

### Deployment Modes
- **Bare Mode (default):** The repository root *is* the aiDNA graph (ideal for research hubs, operations vaults, personal knowledge systems, or multi-repo workspace coordinators).
- **Embedded Mode (`.agentic/`):** The aiDNA Triad lives inside `<project>/.agentic/` inside an existing software repository, keeping application code at the project root while preserving full aiDNA governance (`aidna.py check` auto-detects `.agentic/`).

---

## 3. Root Governance Files & Multi-Harness Routing

| File | Purpose | Hard Ceiling |
|---|---|---|
| `AGENTS.md` | Canonical harness-neutral root router (auto-loaded by Antigravity, Codex, Cursor, Windsurf, Copilot, Gemini CLI) | `<= 12,288 B` (target `<= 8,192 B`) |
| `CLAUDE.md` | 1-line import pointer (`@AGENTS.md`) so Claude Code loads the exact same single source of truth with zero drift | `<= 12,288 B` (1 line recommended) |
| `STATE.md` | Live working state + single `next_prompt:` handoff pointer | `<= 8,192 B` (graduate `> 6,144 B`) |
| `STATE_history.md` | Append-only verbatim graduation archive | unbounded |
| `MANIFEST.md` | Graph identity, conformance profile, entry points, root exceptions, extensions | `<= 6,144 B` |
| `CHANGELOG.md` | One concise line per milestone or structural change | unbounded |
| `HOME.md` | Deterministic generated live dashboard (`aidna.py home`, never hand-edited) | `<= 12,288 B` |
| `README.md` | Curated human-facing repository front door (decoupled from `HOME.md`) | human-curated |

Per-directory `AGENTS.md` files (`what/AGENTS.md`, `how/AGENTS.md`, `who/AGENTS.md`) provide compact on-demand indexes so agents never scan entire directory trees at cold start.

Cross-harness reusable skills follow the open **Agent Skills** layout (`.agents/skills/<skill-name>/SKILL.md`, each `<= 8,192 B`).

---

## 4. Frontmatter & Closed Vocabularies

Tracked governance and triad Markdown files begin with YAML frontmatter containing at minimum `type:` and `status:`:

- **`type`:** `governance`, `state`, `state_history`, `manifest`, `session`, `campaign`, `mission`, `decision`, `context`, `coordination`, `idea`, `census`, `brief`, `skill` (+ registered `MANIFEST.md ## Extensions`).
- **`status`:** `uninitialized`, `proposed`, `planned`, `open`, `active`, `done`, `accepted`, `rejected`, `deferred`, `superseded`.

---

## 5. Session Model & Collision Prevention

1. **Cold Start:** Read `AGENTS.md` + `STATE.md`, then open ONLY the single file named by `STATE.md` `next_prompt:`.
2. **Single-Writer Lock:** At most one active session file may exist in `how/sessions/active/`. A second file stops the sitting until resolved.
3. **Write Fence:** Declare which paths the sitting may edit before the first write.
4. **Verbatim Graduation:** When `STATE.md` crosses `6,144 B`, run `python3 how/tools/aidna.py graduate --apply` to move completed entries verbatim into `STATE_history.md` with an automated loss-gate check.
5. **Clean Close:** Archive the session record to `how/sessions/history/<YYYY-MM>/`, update `STATE.md` (`## Now` + `next_prompt:`), append one line to `CHANGELOG.md`, run `python3 how/tools/aidna.py home` and `python3 how/tools/aidna.py check` (must exit `0`), and make one path-scoped local commit.

### Capability Tiers (Harness-Neutral)
Missions declare a vendor-neutral `capability_tier:` rather than hardcoding model brand names:
- **`architect`**: Complex design, multi-file strategy, blind security/architecture review.
- **`builder`**: Standard implementation, verification, refactoring, documentation.
- **`fast`**: Lightweight triage, indexing, formatting, bounded lookups.

---

## 6. Federation & Connecting to the aiDNA Network

Graphs interoperate without copying or duplicating one another:
- **Pin by Pointer:** Cite another graph's artifact as `<graph>/<path> @ <sha7>` (or public repository URL + commit SHA / release tag) with a one-line meaning — never paste its body into your graph.
- **Staged Coordination Memos:** Cross-graph requests are written into your own `who/coordination/` with `status: proposed` and delivered deliberately by the operator or an authorized transport.
- **FAIR & Open-Core Interoperability:** Public graphs declare an explicit OSI/Creative Commons license (`Apache-2.0` + `CC-BY-4.0` recommended) and structured frontmatter so both human collaborators and federated agents can index, verify, and build on top of shared context for the public good.

---

## 7. Integrated Viewer Layer (Obsidian)

Conformant graphs MAY ship a lightweight, zero-community-plugin `.obsidian/` configuration (`< 25 KB`, Restricted-Mode safe) alongside `.obsidianignore`, a JSON Canvas topology map (`what/canvas/graph_map.canvas`), and core Obsidian Bases views (`what/views/*.base`). Volatile per-device files (`.obsidian/workspace*.json` and `.obsidian/graph.json`) MUST remain gitignored; graph colors are stored declaratively in tracked `.obsidian/graph-colorgroups.json` and synced locally via `python3 how/tools/aidna.py obsidian-sync`.
