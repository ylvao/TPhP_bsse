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
│   ├── M-P/<prec>/<species>/       # decision M-P-2; M-S1a/ M-S2/ ... follow the same pattern
├── scripts/
│   ├── geomtools.py                # read/write xyz, fragment cutting, ghost files
│   ├── common.py                   # paths, keyword line, %loc, SLURM writer
│   ├── check_orca_settings.py      # verifies LibXC PBE / RI off / COSX off / DefGrid3 / VeryTightSCF / no disp
│   ├── make_O-G.py                 # = current make_orca_compound.py
│   ├── make_O-N.py
│   ├── make_O-CP.py                # CP/ladder input generator (40 jobs + submit_all.sh)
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
| 2. Settings check on Ni-3CO-PH3 at def2-QZVPP, then D1 | O-N | **Done** (job 3286860). All checks OK; E = −2191.064250251 Eh; 602 basis functions, SCF converged in 15 cycles, 1.5 min on 32 cores. **D1 closed:** settings fixed |
| 3. Basis ladder, uncorrected + CP; gCP at SVP/TZVP; ligand–ligand decomposition | O-CP, O-g, O-D | **O-CP done** (40 jobs, 280 steps; all pass `check_orca_settings.py`; independent review found no errors). Results in `results/tables/O-CP_bsse.csv`, `results/figures/O-CP_ladder.png`. BSSE 5.7–9.4 kcal/mol at def2-SVP, 0.6–1.1 at TZ, < 0.4 at QZ. **gCP (O-g) postponed** (user decision 2026-12-07). O-D waits for the ghost sets |
| 4. MRChem pilot, then D2 | M-P | **Running.** 44 jobs submitted 2026-12-07; 1e-5, 1e-6 and three small 1e-7 runs done. The other 19 (1e-7/1e-8) were OOM-killed on 1 node and resubmitted 2026-12-08 on 4/8 nodes (M-P-5b). Two independent reviews applied |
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
  The current geometries are symmetric: the two Ni–P bonds are 2.18530/2.18529 Å (Ni-2CO-2PH3) and 2.18388/2.18389 Å (Ni-2CO-2PMe3), so the first P is used.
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
Parsed energies (Eh) go to `results/energies/`; the kcal/mol table per complex and basis to `results/tables/`, the plot to `results/figures/`.
D_e is a fixed-geometry dissociation energy: all species use the PBE-D4/def2-SVP minima, not a re-optimized minimum per basis without D4.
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
| O-CP-1 | gCP postponed: O-CP runs first, O-g later (user decision 2026-12-07) |
| O-CP-2 | Leaving P by Q7: the bis-phosphines are symmetric (Ni–P differences < 1e-4 Å, tie = True), so atom 0 leaves; the choice has no effect on the energy |
| M-P-1 | M-P covers the precision ladder + frozen safeguard; the SI implementation comparison is a separate block later |
| M-P-2 | Layout `mrchem/M-P/<prec>/<species>/`, mirroring O-CP's `<basis>/<complex>/` |
| M-P-3 | ~~gto guess at 1e-5, mw guess from the previous level above (plan D.2)~~ → M-P-3b |
| M-P-3b | gto guess at every level; mw between levels fails with automatic polynomial order (tested 2026-12-07). Deviates from plan D.2 |
| M-P-4 | SCF: orbital_thrs default (10·prec), energy_thrs = world_prec |
| M-P-5 | ~~1 node per run: 16 ranks × 16 threads, bank 4; walltime 2/4/12/24 h~~ → M-P-5b for 1e-7/1e-8 |
| M-P-5b | Always 16 ranks, bank 4. 1e-5/1e-6: 1 node (small), 16×16. 1e-7: 4 nodes (large), 4 ranks × 64 threads. 1e-8: 8 nodes (large), 2 ranks × 128 threads, walltime 48 h. Reason: OOM on 1 node (2026-12-07) |
| M-P-6 | Box: MRChem automatic, translate = false; box recorded |
| M-P-7 | Frozen safeguard at all 4 levels; D2 tests the 4 D_e + E_int of Ni-3CO-PH3 |
| O-N-2 | No comparison with RI on or DefGrid2 (user decision 2026-12-07); SI-T1 = settings plus output check only. Deviates from plan §F.2 SI-T1 |

## 8. Open items
- ~~ORCA 6.1 LibXC keyword for PBE, and confirmation that RI-J is off with it~~ → `LibXC(PBE) NoRI` (section 5).
- ~~cc-pVnZ availability for Ni in ORCA 6.1~~ → available, all-electron (section 5). Risk-register item closed.
- ~~O-N contents~~ → a single run with the production settings (RI off, DefGrid3, VeryTightSCF), checked in the output (decision O-N-1).
  No variations: there are no runs with RI on or with DefGrid2 (decision O-N-2). SI-T1 reports only the settings used and the output check, not a comparison.
