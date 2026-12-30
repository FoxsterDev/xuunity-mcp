# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
import json
import time
import subprocess
import uuid
from server_host_call_timing import measure_host_stage, timed_host_call
from server_core import bridge_enable_recovery_command

from contextlib import nullcontext
from pathlib import Path
from typing import Any, Callable, TypeVar

# Registry type re-exports
from server_registry import (
    ProjectContext,
    get_project_context,
    refresh_project_context,
    list_active_project_contexts,
    forget_project_context,
    prune_stale_project_contexts,
)

# Core imports
from server_core import ToolInvocationError, launcher_command_name, quoted_shell_path, read_json, render_launcher_cli, write_json
from server_bridge_journal import (
    read_request_journal_events,
    record_request_refused_event,
    summarize_request_attribution,
    write_host_request_journal_event,
)
from server_specs import (
    OPERATION_LIFECYCLE_POLICIES,
    SCENARIO_DEFINITION_SCHEMA,
    SCENARIO_STEP_KINDS,
    SCENARIO_STEP_STATUSES,
    SCENARIO_TERMINAL_STATUSES,
    STARTUP_POLICIES,
    TOOLS,
)
from server_console_hygiene import finalize_console_items
from server_health import (
    EDITOR_LOG_GREP_ABS_MAX_CHARS,
    EDITOR_LOG_GREP_MIN_CHARS,
    EDITOR_LOG_GREP_MAX_CHARS,
    FRESH_HEARTBEAT_MAX_AGE_SECONDS,
    annotate_console_grep_false_empty,
    project_console_messages_only,
    annotate_console_tail_payload,
    apply_console_tail_byte_budget,
    build_editor_log_identity,
    build_editor_log_diagnosis,
    classify_project_health,
    grep_editor_log_payload,
    tail_editor_log_payload,
    SINCE_ANCHORS,
)
from server_license import (
    GUI_ADMISSION_OVERRIDE_ENV,
    build_license_capabilities,
    classify_license_log,
    gui_admission_override_enabled,
)
from server_loading_timing import request_loading_timing_summary
from server_capability_generation import capability_report_generation_view
from server_host_platform import current_host_platform_adapter
from server_mcp_protocol import (
    JsonRpcError,
    build_initialize_result as build_initialize_result_base,
    handle_json_rpc_message as handle_json_rpc_message_base,
    list_tools_result as list_tools_result_base,
    serve_stdio as serve_stdio_base,
)
from server_mcp_tools import (
    call_tool as call_tool_base,
    call_unity_compile_build_config_matrix_tool as call_unity_compile_build_config_matrix_tool_base,
    call_unity_maintenance_prune_tool as call_unity_maintenance_prune_tool_base,
    call_unity_request_final_status_tool as call_unity_request_final_status_tool_base,
    call_unity_scenario_result_summary_tool as call_unity_scenario_result_summary_tool_base,
    call_unity_scenario_run_and_wait_tool as call_unity_scenario_run_and_wait_tool_base,
    call_unity_status_summary_tool as call_unity_status_summary_tool_base,
    validate_declared_argument_types,
)
from server_bridge_final_status import build_compact_final_status_projection
from server_device_tools import DEVICE_TOOL_HANDLERS
from server_readiness_summary import build_ensure_ready_summary
from server_bridge_payloads import (
    bridge_response_to_tool_result as bridge_response_to_tool_result_data,
    normalize_response_payload_from_lifecycle as normalize_response_payload_from_lifecycle_data,
    scenario_failure_tool_result as scenario_failure_tool_result_data,
    relabel_reconciled_playmode_reload,
    _decode_bridge_payload_dict,
    _bridge_error_code,
)
from server_bridge_runtime import (
    DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
    DEFAULT_IDLE_STABLE_CYCLES,
    active_scenario_run_path,
    annotate_bridge_state_with_liveness,
    build_bridge_stabilization_summary,
    build_request_final_status,
    bridge_enabled,
    bridge_identity_from_state,
    bridge_root,
    bridge_state_path,
    cancel_request_best_effort,
    captures_dir,
    cleanup_stale_request_artifacts,
    default_editor_log_path,
    derive_busy_reason,
    expected_playmode_state_for_action,
    fail_if_compile_broken_for_operation,
    heartbeat_age_seconds,
    inspect_stale_request_artifacts,
    inspect_bridge_state_liveness,
    invoke_bridge_transport,
    logs_dir,
    maybe_record_settle_lifecycle_transition,
    pid_is_alive,
    read_best_effort_bridge_state,
    read_request_journal_events,
    report_operation_progress_phase,
    request_journal_dir,
    scenario_results_dir,
    summarize_state_for_error,
    try_read_bridge_state,
    try_read_live_editor_state,
    wait_for_editor_idle,
    wait_for_playmode_state,
)
from server_bridge_constants import POST_RESET_RECOVERY_RESPONSE_KEY
from server_bridge_paths import test_result_path
from server_editor_host import (
    activate_unity_editor,
    bridge_state_is_ready,
    build_batch_validation_command,
    build_plain_batch_build_command,
    classify_editor_log,
    clear_stale_bridge_state,
    clear_stale_project_lock,
    default_batch_build_log_path,
    default_batch_operation_log_path,
    default_batch_operation_result_path,
    default_batch_build_result_path,
    detect_unity_app_path_for_project,
    find_running_unity_editors_for_project,
    list_live_project_editor_pids,
    open_unity_editor,
    process_visibility_summary,
    read_recent_editor_log,
    resolve_batch_build_output_path,
    resolve_editor_log_path,
    restore_host_opened_editor_state,
    terminate_editor_pid,
    try_read_host_editor_session_state,
    update_host_editor_session_pid,
    verify_project_editor_closed,
    wait_for_ready,
)
from server_project_reporting import (
    apply_discovery_to_final_status_summary_data,
    apply_discovery_to_scenario_payload_data,
    build_discovery_scenario_result_summary_for_error_data,
    build_discovery_status_summary_for_error_data,
    build_project_discovery_report_data,
    build_registry_context_report_data,
    build_request_final_status_from_context_data,
    build_scenario_result_summary_from_context_data,
    enrich_error_details_with_discovery_data,
)
from server_registry import BridgeRegistry
from server_scenario_polling import (
    is_terminal_scenario_status as is_terminal_scenario_status_data,
    wait_for_scenario_result_data,
)
from server_summaries import (
    build_scenario_decision_verdict,
    build_scenario_result_summary,
    build_status_summary,
    normalize_scenario_payload,
    prune_project_artifacts,
    try_read_json_dict,
    truncate_text,
)
from server_workspace_effects import (
    build_workspace_side_effects,
    capture_git_dirty_paths,
    load_side_effect_allow_file,
    unavailable_workspace_side_effects,
)

# Setup wizard, project context and metadata wrappers
from server_project_context import (
    ensure_project_root as ensure_project_root_base,
    find_latest_request_event,
    find_repo_local_package_source,
    inspect_package_dependency_alignment,
)
from server_setup_wizard import (
    LIGHT_MCP_PACKAGE_NAME as SETUP_LIGHT_MCP_PACKAGE_NAME,
    TEST_FRAMEWORK_CAPABILITY_DEFINE,
    TEST_FRAMEWORK_PACKAGE_NAME,
    apply_uninstall_plan,
    apply_setup_plan,
    build_uninstall_plan,
    build_setup_plan,
    classify_test_framework_state,
    install_test_framework,
    normalize_project_root as normalize_setup_project_root,
    parse_unity_version,
    validate_setup,
)
from server_scenario_results import (
    latest_persisted_scenario_result_summary,
    list_persisted_scenario_result_summaries,
    reconcile_persisted_scenario_result as reconcile_persisted_scenario_result_data,
)
from server_operation_evidence import (
    attach_operation_evidence_to_payload,
    attach_persisted_scenario_result_evidence,
    parse_utc_timestamp,
)
from server_project_actions import (
    build_project_action_invocation_payload,
    build_project_action_scenario,
    load_project_action_catalog,
    normalize_project_action_scenario,
    project_action_catalog_payload,
    resolve_project_action,
    scaffold_project_hook,
)
from server_build_config import build_compile_matrix_args_from_build_config
from server_batch_reporting import (
    DEFAULT_BATCH_PROGRESS_INTERVAL_SECONDS,
    BatchProgressReporter,
    attach_batch_summary_to_error,
    batch_cli_output_payload,
    batch_summary_artifact_path,
    build_batch_execution_summary,
    build_batch_prepare_failure_summary,
    build_batch_run_id,
    run_subprocess_with_progress,
    write_batch_summary_artifact,
    batch_progress_sidecar_path,
    first_non_empty_line,
)
from server_batch_lanes import (
    attach_batch_lane_fields_to_summary_data,
    attach_license_lane_fields_data,
    batch_lane_preflight_blocker_data,
    batch_start_editor_state_data,
    ensure_batch_project_closed_data,
    gui_fallback_busy_reasons_data,
    infer_gui_operation_succeeded_data,
    load_batch_side_effect_allow_config_data,
    normalize_batch_fallback_mode_data,
    progress_stdout_enabled_data,
    run_batch_operation_data,
    run_gui_fallback_operation_data,
)
from server_runtime_config import (
    resolve_operation_default_timeout_ms,
    resolve_operation_lifecycle_policy_overrides,
)
from server_artifact_probe import load_artifact_probe_config, run_artifact_probe
from server_artifact_registry import register_artifact, resolve_workspace_root, write_artifact_report
from server_recovery_commands import recommended_recovery_tool_for_action
from server_sdk_dependency_verify import run_sdk_dependency_verify
from server_sdk_diff_guard import run_sdk_generated_diff_guard
from server_sdk_package_restore import run_sdk_package_restore
from server_ui_fixture import validate_ui_fixture
from server_ui_interaction import validate_ui_interactions
from server_ui_reference_compare import compare_ui_reference
from server_ui_vision_packet import build_vision_packet, submit_vision_review
from server_ui_vision_sheet import DEFAULT_MAX_PANEL_HEIGHT as VISION_DEFAULT_MAX_PANEL_HEIGHT
from server_ui_reference_manifest import DEFAULT_REFERENCE_CATEGORY as UI_REFERENCE_DEFAULT_CATEGORY
from server_ui_reference_registry import register_ui_reference, validate_ui_reference

# ProcessLauncher for self-invocation
from server_process_launcher import ProcessLauncher
from server_batch_context import (
    DISCOVERY_NEXT_ACTION_COMMANDS,
    DISCOVERY_STATUS_FALLBACK_ERROR_CODES,
    MUTATING_BRIDGE_OPERATIONS,
    RECOVERY_RECONCILIATION_ACTIONS,
    SCENARIO_RECOVERY_ERROR_CODES,
    TProjectOperationResult,
    apply_discovery_to_final_status_summary,
    apply_discovery_to_scenario_payload,
    bridge_operation_requires_request_lock,
    build_discovery_scenario_result_summary_for_error,
    build_project_discovery_report,
    build_registry_context_report,
    build_request_final_status_from_context,
    build_scenario_result_summary_from_context,
    build_status_summary_from_context,
    build_tool_error_payload,
    current_project_context_bridge_state,
    current_project_context_discovery_details,
    current_project_context_host_session_state,
    default_light_mcp_package_version,
    default_local_package_source,
    emit_tool_error_summary,
    enrich_error_details_with_discovery,
    enrich_tool_invocation_error_with_discovery,
    ensure_project_root,
    mcp_json_result,
    recommended_recovery_command_for_project,
    run_in_project_request_lock,
)
from server_batch_recovery import (
    build_batch_editor_conflict_details,
    build_discovery_status_summary_for_error,
    build_editor_relaunch_attribution,
    classify_compile_probe_failure,
    execute_host_health_recovery_policy,
    maybe_fail_fast_offline_ensure_ready_without_open,
    recover_project_bridge_for_reconciliation,
    run_active_target_compile_probe,
    run_batch_build_config_compile_matrix_probe,
    run_editor_open_compile_preflight,
    run_self_json_command,
    run_self_json_command_with_completed,
)

# Protocol metadata
PROTOCOL_VERSION = "2025-06-18"
SERVER_INFO = {
    "name": "xuunity-mcp",
    "version": "0.3.93",
}

# === Block A: Registry & Discovery Helpers ===
MUTATING_BRIDGE_OPERATIONS = frozenset(
    {
        "unity.project.refresh",
        "unity.compile.player_scripts",
        "unity.compile.matrix",
        "unity.tests.run_editmode",
        "unity.tests.run_playmode",
        "unity.package.install_test_framework",
        "unity.build_player",
        "unity.playmode.set",
        "unity.scene.open",
        "unity.build_target.switch",
        "unity.editor.quit",
    }
)
TProjectOperationResult = TypeVar("TProjectOperationResult")


def default_local_package_source() -> Path:
    module_dir = Path(__file__).resolve().parent
    candidates = (
        module_dir.parent / "packages" / "com.xuunity.light-mcp",  # source checkout/templates
        module_dir / "packages" / "com.xuunity.light-mcp",  # installed helper root
    )
    for candidate in candidates:
        if (candidate / "package.json").is_file():
            return candidate
    return candidates[0]


def default_light_mcp_package_version() -> str:
    package_path = default_local_package_source() / "package.json"
    try:
        payload = read_json(package_path)
    except Exception:
        return "0.0.0"
    if isinstance(payload, dict):
        return str(payload.get("version") or "0.0.0")
    return "0.0.0"


def mcp_json_result(payload: dict[str, Any], *, is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=True)}],
        "structuredContent": payload,
        "isError": is_error,
    }


def apply_discovery_to_final_status_summary(
    summary: dict[str, Any],
    project_root: Path,
) -> dict[str, Any]:
    return apply_discovery_to_final_status_summary_data(
        summary,
        discovery=current_project_context_discovery_details(project_root),
    )


def apply_discovery_to_scenario_payload(
    payload: dict[str, Any],
    project_root: Path,
) -> dict[str, Any]:
    return apply_discovery_to_scenario_payload_data(
        payload,
        project_root=project_root,
        discovery=current_project_context_discovery_details(project_root),
    )


def build_scenario_result_summary_from_context(
    project_root: Path,
    payload: dict[str, Any],
) -> dict[str, Any]:
    return build_scenario_result_summary_from_context_data(
        project_root,
        payload,
        discovery=current_project_context_discovery_details(project_root),
        build_scenario_result_summary=build_scenario_result_summary,
        scenario_terminal_statuses=SCENARIO_TERMINAL_STATUSES,
    )


def build_discovery_scenario_result_summary_for_error(
    project_root: Path,
    run_id: str,
    scenario_name: str,
    exc: ToolInvocationError,
) -> dict[str, Any]:
    return build_discovery_scenario_result_summary_for_error_data(
        project_root,
        run_id,
        scenario_name,
        exc,
        build_scenario_result_summary_from_context=build_scenario_result_summary_from_context,
        enrich_error_details_with_discovery=enrich_error_details_with_discovery,
    )


def build_request_final_status_from_context(
    project_root: Path,
    request_id: str,
    operation: str = "",
    poll_timeout_ms: int = 0,
) -> dict[str, Any]:
    return build_request_final_status_from_context_data(
        project_root,
        request_id,
        operation=operation,
        poll_timeout_ms=poll_timeout_ms,
        build_request_final_status=build_request_final_status,
        current_project_context_bridge_state=current_project_context_bridge_state,
        discovery=current_project_context_discovery_details(project_root),
    )


PROMOTED_ONLY_ERROR_DETAIL_KEYS = ("request_final_status", "bridge_stabilization")


def build_tool_error_payload(exc: ToolInvocationError) -> dict[str, Any]:
    details = dict(exc.details or {})
    error: dict[str, Any] = {
        "code": exc.code,
        "message": exc.message,
    }
    if details:
        error["details"] = details

    payload: dict[str, Any] = {"error": error}
    for key in (
        "classification",
        "request_id",
        "operation",
        "request_submitted",
        "request_ownership_acquired",
        "transport_outcome",
        "operation_outcome",
        "result_trust_class",
        "terminal_disposition",
        "completion_source",
        "host_delivery_pending",
        "host_delivery_unproven",
        "request_timeout_ms",
        "delivery_deadline_elapsed",
        "missing_reason",
        "bridge_generation_delta",
        "safe_next_action",
        "heartbeat_age_seconds",
        "busy_reason",
        "blocking_reasons",
        "safe_to_retry",
        "recommended_next_action",
        "next_distinct_action",
        "closeout_classification",
        "closeout_verified",
        "process_visibility_available",
        "process_visibility_error_code",
        "same_project_editor_closed",
        "process_exit_verified",
        "quit_request_accepted",
        "requested_execution_lane",
        "effective_execution_lane",
        "lane_fallback_reason",
        "batch_fallback_mode",
        "license_batchmode_supported",
        "license_blocker_code",
        "batchmode_probe_log_path",
        "transport",
        "initial_bridge_generation",
        "initial_bridge_session_id",
        "current_bridge_generation",
        "current_bridge_session_id",
        "retryable",
        "request_processed",
        "automatic_retry_safe",
        "bridge_stabilization",
        "request_final_status",
        "request_final_status_payload_mode",
        "recovery_tool",
        "recovery_tool_arguments",
        "journal_event_path",
        "delivery_event_path",
        "recommended_recovery_command",
        "full_payload_available",
        "full_payload_recovery_command",
        "full_payload_tool_arguments",
        "package_import_state",
        "package_import_diagnosis",
        "live_project_editor_pids",
        "batch_summary_file",
        "batch_failure_summary",
    ):
        if key in details:
            payload[key] = details[key]
    for key in PROMOTED_ONLY_ERROR_DETAIL_KEYS:
        if key in payload and isinstance(error.get("details"), dict):
            error["details"].pop(key, None)
    return payload


