#!/usr/bin/env bash
# Read-only remote preflight + scratch-only Git DAG reconciliation.
# This script NEVER pushes, merges, rebases, changes remote refs, or edits the frozen ZIP.
set -Eeuo pipefail

EXPECTED_MAIN='8dc4dc7dba638cc8acced90be49a32706523af25'
PREREQUISITE='a3860339306a7ce358a1a80723ee77b1da5835e1'
RELEASE='5b38a1c35c74d042abba470a75cd8a7b6a04b199'
RECONCILE='2dacd43127ad95a0788ca77df67912aca68cecd9'
EXPECTED_BUNDLE_SHA256='a8972adf6735754acaa69ce63fcdfa180eca635d06b214760ae5a4b152ae98bc'
REMOTE='https://github.com/JRiley90/CCA_GAUGE_GRAPH.git'
BUNDLE="${1:-$PWD/reconcile-v192-frozen-package.bundle}"

fail() { printf 'STOP: %s\n' "$*" >&2; exit 1; }
command -v git >/dev/null || fail 'git is not installed'
command -v sha256sum >/dev/null || fail 'sha256sum is not installed'
[[ -f "$BUNDLE" ]] || fail "bundle file not found: $BUNDLE"

actual_sha=$(sha256sum "$BUNDLE" | awk '{print $1}')
printf 'Bundle: %s\nBundle SHA-256: %s\n' "$BUNDLE" "$actual_sha"
[[ "$actual_sha" == "$EXPECTED_BUNDLE_SHA256" ]] || fail 'bundle SHA-256 does not match the supplied expected digest'

scratch=$(mktemp -d "${TMPDIR:-/tmp}/cca-v192-reconcile.XXXXXXXX")
cleanup() {
  if [[ "${KEEP_SCRATCH:-0}" == '1' ]]; then
    printf 'Scratch retained at: %s\n' "$scratch"
  else
    rm -rf "$scratch"
  fi
}
trap cleanup EXIT

printf '\n[1/7] Clone current remote main into isolated scratch repository\n'
git clone --quiet --no-checkout --single-branch --branch main "$REMOTE" "$scratch/repo"
cd "$scratch/repo"
git fetch --quiet --no-tags origin main
actual_main=$(git rev-parse refs/remotes/origin/main)
printf 'origin/main: %s\n' "$actual_main"
[[ "$actual_main" == "$EXPECTED_MAIN" ]] || fail 'remote main moved from the recorded baseline; stop and re-review'

printf '\n[2/7] Verify remote collision state (read-only ls-remote)\n'
remote_refs=$(git ls-remote --heads --tags origin)
if printf '%s\n' "$remote_refs" | awk '{print $2}' | grep -Fxq 'refs/heads/reconcile-v192-frozen-package'; then
  fail 'remote reconciliation branch already exists; do not overwrite it'
fi
if printf '%s\n' "$remote_refs" | awk '{print $2}' | grep -Fxq 'refs/tags/v1.9.2'; then
  fail 'remote lightweight v1.9.2 tag already exists; do not replace it'
fi
if printf '%s\n' "$remote_refs" | awk '{print $2}' | grep -Fxq 'refs/tags/v1.9.2^{}'; then
  fail 'remote annotated v1.9.2 tag already exists; do not replace it'
fi
printf 'No branch/tag collision at preflight time.\n'

printf '\n[3/7] Confirm the bundle prerequisite exists in scratch clone\n'
git cat-file -e "${PREREQUISITE}^{commit}" || fail "required prerequisite $PREREQUISITE is absent"
printf 'Prerequisite object: %s\n' "$(git cat-file -t "$PREREQUISITE")"

printf '\n[4/7] Verify bundle structure and prerequisites\n'
git bundle verify "$BUNDLE"

printf '\n[5/7] Fetch bundle refs into audit-only namespaces\n'
git fetch --quiet "$BUNDLE" \
  'refs/heads/reconcile-v192-frozen-package:refs/audit/reconcile-v192-frozen-package' \
  'refs/tags/v1.9.2:refs/audit/tags/v1.9.2'
branch_ref='refs/audit/reconcile-v192-frozen-package'
tag_ref='refs/audit/tags/v1.9.2'
actual_branch=$(git rev-parse "$branch_ref")
actual_tag_commit=$(git rev-parse "${tag_ref}^{commit}")
printf 'Reconciliation ref: %s\nRelease tag target: %s\n' "$actual_branch" "$actual_tag_commit"
[[ "$actual_branch" == "$RECONCILE" ]] || fail 'reconciliation branch target does not match expected commit'
[[ "$actual_tag_commit" == "$RELEASE" ]] || fail 'bundle tag does not resolve to the expected frozen release commit'
[[ "$(git cat-file -t "$tag_ref")" == 'commit' ]] || fail 'fetched tag ref is not a lightweight commit ref; inspect tag object semantics'

printf '\n[6/7] Inspect parents, ancestry, merge base and divergence\n'
parents=$(git show -s --format='%P' "$RECONCILE")
printf 'Reconciliation commit parents: %s\n' "${parents:-<none>}"
if git merge-base --is-ancestor "$RELEASE" "$branch_ref"; then
  printf 'PASS: frozen release is an ancestor of reconciliation branch.\n'
else
  fail 'frozen release is not an ancestor of reconciliation branch'
fi
if git merge-base --is-ancestor refs/remotes/origin/main "$branch_ref"; then
  printf 'Remote main is an ancestor of reconciliation branch: YES\n'
else
  printf 'Remote main is an ancestor of reconciliation branch: NO\n'
fi
mb=$(git merge-base refs/remotes/origin/main "$branch_ref") || fail 'no merge base between remote main and reconciliation branch'
printf 'Merge base(origin/main, reconciliation): %s\n' "$mb"
printf 'Divergence counts (origin/main-only, reconciliation-only): '
git rev-list --left-right --count "refs/remotes/origin/main...$branch_ref"

printf '\n[7/7] Summarize release-tree delta and final remote snapshot\n'
git diff --stat "$RELEASE..$branch_ref"
printf '\nRemote refs rechecked (no writes performed):\n'
git ls-remote --heads --tags origin
printf '\nAUDIT COMPLETE: scratch-only inspection; no publication action taken.\n'
printf 'For a retained scratch repo, rerun with KEEP_SCRATCH=1.\n'
