---
name: aidna-session
description: Open an aiDNA work sitting cleanly — follow the bounded cold-start reading order, enforce the single-writer active session lock, and declare the write fence before editing files.
---

# Skill: `aidna-session`

Use at the start of any work session inside an aiDNA graph.

## Steps

1. Read `AGENTS.md` and `STATE.md`.
2. Verify `how/sessions/active/` holds zero other active session files (single-writer lock). If another file is present, stop and ask the operator how to resolve it.
3. Open ONLY the launch stub named by `STATE.md` `next_prompt:` (or the user's explicit task).
4. If `STATE.md` exceeds `6,144 B`, run `python3 how/tools/aidna.py graduate` before adding new work.
5. Create `how/sessions/active/session_YYYY_MM_DD_<label>.md` from `how/templates/template_session.md` declaring the exact `write_fence:` before making the first file edit.
