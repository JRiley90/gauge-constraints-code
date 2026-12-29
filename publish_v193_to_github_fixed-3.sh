#!/usr/bin/env bash
# Reconcile the isolated v1.9.3 release history with live GitHub main and publish.
# This deliberately preserves the exact v1.9.3 tree while recording live main
# as the second parent, making the resulting main a fast-forward of origin/main.
set -euo pipefail

REPO_URL="https://github.com/JRiley90/CCA_GAUGE_GRAPH.git"
EXPECTED_LIVE_MAIN="8dc4dc7dba638cc8acced90be49a32706523af25"
LOCAL_REPO=""

usage() {
  cat >&2 <<'USAGE'
Usage:
  bash publish_v193_to_github_fixed.sh /path/to/CCA_GAUGE_GRAPH_v1.9.3_clean_final.bundle
  bash publish_v193_to_github_fixed.sh --local-repo /path/to/mock-origin.git /path/to/CCA_GAUGE_GRAPH_v1.9.3_clean_final.bundle

The --local-repo option is for offline integration tests only. It publishes to
that local repository, never to GitHub. Omit it to target the real GitHub repo.
USAGE
}

if [[ "${1:-}" == "--local-repo" ]]; then
  [[ $# -eq 3 ]] || { usage; exit 2; }
  LOCAL_REPO="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
  [[ -d "$LOCAL_REPO" ]] || { echo "ERROR: local repository path not found: $LOCAL_REPO" >&2; exit 2; }
  REPO_URL="$LOCAL_REPO"
  BUNDLE_ARG="$3"
else
  [[ $# -eq 1 ]] || { usage; exit 2; }
  BUNDLE_ARG="$1"
fi
RELEASE_MAIN="87d16f4fffec4657a7e72238225963a0c52fafa5"
V192="5b38a1c35c74d042abba470a75cd8a7b6a04b199"
V193="4342b778d5e5386f9e0b3a24ff1e66cbb0590576"
EXPECTED_BUNDLE_SHA="ad67c5a4dd9ad043fb943ddf465333276f707714f5b51905e862a9a4757c4b7c"
EXPECTED_ARCHIVE_SHA="c39f7a54b166463d6ff30ba0b9974d317912ccacdc02d75fad1c34934884fd60"

BUNDLE="$(cd "$(dirname "$BUNDLE_ARG")" && pwd)/$(basename "$BUNDLE_ARG")"
[[ -f "$BUNDLE" ]] || { echo "ERROR: bundle not found: $BUNDLE" >&2; exit 2; }
ACTUAL_BUNDLE_SHA="$(sha256sum "$BUNDLE" | awk '{print $1}')"
test "$ACTUAL_BUNDLE_SHA" = "$EXPECTED_BUNDLE_SHA" || {
  echo "ERROR: bundle SHA-256 mismatch: $ACTUAL_BUNDLE_SHA" >&2; exit 1;
}

WORK="$(mktemp -d "${TMPDIR:-/tmp}/publish-v193.XXXXXX")"
cleanup() { if [[ "${KEEP_WORK:-0}" != 1 ]]; then rm -rf "$WORK"; else echo "Kept work directory: $WORK"; fi; }
trap cleanup EXIT
LIVE="$WORK/live"

if [[ -n "$LOCAL_REPO" ]]; then
  echo "[MODE] LOCAL OFFLINE INTEGRATION TEST. Remote target: $LOCAL_REPO"
else
  echo "[MODE] LIVE GITHUB PUBLICATION. Remote target: $REPO_URL"
fi

echo "[1/8] Clone target repository"
git clone --no-checkout "$REPO_URL" "$LIVE"
git -C "$LIVE" fetch origin main --tags

LIVE_SHA="$(git -C "$LIVE" rev-parse refs/remotes/origin/main)"
if [[ -n "$LOCAL_REPO" ]]; then
  # In offline mode the synthetic main is intentionally not the production SHA.
  EXPECTED_LIVE_MAIN="$LIVE_SHA"
  echo "MOCK_ORIGIN_MAIN $LIVE_SHA"
else
  test "$LIVE_SHA" = "$EXPECTED_LIVE_MAIN" || {
    echo "STOP: live origin/main changed since history audit." >&2
    echo "Expected $EXPECTED_LIVE_MAIN, found $LIVE_SHA. Re-audit before publishing." >&2
    exit 1
  }
fi

echo "[2/8] Verify bundle and fetch its release refs"
git -C "$LIVE" bundle verify "$BUNDLE"
git -C "$LIVE" fetch "$BUNDLE" \
  refs/heads/main:refs/remotes/release/main \
  refs/heads/draft/figure-suite-v1.9.3:refs/remotes/release/draft/figure-suite-v1.9.3 \
  refs/tags/v1.9.2:refs/tags/v1.9.2 \
  refs/tags/v1.9.3:refs/tags/v1.9.3

test "$(git -C "$LIVE" rev-parse refs/remotes/release/main)" = "$RELEASE_MAIN"
test "$(git -C "$LIVE" cat-file -t refs/tags/v1.9.2)" = commit
test "$(git -C "$LIVE" rev-parse refs/tags/v1.9.2)" = "$V192"
test "$(git -C "$LIVE" cat-file -t refs/tags/v1.9.3)" = commit
test "$(git -C "$LIVE" rev-parse refs/tags/v1.9.3)" = "$V193"
echo "RELEASE_REF_CHECKS_PASS"

# Fail if either tag already exists remotely with a different target or is annotated.
for pair in "v1.9.2:$V192" "v1.9.3:$V193"; do
  tag="${pair%%:*}"; want="${pair#*:}"
  remote_line="$(git -C "$LIVE" ls-remote origin "refs/tags/$tag" "refs/tags/$tag^{}")"
  if [[ -n "$remote_line" ]]; then
    remote_sha="$(printf '%s\n' "$remote_line" | awk -v ref="refs/tags/$tag" '$2==ref {print $1}')"
    remote_peeled="$(printf '%s\n' "$remote_line" | awk -v ref="refs/tags/$tag^{}" '$2==ref {print $1}')"
    if [[ -n "$remote_peeled" || "$remote_sha" != "$want" ]]; then
      echo "STOP: remote tag $tag exists but is not the expected lightweight tag at $want." >&2
      exit 1
    fi
  fi
done

echo "[3/8] Checkout the verified release main"
git -C "$LIVE" switch -c publish-v1.9.3 refs/remotes/release/main

# These histories have no common commit: GitHub's root is 5f46c298..., while
# the release's root is 5b38a1c.... Preserve all live history as a merge parent,
# but keep the exact audited v1.9.3 release tree (strategy 'ours').
# Configure a deterministic local identity only if this clone lacks one.
if ! git -C "$LIVE" config user.name >/dev/null 2>&1; then
  git -C "$LIVE" config user.name "$(git -C "$LIVE" log -1 --format='%an' "$RELEASE_MAIN")"
fi
if ! git -C "$LIVE" config user.email >/dev/null 2>&1; then
  git -C "$LIVE" config user.email "$(git -C "$LIVE" log -1 --format='%ae' "$RELEASE_MAIN")"
fi

echo "[4/8] Reconcile unrelated histories, retaining the release tree"
git -C "$LIVE" merge --allow-unrelated-histories -s ours refs/remotes/origin/main \
  -m "Reconcile GitHub history with frozen CCA-GaugeGraph v1.9.3 release"
MERGE_HEAD="$(git -C "$LIVE" rev-parse HEAD)"
test "$(git -C "$LIVE" rev-parse HEAD^1)" = "$RELEASE_MAIN"
test "$(git -C "$LIVE" rev-parse HEAD^2)" = "$EXPECTED_LIVE_MAIN"
git -C "$LIVE" merge-base --is-ancestor refs/remotes/origin/main HEAD
echo "ANCESTRY_OK"

# Ensure the merge commit tree is byte-for-byte the verified release tree.
RELEASE_TREE="$(git -C "$LIVE" rev-parse "$RELEASE_MAIN^{tree}")"
MERGE_TREE="$(git -C "$LIVE" rev-parse "HEAD^{tree}")"
test "$MERGE_TREE" = "$RELEASE_TREE"
# Ensure the deterministic archive input hash recorded in release metadata is intact.
RELEASE_INFO_NORMALIZED="$(sed 's/\\allowbreak//g' "$LIVE/manuscript/release_info.tex" | tr -d '[:space:]')"
grep -F "$EXPECTED_ARCHIVE_SHA" <<<"$RELEASE_INFO_NORMALIZED" >/dev/null || {
  echo "ERROR: manuscript release metadata does not contain expected archive hash." >&2; exit 1;
}

# If requirements are already installed this is a no-op; otherwise install project deps.
echo "[5/8] Check dependencies and run verification gates"
if ! python3 -c "import numpy, scipy, mpmath" >/dev/null 2>&1; then
  echo "Required Python modules are missing; attempting requirements installation."
  python3 -m pip install -r "$LIVE/requirements.txt"
fi
VERIFY_LOG="$WORK/verify_all.log"
GATE3_LOG="$WORK/gate3.log"
(cd "$LIVE" && python3 src/verify_all.py) | tee "$VERIFY_LOG"
grep -F "14/14 checks passed" "$VERIFY_LOG" >/dev/null
(cd "$LIVE" && python3 src/gate3_regression_audit.py) | tee "$GATE3_LOG"
grep -F "OVERALL GATE 3: PASS" "$GATE3_LOG" >/dev/null

echo "[6/8] Confirm immutable tags and release archive metadata"
test "$(git -C "$LIVE" rev-parse refs/tags/v1.9.2)" = "$V192"
test "$(git -C "$LIVE" rev-parse refs/tags/v1.9.3)" = "$V193"
test "$(git -C "$LIVE" rev-parse HEAD^{tree})" = "$RELEASE_TREE"
echo "ARCHIVE_SHA256_UNCHANGED $EXPECTED_ARCHIVE_SHA"

echo "[7/8] Atomically push main and both lightweight tags"
# --atomic ensures no partial publication if any ref is rejected.
git -C "$LIVE" push --atomic origin \
  HEAD:refs/heads/main \
  refs/tags/v1.9.2:refs/tags/v1.9.2 \
  refs/tags/v1.9.3:refs/tags/v1.9.3

echo "[8/8] Verify target refs after push"
REMOTE_REFS="$(git -C "$LIVE" ls-remote origin \
  refs/heads/main refs/tags/v1.9.2 refs/tags/v1.9.3)"
printf '%s\n' "$REMOTE_REFS"
REMOTE_MAIN="$(printf '%s\n' "$REMOTE_REFS" | awk '$2=="refs/heads/main" {print $1}')"
REMOTE_V192="$(printf '%s\n' "$REMOTE_REFS" | awk '$2=="refs/tags/v1.9.2" {print $1}')"
REMOTE_V193="$(printf '%s\n' "$REMOTE_REFS" | awk '$2=="refs/tags/v1.9.3" {print $1}')"
test "$REMOTE_MAIN" = "$MERGE_HEAD"
test "$REMOTE_V192" = "$V192"
test "$REMOTE_V193" = "$V193"
test "$(git -C "$LIVE" cat-file -t "$REMOTE_V192")" = commit
test "$(git -C "$LIVE" cat-file -t "$REMOTE_V193")" = commit
if [[ -n "$LOCAL_REPO" ]]; then
  echo "PUBLISH_V193_SUCCESS (LOCAL OFFLINE TEST ONLY)"
else
  echo "PUBLISH_V193_SUCCESS"
fi
echo "Published main: $REMOTE_MAIN"
echo "v1.9.2: $REMOTE_V192"
echo "v1.9.3: $REMOTE_V193"
