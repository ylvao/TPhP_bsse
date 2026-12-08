#!/usr/bin/env python3
"""
Verify that ORCA outputs used the production single-point settings
(docs/paper1-project.md, section 5). For compound outputs every step is checked.

    python scripts/check_orca_settings.py <file.out> [...]

Checks per job/step:
  - LibXC PBE (functional IDs 101 + 130), not native PBE
  - RI-J off   ("RI-approximation to the Coulomb term is turned on" absent)
  - COSX off   (no "COSX" grid / seminumerical exchange setup)
  - DefGrid3   (AngularGrid 6, Lebedev-590)
  - VeryTightSCF (TolE 1e-09)
  - SCF converged, ORCA terminated normally
  - no dispersion correction
Exit code 1 if any check fails.
"""
import re
import sys

CHECKS = [
    ("LibXC PBE",      lambda t: "LibXC functional ID 101" in t and "LibXC functional ID 130" in t),
    ("RI-J off",       lambda t: "RI-approximation to the Coulomb term is turned on" not in t
                                 and "AuxJ basis set information" not in t),
    ("COSX off",       lambda t: not re.search(r"COSX GRID GENERATION|RIJ-COSX \(HFX calculated with COS-X\)\)\.+\s*on", t)),
    ("DefGrid3",       lambda t: re.search(r"AngularGrid\s+\.\.\.\s+6 \(Lebedev-590\)", t) is not None),
    ("VeryTightSCF",   lambda t: re.search(r"TolE\s+\.\.\.\.\s+1\.000e-09", t) is not None),
    ("SCF converged",  lambda t: "SCF CONVERGED AFTER" in t and "SCF NOT CONVERGED" not in t),
    ("no dispersion",  lambda t: not re.search(r"DISPERSION CORRECTION|Dispersion correction\s+-?\d", t)),
]


def split_steps(text):
    parts = re.split(r"COMPOUND JOB\s+(\d+)\s*\n", text)
    if len(parts) == 1:
        return [("job", text)]
    return [(f"step {parts[i]}", parts[i + 1]) for i in range(1, len(parts), 2)]


def main(files):
    ok_all = True
    for f in files:
        text = open(f, errors="replace").read()
        print(f"== {f}")
        if "ORCA TERMINATED NORMALLY" not in text:
            print("   FAIL  ORCA did not terminate normally (or is still running)")
            ok_all = False
        for label, block in split_steps(text):
            fails = [name for name, test in CHECKS if not test(block)]
            print(f"   {label:10s} {'OK' if not fails else 'FAIL: ' + ', '.join(fails)}")
            ok_all &= not fails
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
