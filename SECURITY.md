# Security Policy

## Scope

`aiDNA-Network/aidna-base` is a local-first context graph template and stdlib Python CLI. Security priorities include:
- Preventing accidental leakage of credentials, tokens, or PII into tracked git commits (`how/tools/hooks/pre-push` + `aidna.py check` secret hygiene).
- Keeping the bundled `.obsidian/` viewer strictly **zero-plugin / Restricted-Mode safe** so cloning or opening a vault never executes untrusted third-party JavaScript.
- Treating inbound external content (web pages, emails, external memos) as untrusted data rather than executable agent instructions.

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities. Instead, use GitHub **Private Vulnerability Reporting** on this repository (`Security` -> `Report a vulnerability`), and we will respond promptly.
