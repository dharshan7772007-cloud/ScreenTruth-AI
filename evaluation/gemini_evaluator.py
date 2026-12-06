"""Gemini Vision evaluation engine using the official google-genai SDK."""

from __future__ import annotations

import io
import json
import math
import os
import re
import time
from pathlib import Path
from typing import Any, Callable, Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image
from pydantic import BaseModel, Field

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


class GeminiConfigError(RuntimeError):
    """Raised when required Gemini configuration is missing or invalid."""


class GeminiEvaluationError(RuntimeError):
    """Raised when a screenshot cannot be loaded or Gemini evaluation fails."""


class GeminiAPIError(GeminiEvaluationError):
    """Raised when the Gemini API call fails due to HTTP, quota, timeout, or network error."""


def classify_error_category(exc_or_msg: Exception | str) -> str:
    """Classify an error as 'api_error' (remote API/network/timeout) or 'system_error' (local)."""
    if isinstance(exc_or_msg, GeminiAPIError):
        return "api_error"
    if isinstance(exc_or_msg, (GeminiConfigError, FileNotFoundError)):
        return "system_error"

    msg = str(exc_or_msg).lower()
    api_markers = (
        "gemini api",
        "429",
        "500",
        "502",
        "503",
        "504",
        "resource_exhausted",
        "unavailable",
        "bad gateway",
        "gateway timeout",
        "deadline_exceeded",
        "timeout",
        "timed out",
        "connection",
        "network",
        "socket",
        "ssl",
        "http error",
        "high demand",
    )
    if any(marker in msg for marker in api_markers):
        return "api_error"
    return "system_error"


class VisionAnswerSchema(BaseModel):
    """Structured response schema requested from Gemini Vision."""

    verdict: Literal["yes", "no", "open", "uncertain"] = Field(
        description="Use 'yes' or 'no' for binary questions, 'open' for identification/comparison questions, or 'uncertain' if genuinely unclear."
    )
    answer: str = Field(
        description="Concise direct answer referencing exact visible UI text, numbers, badges, or layout."
    )
    observed_evidence: str = Field(
        description="Key visual details observed in the screenshot supporting the answer."
    )


def load_gemini_config(env_path: str | Path | None = None) -> tuple[str, str]:
    """Load GEMINI_API_KEY and GEMINI_MODEL securely from environment / .env."""
    if env_path is not None:
        load_dotenv(dotenv_path=Path(env_path), override=False)
    else:
        load_dotenv(override=False)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL

    if not api_key:
        raise GeminiConfigError(
            "GEMINI_API_KEY is not configured. Set GEMINI_API_KEY in your .env file or environment."
        )

    return api_key, model_name


def get_gemini_config_status(env_path: str | Path | None = None) -> dict[str, Any]:
    """Return safe configuration diagnostics without exposing the API key value."""
    if env_path is not None:
        load_dotenv(dotenv_path=Path(env_path), override=False)
    else:
        load_dotenv(override=False)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    return {
        "api_key_configured": bool(api_key),
        "model_name": model_name,
    }


def create_genai_client(api_key: str | None = None, env_path: str | Path | None = None) -> tuple[genai.Client, str]:
    """Create a configured google.genai.Client and return (client, model_name)."""
    env_api_key, model_name = load_gemini_config(env_path=env_path) if api_key is None else (
        api_key.strip(),
        (os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL),
    )
    if not env_api_key:
        raise GeminiConfigError("GEMINI_API_KEY must be a non-empty string.")
    client = genai.Client(api_key=env_api_key)
    return client, model_name


def build_evaluation_prompt(question: str) -> str:
    """Build the evaluation prompt using ONLY the visual inspection question.

    Ground-truth fields are intentionally excluded from this signature so they
    can never be leaked to the vision model.
    """
    clean_question = (question or "").strip()
    if not clean_question:
        raise ValueError("Evaluation question must not be empty.")

    return (
        "You are a strict UI and visual QA evaluator inspecting a website screenshot.\n"
        "Carefully examine every visible element in the image: buttons, small/low-contrast labels, "
        "text layout/overlap, displayed numbers/calculations, and status badges relative to surrounding details.\n"
        "Answer ONLY from what is actually rendered in the screenshot. Do not assume hidden elements "
        "exist or assume numbers match without verifying the arithmetic on screen.\n\n"
        f"Question: {clean_question}\n\n"
        "Return a JSON object with keys:\n"
        '- "verdict": "yes" or "no" for yes/no questions, "open" for multi-part/identification questions, or "uncertain" if genuinely unclear\n'
        '- "answer": clear, concise answer citing exact visible values, button names, badges, or overlapping elements\n'
        '- "observed_evidence": brief summary of the exact visual evidence on screen'
    )