def expand_full_error_payload(project_root: Path, payload: dict[str, Any]) -> dict[str, Any]:
    if str(payload.get("request_final_status_payload_mode") or "") != "compact_transport_failure":
        return payload
    request_id = str(payload.get("request_id") or "")
    if not request_id:
        return payload
    expanded = dict(payload)
    try:
        expanded["request_final_status"] = build_request_final_status(
            project_root,
            request_id,
            str(payload.get("operation") or ""),
            return_reclassified_terminal_immediately=False,
        )
    except Exception:
        return payload
    expanded["request_final_status_payload_mode"] = "full"
    return expanded


def emit_tool_error_summary(payload: dict[str, Any]) -> None:
    if not isinstance(payload, dict):
        return

    error = payload.get("error")
    if not isinstance(error, dict):
        return

    code = str(error.get("code") or "")
    message = first_non_empty_line(str(error.get("message") or ""), limit=200, truncate_text=truncate_text)
    request_id = str(payload.get("request_id") or "")
    request_submitted = payload.get("request_submitted")
    request_ownership_acquired = payload.get("request_ownership_acquired")
    recommended_next_action = str(payload.get("recommended_next_action") or "")
    recommended_recovery_command = str(payload.get("recommended_recovery_command") or "")
    transport_outcome = str(payload.get("transport_outcome") or "")
    operation_outcome = str(payload.get("operation_outcome") or "")
    terminal_disposition = str(payload.get("terminal_disposition") or "")
    safe_next_action = str(payload.get("safe_next_action") or "")
    closeout_classification = str(payload.get("closeout_classification") or "")
    closeout_verified = payload.get("closeout_verified")
    process_visibility_error_code = str(payload.get("process_visibility_error_code") or "")
    same_project_editor_closed = payload.get("same_project_editor_closed")
    process_exit_verified = payload.get("process_exit_verified")
    next_distinct_action = str(payload.get("next_distinct_action") or "")
    requested_execution_lane = str(payload.get("requested_execution_lane") or "")
    effective_execution_lane = str(payload.get("effective_execution_lane") or "")
    lane_fallback_reason = str(payload.get("lane_fallback_reason") or "")
    license_blocker_code = str(payload.get("license_blocker_code") or "")

    parts = ["[xuunity-mcp] request_failure"]
    if code:
        parts.append(f"code={code}")
    if request_submitted is not None:
        parts.append(f"request_submitted={str(bool(request_submitted)).lower()}")
    if request_ownership_acquired is not None:
        parts.append(f"request_ownership_acquired={str(bool(request_ownership_acquired)).lower()}")
    if request_id:
        parts.append(f"request_id={request_id}")
    if transport_outcome:
        parts.append(f"transport_outcome={transport_outcome}")
    if operation_outcome:
        parts.append(f"operation_outcome={operation_outcome}")
    if terminal_disposition:
        parts.append(f"terminal_disposition={terminal_disposition}")
    if safe_next_action:
        parts.append(f"safe_next_action={safe_next_action}")
    if requested_execution_lane:
        parts.append(f"requested_execution_lane={requested_execution_lane}")
    if effective_execution_lane:
        parts.append(f"effective_execution_lane={effective_execution_lane}")
    if lane_fallback_reason:
        parts.append(f"lane_fallback_reason={lane_fallback_reason}")
    if license_blocker_code:
        parts.append(f"license_blocker_code={license_blocker_code}")
    if closeout_classification:
        parts.append(f"closeout_classification={closeout_classification}")
    if closeout_verified is not None:
        parts.append(f"closeout_verified={str(bool(closeout_verified)).lower()}")
    if process_visibility_error_code:
        parts.append(f"process_visibility_error_code={process_visibility_error_code}")
    if same_project_editor_closed is not None:
        parts.append(f"same_project_editor_closed={str(bool(same_project_editor_closed)).lower()}")
    if process_exit_verified is not None:
        parts.append(f"process_exit_verified={str(bool(process_exit_verified)).lower()}")
    if recommended_next_action:
        parts.append(f"recommended_next_action={recommended_next_action}")
    if next_distinct_action:
        parts.append(f"next_distinct_action={next_distinct_action}")

    try:
        sys.stderr.write(" ".join(parts) + "\n")
        if message:
            sys.stderr.write(f"[xuunity-mcp] error_message {message}\n")
        if recommended_recovery_command:
            sys.stderr.write(
                "[xuunity-mcp] recovery_command "
                f"{recommended_recovery_command}\n"
            )
        sys.stderr.flush()
    except Exception:
        pass


def build_registry_context_report() -> dict[str, Any]:
    return build_registry_context_report_data(
        list_active_project_contexts(),
        now=time.time(),
    )


def ensure_project_root(project_root: str) -> Path:
    return get_project_context(project_root).project_root


def bridge_operation_requires_request_lock(operation: str) -> bool:
    return str(operation or "").strip() in MUTATING_BRIDGE_OPERATIONS


def run_in_project_request_lock(
    context: ProjectContext,
    operation: str,
    callback: Callable[[], TProjectOperationResult],
) -> TProjectOperationResult:
    lock_scope = context.request_lock if bridge_operation_requires_request_lock(operation) else nullcontext()
    with lock_scope:
        return callback()


def current_project_context_bridge_state(project_root: Path) -> dict[str, Any]:
    context = refresh_project_context(project_root)
    if bool((getattr(context, "discovery_details", {}) or {}).get("bridge_owned_by_non_main_process")):
        return {}
    return read_best_effort_bridge_state(project_root) or dict(context.last_bridge_state or {})


def current_project_context_host_session_state(project_root: Path) -> dict[str, Any]:
    context = refresh_project_context(project_root)
    return dict(context.last_host_editor_session_state or {})


def _attach_editor_log_identity(
    project_root: Path,
    context: ProjectContext,
    discovery: dict[str, Any],
) -> dict[str, Any]:
    def dict_or_empty(value: Any) -> dict[str, Any]:
        return dict(value) if isinstance(value, dict) else {}

    enriched = dict(discovery or {})
    bridge_state = dict_or_empty(getattr(context, "last_bridge_state", None))
    host_session_state = dict_or_empty(getattr(context, "last_host_editor_session_state", None))
    active_log_value = (
        bridge_state.get("editor_log_path")
        or bridge_state.get("console_log_path")
        or host_session_state.get("editor_log_path")
        or default_editor_log_path(project_root)
    )
    try:
        active_log_path = Path(str(active_log_value)).expanduser().resolve()
    except OSError:
        active_log_path = default_editor_log_path(project_root)
    identity = build_editor_log_identity(
        project_root,
        active_log_path,
        bridge_state=bridge_state,
        host_session_state=host_session_state,
    )
    enriched["editor_log_identity"] = identity
    enriched["active_editor_log_path"] = str(identity.get("active_editor_log_path") or "")
    enriched["newer_foreign_editor_log_detected"] = bool(identity.get("newer_foreign_editor_log_detected"))
    enriched["newer_foreign_editor_log_count"] = int(identity.get("newer_foreign_editor_log_count") or 0)
    return enriched


def current_project_context_discovery_details(project_root: Path) -> dict[str, Any]:
    context = refresh_project_context(project_root)
    details = context.discovery_details if isinstance(getattr(context, "discovery_details", None), dict) else {}
    return _attach_editor_log_identity(project_root, context, dict(details or {}))


def build_project_discovery_report(project_root: Path) -> dict[str, Any]:
    context = refresh_project_context(project_root)
    discovery = _attach_editor_log_identity(
        project_root,
        context,
        context.discovery_details if isinstance(getattr(context, "discovery_details", None), dict) else {},
    )
    return build_project_discovery_report_data(
        project_root,
        context=context,
        discovery=discovery,
    )


def build_status_summary_from_context(
    project_root: Path,
    payload: dict[str, Any],
    *,
    include_full_payload: bool = True,
) -> dict[str, Any]:
    summary = build_status_summary(
        project_root,
        payload if isinstance(payload, dict) else {},
        read_best_effort_bridge_state=current_project_context_bridge_state,
        try_read_bridge_state=lambda path: dict(refresh_project_context(path).last_bridge_state or {}),
        pid_is_alive=pid_is_alive,
        heartbeat_age_seconds=heartbeat_age_seconds,
        derive_busy_reason=derive_busy_reason,
        summarize_state_for_error=summarize_state_for_error,
        discovery_details=current_project_context_discovery_details(project_root),
        include_full_payload=include_full_payload,
        host_editor_session_state=try_read_host_editor_session_state(project_root),
    )
    summary.update(summarize_request_attribution(project_root))
    return summary


def enrich_error_details_with_discovery(project_root: Path, details: dict[str, Any] | None = None) -> dict[str, Any]:
    return enrich_error_details_with_discovery_data(
        project_root,
        details=details,
        discovery=current_project_context_discovery_details(project_root),
        recommended_recovery_command_for_project=recommended_recovery_command_for_project,
    )


def enrich_tool_invocation_error_with_discovery(project_root: Path, exc: ToolInvocationError) -> ToolInvocationError:
    return ToolInvocationError(
        exc.code,
        exc.message,
        enrich_error_details_with_discovery(project_root, exc.details),
    )


def build_discovery_status_summary_for_error(
    project_root: Path,
    exc: ToolInvocationError | None = None,
    *,
    include_full_payload: bool = True,
) -> dict[str, Any]:
    return build_discovery_status_summary_for_error_data(
        project_root,
        exc=exc,
        discovery=current_project_context_discovery_details(project_root),
        build_status_summary_from_context=build_status_summary_from_context,
        enrich_error_details_with_discovery=enrich_error_details_with_discovery,
        include_full_payload=include_full_payload,
    )


def build_batch_editor_conflict_details(project_root: Path, live_editor_pids: list[int]) -> dict[str, Any]:
    next_action = "close_same_project_editor_or_use_interactive_lane"
    visibility = process_visibility_summary()
    return {
        "live_editor_pids": live_editor_pids,
        "live_project_editor_pids": live_editor_pids,
        "same_project_editor_closed": False,
        "process_exit_verified": False,
        "process_visibility_available": bool(visibility.get("process_visibility_available")),
        "process_visibility_error_code": str(visibility.get("process_visibility_error_code") or ""),
        "closeout_classification": "editor_still_running",
        "recommended_next_action": next_action,
        "next_distinct_action": "request_quit_wait_for_exit_then_verify_closed",
        "recommended_recovery_command": recommended_recovery_command_for_project(project_root, next_action),
        "recommended_recovery_tool": recommended_recovery_tool_for_action(next_action),
        "closeout_verification_required": True,
        "closeout_verification_note": "Verify editor process exit before rerunning the closed-project batch lane.",
    }


def execute_host_health_recovery_policy(
    project_root: Path,
    *,
    timeout_ms: int,
    startup_policy: str,
    allow_open_editor: bool,
    background_open: bool = False,
    allow_force_terminate: bool = False,
) -> dict[str, Any]:
    before_state = current_project_context_bridge_state(project_root)
    discovery = current_project_context_discovery_details(project_root)
    termination_policy = str(discovery.get("host_health_termination_policy") or "observe_only")
    health_classification = str(discovery.get("host_health_classification") or "")
    result: dict[str, Any] = {
        "host_health_classification": health_classification,
        "termination_policy": termination_policy,
        "force_termination_authorized": bool(allow_force_terminate),
        "action": "none",
    }

    if health_classification not in {"anr", "anr_suspected"}:
        return result

    if termination_policy == "observe_only":
        result["action"] = "observe_only"
        return result

    if not allow_open_editor:
        result["action"] = "termination_deferred_no_open"
        return result

    if not allow_force_terminate:
        result["action"] = "termination_deferred_force_not_authorized"
        result["recommended_next_action"] = "manual_editor_close_or_explicit_force_terminate"
        return result

    detected_pids = {
        int(value or 0)
        for value in (discovery.get("detected_editor_pids") or [])
        if int(value or 0) > 0
    }
    candidate_pid = 0
    for value in (
        int(discovery.get("bridge_pid") or 0),
        int(discovery.get("host_session_pid") or 0),
    ):
        if value > 0 and value in detected_pids:
            candidate_pid = value
            break
    if candidate_pid <= 0:
        candidate_pid = min(detected_pids) if detected_pids else 0

    if candidate_pid <= 0:
        result["action"] = "no_live_pid_for_termination"
        return result

    result["target_editor_pid"] = candidate_pid

    visibility = process_visibility_summary()
    verified_editor_pids = {
        int(editor.get("pid") or 0)
        for editor in find_running_unity_editors_for_project(project_root)
        if int(editor.get("pid") or 0) > 0
    }
    if (
        not bool(visibility.get("process_visibility_available"))
        or candidate_pid not in verified_editor_pids
    ):
        result["action"] = "termination_skipped_identity_unverified"
        result["process_visibility_available"] = bool(visibility.get("process_visibility_available"))
        result["process_visibility_error_code"] = str(visibility.get("process_visibility_error_code") or "")
        result["verified_project_editor_pids"] = sorted(verified_editor_pids)
        return result

    result["terminated"] = terminate_editor_pid(candidate_pid, min(timeout_ms, 15000))
    if not bool(result.get("terminated")):
        result["action"] = "termination_failed"
        return result

    result["action"] = "terminated_editor"
    refresh_project_context(project_root)

    if not allow_open_editor:
        return result

    unity_app = detect_unity_app_path_for_project(project_root, None)
    log_path = default_editor_log_path(project_root)
    launch = open_unity_editor(project_root, log_path, unity_app, background_open)
    state = wait_for_ready(
        project_root=project_root,
        timeout_ms=timeout_ms,
        heartbeat_max_age_seconds=DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
        startup_policy=startup_policy,
        editor_log_path=log_path,
    )
    result["launch"] = launch
    result["bridge_state"] = state
    result.update(
        build_editor_relaunch_attribution(
            before_state=before_state,
            after_state=state,
            previous_editor_pid=candidate_pid,
            current_editor_pid=int(state.get("editor_pid") or launch.get("editor_pid") or 0),
            cold_start_reason=f"host_health_{health_classification or 'recovery'}",
        )
    )
    if not bool((launch or {}).get("reused_existing_editor")):
        update_host_editor_session_pid(project_root, int(state.get("editor_pid") or 0))
    refresh_project_context(project_root)
    result["action"] = "terminated_and_reopened"
    return result


