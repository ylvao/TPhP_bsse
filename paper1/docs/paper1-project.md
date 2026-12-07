# Paper I: BSSE in metal–phosphine bonds (working log)

Implements the Project Plan "Basis Set Errors in TM Phosphine Complexes with MRChem" (Gates 1–4 passed).
Register IDs (O-*, M-*), systems (S1–S11) and decision points (D1–D7, DA) are the ones used in that plan.

> Migration done 2026-12-07 (`Ni-compexes` → `paper1`, git initialized).

---------------------------------------------------------------------------------------------------

## 1. Directory structure (agreed)

The root is `TPhP_bsse/paper1/`, which is `TPhP_bsse/Ni-compexes/` renamed in place.

```
TPhP_bsse/paper1/
├── README.md                       # short orientation, points to docs/
├── .gitignore                      # binaries only: *.gbw *.densities* *.hess *.tmp *.engrad *.opt *.bas* core ...
├── docs/
│   ├── project_plan.pdf            # BSSE_with_PPh3.pdf
│   └── paper1-project.md           # this file: decisions, status, settings per block
├── geom/                           # single source of truth for every structure
│   ├── start/                      # input structures (geom_<species>.xyz; CREST/literature starts later)
│   ├── opt/                        # O-G results: <species>.xyz  (PBE-D4/def2-SVP minima)
│   ├── frozen/                     # fragments cut from complexes: <frag>@<complex>.xyz
│   └── ghost/                      # same fragment in the complex basis: <frag>@<complex>_ghost.xyz ("El :")
├── orca/                           # one folder per ORCA register block
│   ├── O-G/<batch>/                # optimizations + freq (Phase A batch = finished run)
│   ├── O-N/                        # settings check on Ni-3CO-PH3 at def2-QZVPP (-> D1)
│   ├── O-CP/<basis>/<complex>/     # combined 7-step CP compound job (covers O-L + O-CP; decision Dir-Q3)
│   ├── O-D/                        # ligand–ligand decomposition (after A1 fixes the ghost sets)
│   ├── O-A/  O-R5/  O-SI/  O-S6/  O-C/   # later blocks, created when needed
├── mrchem/                         # one folder per MRChem register block
│   ├── M-P/  M-S1a/  M-S2/ ...     # <species>/<world_prec>/ inside, to be decided at M-P
├── scripts/
│   ├── geomtools.py                # read/write xyz, fragment cutting, ghost files
│   ├── common.py                   # paths, keyword line, %loc, SLURM writer
│   ├── check_orca_settings.py      # verifies LibXC PBE / RI off / COSX off / DefGrid3 / VeryTightSCF / no disp
│   ├── make_O-G.py                 # = current make_orca_compound.py
│   ├── make_O-N.py
│   ├── make_O-CP.py                # CP/ladder input generator
│   ├── parse_orca.py               # energies by %id -> results/energies
│   ├── analyse_bsse.py  plot_*.py
│   └── slurm/                      # runscript templates (from runscripts/olivia/olivia_orca.sh)
└── results/
    ├── energies/                   # parsed CSV per block
    ├── tables/  figures/           # T1, T2, F1–F6, SI-*
    └── database/                   # export for the data deposition
```

Conventions:
- **Species names (Dir-Q6):** keep the current style and extend it. Examples: `Ni-3CO-PH3`, `Ni-2CO-2PiPr3`, `trans-Ni-2Cl-2PMe3`, `HCo-3CO-PMe3`.
  - Frozen fragment: `PH3@Ni-3CO-PH3`. Ghost version: `PH3@Ni-3CO-PH3_ghost`.
  - The same names are used for files, folders and ORCA `%id`.
- **Basis folder names:** the ORCA keyword in lower case, e.g. `def2-tzvp`, `cc-pvtz`, `pcseg-2`.
- **Geometry paths:** every job reads its geometries from `geom/`. Jobs never keep private copies of xyz files.
- **Git (Dir-Q9):** track scripts, docs, geom, `*.inp`, run scripts, ORCA/MRChem `.out` files and `results/`. Ignore binaries and core dumps.
- **xyz files** written by the scripts always have a comment line.

