# XUUnity Light Unity MCP Chat Retro — a long batch-build session: dependable builds, uninformative failures

Date: `2026-12-27`
Status: `fixed 2026-12-29, unreleased: RG-81..RG-86`
Lane: one interactive operator chat, closed Editor, macOS, Unity `6000.3`, standalone macOS player. Helper `0.3.92`, project package `0.3.78`. 131 `batch-build-player` calls with `--output compact --json-only`. The interactive bridge was not used.

Public twin of a host-private retro. Project and product names, local paths and run ids are left out.

## Status (2026-12-29, after v0.3.92, not released)

| Item | Status | What remains / next step |
| --- | --- | --- |
| RG-81 script errors missing from the compact failure answer | fixed | Fill `top_actionable_error` and `unity_outcome: script_compile_failed` from this run's log. |
| RG-82 `--json-only` stdout is not JSON when Unity aborts | fixed | Keep the Unity child's stdout out of the JSON stream. |
| RG-83 side-effect scan skips a project that is its own repository | fixed | Start the root search at the project; say that untracked files are not scanned. |
| RG-84 a leftover player from an earlier build is not mentioned | fixed | `output_artifact` with `produced_by_this_run`. |
| RG-85 `result_file` names a file that was not written | fixed | `result_file_written`. |
| RG-86 licence evidence shows another project's local path | fixed | Report cache age and basis without a foreign path. |

## 1. Executive summary

**126 of 131 builds succeeded, and the 5 failures were ordinary C# errors in the project.** No transport, licensing or lock failure was found in the calls examined. Exit codes were right every time.

**The failure answer is the weak point.** On a script error the compact payload says `unity_outcome: unknown`, gives no reason, and stdout is not parseable JSON. The operator had wrapped every call in a `grep` of the raw log, which hid the gap for the whole session.

## 2. Evidence base

- Tool calls and results of the session, counted once per call: 131 with a visible exit status, 126 × 0 and 5 × 1.
- One failure reproduced on purpose with a single undefined name in a temporary script. Stdout, summary, progress file and raw log were read in full.
- Source at `v0.3.92`: `server_batch_reporting.py`, `server_batch_lanes.py`, `server_artifact_registry.py`, `server_workspace_effects.py`, `server_health.py`.
- Retained result files: median 15 s from start to result file, range 10 to 67 s, on a machine under changing load.

Not covered: the bridge, the request journal and parallel requests. Per-build records were pruned during the session, so the transcript is the only complete list.

## 3. Timeline

1. Every build used the same wrapper: compact batch build, print the exit code, `grep` the raw log for `error CS`.
2. Five builds failed over about five hours. The operator read file, line and code from the `grep`, never from the MCP answer.
3. After at least three of them the operator's script did not stop. It ran checks or captures on the previous player and printed results for an old build under the compiler error.
4. The failure was reproduced at the end to see what the MCP says without the operator's `grep`.

## 4. What worked well

- The plain batch lane with a closed Editor: one command per build, no recovery, no stale lock.
- `result_file` on success: outcome, duration, size, scenes, error and warning counts.
- The terminal record, which joins run, result and summary.
- About 1.4 KB of answer per successful build.

## 5. What worked poorly

**RG-81.** Unity stops before the build method runs, so there is no result file and the outcome falls back to `unknown`. The full summary keeps the last 600 characters of the log in `log_excerpt_hint`. In the reproduction that window contained the CS0103 line only because the shutdown output was short. Compact output drops the field, and `top_actionable_error` stays empty. `compile_error_lines_from_log` in `server_health.py` already extracts and de-duplicates such lines for the recovery path.

**RG-82.** `run_subprocess_with_progress` starts Unity with an inherited stdout. Unity prints "Aborting batchmode due to failure" there, ahead of the JSON payload. `--json-only` promises only the final JSON.

**RG-83.** `resolve_workspace_root` begins at the project's parent directory. When the project is a nested repository inside a workspace, the scan covers the workspace and never the project. It also passes `--untracked-files=no`. The summary still says `mode: git`, `new_dirty_count: 0`.

