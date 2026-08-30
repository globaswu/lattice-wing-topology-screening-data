#!/usr/bin/env python3
"""Validate data integrity, manuscript-level claims, and release sanitization."""

from __future__ import annotations

import csv
from collections import Counter
import json
import math
import re
import sys
from pathlib import Path

from reproduce_results import ROOT, read_csv, summarize


TEXT_SUFFIXES = {".csv", ".json", ".md", ".py", ".txt", ".cff", ""}
FORBIDDEN_PATTERNS = {
    "absolute Windows path": re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]"),
    "UNC path": re.compile(r"\\\\[^\s]+"),
    "IPv4 address": re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])"),
    "ISO timestamp": re.compile(r"\b20\d{2}-\d{2}-\d{2}[Tt][0-9:.+-]+"),
    "64-character hexadecimal digest": re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{64}(?![0-9A-Fa-f])"),
    "operational trial path": re.compile(r"aeroverify[/\\]nastran[/\\]trials", re.IGNORECASE),
}


def assert_unique(rows: list[dict[str, str]], fields: tuple[str, ...], label: str) -> None:
    keys = [tuple(row[field] for field in fields) for row in rows]
    if len(keys) != len(set(keys)):
        raise AssertionError(f"{label}: duplicate key in {fields}")


def assert_close(actual: float, expected: float, tolerance: float = 1e-9) -> None:
    if not math.isclose(actual, expected, rel_tol=tolerance, abs_tol=tolerance):
        raise AssertionError(f"expected {expected}, found {actual}")


