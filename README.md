# Unity Agent Skills

Portable Agent Skills for safe Unity-aware development workflows.

## Why use this instead of a basic Git skill?

Basic Git skills usually cover the happy path: stage files, commit, push, and open a pull request. `unity-git` is designed for real repositories where the worktree may already be dirty, repository content may be untrusted, and one broad command can affect unrelated work.

It gives agents practical guardrails that ordinary Git prompting often misses:

- **Precise authorization:** commit, push, publication, review, and review fixes remain separate operations.
- **Scoped changes:** selected files and hunks are handled without sweeping unrelated user work into a commit.
- **Safer Git execution:** hooks, filters, external diff tools, remote helpers, prompt injection, unsafe arguments, and symlink escapes are checked before they can cause unintended effects.
- **Single-ref pushes:** every push names the exact local and remote branch instead of relying on broad or ambiguous defaults.
- **Unity-aware review:** assets and `.meta` files, GUIDs, serialized YAML, packages, Editor-version changes, Git LFS, and runtime validation gaps receive dedicated handling.
- **Provider consistency:** GitHub, GitLab, Gitea, and Forgejo-compatible workflows resolve the exact host, repository, source, and target.
- **Truthful validation:** static inspection, compilation, tests, Unity Editor execution, and manual verification are reported separately.
- **Defense in depth:** narrow read-only bootstrap pre-approvals and optional harness guardrails reduce accidental broad Git execution without pretending metadata is a sandbox.

The result is intentionally more conservative than a command cheat sheet: it helps an agent decide not only how to run Git, but what it is authorized to change, what it must distrust, and what was actually verified.

## Example prompts

- “Commit only these Unity UI files.”
- “Review PR #42 without changing anything.”
- “Push the current branch only.”
- “Fix finding #2 but do not commit.”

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

## Optional harness guardrails

The skill deliberately does not use broad `Bash(git:*)` permission. Its experimental `allowed-tools` metadata pre-approves only exact read-only bootstrap commands.

Optional configurations for Claude Code, Codex, and Kilo Code live in [`integrations/`](integrations/README.md). Claude Code and Codex can use the shared `PreToolUse` guard; Kilo Code uses ordered permission rules because tool-interception hooks would require a plugin, which this repository does not create.

## Structure

```text
skills/unity-git/
├── SKILL.md
├── agents/openai.yaml
├── references/
│   ├── branches-push-prs.md
│   ├── checks.md
│   ├── commits.md
│   ├── security.md
│   └── unity-review.md
└── scripts/
    └── git_command_guard.py
```

Repository documentation, tests, licensing, and optional harness configuration intentionally live outside the portable skill folder.

## License

Released under the [MIT License](LICENSE).
