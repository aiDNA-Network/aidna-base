---
name: aidna-graduate
description: Verbatim-graduate older completed entries from STATE.md into append-only STATE_history.md using the automated loss-gate when STATE.md crosses the 6,144 B trigger.
---

# Skill: `aidna-graduate`

Use whenever `STATE.md` exceeds `6,144 B` (approaching its `8,192 B` hard ceiling).

## Steps

1. Preview what will move without modifying files:
   ```bash
   python3 how/tools/aidna.py graduate
   ```
2. Apply the verbatim graduation (enforces loss-gate verification before trimming `STATE.md`):
   ```bash
   python3 how/tools/aidna.py graduate --apply
   ```
3. Regenerate `HOME.md` and verify conformance:
   ```bash
   python3 how/tools/aidna.py home
   python3 how/tools/aidna.py check
   ```
