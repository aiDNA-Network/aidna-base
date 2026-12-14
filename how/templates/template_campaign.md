---
type: campaign
title: "Campaign Title"
created: YYYY-MM-DD
updated: YYYY-MM-DD
status: proposed
owner: "<operator>"
---

# Campaign — Campaign Title

## Intent & Exit Criteria

What multi-session outcome this campaign delivers, and the objective check that closes it.

## Guardrails (Never Under This Campaign)

- No secret leakage, no destructive git, no unapproved external pushes or spend.

## Missions

| ID | Mission | Depends On | Gate (RED -> GREEN) | Tier | Status |
|---|---|---|---|---|---|
| M1 | `<scope>` | - | `<verifiable check>` | builder | planned |

## Rollback

How to revert cleanly if a gate fails.
