#!/usr/bin/env python3
"""Render Figures 9 and 10 from repository fixtures, never from transcribed roots.

Run from repository root after installing requirements. Outputs PDF and 300-dpi PNGs.
The renderer validates fixture hashes against SHA256SUMS and fails closed on missing or
inconsistent inputs. A successful render is NOT a visual PDF audit; inspect both PDFs.
"""
from __future__ import annotations
import hashlib, json, sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "fixtures"
SUMS = ROOT / "SHA256SUMS"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def verified_json(relpath: str):
    path = ROOT / relpath
    if not path.is_file():
        raise RuntimeError(f"Required artifact missing: {relpath}")
    if not SUMS.is_file():
        raise RuntimeError("SHA256SUMS is missing; cannot validate renderer inputs.")
    expected = None
    for line in SUMS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            digest, name = line.split("  ", 1)
        except ValueError as e:
            raise RuntimeError(f"Malformed SHA256SUMS line: {line!r}") from e
        if name == relpath:
            expected = digest.lower()
            break
    actual = sha256(path)
    if expected is None or expected != actual:
        raise RuntimeError(f"SHA256SUMS verification failed for {relpath}: expected={expected}, actual={actual}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)
    except Exception as e:
        raise RuntimeError(f"Could not parse {relpath}: {e}") from e
    print(f"INPUT VERIFIED: {relpath} sha256={actual}")
    return data


def validate_ladder(cv, ladder):
    if not isinstance(ladder, dict) or not isinstance(ladder.get("rows"), list):
        raise RuntimeError("ladder_highprecision.json must have top-level rows[]")
    for key in ("mpmath_version", "working_precision_digits", "confirmation_precision_digits", "solver", "binary64_solver"):
        if key not in ladder:
            raise RuntimeError(f"High-precision ladder missing provenance field {key!r}")
    if type(ladder["working_precision_digits"]) is not int or ladder["working_precision_digits"] < 40:
        raise RuntimeError("High-precision ladder working precision is below 40 digits")
    if type(ladder["confirmation_precision_digits"]) is not int or ladder["confirmation_precision_digits"] < 60:
        raise RuntimeError("High-precision ladder confirmation precision is below 60 digits")
    if "ladder_binary64_canonical" not in cv:
        raise RuntimeError("canonical_values.json lacks ladder_binary64_canonical")
    by_g = {}
    for row in ladder["rows"]:
        for k in ("g", "tau_c_hp40", "tau_c_hp60", "tau_c_binary64_canonical"):
            if k not in row:
                raise RuntimeError(f"High-precision ladder row lacks {k}: {row}")
        g = Decimal(str(row["g"]))
        hp40, hp60 = Decimal(str(row["tau_c_hp40"])), Decimal(str(row["tau_c_hp60"]))
        b64_row = Decimal(str(row["tau_c_binary64_canonical"]))
        # Cross-check row's binary64 value against the canonical_values source.
        cv_keys = [str(k) for k in cv["ladder_binary64_canonical"].keys()]
        matching = next((k for k in cv_keys if Decimal(k) == g), None)
        if matching is None:
            raise RuntimeError(f"No canonical_values binary64 root for g={g}")
        b64_cv = Decimal(str(cv["ladder_binary64_canonical"][matching]))
        if b64_cv != b64_row:
            raise RuntimeError(f"Binary64 root mismatch at g={g}: ladder={b64_row}, canonical_values={b64_cv}")
        if abs(hp40-hp60) > Decimal("1e-20"):
            raise RuntimeError(f"HP40/HP60 root disagreement at g={g}: {hp40-hp60}")
        if not all(x.is_finite() for x in (g,hp40,hp60,b64_row)):
            raise RuntimeError(f"Non-finite ladder value at g={g}")
        by_g[g] = {"hp40": hp40, "hp60": hp60, "b64": b64_row, "delta": b64_row-hp40}
    required = {Decimal(x) for x in ("0.0001", "0.0002", "0.0005", "0.001", "0.002")}
    if set(by_g) != required:
        raise RuntimeError(f"Ladder coupling set mismatch: {sorted(by_g)}")
    return by_g


def render_figure_9(cv, rung1):
    canonical = cv.get("rung1")
    energies = rung1.get("energies")
    if not isinstance(canonical, dict) or not isinstance(energies, dict):
        raise RuntimeError("Unexpected rung1 fixture schema")
    # The frozen canonical_values fixture records the Rung-1 benchmark trio only.
    # T10/P5 are sourced from rung1_fixtures.json (CLM-016), not invented in canonical_values.
    for key in ("T8", "Q3", "W8"):
        if key not in canonical or key not in energies:
            raise RuntimeError(f"Missing canonical/reproduced energy for {key}")
        ec, ef = Decimal(str(canonical[key]["E0"])), Decimal(str(energies[key]["E0"]))
        if abs(ec-ef) > Decimal("1e-10"):
            raise RuntimeError(f"Canonical/reproduced energy mismatch for {key}: {ec} vs {ef}")
    for key in ("T10", "P5"):
        if key not in energies or "E0" not in energies[key]:
            raise RuntimeError(f"Missing CLM-016 microscopic energy for {key} in rung1_fixtures.json")

    fig, axes = plt.subplots(1, 2, figsize=(14.2, 6.4), constrained_layout=True)
    fig.patch.set_facecolor("white")
    groups = [
        (axes[0], ["W8", "Q3", "T8"], ["#64748B", "#0D9488", "#0284C7"],
         r"8-vertex sector: $E_0(T_8)<E_0(Q_3)<E_0(W_8)$", r"$|V|=8, |E|=12, \beta_1=5;\ \dim\mathcal{H}_{\mathrm{edge}}=2^{12}=4096$"),
        (axes[1], ["P5", "T10"], ["#0D9488", "#0284C7"],
         r"10-vertex sector: $E_0(T_{10})<E_0(P_5)$", r"$|V|=10, |E|=15, \beta_1=6;\ \dim\mathcal{H}_{\mathrm{edge}}=2^{15}=32768$"),
    ]
    display_names = {"T8": r"$T_8$", "Q3": r"$Q_3$", "W8": r"$W_8$", "T10": r"$T_{10}$", "P5": r"$P_5$"}
    for ax, names, colors, title, subtitle in groups:
        vals = [float(Decimal(str((canonical if n in canonical else energies)[n]["E0"]))) for n in names]
        baseline = min(vals) - 0.002
        widths = [v-baseline for v in vals]
        y = list(range(len(names)))
        ax.barh(y, widths, left=baseline, color=colors, edgecolor="#0F172A", linewidth=0.9, height=0.46)
        ax.scatter(vals, y, color="#0F172A", s=24, zorder=3)
        for yi, value in zip(y, vals):
            ax.text(value+0.00025, yi, f"{value:.8f}", va="center", fontsize=8.4, family="monospace")
        ax.set_yticks(y, labels=[display_names[n] for n in names])
        ax.set_xlim(baseline, max(vals)+0.0027)
        ax.set_xlabel(r"Microscopic ground-state energy $E_0$", fontsize=9)
        ax.set_title(title+"\n"+subtitle, loc="left", fontsize=10.1, pad=12)
        ax.grid(axis="x", alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Unconstrained Microscopic Benchmark (Class B)", fontsize=14, fontweight="bold")
    fig.text(0.5, -0.02,
        "Diagonalization is on the full unprojected edge-qubit spaces. The stated ordering is conditional on the canonical fixtures; it does not select Q3.\n"
        "Sector crossings belong to the independently defined effective model under Class D attenuation, not to this microscopic spectrum.",
        ha="center", va="top", fontsize=8.2, color="#78350F")
    out_dir = ROOT / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext, kwargs in (("pdf", {}), ("png", {"dpi":300})):
        out = out_dir / f"Figure_9_Unconstrained_Microscopic_Benchmark.{ext}"
        fig.savefig(out, bbox_inches="tight", facecolor="white", **kwargs)
        print(f"RENDERED: {out.relative_to(ROOT)}")
    plt.close(fig)


def render_figure_10(cv, rung1, ladder, ladder_values):
    analytic = cv.get("analytic", {})
    if not all(k in analytic for k in ("u_c", "tau_c2", "a1", "C2prime", "dC3")):
        raise RuntimeError("canonical_values.json lacks required analytic values")
    energies = rung1["energies"]
    fig = plt.figure(figsize=(15.5, 10.8), facecolor="white")
    fig.text(0.04, 0.965, "Evidence Architecture and Epistemic Scope", fontsize=17, fontweight="bold", color="#0F172A")
    fig.text(0.04, 0.938, "Analytic identities, canonical computations, finite-window diagnostics, and phenomenological assumptions remain distinct", fontsize=9.5, color="#475569")

    cards = [
        (0.04, 0.525, 0.445, 0.36, "CLASS A", "ANALYTIC IDENTITIES / REDUCTIONS", "#F0F9FF", "#0284C7", [
            r"Gauss projection: $P_G Z_e P_G=0$; $[X_e,P_G]=0$.",
            r"Physical dimension: $2^{|E|-(|V|-1)}=2^{\beta_1}$.",
            r"Logical masks and multiplicities follow the specified binary cycle-space map.",
            rf"Conditional crossing: $u_c={float(Decimal(str(analytic['u_c']))):.12f}$; $\tau_c^{{(2)}}={float(Decimal(str(analytic['tau_c2']))):.9f}$.",
            rf"$a_1=-\Delta\mathcal{{C}}_3/\mathcal{{C}}_2'={Decimal(str(analytic['a1'])):.17f}$ (Class A|D).",
        ]),
        (0.515, 0.525, 0.445, 0.36, "CLASS D", "PHENOMENOLOGICAL EFFECTIVE MODEL", "#FDF4FF", "#A855F7", [
            r"$H_A(\tau)$ is an independently introduced effective model.",
            r"$a(v,\tau)=m(v)e^{-\tau[m(v)-1]}$ is postulated.",
            "The attenuation factor is not derived from microscopic dynamics, Gauss constraints, or topology.",
            "Crossings depend on the specified cycle basis and effective-model assumptions.",
        ]),
        (0.04, 0.135, 0.445, 0.36, "CLASS B", "CANONICAL COMPUTATIONS", "#F8FAFC", "#3B82F6", [
            rf"$E_0(T_8)={float(Decimal(str(energies['T8']['E0']))):.8f}$; $E_0(Q_3)={float(Decimal(str(energies['Q3']['E0']))):.8f}$.",
            rf"$E_0(W_8)={float(Decimal(str(energies['W8']['E0']))):.8f}$; stated order does not select $Q_3$.",
            rf"$E_0(T_{{10}})={float(Decimal(str(energies['T10']['E0']))):.5f}<E_0(P_5)={float(Decimal(str(energies['P5']['E0']))):.5f}$.",
            "Ladder differences below are calculated from stored HP roots, not rounded display labels.",
        ]),
        (0.515, 0.135, 0.445, 0.36, "CLASS C", "FINITE-WINDOW DIAGNOSTICS", "#FFFBEB", "#D97706", [
            r"Curvature extrapolation $\hat a_2\approx-8.404$ is empirical, not an asymptotic theorem.",
            r"$\delta\tau\sim\delta E/(g^2|\mathcal{C}_2'|)$ is an error-amplification heuristic, not a stochastic model or bound.",
            "Basis-sampling evidence is empirical and cannot establish general basis invariance.",
            "Deterministic root fits and residual scales do not constitute sampling uncertainty.",
        ]),
    ]
    for x,y,w,h,cls,title,face,edge,lines in cards:
        fig.patches.append(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.008,rounding_size=0.012",transform=fig.transFigure,facecolor=face,edgecolor=edge,linewidth=1.3))
        fig.text(x+0.018,y+h-0.035,cls,fontsize=8.2,fontweight="bold",color=edge)
        fig.text(x+0.083,y+h-0.035,title,fontsize=9.0,fontweight="bold",color=edge)
        yy=y+h-0.078
        for line in lines:
            fig.text(x+0.018,yy,"• "+line,fontsize=7.7,color="#0F172A",va="top",wrap=True)
            yy-=0.050

    # Precision ladder strip. Deltas use the full decimal strings in the verified artifact.
    g_order = [Decimal(x) for x in ("0.002", "0.001", "0.0005", "0.0002", "0.0001")]
    clm = {Decimal("0.002"):"CLM-007", Decimal("0.001"):"CLM-008", Decimal("0.0005"):"CLM-009", Decimal("0.0002"):"CLM-012", Decimal("0.0001"):"CLM-013"}
    y0 = 0.050
    fig.text(0.04, y0+0.052, r"Precision ladder: $\Delta\tau=\tau_{binary64}-\tau_{HP40}$ (binary64 minus high precision, same convention as Table 4; difference from stored fixture precision; labels rounded only for display)", fontsize=8.5, fontweight="bold", color="#334155")
    pieces=[]
    for g in g_order:
        item=ladder_values[g]
        delta=item["delta"]
        pieces.append(f"g={g}: τHP={item['hp40']:.12f}; Δτ={delta:.3E}; {clm[g]}")
    fig.text(0.04, y0+0.027, "   |   ".join(pieces[:3]), fontsize=7.5, color="#334155", va="top", wrap=True)
    fig.text(0.04, y0+0.008, "   |   ".join(pieces[3:]), fontsize=7.5, color="#334155", va="top", wrap=True)
    fig.text(0.5, 0.018,
        "Research boundary: finite-graph results under specified fixtures and effective-model assumptions; not a universal proof of emergent geometry, spacetime, or gauge-theoretic selection.",
        ha="center", fontsize=7.7, color="#475569")
    out_dir = ROOT / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext, kwargs in (("pdf", {}), ("png", {"dpi":300})):
        out = out_dir / f"Figure_10_Evidence_Architecture_Epistemic_Scope.{ext}"
        fig.savefig(out, bbox_inches="tight", facecolor="white", **kwargs)
        print(f"RENDERED: {out.relative_to(ROOT)}")
    plt.close(fig)


def main():
    cv = verified_json("fixtures/canonical_values.json")
    rung1 = verified_json("fixtures/rung1_fixtures.json")
    ladder = verified_json("fixtures/ladder_highprecision.json")
    values = validate_ladder(cv, ladder)
    render_figure_9(cv, rung1)
    render_figure_10(cv, rung1, ladder, values)
    print("RENDER COMPLETE. This is not a visual audit: inspect both PDFs at 100% and record the result separately.")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"GATE 1 RENDER FAILURE (FAIL-CLOSED): {e}", file=sys.stderr)
        raise SystemExit(2)
