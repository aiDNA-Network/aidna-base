---
type: context
title: "Federation & Connecting to the aiDNA Network"
created: 2026-12-14
updated: 2026-12-14
status: active
---

# Federation & Connecting to the aiDNA Network

An **aiDNA graph** is sovereign and local-first — it lives on your laptop, a private self-hosted forge (such as Forgejo), or public GitHub — and connects cleanly to sibling graphs to form an interoperable **network of context graphs**.

## 1. Register Peers & Pin by Immutable Pointer

1. Add each peer graph to [peers.md](peers.md) (mapping its short name to its Git URL or sibling folder).
2. Generate an immutable pointer using the bundled CLI instead of copying files:
   ```bash
   python3 how/tools/aidna.py pin ../peer-graph what/ontology.md
   # -> peer-graph/what/ontology.md @ a1b2c3d
   ```
3. For public GitHub/forge references, cite an immutable tag or commit permalink:
   ```text
   https://github.com/aiDNA-Network/aidna-base/blob/v3.3.1/what/docs/aidna_standard_v3.md
   ```

## 2. Worked Two-Graph Coordination Flow

When work in **Graph A** affects **Graph B** (e.g., proposing a shared ontology term or reporting a verified finding):

1. **Stage:** Graph A's agent creates `who/coordination/coord_YYYY_MM_DD_graphA_to_graphB_<topic>.md` from [how/templates/template_coordination_memo.md](../../how/templates/template_coordination_memo.md) with `status: proposed`, citing verified pointers from step 1.
2. **Fence:** Graph A **never** edits Graph B directly from an unrelated sitting.
3. **Deliver:** The human operator (or an authorized PR/issue workflow) delivers the memo to Graph B's inbox / pull request.
4. **Accept & Close:** Graph B records its decision in `who/governance/rulings.md` and marks the memo `status: accepted` (or `rejected` with counter-case); Graph A updates its staged copy to `status: done`.

## 3. Publishing Context for Public Good

To make your graph immediately reusable across the [aiDNA Network](https://aidna.network):
- Declare an open license in `MANIFEST.md` (`Apache-2.0` for code/schemas, `CC-BY-4.0` for docs/ontologies).
- Keep `MANIFEST.md ## Entry points` and `what/ontology.md` current so external agents orient in seconds.
- Run `python3 how/tools/aidna.py close` and `gitleaks` before pushing any public update.