@measure_host_stage("activation")
def recover_project_bridge_for_reconciliation(
    project_root: Path,
    *,
    timeout_ms: int,
    heartbeat_max_age_seconds: int,
    startup_policy: str,
    allow_open_editor: bool,
    background_open: bool = False,
    allow_force_terminate: bool = False,
) -> dict[str, Any]:
    current_state = current_project_context_bridge_state(project_root)
    discovery = current_project_context_discovery_details(project_root)
    next_action = str(discovery.get("reconciliation_recommended_next_action") or "")

    recovery: dict[str, Any] = {
        "reconciliation_case": str(discovery.get("reconciliation_case") or ""),
        "reconciliation_status": str(discovery.get("reconciliation_status") or ""),
        "reconciliation_recommended_next_action": next_action,
        "allow_open_editor": allow_open_editor,
        "allow_force_terminate": bool(allow_force_terminate),
        "action": "none",
    }

    if bridge_state_is_ready(current_state, heartbeat_max_age_seconds):
        recovery["action"] = "already_ready"
        return recovery

    host_health_recovery = execute_host_health_recovery_policy(
        project_root,
        timeout_ms=timeout_ms,
        startup_policy=startup_policy,
        allow_open_editor=allow_open_editor,
        background_open=background_open,
        allow_force_terminate=allow_force_terminate,
    )
    recovery["host_health_recovery"] = host_health_recovery
    if str(host_health_recovery.get("action") or "") in {
        "terminated_editor",
        "terminated_and_reopened",
        "termination_failed",
        "no_live_pid_for_termination",
        "termination_deferred_no_open",
        "termination_deferred_force_not_authorized",
        "termination_skipped_identity_unverified",
    }:
        recovery["action"] = str(host_health_recovery.get("action") or "none")
        return recovery

    if next_action == "enable_bridge_and_retry":
        raise enrich_tool_invocation_error_with_discovery(
            project_root,
            ToolInvocationError(
                "bridge_disabled",
                (
                    "Unity bridge is disabled for this project. "
                    f"Enable it with {bridge_enable_recovery_command()} "
                    "and reopen Unity."
                ),
            ),
        )

    if next_action == "refresh_host_session_if_needed":
        refresh_project_context(project_root)
        recovery["action"] = "refreshed_context"
        return recovery

    if next_action not in RECOVERY_RECONCILIATION_ACTIONS:
        return recovery

    detected_editor_count = int(discovery.get("detected_editor_count") or 0)
    log_path = default_editor_log_path(project_root)
    open_started_monotonic = 0.0
    if detected_editor_count > 0:
        recovery["activation"] = activate_unity_editor(project_root)
        recovery["action"] = "activated_existing_editor"
    elif allow_open_editor:
        unity_app = detect_unity_app_path_for_project(project_root, None)
        # A mutating operation can launch Unity as a side effect of the call. Time it, because the caller pays
        # for it and previously had no way to tell it happened.
        open_started_monotonic = time.monotonic()
        recovery["editor_open_started_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        launch = open_unity_editor(project_root, log_path, unity_app, background_open)
        recovery["launch"] = launch
        recovery["action"] = "opened_editor"
    else:
        recovery["action"] = "recovery_deferred_no_open"
        return recovery

    state = wait_for_ready(
        project_root=project_root,
        timeout_ms=timeout_ms,
        heartbeat_max_age_seconds=heartbeat_max_age_seconds,
        startup_policy=startup_policy,
        editor_log_path=log_path,
    )
    recovery["bridge_state"] = state
    launch_payload = recovery.get("launch")
    if isinstance(launch_payload, dict) and not bool(launch_payload.get("reused_existing_editor")):
        recovery.update(
            build_editor_relaunch_attribution(
                before_state=current_state,
                after_state=state,
                previous_editor_pid=int(current_state.get("editor_pid") or 0),
                current_editor_pid=int(state.get("editor_pid") or launch_payload.get("editor_pid") or 0),
                cold_start_reason=str(discovery.get("reconciliation_case") or next_action or "open_editor_recovery"),
            )
        )
        update_host_editor_session_pid(project_root, int(state.get("editor_pid") or 0))
    if open_started_monotonic > 0.0:
        recovery["editor_opened_by_this_call"] = True
        recovery["editor_open_completed_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        recovery["editor_open_duration_seconds"] = round(time.monotonic() - open_started_monotonic, 3)
        recovery["editor_open_note"] = (
            "This call opened a Unity editor for the project; the operation ran against a freshly attached "
            "bridge generation, so an earlier editor_not_running reading is no longer current."
        )
    refresh_project_context(project_root)
    return recovery


# === Block B: Bridge, Tool, MCP Stdio Helpers ===

def request_editor_quit(project_root: Path, timeout_ms: int) -> dict[str, Any]:
    return invoke_bridge(project_root, "unity.editor.quit", {}, timeout_ms)

def wait_for_scenario_result(
    project_root: Path,
    run_id: str,
    scenario_name: str,
    timeout_ms: int,
    poll_interval_ms: int,
) -> dict[str, Any]:
    return wait_for_scenario_result_data(
        project_root,
        run_id,
        scenario_name,
        timeout_ms,
        poll_interval_ms,
        scenario_recovery_error_codes=SCENARIO_RECOVERY_ERROR_CODES,
        scenario_terminal_statuses=SCENARIO_TERMINAL_STATUSES,
        default_heartbeat_max_age_seconds=DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
        try_read_live_editor_state=try_read_live_editor_state,
        activate_unity_editor=activate_unity_editor,
        invoke_bridge=invoke_bridge,
        recover_project_bridge_for_reconciliation=recover_project_bridge_for_reconciliation,
        current_project_context_bridge_state=current_project_context_bridge_state,
        enrich_tool_invocation_error_with_discovery=enrich_tool_invocation_error_with_discovery,
        bridge_response_to_tool_result=bridge_response_to_tool_result,
        normalize_scenario_payload=normalize_scenario_payload,
        apply_discovery_to_scenario_payload=apply_discovery_to_scenario_payload,
        reconcile_persisted_scenario_result=reconcile_persisted_scenario_result,
        tool_invocation_error_type=ToolInvocationError,
    )


def reconcile_persisted_scenario_result(
    project_root: Path,
    run_id: str,
    scenario_name: str,
) -> dict[str, Any]:
    return reconcile_persisted_scenario_result_data(
        project_root,
        scenario_results_dir=scenario_results_dir,
        read_json=read_json,
        parse_utc_timestamp=parse_utc_timestamp,
        scenario_terminal_statuses=SCENARIO_TERMINAL_STATUSES,
        run_id=run_id,
        scenario_name=scenario_name,
    )

def is_terminal_scenario_status(status: Any) -> bool:
    return is_terminal_scenario_status_data(status, SCENARIO_TERMINAL_STATUSES)


def normalize_response_payload_from_lifecycle(response: dict[str, Any], lifecycle: dict[str, Any]) -> dict[str, Any]:
    return normalize_response_payload_from_lifecycle_data(
        response,
        lifecycle,
        normalize_scenario_payload=normalize_scenario_payload,
        scenario_terminal_statuses=SCENARIO_TERMINAL_STATUSES,
    )


def reconcile_persisted_test_result_after_lifecycle(
    project_root: Path,
    request_id: str,
    operation: str,
    payload: dict[str, Any],
    *,
    wait_timeout_seconds: float = 1.0,
) -> str:
    """Apply the host's post-idle test-state accounting to the matching durable result.

    Unity owns callback-time test totals and state, while the host owns the later idle observation.
    The editor marks its result `written` only after it has finished publishing, so waiting for that
    state avoids racing an older package's final result write. A missing or still-pending artifact is
    non-fatal: the direct response retains the explicit provenance fields either way.
    """

    if operation not in {"unity.tests.run_playmode", "unity.tests.run_editmode"} or not request_id:
        return "not_applicable"

    result_path = test_result_path(project_root, request_id)
    deadline = time.monotonic() + max(0.0, wait_timeout_seconds)
    persisted: dict[str, Any] | None = None
    while True:
        try:
            candidate = read_json(result_path)
        except (OSError, ValueError):
            candidate = None
        if isinstance(candidate, dict) and str(candidate.get("request_id") or "") == request_id:
            if str(candidate.get("response_handoff_state") or "") == "written":
                persisted = candidate
                break
        if time.monotonic() >= deadline:
            return "pending_or_unavailable"
        time.sleep(0.05)

    relabel_reconciled_playmode_reload(payload, operation)
    for field in (
        "playmode_state_after_settle",
        "playmode_state_after_test_callbacks",
        "playmode_state_after_host_settle",
        "playmode_state_after_settle_source",
        "playmode_state_accounting_consistent",
        "playmode_state_accounting_note",
        "playmode_state_after_settle_trust_class",
        "playmode_state_after_settle_note",
        "playmode_state_after_settle_recommended_next_action",
        "lifecycle_churn_observed",
        "lifecycle_churn_classification",
    ):
        if field in payload:
            persisted[field] = payload[field]
        else:
            persisted.pop(field, None)

    try:
        write_json(result_path, persisted)
    except OSError:
        return "write_failed"
    return "reconciled"


def resolve_operation_timeout_ms(
    project_root: Path,
    operation: str,
    explicit_timeout_ms: Any,
    fallback_timeout_ms: int,
) -> int:
    if isinstance(explicit_timeout_ms, int):
        return explicit_timeout_ms
    if explicit_timeout_ms is not None:
        raise JsonRpcError(-32602, "timeoutMs must be an integer.")
    return resolve_operation_default_timeout_ms(project_root, operation, fallback_timeout_ms)


def resolve_operation_lifecycle_policy(project_root: Path, operation: str) -> dict[str, Any]:
    policy = {
        "activate_unity": False,
        "wait_for_idle_before": False,
        "wait_for_idle_after": False,
        "idle_stable_cycles_after": DEFAULT_IDLE_STABLE_CYCLES,
        "retry_on_lifecycle_reset": False,
        "retry_on_transport_response_missing": False,
        "retry_on_transport_connect_failed": False,
        "post_reset_recovery_cap_ms": 0,
        "post_reset_recovery_caller_deadline": False,
        "post_reset_recovery_ignored_override_cap_ms": 0,
    }
    policy.update(OPERATION_LIFECYCLE_POLICIES.get(operation, {}))
    policy.update(resolve_operation_lifecycle_policy_overrides(project_root, operation))
    return policy


def invoke_bridge(project_root_value: str, operation: str, args: dict[str, Any], timeout_ms: int) -> dict[str, Any]:
    context = get_project_context(project_root_value)
    return run_in_project_request_lock(
        context, operation, lambda: _invoke_bridge_locked(context, operation, args, timeout_ms)
    )


NON_MAIN_OWNER_WAIT_MAX_MS = 10000
NON_MAIN_OWNER_POLL_SECONDS = 0.5


def await_main_bridge_owner(project_root: Path, discovery: dict[str, Any], timeout_ms: int) -> tuple[dict[str, Any], dict[str, Any]]:
    """Give a transient non-main state writer a bounded window to hand the state file back before refusing."""

    if not bool(discovery.get("bridge_owned_by_non_main_process")):
        return discovery, {}
    started = time.monotonic()
    budget_seconds = max(0, min(int(timeout_ms or 0), NON_MAIN_OWNER_WAIT_MAX_MS)) / 1000.0
    first_pid = int(discovery.get("bridge_pid") or 0)
    while bool(discovery.get("bridge_owned_by_non_main_process")) and time.monotonic() - started < budget_seconds:
        time.sleep(NON_MAIN_OWNER_POLL_SECONDS)
        discovery = dict(getattr(refresh_project_context(project_root), "discovery_details", {}) or {})
    return discovery, {
        "non_main_owner_observed": True,
        "non_main_owner_pid": first_pid,
        "non_main_owner_wait_ms": int(round((time.monotonic() - started) * 1000)),
        "non_main_owner_cleared": not bool(discovery.get("bridge_owned_by_non_main_process")),
    }


def refusal_will_be_retried(
    exc: ToolInvocationError, policy: dict[str, Any], attempt_index: int, max_attempts: int
) -> bool:
    if attempt_index + 1 >= max_attempts:
        return False
    details = exc.details or {}
    if exc.code == "request_lifecycle_reset":
        return bool(policy.get("retry_on_lifecycle_reset")) and bool(details.get("retryable")) and not bool(
            details.get("request_processed")
        )
    if exc.code == "transport_response_missing":
        return (
            bool(policy.get("retry_on_transport_response_missing"))
            and not bool(details.get("request_processed"))
            and bool(details.get("automatic_retry_safe", True))
        )
    if exc.code == "transport_connect_failed":
        return bool(policy.get("retry_on_transport_connect_failed"))
    return False


def journal_request_refusal(
    project_root: Path,
    operation: str,
    exc: ToolInvocationError,
    state: dict[str, Any] | None,
    request_id: str = "",
) -> None:
    """Write exactly one request_refused event; a journaling failure is attached to the refusal, never raised over it."""

    try:
        record_request_refused_event(project_root, operation, exc, state, request_id=request_id)
    except Exception as journal_error:
        exc.details = {**(exc.details or {}), "refusal_journal_error": f"{type(journal_error).__name__}: {journal_error}"}


def refusal_was_not_submitted(exc: ToolInvocationError, dispatch_started: bool) -> bool:
    details = exc.details or {}
    return (
        not dispatch_started
        or details.get("request_submitted") is False
        or str(details.get("transport_outcome") or "") == "request_not_submitted"
    )


def _invoke_bridge_locked(
    context: ProjectContext,
    operation: str,
    args: dict[str, Any],
    timeout_ms: int,
    *,
    journal_refusals: bool = True,
) -> dict[str, Any]:
    project_root = context.project_root
    discovery, owner_wait = await_main_bridge_owner(
        project_root, dict(getattr(context, "discovery_details", {}) or {}), timeout_ms
    )
    if bool(discovery.get("bridge_owned_by_non_main_process")):
        refusal = ToolInvocationError(
            "bridge_owned_by_non_main_process",
            (
                "The recorded bridge state was written by a Unity worker or another non-main process and did not "
                "return to the main editor within the wait window; the request was not submitted and is safe to retry."
            ),
            {
                "project_root": str(project_root),
                "operation": operation,
                "bridge_pid": int(discovery.get("bridge_pid") or 0),
                "bridge_process_class": str(discovery.get("bridge_process_class") or "non_main_process"),
                "bridge_state_writer_trust_class": str(discovery.get("bridge_state_writer_trust_class") or "untrusted_non_main_process"),
                "runtime_execution_allowed": False,
                "request_submitted": False,
                "request_ownership_acquired": False,
                "transport_outcome": "request_not_submitted",
                "operation_outcome": "request_not_dispatched",
                "retryable": True,
                "safe_to_retry": True,
                **owner_wait,
                "recommended_next_action": "wait_for_main_editor_bridge_then_retry",
            },
        )
        if journal_refusals:
            journal_request_refusal(project_root, operation, refusal, {})
        raise refusal

    def perform_invoke() -> dict[str, Any]:
        policy = resolve_operation_lifecycle_policy(project_root, operation)
        max_attempts = 2 if (
            bool(policy.get("retry_on_lifecycle_reset"))
            or bool(policy.get("retry_on_transport_response_missing"))
            or bool(policy.get("retry_on_transport_connect_failed"))
        ) else 1

        for attempt_index in range(max_attempts):
            pre_request_state = try_read_live_editor_state(project_root) or current_project_context_bridge_state(project_root)
            progress_enabled = bool(
                policy.get("activate_unity")
                or policy.get("wait_for_idle_before")
                or policy.get("wait_for_idle_after")
            )
            lifecycle: dict[str, Any] = {
                "operation": operation,
                "attempt_index": attempt_index,
                "max_attempts": max_attempts,
                "activation_requested": False,
                "idle_wait_before": None,
                "idle_wait_after": None,
                "transport": None,
                "bridge_identity_before_request": {
                    "bridge_generation": bridge_identity_from_state(pre_request_state)[0],
                    "bridge_session_id": bridge_identity_from_state(pre_request_state)[1],
                },
                "post_reset_recovery_mode": (
                    "capped" if int(policy.get("post_reset_recovery_cap_ms") or 0) > 0 else "caller_deadline"
                ),
            }
            ignored_override_cap_ms = int(policy.get("post_reset_recovery_ignored_override_cap_ms") or 0)
            if ignored_override_cap_ms > 0:
                lifecycle["post_reset_recovery_ignored_override_cap_ms"] = ignored_override_cap_ms
            if owner_wait:
                lifecycle["non_main_owner_wait"] = owner_wait

            dispatch_started = False
            pre_idle_state = pre_request_state
            planned_request_id = str(uuid.uuid4())
            try:
                if policy["activate_unity"]:
                    report_operation_progress_phase(
                        project_root=project_root,
                        operation=operation,
                        phase="activation",
                        request_id=planned_request_id,
                        state=pre_request_state,
                    )
                    lifecycle["activation_requested"] = True
                    lifecycle["activation"] = recover_project_bridge_for_reconciliation(
                        project_root,
                        timeout_ms=min(timeout_ms, 180000),
                        heartbeat_max_age_seconds=DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
                        startup_policy=str(
                            pre_request_state.get("startup_policy")
                            or "fail_fast_on_interactive_compile_block"
                        ),
                        allow_open_editor=True,
                    )

                pre_idle_state = try_read_live_editor_state(project_root) or current_project_context_bridge_state(project_root)
                if fail_if_compile_broken_for_operation(project_root, operation, pre_idle_state, args):
                    try:
                        refresh_response = _invoke_bridge_locked(
                            context, "unity.project.refresh", {}, timeout_ms, journal_refusals=False
                        )
                    except ToolInvocationError as refresh_exc:
                        inner = refresh_exc.details or {}
                        raise ToolInvocationError(
                            refresh_exc.code,
                            f"Stale-diagnostics recovery refresh before {operation} was refused: {refresh_exc.message}",
                            {
                                **inner,
                                "operation": operation,
                                "request_submitted": False,
                                "transport_outcome": "request_not_submitted",
                                "recovery_refresh_refusal": {
                                    "code": refresh_exc.code,
                                    "reason": refresh_exc.message,
                                    "recommended_recovery_command": str(inner.get("recommended_recovery_command") or ""),
                                },
                            },
                        ) from refresh_exc
                    try:
                        refresh_payload = json.loads(str(refresh_response.get("payload_json") or "{}"))
                    except ValueError:
                        refresh_payload = {}
                    if not isinstance(refresh_payload, dict):
                        refresh_payload = {}
                    verdict = refresh_payload.get("post_settle_compile")
                    trust = refresh_payload.get("post_settle_compile_trust_class")
                    lifecycle["stale_diagnostics_refresh"] = {
                        "post_settle_compile": verdict,
                        "post_settle_compile_trust_class": trust,
                        "post_settle_error_count": refresh_payload.get("post_settle_error_count"),
                        "post_settle_diagnostics": refresh_payload.get("post_settle_diagnostics") or [],
                    }
                    if refresh_response.get("status") != "ok" or trust != "confirmed" or verdict != "passed":
                        next_action = "run_compile_gate_and_fix_errors" if verdict == "failed" and trust == "confirmed" else "refresh_stale_compiler_diagnostics"
                        raise ToolInvocationError(
                            "compile_broken" if verdict == "failed" and trust == "confirmed" else "compile_verdict_unavailable",
                            "Project refresh did not establish a clean post-settle compile verdict; request was not submitted.",
                            {"operation": operation, **lifecycle["stale_diagnostics_refresh"],
                             "recommended_next_action": next_action,
                             "recommended_recovery_command": recommended_recovery_command_for_project(project_root, next_action)},
                        )

                if policy["wait_for_idle_before"]:
                    report_operation_progress_phase(
                        project_root=project_root,
                        operation=operation,
                        phase="wait_for_idle_before",
                        request_id=planned_request_id,
                        state=pre_idle_state,
                    )
                    lifecycle["idle_wait_before"] = timed_host_call(
                        "idle_before", wait_for_editor_idle,
                        project_root,
                        timeout_ms,
                        DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
                        f"before {operation}",
                        stable_cycles=1,
                    )

                dispatch_state = try_read_live_editor_state(project_root) or current_project_context_bridge_state(project_root)
                if progress_enabled:
                    report_operation_progress_phase(
                        project_root=project_root,
                        operation=operation,
                        phase="dispatching",
                        request_id=planned_request_id,
                        state=dispatch_state,
                    )
                    report_operation_progress_phase(
                        project_root=project_root,
                        operation=operation,
                        phase="waiting_for_response",
                        request_id=planned_request_id,
                        state=dispatch_state,
                    )
                dispatch_started = True
                response, request_id, request_started_at, transport_metadata = timed_host_call(
                    "dispatch_unity_wait", invoke_bridge_transport,
                    project_root,
                    operation,
                    args,
                    timeout_ms,
                    post_reset_recovery_cap_ms=int(policy.get("post_reset_recovery_cap_ms") or 0),
                    request_id=planned_request_id,
                )
                lifecycle["transport"] = transport_metadata
                post_reset_recovery = response.pop(POST_RESET_RECOVERY_RESPONSE_KEY, None)
                if isinstance(post_reset_recovery, dict):
                    lifecycle.update(post_reset_recovery)

                if operation == "unity.playmode.set":
                    expected_playmode_state = expected_playmode_state_for_action(str(args.get("action") or ""))
                    if expected_playmode_state:
                        report_operation_progress_phase(
                            project_root=project_root,
                            operation=operation,
                            phase="wait_for_idle_after",
                            request_id=request_id,
                            state=try_read_live_editor_state(project_root) or current_project_context_bridge_state(project_root),
                            detail=f"playmode_target:{expected_playmode_state}",
                        )
                        lifecycle["playmode_wait_after"] = timed_host_call(
                            "idle_after", wait_for_playmode_state,
                            project_root,
                            timeout_ms,
                            DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
                            expected_playmode_state,
                            f"after {operation}",
                            after_request_id=request_id,
                            not_before_unix=request_started_at,
                            stable_cycles=int(policy["idle_stable_cycles_after"]),
                        )
                    elif policy["wait_for_idle_after"]:
                        report_operation_progress_phase(
                            project_root=project_root,
                            operation=operation,
                            phase="wait_for_idle_after",
                            request_id=request_id,
                            state=try_read_live_editor_state(project_root) or current_project_context_bridge_state(project_root),
                        )
                        lifecycle["idle_wait_after"] = timed_host_call(
                            "idle_after", wait_for_editor_idle,
                            project_root,
                            timeout_ms,
                            DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
                            f"after {operation}",
                            after_request_id=request_id,
                            not_before_unix=request_started_at,
                            stable_cycles=int(policy["idle_stable_cycles_after"]),
                        )
                elif policy["wait_for_idle_after"]:
                    report_operation_progress_phase(
                        project_root=project_root,
                        operation=operation,
                        phase="wait_for_idle_after",
                        request_id=request_id,
                        state=try_read_live_editor_state(project_root) or current_project_context_bridge_state(project_root),
                    )
                    lifecycle["idle_wait_after"] = timed_host_call(
                        "idle_after", wait_for_editor_idle,
                        project_root,
                        timeout_ms,
                        DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
                        f"after {operation}",
                        after_request_id=request_id,
                        not_before_unix=request_started_at,
                        stable_cycles=int(policy["idle_stable_cycles_after"]),
                    )

                settled_state = (
                    lifecycle.get("playmode_wait_after")
                    if isinstance(lifecycle.get("playmode_wait_after"), dict)
                    else lifecycle.get("idle_wait_after")
                )
                if isinstance(settled_state, dict):
                    transition = maybe_record_settle_lifecycle_transition(
                        project_root,
                        operation,
                        request_id,
                        pre_request_state,
                        settled_state,
                    )
                    if transition:
                        lifecycle["bridge_identity_transition"] = transition

                if response.get("status") == "ok":
                    response = normalize_response_payload_from_lifecycle(dict(response), lifecycle)
                    payload_json = response.get("payload_json")
                    if isinstance(payload_json, str) and payload_json:
                        try:
                            parsed_payload = json.loads(payload_json)
                        except json.JSONDecodeError:
                            parsed_payload = None
                        if isinstance(parsed_payload, dict):
                            reconciliation = reconcile_persisted_test_result_after_lifecycle(
                                project_root,
                                request_id,
                                operation,
                                parsed_payload,
                            )
                            if reconciliation != "not_applicable":
                                parsed_payload["persisted_test_result_reconciliation"] = reconciliation
                            journal_events = read_request_journal_events(project_root, request_id)
                            response["payload_json"] = json.dumps(
                                attach_operation_evidence_to_payload(
                                    parsed_payload,
                                    project_root=project_root,
                                    operation=operation,
                                    request_id=request_id,
                                    request_submitted_at_utc=next(
                                        (
                                            str(event.get("event_at_utc") or "")
                                            for event in reversed(journal_events)
                                            if str(event.get("event_type") or "") == "request_submitted"
                                        ),
                                        "",
                                    ),
                                    request_started_at_utc=next(
                                        (
                                            str(event.get("started_at_utc") or event.get("event_at_utc") or "")
                                            for event in journal_events
                                            if str(event.get("event_type") or "") == "request_started"
                                        ),
                                        "",
                                    ),
                                    request_completed_at_utc=next(
                                        (
                                            str(event.get("completed_at_utc") or event.get("event_at_utc") or "")
                                            for event in reversed(journal_events)
                                            if str(event.get("event_type") or "") == "request_completed"
                                        ),
                                        "",
                                    ),
                                    response_completed_at_utc=str(response.get("completed_at_utc") or ""),
                                    editor_log_path=default_editor_log_path(project_root),
                                    journal_event_paths=[str(event.get("_path") or "") for event in journal_events],
                                    lifecycle=lifecycle,
                                    host_started_unix=request_started_at,
                                    host_completed_unix=time.time(),
                                ),
                                ensure_ascii=True,
                                separators=(",", ":"),
                            )
                    response["_xuunity_lifecycle"] = lifecycle

                refresh_project_context(project_root)
                return response
            except ToolInvocationError as exc:
                if (
                    journal_refusals
                    and refusal_was_not_submitted(exc, dispatch_started)
                    and not refusal_will_be_retried(exc, policy, attempt_index, max_attempts)
                ):
                    journal_request_refusal(project_root, operation, exc, pre_idle_state, planned_request_id)
                if (
                    exc.code == "request_lifecycle_reset"
                    and bool(policy.get("retry_on_lifecycle_reset"))
                    and attempt_index + 1 < max_attempts
                    and bool((exc.details or {}).get("retryable"))
                    and not bool((exc.details or {}).get("request_processed"))
                ):
                    lifecycle["lifecycle_reset_retry"] = exc.details
                    lifecycle["lifecycle_reset_recovery"] = recover_project_bridge_for_reconciliation(
                        project_root,
                        timeout_ms=min(timeout_ms, 10000),
                        heartbeat_max_age_seconds=DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
                        startup_policy=str(
                            (current_project_context_bridge_state(project_root) or pre_request_state or {}).get("startup_policy")
                            or "fail_fast_on_interactive_compile_block"
                        ),
                        allow_open_editor=False,
                    )
                    continue
                if (
                    exc.code == "transport_response_missing"
                    and bool(policy.get("retry_on_transport_response_missing"))
                    and attempt_index + 1 < max_attempts
                    and not bool((exc.details or {}).get("request_processed"))
                    and bool((exc.details or {}).get("automatic_retry_safe", True))
                ):
                    lifecycle["transport_response_missing_retry"] = exc.details
                    lifecycle["transport_response_missing_recovery"] = recover_project_bridge_for_reconciliation(
                        project_root,
                        timeout_ms=min(timeout_ms, 10000),
                        heartbeat_max_age_seconds=DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
                        startup_policy=str(
                            (current_project_context_bridge_state(project_root) or pre_request_state or {}).get("startup_policy")
                            or "fail_fast_on_interactive_compile_block"
                        ),
                        allow_open_editor=False,
                    )
                    continue
                if (
                    exc.code == "transport_connect_failed"
                    and bool(policy.get("retry_on_transport_connect_failed"))
                    and attempt_index + 1 < max_attempts
                ):
                    lifecycle["transport_connect_failed_retry"] = exc.details
                    retry_state = current_project_context_bridge_state(project_root) or pre_request_state or {}
                    lifecycle["transport_connect_failed_recovery"] = recover_project_bridge_for_reconciliation(
                        project_root,
                        timeout_ms=min(timeout_ms, 10000),
                        heartbeat_max_age_seconds=DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
                        startup_policy=str(
                            retry_state.get("startup_policy")
                            or "fail_fast_on_interactive_compile_block"
                        ),
                        allow_open_editor=False,
                    )
                    continue
                raise enrich_tool_invocation_error_with_discovery(project_root, exc)

        raise ToolInvocationError("unreachable", f"Unexpected lifecycle retry state for {operation}.")

    return perform_invoke()

def bridge_response_to_tool_result(response: dict[str, Any], *, include_full_payload: bool = True) -> dict[str, Any]:
    return bridge_response_to_tool_result_data(
        response,
        normalize_scenario_payload=normalize_scenario_payload,
        scenario_terminal_statuses=SCENARIO_TERMINAL_STATUSES,
        include_full_payload=include_full_payload,
    )


def scenario_failure_tool_result(result_payload: dict[str, Any]) -> dict[str, Any]:
    return scenario_failure_tool_result_data(result_payload)


def call_unity_compile_build_config_matrix_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    return call_unity_compile_build_config_matrix_tool_base(
        arguments,
        tool_invocation_error_type=ToolInvocationError,
        ensure_project_root=ensure_project_root,
        resolve_operation_timeout_ms=resolve_operation_timeout_ms,
        build_compile_matrix_args_from_build_config=build_compile_matrix_args_from_build_config,
        invoke_bridge=invoke_bridge,
        build_tool_error_payload=build_tool_error_payload,
        bridge_response_to_tool_result=bridge_response_to_tool_result,
    )


def call_unity_scenario_run_and_wait_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        arguments = normalize_scenario_tool_arguments(arguments)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return call_unity_scenario_run_and_wait_tool_base(
        arguments,
        tool_invocation_error_type=ToolInvocationError,
        ensure_project_root=ensure_project_root,
        resolve_operation_timeout_ms=resolve_operation_timeout_ms,
        invoke_bridge=invoke_bridge,
        bridge_response_to_tool_result=bridge_response_to_tool_result,
        wait_for_scenario_result=wait_for_scenario_result,
        build_scenario_decision_verdict=build_scenario_decision_verdict,
        scenario_terminal_statuses=SCENARIO_TERMINAL_STATUSES,
        build_tool_error_payload=build_tool_error_payload,
        scenario_failure_tool_result=scenario_failure_tool_result,
    )


def normalize_scenario_tool_arguments(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    scenario = arguments.get("scenario")
    scenario_file = arguments.get("scenarioFile")
    has_scenario_file = isinstance(scenario_file, str) and bool(scenario_file.strip())
    if scenario is not None and has_scenario_file:
        raise ToolInvocationError(
            "scenario_input_ambiguous",
            "Supply exactly one of scenario or scenarioFile.",
        )
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        return arguments

    project_root = ensure_project_root(project_root_value)
    if has_scenario_file:
        scenario_path = Path(str(scenario_file).strip()).expanduser()
        if not scenario_path.is_absolute():
            scenario_path = project_root / scenario_path
        scenario_path = scenario_path.resolve()
        try:
            scenario_path.relative_to(project_root.resolve())
        except ValueError as exc:
            raise ToolInvocationError(
                "scenario_file_outside_project",
                "scenarioFile must stay under projectRoot.",
                {"scenario_file": str(scenario_path), "project_root": str(project_root)},
            ) from exc
        if not scenario_path.is_file():
            raise ToolInvocationError(
                "scenario_file_not_found",
                "scenarioFile does not exist or is not a file.",
                {"scenario_file": str(scenario_path)},
            )
        if scenario_path.stat().st_size > 1024 * 1024:
            raise ToolInvocationError(
                "scenario_file_too_large",
                "scenarioFile must be 1 MiB or smaller.",
                {"scenario_file": str(scenario_path)},
            )
        try:
            scenario = read_json(scenario_path)
        except (OSError, ValueError) as exc:
            raise ToolInvocationError(
                "scenario_file_invalid",
                f"Failed to read scenarioFile: {exc}",
                {"scenario_file": str(scenario_path)},
            ) from exc
        if not isinstance(scenario, dict):
            raise ToolInvocationError(
                "scenario_file_invalid",
                "scenarioFile must contain one JSON object.",
                {"scenario_file": str(scenario_path)},
            )

    if not isinstance(scenario, dict):
        return arguments

    normalized = dict(arguments)
    normalized["projectRoot"] = str(project_root)
    normalized["scenario"] = normalize_project_action_scenario(
        project_root=project_root,
        scenario=scenario,
    )
    return normalized


def call_unity_scenario_capabilities_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")
    try:
        project_root = ensure_project_root(project_root_value)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(
        {
            "schema_version": "xuunity.scenario-capabilities.v1",
            "project_root": str(project_root),
            "step_kinds": list(SCENARIO_STEP_KINDS),
            "step_statuses": list(SCENARIO_STEP_STATUSES),
            "scenario_schema": SCENARIO_DEFINITION_SCHEMA,
            "validate_input_modes": ["scenario", "scenarioFile"],
            "scenario_file_scope": "project_root",
        }
    )


def call_unity_scenario_validate_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        arguments = normalize_scenario_tool_arguments(arguments)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")
    scenario = arguments.get("scenario")
    if not isinstance(scenario, dict):
        raise JsonRpcError(-32602, "scenario must be an object.")

    timeout_ms = arguments.get("timeoutMs", 5000)
    if not isinstance(timeout_ms, int):
        raise JsonRpcError(-32602, "timeoutMs must be an integer.")

    try:
        project_root = ensure_project_root(project_root_value)
        response = invoke_bridge(str(project_root), "unity.scenario.validate", {"scenario": scenario}, timeout_ms)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return bridge_response_to_tool_result(response)


def _optional_string_list_argument(arguments: dict[str, Any], key: str) -> list[str]:
    value = arguments.get(key)
    if value is None:
        return []
    if not isinstance(value, list):
        raise JsonRpcError(-32602, f"{key} must be an array of strings when provided.")
    normalized: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise JsonRpcError(-32602, f"{key} must be an array of strings when provided.")
        text = item.strip()
        if text:
            normalized.append(text)
    return normalized


def call_unity_loading_timing_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    timeout_ms = arguments.get("timeoutMs", 5000)
    if not isinstance(timeout_ms, int):
        raise JsonRpcError(-32602, "timeoutMs must be an integer.")

    limit = arguments.get("limit", 20)
    if not isinstance(limit, int):
        raise JsonRpcError(-32602, "limit must be an integer.")

    timing_only = arguments.get("timingOnly", True)
    if not isinstance(timing_only, bool):
        raise JsonRpcError(-32602, "timingOnly must be a boolean.")

    include_stack_traces = arguments.get("includeStackTraces", False)
    if not isinstance(include_stack_traces, bool):
        raise JsonRpcError(-32602, "includeStackTraces must be a boolean.")

    markers = _optional_string_list_argument(arguments, "markers")
    include_types = _optional_string_list_argument(arguments, "includeTypes")

    try:
        project_root = ensure_project_root(project_root_value)
        summary = request_loading_timing_summary(
            project_root=project_root,
            markers=markers,
            timing_only=timing_only,
            include_stack_traces=include_stack_traces,
            include_types=include_types,
            limit=limit,
            timeout_ms=timeout_ms,
            invoke_bridge=invoke_bridge,
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(summary, is_error=not bool(summary.get("succeeded")))


def editor_log_anchor_journal(project_root: Path, since: str, since_request_id: str) -> list[dict[str, Any]]:
    """Journal events for the anchored request, or an empty list when they cannot be read."""

    if since != "request_id" or not since_request_id:
        return []
    try:
        return read_request_journal_events(project_root, since_request_id)
    except (ToolInvocationError, RuntimeError, OSError):
        return []


def editor_log_anchor_state(project_root: Path, since: str = "") -> tuple[dict[str, Any], dict[str, Any], bool]:
    """State an Editor.log read resolves against, plus whether that state belongs to a live editor.

    Read unconditionally, not only for `since`: the same state names the log the editor is actually writing, and
    without it an unanchored read falls back to the host default and can search a file no live editor touches.

    Reading an Editor.log must not require a resolvable Unity project context: the log is path-backed and the
    tool is often the thing an operator reaches for when the project itself is in a bad state. An unresolvable
    context degrades to an unanchored search, which the payload reports as `since_anchor_degraded`.

    Liveness is part of the contract, not a detail. `read_best_effort_bridge_state` already refuses a state whose
    editor pid is dead; the project-context fallback deliberately keeps serving that stale state for discovery
    and diagnosis, so the anchor path has to carry the distinction itself rather than inherit it.
    """

    root = project_root if isinstance(project_root, Path) else Path(project_root)
    try:
        raw_state = try_read_bridge_state(root) or {}
        live_state = read_best_effort_bridge_state(root)
    except (ToolInvocationError, RuntimeError, OSError):
        raw_state, live_state = {}, None
    try:
        host_session_state = current_project_context_host_session_state(root)
    except (ToolInvocationError, RuntimeError, OSError):
        host_session_state = {}

    return (
        live_state if live_state is not None else raw_state,
        host_session_state,
        live_state is not None or not raw_state,
    )


def _editor_log_since_argument(arguments: dict[str, Any]) -> str:
    since = arguments.get("since", "")
    if since is None:
        return ""
    if not isinstance(since, str):
        raise JsonRpcError(-32602, "since must be a string when provided.")
    since = since.strip()
    if since and since not in SINCE_ANCHORS:
        raise JsonRpcError(-32602, f"since must be one of {', '.join(SINCE_ANCHORS)}.")
    return since


def _max_item_bytes_argument(arguments: dict[str, Any]) -> Any:
    value = arguments.get("maxItemBytes")
    if value is not None and (not isinstance(value, int) or isinstance(value, bool)):
        raise JsonRpcError(-32602, "maxItemBytes must be an integer when provided.")
    return value


def call_unity_console_grep_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    pattern = arguments.get("pattern")
    if not isinstance(pattern, str) or not pattern.strip():
        raise JsonRpcError(-32602, "pattern is required.")

    source = arguments.get("source", "editor_log")
    if source not in {"console", "editor_log"}:
        raise JsonRpcError(-32602, "source must be console or editor_log.")

    timeout_ms = arguments.get("timeoutMs", 5000)
    if not isinstance(timeout_ms, int):
        raise JsonRpcError(-32602, "timeoutMs must be an integer.")

    limit = arguments.get("limit", 20)
    if not isinstance(limit, int):
        raise JsonRpcError(-32602, "limit must be an integer.")
    max_search_chars = arguments.get("maxSearchChars")
    if max_search_chars is not None:
        if not isinstance(max_search_chars, int) or isinstance(max_search_chars, bool):
            raise JsonRpcError(-32602, "maxSearchChars must be an integer.")
        if max_search_chars < EDITOR_LOG_GREP_MIN_CHARS or max_search_chars > EDITOR_LOG_GREP_ABS_MAX_CHARS:
            raise JsonRpcError(
                -32602,
                f"maxSearchChars must be between {EDITOR_LOG_GREP_MIN_CHARS} and {EDITOR_LOG_GREP_ABS_MAX_CHARS}.",
            )

    regex = arguments.get("regex", False)
    ignore_case = arguments.get("ignoreCase", True)
    include_stack_traces = arguments.get("includeStackTraces", False)
    include_build_pipeline_noise = arguments.get("includeBuildPipelineNoise", False)
    if not isinstance(regex, bool):
        raise JsonRpcError(-32602, "regex must be a boolean.")
    if not isinstance(ignore_case, bool):
        raise JsonRpcError(-32602, "ignoreCase must be a boolean.")
    if not isinstance(include_stack_traces, bool):
        raise JsonRpcError(-32602, "includeStackTraces must be a boolean.")
    if not isinstance(include_build_pipeline_noise, bool):
        raise JsonRpcError(-32602, "includeBuildPipelineNoise must be a boolean.")

    exclude_pattern = arguments.get("excludePattern", "")
    if not isinstance(exclude_pattern, str):
        raise JsonRpcError(-32602, "excludePattern must be a string when provided.")
    before_lines = arguments.get("beforeLines", 0)
    after_lines = arguments.get("afterLines", 0)
    max_payload_bytes = arguments.get("maxPayloadBytes")
    if max_payload_bytes is not None and (not isinstance(max_payload_bytes, int) or isinstance(max_payload_bytes, bool)):
        raise JsonRpcError(-32602, "maxPayloadBytes must be an integer when provided.")
    if source == "console" and (before_lines or after_lines):
        raise JsonRpcError(-32602, "beforeLines/afterLines require source=editor_log; console entries have no adjacent lines.")
    messages_only = arguments.get("messagesOnly", False)
    if not isinstance(messages_only, bool):
        raise JsonRpcError(-32602, "messagesOnly must be a boolean.")
    max_item_bytes = _max_item_bytes_argument(arguments)

    include_types = _optional_string_list_argument(arguments, "includeTypes")
    since = _editor_log_since_argument(arguments)
    since_request_id = str(arguments.get("sinceRequestId") or "").strip()
    if source == "console" and since and since != "playmode_start":
        raise JsonRpcError(
            -32602,
            f"since={since} requires source=editor_log; the in-memory console buffer only supports "
            "since=playmode_start.",
        )
    project_root = ensure_project_root(project_root_value)

    if source == "editor_log":
        editor_log_path = arguments.get("editorLogPath")
        if editor_log_path is not None and not isinstance(editor_log_path, str):
            raise JsonRpcError(-32602, "editorLogPath must be a string when provided.")
        anchor_bridge_state, anchor_host_session_state, anchor_state_is_live = editor_log_anchor_state(
            project_root, since
        )
        log_path = resolve_editor_log_path(project_root, editor_log_path, bridge_state=anchor_bridge_state)
        anchor_journal_events = editor_log_anchor_journal(project_root, since, since_request_id)
        try:
            payload = grep_editor_log_payload(
                project_root,
                log_path,
                pattern=pattern,
                exclude_pattern=exclude_pattern,
                regex=regex,
                ignore_case=ignore_case,
                include_stack_traces=include_stack_traces,
                include_build_pipeline_noise=include_build_pipeline_noise,
                limit=max(1, limit),
                max_chars=max_search_chars,
                since=since,
                bridge_state=anchor_bridge_state,
                host_session_state=anchor_host_session_state,
                journal_events=anchor_journal_events,
                since_request_id=since_request_id,
                bridge_state_is_live=anchor_state_is_live,
                explicit_path_requested=bool(editor_log_path),
                before_lines=before_lines,
                after_lines=after_lines,
                max_payload_bytes=max_payload_bytes,
                messages_only=messages_only,
                max_item_bytes=max_item_bytes,
            )
        except ValueError as exc:
            raise JsonRpcError(-32602, str(exc)) from exc
        return mcp_json_result(payload)

    console_args: dict[str, Any] = {
        "pattern": pattern,
        "excludePattern": exclude_pattern,
        "regex": regex,
        "ignoreCase": ignore_case,
        "includeStackTraces": include_stack_traces,
        "includeBuildPipelineNoise": include_build_pipeline_noise,
        "limit": max(1, limit),
        "includeTypes": include_types or None,
    }
    if since:
        console_args["since"] = since
    try:
        response = invoke_bridge(str(project_root), "unity.console.grep", console_args, timeout_ms)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    if response.get("status") == "ok":
        try:
            payload = json.loads(str(response.get("payload_json") or "{}"))
        except json.JSONDecodeError:
            payload = {}
        if isinstance(payload, dict):
            payload = annotate_console_grep_false_empty(payload, include_types or [])
            payload = finalize_console_items(payload, max_item_bytes, max_payload_bytes)
            if messages_only:
                payload = project_console_messages_only(payload)
            response = dict(response)
            response["payload_json"] = json.dumps(payload, ensure_ascii=True)
    return bridge_response_to_tool_result(response)


def call_unity_console_tail_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    source = arguments.get("source", "editor_log")
    if source not in {"console", "editor_log"}:
        raise JsonRpcError(-32602, "source must be console or editor_log.")

    timeout_ms = arguments.get("timeoutMs", 5000)
    if not isinstance(timeout_ms, int):
        raise JsonRpcError(-32602, "timeoutMs must be an integer.")

    limit = arguments.get("limit", 50)
    if not isinstance(limit, int):
        raise JsonRpcError(-32602, "limit must be an integer.")

    max_payload_bytes = arguments.get("maxPayloadBytes")
    if max_payload_bytes is not None and not isinstance(max_payload_bytes, int):
        raise JsonRpcError(-32602, "maxPayloadBytes must be an integer when provided.")

    include_types = _optional_string_list_argument(arguments, "includeTypes")
    include_stack_traces = arguments.get("includeStackTraces", False)
    if not isinstance(include_stack_traces, bool):
        raise JsonRpcError(-32602, "includeStackTraces must be a boolean.")
    max_item_bytes = _max_item_bytes_argument(arguments)
    since = _editor_log_since_argument(arguments)
    since_request_id = str(arguments.get("sinceRequestId") or "").strip()
    project_root = ensure_project_root(project_root_value)

    if source == "editor_log":
        editor_log_path = arguments.get("editorLogPath")
        if editor_log_path is not None and not isinstance(editor_log_path, str):
            raise JsonRpcError(-32602, "editorLogPath must be a string when provided.")
        anchor_bridge_state, anchor_host_session_state, anchor_state_is_live = editor_log_anchor_state(
            project_root, since
        )
        log_path = resolve_editor_log_path(project_root, editor_log_path, bridge_state=anchor_bridge_state)
        anchor_journal_events = editor_log_anchor_journal(project_root, since, since_request_id)
        return mcp_json_result(
            tail_editor_log_payload(
                project_root,
                log_path,
                limit=max(1, limit),
                since=since,
                bridge_state=anchor_bridge_state,
                host_session_state=anchor_host_session_state,
                journal_events=anchor_journal_events,
                since_request_id=since_request_id,
                bridge_state_is_live=anchor_state_is_live,
                max_payload_bytes=max_payload_bytes,
                explicit_path_requested=bool(editor_log_path),
                max_item_bytes=max_item_bytes,
            )
        )

    bridge_args = {
        "limit": max(1, limit),
        "includeTypes": include_types or None,
        "includeStackTraces": include_stack_traces,
        "source": "console",
    }
    if max_payload_bytes is not None:
        bridge_args["maxPayloadBytes"] = max_payload_bytes
    try:
        response = invoke_bridge(
            str(project_root),
            "unity.console.tail",
            bridge_args,
            timeout_ms,
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    if response.get("status") == "ok":
        try:
            payload = json.loads(str(response.get("payload_json") or "{}"))
        except json.JSONDecodeError:
            payload = {}
        if isinstance(payload, dict):
            payload = annotate_console_tail_payload(payload)
            payload = finalize_console_items(payload, max_item_bytes, max_payload_bytes)
            payload = apply_console_tail_byte_budget(payload, max_payload_bytes)
            response = dict(response)
            response["payload_json"] = json.dumps(payload, ensure_ascii=True)
    return bridge_response_to_tool_result(response)


def call_unity_scenario_run_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        arguments = normalize_scenario_tool_arguments(arguments)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")
    scenario = arguments.get("scenario")
    if not isinstance(scenario, dict):
        raise JsonRpcError(-32602, "scenario must be an object.")

    try:
        project_root = ensure_project_root(project_root_value)
        timeout_ms = resolve_operation_timeout_ms(
            project_root,
            "unity.scenario.run",
            arguments.get("timeoutMs"),
            5000,
        )
        response = invoke_bridge(str(project_root), "unity.scenario.run", {"scenario": scenario}, timeout_ms)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return bridge_response_to_tool_result(response)


def call_unity_status_summary_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    timeout_ms = arguments.get("timeoutMs", 5000)
    if not isinstance(timeout_ms, int):
        raise JsonRpcError(-32602, "timeoutMs must be an integer.")
    include_full_payload = arguments.get("includeFullPayload", False)
    if not isinstance(include_full_payload, bool):
        raise JsonRpcError(-32602, "includeFullPayload must be a boolean when provided.")

    project_root = ensure_project_root(project_root_value)
    try:
        response = invoke_bridge(str(project_root), "unity.status", {}, timeout_ms)
    except ToolInvocationError as exc:
        if exc.code in DISCOVERY_STATUS_FALLBACK_ERROR_CODES:
            summary = build_discovery_status_summary_for_error(
                project_root,
                exc,
                include_full_payload=include_full_payload,
            )
            summary["mcp_server_info"] = dict(SERVER_INFO)
            return {
                "content": [{"type": "text", "text": json.dumps(summary, ensure_ascii=True)}],
                "structuredContent": summary,
                "isError": False,
            }
        return {
            "content": [{"type": "text", "text": json.dumps(build_tool_error_payload(exc), ensure_ascii=True)}],
            "structuredContent": build_tool_error_payload(exc),
            "isError": True,
        }

    tool_result = bridge_response_to_tool_result(response)
    if tool_result.get("isError"):
        return tool_result

    payload = tool_result.get("structuredContent") or {}
    summary = build_status_summary_from_context(
        project_root,
        payload if isinstance(payload, dict) else {},
        include_full_payload=include_full_payload,
    )
    summary["mcp_server_info"] = dict(SERVER_INFO)
    return {
        "content": [{"type": "text", "text": json.dumps(summary, ensure_ascii=True)}],
        "structuredContent": summary,
        "isError": False,
    }


def call_unity_request_final_status_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    return call_unity_request_final_status_tool_base(
        arguments,
        ensure_project_root=ensure_project_root,
        build_request_final_status_summary=build_request_final_status_from_context,
    )


def call_unity_capabilities_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    result = call_tool_base(
        "unity_capabilities",
        arguments,
        tools={"unity_capabilities": TOOLS["unity_capabilities"]},
        special_tool_handlers={},
        tool_invocation_error_type=ToolInvocationError,
        ensure_project_root=ensure_project_root,
        resolve_operation_timeout_ms=resolve_operation_timeout_ms,
        invoke_bridge=invoke_bridge,
        build_tool_error_payload=build_tool_error_payload,
        bridge_response_to_tool_result=bridge_response_to_tool_result,
    )
    structured = result.get("structuredContent")
    if result.get("isError") or not isinstance(structured, dict):
        return result
    project_root = ensure_project_root(str(arguments.get("projectRoot") or ""))
    view = capability_report_generation_view(
        structured.get("report") if isinstance(structured.get("report"), dict) else None,
        try_read_live_editor_state(project_root) or try_read_bridge_state(project_root) or {},
    )
    if view:
        structured.update(view)
        result["content"] = [{"type": "text", "text": json.dumps(structured, ensure_ascii=True)}]
    return result


SCENARIO_RESULT_PERSISTED_FALLBACK_ERROR_CODES = DISCOVERY_STATUS_FALLBACK_ERROR_CODES.union(
    SCENARIO_RECOVERY_ERROR_CODES, {"editor_idle_timeout"}
)


def call_unity_scenario_result_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    """Read a scenario result; when the editor cannot answer (a synchronous build, a reload), serve the persisted result."""

    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")
    project_root = ensure_project_root(project_root_value)
    timeout_ms = resolve_operation_timeout_ms(project_root, "unity.scenario.result", arguments.get("timeoutMs"), 5000)
    bridge_args: dict[str, Any] = {}
    for key in ("runId", "scenarioName"):
        value = arguments.get(key)
        if value is not None and not isinstance(value, str):
            raise JsonRpcError(-32602, f"{key} must be a string when provided.")
        if isinstance(value, str) and value.strip():
            bridge_args[key] = value.strip()

    try:
        response = invoke_bridge(str(project_root), "unity.scenario.result", bridge_args, timeout_ms)
    except ToolInvocationError as exc:
        if exc.code in SCENARIO_RESULT_PERSISTED_FALLBACK_ERROR_CODES:
            reconciliation = reconcile_persisted_scenario_result(
                project_root, bridge_args.get("runId", ""), bridge_args.get("scenarioName", "")
            )
            if bool(reconciliation.get("lookup_found")):
                state = try_read_bridge_state(project_root) or {}
                busy_reason = derive_busy_reason(state) if state else ""
                payload = normalize_scenario_payload(dict(reconciliation.get("payload") or {}), SCENARIO_TERMINAL_STATUSES)
                terminal = bool(reconciliation.get("terminal_result_found"))
                payload.update(
                    {
                        "scenario_result_source": "persisted_result_file",
                        "scenario_result_lookup_strategy": str(reconciliation.get("lookup_strategy") or ""),
                        "transport_miss_code": exc.code,
                        "transport_miss_message": truncate_text(exc.message, 240),
                        "editor_busy_reason": busy_reason,
                        "editor_busy_in_build": busy_reason == "build_player",
                        "persisted_result_terminal": terminal,
                    }
                )
                if not terminal:
                    payload["recommended_next_action"] = (
                        "wait_for_build_player_to_finish" if busy_reason == "build_player" else "poll_scenario_result_again"
                    )
                return mcp_json_result(payload, is_error=False)
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)

    return bridge_response_to_tool_result(response, include_full_payload=False)


def call_unity_scenario_result_summary_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    timeout_ms = arguments.get("timeoutMs", 5000)
    if not isinstance(timeout_ms, int):
        raise JsonRpcError(-32602, "timeoutMs must be an integer.")

    project_root = ensure_project_root(project_root_value)
    bridge_args: dict[str, Any] = {}
    run_id = arguments.get("runId")
    if isinstance(run_id, str) and run_id.strip():
        bridge_args["runId"] = run_id.strip()
    scenario_name = arguments.get("scenarioName")
    if isinstance(scenario_name, str) and scenario_name.strip():
        bridge_args["scenarioName"] = scenario_name.strip()

    try:
        response = invoke_bridge(str(project_root), "unity.scenario.result", bridge_args, timeout_ms)
    except ToolInvocationError as exc:
        if exc.code in DISCOVERY_STATUS_FALLBACK_ERROR_CODES.union(SCENARIO_RECOVERY_ERROR_CODES):
            summary = build_discovery_scenario_result_summary_for_error(
                project_root,
                bridge_args.get("runId", ""),
                bridge_args.get("scenarioName", ""),
                exc,
            )
            return {
                "content": [{"type": "text", "text": json.dumps(summary, ensure_ascii=True)}],
                "structuredContent": summary,
                "isError": False,
            }
        return {
            "content": [{"type": "text", "text": json.dumps(build_tool_error_payload(exc), ensure_ascii=True)}],
            "structuredContent": build_tool_error_payload(exc),
            "isError": True,
        }

    tool_result = bridge_response_to_tool_result(response)
    if tool_result.get("isError"):
        return tool_result

    payload = tool_result.get("structuredContent") or {}
    summary = build_scenario_result_summary_from_context(project_root, payload if isinstance(payload, dict) else {})
    return {
        "content": [{"type": "text", "text": json.dumps(summary, ensure_ascii=True)}],
        "structuredContent": summary,
        "isError": False,
    }


def call_unity_scenario_results_list_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    scenario_name = arguments.get("scenarioName")
    if scenario_name is not None and not isinstance(scenario_name, str):
        raise JsonRpcError(-32602, "scenarioName must be a string when provided.")

    limit = arguments.get("limit", 20)
    if not isinstance(limit, int):
        raise JsonRpcError(-32602, "limit must be an integer.")

    project_root = ensure_project_root(project_root_value)
    result = list_persisted_scenario_result_summaries(
        project_root,
        scenario_results_dir=scenario_results_dir,
        read_json=read_json,
        parse_utc_timestamp=parse_utc_timestamp,
        attach_persisted_scenario_result_evidence=attach_persisted_scenario_result_evidence,
        build_scenario_result_summary=build_scenario_result_summary,
        scenario_terminal_statuses=SCENARIO_TERMINAL_STATUSES,
        scenario_name=scenario_name.strip() if isinstance(scenario_name, str) else "",
        limit=limit,
    )
    return {
        "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=True)}],
        "structuredContent": result,
        "isError": False,
    }


def call_unity_scenario_result_latest_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    scenario_name = arguments.get("scenarioName")
    if scenario_name is not None and not isinstance(scenario_name, str):
        raise JsonRpcError(-32602, "scenarioName must be a string when provided.")

    project_root = ensure_project_root(project_root_value)
    result = latest_persisted_scenario_result_summary(
        project_root,
        scenario_results_dir=scenario_results_dir,
        read_json=read_json,
        parse_utc_timestamp=parse_utc_timestamp,
        attach_persisted_scenario_result_evidence=attach_persisted_scenario_result_evidence,
        build_scenario_result_summary=build_scenario_result_summary,
        scenario_terminal_statuses=SCENARIO_TERMINAL_STATUSES,
        scenario_name=scenario_name.strip() if isinstance(scenario_name, str) else "",
    )
    return {
        "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=True)}],
        "structuredContent": result,
        "isError": False,
    }


def call_unity_maintenance_prune_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    return call_unity_maintenance_prune_tool_base(
        arguments,
        ensure_project_root=ensure_project_root,
        prune_project_artifacts=prune_project_artifacts,
        bridge_root=bridge_root,
        request_journal_dir=request_journal_dir,
        scenario_results_dir=scenario_results_dir,
        active_scenario_run_path=active_scenario_run_path,
        captures_dir=captures_dir,
        logs_dir=logs_dir,
        default_editor_log_path=default_editor_log_path,
        read_json=read_json,
    )


def _optional_string_arg(arguments: dict[str, Any], name: str) -> str:
    value = arguments.get(name)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise JsonRpcError(-32602, f"{name} must be a string when provided.")
    return value


def _optional_string_list_arg(arguments: dict[str, Any], name: str) -> list[str]:
    value = arguments.get(name)
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise JsonRpcError(-32602, f"{name} must be an array of strings when provided.")
    return list(value)


def _optional_object_arg(arguments: dict[str, Any], name: str) -> dict[str, Any] | None:
    value = arguments.get(name)
    if value is None:
        return None
    if not isinstance(value, dict):
        raise JsonRpcError(-32602, f"{name} must be an object when provided.")
    return dict(value)


def _optional_object_list_arg(arguments: dict[str, Any], name: str) -> list[dict[str, Any]] | None:
    value = arguments.get(name)
    if value is None:
        return None
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise JsonRpcError(-32602, f"{name} must be an array of objects when provided.")
    return [dict(item) for item in value]


def _optional_bool_arg(arguments: dict[str, Any], name: str, default: bool) -> bool:
    value = arguments.get(name, default)
    if not isinstance(value, bool):
        raise JsonRpcError(-32602, f"{name} must be a boolean when provided.")
    return value


def _optional_int_arg(arguments: dict[str, Any], name: str, default: int) -> int:
    value = arguments.get(name)
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, int):
        raise JsonRpcError(-32602, f"{name} must be an integer when provided.")
    return value


def call_unity_ensure_ready_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    validate_declared_argument_types("unity_ensure_ready", TOOLS["unity_ensure_ready"], arguments)
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")
    startup_policy = _optional_string_arg(arguments, "startupPolicy") or "fail_fast_on_interactive_compile_block"
    if startup_policy not in STARTUP_POLICIES:
        raise JsonRpcError(-32602, f"startupPolicy must be one of: {', '.join(sorted(STARTUP_POLICIES))}.")
    compile_preflight = _optional_string_arg(arguments, "compilePreflight") or "auto"
    if compile_preflight not in {"auto", "off"}:
        raise JsonRpcError(-32602, "compilePreflight must be one of: auto, off.")
    try:
        project_root = ensure_project_root(project_root_value)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)

    command = [
        "ensure-ready",
        "--project-root",
        str(project_root),
        "--timeout-ms",
        str(max(1000, _optional_int_arg(arguments, "timeoutMs", 120000))),
        "--startup-policy",
        startup_policy,
        "--compile-preflight",
        compile_preflight,
    ]
    for argument, flag in (
        ("openEditor", "--open-editor"),
        ("backgroundOpen", "--background-open"),
        ("includeFullPayload", "--include-full-payload"),
    ):
        if _optional_bool_arg(arguments, argument, False):
            command.append(flag)
    payload, completed = run_self_json_command_with_completed(command)
    if completed.returncode == 0 and isinstance(payload, dict):
        return mcp_json_result(payload)
    error = dict((payload or {}).get("error") or {})
    return mcp_json_result(
        build_tool_error_payload(
            ToolInvocationError(
                str(error.get("code") or "ensure_ready_failed"),
                str(error.get("message") or truncate_text(completed.stderr or completed.stdout or "", 600)),
                dict(error.get("details") or {}),
            )
        ),
        is_error=True,
    )


def call_xuunity_setup_plan_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    include_test_framework = _optional_string_arg(arguments, "includeTestFramework") or "auto"
    if include_test_framework not in {"auto", "yes", "no"}:
        raise JsonRpcError(-32602, "includeTestFramework must be one of: auto, yes, no.")

    package_source = _optional_string_arg(arguments, "packageSource") or "git"
    if package_source not in {"git", "file"}:
        raise JsonRpcError(-32602, "packageSource must be one of: git, file.")

    project_roots = _optional_string_list_arg(arguments, "projectRoots")
    project_root = _optional_string_arg(arguments, "projectRoot")
    if project_root and project_root not in project_roots:
        project_roots.insert(0, project_root)

    try:
        payload = build_setup_plan(
            workspace_root=_optional_string_arg(arguments, "workspaceRoot") or None,
            project_roots=project_roots,
            recursive=_optional_bool_arg(arguments, "recursive", False),
            include_test_framework=include_test_framework,
            package_source=package_source,
            package_version=_optional_string_arg(arguments, "packageVersion") or default_light_mcp_package_version(),
            local_package_source=_optional_string_arg(arguments, "localPackageSource") or str(default_local_package_source()),
            answering_server_version=str(SERVER_INFO.get("version") or ""),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload)


def call_xuunity_setup_apply_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    plan = arguments.get("plan")
    if not isinstance(plan, dict):
        raise JsonRpcError(-32602, "plan must be an object.")
    approve = _optional_bool_arg(arguments, "approve", False)
    project_roots = _optional_string_list_arg(arguments, "projectRoots")
    try:
        payload = apply_setup_plan(plan, approve=approve, selected_project_roots=project_roots)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload)


def call_xuunity_uninstall_plan_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    mode = _optional_string_arg(arguments, "mode") or "project-only-cleanup"
    client = _optional_string_arg(arguments, "client") or "auto"
    try:
        payload = build_uninstall_plan(
            mode=mode,
            project_roots=_optional_string_list_arg(arguments, "projectRoots"),
            workspace_root=_optional_string_arg(arguments, "workspaceRoot") or None,
            recursive=_optional_bool_arg(arguments, "recursive", False),
            client=client,
            include_other_client_helpers=_optional_bool_arg(arguments, "includeOtherClientHelpers", False),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload)


def call_xuunity_uninstall_apply_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    plan = arguments.get("plan")
    if not isinstance(plan, dict):
        raise JsonRpcError(-32602, "plan must be an object.")
    approve = _optional_bool_arg(arguments, "approve", False)
    try:
        payload = apply_uninstall_plan(plan, approve=approve)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload)