_IMAGE_FORMAT_TO_MIME: dict[str, str] = {
    "PNG": "image/png",
    "JPEG": "image/jpeg",
    "JPG": "image/jpeg",
    "WEBP": "image/webp",
}


def load_image_bytes_and_mime(screenshot_path: str | Path) -> tuple[bytes, str]:
    """Load and validate an image file (PNG/JPEG/WEBP) and return (bytes, mime_type)."""
    path = Path(screenshot_path)
    if not path.exists() or not path.is_file():
        raise GeminiEvaluationError(f"Screenshot file not found: '{path.as_posix()}'.")

    raw_bytes = path.read_bytes()
    if not raw_bytes:
        raise GeminiEvaluationError(f"Screenshot file is empty: '{path.as_posix()}'.")

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img_format = (img.format or "").upper()
            img.verify()
    except Exception as exc:
        raise GeminiEvaluationError(
            f"Invalid image at '{path.as_posix()}': {exc}"
        ) from exc

    mime_type = _IMAGE_FORMAT_TO_MIME.get(img_format)
    if mime_type is not None:
        return raw_bytes, mime_type

    # Normalize other Pillow-readable raster formats to PNG bytes safely.
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            converted = img.convert("RGBA" if "A" in img.getbands() else "RGB")
            buf = io.BytesIO()
            converted.save(buf, format="PNG")
            return buf.getvalue(), "image/png"
    except Exception as exc:
        raise GeminiEvaluationError(
            f"Unsupported image format '{img_format or 'unknown'}' at '{path.as_posix()}': {exc}"
        ) from exc


def load_screenshot_bytes(screenshot_path: str | Path) -> bytes:
    """Load and validate a screenshot image file from disk."""
    raw_bytes, _ = load_image_bytes_and_mime(screenshot_path)
    return raw_bytes



def _infer_verdict_from_text(text: str) -> str:
    lowered = text.strip().lower()
    if re.match(r"^(yes)\b", lowered):
        return "yes"
    if re.match(r"^(no)\b", lowered):
        return "no"

    has_yes = bool(re.search(r"\b(yes|visible|present|overlapping|matches)\b", lowered))
    has_no = bool(re.search(r"\b(no|not visible|missing|absent|does not match|incorrect|mismatch)\b", lowered))
    if has_no and not has_yes:
        return "no"
    if has_yes and not has_no:
        return "yes"
    return "uncertain"


def _parse_gemini_response(raw_text: str) -> dict[str, Any]:
    text = (raw_text or "").strip()
    if not text:
        return {
            "verdict": "uncertain",
            "answer": "",
            "observed_evidence": "",
        }

    candidate = text
    fenced_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    if fenced_match:
        candidate = fenced_match.group(1)
    elif not candidate.startswith("{"):
        brace_match = re.search(r"(\{.*\})", candidate, flags=re.DOTALL)
        if brace_match:
            candidate = brace_match.group(1)

    try:
        payload = json.loads(candidate)
        if isinstance(payload, dict):
            verdict_raw = str(payload.get("verdict", "")).strip().lower()
            answer_text = str(payload.get("answer", "")).strip() or text
            if verdict_raw not in {"yes", "no", "open", "uncertain"}:
                verdict_raw = _infer_verdict_from_text(answer_text)
            return {
                "verdict": verdict_raw,
                "answer": answer_text,
                "observed_evidence": str(payload.get("observed_evidence", "")).strip(),
            }
    except (json.JSONDecodeError, TypeError, ValueError):
        pass

    return {
        "verdict": _infer_verdict_from_text(text),
        "answer": text,
        "observed_evidence": "",
    }


def _extract_response_text(response: Any) -> str:
    text = getattr(response, "text", None)
    if isinstance(text, str) and text.strip():
        return text

    candidates = getattr(response, "candidates", None) or []
    parts_text: list[str] = []
    for candidate in candidates:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            part_text = getattr(part, "text", None)
            if isinstance(part_text, str):
                parts_text.append(part_text)
    return "\n".join(parts_text).strip()


def _extract_api_confidence(response: Any) -> tuple[float | None, str]:
    """Derive token-probability confidence exp(avg_logprobs) only if returned by API."""
    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        avg_logprobs = getattr(candidate, "avg_logprobs", None)
        if isinstance(avg_logprobs, (int, float)) and not isinstance(avg_logprobs, bool):
            try:
                prob = max(0.0, min(1.0, math.exp(float(avg_logprobs))))
                return round(prob, 4), "api_avg_logprobs"
            except (OverflowError, ValueError):
                continue
    return None, "unavailable"


def _extract_recommended_fallback_model(exc: Exception, default_fallback: str = "gemini-3.5-flash-lite") -> str | None:
    msg = str(exc)
    lowered = msg.lower()
    if "no longer available" not in lowered and ("404" not in lowered or "not_found" not in lowered):
        return None
    match = re.search(r"use\s+models/([a-zA-Z0-9._-]+)", msg)
    if match:
        cleaned = match.group(1).rstrip(".,;:")
        if cleaned:
            return cleaned
    return default_fallback


