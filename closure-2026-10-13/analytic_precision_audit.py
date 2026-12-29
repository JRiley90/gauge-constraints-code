"""Independent arbitrary-precision recomputation of the Class A|D C3/a1 values.

Reads the canonical graph bases, computes mask multiplicities, then evaluates the
published C3 functional at the exact algebraic crossing parameter using mpmath.
Writes a draft audit result only; it never modifies frozen fixtures or hashes.
"""
from __future__ import annotations
import hashlib, json
from collections import Counter
from pathlib import Path
import mpmath as mp
from graph_data import BASES, EDGES

ROOT = Path(__file__).resolve().parents[1]
mp.mp.dps = 80

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def popcount(x: int) -> int:
    return x.bit_count()

def mask_multiplicities(name: str) -> dict[int, int]:
    n = len(EDGES[name])
    counts = Counter(sum(1 << i for i, cycle in enumerate(BASES[name]) if edge in cycle)
                     for edge in range(n))
    counts.pop(0, None)
    return dict(counts)

def c3(name: str, tau: mp.mpf) -> mp.mpf:
    multiplicities = mask_multiplicities(name)
    a = {mask: mp.mpf(m) * mp.exp(-tau * (m - 1))
         for mask, m in multiplicities.items()}
    total = mp.mpf("0")
    for u in a:
        for w in a:
            r = u ^ w
            if r in a:
                total += a[u] * a[w] * a[r] / (popcount(u) * popcount(r))
    return total

def main() -> None:
    u_c = (mp.sqrt(226) - 8) / 18
    tau_c = -mp.log(u_c) / 2
    c2_prime = -16 * u_c - 36 * u_c**2
    c3_t10 = c3("T10", tau_c)
    c3_p5 = c3("P5", mp.mpf("0"))
    delta_c3 = c3_t10 - c3_p5
    a1 = -delta_c3 / c2_prime
    result = {
        "method": "80-decimal-digit mpmath recomputation from graph_data.py cycle bases; independent of rounded canonical_values.json analytic entries",
        "mpmath_version": mp.__version__,
        "precision_digits": mp.mp.dps,
        "u_c": mp.nstr(u_c, 70),
        "tau_c2": mp.nstr(tau_c, 70),
        "C2prime": mp.nstr(c2_prime, 70),
        "C3_T10_tauc": mp.nstr(c3_t10, 70),
        "C3_P5": mp.nstr(c3_p5, 70),
        "dC3": mp.nstr(delta_c3, 70),
        "a1": mp.nstr(a1, 70),
        "settled_display_dC3": "-3.636611744391255",
        "settled_display_a1": "-0.30954679241997721",
        "source_hashes": {
            "src/graph_data.py": sha256(ROOT / "src/graph_data.py"),
            "src/canonical_compute.py": sha256(ROOT / "src/canonical_compute.py"),
            "fixtures/canonical_values.json": sha256(ROOT / "fixtures/canonical_values.json"),
        },
        "limitations": [
            "Arbitrary-precision floating-point computation, not interval arithmetic.",
            "This draft audit does not edit the frozen fixture or claim manifest.",
            "Display strings are rounded to the settled presentation precision; full values are retained above."
        ]
    }
    out = ROOT / "draft_artifacts" / "analytic_precision_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"WROTE: {out.relative_to(ROOT)} sha256={sha256(out)}")

if __name__ == "__main__":
    main()