def call_xuunity_setup_validate_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")
    try:
        project_root = normalize_setup_project_root(project_root_value)
        payload = validate_setup(
            project_root,
            include_tests=_optional_bool_arg(arguments, "includeTests", False),
            expected_package_version=default_light_mcp_package_version(),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload, is_error=payload.get("validation_status") == "blocked")


def call_unity_license_capabilities_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")
    timeout_ms = arguments.get("timeoutMs", 30000)
    if not isinstance(timeout_ms, int):
        raise JsonRpcError(-32602, "timeoutMs must be an integer.")
    refresh = _optional_bool_arg(arguments, "refresh", False)
    unity_app_value = _optional_string_arg(arguments, "unityApp") or None
    try:
        project_root = ensure_project_root(project_root_value)
        unity_app = detect_unity_app_path_for_project(project_root, unity_app_value)
        payload = build_license_capabilities(
            project_root=project_root,
            unity_app=unity_app,
            refresh=refresh,
            timeout_ms=timeout_ms,
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload)


def call_unity_project_action_list_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    catalog_path = _optional_string_arg(arguments, "catalogPath")
    try:
        project_root = ensure_project_root(project_root_value)
        catalog = load_project_action_catalog(project_root, catalog_path)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(project_action_catalog_payload(catalog))


