#!/usr/bin/env python3
"""Reproduce the principal numerical summaries reported in Paper 2."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

import numpy as np
from matplotlib.collections import LineCollection


ROOT = Path(__file__).resolve().parents[1]
OPTIMIZATION_CSV = ROOT / "data" / "optimization" / "evaluations_cases001_071.csv"
FLUTTER_CSV = ROOT / "data" / "flutter" / "common_screen_cases.csv"
STRESS_CSV = ROOT / "data" / "stress" / "bcc_selected_root_stress_summary.csv"
CASE67_CSV = ROOT / "data" / "flutter" / "case067_rootwise_comparison.csv"
STRESS_TAIL_CSV = ROOT / "data" / "stress" / "bcc_root_stress_tails.csv"
STRESS_HOTSPOT_CSV = ROOT / "data" / "stress" / "bcc_root_hotspots.csv"
STRESS_REVIEW_CSV = ROOT / "data" / "stress" / "bcc_root_review_cases.csv"
GEOMETRY_CSV = ROOT / "data" / "geometry" / "representative_topology_geometry_segments.csv"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def as_float(row: dict[str, str], field: str) -> float:
    value = row[field].strip()
    return float(value) if value else math.nan


def nondominated(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Return the finite two-objective minimization nondominated subset."""
    finite = [
        row
        for row in rows
        if math.isfinite(as_float(row, "mass_kg"))
        and math.isfinite(as_float(row, "compliance_Nm"))
    ]
    result: list[dict[str, str]] = []
    for candidate in finite:
        cmass = as_float(candidate, "mass_kg")
        ccomp = as_float(candidate, "compliance_Nm")
        dominated = any(
            as_float(other, "mass_kg") <= cmass
            and as_float(other, "compliance_Nm") <= ccomp
            and (
                as_float(other, "mass_kg") < cmass
                or as_float(other, "compliance_Nm") < ccomp
            )
            for other in finite
            if other is not candidate
        )
        if not dominated:
            result.append(candidate)
    return result


