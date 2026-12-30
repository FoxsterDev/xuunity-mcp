from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable

from server_bridge_constants import COMPILE_WARNING_SAMPLE_LIMIT
from server_core import ToolInvocationError
from server_health import COMPILE_ERROR_LINE_MAX_CHARS, COMPILE_ERROR_LINE_PATTERN
from server_licensing_state import ENTITLEMENT_SUCCESS, read_license_log


DEFAULT_BATCH_PROGRESS_INTERVAL_SECONDS = 30.0
BATCH_OUTPUT_MODES = ("full", "compact")
SHADER_ERROR_LINE_PATTERN = re.compile(r"\bShader error in '")
PLAYER_DATA_REUSED_LINE_PATTERN = re.compile(r"^Not rebuilding Data files\b")
PROJECT_METHOD_ERROR_LINE_PATTERN = re.compile(r"^executeMethod\b")
EXCEPTION_LINE_PATTERN = re.compile(r"^(?:\w+\.)*\w*Exception\b")
MATCHED_LOG_LINE_LIMIT = 40
PROJECT_METHOD_ACTION = "batch_run_method"

COMPACT_BATCH_SUMMARY_KEYS = (
    "action",
    "phase",
    "transport_outcome",
    "unity_outcome",
    "succeeded",
    "batch_exit_code",
    "total_errors",
    "build_errors",
    "startup_errors",
    "total_warnings",
    "compile_error_count",
    "first_compile_error",
    "shader_check",
    "shader_error_count",
    "first_shader_error",
    "matched_log_line_count",
    "matched_log_lines",
    "output_artifact",
    "requested_execution_lane",
    "effective_execution_lane",
    "batch_fallback_mode",
    "lane_fallback_reason",
    "license_batchmode_supported",
    "license_blocker_code",
    "gui_operation_error_code",
    "operator_verdict",
    "top_actionable_error",
    "recommended_next_action",
    "next_distinct_action",
    "recommended_recovery_command",
    "result_file",
    "result_file_written",
    "summary_file",
)

COMPACT_BATCH_NESTED_SUMMARY_KEYS = {
    "matrix": (
        "status", "total", "passed", "failed", "skipped",
        "rebuilt_assembly_count", "cached_assembly_count",
        "rebuild_evidence_status", "rebuild_evidence_basis",
        "warning_count", "unique_warning_count", "warnings_truncated", "warnings",
    ),
    "compile": (
        "status", "compiled_assembly_count", "error_count",
        "rebuilt_assembly_count", "cached_assembly_count",
        "rebuild_evidence_status", "rebuild_evidence_basis",
        "warning_count", "unique_warning_count", "warnings_truncated", "warnings",
    ),
    "tests": ("status", "total", "passed", "failed", "skipped"),
    "terminal_record": (
        "record_kind", "action", "lane", "lane_fallback_reason", "license_blocker_code",
        "succeeded", "unity_outcome", "transport_outcome",
        "compile_status", "error_count", "warning_count",
        "rebuilt_assembly_count", "cached_assembly_count", "rebuild_evidence_status",
        "tests_status", "result_file", "summary_file",
        "top_actionable_error", "recommended_next_action",
        "error_code", "retry_recommended", "retry_reason",
    ),
}


