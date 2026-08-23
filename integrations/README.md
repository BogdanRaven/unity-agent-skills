# Optional harness guardrails

The portable skill works without these files. These integrations add deterministic guardrails where a harness supports them; they do not replace the skill's authorization and repository-inspection procedures.

## Shared policy

`skills/unity-git/scripts/git_command_guard.py` is a dependency-free `PreToolUse` command hook for Claude Code and Codex. It is intentionally strict:

- it leaves unrelated non-Git commands to normal harness permissions;
- it blocks shell-wrapped Git, destructive/history-rewriting Git operations, hook bypass, force operations, unsafe patch inspection, and remote mutation;
- it permits `git push` only with one configured remote name, `--no-follow-tags`, and one explicit `refs/heads/<source>:refs/heads/<destination>` refspec;
- silence means “no hook decision,” not “auto-approved.”

The guard is defense in depth, not a complete sandbox. It cannot prove user intent, inspect Git attributes for executable filters, or cover specialized tool paths that bypass shell hooks. Keep normal approval and sandbox controls enabled.

| Harness | Portable skill | `allowed-tools` effect | Deterministic add-on |
| --- | --- | --- | --- |
| Claude Code | Supported | Exact listed commands are pre-approved for the invocation turn | `PreToolUse` hook |
| Codex | Supported | Do not rely on it as a Codex permission boundary | `PreToolUse` hook |
| Kilo Code | Supported | Not relied on by this repository | Ordered permission rules |

The supplied command-hook examples target macOS/Linux and use `/usr/bin/python3`. If a trusted Python 3 interpreter lives elsewhere, replace both the interpreter and script paths before enabling the hook.

## Claude Code

Merge `claude-code/settings.json.example` into `~/.claude/settings.json`, replace the example script path with the absolute path to your canonical checkout, and review the hook before enabling it. The hook applies to every Bash call in every Claude Code project; the script exits silently for calls that do not directly invoke Git.

Claude Code consumes the portable `allowed-tools` field, but the skill pre-approves only exact read-only bootstrap commands. Unlisted tools continue through normal permission rules.

## Codex

Merge `codex/hooks.json.example` into `~/.codex/hooks.json`, replace the example script path, start a new session, and use `/hooks` to review and trust the exact hook definition. Keep project hooks disabled in untrusted repositories.

Codex hooks are the deterministic layer. Do not assume the experimental portable `allowed-tools` field changes Codex sandbox or approval policy.

## Kilo Code

Kilo Code's documented non-plugin control is its permission system. Merge the ordered rules from `kilo/kilo.jsonc.example` into your personal `kilo.jsonc`; later rules win. The example auto-approves only the same bootstrap commands, asks for other shell use, and denies the clearest destructive Git patterns.

Kilo's tool-interception hooks require a plugin. This repository intentionally does not create one, so the Python guard is not advertised as a Kilo hook.