def summarize() -> dict[str, object]:
    rows = read_csv(OPTIMIZATION_CSV)
    flutter = read_csv(FLUTTER_CSV)
    stress = read_csv(STRESS_CSV)
    stress_tails = read_csv(STRESS_TAIL_CSV)
    stress_hotspots = read_csv(STRESS_HOTSPOT_CSV)
    case67 = read_csv(CASE67_CSV)

    by_topology: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_topology[row["topology"]].append(row)

    shared: dict[str, object] = {}
    for topology in ("FCC", "BCC", "SC"):
        subset = [row for row in by_topology[topology] if int(row["case_id"]) <= 10]
        shared[topology] = {
            "pairs": len(subset),
            "static_pass": sum(int(row["stored_feasible"]) for row in subset),
            "mean_mass_kg": fmean(as_float(row, "mass_kg") for row in subset),
            "mean_compliance_Nm": fmean(as_float(row, "compliance_Nm") for row in subset),
        }

    shared_keys = {
        topology: {
            int(row["case_id"]): (as_float(row, "a_m"), as_float(row, "t1_over_a"))
            for row in by_topology[topology]
            if int(row["case_id"]) <= 10
        }
        for topology in ("FCC", "BCC", "SC")
    }
    coordinate_match = all(
        shared_keys["FCC"][case] == shared_keys["BCC"][case] == shared_keys["SC"][case]
        for case in range(1, 11)
    )
    sc_lowest_mass = sum(
        min(
            (as_float(row, "mass_kg"), row["topology"])
            for row in rows
            if int(row["case_id"]) == case
        )[1]
        == "SC"
        for case in range(1, 11)
    )
    fcc_lowest_compliance = sum(
        min(
            (as_float(row, "compliance_Nm"), row["topology"])
            for row in rows
            if int(row["case_id"]) == case
        )[1]
        == "FCC"
        for case in range(1, 11)
    )
    all_three_static_pass = sum(
        all(
            next(
                int(row["stored_feasible"])
                for row in by_topology[topology]
                if int(row["case_id"]) == case
            )
            == 1
            for topology in ("FCC", "BCC", "SC")
        )
        for case in range(1, 11)
    )

    cutoff: dict[str, object] = {}
    pooled_cutoff_feasible: list[dict[str, str]] = []
    for topology in ("FCC", "BCC", "SC"):
        first = [row for row in by_topology[topology] if int(row["case_id"]) <= 51]
        first_feasible = [row for row in first if int(row["stored_feasible"]) == 1]
        added = [row for row in by_topology[topology] if int(row["case_id"]) >= 52]
        added_feasible = [row for row in added if int(row["stored_feasible"]) == 1]
        final_feasible = [row for row in by_topology[topology] if int(row["stored_feasible"]) == 1]
        pooled_cutoff_feasible.extend(first_feasible)
        cutoff[topology] = {
            "cases001_051": len(first),
            "static_pass_cases001_051": len(first_feasible),
            "within_topology_pf_cases001_051": len(nondominated(first_feasible)),
            "static_pass_cases052_071": len(added_feasible),
            "added_cases_on_final_pf": sum(
                1
                for row in nondominated(final_feasible)
                if int(row["case_id"]) >= 52
            ),
            "static_pass_cases001_071": len(final_feasible),
            "within_topology_pf_cases001_071": len(nondominated(final_feasible)),
        }

    pooled_front = nondominated(pooled_cutoff_feasible)
    pooled_counts = Counter(row["topology"] for row in pooled_front)
    for topology in ("FCC", "BCC", "SC"):
        cutoff[topology]["pooled_pf_cases001_051"] = pooled_counts[topology]

    flutter_by_source = Counter(row["assessment_source"] for row in flutter)
    flutter_by_topology: dict[str, object] = {}
    for topology in ("BCC", "FCC", "SC"):
        subset = [row for row in flutter if row["topology"] == topology]
        harmonized = [row for row in subset if row["assessment_source"] == "harmonized_rerun"]
        flutter_by_topology[topology] = {
            "common_screen_cases": len(subset),
            "strict_pass": sum(int(row["strict_pass"]) for row in subset),
            "harmonized_cases": len(harmonized),
            "harmonized_minimum_damping": min(as_float(row, "maximum_damping") for row in harmonized),
            "harmonized_maximum_damping": max(as_float(row, "maximum_damping") for row in harmonized),
        }

    case67_old_positive = [row for row in case67 if as_float(row, "oldMaxDamping") > 0]
    case67_new_positive = [row for row in case67 if as_float(row, "newMaxDamping") > 0]

    densities = {
        f"{topology}_{case:03d}": {
            "mass_kg": as_float(row, "mass_kg"),
            "compliance_Nm": as_float(row, "compliance_Nm"),
            "global_wing_envelope_relative_density": as_float(
                row, "global_wing_envelope_relative_density"
            ),
        }
        for topology, case in (("FCC", 66), ("BCC", 24), ("SC", 63))
        for row in by_topology[topology]
        if int(row["case_id"]) == case
    }

    return {
        "optimization": {
            "rows": len(rows),
            "rows_by_topology": {key: len(value) for key, value in by_topology.items()},
            "shared_coordinates_match": coordinate_match,
            "shared_summary": shared,
            "sc_lowest_mass_count": sc_lowest_mass,
            "fcc_lowest_compliance_count": fcc_lowest_compliance,
            "shared_pairs_static_pass_for_all_three": all_three_static_pass,
            "dataset_summary": cutoff,
            "pooled_pf_size_cases001_051": len(pooled_front),
            "near_equal_material_cases": densities,
        },
        "flutter": {
            "common_screen_rows": len(flutter),
            "strict_pass_rows": sum(int(row["strict_pass"]) for row in flutter),
            "rows_by_source": dict(sorted(flutter_by_source.items())),
            "harmonized_pointwise_value_count": 65 * 20 * 37,
            "by_topology": flutter_by_topology,
            "overall_maximum_damping": max(as_float(row, "maximum_damping") for row in flutter),
            "case067_old_positive_rootwise_maxima": len(case67_old_positive),
            "case067_new_positive_rootwise_maxima": len(case67_new_positive),
        },
        "bcc_root_stress": {
            "selected_cases": len(stress),
            "ranked_tail_rows": len(stress_tails),
            "hotspot_rows": len(stress_hotspots),
            "minimum_critical_span_y_mm": min(as_float(row, "critical_span_y_mm") for row in stress),
            "maximum_critical_span_y_mm": max(as_float(row, "critical_span_y_mm") for row in stress),
        },
    }


