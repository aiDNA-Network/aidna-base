---
type: governance
title: "how/ — Operations Index"
created: 2026-12-14
updated: 2026-12-14
status: active
---

# `how/` — Workflows, Tools & Sessions

| Path | What | Load |
|---|---|---|
| `how/missions/LAUNCH_onboarding.md` | Interactive 4-question first-run onboarding stub | active `next_prompt:` |
| `how/tools/aidna.py` | Zero-dependency portable CLI (`status`, `init`, `session`, `new`, `check`, `home`, `graduate`, `obsidian-sync`, `pin`, `close`, `doctor`) | at-task |
| `how/tools/hooks/pre-push` | Portable fail-closed `gitleaks` pre-push hook | git hook |
| `how/tools/tests/test_aidna.py` | RED-before-GREEN CLI & conformance unit tests (23 tests) | CI / at-task |
| `how/templates/` | Lean CC0-1.0 templates (ADR, mission, session, campaign, memo, ruling) | at-task |
| `how/sessions/active/` | Single-writer active session lock (max 1 file) | at-task |
| `how/sessions/history/` | Archived session logs (`YYYY-MM/`) | archive |
| `how/backlog/` | Future ideas and improvements | on-demand |
