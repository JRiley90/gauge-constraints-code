#!/usr/bin/env bash
# CCA_GAUGE_GRAPH forensic preflight. Read-only with respect to source repo/remote.
# Temporary clones and scratch object databases are created under mktemp directories.
set -uo pipefail

usage() {
  echo "Usage: $0 [BUNDLE_FILE] [HOST_REPO_DIR] [CANDIDATE_ZIP]" >&2
  exit 2
}
[[ ${1:-} != "-h" && ${1:-} != "--help" ]] || usage

BUNDLE_INPUT=${1:-./reconcile-v192-frozen-package.bundle}
HOST_INPUT=${2:-.}
ZIP_INPUT=${3:-./v193_patch_candidate_2.zip}
REMOTE_URL="https://github.com/JRiley90/CCA_GAUGE_GRAPH.git"
CONFIGURED_PREREQ="a3860339306a7ce358a1a80723ee77b1da5835e1"
EXPECTED_BUNDLE_BYTES=114688
EXPECTED_BUNDLE_SHA="a8972adf6735754acaa69ce63fcdfa180eca635d06b214760ae5a4b152ae98bc"
EXPECTED_LOG_NAME="gate3_py312_pinned_python.log"
EXPECTED_LOG_BYTES=3942
EXPECTED_LOG_SHA="7bd459c605d50f221720064f688bb7d6c3ebd83d6d4391c83899b6a141a63bbb"

resolve_path() {
  local p=$1
  if [[ -e "$p" ]]; then (cd "$(dirname "$p")" && printf '%s/%s\n' "$PWD" "$(basename "$p")")
  else printf '%s\n' "$p"; fi
}
BUNDLE=$(resolve_path "$BUNDLE_INPUT")
ZIP=$(resolve_path "$ZIP_INPUT")
LOG=$(mktemp "$(pwd)/audit_git_evidence_$(date -u +%Y%m%d_%H%M%SZ)_XXXXXX.log") || exit 2
SCRATCH=$(mktemp -d "${TMPDIR:-/tmp}/cca-forensic-audit.XXXXXX") || exit 2
PROCEDURE="INCOMPLETE"
cleanup() {
  local rc=$?
  if [[ "$PROCEDURE" == "COMPLETED" ]]; then rm -rf "$SCRATCH"
  else echo "Procedure incomplete (exit=$rc); scratch preserved: $SCRATCH"; fi
}
trap cleanup EXIT
exec > >(tee -a "$LOG") 2>&1
TEE_PID=$!

printf 'CCA_GAUGE_GRAPH FORENSIC PREFLIGHT\nUTC start: %s\nLog: %s\n' "$(date -u '+%Y-%m-%d %H:%M:%S UTC')" "$LOG"
printf 'Host: %s\nBash: %s\nGit: %s\nPython: %s\n' "$(uname -srm 2>/dev/null || echo unknown)" "$BASH_VERSION" "$(git --version 2>&1)" "$(python3 --version 2>&1)"
printf 'Bundle input: %s\nHost repo input: %s\nZIP input: %s\nRemote: %s\n' "$BUNDLE" "$HOST_INPUT" "$ZIP" "$REMOTE_URL"
printf 'Expected bundle: %s bytes, SHA256 %s\n' "$EXPECTED_BUNDLE_BYTES" "$EXPECTED_BUNDLE_SHA"

HOST_REPO=""
if git -C "$HOST_INPUT" rev-parse --show-toplevel >/dev/null 2>&1; then
  HOST_REPO=$(git -C "$HOST_INPUT" rev-parse --show-toplevel 2>/dev/null)
  echo "Host repository root: $HOST_REPO"
  echo "Host working-tree status (informational; not a bundle-integrity verdict):"
  git -C "$HOST_REPO" status --short --branch 2>&1 || echo "HOST_STATUS_ERROR"
else
  echo "Host repository: UNAVAILABLE; host object database will not be used."
fi

