"""ScreenTruth AI — Visual Testing Studio, AI Benchmarking Dashboard & Real Screenshot Testing."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import altair as alt
import pandas as pd
import streamlit as st
from PIL import Image

from evaluation import (
    DEFAULT_REAL_REPORTS_DIR,
    DEFAULT_REAL_SCREENSHOTS_DIR,
    DEFAULT_REPORTS_DIR,
    build_evaluation_report,
    create_genai_client,
    create_real_test_task,
    ensure_real_testing_dirs,
    evaluate_and_check_record,
    evaluate_real_screenshot,
    evaluate_task,
    get_gemini_config_status,
    list_saved_real_tests,
    list_saved_reports,
    load_saved_real_test,
    load_saved_report,
    load_tasks_from_dir,
    render_csv_report,
    render_markdown_report,
    render_real_test_csv,
    render_real_test_markdown,
    save_evaluation_report,
    save_real_test_record,
    save_uploaded_real_screenshot,
)
from generator import (
    DEFECT_TYPES,
    DEFAULT_BENCHMARK_MANIFEST,
    DEFAULT_TASKS_DIR,
    DIFFICULTY_LEVELS,
    TEMPLATES,
    ChromiumUnavailableError,
    ScreenshotGenerationError,
    check_playwright_chromium,
    ensure_output_dirs,
    generate_benchmark_suite,
    generate_task,
    load_benchmark_tasks,
)
from ui_theme import (
    build_accuracy_bar_chart,
    inject_graphite_theme,
    render_info_card,
    render_kpi_card,
    render_product_header,
    render_product_sidebar,
    render_section_header,
    render_task_id_bar,
    render_workflow_pipeline,
    style_verdict_cell,
    style_verdict_dataframe,
    verdict_badge_html,
)

# Re-export UI helpers under existing internal names expected by tests.
_verdict_badge_html = verdict_badge_html
_style_verdict_cell = style_verdict_cell
_style_verdict_dataframe = style_verdict_dataframe


def _resolve_actual_report_model(report: dict[str, Any] | None) -> tuple[str | None, bool, str | None]:
    """Return (actual_model_used, fallback_used, requested_model) from a report's records."""
    if not isinstance(report, dict):
        return None, False, None

    results = report.get("results") or []
    actual_models: list[str] = []
    requested_models: list[str] = []
    fallback_used = False

    for rec in results:
        out = rec.get("model_output") or {}
        if out.get("fallback_used"):
            fallback_used = True
        req = str(out.get("requested_model") or "").strip()
        if req and req not in requested_models:
            requested_models.append(req)
        actual = str(out.get("model_name") or "").strip()
        if actual and actual not in actual_models:
            actual_models.append(actual)

    if actual_models:
        actual_label = ", ".join(actual_models)
    else:
        report_model = str(report.get("model_name") or "").strip()
        actual_label = report_model or None

    requested_label = ", ".join(requested_models) if requested_models else None
    return actual_label, fallback_used, requested_label


