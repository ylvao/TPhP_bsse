#!/usr/bin/env python3
"""
D2 analysis of the M-P precision pilot (docs/paper1-project.md, section 9).

    python3 scripts/parse_mrchem.py M-P
    python3 scripts/analyse_M-P.py [--cmap NAME]

Test quantities (decision M-P-7), kcal/mol:
    D_e(AB -> A + B) = E(A) + E(B) - E(AB)       for the 4 complexes of O-CP
    E_int(Ni-3CO-PH3) = E(AB) - E(A@AB) - E(B@AB) from the frozen safeguard
Criterion (plan D.5): |dE(prec) - dE(1e-8)| < 0.1 kcal/mol for all five;
the loosest passing level is the D2 production precision.

Writes results/tables/M-P_precision.csv and results/figures/M-P_SI-F1.png.
"""
import argparse
import csv
import importlib
from common import ROOT

_cp = importlib.import_module("make_O-CP")
_mp = importlib.import_module("make_M-P")
HARTREE2KCAL = 627.5094740631
THRESHOLD = 0.1                                       # kcal/mol (plan D.5)
REF = _mp.LEVELS[-1]                                  # 1e-8


def load():
    E = {}
    with open(ROOT / "results" / "energies" / "M-P.csv") as fh:
        for r in csv.DictReader(fh):
            if r["success"] == "True" and r["converged"] == "True" and r["xc_ids_ok"] == "True":
                E[(r["prec"], r["species"])] = float(r["E_tot_Eh"])
    return E


def quantities():
    """name -> list of (coefficient, species): dE = sum(c * E)."""
    q = {}
    for cplx, (fa, fb) in _cp.COMPLEXES.items():
        q[f"D_e {cplx}"] = [(1, fa), (1, fb), (-1, cplx)]
    q["E_int Ni-3CO-PH3"] = [(1, "Ni-3CO-PH3"), (-1, "Ni-3CO@Ni-3CO-PH3"),
                             (-1, "PH3@Ni-3CO-PH3")]
    return q


def analyse(E):
    rows = []
    for name, terms in quantities().items():
        val = {}
        for lev in _mp.LEVELS:
            if all((lev, s) in E for _, s in terms):
                val[lev] = sum(c * E[(lev, s)] for c, s in terms) * HARTREE2KCAL
        for lev, v in val.items():
            dev = v - val[REF] if REF in val else None
            rows.append({"quantity": name, "prec": lev, "dE": v, "dev_vs_1e-8": dev,
                         "pass": None if dev is None else abs(dev) < THRESHOLD})
    return rows


def production_level(rows):
    """Loosest level such that it and every tighter level pass for all quantities.
    No decision unless every level is complete (no level is ever skipped)."""
    n_q = len(quantities())
    levels = _mp.LEVELS[:-1]
    status = {}
    for lev in levels:
        at = [r for r in rows if r["prec"] == lev and r["pass"] is not None]
        if len(at) < n_q:
            return None
        status[lev] = all(r["pass"] for r in at)
    for i, lev in enumerate(levels):
        if all(status[l] for l in levels[i:]):
            return lev
    return None


def write_table(rows):
    dest = ROOT / "results" / "tables" / "M-P_precision.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["quantity", "prec", "dE_kcal", "dev_vs_1e-8_kcal", "pass"])
        for r in rows:
            w.writerow([r["quantity"], r["prec"], f"{r['dE']:.4f}",
                        "" if r["dev_vs_1e-8"] is None else f"{r['dev_vs_1e-8']:.4f}",
                        "" if r["pass"] is None else r["pass"]])
    print(f"Wrote {dest} ({len(rows)} rows)")
    for r in rows:
        dev = "   n/a  " if r["dev_vs_1e-8"] is None else f"{r['dev_vs_1e-8']:+8.4f}"
        print(f"  {r['quantity']:22s} {r['prec']:5s} {r['dE']:10.4f}  dev {dev}  "
              f"{'' if r['pass'] is None else ('PASS' if r['pass'] else 'FAIL')}")


def plot(rows, cmap_name):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    analyse_bsse = importlib.import_module("analyse_bsse")
    names = list(quantities())
    colors = dict(zip(names, analyse_bsse.complex_colors(cmap_name, len(names))))
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    for name in names:
        pts = [(float(r["prec"]), abs(r["dev_vs_1e-8"])) for r in rows
               if r["quantity"] == name and r["dev_vs_1e-8"] is not None and r["prec"] != REF]
        if pts:
            xs, ys = zip(*sorted(pts))
            ax.plot(xs, ys, marker="o", lw=2, ms=7, label=name, color=colors[name])
    ax.axhline(THRESHOLD, color="0.3", ls="--", lw=1)
    ax.text(ax.get_xlim()[1] if ax.lines else 1e-5, THRESHOLD, f" {THRESHOLD} kcal/mol",
            va="bottom", ha="right", fontsize=8, color="0.3")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.invert_xaxis()                                  # looser -> tighter, left to right
    ax.set_xlabel("world_prec")
    ax.set_ylabel(r"|$\Delta E$(prec) $-$ $\Delta E$(10$^{-8}$)| (kcal/mol)")
    ax.grid(True, which="both", color="0.85", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.legend(loc="center right", fontsize=8, title="Quantity")
    fig.tight_layout(rect=(0, 0, 0.68, 1))
    dest = ROOT / "results" / "figures" / "M-P_SI-F1.png"
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=200, bbox_inches="tight")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="D2 analysis of the M-P precision pilot")
    ap.add_argument("--cmap", default="tab10", help="matplotlib colormap for the quantities")
    args = ap.parse_args()
    rows = analyse(load())
    write_table(rows)
    lev = production_level(rows)
    print(f"D2: loosest passing level = {lev}" if lev else
          "D2: no level below 1e-8 passes yet (or data incomplete)")
    if rows:
        plot(rows, args.cmap)