# Branch A: fetch the public remote into a disposable bare clone.
REMOTE_REPO="$SCRATCH/remote.git"
REMOTE_CLONE_STATUS="FAILED"
REMOTE_ANCESTRY_STATUS="UNRESOLVED_CLONE_FAILED"
if git clone --bare --quiet "$REMOTE_URL" "$REMOTE_REPO"; then
  REMOTE_CLONE_STATUS="SUCCESS"
  if git -C "$REMOTE_REPO" show-ref --verify --quiet refs/heads/main; then
    MAIN_SHA=$(git -C "$REMOTE_REPO" rev-parse refs/heads/main 2>/dev/null)
    echo "Remote refs/heads/main: PRESENT ($MAIN_SHA)"
    if git -C "$REMOTE_REPO" cat-file -e "${CONFIGURED_PREREQ}^{commit}" 2>/dev/null; then
      set +e
      git -C "$REMOTE_REPO" merge-base --is-ancestor "$CONFIGURED_PREREQ" refs/heads/main
      rc=$?
      set -e
      case "$rc" in
        0) REMOTE_ANCESTRY_STATUS="CONFIRMED" ;;
        1) REMOTE_ANCESTRY_STATUS="NOT_AN_ANCESTOR" ;;
        *) REMOTE_ANCESTRY_STATUS="ERROR_$rc" ;;
      esac
    else
      REMOTE_ANCESTRY_STATUS="PREREQUISITE_ABSENT_FROM_REMOTE"
    fi
  else
    REMOTE_ANCESTRY_STATUS="REMOTE_MAIN_MISSING"
    echo "Remote refs/heads/main: MISSING; ancestry is unresolved."
  fi
else
  echo "Remote clone failed; do not interpret this as an ancestry result."
fi
echo "Remote clone status: $REMOTE_CLONE_STATUS"
echo "Remote ancestry status for $CONFIGURED_PREREQ: $REMOTE_ANCESTRY_STATUS"

# Branch B1: physical bundle measurements.
BUNDLE_STATUS="FILE_MISSING"
HEADER_STATUS="NOT_RUN"
PREREQ_STATUS="NOT_EVALUATED"
VERIFY_STATUS="NOT_EXECUTED"
PARSED_PREREQS="$SCRATCH/prerequisites.txt"
PARSED_HEADER="$SCRATCH/header.txt"
: > "$PARSED_PREREQS"
: > "$PARSED_HEADER"
if [[ -f "$BUNDLE" ]]; then
  BUNDLE_BYTES=$(wc -c < "$BUNDLE" | tr -d ' ')
  BUNDLE_SHA=$(sha256sum "$BUNDLE" | awk '{print $1}')
  echo "Bundle physical size: $BUNDLE_BYTES bytes"
  echo "Bundle SHA-256: $BUNDLE_SHA"
  if [[ "$BUNDLE_BYTES" == "$EXPECTED_BUNDLE_BYTES" && "$BUNDLE_SHA" == "$EXPECTED_BUNDLE_SHA" ]]; then BUNDLE_STATUS="MATCH"
  else BUNDLE_STATUS="MISMATCH"; fi

  # Parse only the textual header in binary mode. This does not validate the pack stream.
  set +e
  python3 - "$BUNDLE" "$PARSED_PREREQS" "$PARSED_HEADER" <<'PY'
import re, sys
bundle, prereq_path, header_path = sys.argv[1:]
limit = 8192
try:
    with open(bundle, 'rb') as f:
        raw = f.read(limit + 1)
except OSError as e:
    print(f'HEADER_STATUS=IO_ERROR: {e}')
    sys.exit(10)
if len(raw) > limit:
    raw = raw[:limit]
# Git bundle headers use LF; accept CRLF as a complete delimiter too.
choices = [(raw.find(b'\n\n'), 2), (raw.find(b'\r\n\r\n'), 4)]
choices = [(i, n) for i, n in choices if i >= 0]
if not choices:
    print('HEADER_STATUS=DELIMITER_NOT_FOUND')
    sys.exit(2)
i, n = min(choices, key=lambda x: x[0])
head = raw[:i]
try:
    text = head.decode('ascii')
except UnicodeDecodeError:
    print('HEADER_STATUS=NON_ASCII')
    sys.exit(3)
if any((ord(c) < 32 and c not in '\r\n\t') or ord(c) > 126 for c in text):
    print('HEADER_STATUS=NON_PRINTABLE')
    sys.exit(3)
lines = text.split('\n')
lines = [x[:-1] if x.endswith('\r') else x for x in lines]
if not lines or lines[0] not in ('# v2 git bundle', '# v3 git bundle'):
    print('HEADER_STATUS=INVALID_SIGNATURE')
    sys.exit(4)
