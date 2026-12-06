"""Playwright Chromium screenshot renderer and reproducible task generator."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from PIL import Image
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from generator.defects import DEFECT_TYPES, create_defect
from generator.templates import TEMPLATES, build_template_spec, render_template_html

DEFAULT_TASKS_DIR = Path("data/tasks")
DEFAULT_REPORTS_DIR = Path("reports")


class ChromiumUnavailableError(RuntimeError):
    """Raised when Playwright Chromium is missing or cannot be launched."""


class ScreenshotGenerationError(RuntimeError):
    """Raised when HTML rendering or PNG verification fails."""


def ensure_output_dirs(
    tasks_dir: str | Path = DEFAULT_TASKS_DIR,
    reports_dir: str | Path = DEFAULT_REPORTS_DIR,
) -> tuple[Path, Path]:
    """Create required output directories if they do not already exist."""
    tasks_path = Path(tasks_dir)
    reports_path = Path(reports_dir)
    tasks_path.mkdir(parents=True, exist_ok=True)
    reports_path.mkdir(parents=True, exist_ok=True)
    return tasks_path, reports_path


def _is_missing_browser_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    markers = (
        "executable doesn't exist",
        "browserType.launch",
        "playwright install",
        "failed to launch",
        "cannot find",
        "no such file",
    )
    return any(marker.lower() in msg for marker in markers)


def _check_chromium_worker() -> tuple[bool, str]:
    try:
        with sync_playwright() as p:
            exec_path = Path(p.chromium.executable_path)
            if not exec_path.exists():
                return (
                    False,
                    f"Chromium executable not found at '{exec_path}'. "
                    "Run '.venv\\Scripts\\playwright.exe install chromium' to install it.",
                )
            return True, str(exec_path)
    except PlaywrightError as exc:
        return (
            False,
            f"Playwright Chromium check failed: {exc}. "
            "Run '.venv\\Scripts\\playwright.exe install chromium' to install Chromium.",
        )
    except Exception as exc:  # pragma: no cover - defensive fallback
        return False, f"Unexpected error checking Playwright Chromium: {exc}"


def check_playwright_chromium() -> tuple[bool, str]:
    """Check whether Playwright Chromium is installed and accessible."""
    with ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(_check_chromium_worker).result()


def _render_png_worker(
    html_content: str,
    output_path: Path,
    width: int,
    height: int,
) -> None:
    try:
        with sync_playwright() as p:
            exec_path = Path(p.chromium.executable_path)
            if not exec_path.exists():
                raise ChromiumUnavailableError(
                    f"Playwright Chromium executable not found at '{exec_path}'. "
                    "Install it with: playwright install chromium"
                )

            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(
                    viewport={"width": width, "height": height},
                    device_scale_factor=1,
                )
                page.set_content(html_content, wait_until="load")
                page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
                page.screenshot(path=str(output_path), full_page=True)
            finally:
                browser.close()
    except ChromiumUnavailableError:
        raise
    except PlaywrightError as exc:
        if _is_missing_browser_error(exc):
            raise ChromiumUnavailableError(
                f"Unable to launch Playwright Chromium ({exc}). "
                "Please install Chromium using: playwright install chromium"
            ) from exc
        raise ScreenshotGenerationError(
            f"Playwright failed while rendering screenshot: {exc}"
        ) from exc
    except Exception as exc:
        raise ScreenshotGenerationError(
            f"Unexpected failure during screenshot rendering: {exc}"
        ) from exc


def render_html_to_png(
    html_content: str,
    output_path: str | Path,
    width: int = 1280,
    height: int = 860,
) -> Path:
    """Render an HTML document to a PNG file via headless Playwright Chromium."""
    if not html_content or not html_content.strip():
        raise ValueError("Cannot render empty HTML content.")

    target_path = Path(output_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    # Run Playwright in a dedicated worker thread so Streamlit's asyncio loop never conflicts.
    with ThreadPoolExecutor(max_workers=1) as executor:
        executor.submit(_render_png_worker, html_content, target_path, width, height).result()

    if not target_path.exists() or target_path.stat().st_size == 0:
        raise ScreenshotGenerationError(
            f"Screenshot file was not created properly at '{target_path}'."
        )

    try:
        with Image.open(target_path) as img:
            img.verify()
    except Exception as exc:
        raise ScreenshotGenerationError(
            f"Generated PNG at '{target_path}' failed Pillow verification: {exc}"
        ) from exc

    return target_path


def generate_task(
    template_name: str,
    defect_type: str,
    seed: int,
    output_dir: str | Path = DEFAULT_TASKS_DIR,
    difficulty: str | None = None,
) -> dict[str, Any]:
    """Generate a reproducible screenshot PNG and independent ground-truth task JSON."""
    if template_name not in TEMPLATES:
        raise ValueError(
            f"Invalid template '{template_name}'. Available templates: {', '.join(TEMPLATES.keys())}."
        )
    if defect_type not in DEFECT_TYPES:
        raise ValueError(
            f"Invalid defect type '{defect_type}'. Available defects: {', '.join(DEFECT_TYPES.keys())}."
        )
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError(f"Seed must be an integer, got {type(seed).__name__}.")

    tasks_path, _ = ensure_output_dirs(tasks_dir=output_dir)
    task_id = f"{template_name}_{defect_type}_seed_{seed}"

    spec = build_template_spec(template_name=template_name, seed=seed, difficulty=difficulty)
    defect = create_defect(
        template_name=template_name,
        defect_type=defect_type,
        spec=spec,
        seed=seed,
        difficulty=difficulty,
    )
    html_content = render_template_html(
        template_name=template_name,
        spec=spec,
        defect_overrides=defect.overrides,
    )

    png_path = tasks_path / f"{task_id}.png"
    json_path = tasks_path / f"{task_id}.json"

    render_html_to_png(html_content=html_content, output_path=png_path)

    task_record: dict[str, Any] = {
        "task_id": task_id,
        "template_name": template_name,
        "defect_type": defect_type,
        "difficulty": defect.difficulty,
        "layout_variant": spec.get("layout_variant", "standard"),
        "visual_variations": list(defect.visual_variations),
        "question": defect.question,
        "expected_answer": defect.expected_answer,
        "screenshot_path": png_path.as_posix(),
        "random_seed": seed,
        "affected_element": defect.affected_element,
        "correct_value": defect.correct_value,
        "displayed_value": defect.displayed_value,
    }

    json_path.write_text(json.dumps(task_record, indent=2), encoding="utf-8")

    return {
        "task": task_record,
        "json_path": json_path.as_posix(),
        "png_path": png_path.as_posix(),
    }
