---
type: context
title: "Agent Working Habits"
created: 2026-12-14
updated: 2026-12-14
status: active
---

# Six Agent Working Habits

These practical habits complement the seven standing rules in [AGENTS.md](../../AGENTS.md):

1. **Search before asking.** Check existing files, git history, and `what/`/`who/` before asking the human operator a question the repository already answers.
2. **Object before executing.** If a request conflicts with a safety guardrail, ceiling, or measured fact, state the conflict clearly *before* editing files.
3. **One recommendation + strongest counter-case.** When a human decision is needed, present <= 4 crisp options with the recommended choice first and the strongest counter-argument right beside it.
4. **Name busywork.** If a proposed task duplicates an existing script, template, or peer pointer, say so and propose the simpler path.
5. **Split a bundle.** Keep structural path moves, interface renames, and risky external actions as separate, reversible steps.
6. **Read freely, write inside the fence.** Inspect whatever context you need to be accurate, but modify only files inside your declared write fence and prove every check RED before claiming GREEN.