version = 2 if lines[0] == '# v2 git bundle' else 3
prereqs, refs, caps = [], [], []
for lineno, line in enumerate(lines[1:], 2):
    if line == '':
        continue
    if line.startswith('-'):
        m = re.fullmatch(r'-([0-9a-fA-F]{40}|[0-9a-fA-F]{64})(?: (.+))?', line)
        if not m:
            print(f'HEADER_STATUS=MALFORMED_PREREQUISITE_LINE_{lineno}')
            sys.exit(5)
        prereqs.append(m.group(1).lower())
    elif line.startswith('@'):
        if version != 3 or not re.fullmatch(r'@[A-Za-z0-9][A-Za-z0-9._=-]*', line):
            print(f'HEADER_STATUS=MALFORMED_CAPABILITY_LINE_{lineno}')
            sys.exit(5)
        caps.append(line)
    else:
        m = re.fullmatch(r'([0-9a-fA-F]{40}|[0-9a-fA-F]{64}) ([^\s]+)', line)
        if not m:
            print(f'HEADER_STATUS=MALFORMED_REFERENCE_LINE_{lineno}')
            sys.exit(5)
        refs.append((m.group(1).lower(), m.group(2)))
ids = prereqs + [oid for oid, _ in refs]
if ids and len({len(x) for x in ids}) != 1:
    print('HEADER_STATUS=INCONSISTENT_OBJECT_ID_LENGTHS')
    sys.exit(5)
if version == 2 and caps:
    print('HEADER_STATUS=CAPABILITY_IN_V2')
    sys.exit(5)
with open(prereq_path, 'w', encoding='ascii') as f:
    for p in prereqs: f.write(p + '\n')
with open(header_path, 'w', encoding='ascii') as f:
    f.write(text + '\n')
