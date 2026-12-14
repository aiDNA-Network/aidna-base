---
name: aidna-close
description: Close an aiDNA work sitting cleanly — archive the active session record, update STATE.md and CHANGELOG.md, regenerate HOME.md, pass aidna.py close, and make one scoped local commit.
---

# Skill: `aidna-close`

Use when wrapping up any session that changed files in an aiDNA graph.

## Steps

1. Finalize the session record in `how/sessions/active/` (verified changes, measured checks, and anything deliberately not done) and move it to `how/sessions/history/<YYYY-MM>/` with `status: done`.
2. Update `STATE.md` `## Now` with current truth only and update `next_prompt:` to the next unrun launch stub (or `none`).
3. Append one concise line to `CHANGELOG.md`.
4. If `STATE.md` exceeds `6,144 B`, run `python3 how/tools/aidna.py graduate --apply`.
5. Regenerate `HOME.md` and run the conformance gate:
   ```bash
   python3 how/tools/aidna.py home
   python3 how/tools/aidna.py close
   ```
6. Make one path-scoped local commit (`git commit -s` if contributing upstream). Never push externally without explicit operator approval.
