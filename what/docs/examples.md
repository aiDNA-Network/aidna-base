---
type: context
title: "Worked Examples — CoralAtlas & ReefGenomics"
created: 2026-12-14
updated: 2026-12-14
status: active
---

# Worked Examples (`CoralAtlas` ↔ `ReefGenomics`)

> [!context] How to Read These Examples
> Four realistic, compact artifacts from a fictional public marine biology graph (**CoralAtlas**) interoperating with a sibling sequencing graph (**ReefGenomics**). Copy the patterns directly or scaffold fresh ones with `python3 how/tools/aidna.py new`.

---

## 1. Completed Session Record (with SITREP & AAR)

Created via `python3 how/tools/aidna.py session start schema_v2 --fence "what/context/,what/decisions/"` and archived via `session finish`:

```markdown
---
type: session
title: "Session 2026-12-14 — Reef Bleaching Schema v2"
created: 2026-12-14
updated: 2026-12-14
opened: "2026-12-14T09:15:00-08:00"
closed: "2026-12-14T10:02:11-08:00"
status: done
capability_tier: builder
write_fence: "what/context/bleaching_schema.md, what/decisions/adr_004_thermal_units.md"
---

# Session Record — `2026-12-14` (`schema_v2`)

## Objective & Write Fence

- **Mission / Prompt:** `how/missions/LAUNCH_schema_v2.md`
- **Allowed Write Fence:** `what/context/bleaching_schema.md, what/decisions/adr_004_thermal_units.md`

## What Changed

- Standardized degree heating week (DHW) units in `what/context/bleaching_schema.md`.
- Drafted `ADR-004` with Celsius-week normalization and 4-field ratification block.

## Verification (Measured)

- `python3 how/tools/aidna.py check --strict` -> `PASS (0 errors, 0 warnings)`
- `python3 -m unittest discover -s how/tools/tests` -> `20/20 OK`

> [!status] SITREP
> - **Done:** Schema normalized, ADR-004 drafted and ratified as `R-014`.
> - **In progress:** None.
> - **Next:** `how/missions/LAUNCH_ingest_noaa.md`
> - **Blockers:** None.
> - **Files touched:** `what/context/bleaching_schema.md`, `what/decisions/adr_004_thermal_units.md`, `STATE.md`, `CHANGELOG.md`

## After-Action Review (AAR)

- **One-line AAR:** Pinning `ReefGenomics/what/ontology.md @ 9c41f02` saved duplicating 40 taxonomic terms; adding a unit-check fixture caught two Fahrenheit rows immediately.
```

---

## 2. Ratified Architecture Decision Record (ADR)

Scaffolded via `python3 how/tools/aidna.py new adr "Standardize Thermal Stress Units"`:

```markdown
---
type: decision
title: "ADR-004: Standardize Thermal Stress Units on NOAA DHW (degC-weeks)"
created: 2026-12-14
updated: 2026-12-14
status: accepted
---

# ADR-004: Standardize Thermal Stress Units on NOAA DHW (degC-weeks)

> [!decision] Accepted Architecture
> Store all coral thermal stress measurements in SI degrees Celsius-weeks (`degC-weeks`) matching NOAA Coral Reef Watch v3.1.

## Context

Two partner stations reported cumulative heat stress in Fahrenheit-days while three reported Celsius-weeks, causing silent threshold mismatches in bleaching alerts.

## Decision

- Canonical storage unit is `degC-weeks` (float, 2 decimal places).
- Ingest scripts convert legacy Fahrenheit-day feeds at the boundary and log original source units in provenance metadata.

## Alternatives Considered

- **Store raw vendor units with per-row unit tags (strongest counter-case):** Avoids conversion rounding, but forces every downstream agent and query to carry unit-conversion logic. Revisit only if a non-linear stress metric is introduced.

## Consequences

- **Positive:** Single comparable metric across all 14 reef stations.
- **Tradeoffs / Risks:** Requires one boundary adapter for legacy station CSVs.
- **Rollback:** Revert adapter commit and re-ingest raw immutable station archive.

## Ratification

- **Ratifier:** Dr. Maya Lin (CoralAtlas Steward)
- **Gate:** Ruling `R-014` in `who/governance/rulings.md`
- **Date:** 2026-12-14
- **Scope:** `what/context/bleaching_schema.md`, `how/tools/ingest_stations.py`
```

---

## 3. Staged Cross-Graph Coordination Memo

Scaffolded via `python3 how/tools/aidna.py new memo "Align Species Ontology" --to ReefGenomics --urgency info --lapses 2027-01-15`:

```markdown
---
type: coordination
title: "Align Species Ontology (coralatlas -> reefgenomics)"
created: 2026-12-14
updated: 2026-12-14
status: proposed
from_graph: "coralatlas"
to_graph: "reefgenomics"
urgency: info
lapses: 2027-01-15
---

# Coordination Memo — Align Species Ontology

**Rollback:** Delete this staged memo; `reefgenomics` is untouched until delivered and accepted.

## Summary & Evidence

- **Pointer(s):** `ReefGenomics/what/ontology.md @ 9c41f02`
- **Verified facts:** CoralAtlas added 3 *Acropora* thermal-tolerance clades in `ADR-004`; ReefGenomics uses NCBI TaxIDs for all species rows.

## Requested Action or Decision (<= 4 Options)

1. **Recommended:** Add optional `ncbi_taxid:` property to CoralAtlas `species` extension and cite `ReefGenomics/what/ontology.md @ 9c41f02` directly — **Counter-case:** Adds one extra field to manual field notes.
2. **Alternative:** Maintain a standalone crosswalk table in `CoralAtlas/what/context/taxid_map.md` — **Counter-case:** Creates a second mapping surface that can drift.
```

---

## 4. Two-Graph Federation Pointer Snippet

Register the peer once in `who/federation/peers.md`:

```markdown
| Peer | Location / Git URL | Trust | Pinned Ref | Purpose |
|---|---|---|---|---|
| `reefgenomics` | `https://github.com/example-org/ReefGenomics` | open-commons | `v2.1.0` | Reference coral genome & TaxID ontology |
```

Then generate deterministic, non-copying citations anytime:

```bash
python3 how/tools/aidna.py pin reefgenomics what/ontology.md
# -> https://github.com/example-org/ReefGenomics/blob/v2.1.0/what/ontology.md

python3 how/tools/aidna.py pin ../ReefGenomics what/ontology.md
# -> ReefGenomics/what/ontology.md @ 9c41f02
```
