# Paper 2 figure-data map

Every quantitative manuscript caption links directly to the corresponding file below. The CSV tables are the exact plotted numerical records; the compressed NPZ is retained for the large beam-centreline arrays.

| Figure | Public data | Reproduction output |
|---|---|---|
| 1, observed topology Pareto sets | `data/optimization/evaluations_cases001_071.csv` | `outputs/lattice_topology_observed_pareto.{png,pdf}` |
| 2, representative CBEAM networks | `data/geometry/representative_topology_geometry_segments.csv`; `data/geometry/representative_designs.csv` | `outputs/representative_topology_halfwing_geometries.{png,pdf}` |
| 3, BCC stress tails and hotspots | `data/stress/bcc_root_stress_tails.csv`; `data/stress/bcc_root_hotspots.csv`; `data/stress/bcc_root_review_cases.csv` | `outputs/bcc_suspicious_points_stress_tail.pdf`; `outputs/bcc_suspicious_points_root_hotspots.pdf` |

Run `python scripts/reproduce_results.py --plot --write` from the repository root. Solver-native MSC Nastran files are not required for this post-processing reproduction and are not distributed.
