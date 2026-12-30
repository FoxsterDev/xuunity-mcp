import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"
if str(TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATES_DIR))

import server_batch_orchestrator as orchestrator
import server_batch_reporting as reporting
import server_cli_commands
import server_cli_parser
import server_license
import server_workspace_effects
from server_core import ToolInvocationError

SCRIPT_ERROR = "Assets/Stage/Camera.cs(254,36): error CS1501: No overload for method 'Cut' takes 1 arguments"
SECOND_SCRIPT_ERROR = "Assets/Watch.cs(35,17): error CS0103: The name 'Grab' does not exist in the current context"
SHADER_ERROR = "Shader error in 'Demo/Swell': undeclared identifier 'step1' at Assets/Swell.shader(123) (on metal)"
LICENSING_NOISE = "[Licensing::Module] Error: Access token is unavailable; failed to update\n"
SHUTDOWN_NOISE = "[Package Manager] Server process was shutdown\nApplication is shutting down...\n" * 40

FAKE_UNITY = """
import json, pathlib, sys
plan = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
print(plan.get("stdout", ""), flush=True)
for path, text in plan.get("files", {}).items():
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(path).write_text(text, encoding="utf-8")
sys.exit(plan.get("exit", 0))
"""


class BatchRunCase(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.log = self.root / "logs" / "unity.log"
        self.result = self.root / "logs" / "result.json"
        self.player = self.root / "Builds" / "Game.app"
        self.script = self.root / "fake_unity.py"
        self.script.write_text(FAKE_UNITY, encoding="utf-8")

    def run_batch(self, *, log=None, result=None, exit_code=0, stdout="", files=None, action="plain_batch_build", **extra):
        written = {str(path): text for path, text in (files or {}).items()}
        if log is not None:
            written[str(self.log)] = log
        if result is not None:
            written[str(self.result)] = json.dumps(result)
        plan = self.root / "plan.json"
        plan.write_text(json.dumps({"files": written, "exit": exit_code, "stdout": stdout}), encoding="utf-8")
        payload = {"action": action, "project_root": str(self.root), **extra}
        if action == "plain_batch_build":
            payload.setdefault("output_path", str(self.player))
        printed = io.StringIO()

        def batch_lane(**kwargs):
            return "batch", {}

        with (
            mock.patch.object(orchestrator, "batch_lane_preflight_blocker", side_effect=batch_lane),
            mock.patch.object(orchestrator, "clear_stale_project_lock", return_value={}),
            mock.patch.object(orchestrator, "clear_stale_bridge_state", return_value={}),
            contextlib.redirect_stdout(printed),
        ):
            try:
                orchestrator.run_batch_operation(
                    project_root=self.root,
                    unity_app=self.root / "Unity.app",
                    command=extra.get("command") or [sys.executable, str(self.script), str(plan)],
                    payload=payload,
                    log_path=self.log,
                    result_path=self.result,
                    dry_run=False,
                    side_effect_mode="off",
                    progress_stdout=False,
                    output_mode="compact",
                )
                code = 0
            except SystemExit as exc:
                code = exc.code
        self.payload = payload
        self.assertEqual(1, len(printed.getvalue().strip().splitlines()))
        return code, json.loads(printed.getvalue())


class ScriptErrorTests(BatchRunCase):
    def test_a_script_error_is_named_even_when_shutdown_noise_follows_it(self) -> None:
        log = f"{LICENSING_NOISE}{SCRIPT_ERROR}\n{SECOND_SCRIPT_ERROR}\n{SCRIPT_ERROR}\n{SHUTDOWN_NOISE}"
        code, answer = self.run_batch(log=log, exit_code=1)
        self.assertEqual(1, code)
        self.assertFalse(answer["succeeded"])
        self.assertEqual("script_compile_failed", answer["unity_outcome"])
        self.assertEqual(SCRIPT_ERROR, answer["top_actionable_error"])
        self.assertEqual(SCRIPT_ERROR, answer["first_compile_error"])
        self.assertEqual(2, answer["compile_error_count"])
        self.assertEqual("fix_compile_errors", answer["recommended_next_action"])
        self.assertEqual(SCRIPT_ERROR, answer["terminal_record"]["top_actionable_error"])
        self.assertEqual(2, answer["terminal_record"]["error_count"])

    def test_licensing_noise_is_not_a_script_error(self) -> None:
        _, answer = self.run_batch(log=LICENSING_NOISE, exit_code=1)
        self.assertEqual("unknown", answer["unity_outcome"])
        self.assertNotIn("compile_error_count", answer)
        self.assertNotIn("top_actionable_error", answer)

    def test_a_log_left_by_an_earlier_run_is_not_read(self) -> None:
        self.log.parent.mkdir(parents=True)
        self.log.write_text(f"{SCRIPT_ERROR}\n{SHADER_ERROR}\n", encoding="utf-8")
        _, answer = self.run_batch(exit_code=1)
        self.assertEqual("unknown", answer["unity_outcome"])
        self.assertNotIn("compile_error_count", answer)
        self.assertNotIn("shader_error_count", answer)

    def test_a_reported_build_failure_keeps_its_outcome_and_gains_the_script_error(self) -> None:
        result = {
            "action": "plain_batch_build", "outcome": "batch_build_failed", "succeeded": False,
            "total_errors": 1, "total_warnings": 3, "top_actionable_error": "Unity BuildPipeline reported 1 error(s).",
        }
        _, answer = self.run_batch(log=f"{SCRIPT_ERROR}\n", result=result, exit_code=1)
        self.assertEqual("batch_build_failed", answer["unity_outcome"])
        self.assertEqual("Unity BuildPipeline reported 1 error(s).", answer["top_actionable_error"])
        self.assertEqual(SCRIPT_ERROR, answer["first_compile_error"])
        self.assertEqual(1, answer["terminal_record"]["error_count"])


class AnswerContractTests(BatchRunCase):
    def test_unity_text_does_not_reach_stdout(self) -> None:
        command = (
            "import sys; sys.path.insert(0, sys.argv[1])\n"
            "import pathlib, server_batch_reporting as reporting\n"
            "path = pathlib.Path(sys.argv[2])\n"
            "reporter = reporting.BatchProgressReporter(run_id='r', operation='o', log_path=path, progress_path=path, stdout=False)\n"
            "reporting.run_subprocess_with_progress([sys.executable, '-c', \"print('Aborting batchmode')\"], reporter=reporter)\n"
            "print('{}')\n"
        )
        completed = subprocess.run(
            [sys.executable, "-c", command, str(TEMPLATES_DIR), str(self.root / "progress.jsonl")],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        self.assertEqual("{}", completed.stdout.strip())
        self.assertIn("Aborting batchmode", completed.stderr)

    def test_a_result_file_that_was_not_written_is_marked(self) -> None:
        _, answer = self.run_batch(log=SCRIPT_ERROR, exit_code=1)
        self.assertIs(False, answer["result_file_written"])
        summary = json.loads(Path(answer["summary_file"]).read_text(encoding="utf-8"))
        self.assertIs(False, summary["terminal_record"]["result_file_written"])
        code, answer = self.run_batch(log="ok\n", result={"succeeded": True, "outcome": "batch_build_completed"})
        self.assertEqual(0, code)
        self.assertIs(True, answer["result_file_written"])

    def test_a_result_left_by_an_earlier_run_is_not_reported(self) -> None:
        self.result.parent.mkdir(parents=True)
        self.result.write_text(json.dumps({"succeeded": True, "outcome": "batch_build_completed"}), encoding="utf-8")
        _, answer = self.run_batch(log=SCRIPT_ERROR, exit_code=1)
        self.assertEqual("script_compile_failed", answer["unity_outcome"])
        self.assertIs(False, answer["result_file_written"])

    def test_build_warnings_reach_the_terminal_record(self) -> None:
        for warnings in (0, 3):
            _, answer = self.run_batch(log="ok\n", result={"succeeded": True, "total_warnings": warnings, "n": warnings})
            self.assertEqual(warnings, answer["total_warnings"])
            self.assertEqual(warnings, answer["terminal_record"]["warning_count"])
        _, answer = self.run_batch(log="ok\n", result={"succeeded": True, "outcome": "x"})
        self.assertNotIn("total_warnings", answer)
        self.assertNotIn("warning_count", answer["terminal_record"])

    def test_a_unity_that_cannot_start_is_never_reported_as_started(self) -> None:
        with self.assertRaises(ToolInvocationError) as raised:
            payload = {"action": "plain_batch_build", "project_root": str(self.root)}
            with mock.patch.object(orchestrator, "batch_lane_preflight_blocker", return_value=("batch", {})):
                orchestrator.run_batch_operation(
                    project_root=self.root, unity_app=self.root, command=[str(self.root / "no_such_unity")],
                    payload=payload, log_path=self.log, result_path=self.result, dry_run=False,
                    side_effect_mode="off", progress_stdout=False,
                )
        self.assertEqual("unity_batch_launch_failed", raised.exception.code)
        events = [json.loads(line) for line in Path(payload["progress_file"]).read_text(encoding="utf-8").splitlines()]
        phases = [event.get("phase") for event in events]
        self.assertIn("unity_batch_launch_failed", phases)
        self.assertNotIn("unity_batch_started", phases)
        self.assertEqual(1, sum(event["event"] == "batch_terminal_record" for event in events))


class ShaderErrorTests(BatchRunCase):
    def test_a_successful_build_names_its_broken_shader(self) -> None:
        log = f"{SHADER_ERROR}\n{SHADER_ERROR}\n{SHADER_ERROR.replace('Swell', 'Stock')}\n"
        code, answer = self.run_batch(log=log, result={"succeeded": True, "outcome": "batch_build_completed"})
        self.assertEqual(0, code)
        self.assertTrue(answer["succeeded"])
        self.assertEqual(2, answer["shader_error_count"])
        self.assertEqual(SHADER_ERROR, answer["first_shader_error"])
        summary = json.loads(Path(answer["summary_file"]).read_text(encoding="utf-8"))
        self.assertEqual(2, summary["terminal_record"]["shader_error_count"])

    def test_a_clean_build_reports_zero(self) -> None:
        _, answer = self.run_batch(log="Compiling shader \"Demo/Swell\"\n", result={"succeeded": True})
        self.assertEqual(("compiled", 0), (answer["shader_check"], answer["shader_error_count"]))
        self.assertNotIn("first_shader_error", answer)

    def test_reused_player_data_is_not_called_clean(self) -> None:
        _, answer = self.run_batch(log="Not rebuilding Data files -- no changes\n", result={"succeeded": True})
        self.assertEqual("skipped_player_data_unchanged", answer["shader_check"])
        self.assertNotIn("shader_error_count", answer)

    def test_a_failed_build_claims_nothing_about_shaders(self) -> None:
        _, answer = self.run_batch(log=SCRIPT_ERROR, exit_code=1)
        self.assertNotIn("shader_check", answer)
        self.assertNotIn("shader_error_count", answer)


class OutputArtifactTests(BatchRunCase):
    def test_an_old_player_is_marked_after_a_failed_build(self) -> None:
        inner = self.player / "Contents" / "Game"
        inner.parent.mkdir(parents=True)
        inner.write_text("old", encoding="utf-8")
        os.utime(inner, (1_000_000_000, 1_000_000_000))
        _, answer = self.run_batch(log=SCRIPT_ERROR, exit_code=1)
        artifact = answer["output_artifact"]
        self.assertTrue(artifact["exists"])
        self.assertFalse(artifact["produced_by_this_run"])
        self.assertEqual("2001-09-09T01:46:40Z", artifact["modified_utc"])

    def test_a_fresh_player_and_a_missing_one(self) -> None:
        _, answer = self.run_batch(log="ok\n", result={"succeeded": True}, files={self.player / "Game": "new"})
        self.assertTrue(answer["output_artifact"]["produced_by_this_run"])
        missing = reporting.describe_output_artifact(str(self.root / "none.apk"), build_succeeded=False)
        self.assertEqual((False, False), (missing["exists"], missing["produced_by_this_run"]))
        self.assertNotIn("modified_utc", missing)


class ProjectMethodTests(BatchRunCase):
    def run_method(self, **kwargs):
        return self.run_batch(action="batch_run_method", method="Demo.Checks.Run", **kwargs)

    def test_a_failing_method_returns_its_exit_code_and_matching_lines(self) -> None:
        code, answer = self.run_method(
            log="[Test] a: fine\n[Test] b: moved\nnoise\n", exit_code=1, log_pattern=r"^\[Test\]"
        )
        self.assertEqual(1, code)
        self.assertEqual("project_method_failed", answer["unity_outcome"])
        self.assertEqual("Project method exited with code 1.", answer["top_actionable_error"])
        self.assertEqual(["[Test] a: fine", "[Test] b: moved"], answer["matched_log_lines"])
        self.assertEqual(2, answer["matched_log_line_count"])
        self.assertNotIn("result_file", answer)

    def test_a_missing_method_is_named(self) -> None:
        line = "executeMethod class 'Demo.Checks' could not be found."
        _, answer = self.run_method(log=f"{line}\n", exit_code=1)
        self.assertEqual(line, answer["top_actionable_error"])

    def test_a_thrown_exception_is_named(self) -> None:
        log = "InvalidOperationException: boom\n  at Demo.Checks.Run ()\nexecuteMethod method Demo.Checks.Run threw exception.\n"
        _, answer = self.run_method(log=log, exit_code=1)
        self.assertEqual(
            "executeMethod method Demo.Checks.Run threw exception. InvalidOperationException: boom",
            answer["top_actionable_error"],
        )

    def test_script_errors_win_over_the_method(self) -> None:
        _, answer = self.run_method(log=f"{SCRIPT_ERROR}\n", exit_code=1)
        self.assertEqual("script_compile_failed", answer["unity_outcome"])
        self.assertEqual(SCRIPT_ERROR, answer["top_actionable_error"])

    def test_a_passing_method(self) -> None:
        code, answer = self.run_method(log="ok\n")
        self.assertEqual((0, "project_method_completed"), (code, answer["unity_outcome"]))

    def test_command_line_and_validation(self) -> None:
        parser = server_cli_parser.build_parser()
        base = ["batch-run-method", "--project-root", str(self.root), "--method"]
        with (
            mock.patch.object(server_cli_commands, "ensure_project_root", return_value=self.root),
            mock.patch.object(server_cli_commands, "detect_unity_app_path_for_project", return_value=self.root / "Unity.app"),
            mock.patch.object(server_cli_commands, "build_project_method_command", return_value=["unity"]) as build,
            mock.patch.object(server_cli_commands, "run_batch_operation") as run,
        ):
            server_cli_commands.cmd_batch_run_method(
                parser.parse_args([*base, "Demo.Checks.Run", "--method-arg=-fast", "--no-graphics", "--method-exits-editor"])
            )
            self.assertEqual(["-fast"], build.call_args.kwargs["method_args"])
            self.assertTrue(build.call_args.kwargs["no_graphics"])
            self.assertFalse(build.call_args.kwargs["quit_after"])
            self.assertEqual("batch_run_method", run.call_args.kwargs["payload"]["action"])
            for bad in ("Run", "Demo.Checks.Run -quit", "Demo..Run", ""):
                with self.assertRaises(ToolInvocationError) as raised:
                    server_cli_commands.cmd_batch_run_method(parser.parse_args([*base, bad]))
                self.assertEqual("invalid_method_name", raised.exception.code)
            with self.assertRaises(ToolInvocationError) as raised:
                server_cli_commands.cmd_batch_run_method(parser.parse_args([*base, "Demo.Checks.Run", "--log-pattern", "["]))
            self.assertEqual("invalid_log_pattern", raised.exception.code)


class NestedRepositoryTests(unittest.TestCase):
    def git(self, folder: Path, *args: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", "-C", str(folder), *args],
            check=True, capture_output=True, timeout=30,
        )

    def test_the_project_repository_is_scanned_and_named(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hub = Path(tmp).resolve()
            project = hub / "Games" / "Demo"
            (hub / "AIOutput").mkdir()
            project.mkdir(parents=True)
            self.git(hub, "init", "-q")
            self.git(project, "init", "-q")
            tracked = project / "Main.unity"
            tracked.write_text("a", encoding="utf-8")
            self.git(project, "add", "Main.unity")
            self.git(project, "commit", "-qm", "first")

            root = server_workspace_effects.resolve_side_effect_root(project)
            self.assertEqual(project, root)
            _, before = server_workspace_effects.capture_git_dirty_paths(root)
            tracked.write_text("b", encoding="utf-8")
            mode, after = server_workspace_effects.capture_git_dirty_paths(root)
            effects = server_workspace_effects.build_workspace_side_effects(
                workspace_root=root, before_dirty_paths=before, after_dirty_paths=after, mode=mode
            )
            self.assertEqual(["Main.unity"], effects["unexpected_new_dirty_paths"])
            self.assertEqual(str(project), effects["scanned_repository"])
            self.assertFalse(effects["untracked_scanned"])

            self.assertEqual(hub, server_workspace_effects.resolve_side_effect_root(hub / "Games"))
            self.assertEqual(hub, server_workspace_effects.resolve_side_effect_root(project, str(hub)))


class SharedLicenceVerdictTests(unittest.TestCase):
    def test_another_projects_path_is_hidden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mine, other = Path(tmp) / "Mine", Path(tmp) / "Secret"
            foreign = {
                "batchmode_supported": True,
                "batchmode_probe_log_path": str(server_license.default_license_probe_log_path(other)),
                "probe_completed_at": time.time() - 90,
                "source_evidence_detail": {"stdout": str(other), "stderr": "", "matched_text": "", "platform_kind": "x"},
            }
            shown = server_license.hide_foreign_probe_evidence(foreign, mine)
            self.assertNotIn("Secret", json.dumps(shown))
            self.assertEqual("shared_host_verdict", shown["batchmode_probe_basis"])
            self.assertGreaterEqual(shown["batchmode_probe_age_seconds"], 90)
            self.assertTrue(shown["batchmode_supported"])
            own = {"batchmode_probe_log_path": str(server_license.default_license_probe_log_path(mine))}
            self.assertIs(own, server_license.hide_foreign_probe_evidence(own, mine))


if __name__ == "__main__":
    unittest.main()