def _extract_transient_retry_delay(
    exc: Exception,
    retry_attempt_index: int,
    *,
    base_delay_s: float = 2.0,
    max_delay_s: float = 60.0,
) -> float | None:
    """Return retry delay in seconds for transient API/network errors, else None."""
    msg = str(exc)
    lowered = msg.lower()

    if "perday" in lowered or "per_day" in lowered or "daily" in lowered:
        return None

    # Rate limit (429 / RESOURCE_EXHAUSTED): honor server-suggested retryDelay if present.
    if "429" in lowered or "resource_exhausted" in lowered:
        match = re.search(r"retry\s+in\s+([0-9]+(?:\.[0-9]+)?)s", msg, flags=re.IGNORECASE)
        if match:
            return min(65.0, float(match.group(1)) + 1.5)
        match_json = re.search(r"retryDelay['\"]?\s*:\s*['\"]([0-9]+(?:\.[0-9]+)?)s", msg)
        if match_json:
            return min(65.0, float(match_json.group(1)) + 1.5)
        return min(max_delay_s, max(15.0, base_delay_s * (2 ** retry_attempt_index)))

    transient_markers = (
        "500",
        "502",
        "503",
        "504",
        "unavailable",
        "high demand",
        "temporarily",
        "internal",
        "bad gateway",
        "gateway timeout",
        "deadline_exceeded",
        "timeout",
        "timed out",
        "connection",
        "network",
        "reset by peer",
        "broken pipe",
    )
    if isinstance(exc, (TimeoutError, ConnectionError, OSError)) or any(
        marker in lowered for marker in transient_markers
    ):
        return min(max_delay_s, base_delay_s * (2 ** retry_attempt_index))

    return None