def make_mass_plot(rows: list[dict[str, str]], output: Path) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise SystemExit("Matplotlib is required for --plot") from exc

    colors = {"FCC": "#0072B2", "BCC": "#D55E00", "SC": "#009E73"}
    markers = {"FCC": "o", "BCC": "s", "SC": "^"}
    fig, ax = plt.subplots(figsize=(7.2, 5.2), constrained_layout=True)
    for topology in ("FCC", "BCC", "SC"):
        subset = [
            row
            for row in rows
            if row["topology"] == topology
            and int(row["case_id"]) <= 51
            and int(row["stored_feasible"]) == 1
        ]
        ax.scatter(
            [as_float(row, "mass_kg") for row in subset],
            [as_float(row, "compliance_Nm") for row in subset],
            label=topology,
            marker=markers[topology],
            color=colors[topology],
            s=34,
        )
    ax.set_xlabel("Two-wing mass (kg)")
    ax.set_ylabel("Static-trim compliance (N m)")
    ax.legend(frameon=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=200)
    plt.close(fig)


def make_publication_pareto_plot(rows: list[dict[str, str]], output_directory: Path) -> None:
    """Reproduce the manuscript's topology-specific and pooled four-panel figure."""
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise SystemExit("Matplotlib is required for --plot") from exc

    colors = {"FCC": "#0072B2", "BCC": "#D55E00", "SC": "#009E73"}
    panels = [
        (name, [row for row in rows if row["topology"] == name and int(row["case_id"]) <= 51])
        for name in ("FCC", "BCC", "SC")
    ]
    panels.append(("Pooled", [row for row in rows if int(row["case_id"]) <= 51]))
    fig, axes = plt.subplots(2, 2, figsize=(10.0, 7.3), constrained_layout=True)
    for ax, (name, subset) in zip(axes.flat, panels):
        feasible = [row for row in subset if int(row["stored_feasible"]) == 1]
        violating = [row for row in subset if int(row["stored_feasible"]) == 0]
        front = nondominated(feasible)
        front_keys = {(row["topology"], row["case_id"]) for row in front}
        dominated = [row for row in feasible if (row["topology"], row["case_id"]) not in front_keys]
        ax.scatter([as_float(row, "mass_kg") for row in violating], [as_float(row, "compliance_Nm") for row in violating], marker="x", color="#8C9399", s=24, label="Infeasible")
        ax.scatter([as_float(row, "mass_kg") for row in dominated], [as_float(row, "compliance_Nm") for row in dominated], facecolors="none", edgecolors="#0067A5", s=28, label="Feasible, dominated")
        ordered = sorted(front, key=lambda row: as_float(row, "mass_kg"))
        ax.plot([as_float(row, "mass_kg") for row in ordered], [as_float(row, "compliance_Nm") for row in ordered], color="#1A1A1A", linewidth=1.0)
        for row in ordered:
            ax.scatter(as_float(row, "mass_kg"), as_float(row, "compliance_Nm"), color=colors.get(row["topology"], "#1A1A1A"), s=36, zorder=4)
        ax.set_title(f"{name} observed set", fontweight="bold")
        ax.set_xlabel("Two-wing mass [kg]")
        ax.set_ylabel("Two-wing trim compliance [N m]")
        ax.grid(True, color="#D9DDE1", linewidth=0.6)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=2, frameon=False)
    output_directory.mkdir(parents=True, exist_ok=True)
    for suffix in ("png", "pdf"):
        fig.savefig(output_directory / f"lattice_topology_observed_pareto.{suffix}", dpi=240, bbox_inches="tight")
    plt.close(fig)


def make_geometry_plot(output_directory: Path) -> None:
    """Render the three public undeformed CBEAM centreline networks."""
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise SystemExit("Matplotlib is required for --plot") from exc

    rows = read_csv(GEOMETRY_CSV)
    panels = (("FCC70", "FCC case 70"), ("BCC62", "BCC case 62"), ("SC53", "SC case 53"))
    fig, axes = plt.subplots(1, 3, figsize=(11.0, 3.8), constrained_layout=True)
    for ax, (key, title) in zip(axes, panels):
        case_rows = [row for row in rows if row["case_id"] == key]
        segments = np.asarray([
            [[float(row["x1_m"]), float(row["y1_m"]), float(row["z1_m"])],
             [float(row["x2_m"]), float(row["y2_m"]), float(row["z2_m"])]]
            for row in case_rows if row["record_type"] == "segment"
        ])
        envelope = np.asarray([
            [float(row["x1_m"]), float(row["y1_m"])]
            for row in case_rows if row["record_type"] == "envelope"
        ])
        ax.add_collection(LineCollection(segments[:, :, :2], colors="#5A6670", linewidths=0.08, alpha=0.32))
        ax.plot(envelope[:, 0], envelope[:, 1], color="#2F2F2F", linewidth=0.9)
        ax.set_title(title)
        ax.set_aspect("equal", adjustable="box")
        ax.autoscale_view()
        ax.axis("off")
    output_directory.mkdir(parents=True, exist_ok=True)
    for suffix in ("png", "pdf"):
        fig.savefig(output_directory / f"representative_topology_halfwing_geometries.{suffix}", dpi=240, bbox_inches="tight")
    plt.close(fig)