def _int_or_none(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def build_batch_terminal_record(summary: dict[str, Any], *, summary_path: Path | None = None) -> dict[str, Any]:
    """One lane-independent verdict: the GUI lane reports result.status while the batch lane reports compile.status."""

    compile_section = summary.get("compile") if isinstance(summary.get("compile"), dict) else {}
    matrix_section = summary.get("matrix") if isinstance(summary.get("matrix"), dict) else {}
    tests_section = summary.get("tests") if isinstance(summary.get("tests"), dict) else {}
    section = matrix_section or compile_section
    error_count = _int_or_none(summary.get("total_errors"))
    if error_count is None and matrix_section:
        error_count = _int_or_none(matrix_section.get("failed"))
    if error_count is None and compile_section:
        error_count = _int_or_none(compile_section.get("error_count"))
    if error_count is None:
        error_count = _int_or_none(summary.get("compile_error_count"))
    warning_source = section.get("warning_count") if section else summary.get("total_warnings")
    return {
        "record_kind": "batch_terminal_record",
        "action": str(summary.get("action") or ""),
        "lane": str(summary.get("effective_execution_lane") or summary.get("requested_execution_lane") or ""),
        "lane_fallback_reason": str(summary.get("lane_fallback_reason") or ""),
        "license_blocker_code": str(summary.get("license_blocker_code") or ""),
        "succeeded": bool(summary.get("succeeded")),
        "unity_outcome": str(summary.get("unity_outcome") or ""),
        "transport_outcome": str(summary.get("transport_outcome") or ""),
        "compile_status": str(section.get("status") or "") if section else "",
        "error_count": error_count,
        "warning_count": _int_or_none(warning_source),
        "shader_error_count": _int_or_none(summary.get("shader_error_count")),
        "rebuilt_assembly_count": _int_or_none(section.get("rebuilt_assembly_count")) if section else None,
        "cached_assembly_count": _int_or_none(section.get("cached_assembly_count")) if section else None,
        "rebuild_evidence_status": str(section.get("rebuild_evidence_status") or "") if section else "",
        "tests_status": str(tests_section.get("status") or "") if tests_section else "",
        "result_file": str(summary.get("result_file") or ""),
        "result_file_written": summary.get("result_file_written"),
        "summary_file": str(summary_path) if summary_path else "",
        "top_actionable_error": str(summary.get("top_actionable_error") or ""),
        "recommended_next_action": str(summary.get("recommended_next_action") or ""),
        "error_code": str(summary.get("error_code") or summary.get("gui_operation_error_code") or ""),
        "retry_recommended": bool(summary.get("retry_recommended")),
        "retry_reason": str(summary.get("retry_reason") or ""),
    }


def attach_batch_terminal_record(summary: dict[str, Any], *, summary_path: Path | None = None) -> dict[str, Any]:
    record = build_batch_terminal_record(summary, summary_path=summary_path)
    summary["terminal_record"] = record
    return record


def first_non_empty_line(
    text: str,
    *,
    limit: int = 240,
    truncate_text: Callable[[Any, int], str],
) -> str:
    for line in str(text or "").splitlines():
        candidate = line.strip()
        if candidate:
            return truncate_text(candidate, limit)
    return ""


def batch_summary_artifact_path(result_path: Path) -> Path:
    suffix = result_path.suffix or ".json"
    stem = result_path.stem if result_path.suffix else result_path.name
    return result_path.with_name(f"{stem}_summary{suffix}")


def write_batch_summary_artifact(summary_path: Path, summary: dict[str, Any]) -> None:
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with summary_path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, ensure_ascii=True)
        handle.write("\n")


