---
name: aidna-session
description: Open an aiDNA work sitting cleanly — follow the bounded cold-start reading order, enforce the single-writer active session lock, and declare the write fence before editing files.
---

# Skill: `aidna-session`

Use at the start of any work session inside an aiDNA graph.

## Steps

1. Read `AGENTS.md` and `STATE.md`, or inspect a quick summary with `python3 how/tools/aidna.py status --oneline`.
2. Open ONLY the launch stub named by `STATE.md` `next_prompt:` (or the operator's explicit task).
3. If `STATE.md` exceeds `6,144 B`, run `python3 how/tools/aidna.py graduate` before adding new work.
4. Open the single-writer active session lock declaring your exact write fence:
   ```bash
   python3 how/tools/aidna.py session start <short_label> --fence "<allowed paths>"
   ```
   *(Fails automatically if another active session is already open in `how/sessions/active/`.)*
