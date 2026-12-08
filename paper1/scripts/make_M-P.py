#!/usr/bin/env python3
"""
M-P: MRChem precision pilot, Phase A (docs/paper1-project.md, section 9).

One MRChem PBE (Libxc) single point per species and world_prec, in
mrchem/M-P/<prec>/<species>/ (decision M-P-2):

  relaxed species (9)   geom/opt/<species>.xyz
  frozen safeguard (2)  geom/frozen/{Ni-3CO,PH3}@Ni-3CO-PH3.xyz
  levels                1e-5, 1e-6, 1e-7, 1e-8

Initial guess (decision M-P-3, revised M-P-3b): every level uses a gto guess
from the localized PBE/def2-TZVP orbitals of the O-CP job that contains the
same species (<job>_Compound_<N>.loc), converted with orca_2json +
mrchem/tools/initial_guess/from_orca.py into initial_guess/mrchem.{bas,mop}.
An mw guess between levels does not work with automatic polynomial order
(orders 8/9/11/12 differ; loaded orbitals get norms ~2-109), so all runs are
independent. Restart after a timeout: guess_type = chk (write_checkpoint on).

Usage:
    python3 scripts/make_M-P.py          # write inputs, guesses and run scripts
    python3 scripts/submit_M-P.py        # submit (see that script)
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

from common import (GEOM, ORCA_ROOT, MRCHEM_ROOT_DIR, ORCA_2JSON, FROM_ORCA,
                    MR_BANK, write_mrchem_runscript)
from geomtools import read_xyz

BLOCK = "M-P"
RELAXED = ["Ni-3CO", "PH3", "PMe3", "Ni-2CO-PH3", "Ni-2CO-PMe3",
           "Ni-3CO-PH3", "Ni-3CO-PMe3", "Ni-2CO-2PH3", "Ni-2CO-2PMe3"]
FROZEN = ["Ni-3CO@Ni-3CO-PH3", "PH3@Ni-3CO-PH3"]
LEVELS = ["1e-5", "1e-6", "1e-7", "1e-8"]
WALLTIME = {"1e-5": "0-02:00:00", "1e-6": "0-04:00:00",
            "1e-7": "0-12:00:00", "1e-8": "2-00:00:00"}
# (partition, nodes, ranks per node, OpenMP threads per rank); always 16 ranks,
# bank 4 (decision M-P-5b). 1e-7/1e-8 were OOM-killed on 1 node (16 ranks share
# 740 GB); fewer ranks per node gives each rank more of the node's memory.
RESOURCES = {"1e-5": ("small", 1, 16, 16), "1e-6": ("small", 1, 16, 16),
             "1e-7": ("large", 4, 4, 64), "1e-8": ("large", 8, 2, 128)}
GUESS_BASIS = "def2-tzvp"                      # O-CP folder with the guess orbitals
CHARGE, MULT = 0, 1
BOHR_PER_ANG = 1.8897261339212517              # same constant as from_orca.py
COORD_TOL = 1e-5                               # bohr, .bas vs xyz


def xyz_path(species):
    return GEOM / ("frozen" if "@" in species else "opt") / f"{species}.xyz"


def find_guess_sources():
    """species -> .loc file from the O-CP def2-TZVP compound jobs (first match)."""
    src = {}
    for inp in sorted((ORCA_ROOT / "O-CP" / GUESS_BASIS).glob("*/*.inp")):
        if "_Compound_" in inp.name:
            continue
        ids = re.findall(r'%id\s+"([^"]+)"', inp.read_text())
        for n, sid in enumerate(ids, start=1):
            loc = inp.parent / f"{inp.stem}_Compound_{n}.loc"
            if sid not in src and loc.exists():
                src[sid] = loc
    return src


def make_gto_guess(loc, dest, species):
    """orca_2json + from_orca.py in a scratch folder; keep mrchem.bas/.mop."""
    dest.mkdir(parents=True, exist_ok=True)
    tmp = dest / "_convert"
    tmp.mkdir(exist_ok=True)
    shutil.copy(loc, tmp / "guess.loc")
    subprocess.run([str(ORCA_2JSON), "guess.loc"], cwd=tmp, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["python3", str(FROM_ORCA), "guess.json"], cwd=tmp, check=True)
    mol = json.loads((tmp / "guess.json").read_text())["Molecule"]
    if mol["HFTyp"] != "RHF":
        raise SystemExit(f"{species}: guess is {mol['HFTyp']}, expected RHF")
    for f in ("mrchem.bas", "mrchem.mop"):
        shutil.move(str(tmp / f), str(dest / f))
    shutil.rmtree(tmp)
    (dest / "SOURCE").write_text(f"{loc}\nconverted with {ORCA_2JSON} and {FROM_ORCA}\n")
    return mol


def check_guess_geometry(species, mol):
    """The ORCA guess must belong to exactly this geometry (same atoms, same order)."""
    atoms = read_xyz(xyz_path(species))
    scale = BOHR_PER_ANG if mol["CoordinateUnits"] == "Angs" else 1.0
    gatoms = mol["Atoms"]
    if len(gatoms) != len(atoms):
        raise SystemExit(f"{species}: guess has {len(gatoms)} atoms, xyz has {len(atoms)}")
    for (el, xyz), g in zip(atoms, gatoms):
        d = max(abs(a * BOHR_PER_ANG - b * scale) for a, b in zip(xyz, g["Coords"]))
        if g["ElementLabel"].strip() != el or d > COORD_TOL:
            raise SystemExit(f"{species}: guess atom {g['ElementLabel']} {g['Coords']} "
                             f"does not match xyz {el} {xyz} (diff {d:.2e} bohr)")


def mrchem_input(species, level, guess_files):
    prec = float(level)
    coords = "\n".join(f"{el:<3s} {x:18.12f} {y:18.12f} {z:18.12f}"
                       for el, (x, y, z) in read_xyz(xyz_path(species)))
    guess_type = "gto"
    return f"""# M-P: MRChem precision pilot, {species}, world_prec {level}
