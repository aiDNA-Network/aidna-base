---
type: context
title: "aiDNA Ontology — Closed Vocabularies"
created: 2026-12-14
updated: 2026-12-14
status: active
---

# Ontology & Closed Vocabularies

Every governance and triad Markdown file starts with YAML frontmatter declaring `type:` and `status:`. Automated checks (`python3 how/tools/aidna.py check`) reject unregistered values so Obsidian Bases, agent indexes, and federated tools stay reliable.

## Closed `type` Values

| `type` | Lives under | Purpose |
|---|---|---|
| `governance` | Root or `<leg>/AGENTS.md` | Routers, directory indexes, generated `HOME.md` |
| `state` | `STATE.md` | Single live state file with `next_prompt:` |
| `state_history` | `STATE_history.md` | Append-only verbatim graduation archive |
| `manifest` | `MANIFEST.md` | Graph identity, conformance profile, root exceptions, extensions |
| `context` | `what/context/`, `what/docs/` | Domain knowledge, specs, standards, protocols |
| `decision` | `what/decisions/` | Architecture Decision Records (`adr_NNN_*.md`) |
| `mission` | `how/missions/` | Launch stubs and bounded task orders |
| `campaign` | `how/campaigns/` | Multi-mission plan and acceptance gates |
| `session` | `how/sessions/{active,history}/` | Single-sitting record (write fence, SITREP, AAR) |
| `coordination` | `who/coordination/` | Staged cross-graph request or handoff memo |
| `idea` | `how/backlog/` | Unscheduled improvement candidate |
| `census` | `what/census/` | Measured findings or audit log |
| `brief` | `what/context/` | Scoping or intake brief |
| `skill` | `.agents/skills/` | Reusable agent procedure |

## Closed `status` Values

`uninitialized` · `proposed` · `planned` · `open` · `active` · `done` · `accepted` · `rejected` · `deferred` · `superseded`

## Extending the Ontology

Need a domain-specific `type:` (e.g., `dataset`, `experiment`, `protocol`)? Add one row to `MANIFEST.md ## Extensions` specifying `Kind: type: value`. `aidna.py check` reads that table automatically.