### Migration of the current Ni-compexes content (Dir-Q8)
| Now | After |
|---|---|
| `xyz/geom_*.xyz` | `geom/start/geom_*.xyz` |
| `xyz/opt_<species>.xyz` | `geom/opt/<species>.xyz` |
| `orca/ni_complexes_pbe-d4_def2svp*` (finished run, job 3286479) | `orca/O-G/phaseA_pilot/` (kept as-is) |
| `orca/core`, `orca/3286315.*` (failed first run) | deleted |
| `make_orca_compound.py` | `scripts/make_O-G.py` (paths updated) |
| this file | `docs/paper1-project.md` |
| the plan PDF | `docs/project_plan.pdf` |

---------------------------------------------------------------------------------------------------

## 2. Status (Phase A, pilot molecules)
| Run order step (plan §E.3) | Block | Status |
|---|---|---|
| 1. ORCA PBE-D4/def2-SVP opt + freq, 9 pilot species | O-G | **Done.** All converged, no imaginary frequencies (lowest mode 6.4 cm⁻¹, Ni-2CO-PMe3) |
| 2. Settings check on Ni-3CO-PH3 at def2-QZVPP, then D1 | O-N | **Input ready**: `orca/O-N/Ni-3CO-PH3/def2-qzvpp/`; verify with `scripts/check_orca_settings.py` |
| 3. Basis ladder, uncorrected + CP; gCP at SVP/TZVP; ligand–ligand decomposition | O-CP, O-g, O-D | After D1 |
| 4. MRChem pilot, then D2 | M-P | |
| 5. MRChem frozen fragments, S1/S2 with PH3 and PMe3 | M-S1a, M-S2 | |
| 6. SI implementation comparison | O-SI, M-SI | |
| 7. Phase A review (go/no-go) | DA | |

---------------------------------------------------------------------------------------------------

## 3. Pilot systems (decisions Q1, Q7)
Each "dimer" is a complex. Its two "monomers" are the fragments you get by breaking **one Ni–P bond** (S1 and S2 in the plan).

| Complex (dimer) | Fragment A | Fragment B | System |
|---|---|---|---|
| Ni-3CO-PH3   | Ni-3CO      | PH3  | S1 |
| Ni-3CO-PMe3  | Ni-3CO      | PMe3 | S1 |
| Ni-2CO-2PH3  | Ni-2CO-PH3  | PH3  | S2 |
| Ni-2CO-2PMe3 | Ni-2CO-PMe3 | PMe3 | S2 |

- **Which phosphine leaves in S2:** the one with the longer Ni–P bond; if the bonds tie (< 1e-4 Å), the first P in the file.
  The current geometries are symmetric (2.1853 Å / 2.1839 Å), so the first P is used.
- **Fragment split:** by connectivity. The chosen P and every atom bonded to it except Ni form fragment B.
- **Electronic state:** all species are closed-shell singlets with charge 0.

## 4. CP compound job: one per `<basis>/<complex>/` (decisions Dir-Q3, Dir-Q4)
Seven steps, as in `old_project/orca/opt1_bp86_pet3/bbcp/bbcp_def2qzvp.inp`:

| %id | Geometry | Basis | `%loc` |
|---|---|---|---|
| `<A>`, `<B>` | `geom/opt/` | Own | yes |
| `<AB>` | `geom/opt/` | Full | yes |
| `<A>@<AB>`, `<B>@<AB>` | `geom/frozen/` | Own | yes |
| `<A>@<AB>_ghost`, `<B>@<AB>_ghost` | `geom/ghost/` | Complex basis (ghost atoms) | **no** (Q6) |

Relaxed fragments are recomputed in every complex's job. This duplication is accepted because the calculations are cheap.

## 5. Level of theory for the compared single points (plan §D.3; replaces earlier Q2/Q3)
- **Keyword line (verified 2026-12-07 with ORCA 6.1.1 on H2):**
  `! LibXC(PBE) NoRI <basis> VeryTightSCF DefGrid3 NoAutoStart`
  - `LibXC(PBE)` → output prints "Using LibXC functional ID 101 : Perdew, Burke & Ernzerhof". The LibXC version in this build is 7.0.0.
    The energy is identical to `%method Exchange gga_x_pbe; Correlation gga_c_pbe end`.
  - **`NoRI` is required.** Without it, `LibXC(PBE)` still switches on RI-J ("RI-approximation to the Coulomb term is turned on"; ΔE = 1.4e-4 Eh for H2/def2-SVP).
    The output check: that line must be absent, and there must be no "AuxJ basis set information" block.
  - Native `! PBE NoRI` differs from LibXC PBE by about 1e-6 Eh (H2). This feeds the SI implementation comparison (O-SI).
