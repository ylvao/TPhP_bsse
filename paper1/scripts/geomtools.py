"""xyz I/O and fragment cutting for paper1."""
from collections import Counter
from math import sqrt
from pathlib import Path

# covalent radii (Angstrom), Cordero et al. 2008; enough for the Phase A elements
COV_RAD = {"H": 0.31, "C": 0.76, "N": 0.71, "O": 0.66, "F": 0.57, "P": 1.07,
           "S": 1.05, "Cl": 1.02, "Ni": 1.24, "Cu": 1.32, "Cr": 1.39,
           "Co": 1.26, "Fe": 1.32}
BOND_TOL = 1.2          # bonded if d < BOND_TOL * (r1 + r2)
TIE_TOL = 1e-4          # Angstrom, Ni-P bonds closer than this count as equal


def dist(a, b):
    """Euclidean distance (math.dist needs Python >= 3.8; system python is 3.6)."""
    return sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def read_xyz(path):
    """Return list of (element, (x, y, z)). Tolerates a missing comment line."""
    lines = Path(path).read_text().splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for ln in lines[1:]:
        tok = ln.split()
        if len(tok) >= 4 and tok[0][0].isalpha():
            try:
                xyz = tuple(float(v) for v in tok[1:4])
            except ValueError:
                continue
            atoms.append((tok[0], xyz))
    if len(atoms) != n:
        raise ValueError(f"{path}: header says {n} atoms, found {len(atoms)}")
    return atoms


def write_xyz(path, atoms, comment, ghost=frozenset()):
    """Write xyz; atom indices in `ghost` are written as 'El :' (ORCA ghost atom).
    Refuses to overwrite an existing file with different content, so finished
    jobs never silently lose the geometry they were run with."""
    out = [str(len(atoms)), comment]
    for i, (el, (x, y, z)) in enumerate(atoms):
        tag = f"{el} :" if i in ghost else el
        out.append(f"{tag:<5s} {x:18.12f} {y:18.12f} {z:18.12f}")
    text = "\n".join(out) + "\n"
    path = Path(path)
    if path.exists() and path.read_text() != text:
        raise SystemExit(f"{path} exists with different content; refusing to overwrite. "
                         f"Move it away deliberately if the source geometry changed.")
    path.write_text(text)


def bonded(a, b):
    (ea, pa), (eb, pb) = a, b
    return dist(pa, pb) < BOND_TOL * (COV_RAD[ea] + COV_RAD[eb])


def composition(atoms):
    return Counter(el for el, _ in atoms)


def split_phosphine(atoms, metal="Ni"):
    """
    Split a complex at one M-P bond.
    Leaving P: longest M-P bond; ties (< TIE_TOL) -> first P in the file.
    Ligand = that P plus everything connected to it without passing through M.
    Returns (rest_indices, ligand_indices, info dict).
    """
    m = [i for i, (el, _) in enumerate(atoms) if el == metal]
    if len(m) != 1:
        raise ValueError(f"expected one {metal}, found {len(m)}")
    m = m[0]
    p_bonds = [(i, dist(atoms[m][1], atoms[i][1])) for i, (el, _) in enumerate(atoms)
               if el == "P" and bonded(atoms[m], atoms[i])]
    if not p_bonds:
        raise ValueError("no M-P bond found")
    dmax = max(d for _, d in p_bonds)
    p = next(i for i, d in p_bonds if dmax - d < TIE_TOL)   # first within tie window

    lig, stack = {p}, [p]
    while stack:
        i = stack.pop()
        for j in range(len(atoms)):
            if j != m and j not in lig and bonded(atoms[i], atoms[j]):
                lig.add(j)
                stack.append(j)
    rest = sorted(set(range(len(atoms))) - lig)
    info = {"P_index": p, "M-P": {i: round(d, 5) for i, d in p_bonds},
            "tie": sum(1 for _, d in p_bonds if dmax - d < TIE_TOL) > 1}
    return rest, sorted(lig), info
