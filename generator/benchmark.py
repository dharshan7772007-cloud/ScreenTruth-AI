"""Reproducible 60-case visual benchmark generator across templates, defects, and difficulties."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from generator.defects import DEFECT_TYPES, infer_difficulty_from_seed
from generator.screenshot import DEFAULT_TASKS_DIR, generate_task
from generator.templates import TEMPLATES

BENCHMARK_SEEDS: tuple[int, ...] = (100, 200, 300, 400, 500)
DEFAULT_BENCHMARK_MANIFEST = Path("data/benchmark_manifest.json")


def build_benchmark_plan(
    seeds: tuple[int, ...] | list[int] = BENCHMARK_SEEDS,
) -> list[dict[str, Any]]:
    """Build the deterministic 60-case benchmark generation plan (3 templates × 4 defects × 5 seeds)."""
    if len(set(seeds)) != len(seeds):
        raise ValueError("Benchmark seeds must be distinct.")

    plan: list[dict[str, Any]] = []
    for template_name in TEMPLATES:
        for defect_type in DEFECT_TYPES:
            for seed in seeds:
                task_id = f"{template_name}_{defect_type}_seed_{seed}"
                plan.append(
                    {
                        "task_id": task_id,
                        "template_name": template_name,
                        "defect_type": defect_type,
                        "seed": int(seed),
                        "difficulty": infer_difficulty_from_seed(int(seed)),
                    }
                )
    return plan


def generate_benchmark_suite(
    output_dir: str | Path = DEFAULT_TASKS_DIR,
    manifest_path: str | Path = DEFAULT_BENCHMARK_MANIFEST,
    seeds: tuple[int, ...] | list[int] = BENCHMARK_SEEDS,
    *,
    overwrite: bool = False,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> dict[str, Any]:
    """Generate the 60 reproducible benchmark cases without disturbing unrelated existing tasks."""
    tasks_dir = Path(output_dir)
    tasks_dir.mkdir(parents=True, exist_ok=True)
    plan = build_benchmark_plan(seeds=seeds)

    generated_tasks: list[dict[str, Any]] = []
    skipped_count = 0
    created_count = 0
    total = len(plan)

    for idx, item in enumerate(plan, start=1):
        task_id = item["task_id"]
        json_path = tasks_dir / f"{task_id}.json"
        png_path = tasks_dir / f"{task_id}.png"

        if not overwrite and json_path.exists() and png_path.exists():
            task_record = json.loads(json_path.read_text(encoding="utf-8"))
            skipped_count += 1
        else:
            res = generate_task(
                template_name=item["template_name"],
                defect_type=item["defect_type"],
                seed=item["seed"],
                output_dir=tasks_dir,
                difficulty=item["difficulty"],
            )
            task_record = res["task"]
            created_count += 1

        generated_tasks.append(task_record)
        if progress_callback is not None:
            progress_callback(idx, total, task_id)

    difficulty_counts: dict[str, int] = {}
    template_counts: dict[str, int] = {}
    defect_counts: dict[str, int] = {}
    for task in generated_tasks:
        diff = str(task.get("difficulty", "easy"))
        tmpl = str(task.get("template_name", "unknown"))
        defect = str(task.get("defect_type", "unknown"))
        difficulty_counts[diff] = difficulty_counts.get(diff, 0) + 1
        template_counts[tmpl] = template_counts.get(tmpl, 0) + 1
        defect_counts[defect] = defect_counts.get(defect, 0) + 1

    manifest = {
        "benchmark_name": "ScreenTruth AI Benchmark v2 (60 Cases)",
        "total_tasks": len(generated_tasks),
        "seeds": [int(s) for s in seeds],
        "difficulty_counts": difficulty_counts,
        "template_counts": template_counts,
        "defect_counts": defect_counts,
        "task_ids": [t["task_id"] for t in generated_tasks],
    }
    manifest_file = Path(manifest_path)
    manifest_file.parent.mkdir(parents=True, exist_ok=True)
    manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    return {
        "manifest": manifest,
        "manifest_path": manifest_file.as_posix(),
        "created_count": created_count,
        "skipped_count": skipped_count,
        "tasks": generated_tasks,
    }


def load_benchmark_tasks(
    manifest_path: str | Path = DEFAULT_BENCHMARK_MANIFEST,
    tasks_dir: str | Path = DEFAULT_TASKS_DIR,
) -> list[dict[str, Any]]:
    """Load the benchmark tasks listed in manifest_path from tasks_dir."""
    mpath = Path(manifest_path)
    tdir = Path(tasks_dir)
    if not mpath.exists():
        return []
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    tasks: list[dict[str, Any]] = []
    for task_id in manifest.get("task_ids", []):
        jpath = tdir / f"{task_id}.json"
        if jpath.exists():
            tasks.append(json.loads(jpath.read_text(encoding="utf-8")))
    return tasks