def build_compact_batch_cli_output(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload.get("result_summary")
    compact: dict[str, Any] = {
        "payload_mode": "compact_batch_cli",
        "action": payload.get("action"),
        "succeeded": bool(payload.get("succeeded", False)),
        "requested_execution_lane": payload.get("requested_execution_lane"),
        "effective_execution_lane": payload.get("effective_execution_lane"),
        "batch_fallback_mode": payload.get("batch_fallback_mode"),
    }
    if isinstance(summary, dict) and summary:
        for key in COMPACT_BATCH_SUMMARY_KEYS:
            if key in summary:
                compact[key] = summary[key]
        for key, nested_keys in COMPACT_BATCH_NESTED_SUMMARY_KEYS.items():
            nested = summary.get(key)
            if isinstance(nested, dict):
                compact[key] = {
                    nested_key: nested.get(nested_key)
                    for nested_key in nested_keys
                    if nested.get(nested_key) not in (None, "")
                }
    else:
        for key in (
            "project_root",
            "build_target",
            "compile_name",
            "config_file",
            "build_config_asset",
            "profiles",
            "dry_run",
            "timeout_ms",
            "result_file",
            "summary_file",
            "log_path",
            "raw_log_path",
            "run_id",
            "progress_file",
        ):
            if key in payload:
                compact[key] = payload[key]

    if "summary_file" in payload:
        compact["summary_file"] = payload["summary_file"]
    if "top_actionable_error" in payload:
        compact["top_actionable_error"] = payload["top_actionable_error"]
    if "next_distinct_action" in payload:
        compact["next_distinct_action"] = payload["next_distinct_action"]
    if "recommended_next_action" in payload:
        compact["recommended_next_action"] = payload["recommended_next_action"]
    if "recommended_recovery_command" in payload:
        compact["recommended_recovery_command"] = payload["recommended_recovery_command"]
    compact["payload_mode"] = "compact_batch_cli"
    return {key: value for key, value in compact.items() if value not in (None, "", [], {})}


def batch_cli_output_payload(payload: dict[str, Any], output_mode: str) -> dict[str, Any]:
    if output_mode == "compact":
        return build_compact_batch_cli_output(payload)
    return payload


def _slug(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", value.strip())
    return slug.strip("._") or "batch"


def build_batch_run_id(operation: str, label: str = "") -> str:
    timestamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    suffix = _slug(label or operation)
    return f"{timestamp}_{suffix}"


def batch_progress_sidecar_path(project_root: Path, run_id: str) -> Path:
    return project_root / "Library" / "XUUnityLightMcp" / "logs" / "batch" / run_id / "progress.jsonl"


class BatchProgressReporter:
    def __init__(
        self,
        *,
        run_id: str,
        operation: str,
        log_path: Path,
        progress_path: Path,
        interval_seconds: float = DEFAULT_BATCH_PROGRESS_INTERVAL_SECONDS,
        stdout: bool = True,
    ) -> None:
        self.run_id = run_id
        self.operation = operation
        self.log_path = log_path
        self.progress_path = progress_path
        self.interval_seconds = max(0.1, float(interval_seconds or DEFAULT_BATCH_PROGRESS_INTERVAL_SECONDS))
        self.stdout = stdout
        self.started_at = time.time()

    def emit(
        self,
        phase: str,
        *,
        process_alive: bool = False,
        last_known_output_path: str = "",
        message: str = "",
        process_id: int | None = None,
    ) -> dict[str, Any]:
        event = {
            "event": "batch_progress",
            "run_id": self.run_id,
            "operation": self.operation,
            "phase": phase,
            "elapsed_seconds": int(max(0.0, time.time() - self.started_at)),
            "process_alive": process_alive,
            "log_path": str(self.log_path),
            "last_known_output_path": str(last_known_output_path or ""),
            "message": message or _default_progress_message(phase),
        }
        if process_id is not None:
            event["process_id"] = process_id
        self._write(event)
        return event

    def emit_terminal_record(self, record: dict[str, Any]) -> dict[str, Any]:
        event = {
            "event": "batch_terminal_record",
            "run_id": self.run_id,
            "operation": self.operation,
            "elapsed_seconds": int(max(0.0, time.time() - self.started_at)),
        }
        event.update(record)
        self._write(event)
        return event

    def _write(self, event: dict[str, Any]) -> None:
        encoded = json.dumps(event, ensure_ascii=True, separators=(",", ":"))
        self.progress_path.parent.mkdir(parents=True, exist_ok=True)
        with self.progress_path.open("a", encoding="utf-8") as handle:
            handle.write(encoded)
            handle.write("\n")
        if self.stdout:
            print(encoded, flush=True)


def _default_progress_message(phase: str) -> str:
    if phase == "preflight":
        return "Batch operation preflight started."
    if phase == "prepare_started":
        return "Batch operation preparation started."
    if phase == "prepare_completed":
        return "Batch operation preparation completed."
    if phase == "unity_batch_started":
        return "Unity batch process started."
    if phase == "unity_batch_running":
        return "Unity batch process is still running."
    if phase == "unity_batch_completed":
        return "Unity batch process completed."
    if phase == "artifact_probe_started":
        return "Artifact probe started."
    if phase == "artifact_probe_completed":
        return "Artifact probe completed."
    if phase == "side_effect_scan_completed":
        return "Workspace side-effect scan completed."
    if phase == "summary_written":
        return "Batch summary was written."
    return "Batch operation progressed."


def unity_stdout_target() -> int:
    """Unity prints plain text to stdout; stdout belongs to the JSON answer and to the MCP protocol."""

    try:
        os.fstat(2)
    except OSError:
        return subprocess.DEVNULL
    return 2


def run_subprocess_with_progress(
    command: list[str],
    *,
    reporter: BatchProgressReporter,
    timeout_ms: int | None = None,
    last_known_output_path: str = "",
) -> tuple[int, bool]:
    timeout_seconds = timeout_ms / 1000.0 if timeout_ms is not None and timeout_ms > 0 else None
    deadline = time.time() + timeout_seconds if timeout_seconds is not None else None
    next_heartbeat_at = time.time() + reporter.interval_seconds
    timed_out = False

    try:
        process = subprocess.Popen(command, stdout=unity_stdout_target())
    except OSError as exc:
        message = f"Unity could not be started: {exc}"
        reporter.emit("unity_batch_launch_failed", last_known_output_path=last_known_output_path, message=message)
        raise ToolInvocationError(
            "unity_batch_launch_failed",
            message,
            {"unity_executable": str(command[0]) if command else "", "recommended_next_action": "check_unity_executable"},
        ) from exc
    reporter.emit(
        "unity_batch_started",
        process_alive=process.poll() is None,
        last_known_output_path=last_known_output_path,
        process_id=process.pid,
    )
    batch_exit_code = 0
    try:
        while True:
            return_code = process.poll()
            if return_code is not None:
                batch_exit_code = int(return_code)
                break

            now = time.time()
            if deadline is not None and now >= deadline:
                timed_out = True
                batch_exit_code = 124
                process.kill()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
                break

            if now >= next_heartbeat_at:
                reporter.emit(
                    "unity_batch_running",
                    process_alive=True,
                    last_known_output_path=last_known_output_path,
                )
                next_heartbeat_at = now + reporter.interval_seconds

            wait_slice = min(1.0, max(0.1, reporter.interval_seconds / 10.0))
            if deadline is not None:
                wait_slice = min(wait_slice, max(0.1, deadline - now))
            try:
                batch_exit_code = int(process.wait(timeout=wait_slice))
                break
            except subprocess.TimeoutExpired:
                continue
    finally:
        reporter.emit(
            "unity_batch_completed",
            process_alive=process.poll() is None,
            last_known_output_path=last_known_output_path,
        )

    return batch_exit_code, timed_out


def batch_phase_for_action(action: str) -> str:
    if action == "plain_batch_build":
        return "build"
    if action.startswith("batch_"):
        return "validation"
    return "batch"


def derive_batch_unity_outcome(result_payload: dict[str, Any] | None, succeeded: bool) -> str:
    if not isinstance(result_payload, dict):
        return "completed_ok" if succeeded else "unknown"

    for key in ("outcome", "status", "build_result"):
        value = str(result_payload.get(key) or "").strip()
        if value:
            return value

    compile_result = ((result_payload.get("compile") or {}).get("result") or {}) if isinstance(result_payload.get("compile"), dict) else {}
    if isinstance(compile_result, dict):
        value = str(compile_result.get("status") or "").strip()
        if value:
            return value

    matrix_payload = result_payload.get("matrix") or {}
    if isinstance(matrix_payload, dict):
        value = str(matrix_payload.get("status") or "").strip()
        if value:
            return value

    tests_payload = result_payload.get("tests") or {}
    if isinstance(tests_payload, dict):
        value = str(tests_payload.get("status") or "").strip()
        if value:
            return value

    return "completed_ok" if succeeded else "unknown"


def summarize_batch_result_payload(
    result_payload: dict[str, Any] | None,
    *,
    truncate_text: Callable[[Any, int], str],
) -> dict[str, Any]:
    if not isinstance(result_payload, dict):
        return {}

    summary: dict[str, Any] = {}
    operation = str(result_payload.get("operation") or "")
    for key in (
        "action",
        "operation",
        "outcome",
        "succeeded",
        "build_result",
        "requested_build_target",
        "total_errors",
        "build_errors",
        "startup_errors",
        "total_warnings",
        "total_size_bytes",
        "output_path",
        "output_directory",
    ):
        if key in result_payload:
            summary[key] = result_payload[key]

    compile_payload = result_payload.get("compile") or {}
    if operation == "unity.compile.player_scripts" and isinstance(result_payload.get("result"), dict):
        compile_payload = {"result": result_payload.get("result")}
        operation = "compile-player-scripts"
    if operation == "compile-player-scripts" and isinstance(compile_payload, dict) and compile_payload:
        compile_result = compile_payload.get("result") or {}
        if isinstance(compile_result, dict) and compile_result:
            summary["compile"] = {
                "status": compile_result.get("status"),
                "compiled_assembly_count": compile_result.get("compiled_assembly_count"),
                "rebuilt_assembly_count": compile_result.get("rebuilt_assembly_count"),
                "cached_assembly_count": compile_result.get("cached_assembly_count"),
                "rebuild_evidence_status": compile_result.get("rebuild_evidence_status"),
                "rebuild_evidence_basis": compile_result.get("rebuild_evidence_basis"),
                "error_count": compile_result.get("error_count"),
            }
            if "warning_count" in compile_result and compile_result.get("warning_count") is not None:
                summary["compile"]["warning_count"] = compile_result.get("warning_count")

    matrix_payload = result_payload.get("matrix") or {}
    if operation == "unity.compile.matrix" and not matrix_payload and "status" in result_payload:
        matrix_payload = result_payload
        operation = "compile-matrix"
    if operation == "compile-matrix" and isinstance(matrix_payload, dict) and matrix_payload:
        summary["matrix"] = {
            "status": matrix_payload.get("status"),
            "total": matrix_payload.get("total"),
            "passed": matrix_payload.get("passed"),
            "failed": matrix_payload.get("failed"),
            "skipped": matrix_payload.get("skipped"),
            "rebuilt_assembly_count": matrix_payload.get("rebuilt_assembly_count"),
            "cached_assembly_count": matrix_payload.get("cached_assembly_count"),
            "rebuild_evidence_status": matrix_payload.get("rebuild_evidence_status"),
            "rebuild_evidence_basis": matrix_payload.get("rebuild_evidence_basis"),
            "warning_count": matrix_payload.get("warning_count"),
            "unique_warning_count": matrix_payload.get("unique_warning_count"),
            "warnings_truncated": matrix_payload.get("warnings_truncated"),
            "warnings": list(matrix_payload.get("warnings") or [])[:COMPILE_WARNING_SAMPLE_LIMIT],
        }

    tests_payload = result_payload.get("tests") or {}
    if operation == "editmode-tests" and isinstance(tests_payload, dict) and tests_payload:
        summary["tests"] = {
            "status": tests_payload.get("status"),
            "total": tests_payload.get("total"),
            "passed": tests_payload.get("passed"),
            "failed": tests_payload.get("failed"),
            "skipped": tests_payload.get("skipped"),
        }

    top_actionable_error = first_non_empty_line(
        result_payload.get("top_actionable_error") or "",
        truncate_text=truncate_text,
    )
    if not top_actionable_error:
        top_actionable_error = first_non_empty_line(
            result_payload.get("exception_message") or "",
            truncate_text=truncate_text,
        )
    if top_actionable_error:
        summary["top_actionable_error"] = top_actionable_error

    return summary


def build_batch_execution_summary(
    *,
    action: str,
    result_payload: dict[str, Any] | None,
    batch_exit_code: int,
    succeeded: bool,
    result_path: Path,
    log_path: Path,
    log_excerpt_hint: str,
    truncate_text: Callable[[Any, int], str],
) -> dict[str, Any]:
    summary = {
        "action": action,
        "phase": batch_phase_for_action(action),
        "transport_outcome": "batch_process_exited_cleanly" if batch_exit_code == 0 else "batch_process_failed",
        "unity_outcome": derive_batch_unity_outcome(result_payload, succeeded),
        "succeeded": succeeded,
        "batch_exit_code": batch_exit_code,
        "result_file": str(result_path),
        "raw_log_path": str(log_path),
        "next_step": "Inspect raw_log_path only if result_file and this summary are insufficient.",
    }
    summary.update(
        summarize_batch_result_payload(
            result_payload,
            truncate_text=truncate_text,
        )
    )
    if "total_errors" in summary:
        summary.update(classify_build_error_counts(summary["total_errors"], read_license_log(log_path)))
    if log_excerpt_hint and "top_actionable_error" not in summary:
        summary["log_excerpt_hint"] = log_excerpt_hint
    return summary


def file_fingerprint(path: Path) -> tuple[int, int, int] | None:
    try:
        stat = path.stat()
    except OSError:
        return None
    return stat.st_ino, stat.st_mtime_ns, stat.st_size


def scan_batch_log(log_path: Path, *, match_pattern: str = "") -> dict[str, list[str]] | None:
    """Distinct evidence lines in log order, or None when the log cannot be read."""

    patterns = {
        "compile_errors": COMPILE_ERROR_LINE_PATTERN,
        "shader_errors": SHADER_ERROR_LINE_PATTERN,
        "player_data_reused": PLAYER_DATA_REUSED_LINE_PATTERN,
        "method_errors": PROJECT_METHOD_ERROR_LINE_PATTERN,
        "exceptions": EXCEPTION_LINE_PATTERN,
    }
    if match_pattern:
        patterns["matched"] = re.compile(match_pattern)
    found: dict[str, dict[str, None]] = {key: {} for key in patterns}
    try:
        with log_path.open("r", encoding="utf-8", errors="replace") as handle:
            for raw_line in handle:
                line = raw_line.strip()
                for key, pattern in patterns.items():
                    if line and pattern.search(line):
                        found[key].setdefault(line[:COMPILE_ERROR_LINE_MAX_CHARS])
    except OSError:
        return None
    return {key: list(lines) for key, lines in found.items()}


def attach_batch_log_findings(
    summary: dict[str, Any],
    findings: dict[str, list[str]] | None,
    *,
    result_written: bool,
    timed_out: bool = False,
) -> None:
    if findings is None:
        return
    action = str(summary.get("action") or "")
    succeeded = bool(summary.get("succeeded"))
    if action == "plain_batch_build":
        shader_errors = findings["shader_errors"]
        if shader_errors:
            summary["shader_check"] = "compiled"
            summary["shader_error_count"] = len(shader_errors)
            summary["first_shader_error"] = shader_errors[0]
        elif succeeded and findings["player_data_reused"]:
            # Unity repeats no shader error while it reuses player data, so silence proves nothing here.
            summary["shader_check"] = "skipped_player_data_unchanged"
        elif succeeded:
            summary["shader_check"] = "compiled"
            summary["shader_error_count"] = 0
    if "matched" in findings:
        summary["matched_log_line_count"] = len(findings["matched"])
        summary["matched_log_lines"] = findings["matched"][:MATCHED_LOG_LINE_LIMIT]
    if succeeded:
        return

    compile_errors = findings["compile_errors"]
    if compile_errors:
        summary["compile_error_count"] = len(compile_errors)
        summary["first_compile_error"] = compile_errors[0]
    if timed_out or result_written:
        return
    if compile_errors:
        summary["unity_outcome"] = "script_compile_failed"
        summary.setdefault("top_actionable_error", compile_errors[0])
        summary.setdefault("recommended_next_action", "fix_compile_errors")
    elif action == PROJECT_METHOD_ACTION:
        reason = f"Project method exited with code {summary.get('batch_exit_code')}."
        if findings["method_errors"]:
            reason = findings["method_errors"][0]
            if reason.endswith("threw exception.") and findings["exceptions"]:
                reason = f"{reason} {findings['exceptions'][-1]}"
        summary.setdefault("top_actionable_error", reason)
    if "top_actionable_error" in summary:
        summary.pop("log_excerpt_hint", None)


def describe_output_artifact(path_value: str, *, build_succeeded: bool) -> dict[str, Any]:
    """Says whose player is on disk: a failed build leaves the previous one in place."""

    path = Path(path_value)
    newest = 0.0
    exists = path.exists()
    if exists:
        candidates = [path]
        if path.is_dir():
            candidates = [Path(folder) / name for folder, _, names in os.walk(path) for name in names] or [path]
        for candidate in candidates:
            try:
                newest = max(newest, candidate.lstat().st_mtime)
            except OSError:
                continue
    artifact: dict[str, Any] = {
        "path": str(path),
        "exists": exists,
        "produced_by_this_run": bool(exists and build_succeeded),
    }
    if newest:
        artifact["modified_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(newest))
    return artifact


def classify_build_error_counts(total_errors: int, log_text: str) -> dict[str, Any]:
    """Separate recovered licensing startup lines; preserve Unity's original count."""
    pending = 0
    recovered = 0
    startup_error = re.compile(
        r"LicensingClient has failed validation; ignoring|Access token is unavailable", re.IGNORECASE
    )
    for line in log_text.splitlines():
        if ENTITLEMENT_SUCCESS.search(line):
            recovered += pending
            pending = 0
        elif startup_error.search(line):
            pending += 1
    startup = min(max(0, int(total_errors)), recovered)
    return {
        "total_errors": total_errors,
        "build_errors": max(0, int(total_errors) - startup),
        "startup_errors": startup,
        "error_count_classification_basis": "recovered_licensing_lines_in_build_log",
    }


def build_batch_prepare_failure_summary(
    *,
    action: str,
    result_path: Path,
    log_path: Path,
    exc: Any,
    truncate_text: Callable[[Any, int], str],
) -> dict[str, Any]:
    details = dict(getattr(exc, "details", None) or {})
    summary = {
        "action": action,
        "phase": "prepare",
        "transport_outcome": "batch_prepare_blocked",
        "unity_outcome": "not_started",
        "succeeded": False,
        "error_code": str(getattr(exc, "code", "") or ""),
        "top_actionable_error": first_non_empty_line(
            exc.message or exc.code,
            limit=320,
            truncate_text=truncate_text,
        ),
        "result_file": str(result_path),
        "raw_log_path": str(log_path),
        "next_step": "Resolve the prepare blocker, then rerun the batch command.",
    }
    for key in (
        "recommended_next_action",
        "recommended_recovery_command",
        "closeout_verification_required",
        "closeout_verification_note",
        "live_editor_pids",
        "live_project_editor_pids",
        "same_project_editor_closed",
        "process_exit_verified",
        "process_visibility_available",
        "process_visibility_error_code",
        "closeout_classification",
        "next_distinct_action",
        "requested_execution_lane",
        "effective_execution_lane",
        "lane_fallback_reason",
        "batch_fallback_mode",
        "license_batchmode_supported",
        "license_blocker_code",
        "batchmode_probe_log_path",
        "start_editor_state",
        "restore_editor_state",
        "gui_fallback_log_path",
        "classification",
        "retry_recommended",
        "retry_reason",
        "safe_to_retry",
        "heartbeat_age_seconds",
        "busy_reason",
        "editor_quit_by_wrapper",
    ):
        if key in details:
            summary[key] = details[key]
    if summary.get("recommended_recovery_command"):
        summary["next_step"] = (
            "Run recommended_recovery_command, require process_exit_verified=true, then rerun the batch command."
        )
    return summary


def attach_batch_summary_to_error(
    exc: Any,
    *,
    summary_path: Path,
    summary: dict[str, Any],
    tool_invocation_error_type: type,
) -> Any:
    details = dict(exc.details or {})
    details["batch_summary_file"] = str(summary_path)
    details["batch_failure_summary"] = summary
    return tool_invocation_error_type(exc.code, exc.message, details)