print('HEADER_STATUS=VALID_SELF_CONTAINED' if not prereqs else f'HEADER_STATUS=VALID_PREREQUISITES:{len(prereqs)}')
print(f'HEADER_VERSION={version}; PREREQUISITES={len(prereqs)}; ADVERTISED_REFS={len(refs)}; CAPABILITIES={len(caps)}')
PY
  PARSE_RC=$?
  set -e
  if [[ $PARSE_RC -eq 0 ]]; then
    HEADER_STATUS="VALID"
    cat "$PARSED_HEADER"
  else
    HEADER_STATUS="PARSE_FAILED_$PARSE_RC"
    echo "Header parser failed with exit code $PARSE_RC; no self-contained classification permitted."
  fi

  # git bundle list-heads lists advertised refs; it is not a full integrity check.
  set +e
  LIST_OUTPUT=$(git bundle list-heads "$BUNDLE" 2>&1)
  LIST_RC=$?
  set -e
  echo "git bundle list-heads exit: $LIST_RC"
  printf '%s\n' "$LIST_OUTPUT"

  # Resolve each prerequisite independently in both databases.
  SCRATCH_REPO="$SCRATCH/bundle.git"
  if git init --bare --quiet "$SCRATCH_REPO"; then
    ALT_FILE="$SCRATCH_REPO/objects/info/alternates"
    : > "$ALT_FILE"
    REMOTE_OBJ=""
    HOST_OBJ=""
    if [[ "$REMOTE_CLONE_STATUS" == "SUCCESS" ]]; then REMOTE_OBJ=$(git -C "$REMOTE_REPO" rev-parse --path-format=absolute --git-path objects 2>/dev/null || true); fi
    if [[ -n "$HOST_REPO" ]]; then HOST_OBJ=$(git -C "$HOST_REPO" rev-parse --path-format=absolute --git-path objects 2>/dev/null || true); fi
    # Add only valid object directories, independently, without blank alternates
    # entries when one source is unavailable.
    if [[ -n "$REMOTE_OBJ" && -d "$REMOTE_OBJ" ]]; then
      printf '%s\n' "$REMOTE_OBJ" >> "$ALT_FILE"
    fi
    if [[ -n "$HOST_OBJ" && -d "$HOST_OBJ" && "$HOST_OBJ" != "$REMOTE_OBJ" ]]; then
      printf '%s\n' "$HOST_OBJ" >> "$ALT_FILE"
    fi

    if [[ "$HEADER_STATUS" == "VALID" ]]; then
      mapfile -t PREQS < "$PARSED_PREREQS"
      if [[ ${#PREQS[@]} -eq 0 ]]; then
        PREREQ_STATUS="SELF_CONTAINED"
        ALL_RESOLVED=1
      else
        ALL_RESOLVED=1
        echo 'Prerequisite availability matrix: prerequisite | remote | host | resolution'
        for p in "${PREQS[@]}"; do
          r=NO; h=NO; source=UNRESOLVED
          if [[ -n "$REMOTE_OBJ" ]] && git -C "$REMOTE_REPO" cat-file -e "${p}^{commit}" 2>/dev/null; then r=YES; fi
          if [[ -n "$HOST_OBJ" ]] && git -C "$HOST_REPO" cat-file -e "${p}^{commit}" 2>/dev/null; then h=YES; fi
          if [[ "$r" == YES ]]; then source=REMOTE; elif [[ "$h" == YES ]]; then source=HOST; else ALL_RESOLVED=0; fi
          printf '%s | %s | %s | %s\n' "$p" "$r" "$h" "$source"
        done
        if [[ $ALL_RESOLVED -eq 1 ]]; then PREREQ_STATUS="FULLY_RESOLVED"
        else PREREQ_STATUS="UNRESOLVED_OR_PARTIAL"; fi
      fi
    else
      PREREQ_STATUS="PARSE_FAILED_CANNOT_EVALUATE"
      ALL_RESOLVED=0
    fi

    if [[ "$HEADER_STATUS" == "VALID" && ${ALL_RESOLVED:-0} -eq 1 ]]; then
      set +e
      VERIFY_OUTPUT=$(git -C "$SCRATCH_REPO" bundle verify "$BUNDLE" 2>&1)
      VERIFY_RC=$?
      set -e
      printf 'git bundle verify exit: %s\n%s\n' "$VERIFY_RC" "$VERIFY_OUTPUT"
      if [[ $VERIFY_RC -eq 0 ]]; then VERIFY_STATUS="PASS"; else VERIFY_STATUS="FAIL"; fi
    else
      VERIFY_STATUS="NOT_EXECUTED_PREREQUISITES_OR_HEADER"
      echo "git bundle verify not executed: header invalid or at least one prerequisite unresolved."
    fi
  else
    VERIFY_STATUS="SCRATCH_REPO_INIT_FAILED"
  fi
else
  echo "Bundle file missing: $BUNDLE"
fi

# Branch C: inspect ZIP member table, require exactly one basename match, then hash extracted bytes.
ZIP_STATUS="ZIP_MISSING"
if [[ -f "$ZIP" ]]; then
  set +e
  python3 - "$ZIP" "$EXPECTED_LOG_NAME" "$EXPECTED_LOG_BYTES" "$EXPECTED_LOG_SHA" "$SCRATCH/extracted_gate3.log" <<'PY'
import hashlib, os, sys, zipfile
archive, basename, expected_size, expected_sha, out = sys.argv[1:]
expected_size = int(expected_size)
try:
    with zipfile.ZipFile(archive, 'r') as z:
        matches = [i for i in z.infolist() if not i.is_dir() and i.filename.rsplit('/', 1)[-1] == basename]
        if len(matches) != 1:
            print(f'ZIP_STATUS=MEMBER_MATCH_COUNT_{len(matches)}')
            print('Archive members matching target basename:')
            for i in matches: print(i.filename)
            sys.exit(6)
        item = matches[0]
        print(f'ZIP_MEMBER={item.filename}')
        data = z.read(item)
except Exception as e:
    print(f'ZIP_STATUS=READ_ERROR:{e}')
    sys.exit(7)
with open(out, 'wb') as f: f.write(data)
sha = hashlib.sha256(data).hexdigest()
print(f'ZIP_LOG_BYTES={len(data)}')
print(f'ZIP_LOG_SHA256={sha}')
if len(data) == expected_size and sha == expected_sha:
    print('ZIP_STATUS=MATCH')
    sys.exit(0)
print('ZIP_STATUS=MISMATCH')
sys.exit(8)
PY
  ZIP_RC=$?
  set -e
  case "$ZIP_RC" in 0) ZIP_STATUS="MATCH";; 6) ZIP_STATUS="AMBIGUOUS_OR_MISSING_MEMBER";; 7) ZIP_STATUS="ZIP_READ_ERROR";; *) ZIP_STATUS="MISMATCH_OR_ERROR_$ZIP_RC";; esac
else
  echo "Candidate ZIP missing: $ZIP"
fi

printf '\n================ FORENSIC SUMMARY ================\n'
printf 'Remote clone: %s\nRemote ancestry: %s\nBundle size/hash: %s\nHeader: %s\nPrerequisites: %s\nBundle verify: %s\nEVD-004 ZIP log: %s\n' \
  "$REMOTE_CLONE_STATUS" "$REMOTE_ANCESTRY_STATUS" "$BUNDLE_STATUS" "$HEADER_STATUS" "$PREREQ_STATUS" "$VERIFY_STATUS" "$ZIP_STATUS"
echo 'Release status: BLOCKED pending independent host evidence and human review.'
echo 'No source checkout, remote branch, or tag was modified by this script.'
echo "Evidence log: $LOG"
echo "UTC end: $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
PROCEDURE="COMPLETED"
# Close the tee pipe and wait for it to drain before the EXIT trap removes scratch.
# A fixed sleep is not a reliable substitute for waiting on the logger process.
exec 1>&- 2>&-
wait "$TEE_PID" 2>/dev/null || true
