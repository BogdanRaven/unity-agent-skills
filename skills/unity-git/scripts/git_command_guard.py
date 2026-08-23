#!/usr/bin/env python3
"""Conservative PreToolUse guard for direct Git shell commands.

The hook is intentionally silent for commands it does not deny. Normal harness
permissions still decide whether an allowed command requires approval.
"""

import json
import os
import re
import shlex
import sys
from typing import List, Optional, Sequence, Tuple


SAFE_INLINE_CONFIG = {
    "core.fsmonitor=false",
    "submodule.recurse=false",
}

ALWAYS_DENIED_SUBCOMMANDS = {
    "am",
    "cherry-pick",
    "clean",
    "clone",
    "checkout",
    "fetch",
    "filter-branch",
    "gc",
    "maintenance",
    "merge",
    "pull",
    "rebase",
    "replace",
    "reset",
    "revert",
    "send-email",
    "submodule",
    "svn",
    "update-ref",
    "worktree",
}

ALLOWED_SUBCOMMANDS = {
    "add",
    "branch",
    "cat-file",
    "check-attr",
    "check-ignore",
    "check-ref-format",
    "commit",
    "config",
    "describe",
    "diff",
    "diff-files",
    "diff-index",
    "diff-tree",
    "for-each-ref",
    "log",
    "ls-files",
    "ls-tree",
    "merge-base",
    "name-rev",
    "push",
    "remote",
    "rev-parse",
    "show",
    "show-ref",
    "status",
    "switch",
    "symbolic-ref",
    "version",
}

SHELL_CONTROL = re.compile(r"[\x00\r\n;&|<>`]|\$\(")
REMOTE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
REF_CHARS = re.compile(r"^[A-Za-z0-9._/-]+$")


def emit_deny(reason: str) -> int:
    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        },
        sys.stdout,
        separators=(",", ":"),
    )
    sys.stdout.write("\n")
    return 0


def fail_closed(reason: str) -> int:
    sys.stderr.write("unity-git guard: " + reason + "\n")
    return 2


def read_event() -> Tuple[Optional[str], Optional[str]]:
    try:
        event = json.load(sys.stdin)
    except (ValueError, OSError):
        return None, "invalid hook JSON"
    if not isinstance(event, dict):
        return None, "hook input is not an object"
    if event.get("hook_event_name") not in (None, "PreToolUse"):
        return "", None
    if event.get("tool_name") != "Bash":
        return "", None
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        return None, "Bash tool_input is not an object"
    command = tool_input.get("command")
    if not isinstance(command, str):
        return None, "Bash command is not a string"
    return command, None


def split_direct_git(command: str) -> Tuple[Optional[List[str]], Optional[str]]:
    try:
        argv = shlex.split(command, posix=True)
    except ValueError:
        if "git" in command.lower():
            return None, "Git command has invalid shell quoting"
        return [], None
    if not argv:
        return [], None
    git_positions = [index for index, value in enumerate(argv) if os.path.basename(value) == "git"]
    if not git_positions:
        return [], None
    if SHELL_CONTROL.search(command):
        return None, "Git shell chaining, redirection, substitution, and control characters are blocked"
    if git_positions != [0]:
        return None, "Git must be invoked directly, without wrappers or command prefixes"
    return argv, None


def split_global_options(argv: Sequence[str]) -> Tuple[Optional[str], List[str], List[str], Optional[str]]:
    inline_config: List[str] = []
    index = 1
    while index < len(argv):
        token = argv[index]
        if token == "--version":
            if index == 1 and len(argv) == 2:
                return None, [], inline_config, None
            return None, [], inline_config, "Unexpected arguments after git --version"
        if token == "--no-pager":
            index += 1
            continue
        if token == "-c":
            if index + 1 >= len(argv):
                return None, [], inline_config, "Missing value after git -c"
            value = argv[index + 1]
            if value not in SAFE_INLINE_CONFIG:
                return None, [], inline_config, "Unsafe inline Git configuration is blocked"
            inline_config.append(value)
            index += 2
            continue
        if token.startswith("-"):
            return None, [], inline_config, "Unreviewed global Git options are blocked"
        return token, list(argv[index + 1 :]), inline_config, None
    return None, [], inline_config, "Missing Git subcommand"


def valid_branch_ref(refname: str) -> bool:
    if not refname.startswith("refs/heads/"):
        return False
    branch = refname[len("refs/heads/") :]
    if not branch or not REF_CHARS.fullmatch(branch):
        return False
    if branch.startswith(("-", ".", "/")) or branch.endswith((".", "/", ".lock")):
        return False
    if ".." in branch or "//" in branch or "@{" in branch:
        return False
    return True