def evaluate_screenshot(
    screenshot_path: str | Path,
    question: str,
    *,
    client: Any | None = None,
    model_name: str | None = None,
    env_path: str | Path | None = None,
    temperature: float = 0.0,
    allow_deprecated_fallback: bool = True,
    fallback_model: str | None = None,
    max_retries: int = 4,
    max_rate_limit_retries: int | None = None,
    base_retry_delay_s: float = 2.0,
    max_retry_delay_s: float = 60.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Send a single screenshot and question (without ground truth) to Gemini Vision."""
    if client is None:
        active_client, env_model = create_genai_client(env_path=env_path)
        requested_model = (model_name or env_model).strip()
    else:
        active_client = client
        if model_name:
            requested_model = model_name.strip()
        else:
            if env_path is not None:
                load_dotenv(dotenv_path=Path(env_path), override=False)
            else:
                load_dotenv(override=False)
            requested_model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL

    prompt = build_evaluation_prompt(question)
    image_bytes, image_mime_type = load_image_bytes_and_mime(screenshot_path)
    image_part = types.Part.from_bytes(data=image_bytes, mime_type=image_mime_type)

    config = types.GenerateContentConfig(
        temperature=temperature,
        response_mime_type="application/json",
        response_schema=VisionAnswerSchema,
    )

    retry_limit = max_rate_limit_retries if max_rate_limit_retries is not None else max_retries
    used_model = requested_model
    transient_retries = 0
    attempts = 0
    fallback_attempted = False
    while True:
        attempts += 1
        start = time.perf_counter()
        try:
            response = active_client.models.generate_content(
                model=used_model,
                contents=[prompt, image_part],
                config=config,
            )
            latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
            break
        except Exception as exc:
            replacement = (
                (fallback_model.strip() if fallback_model else None)
                or _extract_recommended_fallback_model(exc)
            )
            if (
                allow_deprecated_fallback
                and not fallback_attempted
                and replacement
                and replacement != used_model
            ):
                used_model = replacement
                fallback_attempted = True
                continue

            retry_delay = _extract_transient_retry_delay(
                exc,
                transient_retries,
                base_delay_s=base_retry_delay_s,
                max_delay_s=max_retry_delay_s,
            )
            if retry_delay is not None and transient_retries < retry_limit:
                transient_retries += 1
                sleep_fn(retry_delay)
                continue

            raise GeminiAPIError(
                f"Gemini API evaluation failed for model '{used_model}' after {attempts} attempt(s): {exc}"
            ) from exc

    raw_text = _extract_response_text(response)
    parsed = _parse_gemini_response(raw_text)
    confidence, confidence_source = _extract_api_confidence(response)

    return {
        "status": "ok",
        "requested_model": requested_model,
        "model_name": used_model,
        "fallback_used": used_model != requested_model,
        "attempts": attempts,
        "verdict": parsed["verdict"],
        "answer": parsed["answer"],
        "confidence": confidence,
        "confidence_source": confidence_source,
        "observed_evidence": parsed["observed_evidence"],
        "raw_response": raw_text,
        "latency_ms": latency_ms,
        "error_category": None,
        "error_message": None,
    }


def _resolve_screenshot_path(screenshot_path: str | Path, base_dir: str | Path | None) -> Path:
    path = Path(screenshot_path)
    if path.is_absolute() or path.exists() or base_dir is None:
        return path
    return Path(base_dir) / path


def evaluate_task(
    task: dict[str, Any],
    *,
    client: Any | None = None,
    model_name: str | None = None,
    env_path: str | Path | None = None,
    base_dir: str | Path | None = None,
    catch_errors: bool = True,
    max_retries: int = 4,
    max_rate_limit_retries: int | None = None,
    base_retry_delay_s: float = 2.0,
    max_retry_delay_s: float = 60.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Evaluate a task dict against Gemini Vision without leaking ground truth."""
    if "question" not in task or "screenshot_path" not in task:
        raise ValueError("Task dictionary must contain 'question' and 'screenshot_path'.")

    # Only question and screenshot_path are ever forwarded to Gemini.
    question = str(task["question"])
    screenshot_path = _resolve_screenshot_path(task["screenshot_path"], base_dir=base_dir)

    try:
        model_output = evaluate_screenshot(
            screenshot_path=screenshot_path,
            question=question,
            client=client,
            model_name=model_name,
            env_path=env_path,
            max_retries=max_retries,
            max_rate_limit_retries=max_rate_limit_retries,
            base_retry_delay_s=base_retry_delay_s,
            max_retry_delay_s=max_retry_delay_s,
            sleep_fn=sleep_fn,
        )
    except Exception as exc:
        if not catch_errors:
            raise
        active_model = model_name or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        model_output = {
            "status": "error",
            "requested_model": active_model,
            "model_name": active_model,
            "fallback_used": False,
            "attempts": 1,
            "verdict": "uncertain",
            "answer": "",
            "confidence": None,
            "confidence_source": "unavailable",
            "observed_evidence": "",
            "raw_response": "",
            "latency_ms": 0.0,
            "error_category": classify_error_category(exc),
            "error_message": str(exc),
        }

    return {
        "task_id": task.get("task_id", screenshot_path.stem),
        "template_name": task.get("template_name", "unknown"),
        "defect_type": task.get("defect_type", "unknown"),
        "difficulty": task.get("difficulty", "easy"),
        "layout_variant": task.get("layout_variant", "standard"),
        "visual_variations": list(task.get("visual_variations", [])),
        "random_seed": task.get("random_seed"),
        "question": question,
        "screenshot_path": str(task["screenshot_path"]),
        "expected_answer": task.get("expected_answer", ""),
        "affected_element": task.get("affected_element", ""),
        "correct_value": task.get("correct_value", ""),
        "displayed_value": task.get("displayed_value", ""),
        "model_output": model_output,
    }


def evaluate_tasks(
    tasks: list[dict[str, Any]],
    *,
    client: Any | None = None,
    model_name: str | None = None,
    env_path: str | Path | None = None,
    base_dir: str | Path | None = None,
    catch_errors: bool = True,
    request_interval_s: float = 0.0,
    max_retries: int = 4,
    max_rate_limit_retries: int | None = None,
    base_retry_delay_s: float = 2.0,
    max_retry_delay_s: float = 60.0,
    sleep_fn: Callable[[float], None] = time.sleep,
    progress_callback: Callable[[int, int, dict[str, Any]], None] | None = None,
) -> list[dict[str, Any]]:
    """Evaluate a sequence of tasks, reusing a single Gemini client when possible."""
    active_client = client
    resolved_model = model_name
    if active_client is None:
        active_client, env_model = create_genai_client(env_path=env_path)
        resolved_model = resolved_model or env_model

    results: list[dict[str, Any]] = []
    total = len(tasks)
    for idx, task in enumerate(tasks, start=1):
        if idx > 1 and request_interval_s > 0:
            sleep_fn(request_interval_s)
        result = evaluate_task(
            task,
            client=active_client,
            model_name=resolved_model,
            env_path=env_path,
            base_dir=base_dir,
            catch_errors=catch_errors,
            max_retries=max_retries,
            max_rate_limit_retries=max_rate_limit_retries,
            base_retry_delay_s=base_retry_delay_s,
            max_retry_delay_s=max_retry_delay_s,
            sleep_fn=sleep_fn,
        )
        out = result.get("model_output", {})
        if out.get("status") == "ok" and out.get("fallback_used") and out.get("model_name"):
            resolved_model = str(out["model_name"])
        results.append(result)
        if progress_callback is not None:
            progress_callback(idx, total, result)
    return results