def call_unity_project_action_invoke_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    action_id = arguments.get("actionId")
    if not isinstance(action_id, str) or not action_id.strip():
        raise JsonRpcError(-32602, "actionId is required.")

    payload = arguments.get("payload", {})
    if not isinstance(payload, dict):
        raise JsonRpcError(-32602, "payload must be an object when provided.")

    wait_for_result = _optional_bool_arg(arguments, "waitForResult", True)
    allow_mutating = _optional_bool_arg(arguments, "allowMutating", False)
    include_full_payload = _optional_bool_arg(arguments, "includeFullPayload", False)
    poll_interval_ms = arguments.get("pollIntervalMs", 1000)
    if not isinstance(poll_interval_ms, int):
        raise JsonRpcError(-32602, "pollIntervalMs must be an integer.")

    try:
        project_root = ensure_project_root(project_root_value)
        timeout_ms = resolve_operation_timeout_ms(
            project_root,
            "unity.scenario.run",
            arguments.get("timeoutMs"),
            600000,
        )
        result, is_error = invoke_project_action_from_catalog(
            project_root=project_root,
            requested_action=action_id,
            action_payload=dict(payload),
            catalog_path=_optional_string_arg(arguments, "catalogPath"),
            scenario_name=_optional_string_arg(arguments, "scenarioName"),
            timeout_ms=timeout_ms,
            poll_interval_ms=poll_interval_ms,
            wait_for_result=wait_for_result,
            allow_mutating=allow_mutating,
            include_full_payload=include_full_payload,
            strict_payload=_optional_bool_arg(arguments, "strictPayload", False),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(result, is_error=is_error)


def call_xuunity_project_hook_scaffold_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    hook_name = _optional_string_arg(arguments, "hookName")
    action_id = _optional_string_arg(arguments, "actionId")
    class_name = _optional_string_arg(arguments, "className")
    if not hook_name or not action_id or not class_name:
        raise JsonRpcError(-32602, "hookName, actionId, and className are required.")

    approve = _optional_bool_arg(arguments, "approve", False)
    overwrite = _optional_bool_arg(arguments, "overwrite", False)
    try:
        project_root = ensure_project_root(project_root_value)
        output_dir_value = _optional_string_arg(arguments, "outputDir")
        output_dir = Path(output_dir_value) if output_dir_value else Path("Assets") / "Editor" / "XUUnityLightMcpHooks" / class_name
        if not output_dir.is_absolute():
            output_dir = project_root / output_dir
        output_dir = output_dir.resolve()
        try:
            output_dir.relative_to(project_root.resolve())
        except ValueError as exc:
            raise ToolInvocationError(
                "project_hook_scaffold_path_outside_project",
                "outputDir must stay under projectRoot.",
                {"output_dir": str(output_dir), "project_root": str(project_root)},
            ) from exc

        preview = scaffold_project_hook(
            hook_name=hook_name,
            action_id=action_id,
            class_name=class_name,
            namespace=_optional_string_arg(arguments, "namespace") or "Example.Project.Editor",
            output_dir=output_dir,
            mutating=_optional_bool_arg(arguments, "mutating", False),
            ui_fixture=_optional_bool_arg(arguments, "uiFixture", False),
            write_files=False,
        )
        existing_paths = [
            str(output_dir / str(item.get("path") or ""))
            for item in preview.get("files", [])
            if (output_dir / str(item.get("path") or "")).exists()
        ]
        if approve and existing_paths and not overwrite:
            raise ToolInvocationError(
                "project_hook_scaffold_overwrite_approval_required",
                "Scaffold files already exist; set overwrite=true with approve=true to replace them.",
                {"existing_paths": existing_paths},
            )
        result = preview if not approve else scaffold_project_hook(
            hook_name=hook_name,
            action_id=action_id,
            class_name=class_name,
            namespace=_optional_string_arg(arguments, "namespace") or "Example.Project.Editor",
            output_dir=output_dir,
            mutating=_optional_bool_arg(arguments, "mutating", False),
            ui_fixture=_optional_bool_arg(arguments, "uiFixture", False),
            write_files=True,
        )
        result["approved"] = approve
        result["overwrite"] = overwrite
        result["existing_paths_before_write"] = existing_paths
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(result)


def call_unity_sdk_dependency_verify_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")
    try:
        project_root = ensure_project_root(project_root_value)
        payload = run_sdk_dependency_verify(project_root=project_root, config=dict(arguments))
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload, is_error=payload.get("status") != "passed")


