# Contributing

Keep the skill portable, concise, and compatible with the open Agent Skills folder structure.

1. Preserve the operation boundaries in `skills/unity-git/SKILL.md`.
2. Put only agent-operational instructions and resources inside `skills/unity-git/`; keep release documentation and tests at repository level.
3. Treat any new Git feature as a possible code-execution or authority-expansion surface.
4. Run the official skill validator, `python3 tests/test-hook-guard.py`, and `./tests/test-security-contract.sh`.
5. Forward-test changes only in disposable repositories with local disposable remotes. Never use real credentials, project remotes, or provider APIs.
6. Keep commits narrowly scoped and state validation gaps honestly.

Security-sensitive changes should include a concrete threat scenario and a regression test or an explanation of why deterministic testing is impractical.