- Ghost sets for O-D (waits for A1's literature check).
- The user uploads the plan PDF to `docs/project_plan.pdf`.
- Git: the user commits and pushes; push authentication (SSH key or token) is to be set up by the user.
- cc-pVnZ converges to an E_int(CP) 0.45–0.5 kcal/mol less negative than def2-QZVPP and pcseg-3 at QZ (independent review). Likely cause: P without tight-d functions (cc-pV(n+d)Z). Decide: qualify in the paper, or add cc-pV(n+d)Z for P.
- After the first M-P runs: check `E_guess_Eh` of Ni-3CO against ORCA (−1847.977118 Eh) and "OpenMP threads 16" in the output.

## 9. M-P: MRChem precision pilot (plan §D.2, §D.5; decisions M-P-1 … M-P-7)
- **Runs:** 9 relaxed species (geom/opt) + frozen safeguard Ni-3CO@Ni-3CO-PH3 and PH3@Ni-3CO-PH3 (geom/frozen),
  each at world_prec 1e-5, 1e-6, 1e-7, 1e-8 → 44 runs in `mrchem/M-P/<prec>/<species>/`.
  The SI implementation comparison is a separate block later (M-P-1).
- **Method:** DFT, restricted, `xc_library = libxc` with `XC_GGA_X_PBE 1.0` + `XC_GGA_C_PBE 1.0` (plan D.2).
  Verified: MRChem prints Libxc IDs 101 and 130, the same as ORCA. Libxc versions differ: MRChem 7.1.2, ORCA 7.0.0 (record in SI).
  No dispersion, non-relativistic. `localize = true`.
- **Initial guess (M-P-3b, replaces M-P-3):** every level uses a `gto` guess from the localized PBE/def2-TZVP orbitals of O-CP
  (`<job>_Compound_<N>.loc` → `orca_2json` → `mrchem/tools/initial_guess/from_orca.py` → `initial_guess/mrchem.{bas,mop}`;
  source recorded in `initial_guess/SOURCE`). All 44 runs are independent (no `sbatch` chains).
  - Why not `mw` between levels (plan D.2): with automatic polynomial order (8, 9, 11, 12 for 1e-5 … 1e-8) the saved orbitals are read
    with the new order and come out wrong (PH3 test 1e-4 → 1e-5: norms 2.3–109, run hung). With equal order the same files load with norm 1.000000.
    Fixing the order instead would change what the precision study measures, so the plan's automatic order is kept.
  - Conversion verified 2026-12-07 on PH3: MRChem energy of the projected guess at 1e-5 = −342.982887 Eh vs ORCA −342.982880 Eh (Δ = 8e-6 Eh).
    For Ni (d/f shells, ORCA sign convention) the guess energy is recorded per run (`E_guess_Eh`) and compared with ORCA after the first runs
    (Ni-3CO, ORCA PBE/def2-TZVP: −1847.977118 Eh).
  - `make_M-P.py` checks that every guess has the same atoms, in the same order and at the same coordinates (< 1e-5 bohr) as the MRChem geometry.
  - `write_checkpoint = true`; `checkpoint/` is deleted only on success. Restart after a timeout with `guess_type = chk`.
- **SCF (M-P-4):** orbital_thrs = 10·world_prec (default), energy_thrs = guess_prec = start_prec = final_prec = world_prec.
- **Box (M-P-6):** MRChem automatic (`world_size = -1`), `translate = false`; the box size is recorded per run.
- **density_cutoff:** default in this build is 0.0, not 1e-11 as plan D.2 states. 0.0 means Libxc keeps its own per-functional density threshold, so the recorded 0.0 is not the threshold actually used; say so in the SI.
- **Resources (M-P-5, revised M-P-5b):** 1e-5/1e-6 on 1 node (partition small), 16 MPI ranks (bank 4) × 16 OpenMP threads.
  On 1 node, 16 of the 19 1e-7/1e-8 runs died with OUT_OF_MEMORY in the first energy evaluation ("Compute initial energy"), even PH3 at 1e-8.
  sacct: 730-920 GB summed over 16 ranks, largest rank 75-155 GB. Most of the memory is replicated per rank (density/XC functions), so the memory per node is set by ranks per node.
  Resubmitted with the same 16 ranks and bank 4, spread out: 1e-7 on 4 nodes × 4 ranks × 64 threads, 1e-8 on 8 nodes × 2 ranks × 128 threads (partition large: whole nodes, all 740 GB, `--mem` not allowed).
  Bank ranks only store orbitals (1 thread), so at 1e-8 two of the eight nodes mostly hold the bank. This costs more but is safe on memory.
  The failed outputs are kept in `<prec>/<species>/failed_oom_1node/`. Only `omp_threads` differs in the new inputs.
  The MRCPP warning "rank will use N but only N/2 procs are accessible" is cosmetic: MRCPP assumes 2 hyperthreads per core, and Olivia compute nodes have 1. The rank affinity was tested: 16 cores per rank.
  Walltime 2 h / 4 h / 12 h / 24 h for 1e-5 … 1e-8. `SRUN_CPUS_PER_TASK` is exported and srun uses `--distribution=block:block`;
  check "OpenMP threads 16" in the first outputs. The MRChem launcher writes `<species>.out` itself; stderr goes to `%j.err`.
- **D2 test (M-P-7):** the 4 D_e (same reactions as O-CP) and E_int of Ni-3CO-PH3 (frozen safeguard);
  |ΔE(prec) − ΔE(1e-8)| < 0.1 kcal/mol for all five. The loosest passing level is the production precision;
  no decision while any level is incomplete, and every level tighter than the chosen one must pass too. Total energies are reported in SI-F1 but are not tested.
- **Recorded per run** (`parse_mrchem.py`): E_tot, success, converged, SCF cycles, SCF wall time, world_prec,
  polynomial order, box, Libxc version and IDs, density_cutoff, guess energy, SLURM job id, memory summed over all tasks (sacct TRESUsageInTot) and elapsed time.
- **Workflow:**
  ```
  python3 scripts/make_M-P.py                 # done: inputs, guesses, run scripts
  python3 scripts/submit_M-P.py --dry-run     # then without --dry-run; --retry resubmits failed runs
  python3 scripts/parse_mrchem.py M-P
  python3 scripts/analyse_M-P.py              # table, D2 level, SI-F1 figure
  ```
- **Login-node tests** of MRChem need `source mrchem/tools/olivia.env` and
  `OMPI_MCA_pml=ob1 OMPI_MCA_btl=self,sm OMPI_MCA_mtl=^ofi`; SLURM jobs do not.
