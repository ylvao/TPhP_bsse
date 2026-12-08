#!/usr/bin/env python3
"""
O-CP (covers O-L): Boys-Bernardi counterpoise basis-set ladder, Phase A.

For every complex in COMPLEXES and every basis in LADDER, one 7-step ORCA
compound job in orca/O-CP/<basis>/<complex>/ (template:
old_project/orca/opt1_bp86_pet3/bbcp/bbcp_def2qzvp.inp):

  %id  <A>, <B>                    relaxed fragments        geom/opt
  %id  <AB>                        complex                  geom/opt
  %id  <A>@<AB>, <B>@<AB>          frozen, own basis        geom/frozen
  %id  <A>@<AB>_ghost, ..._ghost   frozen, complex basis    geom/ghost

Settings: scripts/common.py SP_KEYWORDS (LibXC PBE, NoRI, DefGrid3,
VeryTightSCF, no dispersion); %loc on all non-ghost steps. gCP postponed.

Usage:
    python scripts/make_O-CP.py            # writes geometries + inputs
    sh orca/O-CP/submit_all.sh             # submits jobs that have no .out yet
"""
import os
from common import (GEOM, ORCA_ROOT, SP_KEYWORDS, LOC_BLOCK, pal_block,
                    basis_dir, write_runscript)
from geomtools import read_xyz, write_xyz, split_phosphine, composition

# complex: (fragment A = rest, fragment B = leaving phosphine)
COMPLEXES = {
    "Ni-3CO-PH3":   ("Ni-3CO",      "PH3"),
    "Ni-3CO-PMe3":  ("Ni-3CO",      "PMe3"),
    "Ni-2CO-2PH3":  ("Ni-2CO-PH3",  "PH3"),
    "Ni-2CO-2PMe3": ("Ni-2CO-PMe3", "PMe3"),
}
# basis families in plot order (panels in analyse_bsse.py / compare_orca_mrchem.py)
FAMILIES = [("def2",        ["def2-SVP", "def2-TZVP", "def2-TZVPP", "def2-QZVPP"]),
            ("cc-pVnZ",     ["cc-pVDZ", "cc-pVTZ", "cc-pVQZ"]),
            ("aug-cc-pVnZ", ["aug-cc-pVDZ", "aug-cc-pVTZ", "aug-cc-pVQZ"]),
            ("pcseg",       ["pcseg-1", "pcseg-2", "pcseg-3"])]
LADDER = [b for _, bases in FAMILIES for b in bases]
CHARGE, MULT = 0, 1
WALLTIME = "0-02:00:00"
# diffuse QZ is much larger (cc-pVQZ Ni-2CO-2PMe3 took 58 min with 1515 functions)
WALLTIME_BASIS = {"aug-cc-pVTZ": "0-06:00:00", "aug-cc-pVQZ": "0-24:00:00"}


def cut_fragments(cplx, fa, fb):
    """Write frozen + ghost xyz for both fragments; return dict of paths."""
    atoms = read_xyz(GEOM / "opt" / f"{cplx}.xyz")
    rest, lig, info = split_phosphine(atoms)
    paths = {}
    for frag, idx in ((fa, rest), (fb, lig)):
        sub = [atoms[i] for i in idx]
        ref = composition(read_xyz(GEOM / "opt" / f"{frag}.xyz"))
        if composition(sub) != ref:
            raise SystemExit(f"{frag}@{cplx}: composition {dict(composition(sub))} "
                             f"!= relaxed {frag} {dict(ref)}")
        tag = f"{frag}@{cplx}"
        src = f"cut from geom/opt/{cplx}.xyz; leaving P = atom {info['P_index']} " \
              f"(Ni-P {info['M-P']}, tie={info['tie']})"
        frozen = GEOM / "frozen" / f"{tag}.xyz"
        ghost = GEOM / "ghost" / f"{tag}_ghost.xyz"
        write_xyz(frozen, sub, f"{tag} frozen; {src}")
        ghosts = frozenset(set(range(len(atoms))) - set(idx))
        write_xyz(ghost, atoms, f"{tag} in {cplx} basis (ghost = 'El :'); {src}", ghost=ghosts)
        paths[tag] = frozen
        paths[tag + "_ghost"] = ghost
    print(f"{cplx}: leaving P = atom {info['P_index']}, Ni-P = {info['M-P']}, tie = {info['tie']}")
    return paths


def step(basis, sid, xyz, jobdir, loc=True):
    rel = os.path.relpath(xyz, jobdir)
    lines = ["New_Step", f"  {SP_KEYWORDS.format(basis=basis)}", f'  %id "{sid}"']
    if loc:
        lines += ["  " + l for l in LOC_BLOCK.splitlines()]
    lines += [f"  *xyzfile {CHARGE} {MULT} {rel}", "Step_End", ""]
    return "\n".join(lines)


def main():
    jobs = []
    for cplx, (fa, fb) in COMPLEXES.items():
        geo = cut_fragments(cplx, fa, fb)
        for basis in LADDER:
            jobdir = ORCA_ROOT / "O-CP" / basis_dir(basis) / cplx
            name = f"{cplx}_{basis_dir(basis)}"
            if (jobdir / f"{name}.inp").exists():
                print(f"  skip {jobdir} (input exists)")
                continue
            jobdir.mkdir(parents=True, exist_ok=True)
            opt = GEOM / "opt"
            body = [
                f"# O-CP: Boys-Bernardi CP, {cplx} -> {fa} + {fb}, {basis}",
                f"# LibXC PBE, RI off, DefGrid3, VeryTightSCF, no dispersion; %loc except ghost steps",
                pal_block(), "", "%Compound", "",
                "# ---- relaxed fragments",
                step(basis, fa, opt / f"{fa}.xyz", jobdir),
                step(basis, fb, opt / f"{fb}.xyz", jobdir),
                "# ---- complex",
                step(basis, cplx, opt / f"{cplx}.xyz", jobdir),
                "# ---- frozen fragments, own basis",
                step(basis, f"{fa}@{cplx}", geo[f"{fa}@{cplx}"], jobdir),
                step(basis, f"{fb}@{cplx}", geo[f"{fb}@{cplx}"], jobdir),
                "# ---- frozen fragments, complex basis (ghost atoms)",
                step(basis, f"{fa}@{cplx}_ghost", geo[f"{fa}@{cplx}_ghost"], jobdir, loc=False),
                step(basis, f"{fb}@{cplx}_ghost", geo[f"{fb}@{cplx}_ghost"], jobdir, loc=False),
                "End", "",
            ]
            (jobdir / f"{name}.inp").write_text("\n".join(body))
            jobs.append(write_runscript(jobdir, f"{name}.inp",
                                        job_name=f"CP_{cplx}_{basis_dir(basis)}",
                                        walltime=WALLTIME_BASIS.get(basis, WALLTIME)))

    submit = ORCA_ROOT / "O-CP" / "submit_all.sh"
    submit.write_text(f"""#!/bin/sh
# Submit every O-CP job that has no ORCA output yet.
for run in {ORCA_ROOT / 'O-CP'}/*/*/run_*.sh; do
    d=$(dirname "$run"); b=$(basename "$run" .sh); b=${{b#run_}}
    if [ -f "$d/$b.out" ]; then echo "skip $b (output exists)"; continue; fi
    sbatch "$run"
done
""")
    submit.chmod(0o755)
    print(f"Wrote {len(jobs)} jobs; submit with: sh {submit}")


if __name__ == "__main__":
    main()
