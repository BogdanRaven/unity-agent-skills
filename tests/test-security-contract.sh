#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
skill="$root/skills/unity-git"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/unity-git-tests.XXXXXX")
trap 'rm -rf "$tmp"' EXIT HUP INT TERM

fail() {
  printf '%s\n' "FAIL: $*" >&2
  exit 1
}

assert_absent() {
  [ ! -e "$1" ] || fail "unexpected executable side effect ($(tr -d '\n' < "$1")): $1"
}

test -f "$skill/SKILL.md" || fail "SKILL.md missing"
test -f "$skill/references/security.md" || fail "security reference missing"
test -f "$skill/agents/openai.yaml" || fail "agent metadata missing"
test -f "$skill/scripts/git_command_guard.py" || fail "optional Git command guard missing"
[ -z "$(find "$skill" -type l -print)" ] || fail "portable skill contains symlinks"

grep -q 'refs/heads/<local>:refs/heads/<remote>' "$skill/references/security.md" || fail "explicit refspec rule missing"
grep -q -- '--no-ext-diff --no-textconv' "$skill/references/security.md" || fail "safe diff rule missing"
grep -q 'Gitea/Forgejo' "$skill/references/unity-review.md" || fail "Gitea/Forgejo review support missing"
grep -q 'prompt injection' "$skill/references/security.md" || fail "prompt injection rule missing"
grep -q '^allowed-tools:' "$skill/SKILL.md" || fail "narrow allowed-tools metadata missing"
frontmatter=$(sed -n '2,/^---$/p' "$skill/SKILL.md")
if printf '%s\n' "$frontmatter" | grep -Eq 'Bash\(git:\*\)|Bash\(git \*\)'; then
  fail "broad Git pre-approval is forbidden"
fi

repo="$tmp/repo"
remote="$tmp/remote.git"
marker="$tmp/executed"
mkdir -p "$repo"
(
  cd "$repo"
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git init -q
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git config user.name Test
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git config user.email test@example.invalid
  printf '%s\n' base > payload.bin
  printf '%s\n' base > plain.txt
  printf '%s\n' 'payload.bin diff=owned filter=owned' > .gitattributes
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git add -- .gitattributes payload.bin plain.txt
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git commit -q -m baseline
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git branch -M main

  printf '%s\n' '#!/bin/sh' "printf fsmonitor > '$marker'" 'exit 0' > "$tmp/fsmonitor"
  printf '%s\n' '#!/bin/sh' "printf textconv > '$marker'" 'cat "$1"' > "$tmp/textconv"
  printf '%s\n' '#!/bin/sh' "printf filter > '$marker'" 'cat' > "$tmp/filter"
  chmod +x "$tmp/fsmonitor" "$tmp/textconv" "$tmp/filter"
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git config core.fsmonitor "$tmp/fsmonitor"
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git config diff.owned.textconv "$tmp/textconv"
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git config filter.owned.clean "$tmp/filter"
  printf '%s\n' changed > payload.bin
  printf '%s\n' changed > plain.txt

  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git --no-pager -c core.fsmonitor=false status --short >/dev/null
  assert_absent "$marker"
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git --no-pager -c core.fsmonitor=false check-attr filter -- payload.bin >/dev/null
  assert_absent "$marker"
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git --no-pager -c core.fsmonitor=false diff --no-ext-diff --no-textconv -- plain.txt >/dev/null
  assert_absent "$marker"

  mkdir -p .git/hooks
  printf '%s\n' '#!/bin/sh' "printf hook > '$marker'" > .git/hooks/pre-commit
  chmod +x .git/hooks/pre-commit
  test -x .git/hooks/pre-commit || fail "active hook detection fixture failed"
  assert_absent "$marker"

  printf '%s\n' outside > "$tmp/outside"
  ln -s "$tmp/outside" escaping-link
  resolved=$(realpath escaping-link 2>/dev/null || true)
  case "$resolved" in
    "$repo"/*) fail "escaping symlink incorrectly contained" ;;
    *) : ;;
  esac

  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git config remote.evil.url 'malicious::owner/repo'
  url=$(env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git config --get remote.evil.url)
  case "$url" in
    *::*|ext::*) : ;;
    *) fail "remote-helper fixture was not recognized" ;;
  esac

  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git init -q --bare "$remote"
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git remote add local "$remote"
  env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git push --quiet --no-follow-tags local refs/heads/main:refs/heads/published
  refs=$(env HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 git --git-dir="$remote" for-each-ref --format='%(refname)' refs/heads)
  [ "$refs" = 'refs/heads/published' ] || fail "explicit push changed unexpected refs: $refs"
)

assert_absent "$marker"
"${PYTHON:-python3}" "$root/tests/test-hook-guard.py"
printf '%s\n' 'PASS: offline security contract tests'
