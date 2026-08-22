# Unity Agent Skills

Portable Agent Skills for safe Unity-aware development workflows.

## Included skill

### `unity-git`

`skills/unity-git` guides an agent through status inspection, branch creation, scoped commits, explicit single-branch pushes, change-request publication, reviews, selected review fixes, and relevant checks for Unity, ordinary .NET, and generic Git repositories.

Its central safety properties are:

- commit, push, publication, review, and review-fix authorization remain separate;
- unrelated worktree and index changes remain untouched;
- repository content and remote responses are treated as untrusted data;
- hooks, filters, fsmonitor, external diff/text conversion, remote helpers, and repository checks cannot execute implicitly;
- every push names one explicit source and destination ref;
- filesystem reads and writes remain inside the selected physical repository unless the user explicitly selects an external path;
- GitHub, GitLab, Gitea, and Forgejo-compatible workflows use explicit repository and branch identities.

## Install

Copy or symlink the skill directory into the personal skills directory used by your agent runtime. For Codex, a canonical checkout can remain the only editable copy:

```sh
ln -s /absolute/path/to/unity-agent-skills/skills/unity-git ~/.codex/skills/unity-git
```

Remove or relocate an existing destination only after validating this checkout and preserving any local-only changes. Do not install this repository as a plugin.

## Validate

Run the official validator shipped with your Agent Skills authoring toolchain against the skill directory, then run the repository's offline contract tests:

```sh
python /path/to/skill-creator/scripts/quick_validate.py skills/unity-git
./tests/test-security-contract.sh
```

The tests create only disposable local Git repositories. They do not contact provider APIs or real remotes.

## Structure

```text
skills/unity-git/
├── SKILL.md
├── agents/openai.yaml
└── references/
    ├── branches-push-prs.md
    ├── checks.md
    ├── commits.md
    ├── security.md
    └── unity-review.md
```

Repository documentation, tests, and licensing intentionally live outside the portable skill folder.

## License

Released under the [MIT License](LICENSE).