def make_stress_plots(output_directory: Path) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise SystemExit("Matplotlib is required for --plot") from exc

    tails = read_csv(STRESS_TAIL_CSV)
    hotspots = read_csv(STRESS_HOTSPOT_CSV)
    review = {int(row["case"]): row for row in read_csv(STRESS_REVIEW_CSV)}
    cases = sorted(review)
    colors = plt.get_cmap("tab10")

    fig, ax = plt.subplots(figsize=(7.4, 5.1), constrained_layout=True)
    for index, case in enumerate(cases):
        subset = [row for row in tails if int(row["case"]) == case]
        ax.plot(
            [int(row["rank"]) for row in subset],
            [float(row["stress_mpa"]) for row in subset],
            label=f"BCC {case}",
            color=colors(index),
            linewidth=1.4,
        )
    ax.axhline(220.0, color="#B2182B", linestyle="--", linewidth=1.2, label="220 MPa screen")
    ax.set_xscale("log")
    ax.set_xlabel("Descending shell-element stress rank")
    ax.set_ylabel("Shell von Mises stress (MPa)")
    ax.legend(frameon=False, ncol=2)
    ax.grid(True, which="both", color="#E1E5EA", linewidth=0.6)
    output_directory.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_directory / "bcc_root_stress_tails.png", dpi=200)
    fig.savefig(output_directory / "bcc_suspicious_points_stress_tail.pdf")
    plt.close(fig)

    fig, axes = plt.subplots(2, 3, figsize=(9.2, 6.1), sharex=True, sharey=True)
    scatter = None
    for ax, case in zip(axes.flat, cases):
        subset = [row for row in hotspots if int(row["case"]) == case]
        scatter = ax.scatter(
            [float(row["x_m"]) for row in subset],
            [1000.0 * float(row["y_m"]) for row in subset],
            c=[float(row["stress_mpa"]) for row in subset],
            cmap="viridis",
            vmin=175.0,
            vmax=240.0,
            s=18,
        )
        maximum = next(row for row in subset if row["is_case_maximum"].lower() == "true")
        ax.scatter(
            [float(maximum["x_m"])],
            [1000.0 * float(maximum["y_m"])],
            marker="*",
            s=70,
            color="#D73027",
            edgecolor="white",
            linewidth=0.5,
        )
        ax.axhline(float(review[case]["root_clamp_cutoff_mm"]), color="#B2182B", linestyle="--", linewidth=0.8)
        ax.set_title(f"BCC case {case}", pad=8)
        ax.grid(True, color="#E1E5EA", linewidth=0.5)
    for ax in axes[-1, :]:
        ax.set_xlabel("Chordwise coordinate, x (m)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Spanwise coordinate, y (mm)")
    fig.suptitle("Highest-stress shell elements near the modeled root", y=0.99)
    fig.subplots_adjust(left=0.08, right=0.88, bottom=0.09, top=0.88, wspace=0.18, hspace=0.28)
    if scatter is not None:
        colorbar = fig.colorbar(scatter, ax=axes.ravel().tolist(), fraction=0.03, pad=0.03)
        colorbar.set_label("Shell von Mises stress (MPa)")
    fig.savefig(output_directory / "bcc_root_hotspots.png", dpi=200)
    fig.savefig(output_directory / "bcc_suspicious_points_root_hotspots.pdf")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="write outputs/reproduced_summary.json")
    parser.add_argument("--plot", action="store_true", help="write outputs/mass_compliance_cases001_051.png")
    args = parser.parse_args()

    summary = summarize()
    rendered = json.dumps(summary, indent=2, sort_keys=True, allow_nan=False)
    print(rendered)

    if args.write:
        output = ROOT / "outputs" / "reproduced_summary.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    if args.plot:
        make_mass_plot(read_csv(OPTIMIZATION_CSV), ROOT / "outputs" / "mass_compliance_cases001_051.png")
        make_publication_pareto_plot(read_csv(OPTIMIZATION_CSV), ROOT / "outputs")
        make_geometry_plot(ROOT / "outputs")
        make_stress_plots(ROOT / "outputs")


if __name__ == "__main__":
    main()