# PBE via Libxc (IDs 101 + 130), no dispersion, non-relativistic, restricted
world_prec = {prec:.1e}
world_unit = angstrom

MPI {{
  omp_threads = {RESOURCES[level][3]}
  bank_size = {MR_BANK}
  numerically_exact = true
  share_nuclear_potential = true
  share_coulomb_potential = true
}}

WaveFunction {{
  method = DFT
  restricted = true
}}

DFT {{
  xc_library = libxc
$functionals
XC_GGA_X_PBE 1.0
XC_GGA_C_PBE 1.0
$end
}}

SCF {{
  run = true
  localize = true
  guess_type = {guess_type}
  guess_prec = {prec:.1e}
  start_prec = {prec:.1e}
  final_prec = {prec:.1e}
  energy_thrs = {prec:.1e}
  write_orbitals = true
  path_orbitals = orbitals
  write_checkpoint = true
  path_checkpoint = checkpoint
}}

Files {{
{guess_files}
}}

Molecule {{
  translate = false
  charge = {CHARGE}
  multiplicity = {MULT}
$coords
{coords}
$end
}}
"""


def main():
    sources = find_guess_sources()
    missing = [s for s in RELAXED + FROZEN if s not in sources]
    if missing:
        raise SystemExit(f"no O-CP {GUESS_BASIS} .loc file for: {missing}")
    n_new = 0
    for species in RELAXED + FROZEN:
        for level in LEVELS:
            jobdir = MRCHEM_ROOT_DIR / BLOCK / level / species
            inp = jobdir / f"{species}.inp"
            if inp.exists():
                print(f"  skip {jobdir} (input exists)")
                continue
            jobdir.mkdir(parents=True, exist_ok=True)
            mol = make_gto_guess(sources[species], jobdir / "initial_guess", species)
            check_guess_geometry(species, mol)
            files = ('  guess_basis = "initial_guess/mrchem.bas"\n'
                     '  guess_gto_p = "initial_guess/mrchem.mop"')
            inp.write_text(mrchem_input(species, level, files))
            part, nodes, rpn, thr = RESOURCES[level]
            write_mrchem_runscript(jobdir, inp.name, f"MP_{species}_{level}", WALLTIME[level],
                                   nodes=nodes, ranks_per_node=rpn, threads=thr, partition=part)
            n_new += 1
        print(f"{species:20s} guess: {sources[species].relative_to(ORCA_ROOT)}")
    print(f"Wrote {n_new} MRChem jobs in {MRCHEM_ROOT_DIR / BLOCK}")


if __name__ == "__main__":
    main()
