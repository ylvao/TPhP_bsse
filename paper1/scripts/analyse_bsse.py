#!/usr/bin/env python3
"""
CP analysis of the O-CP ladder (docs/paper1-project.md, section 6).

    python scripts/parse_orca.py O-CP
    python scripts/analyse_bsse.py [--cmap NAME]   # any matplotlib colormap, default tab10

Reads results/energies/O-CP.csv, writes
    results/tables/O-CP_bsse.csv        (kcal/mol, per complex and basis)
    results/figures/O-CP_ladder.png     (E_int, E_int(CP), BSSE vs basis)

Definitions (A, B = fragments, AB = complex):
    E_int     = E(AB) - E(A@AB) - E(B@AB)
    E_int_CP  = E(AB) - E(A@AB_ghost) - E(B@AB_ghost)
    BSSE      = E_int_CP - E_int                      (>= 0)
    E_def     = [E(A@AB) - E(A)] + [E(B@AB) - E(B)]
    D_e       = -(E_int + E_def),  D_e_CP = -(E_int_CP + E_def)
"""
import csv
from collections import defaultdict
from common import ROOT
import importlib
_cp = importlib.import_module("make_O-CP")          # file name contains '-'
COMPLEXES, LADDER = _cp.COMPLEXES, _cp.LADDER

HARTREE2KCAL = 627.5094740631


def load():
    E = defaultdict(dict)                  # E[(basis, job)][id] = energy
    with open(ROOT / "results" / "energies" / "O-CP.csv") as fh:
        for r in csv.DictReader(fh):
            if r["status"] == "ok" and r.get("job_done") == "yes":   # skip unfinished jobs
                E[(r["basis"], r["job"])][r["id"]] = float(r["energy_Eh"])
    return E


def analyse(E):
    rows = []
    for cplx, (fa, fb) in COMPLEXES.items():
        for basis in LADDER:
            e = E.get((basis.lower(), cplx), {})
            need = [fa, fb, cplx, f"{fa}@{cplx}", f"{fb}@{cplx}",
                    f"{fa}@{cplx}_ghost", f"{fb}@{cplx}_ghost"]
            if not all(k in e for k in need):
                continue
            k = HARTREE2KCAL
            eint = (e[cplx] - e[f"{fa}@{cplx}"] - e[f"{fb}@{cplx}"]) * k
            eint_cp = (e[cplx] - e[f"{fa}@{cplx}_ghost"] - e[f"{fb}@{cplx}_ghost"]) * k
            edef = ((e[f"{fa}@{cplx}"] - e[fa]) + (e[f"{fb}@{cplx}"] - e[fb])) * k
            rows.append({"complex": cplx, "basis": basis,
                         "E_int": eint, "E_int_CP": eint_cp, "BSSE": eint_cp - eint,
                         "E_def": edef, "D_e": -(eint + edef), "D_e_CP": -(eint_cp + edef)})
    return rows


def write_table(rows):
    dest = ROOT / "results" / "tables" / "O-CP_bsse.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    keys = ["complex", "basis", "E_int", "E_int_CP", "BSSE", "E_def", "D_e", "D_e_CP"]
    with open(dest, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(keys)
        for r in rows:
            w.writerow([r["complex"], r["basis"]] + [f"{r[k]:.3f}" for k in keys[2:]])
    print(f"Wrote {dest} ({len(rows)} rows, kcal/mol)")
    for r in rows:
        print(f"  {r['complex']:13s} {r['basis']:11s} E_int {r['E_int']:8.2f}  "
              f"E_int(CP) {r['E_int_CP']:8.2f}  BSSE {r['BSSE']:6.2f}  E_def {r['E_def']:6.2f}")


def complex_colors(cmap_name, n):
    """n colours from a matplotlib colormap.
    Qualitative maps (tab10, Set1, Dark2, ...) give their first n colours;
    continuous maps (viridis, plasma, ...) are sampled evenly, skipping the
    pale ends so the lines stay visible."""
    import matplotlib.pyplot as plt
    import numpy as np
    cmap = plt.get_cmap(cmap_name)
    if hasattr(cmap, "colors") and cmap.N <= 20:            # qualitative (ListedColormap)
        return [cmap(i % cmap.N) for i in range(n)]
    return [cmap(x) for x in np.linspace(0.05, 0.85, n)]


def plot(rows, cmap_name="Set2"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = dict(zip(COMPLEXES, complex_colors(cmap_name, len(COMPLEXES))))
    families = _cp.FAMILIES
    qty = [("E_int", "E$_{int}$ (kcal/mol)"), ("E_int_CP", "E$_{int}^{CP}$ (kcal/mol)"),
           ("BSSE", "BSSE (kcal/mol)")]
    fig, axes = plt.subplots(len(qty), len(families), figsize=(3.2 * len(families) + 2, 9), sharey="row")
    for c, (fam, bases) in enumerate(families):
        for r, (key, label) in enumerate(qty):
            ax = axes[r][c]
            for cplx in COMPLEXES:
                pts = [(bases.index(x["basis"]), x[key]) for x in rows
                       if x["complex"] == cplx and x["basis"] in bases]
                if pts:
                    xs, ys = zip(*sorted(pts))
                    ax.plot(xs, ys, marker="o", label=cplx, color=colors[cplx])
            ax.grid(True, color="0.85", linewidth=0.6)
            ax.set_axisbelow(True)                    # grid behind the data
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.set_xticks(range(len(bases)))
            ax.set_xticklabels(bases, rotation=30)
            if c == 0:
                ax.set_ylabel(label)
            if r == 0:
                ax.set_title(fam)
    # one shared legend to the right of the grid, outside the axes
    handles, labels = {}, {}
    for ax in axes.flat:
        for h, l in zip(*ax.get_legend_handles_labels()):
            handles.setdefault(l, h)
    fig.legend(list(handles.values()), list(handles.keys()), loc="center right",
               fontsize=9, title="Complex")
    fig.tight_layout(rect=(0, 0, 0.85, 1))
    dest = ROOT / "results" / "figures" / "O-CP_ladder.png"
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=200, bbox_inches="tight")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="CP analysis of the O-CP ladder")
    ap.add_argument("--cmap", default="Set2",
                    help="matplotlib colormap for the complexes (e.g. tab10, Set1, Dark2, viridis)")
    args = ap.parse_args()
    rows = analyse(load())
    write_table(rows)
    if rows:
        # plot(rows, args.cmap)
        plot(rows, "plasma")