def call_unity_sdk_generated_diff_guard_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    try:
        project_root = ensure_project_root(project_root_value)
        payload = run_sdk_generated_diff_guard(
            project_root=project_root,
            config=dict(arguments),
            report_file=_optional_string_arg(arguments, "reportFile"),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload, is_error=payload.get("verdict") != "passed")


def call_unity_sdk_package_restore_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")
    timeout_ms = arguments.get("timeoutMs", 600000)
    stable_idle_ticks = arguments.get("stableIdleTicks", 2)
    if not isinstance(timeout_ms, int):
        raise JsonRpcError(-32602, "timeoutMs must be an integer.")
    if not isinstance(stable_idle_ticks, int):
        raise JsonRpcError(-32602, "stableIdleTicks must be an integer.")
    try:
        project_root = ensure_project_root(project_root_value)
        payload = run_sdk_package_restore(
            project_root=project_root,
            unity_app=_optional_string_arg(arguments, "unityApp") or None,
            timeout_ms=timeout_ms,
            stable_idle_ticks=stable_idle_ticks,
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload, is_error=not bool(payload.get("decision_ready")))


def call_unity_ui_reference_register_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    reference_id = arguments.get("referenceId")
    if not isinstance(reference_id, str) or not reference_id.strip():
        raise JsonRpcError(-32602, "referenceId is required.")

    source_image = arguments.get("sourceImage")
    if not isinstance(source_image, str) or not source_image.strip():
        raise JsonRpcError(-32602, "sourceImage is required.")

    try:
        project_root = ensure_project_root(project_root_value)
        payload = register_ui_reference(
            project_root=project_root,
            reference_id=reference_id,
            source_image=source_image,
            viewport=_optional_object_arg(arguments, "viewport"),
            safe_area=_optional_string_arg(arguments, "safeArea") or "full_screen",
            fixture=_optional_string_arg(arguments, "fixture"),
            regions=_optional_object_list_arg(arguments, "regions"),
            dynamic_masks=_optional_object_list_arg(arguments, "dynamicMasks"),
            required_ui=_optional_object_list_arg(arguments, "requiredUi"),
            required_interactions=_optional_object_list_arg(arguments, "requiredInteractions"),
            vision_policy=_optional_object_arg(arguments, "visionPolicy"),
            thresholds=_optional_object_arg(arguments, "thresholds"),
            tolerance_profile=_optional_string_arg(arguments, "toleranceProfile") or "balanced",
            scale_policy=_optional_string_arg(arguments, "scalePolicy") or "aspect_scale",
            owner=_optional_string_arg(arguments, "owner") or "agent",
            acceptance=_optional_object_arg(arguments, "acceptance"),
            notes=_optional_string_arg(arguments, "notes"),
            category=_optional_string_arg(arguments, "category") or UI_REFERENCE_DEFAULT_CATEGORY,
            workspace_root=_optional_string_arg(arguments, "workspaceRoot"),
            overwrite=_optional_bool_arg(arguments, "overwrite", False),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload)


