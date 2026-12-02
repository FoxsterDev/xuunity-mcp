"""Editor input snapshot shutdown contract.

The snapshot is hashed and persisted on a thread-pool task. A Unity API call on
that path aborts the editor when Mono is torn down under it (batchmode
EditorApplication.Exit ended in exit 134 inside JsonUtility.ToJson), so the
background path stays pure .NET (test_editor_background_thread_contract.py) and
is cancelled before quit or domain unload.
"""

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_SOURCE = (
    REPO_ROOT
    / "packages"
    / "com.xuunity.light-mcp"
    / "Editor"
    / "Helpers"
    / "XUUnityLightMcpEditorInputSnapshot.cs"
)


def method_body(source: str, name: str) -> str:
    match = re.search(r"\bstatic\s+[\w<>\[\], .]+?\s" + re.escape(name) + r"\s*\(", source)
    if match is None:
        raise AssertionError(f"method {name} not found")
    start = source.index("{", match.end())
    depth = 0
    for index in range(start, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start : index + 1]
    raise AssertionError(f"method {name} has no closing brace")


class EditorInputSnapshotShutdownContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.source = SNAPSHOT_SOURCE.read_text(encoding="utf-8")

    def test_pending_build_is_stopped_before_quit_and_domain_unload(self) -> None:
        self.assertIn("EditorApplication.quitting += StopPendingBuild;", self.source)
        self.assertIn("AssemblyReloadEvents.beforeAssemblyReload += StopPendingBuild;", self.source)
        self.assertIn("AppDomain.CurrentDomain.DomainUnload += OnDomainUnload;", self.source)
        stop = method_body(self.source, "StopPendingBuild")
        self.assertIn("ShutdownSource.Cancel()", stop)
        self.assertRegex(stop, r"pending\.Wait\(ShutdownWaitMilliseconds\)")

    def test_task_run_carries_the_shutdown_token_and_build_honours_it(self) -> None:
        self.assertRegex(self.source, r"Task\.Run\(\(\) => Build\([^;]*\btoken\)\)")
        build = method_body(self.source, "Build")
        self.assertIn("CaptureSnapshot(projectRoot, basisUtc, cancellationToken)", build)
        self.assertGreaterEqual(build.count("cancellationToken.IsCancellationRequested"), 2)
        capture = method_body(self.source, "CaptureSnapshot")
        self.assertIn("cancellationToken.IsCancellationRequested", capture)


if __name__ == "__main__":
    unittest.main()
