---
name: aidna-audit
description: Audit an aiDNA graph for byte ceilings, root shape, closed frontmatter vocabularies, broken links, active session lock, secret hygiene, and Obsidian viewer health.
---

# Skill: `aidna-audit`

Use to verify conformance before closing a session, cutting a release, or reviewing a pull request.

## Steps

1. Run the built-in diagnostic and strict conformance suite:
   ```bash
   python3 how/tools/aidna.py doctor
   python3 how/tools/aidna.py home --check
   python3 how/tools/aidna.py check --strict
   python3 -m unittest discover -s how/tools/tests -v
   ```
2. If `gitleaks` is installed, run a read-only secret check: `gitleaks git --no-banner --redact`.
3. Report exact measured counts and exit codes; never claim GREEN without observing exit code `0`.
