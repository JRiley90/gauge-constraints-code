#!/usr/bin/env bash
# Gate 2 harness: always checks fixture integrity after verify_all.py exits.
set -uo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"
cd "$ROOT"
# FIX 25 Nov 2026 (DRAFT package change — NOT applied to the keeper -1 package):
# The harness used to tee its own log into logs/gate2_verification.log, a path
# covered by SHA256SUMS, so verify_all check 14 necessarily failed on any fresh
# harness run (the harness rewrites that file before verify_all reads it).
# The log now goes to the package root, which SHA256SUMS does not cover, so the
# frozen October log in logs/ stays byte-identical and check 14 can pass.
# Needs Jake's separate go-ahead before this change is applied to any release package.
LOG_FILE="${ROOT}/gate2_verification.log"
FIXTURES=("fixtures/canonical_values.json" "fixtures/graphs.json" "fixtures/rung1_fixtures.json" "fixtures/ladder_highprecision.json" "fixtures/basis_sampling_fixtures.json" "fixtures/w8_basis_fixture.json")
TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/gate2_hashes.XXXXXX")" || exit 70
cleanup() { rm -rf -- "$TMP_DIR"; }
trap cleanup EXIT
on_signal() { local sig="$1" code="$2"; trap - "$sig"; printf '\nINTERRUPTED by %s; temporary files cleaned.\n' "$sig" | tee -a "$LOG_FILE"; exit "$code"; }
trap 'on_signal INT 130' INT
trap 'on_signal TERM 143' TERM
PRE="$TMP_DIR/pre.sha256"
POST="$TMP_DIR/post.sha256"
DIFF="$TMP_DIR/hash.diff"
: > "$PRE"; : > "$POST"

exec > >(tee "$LOG_FILE") 2>&1
printf '=== GATE 2 SAFE EXECUTION HARNESS ===\n'
printf 'UTC timestamp: '; date -u '+%Y-%m-%dT%H:%M:%SZ'
printf 'Branch: '; git rev-parse --abbrev-ref HEAD 2>/dev/null || printf 'unavailable\n'
printf 'Commit: '; git rev-parse HEAD 2>/dev/null || printf 'unavailable\n'
printf 'Python: '; python3 --version 2>&1
printf 'Kernel: '; uname -sr
printf 'Working directory: %s\n' "$ROOT"

missing=0
for f in "${FIXTURES[@]}"; do
  if [[ ! -f "$f" ]]; then printf 'FATAL: required fixture missing: %s\n' "$f"; missing=1; fi
done
if (( missing )); then printf 'GATE 2: FAIL (fixture preflight failed; suite not run)\n'; exit 2; fi

printf '\n--- Pre-run fixture SHA-256 ---\n'
for f in "${FIXTURES[@]}"; do sha256sum -- "$f" >> "$PRE" || { printf 'FATAL: failed to hash %s\n' "$f"; missing=1; }; done
cat "$PRE"
if (( missing )); then printf 'GATE 2: FAIL (pre-run hashing failed)\n'; exit 2; fi

printf '\n--- Running verify_all.py ---\n'
python3 src/verify_all.py
TEST_EXIT=$?
printf 'verify_all.py exit status: %d\n' "$TEST_EXIT"

printf '\n--- Post-run fixture SHA-256 (runs even if tests failed) ---\n'
post_hash_error=0
for f in "${FIXTURES[@]}"; do
  if [[ ! -f "$f" ]]; then printf 'FATAL: fixture disappeared during test: %s\n' "$f"; post_hash_error=1; else sha256sum -- "$f" >> "$POST" || post_hash_error=1; fi
done
cat "$POST"
if ! diff -u "$PRE" "$POST" > "$DIFF"; then HASH_EXIT=1; else HASH_EXIT=0; fi
if [[ -s "$DIFF" ]]; then cat "$DIFF"; fi
if (( post_hash_error )); then HASH_EXIT=1; fi
printf 'Suite result: %s (exit=%d)\n' "$([[ $TEST_EXIT -eq 0 ]] && echo PASS || echo FAIL)" "$TEST_EXIT"
printf 'Fixture integrity: %s\n' "$([[ $HASH_EXIT -eq 0 ]] && echo PASS || echo FAIL)"
if (( TEST_EXIT == 0 && HASH_EXIT == 0 )); then printf 'GATE 2: PASS\n'; exit 0; fi
printf 'GATE 2: FAIL\n'
# Preserve the test suite's original nonzero status when it failed; otherwise identify hash failure.
if (( TEST_EXIT != 0 )); then exit "$TEST_EXIT"; else exit 3; fi
