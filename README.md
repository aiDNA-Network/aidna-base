# aiDNA Base — Own Your Context

[![aiDNA Standard v3.3.1](https://img.shields.io/badge/aiDNA%20Standard-v3.3.1-683b96?style=flat-square)](what/docs/aidna_standard_v3.md)
[![Licenses: Apache-2.0 / CC-BY-4.0 / CC0-1.0](https://img.shields.io/badge/License-Apache--2.0%20%7C%20CC--BY--4.0%20%7C%20CC0-0f5f8c?style=flat-square)](LICENSE)
[![Obsidian: 0-Plugin Restricted Mode](https://img.shields.io/badge/Obsidian-0%20Plugins%20%7C%20%3C25KB-14633a?style=flat-square)](#visual-viewer-obsidian-restricted-mode)

**A context graph is everything an agent needs — stored as plain git files you own, verify locally, and share only on your terms.**

`aiDNA-Network/aidna-base` is the canonical open-source starter template and reference implementation of the [aiDNA Public Standard v3.3.1](what/docs/aidna_standard_v3.md). Click **Use this template** to spin up a bounded-context, multi-harness, zero-plugin Obsidian knowledge and operations graph in under 3 minutes.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="what/assets/aidna-context-graph-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="what/assets/aidna-context-graph-light.svg">
    <img alt="aiDNA Context Graph Anatomy — Bounded Cold-Start Root and what/how/who Triad" src="what/assets/aidna-context-graph-light.svg" width="100%">
  </picture>
</p>

---

## Models Converge. Owned Context Compounds.

Long-lived AI workspaces fail in one predictable way: **context rot**. Ad-hoc prompt files swell past 40 KB, stale instructions contradict live code, every new sitting burns tokens rediscovering last week's decisions, and every coding harness demands its own proprietary config.

**aiDNA replaces ad-hoc drift with plain files and measurable invariants:**

- **Bounded cold-start ceilings:** Root governance stays crisp (`AGENTS.md <= 12 KB`, `STATE.md <= 8 KB`, `MANIFEST.md <= 6 KB`; this template starts at **~4.5 KB / ~1,130 tokens**). When `STATE.md` passes `6 KB`, `aidna.py graduate` moves completed entries verbatim into `STATE_history.md` behind a byte-exact loss gate.
- **One orthogonal Triad (`what/` · `how/` · `who/`):** Domain knowledge & visual views (`what/`), repeatable workflows & single-writer sessions (`how/`), and human rulings & peer pointers (`who/`).
- **Multi-harness native:** Canonical `AGENTS.md` + 1-line `@AGENTS.md` imports in `CLAUDE.md` and `GEMINI.md` + standard `.agents/skills/` work across **Claude Code, Antigravity, Codex, Cursor, Windsurf, and Gemini CLI**.
- **Zero-dependency portable CLI (`how/tools/aidna.py`):** Stdlib Python 3 (`status`, `init`, `session`, `new`, `check`, `home`, `graduate`, `obsidian-sync`, `pin`, `close`, `doctor`) — identical on macOS, Linux, and Windows/WSL.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="what/assets/aidna-cold-start-vs-rot-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="what/assets/aidna-cold-start-vs-rot-light.svg">
    <img alt="Context Rot vs Bounded Cold-Start Compounding" src="what/assets/aidna-cold-start-vs-rot-light.svg" width="100%">
  </picture>
</p>

---

## 60-Second Quickstart

### 1. Create a graph from this template

Click **Use this template** on GitHub, or clone directly:

```bash
git clone https://github.com/aiDNA-Network/aidna-base.git my-graph
cd my-graph
```

### 2. Initialize (with your AI agent or one CLI command)

**Option A — Conversational setup with any AI coding agent (Recommended):**
Open the folder in **Claude Code, Antigravity, Codex, Cursor, Windsurf, or Gemini CLI** and say:

> *"Initialize this aiDNA graph."*

Your agent reads `AGENTS.md` -> `STATE.md` (`status: uninitialized`) -> [how/missions/LAUNCH_onboarding.md](how/missions/LAUNCH_onboarding.md), asks **4 quick questions**, runs `aidna.py init`, verifies `aidna.py check` is GREEN, and prepares your first commit.

**Option B — Direct CLI setup (Bare Mode or Embedded `.agentic/`):**

```bash
# Standalone knowledge / operations graph (Bare Mode)
python3 how/tools/aidna.py init \
  --name "CoralAtlas" \
  --summary "Open reef genomics and thermal stress context graph." \
  --profile full \
  --mode bare

# Or embed inside an existing software repo (places Triad cleanly in .agentic/)
python3 how/tools/aidna.py init \
  --root /path/to/your-app \
  --name "MyApp" \
  --summary "Embedded architecture and session memory for MyApp." \
  --profile min \
  --mode embedded
```

### 3. Everyday sitting loop

```bash
python3 how/tools/aidna.py status --oneline
python3 how/tools/aidna.py session start schema_v2 --fence "what/context/,what/decisions/"
python3 how/tools/aidna.py new adr "Standardize Thermal Units"
python3 how/tools/aidna.py session finish --next none --summary "Landed ADR-002"
```

Enable the bundled fail-closed `gitleaks` secret-scan hook anytime:

```bash
git config core.hooksPath how/tools/hooks
python3 how/tools/aidna.py doctor
```

For full walkthroughs, see [QUICKSTART.md](QUICKSTART.md) and [what/docs/examples.md](what/docs/examples.md).

---

## The Standard at a Glance

Read the complete, self-contained specification in [what/docs/aidna_standard_v3.md](what/docs/aidna_standard_v3.md).

| Pillar | Rule | Enforced By |
|---|---|---|
| **Bounded Cold Start** | `AGENTS.md <= 12 KB`, `STATE.md <= 8 KB` (graduate `> 6 KB`), `MANIFEST.md <= 6 KB` | `aidna.py check` & `graduate` |
| **Three Load Tiers** | Always (`AGENTS`+`STATE`+`next_prompt`) · At-task (indexes/skills/CLI) · On-demand (`what/docs`, ADRs, history) | [what/docs/aidna_standard_v3.md](what/docs/aidna_standard_v3.md) |
| **Closed Vocabularies** | `type:` and `status:` constrained by [what/ontology.md](what/ontology.md); extensions declared in `MANIFEST.md` | `aidna.py check` |
| **Single-Writer Lock** | Max 1 active file in `how/sessions/active/`; explicit `write_fence:`; 5-part SITREP + AAR on close | `aidna.py session` & `close` |
| **Human Ratification** | *Agents draft. Named humans ratify.* Un-briefed choices surface as `<= 4` options + counter-case in [who/governance/rulings.md](who/governance/rulings.md) | 4-field Ratification block |
| **Credentials Are Wires** | Secrets & regulated PII (`RED` tier) never enter git; tracked files cite secret-store names only | `pre-push` `gitleaks` + `aidna.py check` |

### CLI Reference (`how/tools/aidna.py`)

| Command | Purpose |
|---|---|
| `status [--oneline \| --json]` | Compact dashboard: cold-start bytes/tokens, lock, counts, `HOME.md` freshness |
| `init` | Initialize a bare or embedded (`.agentic/`) graph from template (`full` or `min`) |
| `session start \| finish \| list` | Enforce single-writer lock, archive with `closed:` timestamp, update `STATE.md`/`CHANGELOG.md`/`HOME.md` |
| `new adr \| mission \| memo \| idea \| campaign \| ruling` | Scaffold auto-numbered ADRs, launch stubs, staged memos, ideas, campaigns, and ruling proposals |
| `check [--strict] [--json]` | Verify ceilings, vocab, root shape, relative links & embeds, Canvas edges, `.base` YAML, bookmarks, lock, and secrets |
| `home [--check]` | Deterministically render `HOME.md` with SHA-256 input fingerprint |
| `graduate [--apply]` | Verbatim-move older `STATE.md` bullets to `STATE_history.md` with byte-exact loss gate |
| `obsidian-sync [--check]` | Merge declarative `.obsidian/graph-colorgroups.json` into gitignored `.obsidian/graph.json` |
| `pin <peer> <path>` | Print immutable `<peer>/<path> @ <sha7>` or pinned URL pointer via `who/federation/peers.md` |
| `close [--refresh-home] [--strict]` | Full sitting-close conformance gate enforcing an empty active lock |
| `doctor` | Check Python, git, `gitleaks`, multi-harness shims, hooks, and Obsidian viewer health |

Run the 23 built-in cross-platform RED-before-GREEN tests anytime:

```bash
python3 -m unittest discover -s how/tools/tests -v
```

---

## Keep Your Data Private. Share Only What You Choose.

*The best graphs need many owners, not one lab.* aiDNA graphs stay **sovereign and local-first** — on your laptop, your team's private self-hosted Forgejo/GitLab, or public GitHub — and compose into an interoperable network without centralizing private data.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="what/assets/aidna-federation-airlock-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="what/assets/aidna-federation-airlock-light.svg">
    <img alt="aiDNA Sovereign Privacy Airlock and Three Access Modes" src="what/assets/aidna-federation-airlock-light.svg" width="100%">
  </picture>
</p>

| Access Mode | Mechanism | Honest Status |
|---|---|---|
| **Mode 1 — Open Pull (Commons)** | Public SPDX git repositories cited via `<peer>/<path> @ <sha7>` (`aidna.py pin`) — pointers, never copies | **Live today** |
| **Mode 2 — Licensed / Bilateral Pull** | Scoped read access governed by dual-signed grants between named owners; private repos stay private | **In build** |
| **Mode 3 — Mediated Work Request** | Task crosses the privacy airlock and runs locally inside the data owner's vault; only the verified answer leaves | **In build** |
| **Public Notary Layer** | Stamps cryptographic headers and provenance digests — *never* your private graph content | **In build** |

See [who/federation/README.md](who/federation/README.md) and [who/federation/peers.md](who/federation/peers.md) to link peer graphs today.

---

## Open-Stack Interoperability

aiDNA does not invent a walled garden — it sits cleanly on top of open standards you already use:

- **Git & Forge-Agnostic:** Plain UTF-8 Markdown, YAML, JSON, and code; works identically on local disks, self-hosted Forgejo, GitLab, and GitHub.
- **Agent Harnesses (`AGENTS.md` & `.agents/skills/`):** Open `AGENTS.md` root router + `@AGENTS.md` shims (`CLAUDE.md`, `GEMINI.md`) + portable Agent Skills (`SKILL.md`).
- **Protocol Friendly (`MCP` · `A2A` · `W3C Context Graphs`):** Structured frontmatter, deterministic pointers, and staged memos compose cleanly with MCP tool servers, agent-to-agent protocols, and semantic web / FAIR provenance pipelines.

---

## Visual Viewer (Obsidian Restricted Mode)

Open this repository directly in [Obsidian](https://obsidian.md) (**Open folder as vault**) with **Restricted Mode ON**:

- **Zero community plugins (`< 12 KB` tracked `.obsidian/`):** Safe out of the box for security-conscious individuals, labs, and enterprises.
- **Pinned orientation (`Bookmarks`):** Two tidy groups (`Start Here` and `Reference & Guides`) surface [HOME.md](HOME.md), [STATE.md](STATE.md), [what/canvas/graph_map.canvas](what/canvas/graph_map.canvas), [what/views/graph_index.base](what/views/graph_index.base), and the Standard.
- **8 live Obsidian Base views:** Filtered, sorted tables for All Notes, Missions & Campaigns, ADRs, Sessions, Coordination Memos, Knowledge & Docs, Backlog & Ideas, and Governance (Obsidian `>= 1.9.10`).
- **Portolan Observatory dual theme (`aidna_observatory.css`):** WCAG AA (`>= 4.5:1`) contrast in both dark and light modes, Triad folder rail tinting, and 4 semantic callouts (`[!decision]`, `[!status]`, `[!gate]`, `[!context]`).
- **Clean git status:** Volatile `workspace*.json` and `graph.json` are gitignored; new notes route to `what/context/` and pasted assets route to `what/assets/`.

Read the full tour in [what/docs/obsidian_guide.md](what/docs/obsidian_guide.md).

---

## Licensing & Contributing

- **Code, schemas, and CLI (`how/tools/`):** [Apache-2.0](LICENSE)
- **Specification, diagrams, and docs (`what/docs/`, `what/assets/`, `README.md`, `QUICKSTART.md`):** CC-BY-4.0 (see [NOTICE](NOTICE))
- **Starter templates (`how/templates/`):** CC0-1.0 (adapt freely in your own graphs with zero attribution friction)

Contributions, field reports, and multi-harness feedback are warmly welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

---

<sub>Built for open, collaborative, human-sovereign context graphs · <a href="https://aidna.network">aidna.network</a> · Standard v3.3.1</sub>
