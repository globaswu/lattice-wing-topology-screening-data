# Lattice-wing topology screening data

This repository contains the processed, solver-independent data and Python checks supporting the manuscript **“Mass, Compliance, Stress, and Flutter Screening of Cubic Lattice Wings.”** The study compares face-centered-cubic (FCC), body-centered-cubic (BCC), and simple-cubic (SC) lattice-wing models under the numerical screening conditions described in the manuscript.

## Contents

- `data/optimization/evaluations_cases001_071.csv`: one canonical table containing 71 evaluated designs for each of the three topology families (213 rows).
- `data/flutter/common_screen_cases.csv`: case-level results for the 92 static-pass designs assessed with the common flutter criterion.
- `data/flutter/harmonized_case_summary.csv`: the 65-case harmonized reassessment subset.
- `data/flutter/harmonized_damping_rows.csv`: all 48,100 finite root--velocity damping records from the 65 harmonized reassessments.
- `data/flutter/case067_rootwise_comparison.csv`: rootwise comparison for the controlled FCC case-67 reduced-frequency study.
- `data/flutter/case067_reduced_frequency_envelope.csv`: reduced-frequency envelope for the revised FCC case-67 calculation.
- `data/stress/bcc_selected_root_stress_summary.csv`: summary statistics for the six BCC cases examined near the modeled root.
- `data/stress/bcc_selected_root_neighbours.csv`: stresses of elements neighboring the retained peak element in those cases.
- `data/stress/bcc_root_stress_tails.csv`: the 1,000 highest shell stresses for each reviewed BCC case.
- `data/stress/bcc_root_hotspots.csv`: coordinates and stresses of the 50 highest-stress shell elements for each reviewed BCC case.
- `data/stress/bcc_root_review_cases.csv`: compact case inputs, peak locations, screen, and discrete root-clamp cutoff used by the stress plots.
- `data/geometry/representative_topology_geometry_segments.csv`: self-contained post-connector CBEAM centreline and envelope coordinates used by the public plot script.
- `data/geometry/representative_topology_geometry_segments.npz`: compact copy of the same geometry arrays for efficient reuse.
- `data/geometry/representative_designs.csv` and `representative_topology_geometry_metadata.json`: design and array metadata for the geometry archive.
- `data/study_constants.json`: common numerical study constants used by the processed checks.
- `scripts/reproduce_results.py`: reproduces the manuscript's principal tabular comparisons without nTopology or MSC Nastran.
- `scripts/validate_release.py`: checks schema, key uniqueness, numerical claims, and release sanitization.
- `tests/test_release.py`: automated release tests.

Field definitions and units are given in [DATA_DICTIONARY.md](DATA_DICTIONARY.md).
The manuscript-to-data crosswalk is provided in [FIGURE_DATA_MAP.md](FIGURE_DATA_MAP.md).

## Quick start

Python 3.10 or newer is sufficient for the tabular checks. NumPy is needed only to inspect the geometry archive; Matplotlib is optional for plotting.

```text
python scripts/validate_release.py
python scripts/reproduce_results.py --write
python -m unittest discover -s tests -v
```

The optional plot command is:

```text
python scripts/reproduce_results.py --plot --write
```

Generated files are placed in `outputs/` and are not source data.

## Scope and interpretation

The optimization table contains finite evaluated samples, not a common exhaustive design grid. Only cases 1--10 share identical design coordinates across FCC, BCC, and SC. Cases 11--51 and the topology-specific continuations followed different adaptive histories. The stored feasibility labels are therefore reported as evaluated outcomes, and observed nondominance is recomputed only from finite objective pairs carrying a stored static-pass label.

The common flutter table contains one maximum damping value per case. It combines 65 harmonized reassessments, the controlled FCC case-67 diagnostic, and 26 BCC/SC continuation cases already evaluated with the strict configuration. The 65 harmonized analyses produced 48,100 finite pointwise damping values in total; all 48,100 processed values are included in `harmonized_damping_rows.csv`. Solver-native files are excluded.

The global wing-envelope relative density is a postprocessed material-allocation measure derived from the recorded mass and a common wing envelope. It is not a local periodic-cell relative density and does not replace matched-density simulations.

These records support numerical reproducibility of the reported summaries. They do not constitute physical validation, certification evidence, or a universal ranking of lattice topologies.

## Software and proprietary inputs

The reproduction and validation scripts operate only on the processed files in this repository. Re-running geometry generation or finite-element analyses requires the reader's own installations, licences, and local configuration for nTopology, MATLAB if used, and MSC Nastran. No licence-server address, archive address, machine-specific path, solver-native output, or proprietary nTopology project file is included.

## Licensing

The BSD 2-Clause licence in [LICENSE-CODE](LICENSE-CODE) applies **only** to files under `scripts/` and `tests/`. No separate licence is granted for the dataset files at this time. Contact the corresponding author regarding reuse of the data.

## Citation

Citation metadata are provided in [CITATION.cff](CITATION.cff). The metadata intentionally omit a repository version and release timestamp.
