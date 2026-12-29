#!/usr/bin/env python3
"""Gate 3 audit for CCA-GaugeGraph v1.9.3 working branch.

Run from repository root. Requires fixtures/ladder_highprecision.json and SHA256SUMS.
This script does not modify fixtures or release metadata.
"""
from __future__ import annotations
import hashlib, json, math, re, sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
import mpmath as mp

ROOT = Path.cwd()
FIXTURE = ROOT / "fixtures" / "ladder_highprecision.json"
SUMS = ROOT / "SHA256SUMS"
REQUIRED_G = [Decimal(x) for x in ("0.0001", "0.0002", "0.0005", "0.001", "0.002")]
mp.mp.dps = 60
G0 = mp.mpf("1e-3")  # defined after dps so the constant is a 60-digit value
_U_C = (mp.sqrt(226) - 8) / 18
TAU0 = -mp.log(_U_C) / 2
# a1 = -dC3 / C2'(tau_c), recomputed at working precision from the closed forms in the manuscript:
# C3(T10) = 8 + 16 e^-tau + 24 e^-3tau, C3(P5) = 27.5, C2'(tau) = -16u - 36u^2, u = e^-2tau.
# (The previous hard-coded literal was a binary64 value padded with digits; it differs from the
# exact value by 2.4e-16, which is immaterial at the 5e-6 criterion but is not a 28-digit constant.)
A1 = -((8 + 16 * mp.exp(-TAU0) + 24 * mp.exp(-3 * TAU0)) - mp.mpf("27.5")) / (-16 * _U_C - 36 * _U_C**2)
A2_REF = mp.mpf("-8.404")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_sha256sums(path: Path, sums_path: Path) -> str:
    if not sums_path.is_file():
        raise RuntimeError("SHA256SUMS is missing; cannot verify fixture integrity.")
    found = None
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            digest, rel = line.split("  ", 1)
        except ValueError:
            raise RuntimeError(f"Malformed SHA256SUMS line: {line!r}")
        if rel == path.relative_to(ROOT).as_posix():
            found = digest.lower()
            break
    if found is None:
        raise RuntimeError(f"{path.relative_to(ROOT)} has no entry in SHA256SUMS.")
    actual = sha256(path)
    if not re.fullmatch(r"[0-9a-f]{64}", found) or actual != found:
        raise RuntimeError(f"Fixture SHA-256 mismatch: manifest={found}, actual={actual}")
    return actual


def decimal_digits(s: str) -> int:
    """Count significant decimal digits, excluding leading zeroes and exponent."""
    try:
        d = Decimal(s)
    except InvalidOperation as e:
        raise RuntimeError(f"Invalid decimal string: {s!r}") from e
    if not d.is_finite():
        raise RuntimeError(f"Non-finite decimal string: {s!r}")
    tup = d.as_tuple()
    digits = list(tup.digits)
    while digits and digits[0] == 0:
        digits.pop(0)
    # Trailing zeroes are represented precision only if explicitly stored in the token;
    # count them as significant because the artifact explicitly records them.
    return len(digits)


def parse_fixture():
    if not FIXTURE.is_file():
        raise RuntimeError(f"Required canonical fixture not found: {FIXTURE}")
    fixture_hash = verify_sha256sums(FIXTURE, SUMS)
    try:
        data = json.loads(FIXTURE.read_text(encoding="utf-8"), parse_float=Decimal, parse_int=int)
    except Exception as e:
        raise RuntimeError(f"Could not parse {FIXTURE}: {e}") from e
    if not isinstance(data, dict) or not isinstance(data.get("rows"), list):
        raise RuntimeError("Expected canonical ladder schema with top-level 'rows' array.")

    # Match the actual project schema emitted by Src/highprecision_pipeline.py / make_fixtures.py.
    try:
        working = data["working_precision_digits"]
        confirm = data["confirmation_precision_digits"]
        solver = data["solver"]
        binary_solver = data["binary64_solver"]
        version = data["mpmath_version"]
    except KeyError as e:
        raise RuntimeError(f"Required high-precision provenance field missing: {e}") from e
    if type(working) is not int or working < 40:
        raise RuntimeError(f"working_precision_digits must be an integer >= 40, got {working!r}")
    if type(confirm) is not int or confirm < working or confirm < 60:
        raise RuntimeError(f"confirmation_precision_digits must be an integer >= max(working, 60), got {confirm!r}")
    if not isinstance(version, str) or not version.strip():
        raise RuntimeError("mpmath_version must be a non-empty string.")
    if not isinstance(solver, str) or "eigsy" not in solver.lower() or "findroot" not in solver.lower():
        raise RuntimeError(f"Unexpected high-precision solver metadata: {solver!r}")
    if not isinstance(binary_solver, str) or not binary_solver.strip():
        raise RuntimeError("binary64_solver must be a non-empty string.")

    records = []
    for row in data["rows"]:
        if not isinstance(row, dict):
            raise RuntimeError(f"Invalid ladder row: {row!r}")
        for k in ("g", "tau_c_hp40", "tau_c_hp60", "tau_c_binary64_canonical"):
            if k not in row:
                raise RuntimeError(f"Ladder row missing {k!r}: {row!r}")
        g_s, hp40_s, hp60_s = str(row["g"]), str(row["tau_c_hp40"]), str(row["tau_c_hp60"])
        try:
            g_d, hp40_d, hp60_d = Decimal(g_s), Decimal(hp40_s), Decimal(hp60_s)
            b64_d = Decimal(str(row["tau_c_binary64_canonical"]))
        except InvalidOperation as e:
            raise RuntimeError(f"Invalid numeric field in row {row!r}") from e
        if not all(x.is_finite() for x in (g_d, hp40_d, hp60_d, b64_d)):
            raise RuntimeError(f"Non-finite numeric field in row {row!r}")
        if decimal_digits(hp40_s) < 25 or decimal_digits(hp60_s) < 25:
            raise RuntimeError(f"Stored HP root has insufficient significant digits: {row!r}")
        if not (Decimal("0.40") <= hp40_d <= Decimal("0.55")):
            raise RuntimeError(f"HP root outside expected bracket: g={g_d}, tau={hp40_d}")
        if abs(hp40_d - hp60_d) > Decimal("1e-20"):
            raise RuntimeError(f"HP40/HP60 confirmation disagreement at g={g_d}: {hp40_d-hp60_d}")
        records.append((g_d, hp40_d, hp60_d, b64_d))
    records.sort(key=lambda x: x[0])
    gs = [r[0] for r in records]
    if gs != REQUIRED_G:
        raise RuntimeError(f"Coupling set mismatch: expected {REQUIRED_G}; got {gs}")
    return data, fixture_hash, records