def call_unity_ui_reference_validate_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    try:
        project_root = ensure_project_root(project_root_value)
        payload = validate_ui_reference(
            project_root=project_root,
            reference_id=_optional_string_arg(arguments, "referenceId"),
            manifest_path=_optional_string_arg(arguments, "manifestPath"),
            category=_optional_string_arg(arguments, "category") or UI_REFERENCE_DEFAULT_CATEGORY,
            workspace_root=_optional_string_arg(arguments, "workspaceRoot"),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload, is_error=not bool((payload.get("validation") or {}).get("valid")))


def call_unity_ui_reference_compare_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    actual_image = arguments.get("actualImage")
    if not isinstance(actual_image, str) or not actual_image.strip():
        raise JsonRpcError(-32602, "actualImage is required.")

    try:
        project_root = ensure_project_root(project_root_value)
        payload = compare_ui_reference(
            project_root=project_root,
            actual_image=actual_image,
            reference_id=_optional_string_arg(arguments, "referenceId"),
            manifest_path=_optional_string_arg(arguments, "manifestPath"),
            stability_image=_optional_string_arg(arguments, "stabilityImage"),
            require_capture_stability=_optional_bool_arg(arguments, "requireCaptureStability", True),
            emit_artifacts=_optional_bool_arg(arguments, "emitArtifacts", True),
            include_expected_copy=_optional_bool_arg(arguments, "includeExpectedCopy", False),
            comparison_id=_optional_string_arg(arguments, "comparisonId"),
            fixture_evidence=_optional_object_arg(arguments, "fixtureEvidence"),
            fixture_result_path=_optional_string_arg(arguments, "fixtureResultPath"),
            ui_snapshot_path=_optional_string_arg(arguments, "uiSnapshotPath"),
            interaction_result_path=_optional_string_arg(arguments, "interactionResultPath"),
            interaction_evidence=_optional_object_list_arg(arguments, "interactionEvidence"),
            vision_review_paths=_optional_string_list_arg(arguments, "visionReviewPaths"),
            capture_lane=_optional_string_arg(arguments, "captureLane") or "game_view",
            device=_optional_object_arg(arguments, "device"),
            tolerance_profile=_optional_string_arg(arguments, "toleranceProfile"),
            category=_optional_string_arg(arguments, "category") or UI_REFERENCE_DEFAULT_CATEGORY,
            workspace_root=_optional_string_arg(arguments, "workspaceRoot"),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    # A comparison that ran is a result, not a tool failure: reference_acceptance, failed_lanes,
    # pending_lanes, and decision_ready already carry the verdict. Only a comparison that could not
    # compute a visual verdict at all belongs on the error channel.
    return mcp_json_result(payload, is_error=str(payload.get("visual_verdict") or "") == "blocked")


def call_unity_ui_fixture_validate_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    try:
        project_root = ensure_project_root(project_root_value)
        payload = validate_ui_fixture(
            project_root=project_root,
            workspace=resolve_workspace_root(project_root, _optional_string_arg(arguments, "workspaceRoot")),
            fixture_evidence=_optional_object_arg(arguments, "fixtureEvidence"),
            fixture_result_path=_optional_string_arg(arguments, "fixtureResultPath"),
            declared_fixture=_optional_string_arg(arguments, "declaredFixture"),
            declared_viewport=_optional_object_arg(arguments, "declaredViewport"),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload, is_error=not bool(payload.get("succeeded")))


def call_unity_ui_vision_packet_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    actual_image = arguments.get("actualImage")
    if not isinstance(actual_image, str) or not actual_image.strip():
        raise JsonRpcError(-32602, "actualImage is required.")

    try:
        project_root = ensure_project_root(project_root_value)
        payload = build_vision_packet(
            project_root=project_root,
            actual_image=actual_image,
            reference_id=_optional_string_arg(arguments, "referenceId"),
            manifest_path=_optional_string_arg(arguments, "manifestPath"),
            comparison_path=_optional_string_arg(arguments, "comparisonPath"),
            comparison_id=_optional_string_arg(arguments, "comparisonId"),
            include_numeric_evidence=_optional_bool_arg(arguments, "includeNumericEvidence", False),
            max_panel_height=_optional_int_arg(arguments, "maxPanelHeight", VISION_DEFAULT_MAX_PANEL_HEIGHT),
            category=_optional_string_arg(arguments, "category") or UI_REFERENCE_DEFAULT_CATEGORY,
            workspace_root=_optional_string_arg(arguments, "workspaceRoot"),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload, is_error=False)


def call_unity_ui_vision_submit_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    packet_path = arguments.get("packetPath")
    if not isinstance(packet_path, str) or not packet_path.strip():
        raise JsonRpcError(-32602, "packetPath is required.")

    try:
        project_root = ensure_project_root(project_root_value)
        payload = submit_vision_review(
            project_root=project_root,
            packet_path=packet_path,
            review=_optional_object_arg(arguments, "review"),
            review_path=_optional_string_arg(arguments, "reviewPath"),
            workspace_root=_optional_string_arg(arguments, "workspaceRoot"),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload, is_error=not bool(payload.get("succeeded")))


def call_unity_ui_interaction_validate_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    try:
        project_root = ensure_project_root(project_root_value)
        payload = validate_ui_interactions(
            project_root=project_root,
            workspace=resolve_workspace_root(project_root, _optional_string_arg(arguments, "workspaceRoot")),
            interaction_result_path=_optional_string_arg(arguments, "interactionResultPath"),
            interaction_evidence=_optional_object_list_arg(arguments, "interactionEvidence"),
            required_interactions=_optional_object_list_arg(arguments, "requiredInteractions"),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload, is_error=not bool(payload.get("succeeded")))


def call_unity_artifact_register_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    path_value = arguments.get("path")
    if not isinstance(path_value, str) or not path_value.strip():
        raise JsonRpcError(-32602, "path is required.")

    metadata = arguments.get("metadata", {})
    if not isinstance(metadata, dict):
        raise JsonRpcError(-32602, "metadata must be an object when provided.")

    try:
        project_root = ensure_project_root(project_root_value)
        payload = register_artifact(
            project_root=project_root,
            artifact_path=path_value,
            destination=_optional_string_arg(arguments, "destination") or "repo_artifact",
            kind=_optional_string_arg(arguments, "kind") or "artifact",
            producer=_optional_string_arg(arguments, "producer") or "",
            artifact_schema_version=_optional_string_arg(arguments, "artifactSchemaVersion") or "",
            language=_optional_string_arg(arguments, "language") or "",
            retention_policy=_optional_string_arg(arguments, "retentionPolicy") or "project",
            metadata=dict(metadata),
            workspace_root=_optional_string_arg(arguments, "workspaceRoot") or "",
            allow_unity_assets=_optional_bool_arg(arguments, "allowUnityAssets", False),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload)


def call_unity_artifact_write_report_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")

    content = arguments.get("content")
    if not isinstance(content, str):
        raise JsonRpcError(-32602, "content is required and must be a string.")

    metadata = arguments.get("metadata", {})
    if not isinstance(metadata, dict):
        raise JsonRpcError(-32602, "metadata must be an object when provided.")

    try:
        project_root = ensure_project_root(project_root_value)
        payload = write_artifact_report(
            project_root=project_root,
            content=content,
            destination=_optional_string_arg(arguments, "destination") or "repo_report",
            category=_optional_string_arg(arguments, "category") or "XUUnityLightUnityMcp",
            relative_path=_optional_string_arg(arguments, "relativePath") or "",
            kind=_optional_string_arg(arguments, "kind") or "report",
            producer=_optional_string_arg(arguments, "producer") or "",
            artifact_schema_version=_optional_string_arg(arguments, "artifactSchemaVersion") or "",
            language=_optional_string_arg(arguments, "language") or "",
            retention_policy=_optional_string_arg(arguments, "retentionPolicy") or "project",
            metadata=dict(metadata),
            workspace_root=_optional_string_arg(arguments, "workspaceRoot") or "",
            allow_unity_assets=_optional_bool_arg(arguments, "allowUnityAssets", False),
        )
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    return mcp_json_result(payload)


def invoke_project_action_from_catalog(
    *,
    project_root: Path,
    requested_action: str,
    action_payload: dict[str, Any],
    catalog_path: str,
    scenario_name: str,
    timeout_ms: int,
    poll_interval_ms: int,
    wait_for_result: bool,
    allow_mutating: bool,
    include_full_payload: bool = True,
    strict_payload: bool = False,
) -> tuple[dict[str, Any], bool]:
    catalog = load_project_action_catalog(project_root, catalog_path)
    action_record = resolve_project_action(catalog, requested_action)
    if bool(action_record.get("mutation")) and not allow_mutating:
        raise ToolInvocationError(
            "project_action_mutation_approval_required",
            (
                f"Project action '{action_record.get('action_id')}' declares mutations. "
                "Pass allowMutating=true only after reviewing the action catalog contract."
            ),
            {
                "action_id": str(action_record.get("action_id") or ""),
                "mutates": list(action_record.get("mutates") or []),
                "catalog_path": str(catalog.get("catalog_path") or ""),
            },
        )

    scenario = build_project_action_scenario(
        action_record=action_record,
        action_payload=action_payload,
        scenario_name=scenario_name,
        strict_payload=strict_payload,
    )
    currency_response = invoke_bridge(
        str(project_root),
        "unity.project_action.currency",
        {
            "actionId": str(action_record.get("action_id") or ""),
            "catalogPath": str(catalog.get("catalog_path") or ""),
        },
        max(5000, min(timeout_ms, 15000)),
    )
    currency_tool_result = bridge_response_to_tool_result(currency_response, include_full_payload=False)
    if currency_tool_result.get("isError"):
        return dict(currency_tool_result.get("structuredContent") or {}), True
    currency_preflight = currency_tool_result.get("structuredContent") or {}
    if not isinstance(currency_preflight, dict):
        currency_preflight = {}

    requires_fresh_assets = bool(action_record.get("requires_fresh_assets"))
    if not requires_fresh_assets and not bool(currency_preflight.get("safe_to_invoke")):
        currency_known = bool(currency_preflight.get("editor_domain_currency_known"))
        error_code = "editor_domain_stale" if currency_known else "editor_domain_currency_unknown"
        blocked = build_project_action_invocation_payload(
            project_root=project_root,
            catalog=catalog,
            action_record=action_record,
            requested_action=requested_action,
            action_payload=action_payload,
            scenario=scenario,
            run_payload={"status": "blocked_by_preflight"},
            scenario_summary=None,
            wait_for_result=False,
            project_action_currency_preflight=currency_preflight,
            include_full_payload=include_full_payload,
        )
        blocked.update(
            {
                "status": "blocked_by_preflight",
                "terminal": True,
                "succeeded": False,
                "hook_invoked": False,
                "error": {
                    "code": error_code,
                    "message": str(currency_preflight.get("reason") or error_code),
                },
            }
        )
        return blocked, True

    run_response = invoke_bridge(
        str(project_root),
        "unity.scenario.run",
        {"scenario": scenario},
        max(5000, min(timeout_ms, 15000)),
    )
    run_tool_result = bridge_response_to_tool_result(run_response)
    if run_tool_result.get("isError"):
        return dict(run_tool_result.get("structuredContent") or {}), True

    run_payload = run_tool_result.get("structuredContent") or {}
    if not isinstance(run_payload, dict):
        run_payload = {}

    scenario_summary = None
    if wait_for_result:
        run_id = str(run_payload.get("run_id") or "")
        effective_scenario_name = str(run_payload.get("scenario_name") or scenario.get("name") or "")
        result_payload = wait_for_scenario_result(
            project_root=project_root,
            run_id=run_id,
            scenario_name=effective_scenario_name,
            timeout_ms=timeout_ms,
            poll_interval_ms=poll_interval_ms,
        )
        scenario_summary = build_scenario_result_summary_from_context(
            project_root,
            result_payload if isinstance(result_payload, dict) else {},
        )

    result = build_project_action_invocation_payload(
        project_root=project_root,
        catalog=catalog,
        action_record=action_record,
        requested_action=requested_action,
        action_payload=action_payload,
        scenario=scenario,
        run_payload=run_payload,
        scenario_summary=scenario_summary,
        wait_for_result=wait_for_result,
        project_action_currency_preflight=currency_preflight,
        include_full_payload=include_full_payload,
    )
    return result, wait_for_result and not bool(result.get("succeeded"))


def call_unity_editor_quit_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    # Imported on call: the quit runner lives with the CLI commands, which import this module.
    from server_editor_quit_tool import call_unity_editor_quit_tool as handler

    return handler(arguments)


def call_unity_tests_cancel_tool(arguments: dict[str, Any]) -> dict[str, Any]:
    validate_declared_argument_types("unity_tests_cancel", TOOLS["unity_tests_cancel"], arguments)
    project_root_value = arguments.get("projectRoot")
    if not isinstance(project_root_value, str) or not project_root_value.strip():
        raise JsonRpcError(-32602, "projectRoot is required.")
    request_id = _optional_string_arg(arguments, "requestId")
    if not request_id:
        raise JsonRpcError(-32602, "unity_tests_cancel requires requestId (the test run's request id). Nothing was executed.")
    wait = _optional_bool_arg(arguments, "waitForCompletion", True)
    wait_timeout_ms = int(arguments.get("waitTimeoutMs") or 120000)
    try:
        project_root = ensure_project_root(project_root_value)
        response = invoke_bridge(str(project_root), "unity.tests.cancel", {"requestId": request_id}, 30000)
    except ToolInvocationError as exc:
        return mcp_json_result(build_tool_error_payload(exc), is_error=True)
    result = bridge_response_to_tool_result(response, include_full_payload=False)
    if result.get("isError"):
        return result
    payload = dict(result.get("structuredContent") or {})
    payload["action"] = "unity_tests_cancel"
    accepted = bool(payload.get("cancel_accepted"))
    if accepted:
        journal_path = write_host_request_journal_event(
            project_root,
            "request_cancel_requested",
            {
                "request_id": request_id,
                "operation": str(payload.get("operation") or ""),
                "reason": "operator_cancelled_test_run",
                "retryable": False,
                "cancellation_status": "cancellation_accepted_by_unity_test_runner",
            },
        )
        payload["journal_event_path"] = str(journal_path)
    if accepted and wait:
        deadline = time.monotonic() + wait_timeout_ms / 1000.0
        completed = False
        while time.monotonic() < deadline:
            events = read_request_journal_events(project_root, request_id)
            if any(str(event.get("event_type") or "") == "request_completed" for event in events):
                completed = True
                break
            time.sleep(1.0)
        payload["run_completed_after_cancel"] = completed
        if completed:
            final_status = build_request_final_status_from_context(project_root, request_id, str(payload.get("operation") or ""))
            payload["request_final_status"] = build_compact_final_status_projection(final_status)
    payload["recommended_recovery_command"] = render_launcher_cli("request-final-status", project_root, "--request-id", request_id)
    return mcp_json_result(payload, is_error=not accepted)


def _device_tool_handler(name: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def handler(arguments: dict[str, Any]) -> dict[str, Any]:
        validate_declared_argument_types(name, TOOLS[name], arguments)
        project_root_value = arguments.get("projectRoot")
        if not isinstance(project_root_value, str) or not project_root_value.strip():
            raise JsonRpcError(-32602, "projectRoot is required.")
        try:
            project_root = ensure_project_root(project_root_value)
            payload = DEVICE_TOOL_HANDLERS[name](project_root, arguments)
        except ToolInvocationError as exc:
            return mcp_json_result(build_tool_error_payload(exc), is_error=True)
        return mcp_json_result(payload)

    return handler


def call_tool(name: str, arguments: dict[str, Any] | None) -> dict[str, Any]:
    return call_tool_base(
        name,
        arguments,
        tools=TOOLS,
        special_tool_handlers={
            "xuunity_setup_plan": call_xuunity_setup_plan_tool,
            "xuunity_setup_apply": call_xuunity_setup_apply_tool,
            "xuunity_uninstall_plan": call_xuunity_uninstall_plan_tool,
            "xuunity_uninstall_apply": call_xuunity_uninstall_apply_tool,
            "xuunity_setup_validate": call_xuunity_setup_validate_tool,
            "unity_license_capabilities": call_unity_license_capabilities_tool,
            **{tool_name: _device_tool_handler(tool_name) for tool_name in DEVICE_TOOL_HANDLERS},
            "unity_tests_cancel": call_unity_tests_cancel_tool,
            "unity_editor_quit": call_unity_editor_quit_tool,
            "unity_status_summary": call_unity_status_summary_tool,
            "unity_ensure_ready": call_unity_ensure_ready_tool,
            "unity_request_final_status": call_unity_request_final_status_tool,
            "unity_scenario_result": call_unity_scenario_result_tool,
            "unity_capabilities": call_unity_capabilities_tool,
            "unity_scenario_result_summary": call_unity_scenario_result_summary_tool,
            "unity_scenario_results_list": call_unity_scenario_results_list_tool,
            "unity_scenario_result_latest": call_unity_scenario_result_latest_tool,
            "unity_maintenance_prune": call_unity_maintenance_prune_tool,
            "unity_compile_build_config_matrix": call_unity_compile_build_config_matrix_tool,
            "unity_scenario_capabilities": call_unity_scenario_capabilities_tool,
            "unity_scenario_validate": call_unity_scenario_validate_tool,
            "unity_scenario_run": call_unity_scenario_run_tool,
            "unity_scenario_run_and_wait": call_unity_scenario_run_and_wait_tool,
            "unity_console_grep": call_unity_console_grep_tool,
            "unity_console_tail": call_unity_console_tail_tool,
            "unity_loading_timing": call_unity_loading_timing_tool,
            "unity_project_action_list": call_unity_project_action_list_tool,
            "unity_project_action_invoke": call_unity_project_action_invoke_tool,
            "xuunity_project_hook_scaffold": call_xuunity_project_hook_scaffold_tool,
            "unity_sdk_dependency_verify": call_unity_sdk_dependency_verify_tool,
            "unity_sdk_generated_diff_guard": call_unity_sdk_generated_diff_guard_tool,
            "unity_sdk_package_restore": call_unity_sdk_package_restore_tool,
            "unity_artifact_register": call_unity_artifact_register_tool,
            "unity_artifact_write_report": call_unity_artifact_write_report_tool,
            "unity_ui_reference_register": call_unity_ui_reference_register_tool,
            "unity_ui_reference_validate": call_unity_ui_reference_validate_tool,
            "unity_ui_reference_compare": call_unity_ui_reference_compare_tool,
            "unity_ui_fixture_validate": call_unity_ui_fixture_validate_tool,
            "unity_ui_vision_packet": call_unity_ui_vision_packet_tool,
            "unity_ui_vision_submit": call_unity_ui_vision_submit_tool,
            "unity_ui_interaction_validate": call_unity_ui_interaction_validate_tool,
        },
        tool_invocation_error_type=ToolInvocationError,
        ensure_project_root=ensure_project_root,
        resolve_operation_timeout_ms=resolve_operation_timeout_ms,
        expand_full_error_payload=expand_full_error_payload,
        invoke_bridge=invoke_bridge,
        build_tool_error_payload=build_tool_error_payload,
        bridge_response_to_tool_result=bridge_response_to_tool_result,
    )


def build_initialize_result(requested_version: str | None) -> dict[str, Any]:
    return build_initialize_result_base(
        requested_version,
        protocol_version=PROTOCOL_VERSION,
        server_info=SERVER_INFO,
    )


def list_tools_result() -> dict[str, Any]:
    return list_tools_result_base(TOOLS)


def handle_json_rpc_message(message: dict[str, Any], session: dict[str, Any]) -> dict[str, Any] | None:
    return handle_json_rpc_message_base(
        message,
        session,
        protocol_version=PROTOCOL_VERSION,
        server_info=SERVER_INFO,
        tools=TOOLS,
        call_tool=call_tool,
    )


def serve_stdio() -> int:
    return serve_stdio_base(
        protocol_version=PROTOCOL_VERSION,
        handle_message=handle_json_rpc_message,
    )




# === Block C: Batch Execution Engine ===
def load_batch_side_effect_allow_config(path_value: str | None) -> dict[str, Any]:
    return load_batch_side_effect_allow_config_data(
        path_value,
        load_side_effect_allow_file=load_side_effect_allow_file,
        ToolInvocationError=ToolInvocationError,
    )


def progress_stdout_enabled(args: Any) -> bool:
    return progress_stdout_enabled_data(args)


def normalize_batch_fallback_mode(value: Any) -> str:
    return normalize_batch_fallback_mode_data(
        value,
        ToolInvocationError=ToolInvocationError,
    )


def batch_start_editor_state(project_root: Path) -> dict[str, Any]:
    return batch_start_editor_state_data(
        project_root,
        process_visibility_summary=process_visibility_summary,
        list_live_project_editor_pids=list_live_project_editor_pids,
        try_read_live_editor_state=try_read_live_editor_state,
        current_project_context_bridge_state=current_project_context_bridge_state,
        ToolInvocationError=ToolInvocationError,
    )


def gui_fallback_busy_reasons(project_root: Path, start_editor_state: dict[str, Any]) -> list[str]:
    return gui_fallback_busy_reasons_data(
        project_root,
        start_editor_state,
        try_read_live_editor_state=try_read_live_editor_state,
        current_project_context_bridge_state=current_project_context_bridge_state,
        bridge_state_is_ready=bridge_state_is_ready,
        DEFAULT_HEARTBEAT_MAX_AGE_SECONDS=DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
        ToolInvocationError=ToolInvocationError,
    )


def attach_license_lane_fields(payload: dict[str, Any], license_capabilities: dict[str, Any] | None) -> None:
    attach_license_lane_fields_data(payload, license_capabilities)


def attach_batch_lane_fields_to_summary(summary: dict[str, Any], payload: dict[str, Any]) -> None:
    attach_batch_lane_fields_to_summary_data(summary, payload)


def batch_lane_preflight_blocker(
    *,
    project_root: Path,
    unity_app: Path,
    batch_fallback_mode: str,
    payload: dict[str, Any],
    action_label: str,
    timeout_ms: int | None,
    refresh_license: bool = False,
) -> tuple[str, dict[str, Any] | None]:
    return batch_lane_preflight_blocker_data(
        project_root=project_root,
        unity_app=unity_app,
        batch_fallback_mode=batch_fallback_mode,
        payload=payload,
        action_label=action_label,
        timeout_ms=timeout_ms,
        refresh_license=refresh_license,
        normalize_batch_fallback_mode=normalize_batch_fallback_mode,
        batch_start_editor_state=batch_start_editor_state,
        list_live_project_editor_pids=list_live_project_editor_pids,
        build_license_capabilities=build_license_capabilities,
        attach_license_lane_fields=attach_license_lane_fields,
        build_batch_editor_conflict_details=build_batch_editor_conflict_details,
        gui_admission_override_enabled=gui_admission_override_enabled,
        GUI_ADMISSION_OVERRIDE_ENV=GUI_ADMISSION_OVERRIDE_ENV,
        ToolInvocationError=ToolInvocationError,
    )


def infer_gui_operation_succeeded(response: dict[str, Any], result_payload: dict[str, Any] | None) -> bool:
    return infer_gui_operation_succeeded_data(response, result_payload)


def run_gui_fallback_operation(
    *,
    project_root: Path,
    unity_app: Path,
    payload: dict[str, Any],
    action_label: str,
    operation: str,
    operation_args: dict[str, Any],
    timeout_ms: int | None,
    log_path: Path,
    result_path: Path,
    summary_path: Path,
    workspace_root: Path | None = None,
    side_effect_mode: str = "git",
    side_effect_allow_config: dict[str, Any] | None = None,
    artifact_probe_config: dict[str, Any] | None = None,
    artifact_probe_path_override: str = "",
    artifact_probe_warn_only: bool = False,
    output_mode: str = "full",
    progress_reporter: Any = None,
) -> None:
    return run_gui_fallback_operation_data(
        project_root=project_root,
        unity_app=unity_app,
        payload=payload,
        action_label=action_label,
        operation=operation,
        operation_args=operation_args,
        timeout_ms=timeout_ms,
        log_path=log_path,
        result_path=result_path,
        summary_path=summary_path,
        workspace_root=workspace_root,
        side_effect_mode=side_effect_mode,
        side_effect_allow_config=side_effect_allow_config,
        artifact_probe_config=artifact_probe_config,
        artifact_probe_path_override=artifact_probe_path_override,
        artifact_probe_warn_only=artifact_probe_warn_only,
        output_mode=output_mode,
        progress_reporter=progress_reporter,
        batch_start_editor_state=batch_start_editor_state,
        gui_fallback_busy_reasons=gui_fallback_busy_reasons,
        ToolInvocationError=ToolInvocationError,
        open_unity_editor=open_unity_editor,
        wait_for_ready=wait_for_ready,
        DEFAULT_HEARTBEAT_MAX_AGE_SECONDS=DEFAULT_HEARTBEAT_MAX_AGE_SECONDS,
        update_host_editor_session_pid=update_host_editor_session_pid,
        refresh_project_context=refresh_project_context,
        restore_host_opened_editor_state=restore_host_opened_editor_state,
        request_editor_quit=request_editor_quit,
        capture_git_dirty_paths=capture_git_dirty_paths,
        invoke_bridge=invoke_bridge,
        resolve_operation_default_timeout_ms=resolve_operation_default_timeout_ms,
        _decode_bridge_payload_dict=_decode_bridge_payload_dict,
        write_json=write_json,
        unavailable_workspace_side_effects=unavailable_workspace_side_effects,
        build_workspace_side_effects=build_workspace_side_effects,
        run_artifact_probe=run_artifact_probe,
        truncate_text=truncate_text,
        infer_gui_operation_succeeded=infer_gui_operation_succeeded,
        build_batch_execution_summary=build_batch_execution_summary,
        attach_batch_lane_fields_to_summary=attach_batch_lane_fields_to_summary,
        write_batch_summary_artifact=write_batch_summary_artifact,
        batch_cli_output_payload=batch_cli_output_payload,
        print_json=print_json,
    )


def ensure_batch_project_closed(project_root: Path, action_label: str) -> None:
    return ensure_batch_project_closed_data(
        project_root,
        action_label,
        process_visibility_summary=process_visibility_summary,
        list_live_project_editor_pids=list_live_project_editor_pids,
        build_batch_editor_conflict_details=build_batch_editor_conflict_details,
        ToolInvocationError=ToolInvocationError,
    )


def run_batch_operation(
    *,
    project_root: Path,
    unity_app: Path,
    command: list[str],
    payload: dict[str, Any],
    log_path: Path,
    result_path: Path,
    dry_run: bool,
    timeout_ms: int | None = None,
    workspace_root: Path | None = None,
    side_effect_mode: str = "git",
    side_effect_allow_config: dict[str, Any] | None = None,
    progress_interval_seconds: float = DEFAULT_BATCH_PROGRESS_INTERVAL_SECONDS,
    progress_stdout: bool = True,
    batch_fallback_mode: str = "auto",
    refresh_license: bool = False,
    gui_operation: str = "",
    gui_operation_args: dict[str, Any] | None = None,
    artifact_probe_config: dict[str, Any] | None = None,
    artifact_probe_path_override: str = "",
    artifact_probe_warn_only: bool = False,
    last_known_output_path: str = "",
    output_mode: str = "full",
) -> None:
    return run_batch_operation_data(
        project_root=project_root,
        unity_app=unity_app,
        command=command,
        payload=payload,
        log_path=log_path,
        result_path=result_path,
        dry_run=dry_run,
        timeout_ms=timeout_ms,
        workspace_root=workspace_root,
        side_effect_mode=side_effect_mode,
        side_effect_allow_config=side_effect_allow_config,
        progress_interval_seconds=progress_interval_seconds,
        progress_stdout=progress_stdout,
        batch_fallback_mode=batch_fallback_mode,
        refresh_license=refresh_license,
        gui_operation=gui_operation,
        gui_operation_args=gui_operation_args,
        artifact_probe_config=artifact_probe_config,
        artifact_probe_path_override=artifact_probe_path_override,
        artifact_probe_warn_only=artifact_probe_warn_only,
        last_known_output_path=last_known_output_path,
        output_mode=output_mode,
        normalize_batch_fallback_mode=normalize_batch_fallback_mode,
        print_json=print_json,
        batch_summary_artifact_path=batch_summary_artifact_path,
        build_batch_run_id=build_batch_run_id,
        batch_progress_sidecar_path=batch_progress_sidecar_path,
        BatchProgressReporter=BatchProgressReporter,
        batch_lane_preflight_blocker=batch_lane_preflight_blocker,
        run_gui_fallback_operation=run_gui_fallback_operation,
        ToolInvocationError=ToolInvocationError,
        build_batch_prepare_failure_summary=build_batch_prepare_failure_summary,
        truncate_text=truncate_text,
        attach_batch_lane_fields_to_summary=attach_batch_lane_fields_to_summary,
        write_batch_summary_artifact=write_batch_summary_artifact,
        attach_batch_summary_to_error=attach_batch_summary_to_error,
        clear_stale_project_lock=clear_stale_project_lock,
        capture_git_dirty_paths=capture_git_dirty_paths,
        run_subprocess_with_progress=run_subprocess_with_progress,
        unavailable_workspace_side_effects=unavailable_workspace_side_effects,
        build_workspace_side_effects=build_workspace_side_effects,
        try_read_json_dict=try_read_json_dict,
        read_json=read_json,
        run_artifact_probe=run_artifact_probe,
        read_recent_editor_log=read_recent_editor_log,
        build_batch_execution_summary=build_batch_execution_summary,
        batch_cli_output_payload=batch_cli_output_payload,
        clear_stale_bridge_state=clear_stale_bridge_state,
        time_time=time.time,
    )


# Helper to maintain output formatting
def print_json(data: Any) -> None:
    with measure_host_stage("serialization"):
        encoded = json.dumps(data, ensure_ascii=False)
    print(encoded, flush=True)


from server_core import wrap_globals_with_proxies, TimeProxy
wrap_globals_with_proxies(globals(), [
    "activate_unity_editor",
    "build_license_capabilities",
    "build_project_discovery_report",
    "build_request_final_status",
    "clear_stale_bridge_state",
    "current_project_context_bridge_state",
    "current_project_context_discovery_details",
    "current_project_context_host_session_state",
    "derive_busy_reason",
    "detect_unity_app_path_for_project",
    "enrich_tool_invocation_error_with_discovery",
    "ensure_project_root",
    "heartbeat_age_seconds",
    "invoke_bridge",
    "list_live_project_editor_pids",
    "open_unity_editor",
    "pid_is_alive",
    "print_json",
    "process_visibility_summary",
    "read_best_effort_bridge_state",
    "recover_project_bridge_for_reconciliation",
    "refresh_project_context",
    "request_editor_quit",
    "resolve_editor_log_path",
    "resolve_operation_default_timeout_ms",
    "restore_host_opened_editor_state",
    "run_active_target_compile_probe",
    "run_batch_build_config_compile_matrix_probe",
    "run_editor_open_compile_preflight",
    "run_gui_fallback_operation",
    "run_self_json_command_with_completed",
    "summarize_state_for_error",
    "terminate_editor_pid",
    "try_read_live_editor_state",
    "update_host_editor_session_pid",
    "verify_project_editor_closed",
    "wait_for_ready",
    "wait_for_scenario_result",
    "build_batch_prepare_failure_summary",
    "enrich_error_details_with_discovery",
    "execute_host_health_recovery_policy",
    "ensure_batch_project_closed",
    "batch_lane_preflight_blocker",
    "call_unity_compile_build_config_matrix_tool",
    "call_unity_scenario_run_and_wait_tool",
    "call_unity_scenario_capabilities_tool",
    "call_unity_scenario_validate_tool",
    "call_unity_console_grep_tool",
    "call_unity_console_tail_tool",
    "call_unity_loading_timing_tool",
    "call_unity_scenario_run_tool",
    "call_unity_status_summary_tool",
    "call_unity_request_final_status_tool",
    "call_unity_scenario_result_summary_tool",
    "call_unity_scenario_results_list_tool",
    "call_unity_scenario_result_latest_tool",
    "call_unity_maintenance_prune_tool",
    "call_unity_ensure_ready_tool",
    "call_unity_license_capabilities_tool",
    "call_unity_project_action_list_tool",
    "call_unity_project_action_invoke_tool",
    "call_xuunity_project_hook_scaffold_tool",
    "call_unity_artifact_register_tool",
    "call_unity_artifact_write_report_tool",
    "call_unity_ui_reference_register_tool",
    "call_unity_ui_reference_validate_tool",
    "call_unity_ui_reference_compare_tool",
    "call_unity_ui_fixture_validate_tool",
    "call_unity_ui_vision_packet_tool",
    "call_unity_ui_vision_submit_tool",
    "call_unity_ui_interaction_validate_tool",
])
time = TimeProxy()
