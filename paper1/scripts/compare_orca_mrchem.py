#!/usr/bin/env python3
"""
ORCA (O-CP ladder) vs MRChem (M-P) dissociation energies.

    python3 scripts/parse_orca.py O-CP && python3 scripts/analyse_bsse.py
    python3 scripts/parse_mrchem.py M-P
    python3 scripts/compare_orca_mrchem.py [--prec 1e-8] [--cmap plasma]

MRChem has no basis set and so no BSSE: its D_e at world_prec --prec is the
basis-set-free reference. For each complex AB -> A + B (relaxed fragments):
    D_e(MRChem)  = E(A) + E(B) - E(AB)                      (M-P, --prec)
    D_e, D_e_CP  from results/tables/O-CP_bsse.csv           (analyse_bsse.py)
    err, err_CP  = D_e(ORCA) - D_e(MRChem)                   (kcal/mol)

Writes
    results/tables/ORCA-MRChem_De_<prec>.csv
    results/figures/ORCA-MRChem_De_error_<prec>.png   (signed error, +-0.1 kcal/mol band)
    results/figures/ORCA-MRChem_De_abs_<prec>.png     (D_e, MRChem as dotted lines)
Panels per basis family; colour = complex; solid/filled = uncorrected,
dashed/open = CP-corrected.
"""
import argparse
import csv
import importlib

from common import ROOT

_bsse = importlib.import_module("analyse_bsse")
_mp = importlib.import_module("analyse_M-P")
COMPLEXES, LADDER = _bsse.COMPLEXES, _bsse.LADDER
FAMILIES = importlib.import_module("make_O-CP").FAMILIES     # basis panels
BAND = 0.1                                              # kcal/mol, M-P criterion (plan D.5)


def mrchem_De(prec):
    """complex -> D_e(MRChem) in kcal/mol at world_prec prec (complexes with all 3 runs)."""
    E = _mp.load()
    out = {}
    for cplx, (fa, fb) in COMPLEXES.items():
        if all((prec, s) in E for s in (fa, fb, cplx)):
            out[cplx] = (E[(prec, fa)] + E[(prec, fb)] - E[(prec, cplx)]) * _mp.HARTREE2KCAL
        else:
            print(f"  no MRChem {prec} D_e for {cplx} (runs missing or not converged)")
    return out


def orca_De():
    with open(ROOT / "results" / "tables" / "O-CP_bsse.csv") as fh:
        return [{"complex": r["complex"], "basis": r["basis"],
                 "D_e": float(r["D_e"]), "D_e_CP": float(r["D_e_CP"])} for r in csv.DictReader(fh)]


def combine(orca, ref):
    rows = []
    for r in orca:
        m = ref.get(r["complex"])
        rows.append({**r, "D_e_MRChem": m,
                     "err": None if m is None else r["D_e"] - m,
                     "err_CP": None if m is None else r["D_e_CP"] - m})
    return rows


def write_table(rows, prec):
    dest = ROOT / "results" / "tables" / f"ORCA-MRChem_De_{prec}.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    keys = ["D_e", "D_e_CP", "D_e_MRChem", "err", "err_CP"]
    with open(dest, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["complex", "basis"] + keys)
        for r in rows:
            w.writerow([r["complex"], r["basis"]] +
                       ["" if r[k] is None else f"{r[k]:.3f}" for k in keys])
    print(f"Wrote {dest} ({len(rows)} rows, kcal/mol, MRChem world_prec {prec})")


def plot(rows, ref, prec, cmap_name, kind):
    """kind 'error': D_e(ORCA) - D_e(MRChem); kind 'abs': D_e with MRChem lines."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    colors = dict(zip(COMPLEXES, _bsse.complex_colors(cmap_name, len(COMPLEXES))))
    keys = ("err", "err_CP") if kind == "error" else ("D_e", "D_e_CP")
    fig, axes = plt.subplots(1, len(FAMILIES), figsize=(3.2 * len(FAMILIES) + 2, 4.2), sharey=True)
    for ax, (fam, bases) in zip(axes, FAMILIES):
        if kind == "error":
            ax.axhspan(-BAND, BAND, color="0.88", zorder=0, lw=0)
            ax.axhline(0, color="0.3", lw=0.8, zorder=1)
        for cplx in COMPLEXES:
            col = colors[cplx]
            for key, ls, face in ((keys[0], "-", col), (keys[1], "--", "white")):
                pts = [(bases.index(r["basis"]), r[key]) for r in rows
                       if r["complex"] == cplx and r["basis"] in bases and r[key] is not None]
                if pts:
                    xs, ys = zip(*sorted(pts))
                    ax.plot(xs, ys, ls=ls, marker="o", color=col, mfc=face, mec=col,
                            lw=1.6, ms=6, zorder=3)
            if kind == "abs" and cplx in ref:
                ax.axhline(ref[cplx], ls=":", color=col, lw=1.4, zorder=2)
        ax.grid(True, color="0.85", linewidth=0.6)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.set_xticks(range(len(bases)))
        ax.set_xticklabels(bases, rotation=30)
        ax.set_xlim(-0.3, len(bases) - 0.7)
        ax.set_title(fam)
    axes[0].set_ylabel(r"$\Delta E$(ORCA) $-$ $\Delta E$(MRChem) (kcal/mol)" if kind == "error"
                       else r"$\Delta E$ (kcal/mol)")
    # legend: complexes (colour) + line styles (meaning)
    h = [Line2D([], [], color=colors[c], lw=2.5, label=c) for c in COMPLEXES]
    h += [Line2D([], [], color="none", label=" ")]
    h += [Line2D([], [], color="0.3", ls="-", marker="o", mfc="0.3", label="ORCA, no CP"),
          Line2D([], [], color="0.3", ls="--", marker="o", mfc="white", label="ORCA, CP")]
    if kind == "error":
        h.append(matplotlib.patches.Patch(color="0.88", label=f"$\\pm${BAND} kcal/mol"))
    else:
        h.append(Line2D([], [], color="0.3", ls=":", lw=1.4, label=f"MRChem ({prec})"))
    fig.legend(handles=h, loc="center right", fontsize=9, frameon=False)
    if kind == "error":
        fig.suptitle(f"Reference: MRChem PBE, world_prec {prec}", fontsize=10)
    fig.tight_layout(rect=(0, 0, 0.87, 1))
    dest = ROOT / "results" / "figures" / f"ORCA-MRChem_De_{kind}_{prec}.png"
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {dest}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="ORCA vs MRChem D_e (BSSE comparison)")
    ap.add_argument("--prec", default="1e-8", choices=_mp._mp.LEVELS,
                    help="MRChem world_prec used as reference (default 1e-8)")
    ap.add_argument("--cmap", default="plasma",
                    help="matplotlib colormap for the complexes (as analyse_bsse.py)")
    args = ap.parse_args()
    ref = mrchem_De(args.prec)
    rows = combine(orca_De(), ref)
    write_table(rows, args.prec)
    for kind in ("error", "abs"):
        if kind == "error" and not ref:
            print(f"  no MRChem {args.prec} reference yet: error figure not written")
            continue
        # plot(rows, ref, "1e-6", args.cmap, kind)
        plot(rows, ref, args.prec, args.cmap, kind)