**RG-84.** A failed build leaves the earlier player at the output path. The operator's script ignored the exit code and tested that player, which is an operator error. Nothing in the payload warned about it.

**RG-85.** `result_payload_present` is computed but absent from compact output, so `result_file` can point at nothing.

**RG-86.** The licence verdict is cached per Unity version. Its probe log path can belong to a different project on the same machine and is copied into this project's summaries.

## 6. What was not explicit enough

- The fields that compact output leaves out.
- The meaning of `unknown`: for a batch build it usually means Unity stopped before the build method ran.
- The coverage of the side-effect scan.
- Build duration, which is only in the result file.

## 7. What the operator needed but did not have

One failure answer: *script errors; first error with file, line and code; no result file written; an earlier player is still at the output path.*

### The six questions

1. **Did Unity fail or the tool?** Unity rejected the scripts. The tool's exit code was right, its explanation was missing.
2. **Was any request lost?** No sign of it. The journal was not used by this lane.
3. **Could the operator tell what to do next?** Only from the raw log.
4. **What cost the most reading?** Raw-log checks after each build, needed only because of RG-81.
5. **What should be automatic?** Extracting the first compiler error and marking a leftover player.
6. **What should stay manual?** Judging the built player. A green build says nothing about how it looks or moves.

## 8. Scoring (1–10)

| Category | Score | Note |
| --- | --- | --- |
| Unity-side execution stability | 10 | No tool-caused failure in 131 builds |
| Request journaling quality | n/a | Not exercised |
| Bridge health observability | n/a | Not exercised |
| Wrapper-to-operator clarity | 5 | Clear on success, silent on failure |
| Recovery guidance quality | 4 | Empty next action on a script error |
| Transport lifecycle transparency | 8 | Phases and terminal record present |
| End-to-end trustworthiness during churn | 8 | Right exit codes; leftover player not flagged |
| Parallel request handling | n/a | Not exercised |
| Token efficiency of the default path | 8 | Small answer, repeated paths |
| Time-to-diagnosis | 7 | Fast, through the operator's own `grep` |
| Validation workflow discipline | 5 | Player checks after each build, but the script did not stop on a failed one |

## 9. Priority improvements

| ID | Priority | Change | Acceptance |
| --- | --- | --- | --- |
| RG-81 | P1 trust | Without a result file, pass this run's log to `compile_error_lines_from_log`; set `top_actionable_error`, `compile_error_count`, `unity_outcome: script_compile_failed`. | A repeated CS0103 appears once; licensing noise and an older log give nothing; a real `BuildReport` failure is unchanged. |
| RG-82 | P1 contract | With `--json-only`, send the child's stdout to stderr or to a sidecar file. | Stdout of a failed build parses as one JSON object. |
| RG-83 | P1 trust | Search for the repository from the project directory upwards; add `scanned_repository` and `untracked_scanned: false`. | Fixture with a nested repository reports a changed tracked file in it. |
| RG-84 | P2 safety | `output_artifact: {exists, modified_utc, produced_by_this_run}`. | A failed build over an older player gives `produced_by_this_run: false`. |
| RG-85 | P2 clarity | `result_file_written` in compact output and the terminal record. | False on a script error, true on success. |
| RG-86 | P3 privacy | Replace the foreign probe log path with cache age and basis. | No path outside the project or helper store in a summary. |

## 10. Public-promotion recommendations

- **README and `docs/agents/AGENT_WORKFLOWS.md`:** a closed-Editor recipe for many builds. Check the exit code, stop on failure, read the first error, then run the player.
- **`docs/operations/BUILD_AUTOMATION.md`:** state what the side-effect scan covers and what it does not.
- **`docs/operations/SMOKE_TESTS.md`:** add a failing-script build. Order: failing script, parse stdout, check the first error, fix, build, check `produced_by_this_run`.
- **Request summary surfaces:** the same `top_actionable_error` rule for `batch-compile` and `batch-build-player`.

## 11. Final verdict

Keep the lane as it is and repair its failure answer. RG-81 and RG-82 come first, because they fail exactly when an automated operator depends on the answer. RG-83 follows, because it reports a check that did not happen. No new transport, queue or retry logic is justified by this session.