def validate_push(args: Sequence[str]) -> Optional[str]:
    allowed_options = {"--no-follow-tags", "--set-upstream", "-u", "--porcelain", "--dry-run"}
    positionals: List[str] = []
    saw_no_follow_tags = False
    after_separator = False
    for token in args:
        if token == "--" and not after_separator:
            after_separator = True
            continue
        if not after_separator and token.startswith("-"):
            if token not in allowed_options:
                return "Push option is outside the strict single-ref policy"
            if token == "--no-follow-tags":
                saw_no_follow_tags = True
            continue
        positionals.append(token)
    if not saw_no_follow_tags:
        return "Push must explicitly disable following tags"
    if len(positionals) != 2:
        return "Push must name exactly one remote and one full refspec"
    remote, refspec = positionals
    if not REMOTE_NAME.fullmatch(remote):
        return "Push destination must be a configured remote name, not a URL or helper"
    if refspec.count(":") != 1 or refspec.startswith("+") or "*" in refspec:
        return "Push must use one non-forced, non-wildcard full refspec"
    source, destination = refspec.split(":", 1)
    if not valid_branch_ref(source) or not valid_branch_ref(destination):
        return "Push source and destination must both be full refs/heads names"
    return None


def short_option_contains(args: Sequence[str], letters: str) -> bool:
    for token in args:
        if token == "--":
            return False
        if token.startswith("--"):
            continue
        if token.startswith("-") and any(letter in token[1:] for letter in letters):
            return True
    return False


def validate_add(args: Sequence[str]) -> Optional[str]:
    if "--" not in args:
        return "Staging must use an explicit end-of-options separator"
    separator = args.index("--")
    if separator != 0:
        return "Unreviewed git add options are blocked"
    paths = args[separator + 1 :]
    if not paths:
        return "Staging must name at least one path"
    for path in paths:
        if path in {".", ".."} or path.startswith(":") or any(char in path for char in "*?["):
            return "Broad or magic staging pathspecs are blocked"
    return None


def validate_config(args: Sequence[str]) -> Optional[str]:
    query_flags = {"--get", "--get-all", "--get-regexp", "--get-urlmatch", "--list", "-l"}
    first_query = next((index for index, token in enumerate(args) if token in query_flags), None)
    if first_query is None:
        return "Only read-only git config queries are allowed"
    if any(not token.startswith("-") for token in args[:first_query]):
        return "Git config query mode must precede keys and values"
    mutation_flags = {
        "--add",
        "--edit",
        "-e",
        "--remove-section",
        "--rename-section",
        "--replace-all",
        "--unset",
        "--unset-all",
    }
    if any(token in mutation_flags for token in args):
        return "Git configuration mutation is blocked"
    return None


def validate_git(argv: Sequence[str]) -> Optional[str]:
    subcommand, args, inline_config, error = split_global_options(argv)
    if error:
        return error
    if subcommand is None:
        return None
    if subcommand in ALWAYS_DENIED_SUBCOMMANDS:
        return "Git subcommand is outside unity-git's non-destructive workflow"
    if subcommand not in ALLOWED_SUBCOMMANDS:
        return "Unknown Git subcommands and configured aliases are blocked"
    if any(flag in args for flag in ("--no-verify", "--force", "--force-with-lease", "--force-if-includes")):
        return "Hook bypass and force options are blocked"
    if subcommand == "add":
        return validate_add(args)
    if subcommand == "push":
        return validate_push(args)
    if subcommand == "commit" and (
        any(flag in args for flag in ("--all", "--amend")) or short_option_contains(args, "an")
    ):
        return "Broad staging, amend, and hook bypass are blocked for commits"
    if subcommand == "switch" and (
        any(flag in args for flag in ("--force", "--discard-changes")) or short_option_contains(args, "Cf")
    ):
        return "Destructive branch switching is blocked"
    if subcommand == "branch" and (
        any(flag in args for flag in ("--delete", "--force", "--move"))
        or short_option_contains(args, "dDfmM")
    ):
        return "Branch deletion, force, and rename are blocked"
    if subcommand == "remote" and args and args[0] in {
        "add",
        "prune",
        "remove",
        "rename",
        "set-branches",
        "set-head",
        "set-url",
        "update",
    }:
        return "Remote mutation is blocked"
    if subcommand == "config":
        return validate_config(args)
    if subcommand in {"diff", "diff-files", "diff-index", "diff-tree", "show"}:
        if "--no-ext-diff" not in args or "--no-textconv" not in args:
            return "Patch inspection must disable external diff and text conversion"
    if subcommand == "log" and any(flag in args for flag in ("-p", "--patch")):
        if "--no-ext-diff" not in args or "--no-textconv" not in args:
            return "Patch log inspection must disable external diff and text conversion"
    if subcommand == "status" and "core.fsmonitor=false" not in inline_config:
        return "Status must disable repository-configured fsmonitor execution"
    return None


def main() -> int:
    command, error = read_event()
    if error:
        return fail_closed(error)
    if not command:
        return 0
    argv, error = split_direct_git(command)
    if error:
        return emit_deny(error)
    if not argv:
        return 0
    reason = validate_git(argv)
    if reason:
        return emit_deny(reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())