def scan_release() -> list[str]:
    findings: list[str] = []
    ignored_parts = {".git", "outputs", "__pycache__"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in ignored_parts for part in path.parts):
            continue
        if path.resolve() == Path(__file__).resolve():
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {"LICENSE-CODE"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for label, pattern in FORBIDDEN_PATTERNS.items():
            if pattern.search(text):
                findings.append(f"{path.relative_to(ROOT)}: {label}")
    return findings


def validate() -> None:
    optimization = read_csv(ROOT / "data" / "optimization" / "evaluations_cases001_071.csv")
    flutter = read_csv(ROOT / "data" / "flutter" / "common_screen_cases.csv")
    stress = read_csv(ROOT / "data" / "stress" / "bcc_selected_root_stress_summary.csv")

    if len(optimization) != 213:
        raise AssertionError(f"optimization row count: expected 213, found {len(optimization)}")
    assert_unique(optimization, ("topology", "case_id"), "optimization")
    if {row["topology"] for row in optimization} != {"FCC", "BCC", "SC"}:
        raise AssertionError("optimization topology domain is invalid")
    for topology in ("FCC", "BCC", "SC"):
        cases = sorted(int(row["case_id"]) for row in optimization if row["topology"] == topology)
        if cases != list(range(1, 72)):
            raise AssertionError(f"{topology}: cases are not exactly 1--71")
    for row in optimization:
        if row["stored_feasible"] not in {"0", "1"}:
            raise AssertionError("stored_feasible is outside {0,1}")
        if row["stored_constraint"] not in {"-1", "1"}:
            raise AssertionError("stored_constraint is outside {-1,1}")
        if (row["stored_feasible"] == "1") != (row["stored_constraint"] == "-1"):
            raise AssertionError(f"label contradiction for {row['topology']} case {row['case_id']}")

    if len(flutter) != 92:
        raise AssertionError(f"flutter row count: expected 92, found {len(flutter)}")
    assert_unique(flutter, ("topology", "case_id"), "flutter")
    if any(row["strict_pass"] != "1" for row in flutter):
        raise AssertionError("a common-screen flutter row is not a strict pass")
    if any(float(row["maximum_damping"]) > 0 for row in flutter):
        raise AssertionError("a common-screen flutter maximum is positive")
    harmonized = [row for row in flutter if row["assessment_source"] == "harmonized_rerun"]
    if len(harmonized) != 65:
        raise AssertionError(f"harmonized row count: expected 65, found {len(harmonized)}")
    if sum(int(row["tracked_roots"]) * int(row["velocity_count"]) for row in harmonized) != 48100:
        raise AssertionError("harmonized pointwise-value count is not 48,100")

    harmonized_direct = read_csv(ROOT / "data" / "flutter" / "harmonized_case_summary.csv")
    if harmonized_direct != harmonized:
        raise AssertionError("harmonized_case_summary.csv is not the exact harmonized subset")

    damping_rows = read_csv(ROOT / "data" / "flutter" / "harmonized_damping_rows.csv")
    if len(damping_rows) != 48100:
        raise AssertionError(f"damping row count: expected 48,100, found {len(damping_rows)}")
    assert_unique(damping_rows, ("topology", "case_id", "root_id", "velocity_m_s"), "damping rows")
    damping_by_case: dict[tuple[str, str], list[dict[str, str]]] = {}
    for row in damping_rows:
        damping_by_case.setdefault((row["topology"], row["case_id"]), []).append(row)
    if len(damping_by_case) != 65:
        raise AssertionError(f"damping curves: expected 65 cases, found {len(damping_by_case)}")
    summary_by_case = {(row["topology"], row["case_id"]): row for row in harmonized_direct}
    if set(damping_by_case) != set(summary_by_case):
        raise AssertionError("damping curve keys do not match the harmonized summary")
    for key, rows in damping_by_case.items():
        if len(rows) != 740:
            raise AssertionError(f"{key}: expected 740 damping rows, found {len(rows)}")
        roots = {int(row["root_id"]) for row in rows}
        if roots != set(range(1, 21)):
            raise AssertionError(f"{key}: root identifiers are not exactly 1--20")
        for root_id in roots:
            velocities = [float(row["velocity_m_s"]) for row in rows if int(row["root_id"]) == root_id]
            if len(velocities) != 37:
                raise AssertionError(f"{key}, root {root_id}: expected 37 velocities")
        maximum = max(float(row["damping"]) for row in rows)
        assert_close(maximum, float(summary_by_case[key]["maximum_damping"]), tolerance=5e-12)

    incomplete = [row for row in optimization if row["component_stress_output_available"] == "0"]
    if [(row["topology"], row["case_id"], row["stored_feasible"]) for row in incomplete] != [("FCC", "32", "0")]:
        raise AssertionError("FCC case 32 is not the sole incomplete, stored-infeasible component record")
    if sum(int(row["density_usable"]) for row in optimization) != 211:
        raise AssertionError("expected 211 density-usable optimization rows")
    density_exclusions = {
        (row["topology"], row["case_id"])
        for row in optimization
        if row["density_usable"] == "0"
    }
    if density_exclusions != {("FCC", "5"), ("FCC", "32")}:
        raise AssertionError(f"unexpected density exclusions: {sorted(density_exclusions)}")
    constants = json.loads((ROOT / "data" / "study_constants.json").read_text(encoding="utf-8"))
    density_constants = constants["global_density_postprocessing"]
    skin_mass = float(density_constants["standard_half_wing_skin_mass_kg"])
    material_density = float(density_constants["constituent_density_kg_m3"])
    envelope_volume = float(density_constants["half_wing_envelope_volume_m3"])
    for row in optimization:
        if row["density_usable"] != "1":
            continue
        inferred = ((float(row["mass_kg"]) / 2.0 - skin_mass) / material_density) / envelope_volume
        assert_close(inferred, float(row["global_wing_envelope_relative_density"]), tolerance=2e-12)

    feasible_keys = {
        (row["topology"], row["case_id"])
        for row in optimization
        if row["stored_feasible"] == "1"
    }
    flutter_keys = {(row["topology"], row["case_id"]) for row in flutter}
    if flutter_keys != feasible_keys:
        raise AssertionError("the 92 common-screen keys do not exactly match the stored-feasible optimization keys")

    expected_stress_counts = {
        "FCC": Counter(
            {
                "stress_within_limit": 33,
                "skin_stress_only": 18,
                "lattice_stress_only": 5,
                "skin_and_lattice_stress": 14,
                "stress_data_incomplete": 1,
            }
        ),
        "BCC": Counter(
            {
                "stress_within_limit": 27,
                "skin_stress_only": 29,
                "skin_and_lattice_stress": 15,
            }
        ),
        "SC": Counter(
            {
                "stress_within_limit": 32,
                "skin_stress_only": 26,
                "skin_and_lattice_stress": 13,
            }
        ),
    }
    for topology, expected in expected_stress_counts.items():
        actual = Counter(row["stress_state"] for row in optimization if row["topology"] == topology)
        if actual != expected:
            raise AssertionError(f"{topology} stress-state counts: expected {expected}, found {actual}")
    for topology, expected_rejections in (("BCC", 8), ("SC", 6)):
        rejected_continuations = [
            row
            for row in optimization
            if row["topology"] == topology
            and int(row["case_id"]) >= 52
            and row["stored_feasible"] == "0"
        ]
        if len(rejected_continuations) != expected_rejections or any(
            row["stress_state"] != "skin_stress_only" for row in rejected_continuations
        ):
            raise AssertionError(f"{topology} continuation rejections are not all shell-screen associations")

    if len(stress) != 6:
        raise AssertionError(f"BCC selected stress row count: expected 6, found {len(stress)}")
    assert_unique(stress, ("case",), "BCC selected stress")

    review = read_csv(ROOT / "data" / "stress" / "bcc_root_review_cases.csv")
    tails = read_csv(ROOT / "data" / "stress" / "bcc_root_stress_tails.csv")
    hotspots = read_csv(ROOT / "data" / "stress" / "bcc_root_hotspots.csv")
    expected_review_cases = {2, 8, 27, 29, 51, 54}
    if {int(row["case"]) for row in review} != expected_review_cases or len(review) != 6:
        raise AssertionError("BCC root-review case inventory is incorrect")
    assert_unique(review, ("case",), "BCC root-review cases")
    if len(tails) != 6000:
        raise AssertionError(f"BCC root-stress tails: expected 6,000 rows, found {len(tails)}")
    assert_unique(tails, ("case", "rank"), "BCC root-stress tails")
    if len(hotspots) != 300:
        raise AssertionError(f"BCC root hotspots: expected 300 rows, found {len(hotspots)}")
    assert_unique(hotspots, ("case", "rank"), "BCC root hotspots")
    review_by_case = {int(row["case"]): row for row in review}
    for case in expected_review_cases:
        case_tails = sorted(
            (row for row in tails if int(row["case"]) == case), key=lambda row: int(row["rank"])
        )
        if [int(row["rank"]) for row in case_tails] != list(range(1, 1001)):
            raise AssertionError(f"BCC case {case}: stress-tail ranks are not exactly 1--1,000")
        tail_values = [float(row["stress_mpa"]) for row in case_tails]
        if any(lhs < rhs for lhs, rhs in zip(tail_values, tail_values[1:])):
            raise AssertionError(f"BCC case {case}: stress tail is not nonincreasing")
        assert_close(tail_values[0], float(review_by_case[case]["max_skin_mpa"]), tolerance=1e-9)
        case_hotspots = [row for row in hotspots if int(row["case"]) == case]
        if len(case_hotspots) != 50 or sum(row["is_case_maximum"].lower() == "true" for row in case_hotspots) != 1:
            raise AssertionError(f"BCC case {case}: hotspot inventory is invalid")
        hotspot_maximum = next(row for row in case_hotspots if row["is_case_maximum"].lower() == "true")
        if int(hotspot_maximum["rank"]) != 1:
            raise AssertionError(f"BCC case {case}: flagged maximum is not rank 1")
        assert_close(float(hotspot_maximum["stress_mpa"]), tail_values[0], tolerance=1e-9)
        if not math.isclose(float(review_by_case[case]["root_clamp_cutoff_mm"]), 0.4943, abs_tol=1e-12):
            raise AssertionError(f"BCC case {case}: root-clamp cutoff is inconsistent")

    summary = summarize()
    optimization_summary = summary["optimization"]
    flutter_summary = summary["flutter"]
    if optimization_summary["shared_coordinates_match"] is not True:
        raise AssertionError("the first ten coordinates do not match")
    if optimization_summary["sc_lowest_mass_count"] != 10:
        raise AssertionError("SC is not the lowest-mass topology at all ten shared inputs")
    if optimization_summary["fcc_lowest_compliance_count"] != 10:
        raise AssertionError("FCC is not the lowest-compliance topology at all ten shared inputs")
    if optimization_summary["shared_pairs_static_pass_for_all_three"] != 0:
        raise AssertionError("a shared pair unexpectedly passes the static screen for all topologies")

    expected_dataset = {
        "FCC": (13, 8, 8, 20, 20, 33, 26),
        "BCC": (15, 10, 0, 12, 8, 27, 17),
        "SC": (18, 10, 9, 14, 8, 32, 8),
    }
    for topology, expected in expected_dataset.items():
        row = optimization_summary["dataset_summary"][topology]
        actual = (
            row["static_pass_cases001_051"],
            row["within_topology_pf_cases001_051"],
            row["pooled_pf_cases001_051"],
            row["static_pass_cases052_071"],
            row["added_cases_on_final_pf"],
            row["static_pass_cases001_071"],
            row["within_topology_pf_cases001_071"],
        )
        if actual != expected:
            raise AssertionError(f"{topology} dataset summary: expected {expected}, found {actual}")

    expected_harmonized = {
        "BCC": (15, -1.374785e-6, -3.6565278e-7),
        "FCC": (32, -3.934688e-6, -4.04523e-7),
        "SC": (18, -1.7070887e-4, -4.2481376e-6),
    }
    for topology, (count, minimum, maximum) in expected_harmonized.items():
        row = flutter_summary["by_topology"][topology]
        if row["harmonized_cases"] != count:
            raise AssertionError(f"{topology} harmonized count is incorrect")
        assert_close(row["harmonized_minimum_damping"], minimum, tolerance=5e-12)
        assert_close(row["harmonized_maximum_damping"], maximum, tolerance=5e-12)

    case67 = read_csv(ROOT / "data" / "flutter" / "case067_rootwise_comparison.csv")
    case67_by_point = {int(row["point"]): row for row in case67}
    if len(case67_by_point) != 20:
        raise AssertionError("case-67 rootwise comparison does not contain 20 unique points")
    expected_case67 = {
        3: (2.2834729e-5, -8.5449944e-6, 23, 0),
        4: (0.03200744, -0.0078555096, 32, 0),
    }
    for point, expected in expected_case67.items():
        row = case67_by_point[point]
        actual = (
            float(row["oldMaxDamping"]),
            float(row["newMaxDamping"]),
            int(row["oldPositiveCount"]),
            int(row["newPositiveCount"]),
        )
        for actual_value, expected_value in zip(actual[:2], expected[:2]):
            assert_close(actual_value, expected_value, tolerance=5e-12)
        if actual[2:] != expected[2:]:
            raise AssertionError(f"case-67 point {point} positive-row counts are incorrect")
    if any(float(row["newMaxDamping"]) > 0 for row in case67):
        raise AssertionError("case-67 revised rootwise maximum is positive")

    representative = read_csv(ROOT / "data" / "geometry" / "representative_designs.csv")
    representative_keys = {(row["topology"], int(row["case_id"])) for row in representative}
    if representative_keys != {("FCC", 70), ("BCC", 62), ("SC", 53)}:
        raise AssertionError(f"unexpected representative geometry cases: {representative_keys}")
    for topology, case_id in representative_keys:
        final_feasible = [
            row
            for row in optimization
            if row["topology"] == topology
            and int(row["case_id"]) >= 52
            and row["stored_feasible"] == "1"
            and row["pareto_within_topology_case071"] == "1"
        ]
        lowest_mass = min(final_feasible, key=lambda row: float(row["mass_kg"]))
        if int(lowest_mass["case_id"]) != case_id:
            raise AssertionError(f"{topology}: representative is not the lower-mass continuation endpoint")

    try:
        import numpy as np
    except ImportError as exc:
        raise AssertionError("NumPy is required to validate the geometry archive") from exc
    geometry_path = ROOT / "data" / "geometry" / "representative_topology_geometry_segments.npz"
    geometry = np.load(geometry_path, allow_pickle=False)
    expected_arrays = {
        "fcc_070_segments",
        "fcc_070_envelope",
        "bcc_062_segments",
        "bcc_062_envelope",
        "sc_053_segments",
        "sc_053_envelope",
    }
    if set(geometry.files) != expected_arrays:
        raise AssertionError("geometry archive array names are incorrect")
    for name in geometry.files:
        array = geometry[name]
        if not np.isfinite(array).all():
            raise AssertionError(f"geometry array {name} contains nonfinite values")
        if name.endswith("_segments") and (array.ndim != 3 or array.shape[1:] != (2, 3)):
            raise AssertionError(f"geometry segment array {name} has shape {array.shape}")
        if name.endswith("_envelope") and (array.ndim != 2 or array.shape[1] != 2):
            raise AssertionError(f"geometry envelope array {name} has shape {array.shape}")

    privacy_findings = scan_release()
    if privacy_findings:
        raise AssertionError("release privacy scan failed:\n" + "\n".join(privacy_findings))

    oversized = [path for path in ROOT.rglob("*") if path.is_file() and path.stat().st_size >= 100_000_000]
    if oversized:
        raise AssertionError("files meet or exceed GitHub's 100 MB limit: " + ", ".join(str(path) for path in oversized))


def main() -> None:
    try:
        validate()
    except (AssertionError, KeyError, ValueError) as exc:
        print(f"VALIDATION FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    print("VALIDATION PASSED: schemas, keys, manuscript-level counts, and sanitization checks are consistent.")


if __name__ == "__main__":
    main()
