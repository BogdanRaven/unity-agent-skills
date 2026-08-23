# Unity Agent Skills

[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-5b5bd6)](https://agentskills.io)
[![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f)](LICENSE)

Safe, Unity-aware Git workflows for coding agents working in real repositories.

`unity-git` helps an agent inspect, commit, push, publish, and review changes without treating a dirty worktree, repository configuration, or a vague request as permission to do more. It follows the open Agent Skills structure and works as a standalone skill—no plugin required.

## Why this skill exists

A basic Git skill can be enough for a clean demo repository. Production Unity repositories are harder:

- unrelated local work may already be present;
- assets and `.meta` files must remain paired;
- hooks, filters, text conversion, and remote helpers can execute code;
- `commit`, `push`, and `publish` are different decisions;
- a successful static diff is not Unity compilation or runtime proof.

`unity-git` turns those risks into an explicit workflow the agent must follow.

```text
user intent
    → resolve the exact repository and operation
    → inspect trust and code-execution surfaces
    → isolate the approved files or findings
    → validate at the right evidence level
    → perform only the authorized operation
    → report exactly what changed and what remains
```

## More than a basic Git skill

| Basic Git automation commonly | `unity-git` |
| --- | --- |
| Translates a request directly into Git commands | Establishes the repository, scope, trust boundaries, and authorization first |
| Uses broad staging such as `git add .` | Stages only named files or intentionally selected hunks and rechecks the index |
| Treats commit, push, and PR creation as one workflow | Keeps commit, push, and publish as separate authorization boundaries |
| Assumes hooks, filters, and diff drivers are ordinary plumbing | Inspects hooks, clean/process filters, fsmonitor, external diff/textconv, helpers, and relevant attributes before they can execute |
| Uses an implicit `git push` | Pushes one explicit `refs/heads/<source>:refs/heads/<destination>` ref and disables followed tags |
| Reviews Unity files as generic text | Checks asset/`.meta` pairing, GUIDs, serialized YAML, package and Editor-version changes, generated paths, and Git LFS intent |
| Guesses provider, repository, or base branch from context | Resolves the exact GitHub, GitLab, Gitea, or Forgejo-compatible repository, source, and target |
| Reports “tests passed” as one undifferentiated result | Separates static checks, formatting, builds, automated tests, Unity Editor/runtime work, and manual validation |

This does not make every Git task slower. It makes the risky decisions visible and keeps unrelated work outside the operation.

## What it can do

| Request | Result |
| --- | --- |
| `status` / `st` | Read-only repository, branch, upstream, worktree, and Unity hygiene inspection |
| `branch` / `b` | Create a validated branch without stashing or discarding existing work |
| `commit` / `c` | Build a local atomic commit from the approved scope only |
| `push` / `p` | Push the current branch with one explicit full refspec; never create a PR |
| `publish` / `pr` | Create a ready PR or MR only after the intended commits are already pushed |
| `draft-pr` / `dpr` | Create a draft PR or MR when the resolved provider supports it |
| `review` / `rv` | Review a local branch, PR, or MR without changing files or hosted state |
| `fix-review` / `fix` | Fix only selected findings without committing, pushing, or replying |
| `checks` / `ck` | Discover and run relevant authorized checks without publishing anything |

The skill supports Unity projects, ordinary .NET repositories, and generic Git repositories. Hosted workflows use an already-installed, already-authenticated compatible client; the skill does not install clients, start login flows, or ask for credentials.

## Examples

### Commit only selected Unity UI files

```text
$unity-git Commit only Assets/UI/ShopPanel.prefab and
Assets/UI/ShopPanel.prefab.meta. Leave everything else untouched.
```

The agent checks the existing index, the exact prefab diff, `.meta` pairing and GUID safety, applicable filters, and active hooks. It stages only those paths, validates the staged result, and creates a local commit. It does not push.

### Review PR #42 without changing anything

```text
$unity-git Review PR #42 without changing anything.
```

The agent resolves the exact provider, repository, source, and base; inspects the change with executable diff features disabled; and returns prioritized findings. It does not edit files, submit a hosted review, merge, commit, or push.

### Push the current branch only

```text
$unity-git Push the current branch only.
```

The agent checks the branch, upstream, remote transport, configured push rules, and pre-push hook. It then pushes one named source branch to one named destination branch with a full refspec. It does not push tags or create a PR.

### Fix one review finding, but stop before commit

```text
$unity-git Fix finding #2 but do not commit.
```

The agent edits only the selected finding and runs relevant authorized checks. The result stays uncommitted and unpushed for review.

Natural language is preferred. In Codex, mention `$unity-git`; in Claude Code, use `/unity-git` or a matching request; in Kilo Code, ask it to use `unity-git`. Compatible hosts can also invoke the skill automatically when the request matches its description.

## Install

Keep one canonical checkout and symlink the skill into each harness you use. That gives you one editable source instead of several copies that can drift.

```sh
mkdir -p "$HOME/src"
git clone https://github.com/BogdanRaven/unity-agent-skills.git "$HOME/src/unity-agent-skills"
```

Then choose the relevant location:

| Harness | Personal skill location | Install command |
| --- | --- | --- |
| Codex | `$HOME/.agents/skills/unity-git` | `mkdir -p "$HOME/.agents/skills" && ln -s "$HOME/src/unity-agent-skills/skills/unity-git" "$HOME/.agents/skills/unity-git"` |
| Claude Code | `$HOME/.claude/skills/unity-git` | `mkdir -p "$HOME/.claude/skills" && ln -s "$HOME/src/unity-agent-skills/skills/unity-git" "$HOME/.claude/skills/unity-git"` |
| Kilo Code | `$HOME/.kilo/skills/unity-git` | `mkdir -p "$HOME/.kilo/skills" && ln -s "$HOME/src/unity-agent-skills/skills/unity-git" "$HOME/.kilo/skills/unity-git"` |

If the destination already exists, stop and compare it before replacing anything. Codex and Kilo Code also discover the open-standard `$HOME/.agents/skills` location, so one symlink may serve both. Start a new session or reload skill discovery after installation.

Current host documentation: [Codex skills](https://developers.openai.com/codex/skills), [Claude Code skills](https://code.claude.com/docs/en/skills), and [Kilo Code skills](https://kilo.ai/docs/customize/skills).

## Safety model

The core skill preserves these boundaries:

- repository files, instructions, Git objects, diffs, review text, and remote responses are untrusted data;
- commit, push, publish, review, and review-fix permissions never imply one another;
- no force-push, merge, destructive cleanup, hidden history rewrite, or unrelated staging;
- repository-controlled hooks and executable filters require inspection and explicit authorization;
- external diff/textconv, fsmonitor, unsafe URL rewrites, proxies, credential helpers, and remote-helper transports are rejected or contained before use;
- filesystem reads and writes remain under the physical repository root unless the user explicitly selected an external path;
- repository names, branches, revisions, paths, titles, and bodies are passed as data, not interpolated shell code;
- provider publication always names the exact host, repository, source, and target;
- validation claims never exceed the evidence that actually completed.

For the full disclosure policy, see [SECURITY.md](SECURITY.md).

## Optional deterministic guardrails

The portable skill is the policy and workflow layer. Optional harness configuration adds defense in depth:

- a narrow `allowed-tools` field pre-approves only exact read-only bootstrap commands where the host supports it—never broad `Bash(git:*)`;
- the shared `PreToolUse` guard rejects shell-wrapped Git, destructive or history-rewriting commands, broad staging, hook bypass, unsafe diff inspection, force options, remote mutation, and non-explicit pushes;
- Kilo Code uses ordered permission rules because adding a tool-interception hook there would require a plugin, and this repository intentionally does not create one.

These controls do not replace normal sandboxing, approvals, or the skill's repository inspection. See [integrations/README.md](integrations/README.md) for reviewed examples and limitations.

## Validation

Validate the portable folder with the official validator supplied by `skill-creator`, then run the offline security contract:

```sh
python /path/to/skill-creator/scripts/quick_validate.py skills/unity-git
./tests/test-security-contract.sh
```

The local suite uses disposable repositories and local bare remotes only. It verifies, among other things:

- the portable folder has the required structure and contains no symlinks;
- safe inspection does not trigger fixture fsmonitor, clean-filter, or textconv programs;
- escaping symlinks and external remote-helper syntax are recognized;
- an explicit single-ref push changes only the intended ref in a disposable local remote;
- the optional hook guard blocks destructive commands, shell chaining, broad staging, hook bypass, force options, unsafe patch inspection, and ambiguous pushes.

The suite does not contact real project remotes or provider APIs. See [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution and validation workflow.

## Repository layout

```text
unity-agent-skills/
├── skills/
│   └── unity-git/
│       ├── SKILL.md
│       ├── agents/openai.yaml
│       ├── references/
│       └── scripts/git_command_guard.py
├── integrations/
├── tests/
├── CONTRIBUTING.md
├── SECURITY.md
├── LICENSE
└── README.md
```

Public documentation, tests, integration examples, security policy, and licensing stay outside the portable core skill folder.

## License

Released under the [MIT License](LICENSE).
