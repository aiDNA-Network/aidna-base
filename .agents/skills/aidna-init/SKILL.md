---
name: aidna-init
description: Initialize a fresh aiDNA Base Template repository into a customized bare or embedded (.agentic/) context graph using a 4-question interview and the portable aidna.py CLI.
---

# Skill: `aidna-init`

Use when `STATE.md` has `status: uninitialized` or when the user asks to set up or initialize a new aiDNA graph.

## Steps

1. Read `AGENTS.md`, `STATE.md`, and `how/missions/LAUNCH_onboarding.md`.
2. Ask the operator the 4 onboarding questions in one concise message (Name & Purpose/Guardrails, Bare vs Embedded `.agentic/`, Full vs Min profile, Optional Persona & License).
3. Run the deterministic initializer:
   ```bash
   python3 how/tools/aidna.py init \
     --name "<Name>" \
     --summary "<Summary>" \
     --mode "<bare|embedded>" \
     --profile "<full|min>" \
     --persona "<Persona>" \
     --license "<License>" \
     --non-interactive
   ```
4. Run `python3 how/tools/aidna.py doctor` and confirm `aidna check [PASS]`.
5. Offer to enable `git config core.hooksPath how/tools/hooks` and create the initial clean commit.