- **No dispersion** in any compared single point.
- **Numerical settings:** RI and COSX off, DefGrid3, VeryTightSCF, NoAutoStart. Non-relativistic.
- **Basis ladder (10 sets):** def2-SVP, def2-TZVP, def2-TZVPP, def2-QZVPP; cc-pVDZ/TZ/QZ; pcseg-1/2/3.
  - Verified 2026-12-07: ORCA 6.1.1 loads all 10 for Ni, all-electron.
    Ni contractions: cc-pVDZ 6s5p3d1f, cc-pVTZ 7s6p4d2f1g, cc-pVQZ 8s7p5d3f2g1h, pcseg-3 7s5p4d3f2g1h.
- **Ghost atoms:** `El :` syntax in the xyz block (verified on H2 + ghost He).
- **gCP (O-g):** on def2-SVP and def2-TZVP only, without dispersion. The plan counts it as 0 extra runs.
- **`%loc`:** `LocMet NEWBOYS`, `Occ true`, on every non-ghost step. The PBE/def2-TZVP orbitals are also the MRChem initial guess (`from_orca.py`).
- **Resources:** `%pal nprocs 32`, `%maxcore 2250`. SLURM settings as in `runscripts/olivia/olivia_orca.sh`.

## 6. Analysis (decision Q8)
Results are in kcal/mol, per complex and basis, in `results/energies/` and `results/figures/`.
- E_int = E(AB) − E(A@AB) − E(B@AB)
- E_int(CP) = E(AB) − E(A@AB_ghost) − E(B@AB_ghost)
- BSSE = E_int(CP) − E_int
- E_def = [E(A@AB) − E(A)] + [E(B@AB) − E(B)]
- D_e = −(E_int + E_def), uncorrected and CP

## 7. Decision log for this working file
| ID | Decision |
|---|---|
| Q1 | 4 pilot complexes, split at one Ni–P bond |
| Q2 | ~~SVP/TZVP/QZVP~~ → 10-set ladder from the plan |
| Q3 | ~~plain `! PBE`~~ → PBE through LibXC, no dispersion, NoRI |
| Q4 | ~~one input per basis~~ → one input per `<basis>/<complex>/` (Dir-Q4) |
| Q5 | Fragment geometries as xyz files, in `geom/frozen` and `geom/ghost` |
| Q6 | `%loc` on all steps except ghost steps |
| Q7 | Leaving phosphine = longer Ni–P bond, ties → first P |
| Q8 | Analysis output: table + plot |
| Dir-Q1 | Rename in place: `TPhP_bsse/Ni-compexes` → `TPhP_bsse/paper1` |
| Dir-Q2 | Top level organized as code → register block |
| Dir-Q3 | O-L and O-CP combined in a single 7-step compound job |
| Dir-Q4 | Inside a block: `<basis>/<complex>/` |
| Dir-Q5 | Central `geom/{start,opt,frozen,ghost}` |
| Dir-Q6 | Current naming style, extended; `@` for frozen fragments, `_ghost` suffix |
| Dir-Q7 | Central `scripts/` and `results/` |
| Dir-Q8 | Move existing files into the new layout; delete the failed run |
| Dir-Q9 | Git, tracking `.out` files too, ignoring binaries |
| Dir-Q10 | Documents in `docs/`; this file renamed to `paper1-project.md` |
| ORCA-1 | Compared single points use `! LibXC(PBE) NoRI ...` (verified) |
| O-N-1 | O-N = Ni-3CO-PH3/def2-QZVPP with RI off, DefGrid3, VeryTightSCF; no variations |
| O-N-2 | No comparison with RI on or DefGrid2 (user decision 2026-12-07); SI-T1 = settings plus output check only. Deviates from plan §F.2 SI-T1 |

## 8. Open items
- ~~ORCA 6.1 LibXC keyword for PBE, and confirmation that RI-J is off with it~~ → `LibXC(PBE) NoRI` (section 5).
- ~~cc-pVnZ availability for Ni in ORCA 6.1~~ → available, all-electron (section 5). Risk-register item closed.
- ~~O-N contents~~ → a single run with the production settings (RI off, DefGrid3, VeryTightSCF), checked in the output (decision O-N-1).
  No variations: there are no runs with RI on or with DefGrid2 (decision O-N-2). SI-T1 reports only the settings used and the output check, not a comparison.
- Ghost sets for O-D (waits for A1's literature check).
- The user uploads the plan PDF to `docs/project_plan.pdf`.
- Git: files staged, no commit made yet.
