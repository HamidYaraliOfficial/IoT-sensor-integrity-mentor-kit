"""Run one or all of the ten small offline training projects."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Callable

from .common import build_context, ensure_dir, write_json
from .projects import (
    project_01_data_contract,
    project_02_message_authentication,
    project_03_statistical_baseline,
    project_04_replay_timeline,
    project_05_sensor_freezing,
    project_06_gradual_drift,
    project_07_peer_context,
    project_08_dataset_card,
    project_09_event_evaluation,
    project_10_sqlite_evidence,
)

Project = Callable[..., dict[str, Any]]

PROJECTS: dict[str, Project] = {
    "01": project_01_data_contract,
    "02": project_02_message_authentication,
    "03": project_03_statistical_baseline,
    "04": project_04_replay_timeline,
    "05": project_05_sensor_freezing,
    "06": project_06_gradual_drift,
    "07": project_07_peer_context,
    "08": project_08_dataset_card,
    "09": project_09_event_evaluation,
    "10": project_10_sqlite_evidence,
}


def run_project(
    project_id: str,
    output_dir: str | Path = "artifacts/small_projects",
    *,
    seed: int = 42,
) -> dict[str, Any]:
    """Run one project with a shared reproducible synthetic context."""
    key = str(project_id).zfill(2)
    if key not in PROJECTS:
        raise ValueError(f"Unknown project_id: {project_id}")
    data, metadata = build_context(seed)
    folder = ensure_dir(Path(output_dir) / f"project_{key}")
    return PROJECTS[key](
        folder,
        seed=seed,
        data=data,
        metadata=metadata,
    )


def run_all(
    output_dir: str | Path = "artifacts/small_projects",
    *,
    seed: int = 42,
) -> dict[str, Any]:
    """Run all ten projects against the same immutable dataset fingerprint."""
    target = ensure_dir(output_dir)
    data, metadata = build_context(seed)
    results: dict[str, Any] = {}
    for project_id, function in PROJECTS.items():
        folder = ensure_dir(target / f"project_{project_id}")
        results[project_id] = function(
            folder,
            seed=seed,
            data=data,
            metadata=metadata,
        )
    summary = {
        "status": "completed",
        "seed": seed,
        "dataset_id": metadata["dataset_id"],
        "projects_completed": len(results),
        "results": results,
        "limitations": [
            "All sample data are synthetic and educational.",
            "Passing this bundle does not replace independent Windows/Linux acceptance or hardware-in-the-loop tests.",
        ],
    }
    write_json(target / "summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Run offline IoT sensor-integrity mini projects")
    parser.add_argument("--project", choices=sorted(PROJECTS), default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/small_projects"))
    args = parser.parse_args()
    if args.project:
        result = run_project(args.project, args.output_dir, seed=args.seed)
        print(result)
    else:
        summary = run_all(args.output_dir, seed=args.seed)
        print({"status": summary["status"], "projects_completed": summary["projects_completed"]})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
