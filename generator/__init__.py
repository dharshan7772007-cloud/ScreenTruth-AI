"""ScreenTruth AI synthetic website screenshot and ground-truth generator package."""

from generator.benchmark import (
    BENCHMARK_SEEDS,
    DEFAULT_BENCHMARK_MANIFEST,
    build_benchmark_plan,
    generate_benchmark_suite,
    load_benchmark_tasks,
)
from generator.defects import (
    DEFECT_TYPES,
    DIFFICULTY_LEVELS,
    DefectPayload,
    create_defect,
    infer_difficulty_from_seed,
)
from generator.screenshot import (
    ChromiumUnavailableError,
    DEFAULT_REPORTS_DIR,
    DEFAULT_TASKS_DIR,
    ScreenshotGenerationError,
    check_playwright_chromium,
    ensure_output_dirs,
    generate_task,
    render_html_to_png,
)
from generator.templates import TEMPLATES, build_template_spec, render_template_html

__all__ = [
    "TEMPLATES",
    "DEFECT_TYPES",
    "DIFFICULTY_LEVELS",
    "BENCHMARK_SEEDS",
    "DEFAULT_BENCHMARK_MANIFEST",
    "DefectPayload",
    "DEFAULT_TASKS_DIR",
    "DEFAULT_REPORTS_DIR",
    "ChromiumUnavailableError",
    "ScreenshotGenerationError",
    "build_template_spec",
    "render_template_html",
    "create_defect",
    "infer_difficulty_from_seed",
    "check_playwright_chromium",
    "ensure_output_dirs",
    "render_html_to_png",
    "generate_task",
    "build_benchmark_plan",
    "generate_benchmark_suite",
    "load_benchmark_tasks",
]
