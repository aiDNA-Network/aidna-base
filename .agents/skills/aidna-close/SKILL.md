---
name: aidna-close
description: Close an aiDNA work sitting cleanly — archive the active session record with SITREP & AAR, update STATE.md and CHANGELOG.md, regenerate HOME.md, pass aidna.py close, and make one scoped local commit.
---

# Skill: `aidna-close`

Use when wrapping up any session that changed files in an aiDNA graph.

## Steps

1. Complete the `## What Changed`, `> [!status] SITREP`, and `## After-Action Review (AAR)` sections in your active session file under `how/sessions/active/`.
2. Update `STATE.md` `## Now` with current truth only (newest bullet at the top). If `STATE.md` exceeds `6,144 B`, run `python3 how/tools/aidna.py graduate --apply`.
3. Archive the session, update `next_prompt:` and `CHANGELOG.md`, regenerate `HOME.md`, and run the conformance gate in one command:
   ```bash
   python3 how/tools/aidna.py session finish \
     --next "<how/missions/LAUNCH_next.md or none>" \
     --summary "<one-line changelog summary>"
   ```
4. Make one path-scoped local commit (`git commit -s` if contributing upstream). Never push externally without explicit operator approval.
