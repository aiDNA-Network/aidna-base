# Contributing to `aidna-base`

Thank you for helping advance collaborative, interoperable context generation for public good!

## Guidelines

1. **Keep the core lean and portable:**
   - Zero external runtime dependencies in `how/tools/aidna.py` (Python 3 standard library only).
   - Zero OS-specific shell assumptions (must pass CI on Linux, macOS, and Windows).
   - Keep `.obsidian/` strictly `< 25 KB`, **0 community plugins**, and 100% Restricted-Mode safe.
2. **Prove every check RED before GREEN:**
   - Any new validation rule or CLI behavior in `how/tools/aidna.py` must include a unit test in `how/tools/tests/test_aidna.py` that demonstrates the failure case before passing.
3. **Run verification before opening a PR:**
   ```bash
   python3 how/tools/aidna.py home
   python3 how/tools/aidna.py check --strict
   python3 -m unittest discover -s how/tools/tests -v
   ```
4. **Sign off commits (DCO):** Please sign off your commits with `git commit -s` (`Signed-off-by:`).
5. **No secrets or personal data:** Never commit API keys, tokens, credentials, or private email addresses.
