# Paper I – BSSE in metal–phosphine bonds (ORCA vs. MRChem)

Working directory for paper 1 of the project plan (`docs/project_plan.pdf`).
Decisions, status and settings: **`docs/paper1-project.md`**.

| Folder | Content |
|---|---|
| `docs/`    | project plan, working log |
| `geom/`    | all structures: `start/`, `opt/` (O-G minima), `frozen/` (`<frag>@<complex>`), `ghost/` (`<frag>@<complex>_ghost`) |
| `orca/`    | one folder per ORCA register block (O-G, O-N, O-CP/<basis>/<complex>, O-D, ...) |
| `mrchem/`  | one folder per MRChem register block (M-P, M-S1a, ...) |
| `scripts/` | generators (`make_O-*.py`), parsers, plotting, `slurm/` templates |
| `results/` | parsed energies, tables, figures, database export |

Note: `orca/O-G/phaseA_pilot/` was run before the migration; its run script
still contains the old `Ni-compexes/...` paths and is kept unchanged as a record.
