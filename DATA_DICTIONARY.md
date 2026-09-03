# Data dictionary

## `data/optimization/evaluations_cases001_071.csv`

Grain: one evaluated design per `topology` and `case_id` (213 unique rows).

| Field | Definition | Unit or values |
|---|---|---|
| `topology` | Lattice family | `FCC`, `BCC`, `SC` |
| `case_id` | Case number within a topology dataset | integer, 1--71 |
| `a_m` | Cell-size design input | m |
| `t1_over_a` | Root member-size ratio | dimensionless |
| `mass_kg` | Recorded two-wing structural mass objective | kg |
| `compliance_Nm` | Recorded two-wing static-trim compliance objective | N m |
| `stored_constraint` | Aggregate stored constraint label | `-1` pass, `1` fail |
| `stored_feasible` | Stored static feasibility label | `1` pass, `0` fail |
| `pareto_within_topology_case071` | Observed nondominated membership in the final 71-case topology dataset | `1` or `0` |
| `evaluation_period` | Sampling phase retained by the processed source | `initial_training` or `revised_continuation` |
| `evidence_role` | Intended use assigned in the processed source | controlled label |
| `skin_max_mpa` | Retained maximum shell von Mises stress | MPa; empty if unavailable |
| `lattice_max_mpa` | Retained maximum CBEAM end-normal stress | MPa; empty if unavailable |
| `stress_state` | Association between retained component maxima and the 220 MPa screen | controlled label |
| `component_stress_output_available` | Both component maxima are finite | `1` or `0` |
| `global_wing_envelope_relative_density` | Inferred lattice volume divided by the common half-wing envelope volume | dimensionless; empty when not usable |
| `density_usable` | Density value meets the processed-data inclusion rule | `1` or `0` |
| `density_status` | Density calculation or exclusion state | controlled label |

`stored_feasible` is the recorded optimization label. `stress_state` is a retrospective association with retained component maxima when detailed outputs are available; it is not an independently validated failure mechanism.

## `data/flutter/common_screen_cases.csv`

Grain: one static-pass design per `topology` and `case_id` (92 unique rows).

| Field | Definition | Unit or values |
|---|---|---|
| `topology` | Lattice family | `FCC`, `BCC`, `SC` |
| `case_id` | Case number within a topology dataset | integer |
| `assessment_source` | Origin of the strict flutter result | `harmonized_rerun`, `controlled_case067_diagnostic`, or `prior_strict_continuation` |
| `reduced_frequency_count` | Number of MKAERO1 reduced-frequency values | 18 |
| `tracked_roots` | Number of retained and tracked roots | 20 |
| `velocity_count` | Number of evaluated velocities | 37 |
| `velocity_min_m_s` | Lower evaluated airspeed | m/s |
| `velocity_max_m_s` | Upper evaluated airspeed | m/s |
| `maximum_damping` | Maximum finite Nastran p--k damping parameter over retained roots and velocities | dimensionless |
| `strict_pass` | No finite positive damping in the screened range | `1` pass, `0` fail |

The 65 rows with `assessment_source=harmonized_rerun` each summarize 740 finite damping values (20 roots by 37 velocities), for 48,100 values in total.

`data/flutter/harmonized_case_summary.csv` is the exact 65-row subset with `assessment_source=harmonized_rerun`. It is provided as a convenient direct input for reproducing the topology-wise damping ranges.

## `data/flutter/harmonized_damping_rows.csv`

Grain: one tracked root and velocity result for each of the 65 harmonized cases (48,100 unique topology--case--root--velocity rows).

| Field | Definition | Unit |
|---|---|---|
| `topology` | Lattice family | categorical |
| `case_id` | Case number within topology | integer |
| `root_id` | Tracked p--k root identifier | integer, 1--20 |
| `velocity_m_s` | Evaluated airspeed | m/s |
| `damping` | Nastran p--k damping parameter | dimensionless |
| `frequency_hz` | Root frequency | Hz |
| `mach` | Mach number | dimensionless |
| `density_ratio` | Density ratio retained in the processed output | dimensionless |
| `reduced_frequency` | Reduced frequency | dimensionless |
| `inverse_reduced_frequency` | Inverse reduced frequency | dimensionless |
| `eigenvalue_real` | Real part of the retained eigenvalue | source solver units |
| `eigenvalue_imag` | Imaginary part of the retained eigenvalue | source solver units |

Each harmonized case contains 20 roots by 37 velocities. The casewise maximum of `damping` agrees with the corresponding row of `harmonized_case_summary.csv`.

## `data/study_constants.json`

This file records the common numerical geometry, material, screening, and flutter settings needed by the processed checks. Values are study inputs or derived wing quantities, not experimentally identified properties.

## FCC case-67 files

`case067_rootwise_comparison.csv` has one row for each of 20 tracked roots and compares the retained four-value and revised 18-value calculations. `case067_reduced_frequency_envelope.csv` records the revised reduced-frequency envelope per root. Damping is dimensionless, velocity is in m/s, frequency is in Hz, and reduced frequency is dimensionless.

## BCC selected root-stress files

`bcc_selected_root_stress_summary.csv` has one row for each of six selected BCC cases. Stress fields are in MPa; positions and edge lengths use the units stated in their column names. `bcc_selected_root_neighbours.csv` lists the neighboring element identifiers and stresses used to contextualize each retained peak.

The publication Figure 3 inputs are supplied at plot grain:

- `bcc_root_stress_tails.csv`: 6,000 rows, comprising descending ranks 1--1,000 for each selected case. `stress_mpa` is shell von Mises stress.
- `bcc_root_hotspots.csv`: 300 rows, comprising ranks 1--50 for each selected case. Coordinates `x_m`, `y_m`, and `z_m` locate each shell-element centroid; `is_case_maximum` identifies rank 1.
- `bcc_root_review_cases.csv`: six case-level rows containing the cell-size input, member-size ratio, retained peak, critical element, numerical stress screen, and modeled root-clamp cutoff.

These files describe localization in the discrete numerical model. They do not establish a physical stress singularity or justify changing feasibility labels.

## Geometry files

`representative_topology_geometry_segments.csv` is the self-contained,
plain-text authority used by the public plotting script.  Each `segment` row
stores the two three-dimensional beam endpoints; each `envelope` row stores
one ordered projected planform point in `x1_m` and `y1_m`.  `case_id`
distinguishes FCC70, BCC62, and SC53.

`representative_topology_geometry_segments.npz` contains six NumPy arrays:

- `fcc_070_segments`, `bcc_062_segments`, `sc_053_segments`: `float32` arrays with shape `(member_count, 2, 3)`. The second axis gives the two endpoints and the final axis gives Cartesian coordinates in metres.
- `fcc_070_envelope`, `bcc_062_envelope`, `sc_053_envelope`: `float32` arrays with shape `(1000, 2)` containing a two-dimensional wing-envelope outline in metres.

The centerlines are an undeformed finite-element representation. Shells, multipoint constraints, section radii, and fused solid junctions are not included.
