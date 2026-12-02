"""Editor background-thread contract, package-wide.

Code that runs off the editor main thread must not call Unity APIs: Unity tears
down the scripting runtime under a still-running worker at quit and domain
reload, and a native call there aborts the editor (v0.3.92 fixed a batchmode
exit 134 inside JsonUtility.ToJson on a thread-pool task). Every background
entry point in the package is registered here with the methods it reaches, so a
new Task.Run, ThreadPool item or Thread fails this test until it is reviewed.
"""

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CSHARP_EDITOR_ROOT = REPO_ROOT / "packages" / "com.xuunity.light-mcp" / "Editor"

BACKGROUND_ENTRY_PATTERN = re.compile(
    r"Task\.Run\(|Task\.Factory\.StartNew\(|ThreadPool\.(?:Unsafe)?QueueUserWorkItem\(|new Thread\("
)

BACKGROUND_METHODS = {
    "XUUnityLightMcpEditorInputSnapshot.cs": (
        "Build",
        "CaptureSnapshot",
        "ToPersisted",
        "TryPersist",
        "ToJson",
        "Number",
        "StringArray",
        "ResolveInputRoots",
        "ReadLocalPackagePaths",
        "AddRoot",
        "EnumerateInputs",
        "HashFile",
        "MakeRelative",
    ),
    "XUUnityLightMcpBridgeTransportRuntime.cs": (
        "AcceptLoop",
        "ReadClientRequest",
        "WriteDirectError",
        "ClosePendingRequest",
        "SanitizeStateToken",
    ),
}

UNITY_API_MARKERS = (
    "UnityEngine",
    "UnityEditor",
    "JsonUtility",
    "EditorJsonUtility",
    "EditorApplication",
    "SessionState",
    "EditorPrefs",
    "PlayerPrefs",
    "AssetDatabase",
    "Debug.",
    "Application.",
)

OPEN_EXCEPTIONS = {
    ("XUUnityLightMcpBridgeTransportRuntime.cs", "ReadClientRequest"): (
        {"JsonUtility"},
        "open: TCP loopback requests are parsed on the thread pool; parse with "
        "XUUnityLightMcpLightJsonParser or hand the raw payload to the main-thread pump",
    ),
    ("XUUnityLightMcpBridgeTransportRuntime.cs", "WriteDirectError"): (
        {"JsonUtility"},
        "open: early transport errors are serialised on the thread pool; build them with "
        "LightJsonNode, as the editor input snapshot does",
    ),
}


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


def editor_sources() -> dict[str, str]:
    return {path.name: path.read_text(encoding="utf-8") for path in sorted(CSHARP_EDITOR_ROOT.rglob("*.cs"))}


class EditorBackgroundThreadContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.sources = editor_sources()
        self.assertTrue(self.sources, f"no C# sources found under {CSHARP_EDITOR_ROOT}")

    def test_every_background_entry_point_is_registered(self) -> None:
        with_entries = {name for name, text in self.sources.items() if BACKGROUND_ENTRY_PATTERN.search(text)}
        self.assertEqual(set(BACKGROUND_METHODS), with_entries)

    def test_background_methods_call_no_unity_api(self) -> None:
        offenders = []
        for file_name, methods in BACKGROUND_METHODS.items():
            source = self.sources[file_name]
            for method in methods:
                body = method_body(source, method)
                allowed = OPEN_EXCEPTIONS.get((file_name, method), (set(), ""))[0]
                for marker in UNITY_API_MARKERS:
                    if marker in body and marker not in allowed:
                        offenders.append(f"{file_name}:{method} uses {marker}")
        self.assertEqual([], offenders)

    def test_open_exceptions_are_still_needed(self) -> None:
        for (file_name, method), (markers, reason) in OPEN_EXCEPTIONS.items():
            self.assertIn(method, BACKGROUND_METHODS[file_name])
            self.assertTrue(reason.startswith("open: "))
            body = method_body(self.sources[file_name], method)
            for marker in markers:
                self.assertIn(marker, body, f"{file_name}:{method} no longer uses {marker}; drop the exception")


if __name__ == "__main__":
    unittest.main()