def svd_condition(A: mp.matrix) -> mp.mpf:
    # mpmath's S is a diagonal matrix in supported versions; explicitly normalize shape.
    U, S, V = mp.svd(A, full_matrices=False)
    m, n = A.rows, A.cols
    k = min(m, n)
    vals = []
    if hasattr(S, "rows") and hasattr(S, "cols"):
        if S.rows == k and S.cols == k:
            vals = [abs(S[i, i]) for i in range(k)]
        elif S.rows == k and S.cols == 1:
            vals = [abs(S[i, 0]) for i in range(k)]
        else:
            raise RuntimeError(f"Unexpected mpmath SVD singular-value shape: {S.rows}x{S.cols}")
    else:
        vals = [abs(S[i]) for i in range(k)]
    if len(vals) != k or not vals or max(vals) == 0:
        raise RuntimeError("SVD returned invalid singular values.")
    smax, smin = max(vals), min(vals)
    rtol = max(m, n) * mp.power(10, -(mp.mp.dps - 10))
    if smin <= rtol * smax:
        raise RuntimeError(f"SVD rank-deficient design: sigma_min={smin}, relative threshold={rtol*smax}")
    return smax / smin


def qr_fit(A: mp.matrix, b: mp.matrix):
    # Explicit skinny QR ensures Q is N x p and R is p x p for N >= p.
    Q, R = mp.qr(A, mode="skinny")
    if Q.rows != A.rows or Q.cols != A.cols or R.rows != A.cols or R.cols != A.cols:
        raise RuntimeError(f"Unexpected QR shapes: A={A.rows}x{A.cols}, Q={Q.rows}x{Q.cols}, R={R.rows}x{R.cols}")
    diag = [abs(R[i, i]) for i in range(R.rows)]
    maxdiag = max(diag)
    tol = max(A.rows, A.cols) * mp.power(10, -(mp.mp.dps - 10)) * maxdiag
    if maxdiag == 0 or any(x <= tol for x in diag):
        raise RuntimeError(f"QR rank check failed: diagonal={diag}, threshold={tol}")
    beta = mp.lu_solve(R, Q.T * b)
    residual = b - A * beta
    return beta, R, residual


def se_heuristic(R: mp.matrix, residual: mp.matrix, dof: int, scales: list[mp.mpf]):
    if dof <= 0:
        return None
    s2 = sum(residual[i, 0] ** 2 for i in range(residual.rows)) / dof
    Rinv = R ** -1
    cov = s2 * (Rinv * Rinv.T)
    return [mp.sqrt(max(mp.mpf(0), cov[i, i])) * scales[i] for i in range(R.rows)]


def fit_model(g, tau, model: str):
    N = len(g); dof = N - 3
    z = [x / G0 for x in g]
    if model == "I":
        y = [(tau[i] - TAU0) / g[i] for i in range(N)]
        A = mp.matrix([[1, z[i], z[i]**2] for i in range(N)])
        scales = [mp.mpf(1), 1/G0, 1/(G0**2)]
    else:
        y = [tau[i] - TAU0 for i in range(N)]
        A = mp.matrix([[z[i], z[i]**2, z[i]**3] for i in range(N)])
        scales = [1/G0, 1/(G0**2), 1/(G0**3)]
    b = mp.matrix(y)
    cond = svd_condition(A)
    beta_z, R, residual = qr_fit(A, b)
    physical = [beta_z[i, 0] * scales[i] for i in range(3)]
    l2 = mp.sqrt(sum(residual[i, 0]**2 for i in range(N)))
    linf = max(abs(residual[i, 0]) for i in range(N))
    se = se_heuristic(R, residual, dof, scales)
    return {"coef": physical, "cond": cond, "residuals": [residual[i, 0] for i in range(N)], "l2": l2, "linf": linf, "dof": dof, "se": se}


