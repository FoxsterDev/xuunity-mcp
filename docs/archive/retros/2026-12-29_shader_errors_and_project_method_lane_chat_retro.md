# XUUnity Light Unity MCP Chat Retro — shader errors reported as success, and no closed-Editor lane for a project method

Date: `2026-12-29`
Status: `fixed, unreleased: RG-87, RG-88 and RG-81..RG-86`
Lane: one interactive operator chat over two days, closed Editor, macOS, Unity `6000.3`, standalone macOS player. Helper `0.3.92`, project package `0.3.78`. The interactive bridge was not used.

Public twin of a host-private retro. Project and product names, local paths and run ids are left out. Follows `2026-12-27_long_batch_session_failure_reporting_chat_retro.md`.

## Status (2026-12-29, after v0.3.92, not released)

| Item | Status | What remains / next step |
| --- | --- | --- |
| RG-87 a player with a broken shader is reported as a successful build | fixed | A real build showed one more trap: Unity repeats no shader error when it reuses unchanged player data. That case reports `shader_check: skipped_player_data_unchanged` and no count. |
| RG-88 no closed-Editor lane for a project's own static method | fixed | `batch-run-method`. |
| RG-81, RG-83, RG-84, RG-85, RG-86 | fixed | See the changelog. |

## 1. Executive summary

The batch lane was dependable again: no transport, licensing or lock failure was found. The compact failure answer still names no reason, so the operator kept searching the raw log. That search also found two builds that ended with exit code 0 and `succeeded: true` while a shader had failed to compile.

## 2. Evidence base

- 63 retained run records, all read: 59 succeeded, 4 failed on C# errors.
- The session transcript: about 26 separate builds that failed on C# errors, 2 successful builds with a shader error in the raw log, 37 direct runs of a project test method.
- Source at `34b958c`.

Not covered: the bridge, the request journal and parallel requests. No failure was reproduced for this report. The records of the two shader cases were no longer available, so their `total_errors` is unknown.

## 3. Timeline

1. The project's checks live in one static method. The operator ran it by starting Unity with `-executeMethod`.
2. Two builds passed with a shader error. The operator saw it only after widening a log search.
3. Five failed builds were followed by checks of the previous player or of its old log.
4. The operator's build script was changed to stop on script and shader errors. The next four failures were not followed by such checks.

## 4. What worked well

- Exit codes matched the C# result every time.
- Median 14.9 s from start to summary, 7.8 s of it Unity's own build time.
- Complete result files for every successful run.

## 5. What worked poorly

**RG-87.** `XUUnityLightMcpBatchBuildCli.cs` sets `succeeded` from `BuildResult.Succeeded` alone. Unity can return that with a shader that did not compile. Nothing in the batch build looks for shader errors.

**RG-88.** `batch-editmode-tests` runs Test Framework tests only, and `project-action-invoke` needs a live Editor. A project with a plain static check method has no closed-Editor command, so such runs have no record, no timeout handling and no licence check.

**Seen again.** RG-81 and RG-85 in 4 of 4 failed runs; the full summary held the compiler error each time. RG-83 and RG-86 in all 63 runs. RG-84 led to checks of an old player four times. RG-82 was not re-tested.

## 6. What was not explicit enough

- `succeeded: true` does not cover shaders.
- The help text of `project-action-invoke` does not say that it needs an open Editor.

## 7. What the operator needed but did not have

An answer that replaces the raw-log search: first script error, first shader error, whether a result was written.

### The six questions

1. **Did Unity fail or the tool?** Unity rejected the scripts, and the tool passed on the right exit code. In the shader cases Unity itself reported success.
2. **Was there enough evidence?** Yes for scripts, only in the raw log. For shaders the compact answer gives no sign.
3. **What was missing?** The reason for a failure, and any mention of shaders.
4. **Which recovery step should have been obvious?** Stop after a failed build and do not test the player on disk.
5. **What cost the most reading?** The raw-log search after every build.
6. **What should be promoted?** RG-87, RG-88 and a higher priority for RG-81.

## 8. Scoring (1–10)

| Category | Score | Note |
| --- | --- | --- |
| Unity-side execution stability | 10 | No tool-caused failure found |
| Request journaling quality | n/a | Not exercised |
| Bridge health observability | n/a | Not exercised |
| Wrapper-to-operator clarity | 4 | The operator stopped reading the answer |
| Recovery guidance quality | 4 | Empty next action on every failure |
| Transport lifecycle transparency | 8 | Unchanged |
| End-to-end trustworthiness during churn | 6 | Success reported with a broken shader |
| Parallel request handling | n/a | Not exercised |
| Token efficiency of the default path | 8 | Small answer |
| Time-to-diagnosis | 7 | Fast, through the operator's own search |
| Validation workflow discipline | 7 | Script now stops on failure; test method outside the MCP |

## 9. Priority improvements

| ID | Priority | Change | Acceptance |
| --- | --- | --- | --- |
| RG-81 | P1 trust, first | As recorded. | Each script failure returns file, line and code. |
| RG-87 | P1 trust | Collect `Shader error in` lines from this run's log; add `shader_error_count` and `first_shader_error` to compact output. An option may turn them into a failure, off by default. | A fixture with one broken shader reports it; a clean project reports 0; an older log is never read. |
| RG-88 | P2 coverage | `batch-run-method --method Type.Method` with timeout, log, licence check and terminal record. | A method that exits 1 gives `succeeded: false` with its last log lines. |

## 10. Public-promotion recommendations

- **`docs/operations/SMOKE_TESTS.md`:** a build with one broken shader, next to the failing-script build.
- **`docs/operations/BUILD_AUTOMATION.md`:** what `succeeded` covers, and the order build, stop on failure, script and shader errors, then the player.
- **Wrapper help:** `project-action-invoke` needs an open Editor.

## 11. Final verdict

Fix the failure answer first (RG-81), then shaders (RG-87). The acceptance test for both is that an operator can delete the raw-log search. No new transport, queue or retry logic is justified by this session.