def _load_saved_tasks(tasks_dir: Path) -> list[dict[str, Any]]:
    """Load saved ground-truth task JSON files from disk."""
    records: list[dict[str, Any]] = []
    if not tasks_dir.exists():
        return records

    for json_file in sorted(tasks_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "task_id" in data:
                records.append(data)
        except Exception:
            continue
    return records


def _format_template_option(key: str) -> str:
    return TEMPLATES.get(key, key)


def _format_defect_option(key: str) -> str:
    return f"{DEFECT_TYPES.get(key, key)} ({key})"


def _format_real_defect_option(key: str) -> str:
    if key == "custom":
        return "General / Custom Question"
    return _format_defect_option(key)


def _prepare_accuracy_dataframe(
    group_metrics: dict[str, dict[str, Any]],
    label_col: str,
    label_map: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Build a consistent summary DataFrame used by both accuracy charts and tables."""
    rows: list[dict[str, Any]] = []
    for raw_key, stats in group_metrics.items():
        display_label = (
            label_map.get(raw_key, raw_key)
            if label_map is not None
            else raw_key.replace("_", " ").title()
        )
        accuracy_pct = float(stats.get("model_accuracy_pct", stats.get("accuracy_pct", 0.0)))
        rows.append(
            {
                label_col: display_label,
                "Raw Key": raw_key,
                "Accuracy (%)": round(accuracy_pct, 2),
                "Accuracy Label": f"{accuracy_pct:.1f}%",
                "Correct": int(stats.get("correct", 0)),
                "Incorrect": int(stats.get("incorrect", 0)),
                "Ambiguous": int(stats.get("ambiguous", 0)),
                "Answered": int(stats.get("answered_cases", stats.get("total", 0))),
                "Total": int(stats.get("total", 0)),
            }
        )
    return pd.DataFrame(rows)


def _build_accuracy_bar_chart(
    df: pd.DataFrame,
    label_col: str,
    *,
    color: str = "#ff5a1f",
    category_order: list[str] | None = None,
) -> alt.Chart:
    """Create a 0-100% Y-axis Altair bar chart with full readable category labels."""
    return build_accuracy_bar_chart(
        df,
        label_col=label_col,
        color=color,
        category_order=category_order,
    )


def _render_generator_tab(tasks_dir: Path, *, chromium_ok: bool, chromium_info: str) -> None:
    """Render Module 1: Testing Studio (Synthetic Screenshot Generator)."""
    render_section_header(
        "Testing Studio",
        "Generate deterministic website screenshots with controlled UI defects and isolated ground-truth specifications.",
        engine_label="Screenshot Engine: Playwright",
        engine_desc="Headless Chromium renders controlled HTML/CSS product, analytics, and booking templates into reproducible PNGs.",
    )

    if not chromium_ok:
        st.error(
            f"Playwright Chromium is unavailable: {chromium_info}\n\n"
            "Screenshot generation requires headless Chromium. "
            "Install it in your active environment and reload this page."
        )

    col_controls, col_preview = st.columns([1.02, 2.28], gap="large")

    with col_controls:
        with st.container(border=True):
            st.markdown("#### Test Case Configuration")
            st.caption("Select a template, defect category, difficulty tier, and seed.")

            template_key = st.selectbox(
                "Website Template",
                options=list(TEMPLATES.keys()),
                format_func=_format_template_option,
                help="Select which realistic website UI template to render.",
            )

            defect_key = st.selectbox(
                "Controlled Defect Type",
                options=list(DEFECT_TYPES.keys()),
                format_func=_format_defect_option,
                help="Select the synthetic UI defect injected into the rendered page.",
            )

            cfg_sub1, cfg_sub2 = st.columns(2)
            with cfg_sub1:
                difficulty_choice = st.selectbox(
                    "Difficulty Tier",
                    options=["auto", *DIFFICULTY_LEVELS],
                    format_func=lambda x: "Auto (seed)" if x == "auto" else x.title(),
                    help="Controls layout shifts, contrast, distractors, and defect subtlety.",
                )
            with cfg_sub2:
                seed = int(
                    st.number_input(
                        "Random Seed",
                        min_value=0,
                        max_value=999_999,
                        value=42,
                        step=1,
                        help="Same template, defect type, and seed always produce identical output.",
                    )
                )

            st.markdown("")
            generate_clicked = st.button(
                "Generate Screenshot",
                type="primary",
                width="stretch",
                disabled=not chromium_ok,
            )

            if generate_clicked:
                with st.spinner("Rendering website via Playwright Chromium..."):
                    try:
                        result = generate_task(
                            template_name=template_key,
                            defect_type=defect_key,
                            seed=seed,
                            output_dir=DEFAULT_TASKS_DIR,
                            difficulty=None if difficulty_choice == "auto" else difficulty_choice,
                        )
                        st.session_state["latest_result"] = result
                        st.success(f"Generated task `{result['task']['task_id']}`.")
                    except ChromiumUnavailableError as exc:
                        st.error(f"Chromium Unavailable: {exc}")
                    except (ValueError, ScreenshotGenerationError) as exc:
                        st.error(f"Generation Error: {exc}")
                    except Exception as exc:
                        st.error(f"Unexpected error while generating screenshot: {exc}")

            with st.expander("60-Case Benchmark Suite", expanded=False):
                st.caption(
                    "Generate or verify all 60 deterministic benchmark cases "
                    "(3 templates × 4 defects × 5 seeds) without overwriting existing files."
                )
                if st.button("Generate / Verify 60-Case Benchmark", disabled=not chromium_ok, width="stretch"):
                    prog = st.progress(0.0, text="Preparing benchmark generation...")
                    summary = generate_benchmark_suite(
                        output_dir=tasks_dir,
                        manifest_path=DEFAULT_BENCHMARK_MANIFEST,
                        overwrite=False,
                        progress_callback=lambda idx, total, tid: prog.progress(
                            idx / total,
                            text=f"{idx}/{total}: `{tid}`",
                        ),
                    )
                    st.success(
                        f"Benchmark ready ({summary['manifest']['total_tasks']} cases): "
                        f"{summary['created_count']} created, {summary['skipped_count']} preserved."
                    )

            st.markdown("#### Storage & Reproducibility")
            st.code(
                f"Tasks folder : {tasks_dir.as_posix()}\n"
                "Ground truth : Independent deterministic spec",
                language="text",
            )

    with col_preview:
        with st.container(border=True):
            result = st.session_state.get("latest_result")

            if result is None:
                saved = _load_saved_tasks(tasks_dir)
                if saved:
                    latest_task = saved[0]
                    png_candidate = Path(latest_task["screenshot_path"])
                    json_candidate = tasks_dir / f"{latest_task['task_id']}.json"
                    if png_candidate.exists() and json_candidate.exists():
                        result = {
                            "task": latest_task,
                            "png_path": png_candidate.as_posix(),
                            "json_path": json_candidate.as_posix(),
                        }
                        st.session_state["latest_result"] = result

            if result is None:
                st.markdown("#### Screenshot Preview Stage")
                st.info(
                    "Choose a website template, defect type, and seed on the left, then click "
                    "**Generate Screenshot** to render a synthetic test case."
                )
            else:
                task = result["task"]
                png_path = Path(result["png_path"])
                json_path = Path(result["json_path"])

                st.markdown("#### Screenshot Preview & Case Details")
                render_task_id_bar(str(task["task_id"]), "Playwright Synthetic Task")
                meta_col1, meta_col2, meta_col3, meta_col4 = st.columns(4)
                with meta_col1:
                    render_kpi_card(
                        "Template",
                        TEMPLATES.get(task["template_name"], task["template_name"]),
                        str(task["template_name"]),
                        accent="#ff5a1f",
                        size="md",
                    )
                with meta_col2:
                    render_kpi_card(
                        "Defect Category",
                        DEFECT_TYPES.get(task["defect_type"], task["defect_type"]),
                        str(task["defect_type"]),
                        accent="#fb923c",
                        size="md",
                    )
                with meta_col3:
                    render_kpi_card(
                        "Difficulty",
                        str(task.get("difficulty", "easy")).title(),
                        str(task.get("layout_variant", "standard")).replace("_", " "),
                        accent="#f59e0b",
                        size="md",
                    )
                with meta_col4:
                    render_kpi_card(
                        "Seed",
                        str(task["random_seed"]),
                        "Seeded RNG",
                        accent="#a1a1aa",
                        size="md",
                    )

                st.markdown("")
                if png_path.exists():
                    png_bytes = png_path.read_bytes()
                    with Image.open(png_path) as img:
                        width, height = img.size
                    st.image(
                        png_bytes,
                        caption=(
                            f"{TEMPLATES.get(task['template_name'], task['template_name'])} · "
                            f"{DEFECT_TYPES.get(task['defect_type'], task['defect_type'])} · "
                            f"{width}×{height}px"
                        ),
                        width="stretch",
                    )
                else:
                    png_bytes = b""
                    st.warning(f"Screenshot file not found at `{png_path.as_posix()}`.")

                dl_col1, dl_col2 = st.columns(2)
                with dl_col1:
                    st.download_button(
                        label="Download Screenshot (.png)",
                        data=png_bytes,
                        file_name=png_path.name,
                        mime="image/png",
                        disabled=not bool(png_bytes),
                        width="stretch",
                    )
                with dl_col2:
                    json_text = (
                        json_path.read_text(encoding="utf-8")
                        if json_path.exists()
                        else json.dumps(task, indent=2)
                    )
                    st.download_button(
                        label="Download Task JSON (.json)",
                        data=json_text,
                        file_name=json_path.name,
                        mime="application/json",
                        width="stretch",
                    )

                with st.expander("Ground-Truth & Reproducibility Details", expanded=False):
                    q_col1, q_col2 = st.columns(2)
                    with q_col1:
                        render_info_card("Inspection Question", str(task["question"]))
                    with q_col2:
                        render_info_card("Expected Answer", str(task["expected_answer"]))
                    gt_col1, gt_col2, gt_col3 = st.columns(3)
                    with gt_col1:
                        render_info_card("Affected Element", str(task["affected_element"]))
                    with gt_col2:
                        render_info_card("Correct Value", str(task["correct_value"]))
                    with gt_col3:
                        render_info_card("Displayed Value", str(task["displayed_value"]))
                    st.markdown("**Raw Task JSON**")
                    st.json(task)

    st.markdown("")
    with st.container(border=True):
        render_section_header(
            "Generated Tasks Inventory",
            "All persisted synthetic tasks and ground-truth manifests currently stored in data/tasks/.",
        )
        saved_tasks = _load_saved_tasks(tasks_dir)
        if saved_tasks:
            inventory_cols = [
                "task_id",
                "template_name",
                "defect_type",
                "difficulty",
                "layout_variant",
                "random_seed",
                "affected_element",
                "screenshot_path",
            ]
            raw_df = pd.DataFrame(saved_tasks)
            present_cols = [c for c in inventory_cols if c in raw_df.columns]
            st.dataframe(raw_df[present_cols], width="stretch", hide_index=True)
        else:
            st.caption("No generated tasks found in `data/tasks/` yet.")


def _render_evaluation_tab(
    tasks_dir: Path,
    reports_dir: Path,
    *,
    api_ok: bool,
    configured_model: str,
    benchmark_tasks: list[dict[str, Any]],
) -> None:
    """Render Module 2: Benchmark Dashboard (Vision Model Evaluation Engine)."""
    render_section_header(
        "Benchmark Dashboard",
        "Measure defect detection accuracy, operational error rates, and blind spots across the 60-case synthetic suite.",
        engine_label="Vision Engine: Gemini Vision",
        engine_desc="Sends only captured screenshot PNGs and visual questions to Gemini Vision; grades responses locally against isolated ground truth.",
    )

    all_dir_tasks = load_tasks_from_dir(tasks_dir)
    active_report = st.session_state.get("latest_eval_report")
    top_actual_model, top_fallback_used, top_req_model = _resolve_actual_report_model(active_report)
    top_actual_sub = (
        f"Fallback from {top_req_model or configured_model}"
        if top_fallback_used and (top_req_model or configured_model) != (top_actual_model or "")
        else "From active report records"
    )

    status_col1, status_col2, status_col3, status_col4 = st.columns(4)
    with status_col1:
        render_kpi_card(
            "Configured (.env)",
            configured_model,
            "Requested default in .env",
            accent="#a1a1aa",
            size="md",
        )
    with status_col2:
        render_kpi_card(
            "Evaluated Model (Actual)",
            top_actual_model or "Not loaded",
            top_actual_sub,
            accent="#ff5a1f",
            size="md",
        )
    with status_col3:
        render_kpi_card(
            "API Key Status",
            "Configured" if api_ok else "Missing",
            "Ready for live evaluation" if api_ok else "Set GEMINI_API_KEY in .env",
            accent="#10b981" if api_ok else "#ef4444",
            size="md",
        )
    with status_col4:
        render_kpi_card(
            "Benchmark Suite",
            f"{len(benchmark_tasks)}/60",
            f"{len(all_dir_tasks)} total in data/tasks/",
            accent="#f59e0b",
            size="md",
        )

    st.markdown("")
    if not api_ok:
        st.error(
            "GEMINI_API_KEY is not configured in `.env`. "
            "Add `GEMINI_API_KEY` and `GEMINI_MODEL` to run live Gemini Vision evaluations."
        )

    if not all_dir_tasks:
        st.info("No generated tasks found in `data/tasks/`. Generate tasks in Module 1 first.")
        return

    ctrl_col, history_col = st.columns([1.8, 1.2], gap="large")

    with ctrl_col:
        with st.container(border=True):
            st.markdown("#### Evaluation Runner")
            source_options = (
                ["60-Case Benchmark Suite", "All Tasks in data/tasks/"]
                if benchmark_tasks
                else ["All Tasks in data/tasks/"]
            )
            task_source = st.radio(
                "Dataset Source",
                options=source_options,
                horizontal=True,
            )
            active_pool = benchmark_tasks if task_source == "60-Case Benchmark Suite" else all_dir_tasks

            available_templates = sorted({t["template_name"] for t in active_pool})
            available_defects = sorted({t["defect_type"] for t in active_pool})
            available_difficulties = [
                d for d in DIFFICULTY_LEVELS if any((t.get("difficulty") or "easy") == d for t in active_pool)
            ] or ["easy"]

            filter_col1, filter_col2, filter_col3 = st.columns(3)
            selected_templates = filter_col1.multiselect(
                "Filter Templates",
                options=available_templates,
                default=available_templates,
                format_func=_format_template_option,
            )
            selected_defects = filter_col2.multiselect(
                "Filter Defect Categories",
                options=available_defects,
                default=available_defects,
                format_func=_format_defect_option,
            )
            selected_difficulties = filter_col3.multiselect(
                "Filter Difficulty",
                options=available_difficulties,
                default=available_difficulties,
                format_func=lambda x: x.title(),
            )

            filtered_tasks = [
                t
                for t in active_pool
                if t["template_name"] in selected_templates
                and t["defect_type"] in selected_defects
                and (t.get("difficulty") or "easy") in selected_difficulties
            ]

            task_options = [t["task_id"] for t in filtered_tasks]
            run_mode = st.radio(
                "Task Selection Mode",
                options=["All Filtered Tasks", "Pick Specific Tasks"],
                horizontal=True,
            )

            if run_mode == "Pick Specific Tasks":
                chosen_ids = st.multiselect(
                    "Tasks to Evaluate",
                    options=task_options,
                    default=task_options[:1],
                )
                tasks_to_run = [t for t in filtered_tasks if t["task_id"] in chosen_ids]
            else:
                tasks_to_run = filtered_tasks

            st.caption(
                f"Selected **{len(tasks_to_run)}** task(s). "
                "Only each screenshot PNG and question are sent to Gemini — ground truth stays local."
            )

            run_clicked = st.button(
                f"Run Gemini Vision Evaluation ({len(tasks_to_run)} task{'s' if len(tasks_to_run) != 1 else ''})",
                type="primary",
                disabled=(not api_ok or len(tasks_to_run) == 0),
                width="stretch",
            )

    with history_col:
        with st.container(border=True):
            st.markdown("#### Saved Benchmark Reports")
            saved_report_files = list_saved_reports(reports_dir)
            if saved_report_files:
                chosen_report_path = st.selectbox(
                    "Select Report Archive",
                    options=saved_report_files,
                    format_func=lambda p: p.name,
                )
                if st.button("Load Selected Report", width="stretch"):
                    try:
                        loaded = load_saved_report(chosen_report_path)
                        st.session_state["latest_eval_report"] = loaded
                        st.session_state["latest_eval_paths"] = {
                            "json_path": chosen_report_path.as_posix(),
                        }
                        st.success(f"Loaded `{chosen_report_path.name}`.")
                    except Exception as exc:
                        st.error(f"Failed to load report: {exc}")

                active_paths = st.session_state.get("latest_eval_paths") or {}
                active_json = active_paths.get("json_path") or saved_report_files[0].as_posix()
                render_info_card("Active Report File", Path(str(active_json)).name)
                st.caption(f"Archived JSON reports in `reports/`: **{len(saved_report_files)}**")
            else:
                st.caption("No saved evaluation reports in `reports/` yet.")

    if run_clicked:
        try:
            client, configured_run_model = create_genai_client()
            active_model = configured_run_model
            fallback_triggered = False
            progress_bar = st.progress(0.0, text="Starting Gemini Vision evaluation...")
            records: list[dict[str, Any]] = []
            total = len(tasks_to_run)
            for idx, task in enumerate(tasks_to_run, start=1):
                progress_bar.progress(
                    (idx - 1) / total,
                    text=f"Evaluating {idx}/{total}: `{task['task_id']}`...",
                )
                raw_rec = evaluate_task(
                    task,
                    client=client,
                    model_name=active_model,
                    catch_errors=True,
                )
                out = raw_rec.get("model_output", {})
                if out.get("status") == "ok" and out.get("fallback_used") and out.get("model_name"):
                    active_model = str(out["model_name"])
                    fallback_triggered = True
                verified_rec = evaluate_and_check_record(raw_rec)
                records.append(verified_rec)
            progress_bar.progress(1.0, text="Evaluation complete. Generating report...")

            report = build_evaluation_report(records, model_name=active_model)
            saved_paths = save_evaluation_report(report, reports_dir=reports_dir)
            st.session_state["latest_eval_report"] = report
            st.session_state["latest_eval_paths"] = saved_paths
            if fallback_triggered:
                st.info(
                    f"Configured model `{configured_run_model}` returned 404 (unavailable/deprecated); "
                    f"automatically switched to `{active_model}`."
                )
            st.success(
                f"Evaluated {total} task(s) with `{active_model}` and saved report to `{saved_paths['json_path']}`."
            )
        except Exception as exc:
            st.error(f"Evaluation failed: {exc}")

    report = st.session_state.get("latest_eval_report")
    if report is None and list_saved_reports(reports_dir):
        try:
            latest_path = list_saved_reports(reports_dir)[0]
            report = load_saved_report(latest_path)
            st.session_state["latest_eval_report"] = report
            st.session_state["latest_eval_paths"] = {"json_path": latest_path.as_posix()}
        except Exception:
            report = None

    if report is None:
        st.info("Run an evaluation above to inspect Gemini's visual accuracy, metrics, and blind spots.")
        return

    st.markdown("")
    active_report_name = Path(
        str((st.session_state.get("latest_eval_paths") or {}).get("json_path", "latest_report.json"))
    ).name
    actual_eval_model, eval_fallback_used, req_eval_model = _resolve_actual_report_model(report)
    actual_model_display = actual_eval_model or str(report.get("model_name", "unknown"))
    fallback_note = (
        f" · Fallback from {req_eval_model or configured_model}"
        if eval_fallback_used and (req_eval_model or configured_model) != actual_model_display
        else ""
    )
    render_section_header(
        "Evaluation Summary",
        f"Active report: {active_report_name} · Actual Model Used: {actual_model_display}{fallback_note}",
    )

    overall = report.get("metrics", {}).get("overall", {})
    answered_cases = int(overall.get("answered_cases", overall.get("successful_calls", 0)))
    total_cases = int(overall.get("total_tasks", 0))
    completion_pct = float(overall.get("completion_rate_pct", 100.0))
    accuracy_pct = float(overall.get("model_answer_accuracy_pct", overall.get("accuracy_pct", 0.0)))
    error_rate_pct = float(overall.get("api_system_error_rate_pct", 0.0))
    api_err_count = int(overall.get("api_error_count", 0))
    sys_err_count = int(overall.get("system_error_count", 0))
    correct_count = int(overall.get("correct_count", 0))
    incorrect_count = int(overall.get("incorrect_count", 0))
    ambiguous_count = int(overall.get("ambiguous_count", 0))
    avg_latency_ms = float(overall.get("average_latency_ms", 0.0))

    kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
    with kpi1:
        render_kpi_card(
            "Completion Rate",
            f"{completion_pct:.1f}%",
            f"{answered_cases}/{total_cases} tasks answered",
            accent="#fb923c",
        )
    with kpi2:
        render_kpi_card(
            "Model Answer Accuracy",
            f"{accuracy_pct:.1f}%",
            "Answered cases; AMBIGUOUS = not correct",
            accent="#10b981" if accuracy_pct >= 80.0 else "#ff5a1f",
        )
    with kpi3:
        render_kpi_card(
            "API / System Error Rate",
            f"{error_rate_pct:.1f}%",
            f"API_ERROR={api_err_count} · SYSTEM_ERROR={sys_err_count}",
            accent="#f59e0b",
        )
    with kpi4:
        render_kpi_card(
            "Verdicts (C / I / A)",
            f"{correct_count} / {incorrect_count} / {ambiguous_count}",
            "Correct · Incorrect · Ambiguous",
            accent="#ff5a1f",
        )
    with kpi5:
        render_kpi_card(
            "Avg Latency",
            f"{avg_latency_ms:.0f} ms",
            f"Avg rubric score: {overall.get('average_score', 0.0):.2f}",
            accent="#a1a1aa",
        )

    st.caption(
        f"Actual Evaluated Model: `{actual_model_display}` · "
        f"Configured (.env): `{configured_model}` | "
        f"Calibrated Confidence: {overall.get('confidence_definition', 'Unavailable')}"
    )

    by_defect = report.get("metrics", {}).get("by_defect_type", {})
    by_template = report.get("metrics", {}).get("by_template", {})
    by_difficulty = report.get("metrics", {}).get("by_difficulty", {})

    table_cols = ["Accuracy (%)", "Correct", "Incorrect", "Ambiguous", "Answered", "Total"]

    row1_col1, row1_col2 = st.columns(2, gap="large")
    with row1_col1:
        with st.container(border=True):
            st.markdown("#### Accuracy by Defect")
            if by_defect:
                defect_df = _prepare_accuracy_dataframe(
                    by_defect,
                    label_col="Defect",
                    label_map=DEFECT_TYPES,
                )
                defect_chart = _build_accuracy_bar_chart(
                    defect_df,
                    label_col="Defect",
                    color="#ff5a1f",
                    category_order=[DEFECT_TYPES[k] for k in DEFECT_TYPES if k in by_defect],
                )
                st.altair_chart(defect_chart, width="stretch")
                st.dataframe(defect_df[["Defect", *table_cols]], width="stretch", hide_index=True)

    with row1_col2:
        with st.container(border=True):
            st.markdown("#### Accuracy by Template")
            if by_template:
                tmpl_df = _prepare_accuracy_dataframe(
                    by_template,
                    label_col="Template",
                    label_map=TEMPLATES,
                )
                tmpl_chart = _build_accuracy_bar_chart(
                    tmpl_df,
                    label_col="Template",
                    color="#fb923c",
                    category_order=[TEMPLATES[k] for k in TEMPLATES if k in by_template],
                )
                st.altair_chart(tmpl_chart, width="stretch")
                st.dataframe(tmpl_df[["Template", *table_cols]], width="stretch", hide_index=True)

    row2_col1, row2_col2 = st.columns(2, gap="large")
    with row2_col1:
        with st.container(border=True):
            st.markdown("#### Accuracy by Difficulty")
            if by_difficulty:
                diff_label_map = {k: k.title() for k in DIFFICULTY_LEVELS}
                diff_df = _prepare_accuracy_dataframe(
                    by_difficulty,
                    label_col="Difficulty",
                    label_map=diff_label_map,
                )
                diff_chart = _build_accuracy_bar_chart(
                    diff_df,
                    label_col="Difficulty",
                    color="#f59e0b",
                    category_order=[diff_label_map[d] for d in DIFFICULTY_LEVELS if d in by_difficulty],
                )
                st.altair_chart(diff_chart, width="stretch")
                st.dataframe(diff_df[["Difficulty", *table_cols]], width="stretch", hide_index=True)

    matrix = report.get("metrics", {}).get("matrix", {})
    with row2_col2:
        with st.container(border=True):
            st.markdown("#### Template × Defect Accuracy Matrix (%)")
            if matrix:
                matrix_rows = {}
                for tmpl, defect_map in matrix.items():
                    tmpl_label = TEMPLATES.get(tmpl, tmpl)
                    matrix_rows[tmpl_label] = {
                        DEFECT_TYPES.get(defect, defect): (
                            f"{stats.get('model_accuracy_pct', stats['accuracy_pct']):.0f}% "
                            f"({stats['correct']}/{stats.get('answered_cases', stats['total'])})"
                        )
                        for defect, stats in defect_map.items()
                    }
                matrix_df = pd.DataFrame.from_dict(matrix_rows, orient="index").fillna("—")
                st.dataframe(matrix_df, width="stretch")
                st.caption("Cells display Model Answer Accuracy (%) and `correct / answered` counts.")

    st.markdown("")
    with st.container(border=True):
        render_section_header(
            "Blind-Spot Analysis & Findings",
            "Ranked failure patterns and qualitative diagnostics grounded in observed benchmark verdicts.",
        )
        blind_spots = report.get("blind_spots", {})
        for insight in blind_spots.get("insights", []):
            if blind_spots.get("has_failures"):
                st.warning(insight)
            else:
                st.info(insight)

        analysis = report.get("analysis", {})
        if analysis:
            an_col1, an_col2 = st.columns(2, gap="large")
            with an_col1:
                st.markdown("##### Observed Strengths & Weaknesses")
                for item in analysis.get("strengths", []):
                    st.markdown(f"- **Strength:** {item}")
                for item in analysis.get("weaknesses", []):
                    st.markdown(f"- **Weakness:** {item}")
            with an_col2:
                st.markdown("##### Limitations & Recommendations")
                for item in analysis.get("limitations", []):
                    st.markdown(f"- **Limitation:** {item}")
                for item in analysis.get("recommendations", []):
                    st.markdown(f"- **Recommendation:** {item}")

        failed_tasks = blind_spots.get("failed_tasks", [])
        if failed_tasks:
            st.markdown("##### Visual Failure Examples with Screenshots")
            failed_df = pd.DataFrame(failed_tasks)
            st.dataframe(
                style_verdict_dataframe(failed_df, "evaluation_verdict"),
                width="stretch",
                hide_index=True,
            )
            for ft in failed_tasks[:6]:
                verdict = str(ft.get("evaluation_verdict", "INCORRECT"))
                with st.expander(
                    f"{ft['task_id']} — {verdict} ({ft.get('failure_reason')})",
                    expanded=False,
                ):
                    st.markdown(
                        verdict_badge_html(verdict, str(ft.get("failure_reason", ""))),
                        unsafe_allow_html=True,
                    )
                    st.markdown("")
                    fc1, fc2 = st.columns([1.05, 1.35], gap="large")
                    shot = Path(str(ft.get("screenshot_path", "")))
                    if shot.exists():
                        fc1.image(shot.read_bytes(), caption=ft["task_id"], width="stretch")
                    with fc2:
                        render_info_card("Question", str(ft.get("question", "")))
                        render_info_card("Expected Answer (Ground Truth)", str(ft.get("expected_answer", "")))
                        render_info_card("Model Answer", str(ft.get("model_answer", "")))
                        if ft.get("observed_evidence"):
                            render_info_card("Observed Evidence", str(ft.get("observed_evidence")))

        op_errors = blind_spots.get("operational_errors", [])
        if op_errors:
            st.markdown("##### Operational Errors (API_ERROR / SYSTEM_ERROR)")
            op_df = pd.DataFrame(op_errors)
            st.dataframe(
                style_verdict_dataframe(op_df, "evaluation_verdict"),
                width="stretch",
                hide_index=True,
            )

    results = report.get("results", [])
    if results:
        st.markdown("")
        with st.container(border=True):
            render_section_header(
                "Per-Task Evaluation Inspector",
                "Compare every captured screenshot directly against Gemini Vision predictions and ground truth.",
            )
            legend_html = " ".join(
                verdict_badge_html(v)
                for v in ("CORRECT", "INCORRECT", "AMBIGUOUS", "API_ERROR", "SYSTEM_ERROR")
            )
            st.markdown(legend_html, unsafe_allow_html=True)
            st.markdown("")

            result_rows = [
                {
                    "task_id": r["task_id"],
                    "template": r["template_name"],
                    "defect": r["defect_type"],
                    "difficulty": r.get("difficulty", "easy"),
                    "actual_model": r["model_output"].get("model_name") or actual_model_display,
                    "verdict": r["verification"].get(
                        "evaluation_verdict",
                        "CORRECT" if r["verification"]["is_correct"] else "INCORRECT",
                    ),
                    "score": r["verification"]["score"],
                    "pred": r["verification"]["predicted_polarity"],
                    "expected": r["verification"]["expected_polarity"],
                    "hallucination": r["verification"]["hallucination_detected"],
                    "latency_ms": r["model_output"].get("latency_ms", 0.0),
                }
                for r in results
            ]
            result_df = pd.DataFrame(result_rows)
            st.dataframe(
                style_verdict_dataframe(result_df, "verdict"),
                width="stretch",
                hide_index=True,
            )

            selected_task_id = st.selectbox(
                "Inspect Task Result",
                options=[r["task_id"] for r in results],
            )
            inspected = next(r for r in results if r["task_id"] == selected_task_id)
            insp_col1, insp_col2 = st.columns([1.15, 1.45], gap="large")
            with insp_col1:
                img_path = Path(inspected["screenshot_path"])
                if img_path.exists():
                    st.image(
                        img_path.read_bytes(),
                        caption=(
                            f"{inspected['task_id']} · "
                            f"{TEMPLATES.get(inspected['template_name'], inspected['template_name'])} · "
                            f"{DEFECT_TYPES.get(inspected['defect_type'], inspected['defect_type'])}"
                        ),
                        width="stretch",
                    )
                else:
                    st.warning(f"Screenshot missing at `{img_path.as_posix()}`.")
            with insp_col2:
                ver = inspected["verification"]
                out = inspected["model_output"]
                actual_row_model = str(out.get("model_name") or actual_model_display)
                req_row_model = str(out.get("requested_model") or configured_model)
                verdict_label = ver.get(
                    "evaluation_verdict",
                    "CORRECT" if ver["is_correct"] else "INCORRECT",
                )
                score_val = ver.get("score")
                score_str = f"{float(score_val):.2f}" if score_val is not None else "N/A"
                reason_text = ver.get("failure_reason") or ("Rubric verified" if verdict_label == "CORRECT" else "")
                st.markdown(
                    verdict_badge_html(verdict_label, f"{reason_text} · Score: {score_str}"),
                    unsafe_allow_html=True,
                )
                fallback_caption = (
                    f" (requested `{req_row_model}`)"
                    if out.get("fallback_used") and req_row_model != actual_row_model
                    else ""
                )
                st.caption(
                    f"Actual Model Used: `{actual_row_model}`{fallback_caption} | "
                    f"Difficulty: `{inspected.get('difficulty', 'easy')}` | "
                    f"Layout: `{inspected.get('layout_variant', 'standard')}` | "
                    f"Latency: `{out.get('latency_ms', 0.0):.0f} ms`"
                )
                render_info_card("Inspection Question", str(inspected["question"]))
                ans_col, exp_col = st.columns(2, gap="medium")
                with ans_col:
                    render_info_card(
                        f"Gemini Answer · Actual Model: {actual_row_model}",
                        str(out.get("answer") or out.get("error_message") or "—"),
                    )
                with exp_col:
                    render_info_card(
                        "Expected Answer (Ground Truth)",
                        str(inspected["expected_answer"]),
                    )
                if out.get("observed_evidence"):
                    render_info_card("Observed Visual Evidence", str(out["observed_evidence"]))
                st.markdown(
                    f"**Polarity:** predicted `{ver['predicted_polarity']}` vs expected `{ver['expected_polarity']}` | "
                    f"**Matched:** {', '.join(ver.get('matched_evidence', [])) or 'none'}"
                )
                if ver.get("missing_evidence"):
                    st.markdown(f"**Missing Evidence:** {', '.join(ver['missing_evidence'])}")

    st.markdown("")
    with st.container(border=True):
        render_section_header(
            "Export Benchmark Report",
            "Download the currently loaded evaluation results in JSON, Markdown, or CSV format.",
        )
        exp_col1, exp_col2, exp_col3 = st.columns(3)
        exp_col1.download_button(
            label="Download JSON Report (.json)",
            data=json.dumps(report, indent=2),
            file_name="screentruth_evaluation_report.json",
            mime="application/json",
            width="stretch",
        )
        exp_col2.download_button(
            label="Download Markdown Report (.md)",
            data=render_markdown_report(report),
            file_name="screentruth_evaluation_report.md",
            mime="text/markdown",
            width="stretch",
        )
        exp_col3.download_button(
            label="Download CSV Results (.csv)",
            data=render_csv_report(report),
            file_name="screentruth_evaluation_results.csv",
            mime="text/csv",
            width="stretch",
        )


def _render_real_testing_tab(
    real_shots_dir: Path,
    real_reports_dir: Path,
    *,
    api_ok: bool,
    configured_model: str,
    saved_real_reports: list[Path],
    saved_shot_files: list[Path],
) -> None:
    """Render Module 3: Real Screenshot QA completely isolated from synthetic benchmarks."""
    render_section_header(
        "Real Screenshot QA",
        "Upload user-captured product screenshots for independent Gemini Vision inspection and optional ground-truth checks.",
        engine_label="Vision Engine: Gemini Vision",
        engine_desc="Inspects real user-uploaded screenshots via Gemini Vision; kept completely separate from synthetic Module 1 tasks and Module 2 benchmark metrics.",
    )

    real_record = st.session_state.get("latest_real_eval")
    if real_record is None and saved_real_reports:
        try:
            real_record = load_saved_real_test(saved_real_reports[0])
            st.session_state["latest_real_eval"] = real_record
            st.session_state["latest_real_report_path"] = saved_real_reports[0].as_posix()
        except Exception:
            real_record = None

    latest_actual_model = (
        str((real_record or {}).get("model_output", {}).get("model_name") or "").strip()
        or None
    )

    rc1, rc2, rc3, rc4 = st.columns(4)
    with rc1:
        render_kpi_card(
            "Configured (.env)",
            configured_model,
            "Default requested model",
            accent="#a1a1aa",
            size="md",
        )
    with rc2:
        render_kpi_card(
            "Actual Model (Latest QA)",
            latest_actual_model or "Not run yet",
            "Returned by Gemini evaluator",
            accent="#ff5a1f",
            size="md",
        )
    with rc3:
        render_kpi_card(
            "API Key Status",
            "Configured" if api_ok else "Missing",
            "Ready for live QA" if api_ok else "Set GEMINI_API_KEY in .env",
            accent="#10b981" if api_ok else "#ef4444",
            size="md",
        )
    with rc4:
        render_kpi_card(
            "Real Uploads / Reports",
            f"{len(saved_shot_files)} / {len(saved_real_reports)}",
            f"{real_shots_dir.as_posix()}/ · {real_reports_dir.as_posix()}/",
            accent="#f59e0b",
            size="md",
        )

    st.markdown("")
    if not api_ok:
        st.error(
            "GEMINI_API_KEY is not configured in `.env`. "
            "Add `GEMINI_API_KEY` and `GEMINI_MODEL` to evaluate uploaded screenshots."
        )

    left_col, right_col = st.columns([1.15, 1.55], gap="large")

    with left_col:
        with st.container(border=True):
            st.markdown("#### Upload & Visual Inspection Prompt")
            uploaded_file = st.file_uploader(
                "Upload Real Screenshot (PNG, JPG, WEBP)",
                type=["png", "jpg", "jpeg", "webp"],
                key="real_file_uploader",
                help="Uploaded screenshots are saved under data/real_screenshots/ and never mixed with data/tasks/.",
            )

            uploaded_bytes = b""
            if uploaded_file is not None:
                uploaded_bytes = uploaded_file.getvalue()
                if uploaded_bytes:
                    st.image(
                        uploaded_bytes,
                        caption=f"Uploaded preview: {uploaded_file.name}",
                        width="stretch",
                    )

            app_name = st.text_input(
                "Page / App Label (optional)",
                placeholder="e.g., Production Checkout Page",
                key="real_app_name",
            )
            question = st.text_area(
                "Visual Inspection Question",
                placeholder="e.g., Is the primary Submit Order button visible and unobscured?",
                height=96,
                key="real_question",
            )

            with st.expander("Optional Ground-Truth Verification", expanded=False):
                st.caption(
                    "Leave blank for an exploratory UNGRADED inspection, or provide an expected answer "
                    "to score Gemini's response locally (never sent to Gemini)."
                )
                defect_choice = st.selectbox(
                    "Defect Focus (optional)",
                    options=["custom", *DEFECT_TYPES.keys()],
                    format_func=_format_real_defect_option,
                    key="real_defect_choice",
                )
                expected_answer = st.text_input(
                    "Expected Answer (optional)",
                    placeholder="e.g., No, the Submit Order button is missing.",
                    key="real_expected_answer",
                )
                affected_element = st.text_input(
                    "Affected Element (optional)",
                    placeholder="e.g., Submit Order button",
                    key="real_affected_element",
                )
                gt_sub1, gt_sub2 = st.columns(2)
                correct_value = gt_sub1.text_input(
                    "Correct Value (optional)",
                    key="real_correct_value",
                )
                displayed_value = gt_sub2.text_input(
                    "Displayed Value (optional)",
                    key="real_displayed_value",
                )

            run_real_clicked = st.button(
                "Evaluate Uploaded Screenshot",
                type="primary",
                key="real_run_btn",
                disabled=(not api_ok or uploaded_file is None),
                width="stretch",
            )

            if run_real_clicked and uploaded_file is not None:
                if not question.strip():
                    st.warning("Please enter a visual inspection question before running evaluation.")
                else:
                    with st.spinner("Evaluating uploaded screenshot with Gemini Vision..."):
                        try:
                            saved_meta = save_uploaded_real_screenshot(
                                uploaded_bytes=uploaded_bytes,
                                original_filename=uploaded_file.name,
                                output_dir=real_shots_dir,
                            )
                            real_task = create_real_test_task(
                                case_id=saved_meta["case_id"],
                                screenshot_path=saved_meta["screenshot_path"],
                                question=question,
                                original_filename=saved_meta["original_filename"],
                                app_name=app_name,
                                defect_type=defect_choice,
                                expected_answer=expected_answer,
                                affected_element=affected_element,
                                correct_value=correct_value,
                                displayed_value=displayed_value,
                                image_width=saved_meta["image_width"],
                                image_height=saved_meta["image_height"],
                                image_format=saved_meta["image_format"],
                            )
                            client, active_model = create_genai_client()
                            record = evaluate_real_screenshot(
                                real_task,
                                client=client,
                                model_name=active_model,
                                catch_errors=True,
                            )
                            saved_report_path = save_real_test_record(
                                record,
                                reports_dir=real_reports_dir,
                            )
                            st.session_state["latest_real_eval"] = record
                            st.session_state["latest_real_report_path"] = saved_report_path.as_posix()
                            real_record = record
                            st.success(f"Evaluated `{saved_meta['case_id']}` and saved to `{saved_report_path.as_posix()}`.")
                        except Exception as exc:
                            st.error(f"Real screenshot evaluation failed: {exc}")

    with right_col:
        with st.container(border=True):
            st.markdown("#### Inspection Result")
            if real_record is None:
                st.info(
                    "Upload a PNG, JPG, or WEBP screenshot on the left, enter a visual inspection question, "
                    "and click **Evaluate Uploaded Screenshot**."
                )
                st.caption(
                    "Verdicts supported: `CORRECT` · `INCORRECT` · `AMBIGUOUS` · `UNGRADED` · `API_ERROR` · `SYSTEM_ERROR`"
                )
            else:
                ver = real_record.get("verification", {})
                out = real_record.get("model_output", {})
                verdict = str(ver.get("evaluation_verdict", "UNGRADED"))
                score_val = ver.get("score")
                score_str = f"Score: {float(score_val):.2f}" if score_val is not None else "No ground truth supplied"
                actual_real_model = str(out.get("model_name") or "unknown")
                req_real_model = str(out.get("requested_model") or configured_model)

                st.markdown(
                    verdict_badge_html(verdict, score_str),
                    unsafe_allow_html=True,
                )
                st.caption(
                    f"Case ID: `{real_record.get('task_id', '')}` | "
                    f"App: `{real_record.get('app_name', 'Uploaded Screenshot')}` | "
                    f"Actual Model Used: `{actual_real_model}` | "
                    f"Latency: `{out.get('latency_ms', 0.0):.0f} ms`"
                )
                if out.get("fallback_used") and req_real_model != actual_real_model:
                    st.caption(f"Configured model `{req_real_model}` fell back to `{actual_real_model}`.")

                shot_path = Path(str(real_record.get("screenshot_path", "")))
                if shot_path.exists():
                    st.image(
                        shot_path.read_bytes(),
                        caption=(
                            f"{real_record.get('original_filename', shot_path.name)} · "
                            f"{real_record.get('image_width', 0)}×{real_record.get('image_height', 0)}"
                        ),
                        width="stretch",
                    )

                render_info_card("Visual Inspection Question", str(real_record.get("question", "")))
                render_info_card(
                    f"Gemini Answer · Actual Model: {actual_real_model} (flag: {out.get('verdict', 'uncertain')})",
                    str(out.get("answer") or out.get("error_message") or "—"),
                )
                if out.get("observed_evidence"):
                    render_info_card("Observed Visual Evidence", str(out["observed_evidence"]))
                if real_record.get("expected_answer"):
                    render_info_card(
                        "User Expected Answer (Ground Truth)",
                        str(real_record["expected_answer"]),
                    )
                    st.markdown(
                        f"**Matched:** {', '.join(ver.get('matched_evidence', [])) or 'none'} | "
                        f"**Notes:** {ver.get('notes', '')}"
                    )

                exp1, exp2, exp3 = st.columns(3)
                exp1.download_button(
                    label="Download JSON (.json)",
                    data=json.dumps(real_record, indent=2),
                    file_name=f"{real_record.get('task_id', 'real_test')}.json",
                    mime="application/json",
                    key="real_dl_json",
                    width="stretch",
                )
                exp2.download_button(
                    label="Download Markdown (.md)",
                    data=render_real_test_markdown(real_record),
                    file_name=f"{real_record.get('task_id', 'real_test')}.md",
                    mime="text/markdown",
                    key="real_dl_md",
                    width="stretch",
                )
                exp3.download_button(
                    label="Download CSV (.csv)",
                    data=render_real_test_csv(real_record),
                    file_name=f"{real_record.get('task_id', 'real_test')}.csv",
                    mime="text/csv",
                    key="real_dl_csv",
                    width="stretch",
                )

    st.markdown("")
    with st.container(border=True):
        render_section_header(
            "Real Screenshot Test Archive",
            f"Isolated evaluations persisted in {real_reports_dir.as_posix()}/ (never mixed with synthetic benchmarks).",
        )
        current_saved = list_saved_real_tests(real_reports_dir)
        if current_saved:
            archive_col1, archive_col2 = st.columns([3, 1], gap="medium")
            chosen_real_path = archive_col1.selectbox(
                "Load Saved Real Test",
                options=current_saved,
                format_func=lambda p: p.name,
                key="real_history_select",
            )
            archive_col2.markdown("")
            if archive_col2.button("Load Real Test", key="real_load_history_btn", width="stretch"):
                try:
                    loaded_real = load_saved_real_test(chosen_real_path)
                    st.session_state["latest_real_eval"] = loaded_real
                    st.session_state["latest_real_report_path"] = chosen_real_path.as_posix()
                    st.success(f"Loaded `{chosen_real_path.name}`.")
                except Exception as exc:
                    st.error(f"Failed to load saved real test: {exc}")
        else:
            st.caption("No real screenshot evaluations saved in `reports/real_tests/` yet.")


def main() -> None:
    """Render the ScreenTruth AI Streamlit application."""
    st.set_page_config(
        page_title="ScreenTruth AI — Visual QA & Benchmarking Suite",
        page_icon="🎯",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_graphite_theme()

    tasks_dir, reports_dir = ensure_output_dirs(
        tasks_dir=DEFAULT_TASKS_DIR,
        reports_dir=DEFAULT_REPORTS_DIR,
    )
    real_shots_dir, real_reports_dir = ensure_real_testing_dirs(
        screenshots_dir=DEFAULT_REAL_SCREENSHOTS_DIR,
        reports_dir=DEFAULT_REAL_REPORTS_DIR,
    )

    cfg_status = get_gemini_config_status()
    api_ok = bool(cfg_status["api_key_configured"])
    configured_model = str(cfg_status["model_name"])
    chromium_ok, chromium_info = check_playwright_chromium()
    benchmark_tasks = load_benchmark_tasks(
        manifest_path=DEFAULT_BENCHMARK_MANIFEST,
        tasks_dir=tasks_dir,
    )
    saved_real_reports = list_saved_real_tests(real_reports_dir)
    saved_shot_files = (
        [p for p in real_shots_dir.iterdir() if p.is_file()]
        if real_shots_dir.exists()
        else []
    )

    # Pre-load active benchmark report read-only so shell telemetry shows exact actual model used.
    active_report = st.session_state.get("latest_eval_report")
    if active_report is None:
        saved_bench_reports = list_saved_reports(reports_dir)
        if saved_bench_reports:
            try:
                active_report = load_saved_report(saved_bench_reports[0])
                st.session_state["latest_eval_report"] = active_report
                st.session_state["latest_eval_paths"] = {"json_path": saved_bench_reports[0].as_posix()}
            except Exception:
                active_report = None
    evaluated_model, _, _ = _resolve_actual_report_model(active_report)

    render_product_sidebar(
        configured_model=configured_model,
        evaluated_model=evaluated_model,
        api_ok=api_ok,
        chromium_ok=chromium_ok,
        benchmark_count=len(benchmark_tasks),
        real_upload_count=len(saved_shot_files),
        real_report_count=len(saved_real_reports),
    )

    render_product_header(
        configured_model=configured_model,
        evaluated_model=evaluated_model,
        api_ok=api_ok,
    )
    render_workflow_pipeline()

    tab_generator, tab_evaluation, tab_real = st.tabs(
        [
            "Testing Studio",
            "Benchmark Dashboard",
            "Real Screenshot QA",
        ]
    )

    with tab_generator:
        _render_generator_tab(tasks_dir, chromium_ok=chromium_ok, chromium_info=chromium_info)

    with tab_evaluation:
        _render_evaluation_tab(
            tasks_dir,
            reports_dir,
            api_ok=api_ok,
            configured_model=configured_model,
            benchmark_tasks=benchmark_tasks,
        )

    with tab_real:
        _render_real_testing_tab(
            real_shots_dir,
            real_reports_dir,
            api_ok=api_ok,
            configured_model=configured_model,
            saved_real_reports=saved_real_reports,
            saved_shot_files=saved_shot_files,
        )


if __name__ == "__main__":
    main()