def status_line(label, passed):
    print(f"{label}: {'PASS' if passed else 'FAIL'}")
    return passed


def main() -> int:
    try:
        data, digest, records = parse_fixture()
    except Exception as e:
        print(f"GATE 3 INGESTION FAILURE (FAIL-CLOSED): {e}", file=sys.stderr)
        return 2
    print("GATE 3 HIGH-PRECISION REGRESSION AUDIT")
    print(f"Fixture: {FIXTURE.relative_to(ROOT)}")
    print(f"SHA-256: {digest}")
    print(f"mpmath={data['mpmath_version']}; working={data['working_precision_digits']} dps; confirmation={data['confirmation_precision_digits']} dps")
    print(f"HP solver: {data['solver']}")
    print(f"binary64 solver: {data['binary64_solver']}")
    print(f"tau0={mp.nstr(TAU0, 30)}; analytic a1={mp.nstr(A1, 30)}; Class-C a2 reference={A2_REF}")
    gs = [mp.mpf(str(r[0])) for r in records]
    taus = [mp.mpf(str(r[2])) for r in records]
    windows = {"full_N5": [0,1,2,3,4], "core_N4": [0,1,2,3], "base_N3": [0,1,2]}
    L1, L2 = {}, {}
    for name, idx in windows.items():
        a = fit_model([gs[i] for i in idx], [taus[i] for i in idx], "I")
        b = fit_model([gs[i] for i in idx], [taus[i] for i in idx], "II")
        L1[name], L2[name] = a, b
        c0,c1,c2 = a["coef"]; d1,d2,d3 = b["coef"]
        print(f"\n[{name}] c0={mp.nstr(c0,15)} c1={mp.nstr(c1,12)} c2={mp.nstr(c2,12)}")
        print(f"         d1={mp.nstr(d1,15)} d2={mp.nstr(d2,12)} d3={mp.nstr(d3,12)}")
        print(f"         cond(I)={mp.nstr(a['cond'],7)} cond(II)={mp.nstr(b['cond'],7)}")
        print(f"         residual L2/Linf I={mp.nstr(a['l2'],6)}/{mp.nstr(a['linf'],6)}; II={mp.nstr(b['l2'],6)}/{mp.nstr(b['linf'],6)}")
        print(f"         residual vectors I={[mp.nstr(x,5) for x in a['residuals']]}")
        print(f"         residual vectors II={[mp.nstr(x,5) for x in b['residuals']]}")
        if a["dof"] == 0:
            print("         OLS covariance/SE: N/A (zero residual DOF; exact interpolation, no residual variance estimate)")
        else:
            print(f"         residual-scale SE heuristic I={[mp.nstr(x,4) for x in a['se']]}")
            print(f"         residual-scale SE heuristic II={[mp.nstr(x,4) for x in b['se']]}")
            print("         Caution: deterministic residual-scale heuristic, not empirical sampling uncertainty.")

    tests = []
    for name in windows:
        c0,c1,c2 = L1[name]["coef"]; d1,d2,d3 = L2[name]["coef"]
        tests.append(status_line(f"Slope recovery {name}", abs(c0-A1)<=mp.mpf('5e-6') and abs(d1-A1)<=mp.mpf('5e-6')))
        tests.append(status_line(f"Cross-model curvature {name}", abs(c1-d2)<=mp.mpf('0.05')))
        tests.append(status_line(f"Class-C curvature reference {name}", abs(c1-A2_REF)<=mp.mpf('0.02')))
    def stability(label, field, ledger):
        vals = [ledger[n]["coef"][field] for n in windows]
        ref = vals[0]
        if abs(ref) <= mp.mpf('1e-5'):
            print(f"Third-order stability {label}: NOT EVALUABLE (full-window reference near zero)")
            return False
        ok_all = True
        for name, val in zip(windows, vals):
            same_sign = val*ref > 0
            rel = abs(val-ref)/abs(ref)
            ok = same_sign and rel <= mp.mpf('0.10')
            print(f"Third-order stability {label}/{name}: {'PASS' if ok else 'FAIL'}; sign_consistent={same_sign}; deviation={mp.nstr(100*rel,5)}%")
            ok_all &= ok
        return ok_all
    tests.append(stability("c2 (Model I)", 2, L1))
    tests.append(stability("d3 (Model II)", 2, L2))
    passed = all(tests)
    print("\na3 designation: TENTATIVE / UNCONFIRMED regardless of numerical stability outcome.")
    print("OLS covariance/SE values are residual-scale diagnostics only; roots are deterministic, not random samples.")
    print(f"OVERALL GATE 3: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())
