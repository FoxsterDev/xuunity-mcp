# Changelog

## Unreleased

## 0.3.93

Release tag: `v0.3.93`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.93
```

A batch run that stopped on C# compile errors ended as `unknown` with no
reason, and the editor-open compile preflight could refuse a project for errors
in a build target the editor was not going to open. Failed batch runs now name
the first compile error, report shader errors and stale build outputs, and the
preflight compiles only the active build target. A new `batch-run-method` runs
one static editor method of a closed project with the same checks as the other
batch helpers.

### Changed

- Released `v0.3.93` package metadata, server metadata, package manifests, and Git UPM examples.
- Only the host server, its tests and the docs changed; the Unity package (C#)
  is the same as in `v0.3.92`.

### Added

- `batch-run-method --method Namespace.Type.Method` runs one static editor
  method of the project in a closed-Editor batch process, with the same
  licence check, lock handling, timeout, log, side-effect scan and terminal
  record as the other batch helpers. `--method-arg` passes arguments,
  `--log-pattern` returns matching log lines, and `--method-exits-editor`
  leaves out `-quit` for methods that call `EditorApplication.Exit` themselves.
  A missing method, an exception and a non-zero exit code each give a
  `top_actionable_error`.
- `batch-build-player` reports shader errors, which Unity does not count as a
  failed build: `shader_check`, `shader_error_count` and `first_shader_error`.
  `succeeded` is unchanged. When Unity reuses unchanged player data it repeats
  no shader error, so the answer then says `skipped_player_data_unchanged`
  instead of `0`.
- Build summaries carry `output_artifact` (`path`, `exists`, `modified_utc`,
  `produced_by_this_run`), so an old player left at the output path by a failed
  build is not taken for the new one.

### Fixed

- A batch run that stopped on C# errors ended as `unity_outcome: unknown` with
  no reason in the compact answer. It now ends as `script_compile_failed` with
  the first compiler line in `top_actionable_error` and `first_compile_error`,
  plus `compile_error_count`. Only the log written by this run is read.
- Unity's own text (`Aborting batchmode ...`) could reach stdout before the
  JSON answer. The child's stdout now goes to stderr.
- `result_file` could name a file that was never written, and a result left by
  an earlier run at a custom `--result-file` was read as this run's. Answers
  now carry `result_file_written`, and an unchanged older file is ignored.
- The side-effect scan started at the project's parent folder, so a project
  that is its own nested repository was never scanned while the answer said 0
  new files. The scan now uses the repository that tracks the project and
  reports `scanned_repository` and `untracked_scanned`.
- A licence verdict shared between projects carried the other project's probe
  log path. It now carries `batchmode_probe_basis` and
  `batchmode_probe_age_seconds` instead.
- `unity_batch_started` was emitted before the process existed. It now follows
  a successful start and has a `process_id`; a Unity that cannot be started
  ends as `unity_batch_launch_failed` with one terminal record.
- The terminal record of a build had no `warning_count`; it now uses the build
  report's `total_warnings`.
- The `ensure-ready --open-editor` compile preflight compiled every target of
  the build-config matrix from the project's active target, so a project could
  be refused with `editor_open_refused_compile_red` on errors the GUI open never
  hits: a batch compile for a non-active target can evaluate precompiled plugin
  define constraints for the active target and fail with CS0234/CS0246. The
  preflight now compiles only the active target, read from
  `Library/XUUnityLightMcp/state/capabilities_report.json`
  (`active_build_target`), and reports it as `compile_probe_target` with
  `compile_probe_target_source` (`capabilities_report` or `none`). Android and
  iOS run through the build-config matrix with `--target`; other targets, and
  projects without a build config, run `batch-compile --target <active>`
  (`compile_probe_lane=batch_compile_active_target`). Without a readable report
  the preflight keeps the full matrix and the host standalone fallback.
- `recover-editor-session` ran the same full build-config matrix for its
  compile probe (`--force-compile-probe`, or a diagnosed compile block) and could
  block the reopen with `compile_red_after_batch_restore` on that false red; a
  project without a build config was also reported red. It now runs the same
  active-target probe as the preflight and reports `compile_probe_target`,
  `compile_probe_target_source`, `compile_probe_lane` and, on the fallback,
  `compile_probe_fallback_reason`.

## 0.3.92

Release tag: `v0.3.92`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.92
```

Batch scripts that compile a project and then call `EditorApplication.Exit`
could end with exit code 134 even though the compile had passed, so CI and
multi-project checks reported failures that were not there. This release stops
the package's background snapshot task from calling Unity while the editor
shuts down or reloads scripts.

### Changed

- Released `v0.3.92` package metadata, server metadata, package manifests, and Git UPM examples.
- Only the Unity package (C#) changed; the host server logic is the same as in
  `v0.3.91`.

### Fixed

- A batchmode run that ended with `EditorApplication.Exit` could abort with
  exit code 134 after its work had succeeded, so a passing compile check was
  reported as failed. The log showed `Fatal Error! GetManagerFromContext:
  pointer to object of manager 'MonoManager' is NULL` right after `Cleanup
  mono`. The package hashes compiled editor inputs on a background task after
  each domain load and compilation, and that task wrote its
  `Library/XUUnityLightMcp/state/editor_input_snapshot.json` with
  `JsonUtility.ToJson`, a Unity API, while Unity was tearing down the scripting
  runtime. The task now serialises the file in plain .NET, and it is cancelled
  and awaited (up to 2 s) on `EditorApplication.quitting`,
  `AssemblyReloadEvents.beforeAssemblyReload` and domain unload, so it no longer
  touches Unity during quit or reload. The file format is unchanged. EditMode
  tests cover the new serialiser and a cancelled build, and a host contract
  test keeps Unity APIs out of the background path.

## 0.3.91

Release tag: `v0.3.91`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.91
```

Several answers sent agents the wrong way. A scenario click that hit a disabled
button, or that changed nothing on screen, was reported as an infrastructure
problem instead of a failed precondition. A misspelled UI selector key was
silently ignored. An editor stuck on the "Enter Safe Mode?" dialog was reported
only after the whole readiness timeout. Console lines could carry session
tokens and arbitrarily long payloads. `unity_sdk_dependency_verify` opened an
editor and matched versions by substring. Closing an editor took a shell
command. This release fixes those answers, adds `unity_editor_quit`, and lets
only one test run use Unity on a machine at a time.

### Changed

- Released `v0.3.91` package metadata, server metadata, package manifests, and Git UPM examples.
- Behaviour that callers can notice: an unknown selector key now fails with
  `unknown_selector_key`; console lines are capped at 2048 bytes and token-like
  values are redacted by default (`maxItemBytes: -1` keeps a full line);
  `unity_sdk_dependency_verify` returns a tool error on a version mismatch and
  its CLI exits with code 1; the generated diff guard fails when an allowlisted
  Unity template lost baseline lines (`templateMarkerGuard: false` turns it
  off); the first editor open after a package upgrade on a project that has
  compiled before runs a batch compile first. The server now lists 82 tools.
- The Unity package (C#) is unchanged from `v0.3.90`; every change is in the
  host server and the test scripts.

### Added

- `unity_editor_quit` closes a project's editor and verifies the process exit
  from MCP (RG-63). It runs the existing `request-editor-quit` and
  `verify-editor-closed` host helpers and returns `closeout_classification`
  (`quit_ack_and_process_exit_verified` on success), so an MCP-only agent no
  longer has to find the launcher and drop to a shell. `approve: true` is
  required because the quit discards unsaved scene and prefab changes. The tool
  refuses with `editor_quit_refused_editor_busy` while the editor is in Play
  Mode, running tests or executing an operation unless `allowWhileBusy: true`,
  and it never force-terminates a process. The batch editor-conflict details and
  the `ensure-ready` summary name the MCP tool for their next action in
  `recommended_recovery_tool`.

- `scripts/testing/run_package_selftests.sh <unity> <project> [--filter X]`
  runs the package's own tests in a closed project. It adds the Test Framework
  and the package's `testables` entry, takes the host Unity slot, passes its
  own `-logFile`, and stops the editor with `results_not_written_within_bound`
  when no results file appears within `--bound-seconds`.

### Fixed

- A scenario whose required `ui_click` was refused before delivery now ends
  `failed` / `precondition` for every refusal that proves the target's state
  after a complete search (RG-60): `ui_target_not_interactable`,
  `ui_target_not_pointer_targetable`, `ui_target_has_no_click_handler`,
  `ui_target_does_not_block_raycasts` and `selector_ambiguous` join
  `ui_node_not_found` and `ui_target_not_visible`. A truncated search and
  refusals that prove nothing about the target stay `inconclusive`.
- A scenario `ui_click`, optional or required, that was delivered but did not
  produce the expected state change now ends `failed` / `precondition` instead
  of `inconclusive`. A click whose delivery is unproven, or one made while the
  Play Mode loop was throttled or unsampled, stays `inconclusive`.
- `unity_console_grep` without `includeStackTraces` now also drops Unity
  managed frames of nested and compiler-generated types (RG-61): async state
  machines (`Type/<Method>d__N:MoveNext ()`), generic runners that carry such a
  type argument, and closure classes (`` Type/<>c__DisplayClassN`1<T>:<M>b__N_0 ``).
  The frame pattern did not accept `/` in a type name, so up to half of a
  result could be frames.
- `unity_console_grep` and `unity_console_tail` no longer return token-like
  values verbatim (RG-70). Bearer and Basic credentials, JWTs, and the values
  of `token`, `secret`, `password`, `api-key`, `authorization`, `cookie` and
  `credential` keys come back as `[REDACTED]` in messages, stack traces and
  context lines, for both `source` values and for the CLI commands;
  `redacted_secret_count` reports how many. The log file is not changed. A
  key counts only when the secret word ends it (optionally followed by `s`,
  `id`, `key`, `value`, `hash` or `secret`), so `tokenCount` and type names are
  left alone, and an assembly's `PublicKeyToken` is never redacted.
- One returned console line is capped at 2048 bytes by default (RG-70). A
  longer line is cut and carries `message_bytes_before_cap`;
  `items_truncated_for_item_cap` counts them. The new `maxItemBytes`
  (`--max-item-bytes`) raises the cap, and `-1` or `maxPayloadBytes: -1`
  returns full lines.
- `unity_sdk_dependency_verify` no longer opens or activates an editor (RG-56).
  Every expectation kind is a file read, so the tool and
  `request-sdk-dependency-verify` now run on the host and work with the editor
  closed, open or busy. The result is small (`validation_evidence:
  host_file_read`, `editor_required: false`) and a failed check sets `isError`
  (CLI exit code 1). The `unity.sdk.dependency.verify` bridge operation stays in
  the package for older hosts.
- `android_resolver_package` and `gradle_dependency` expectations compare
  versions (RG-57). A `group:artifact[:version]` value is parsed, the found
  version is returned in `actual_version`, and a different version fails;
  `13.0` used to pass against `13.0.1` as a substring. `version` and
  `minVersion` apply to these kinds as they do to `podfile_lock_pod`. A value
  that is not a coordinate keeps the plain contains check.
- `unity_sdk_generated_diff_guard` fails when a changed Unity Gradle template
  lost lines the baseline had, even when the path is on
  `expectedChangedAllowlist` (RG-55). For `*Template.gradle` and
  `*Template.properties` it checks every `**PLACEHOLDER**` token and the
  `namespace`, `ndkPath` and `ndkVersion` statements of the baseline, lists the
  missing ones in `template_markers_dropped`, and recommends
  `restore_dropped_unity_template_lines_then_rerun_guard`. An allowlisted
  template that lost those lines used to pass unless the caller supplied
  `requiredMarkersAfter`. `templateMarkerGuard: false` turns the check off.
- An Android `unity_edm4u_resolve` result names the tools that prove it
  (RG-54). `next_tools` lists `unity_sdk_generated_diff_guard` and
  `unity_sdk_android_resolve` with `projectRoot` and the tracked generated paths
  filled from the files present in the project (`mainTemplate.gradle`,
  `AndroidResolverDependencies.xml`, `settingsTemplate.gradle`,
  `gradleTemplate.properties`), and `recommended_next_tool` names the guard. The
  result used to carry only the prose action
  `verify_resolver_output_freshness_and_generated_diff`. The tool description
  points at the typed lane for rollout proof.
- An unknown UI selector key is refused instead of being ignored (RG-62).
  `unity_ui_query`, `unity_ui_click`, `unity_ui_exists`, `unity_ui_get_text`,
  `unity_ui_get_bounds` and scenario UI steps (`steps` and `cleanupSteps`, MCP
  and CLI) return `unknown_selector_key` before anything reaches Unity, naming
  the key, the closest valid keys and the full key list. `nameContains` used to
  be dropped silently and the query returned unrelated nodes. The five tools now
  declare the selector keys in their schema, as scenario steps already did.
- A scenario `ui_click` step without `interactionId` takes its `stepId`
  (RG-72). The direct `unity_ui_click` tool never needed the id, so a scenario
  copied from direct calls failed validation with `missing_interaction_id`. The
  host fills it for `steps` and `cleanupSteps` on the MCP and CLI paths; a step
  with neither id is still refused by the package.
- A disabled bridge on a closed project whose manifest already declares the
  package now recommends `open_editor_or_ensure_ready` (RG-66).
  `ensure-ready --open-editor` enables the bridge itself, so the earlier
  `enable_bridge_and_retry` advice sent agents through setup-plan, setup-apply
  and a reopen for nothing. Setup is still recommended when the package is not
  declared. Discovery reports `light_mcp_package_declared`.
- The `bridge_disabled` error itself now gives the same advice as the status
  fields. A request to a project whose bridge is disabled, and `ensure-ready`
  without `--open-editor`, still told the agent to run setup-plan and
  setup-apply when the package was declared, so `unity_status_summary` carried
  `open_editor_or_ensure_ready` at the top and the setup recipe in its `error`.
  With the package declared the error now names `ensure-ready --open-editor`
  and `recommended_next_action: open_editor_or_ensure_ready`.
- `unity_project_refresh` no longer attaches a `stale_risk` Play Mode caveat
  after an ordinary domain reload (RG-71). When the bridge identity changed
  during settle but the editor process is the same and the host observed Edit
  Mode after the reload, `playmode_state_after_settle_trust_class` is
  `expected_domain_reload` with no follow-up action, as the test tools already
  report. A different editor pid, an unknown pid, a relaunch or a settled Play
  Mode state keeps `stale_risk`. The settle transition records
  `previous_editor_pid` and `current_editor_pid`.
- The readiness error for an editor that was not opened by the host no longer
  reports `editor_start_time_unknown` when the process can be read. The host
  reads the editor's start time (`ps -o lstart=` on macOS and Linux,
  `Get-Process` through PowerShell on Windows and WSL, each with a timeout),
  compares it with the manifest's modification time, and reports
  `attachment_pending_basis: process_start_time` with
  `editor_process_started_at_utc`. `editor_start_time_unknown` remains only
  when that read fails.
- `ensure-ready` reports an editor that was already blocked on the startup
  dialog before the call began. The wait only read log lines written during
  the wait, so an editor that had gone quiet earlier waited out the full
  timeout and pointed at `status_summary` through `stronger_diagnosis`. The
  wait now checks the same fingerprint as `status_summary` on its first pass
  and again at the deadline, and raises `editor_startup_modal_blocked` with the
  compiler lines, `recovery_steps` and the recovery command;
  `startup_modal_block_observed` says `before_wait`, `during_wait` or
  `at_deadline`. A log last written before the live editor process started is
  ignored, so a relaunch after a blocked session is not misread.
- An editor that reached the startup dialog shortly before `ensure-ready`
  began, so its log had not yet been quiet for the 20 seconds the fingerprint
  needs, is now reported once the log turns quiet instead of at the deadline.
  The wait repeated the fingerprint check only on its first pass, and a blocked
  editor writes nothing new, so such an editor waited out the full timeout. The
  wait now repeats the check every 5 seconds while the bridge is not attached
  and reports `startup_modal_block_observed: during_wait`. On a live editor
  stopped by a compile error it answered in 23 seconds instead of 122.
- The closed-editor compile preflight covers the first open after a package
  upgrade. With no input snapshot yet, the last compile outcome is unknown, so
  `ensure-ready --open-editor` and `recover-editor-session` now run the batch
  compile probe once (`input_snapshot_missing_compile_outcome_unknown`) when
  the project has compiled before (`Library/ScriptAssemblies` exists); a red
  probe refuses the open as before. A project that never compiled still opens
  without a probe.
- A red batch probe is remembered. Unity loads no domain on red code, so the
  editor never refreshed the snapshot and every reopen probed again. The host
  now writes the snapshot itself at the same path and schema
  (`compile_outcome: failed`, `trigger: host_batch_probe`, with the compiler
  lines), and the next open on unchanged inputs refuses with
  `compile_red_recorded_by_host_probe_inputs_unchanged` without a new probe.
  Any edit, and any file edited while the probe ran, runs the probe again.
- An `inconclusive` compile preflight says why its probe did not run:
  `compile_probe_error_code` and `compile_probe_error_message` carry the batch
  lane's refusal, for example `licensing_busy` while another editor is live on
  the host.
- `scripts/testing/run_unity_version_matrix.sh` no longer leaves an orphan
  editor when it is stopped. Every long step runs under an interruptible wait,
  and on INT, TERM or HUP the run ends the processes it started (the children
  it tracked with their start time, the Unity processes whose command line
  names this run's projects directory, and their descendants; the shared
  licensing client is left alone), writes `stopped` for the current row and
  saves `stop_cleanup.json`.
- The test runners share a host-wide Unity slot. The new
  `scripts/testing/unity_run_guard.py` keeps an advisory lock under the neutral
  install's state directory (pid, owner, start time, command). The version
  matrix and `run_consumer_rollout.py execute` take it and refuse with the
  holder's details while another live run holds it (`unity_slot_busy`); a lock
  whose holder exited or whose pid was reused is taken over. The MCP tools do
  not take the lock.
- A `-batchmode -runTests` process in a project without the Test Framework is
  named instead of looking like a silent wait. On Unity 6000.x a project made
  by `-createProject` has no `com.unity.test-framework`, so the editor loads
  and never starts a test. `status_summary` now reports `cli_test_progress`
  with `status: test_framework_missing` and
  `recommended_recovery_tool: unity_package_install_test_framework` when such a
  process is live and neither the manifest nor the lock names the package.

### Validation

- Host Python suite on macOS: 1604 tests, all passed, 18 platform skips.
- Offline checks on Windows and Ubuntu in CI passed on the merged commit, with
  the site UI and discovery checks.
- Package self-tests in clean generated projects, package from local source,
  macOS, on Unity 2021.3.58f1, 2022.3.62f3, 6000.0.58f2, 6000.1.13f1,
  6000.2.14f1, 6000.3.23f1, 6000.4.4f1, 6000.5.10f1 and 6000.6.0b3: EditMode
  core 240/240, TextMeshPro 6/6, uGUI 79/79, PlayMode uGUI 22 passed and
  6 skipped, PlayMode core 6/6 on every version. The matrix ran from the
  branch before its final host-side fixes; the package did not change.
- Stopping the version matrix with SIGTERM left no Unity process, wrote a
  `stopped` row and released the Unity slot; a second runner started during a
  matrix run was refused with `unity_slot_busy`.
- Live checks in a generated project on Unity 6000.0.58f2:
  - `unity_editor_quit` refused without `approve`, refused in Play Mode with
    `editor_quit_refused_editor_busy`, and with approval returned
    `quit_ack_and_process_exit_verified`.
  - Scenario verdicts: a click on a disabled or missing button and a delivered
    click that changed nothing, required or optional, ended `failed` /
    `precondition`; optional clicks on hidden or missing buttons ended
    `skipped_optional_absent`; a click step without `interactionId` reported
    its `stepId`.
  - An unknown selector key was refused on `unity_ui_query` and in scenario
    validation before anything reached Unity.
  - `unity_project_refresh` after a script edit reported
    `expected_domain_reload` with the same editor process.
  - A closed project that declares the package recommended
    `open_editor_or_ensure_ready` in every field.
  - With red code and no input snapshot, `ensure-ready --open-editor` ran the
    batch probe and refused the open; the next open refused without a probe.
  - An editor already on the Safe Mode dialog was reported in 1 second
    (`before_wait`); one that reached it just before the call was reported in
    24 seconds (`during_wait`) instead of at the 120-second deadline.
- `scripts/testing/run_package_selftests.sh` on Unity 6000.5.10f1: 7 of 7
  EditMode tests passed.

### Known limitations

- `Unity Package CI` remains waived (no runner Unity license); the local
  licensed runs above are the package evidence.
- Live Unity runs were on macOS only. The process start time read through
  PowerShell, the Unity slot lock and the cleanup of tracked processes run on
  Windows and Linux only in CI offline tests with stubs.
- Play Mode liveness needs one 2-second sample after entering Play Mode. A
  click within that window reads `playmode_liveness_unproven`, and a click
  that changed nothing then stays `inconclusive` instead of `precondition`.
- Live acceptance on real game projects, long Play Mode runs and scenarios that
  need a live backend were not rerun for this release.

## 0.3.90

Release tag: `v0.3.90`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.90
```

A batch-mode Unity process that was killed or crashed left a `healthy` bridge
state, and the host read it as a live non-main owner, so requests to the real
editor were refused until someone deleted the file. The readiness timeout for an
editor whose bridge had not attached said to restart while setup said to poll.
Running the version matrix from a branch replaced the host's shared MCP install,
and on Unity 6000.x the matrix never compiled the uGUI self-tests. This release
makes dead batch writers read as gone, aligns the readiness guidance, and keeps
the matrix off the host install while testing uGUI on every Unity line.

### Fixed

- A bridge state left by a batch process that died without quitting (SIGKILL,
  crash) no longer reads as a live non-main owner (RG-19 residual). Discovery
  sets `bridge_state_writer_exited` and treats the file as stale state, so a
  live main editor is routed normally and an empty project reads
  `stale_bridge_state` instead of `bridge_owned_by_non_main_process`. The
  health views report `process_exited` for a dead batch writer and
  `editor_not_running` for any other dead writer, with the file's value kept as
  `recorded_health_status`. A batch writer pid that is alive but no longer a
  Unity process for this project (a reused pid) counts as exited too
  (`bridge_state_writer_pid_reused`); without process visibility the host
  does not claim it.
- The `editor_not_ready_bridge_not_attached` readiness timeout no longer
  contradicts setup's guidance (RG-04, F-8 item 4). It says to poll first and to
  restart only once import has settled without attachment, carries the same
  `restart_criterion` as setup, and sets `attachment_pending_predates_install`
  (with `attachment_pending_basis`) when the host-opened editor predates the
  manifest change, adding the focus or Assets > Refresh hint.
- The recovered Play Mode completion's no-duplicate check is a named predicate
  with an EditMode test (RG-04 F-6). An end-to-end EditMode test drives
  `TryWritePendingCompletedResponse` under a thread-local project root override
  (`ProjectRootPathOverrideForCurrentThread`), so it never touches the live
  active-test-run file, and checks one `request_completed` per request.
- `scripts/testing/run_unity_version_matrix.sh` no longer installs the checkout
  into the host's neutral MCP install and Claude/Codex delegate installs. A
  matrix run used to repoint the shared install (`.source_root`) at the branch
  under test, so every MCP session started afterwards ran that branch. The run
  now installs into `<run>/host-install`; `--use-host-install` opts back in.
- The version matrix now runs the `EditModeUgui` self-tests on 6000.x. Projects
  created there by `-createProject` have no uGUI, so that assembly never
  compiled and its tests silently did not run. The matrix adds the `ugui` lane
  packages to each created project through the new
  `scaffold_unity_ci_project.py --add-ugui-to-existing`; `--no-ugui` skips it.
- The package self-test `Render_AcceptsAnIntentionallyBlankPrefabAsAnArtifact`
  no longer fails under `-nographics`. Without a graphics device the capture is
  not transparent, so the test checked pixels it could not get; it now checks
  the artifact contract there and the pixels only when a device is present, as
  the other render tests do.

### Added

- `unity_prefab_snapshot` with `includeFullPayload: true` returns
  `component_type_full_names`: one row per node (`node_id`, `path`) with the
  namespace-qualified type of each entry of that node's `components`, in the
  same order, so two components that share a short name can be told apart
  before a `componentType` edit (RG-48). The rows sit beside `nodes`, not in
  them: Unity's JSON writer cannot omit an empty per-node field, and the node
  type is shared with scene snapshots and UI queries. The default snapshot is
  byte-for-byte unchanged.

### Changed

- Released `v0.3.90` package metadata, server metadata, package manifests, and Git UPM examples.

### Validation

- Host Python suite: 1508 tests ran, 1490 passed, 18 platform skips.
- Package self-tests in clean generated projects, package from local source,
  macOS, on Unity 2021.3.58f1, 2022.3.62f3, 6000.0.58f2, 6000.1.13f1,
  6000.2.14f1, 6000.3.23f1, 6000.4.4f1, 6000.5.10f1 and 6000.6.0b3: EditMode
  core 240/240, TextMeshPro 6/6, uGUI 79/79, PlayMode uGUI 22 passed and
  6 skipped, PlayMode core 6/6 on every version. uGUI now runs on 6000.x.
- The matrix ran with its new per-run install sandbox; the host's shared MCP
  install was byte-identical before and after.
- Live kill -9 of a batch Play Mode run on Unity 6000.0: the host reported
  `process_exited` and `stale_state` while the file still said `healthy`.

### Known limitations

- `Unity Package CI` remains waived (no runner Unity license); the local
  licensed runs above are the package evidence.
- Live Unity runs were on macOS only. The new Windows and Linux launcher
  scenarios run in CI, not on a live editor.
- The reused-pid rule needs process visibility; without it a reused batch
  writer pid is not reclassified.
- Prefab snapshot nodes keep short type names; full names are in the separate
  `component_type_full_names` rows.

## 0.3.89

Release tag: `v0.3.89`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.89
```

When the Unity path appeared in a command line, `license-capabilities` counted its
own probe as a running editor and refused with `licensing_busy`. Logs and payloads
cost more than they had to: a console grep returned stack frames as matches, an
offline `unity_status_summary` was about 23 KB, and a fully qualified component
type made a prefab edit roll back. A scenario run that had been dispatched could
read as "not submitted", a Play Mode test run interrupted by its own domain reload
looked abandoned, and a player build looked like a hung editor. This release makes
the probes, the journal and the compact results say what actually happened.

### Fixed

- `license-capabilities --unity-app <path to the Unity executable>` no longer
  refuses with `licensing_busy` when no editor is open. The process scan
  matched `Unity.app/Contents/MacOS/Unity`, `Unity.exe` or `/Unity` anywhere in
  a command line, so the probe's own Python process, whose arguments carry that
  path, counted as a live editor. A process is now an editor, worker or Hub
  launcher only when its executable (the leading path of the command line) is
  one; a path in an argument, or a shell wrapper such as `zsh -c <Unity path>`,
  no longer matches.
- The consumer rollout helper's global Unity process scan uses the same
  executable rule, so an operator shell wrapper or a helper whose arguments
  name the Unity binary no longer blocks the preflight with
  `global_unity_process_conflict` (RG-24). Licensing clients are also matched
  by executable.
- A rollout run directory inside a consumer git workspace no longer stops the
  rollout as `new_unowned_workspace_side_effects`: the helper's own ledger,
  logs and packets are excluded and counted as `own_run_dir_path_count`
  (RG-23).
- The rollout helper records the `VBCSCompiler` servers its batch compiles
  leave behind and closes them when the run completes, after re-checking the
  command and install; `close-compiler-servers` does the same after a stopped
  run, and a live editor leaves them open (RG-25).
- `run_consumer_rollout.py plan|resume-project --expected-churn <glob>`
  declares files a batch import rewrites deterministically; matching new dirty
  paths are reported as `expected_churn_paths` instead of stopping the run, so
  known churn no longer needs a manual ledger edit (RG-26).
- A GUI-spawned MCP client whose `PATH` puts an old system `python3` first
  no longer fails with `CONNECTION_CLOSED` while a supported venv exists. The
  shell launchers stay thin; every Python entrypoint (`server.py`,
  `server_launcher.py`, the refresh launcher) now re-runs itself with the first
  Python 3.10+ it finds: the launcher's `.venv`, the neutral install's `.venv`,
  then `python3.15` … `python3.10`, `python3`, `python` on `PATH`. An explicit
  `PYTHON` that is too old is still an error. The `.cmd` and `.ps1` launchers
  probe every candidate, know the neutral venv, and skip the Store stub; the
  installer probes versions too. `templates/run.sh` now honours `PYTHON` before
  its `.venv`, like every other flavour. A wrapper command run from a Claude
  Code or Codex context refreshes the neutral install instead of overwriting the
  installer's delegate stubs with a venv-less copy (RG-02, F-1).
- `xuunity_setup_plan` no longer blocks a session that already runs the
  requested release. The MCP tool passes the answering server's version; when it
  matches, a stale on-disk helper is credited
  (`helper_alignment_credited_to_answering_server`), `live_mcp_session_status`
  is `answering_server_matches_requested`, and runtime execution is allowed once
  the project and wiring are aligned. The plan also reads `.mcp.json` files with
  a server block in the project's parent directories (scope `ancestor_project`),
  and a client counts as wired when any of its targets is compatible; an
  existing incompatible block still blocks (RG-18).
- A scenario whose first failure is a required UI step that found no node after
  a complete search is now a clean `failed` with `failure_class: precondition`
  and an authoritative trust class, not `inconclusive` / `unity_unproven`. A
  `ui_click` refused as `ui_target_occluded` is `blocking_popup`. A truncated or
  out-of-scope search still reads as unproven (RG-53).
- `unity_prefab_mutate` and `unity_prefab_create` resolve `componentType` by full
  name (`UnityEngine.UI.Image`) or assembly-qualified name first, then by a
  short name that names exactly one component type. A fully qualified name used
  to fail as unresolved and roll back the whole transaction, and a short name
  shared by two namespaces picked whichever type came first; it is now refused
  as `prefab_mutation_component_type_ambiguous` with the candidates. The same
  matcher serves the component on the target, the component allowlist (an
  entry by full or short name), the declared reference type and the prefab
  validator's reference type check, which also reports
  `observed_type_full_name` (RG-48).
- A prefab path miss in `unity_prefab_mutate`, `unity_prefab_create` and the
  `unity_prefab_render` overrides now names the root
  (`Paths start at the root '<name>'`) and up to five nearest paths that end
  with the requested name. A path without the root segment is accepted when it
  resolves to exactly one object; an ambiguous one stays
  `prefab_mutation_target_ambiguous` (RG-52).
- `unity_console_grep` and `request-console-grep` take `beforeLines` /
  `afterLines` (0–20) for `source: editor_log`. Each match carries its own
  `context_before`, `context_after` and `context_first_line`, so structured
  lines that follow a log message no longer need raw Editor.log reads. With
  context or an explicit `maxPayloadBytes` the result stays inside the byte
  budget (default 16384): the oldest blocks go first, then context lines of the
  newest (`context_truncated_for_byte_budget`). Context on `source: console` is
  refused (RG-50).
- `editor_log` grep honours `includeStackTraces=false` (the default): lines
  shaped like stack frames (namespaced Unity `Type:Method (...)` frames, frames
  with `(at file:line)`, `(Filename: ...)` trailers, .NET `at` frames) are no
  longer matches and are counted in `stack_frame_suppressed_count`; one search
  used to return 26 frame lines out of 28 matches. With `includeStackTraces:
  true` they are kept and `stack_frame_hint` appears when they are most of the
  matches. `messagesOnly: true` (and `--messages-only`) returns each item as its
  message plus line and context, or type for the console source (RG-20).
- `unity_console_grep` and `unity_console_tail` with an `editorLogPath` now
  report `log_lane.explicit_path_requested: true`, as the CLI does, and resolve
  the default log from the live bridge state the same way, so an explicitly
  chosen log is no longer classified like a guessed default (RG-22b).
- The compact `unity_status_summary` with no live editor dropped from about
  23 KB to 7 KB on a real project (12 KB to 6 KB on two others). Measured:
  three quarters of it was the nested `error.details`, mostly the stale request
  artifact candidates (8 KB), state groups and host prerequisite checks, all of
  which the top-level fields already summarise. The compact error now carries
  the code, message, recommended next action and recovery command, the stale
  artifact count and classifications, and the editor-log classification;
  `includeFullPayload: true` returns every detail as before (QPF-MCP-05, RG-51).
- `unity_ui_query`, `unity_ui_exists` and `unity_ui_get_text` return compact
  matched nodes by default. A node carried about 40 fields (1.3 KB); it now
  carries path, name, type, scene, components, activity, visibility, pointer
  status, bounds and text, plus interactability, alpha below 1, clipping and
  descendant visibility only when they say something. Ten matches went from
  12.6 KB to 4.0 KB; `includeFullPayload: true` returns every field.
- A `unity_prefab_mutate` or `unity_prefab_create` refusal before any change
  (operation limit, missing prefab, drifted hash) returns only its status,
  errors, requested operation count and next action: 570 bytes instead of
  about 5 KB of timing, artifact and empty validation blocks. Measured live, the
  refusal never echoed the plan (65 and 96 operations gave the same size)
  (RG-51).
- Lifecycle-reset and transport errors from bridge tools honour
  `includeFullPayload`: the default keeps the compact final status and names
  `full_payload_tool_arguments`; `true` rebuilds the full request final status.
  The reset error also names the MCP recovery tool (`recovery_tool:
  unity_request_final_status` with `recovery_tool_arguments`) next to the shell
  command. In the test final status, `elapsed_runtime_seconds` now counts from
  the run start (it used to count from the last progress event, so a run at
  4 m 52 s read as 14 s) and `seconds_since_last_progress` is reported
  separately; `timeout_classification` stays empty unless a timeout was
  observed, the deadline passed or a completed run overran its budget; and a
  run that is still running never gets `editor_cleanup_recommended` with a Play
  Mode exit command, which would have aborted it (RG-17).
- `unity_scenario_run_and_wait` no longer reports a dispatched run as not
  submitted. Dispatch and wait are separate phases: a failure while waiting
  returns `scenario_wait_failed_after_dispatch` (or `scenario_wait_timeout`)
  with `scenario_run_submitted: true`, `request_submitted: true`, the `run_id`,
  the poll's own code in `scenario_wait_error_code` and
  `poll_scenario_result_do_not_rerun`, and a terminal persisted result is
  returned instead of the poll error when one exists. A result poll treats
  `bridge_owned_by_non_main_process` as transient. Before submission, a bridge
  state written by a non-main process gets a bounded wait (10 s) for the main
  editor to take it back; if it does not, the refusal says
  `request_submitted: false`, `retryable: true` and how long it waited (RG-15).
- The request journal tells the truth through reloads and exits (RG-19):
  - A Play Mode test run that the Play-entry domain reload interrupts, and that
    resumes in the new domain, is journaled as `request_abandoned` with
    `resumes_after_domain_reload` and `retryable: false`. `request-final-status`
    reports `resumes_after_domain_reload` / `wait_for_final_status` for it, also
    for events written by older packages, so it no longer invites replaying a
    long suite.
  - `request_reclassified` reads the bridge identity when it is written and
    claims `bridge_generation_changed_before_response` only when the generation
    or session actually changed; otherwise the reason names the trigger
    (`transport_restarting_before_response`).
  - Host progress events carry the request id the transport then submits, a
    request refused before submission journals `request_refused` under the
    same id (final status `refused_before_submission`), and host events carry
    `host_event_sequence` so same-millisecond events read in causal order.
  - A test run that completes after its runtime budget reports
    `timeout_classification: completed_after_runtime_budget` with
    `runtime_budget_overrun_seconds`; the verdict stays the run's own.
  - `request-final-status` consumes a completed outbox response that no host
    call is waiting for any more and journals `request_outbox_reconciled`, so a
    recovered run no longer leaves `stale_request_artifacts_present`. Internal
    recovery never consumes it.
  - A batch-mode Unity process that attached the bridge writes
    `health_status: process_exited` when it quits, instead of leaving a
    `healthy` state file behind a dead pid.
- A raw `-batchmode -runTests` run is no longer invisible (RG-21). The package
  registers its own test callbacks in such a process and writes
  `Library/XUUnityLightMcp/state/cli_test_progress.json` (run phase, totals,
  last started and finished test, progress time, domain reloads survived).
  `unity_status_summary` reports it as `cli_test_progress` with `status`
  `running`, `running_without_progress` (quiet for 5 minutes) or
  `process_exited_before_completion`. `AI_INTEGRATION.md` no longer offers raw
  batch PlayMode as the fallback and names the `WaitForEndOfFrame` hang.
- A player build is reported as a build, not as a hung editor (RG-40). The
  package writes `busy_reason: build_player` (with the target in
  `busy_reason_detail`) to the bridge state before the synchronous build
  blocks the main thread, for `unity.build_player` and for any build a project
  hook starts (`IPreprocessBuildWithReport`), and clears it after. On the host
  a live pid with a stale heartbeat during a build stays
  `editor_alive_but_unresponsive` (the v0.3.88 rule) with
  `editor_busy_in_build: true`, `unresponsive_cause: build_player_in_progress`
  and `wait_for_build_player_to_finish`; host health no longer escalates a
  build to `anr` with a `graceful_terminate` policy. `unity_scenario_result`
  answers a transport miss (`transport_response_missing`, `editor_idle_timeout`
  and the other reload codes) from the persisted scenario result, marked
  `scenario_result_source: persisted_result_file` with the miss code and the
  editor's busy reason.
- Refusals, completions and capability reports say what the host decided on
  (RG-04, follow-ups F-5 to F-8 of the 2026-09-15 recovery review):
  - Every request the host refuses before submission, and will not retry
    itself, writes exactly one `request_refused`: transport-stage refusals
    (`bridge_disabled`, `editor_not_running`, `transport_connect_failed`) and
    the non-main bridge owner refusal included. A refused stale-diagnostics
    recovery refresh is folded into the operator's refusal as
    `recovery_refresh_refusal`. Detail values JSON cannot carry are
    stringified, and a journaling failure is attached as
    `refusal_journal_error` instead of replacing the refusal.
  - `editor_idle_timeout` details carry `decision_state`, the snapshot the
    timeout was decided on; the refusal's `state_fingerprint` uses it and
    `state_fingerprint_source` names the source.
  - A Play Mode test response written by the post-reload recovery path now
    journals `request_completed`, so the run no longer ends at
    `request_started`.
  - `unity_capabilities` and `unity_status_summary` compare the report's
    `probe_bridge_generation` with the live bridge and set
    `capability_report_generation_behind` when the report predates it.
  - Setup plan, apply and `validate-setup` flag a running editor whose pid owns
    no bridge state, also when the manifest already declares the package
    (`declared_but_bridge_not_attached`), from one process listing per
    command; an unavailable listing reports `check_status: unavailable`. Each
    pending root gets `unity_editor_bridge_attachment_guidance` with
    `ensure-ready --open-editor`, the manual fallback and the restart
    criterion, shown before the approval sentence in the review summary and in
    the README review template.
- Batch runs end with one comparable terminal record on every path (RG-08
  residual). A GUI-fallback run that fails (for example `editor_idle_timeout`
  while the editor imports) now also writes the terminal record as the last
  NDJSON progress line, with `phase: gui_fallback`; the record carries
  `error_code`, `retry_recommended` and `retry_reason`. The GUI lane's
  `result.status` (and a GUI matrix's top-level `status`) now fill the same
  `compile` / `matrix` sections as the batch lane's `compile.status`, so
  `compile_status` in the record no longer comes back empty on the GUI lane.

### Changed

- Released `v0.3.89` package metadata, server metadata, package manifests, and Git UPM examples.

### Validation

- Host Python suite: 1475 tests passed, 14 platform skips.
- Package self-tests in clean generated projects with the package resolved
  from local source, macOS, on Unity 2021.3.58f1, 2022.3.62f3, 6000.0.58f2,
  6000.1.13f1, 6000.2.14f1, 6000.3.23f1, 6000.4.4f1, 6000.5.10f1 and
  6000.6.0b3: EditMode core 237/237 and PlayMode core 6/6 on every version;
  on 2021.3.58f1 also TextMeshPro 6/6, uGUI 79/79, PlayMode uGUI 22 passed
  with 6 skipped. The license probe ran with the Unity executable path, which
  returned `licensing_busy` before this release.

### Known limitations

- `Unity Package CI` remains waived (no runner Unity license); the local
  licensed runs above are the package evidence.
- Live Unity runs were on macOS only. The Windows `.cmd` and `.ps1` launcher
  changes are covered by host tests and the Windows CI job, not by a live
  Windows editor run.
- `cli_test_progress` and the `build_player` busy reason are written by this
  package version; a project still on an older package shows neither.
- A batch-mode Unity process that is killed hard (crash, `SIGKILL`) still
  leaves a `healthy` bridge state behind; only a normal quit writes
  `process_exited`.
- Prefab snapshots do not carry full component type names; the validator's
  reference type check does.
- `run_unity_version_matrix.sh` installs the server from the checkout it runs
  in, so running it from a branch replaces the shared install until it is
  reinstalled from the release checkout.

## 0.3.88

Release tag: `v0.3.88`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.88
```

When a script change broke compilation and the editor was then opened, `ensure-ready`
waited out its whole timeout on Unity's "Enter Safe Mode?" dialog without saying why,
and a recovery after a frozen heartbeat could close a live editor. Scenarios failed
whenever a best-effort "close the popup if it is there" click found nothing to close,
a click that opened a popup a few frames later read as "no effect", and a refresh
right after a hook that changed scripting defines always timed out. This release
makes the startup wait, the compile signals and the scenario verdicts say what
actually happened.

### Added

- A closed editor is no longer opened on red code. The package now writes the
  RG-42 compile-input snapshot (content hashes of every `.cs`, `.asmdef`,
  `.asmref` and `.rsp` under Assets, embedded and local packages, plus the
  last compile outcome) to `Library/XUUnityLightMcp/state/editor_input_snapshot.json`
  at domain load and after each compile; an import worker writes nothing.
  `ensure-ready --open-editor` and `recover-editor-session` compare the
  inputs with that file while the editor is closed. When content changed, or
  the last recorded compile failed, they run the existing batch compile probe
  first; a red probe (CS lines in the batch log) refuses the GUI open with
  `editor_open_refused_compile_red` / `reopen_blocked`. A touch without a
  content change, a missing snapshot or an inconclusive probe opens as before.
  `--compile-preflight off` skips the check. A project without a
  `*BuildConfiguration.asset` falls back to `batch-compile` for the host's
  standalone target; the probe never falls back to a GUI editor.
- `unity_ensure_ready` brings `ensure-ready` to the MCP surface. An agent no
  longer has to leave the MCP to open or wait for an editor: the tool takes
  `openEditor`, `backgroundOpen`, `compilePreflight`, `startupPolicy`,
  `timeoutMs` and `includeFullPayload`, runs the CLI command, and returns its
  payload or its typed error code and recovery command unchanged.
- Scenario `optional: true` on `ui_click`, `ui_exists` and `ui_get_text`. A
  best-effort popup dismissal that found nothing to close used to fail the
  whole run. Now a click refused before delivery as `ui_node_not_found`,
  `ui_target_not_visible` or `ui_target_occluded`, or a read step whose
  complete search matched no node, becomes step status
  `skipped_optional_absent` and does not fail the run. A delivered click that
  fails `expectStateChange`, a truncated or out-of-scope search, and every
  other refusal still fail. Steps that `dependsOn` a skipped optional step
  are skipped. `optional` on any other step kind, or on `ui_exists` with
  `expectedExists: false`, is refused at validation. Summaries and the compact
  decision envelope report `required_steps` and `optional_steps` counts plus
  `skipped_optional_steps` (step id, kind, refusal reason, interaction id);
  `unity_scenario_capabilities` lists `step_statuses`.
- `waitForTreeChangeMs` on `unity_ui_click` and the scenario `ui_click` step
  (at most 10000 ms). The after-snapshot was taken in the same frame as the
  click, so a popup that loads a few frames later read as
  `ui_interaction_no_state_change`, and `expectStateChange: false` was the only
  workaround. With a window, an unchanged tree is re-snapshotted on later
  editor frames from the update loop (no sleeping on the main thread) until
  the signature changes or the window ends. The response carries
  `tree_change_wait_status`, `tree_change_observed_after_ms` and
  `tree_change_observed_after_frames`; a second click while one is waiting is
  refused as `ui_click_wait_in_progress`.

### Fixed

- `ensure-ready` no longer waits out its whole timeout on the "Enter Safe Mode?"
  startup dialog. Unity logs no marker while the dialog is up, so the wait read
  the log as an ordinary compile block and ended as
  `poll_bridge_bootstrap_attached_then_retry`, while `status_summary` already
  had the right answer. The wait now applies the same fingerprint (live project
  editor, compile markers written during the wait, no live bridge state,
  Editor.log idle for 20 s) in the poll loop and at the deadline, and ends as
  `editor_startup_modal_blocked` with the CS lines, `compile_state: unmeasured`
  and a quit, batch compile, reopen recovery. A moving log or a bridge that
  attaches keeps polling. When the wait ends with a weaker code while host
  health holds `startup_modal_dialog_block`, the error points at
  `request-status-summary`. A local `file:` package no longer
  replaces that recovery with a package re-resolve.
- `status_summary` no longer shows `compiler_error_count: 0` beside an Editor.log
  full of CS errors with nothing to say which is current. Without a live
  bridge it now adds `compile_state: unmeasured`, `compiler_error_count_source`
  (`stale_bridge_state` or `none`) and, when the log holds compile errors,
  `compile_errors_observed_in_log`, `compile_error_lines` and
  `compile_observation_source: editor_log_unverified`. The log count never
  goes into `compiler_error_count`, which stays a bridge measurement.
- The compile gate no longer refuses a request after a cross-file fix. It
  judged fresh diagnostics only by the files the errors named, so fixing the
  other file (the usual fix for CS1061 or CS0246), adding a file or editing an
  `.asmdef` still read `compile_broken`. It now also scans every compile input
  with the same enumerator as the input snapshot (Assets, embedded and local
  packages; `.cs`, `.asmdef`, `.asmref`, `.rsp`); a newer input marks the
  diagnostics `stale` (`source_tree_changed`, `compiler_diagnostics_newer_input`)
  and the existing single refresh decides. Only the red path pays the scan.
- A frozen heartbeat no longer leads to closing a live editor. After ten
  seconds of main-thread blocking the idle timeout recommended
  `recover-editor-session`, which quit and then terminated a host-opened editor
  with no save prompt. A live pid now reads `editor_alive_but_unresponsive`
  with a non-destructive `inspect_editor_log_and_observe`; a dead pid keeps
  `editor_state_frozen`. `recover-editor-session` closes a live editor only with
  the new `--force-terminate`; without it, it waits for the bridge and reports
  `live_editor_bridge_attached`, `live_editor_refused` or
  `live_editor_not_host_owned` (exit 1) instead of a false `recovered`. Error
  enrichment never pairs `recover_editor_session` with an `observe_only` health
  policy for a live pid. The docs claimed this gate before it existed.
- A dead editor's state file no longer reads as healthy. `bridge_stabilization`
  (and the `status_summary` fields built from it) reported `health_status:
  healthy`, `transport_listener_state: listening`, `request_flow_state: usable`
  and `transport_ready_for_requests: true` beside `host_health_classification:
  offline`; `transport_state.listener_state` still said `listening`. Without a
  live editor they now read `editor_not_running`, `no_live_editor`,
  `not_ready` and `false`; the file's values stay visible as
  `recorded_health_status`, `recorded_transport_listener_state` and
  `transport_state.recorded_listener_state`. `blocking_reasons` are unchanged.
- An editor the host opened is now visible with its launch time.
  `status_summary` adds `editor_opened_by_host`, `editor_opened_at_utc` and
  `editor_launch_duration_seconds`; the host session records
  `bridge_ready_at_utc` and `launch_duration_seconds` when the bridge first
  attaches; the compact `ensure-ready` launch block adds
  `editor_opened_by_this_call` and `launch_duration_seconds`. An editor the
  host opened also reads as host-opened while it is blocked before its bridge
  attaches.
- A scenario `project_refresh` right after a hook that triggers a recompile
  (for example a config apply that changes scripting defines) timed out every
  time. The recompile reloads the editor domain, which drops the refresh
  settle watcher's in-memory request id, so the step waited for an id that no
  longer existed while the editor sat idle. Measured on Unity 6000.0.58f2 with
  the editor unfocused: 4 of 4 runs timed out at the step limit (10 s and
  60 s) with `lost_final_accounting`; with the fix 3 of 3 pass after about
  3.5 s of settle. When the domain reloaded after the request and the id is
  gone, the step now settles on four consecutive idle ticks and reports
  `completion_basis: editor_idle_after_domain_reload`. Focus was not the
  cause: the unfocused Edit Mode update loop kept ticking at 5-10 Hz.
- The scenario decision verdict no longer relabels a failed run as
  `playmode_throttled` because an earlier step ran throttled in Play Mode. The
  liveness override applies to a failed run only when the deciding (first
  failed) step itself ran throttled or unproven, so
  `mutation_applied_unsettled` survives an Edit Mode refresh timeout that
  follows a throttled Play Mode step. `playmode_liveness_summary` reports
  `deciding_step_id` and `applies_to_verdict`. The `unity_playmode_set`
  description now states that `backgroundExecution: managed` covers Play Mode
  only.

### Changed

- Released `v0.3.88` package metadata, server metadata, package manifests, and Git UPM examples.
- The compact `unity_scenario_run_and_wait` envelope lists only the decision
  steps: failed and `skipped_optional_absent` steps, plus the active step of a
  run that did not finish. Passed steps are counted (`required_steps`,
  `optional_steps`, `omitted_step_count`) instead of listed, and
  `cleanup_summary.cleanup_steps` is trimmed the same way. A 20-step passing
  run drops from about 13 KB to about 2 KB. `steps_payload_mode` is now
  `decision_steps`; `includeFullPayload=true` (or `unity_scenario_result`)
  still returns every step.

### Validation

- Host Python suite: 1386 tests passed, 14 platform skips.
- Package self-tests in clean generated projects with the package resolved
  from local source, macOS, on Unity 2021.3.58f1, 2022.3.62f3, 6000.0.58f2,
  6000.1.13f1, 6000.2.14f1, 6000.3.23f1, 6000.4.4f1, 6000.5.10f1 and
  6000.6.0b3: EditMode core 229/229 and PlayMode core 6/6 on every version;
  on 2021.3.58f1 also TextMeshPro 6/6, uGUI 69/69, PlayMode uGUI 22 passed
  with 6 skipped. The first 2021.3.58f1 run failed one new uGUI EditMode test
  because Test Framework 1.1 resumes `yield return null` without a new editor
  update; the test now waits on editor time, and the rerun passed.
- Safe Mode wait, live on Unity 6000.0.58f2 with a script that does not
  compile and the editor closed: with `--compile-preflight off`,
  `ensure-ready --open-editor` ended as `editor_startup_modal_blocked` after
  25 s with the CS line (38 s on a larger project, where the earlier build
  had waited 900 s); with the preflight on, the GUI open was refused after
  5 s and no editor process started; after the error was removed the editor
  opened and the bridge was ready. `recover-editor-session` on the editor
  stuck at the dialog left it running and answered `live_editor_refused`.
- Scenario refresh after a define-changing hook, live on Unity 6000.0.58f2
  with the editor unfocused: before the fix 4 of 4 runs timed out
  (`lost_final_accounting`); after it 3 of 3 settled in about 3.5 s.
- Optional steps, the click wait and the compact envelope: host tests and
  package EditMode/PlayMode tests; a 20-step passing run's compact payload
  measured 1863 bytes.

### Known limitations

- `Unity Package CI` remains waived (no runner Unity license); the local
  licensed lane above is the package evidence.
- Live Unity runs were on macOS only. Windows and Linux are covered by host
  tests and CI, not by a live editor run.
- The closed-editor compile preflight needs the snapshot written by this
  package version. The first `ensure-ready` after upgrading a project opens
  without a preflight; a batch run on red code does not refresh the
  snapshot, so the next reopen after a green probe may probe once more.
- An editor that was already blocked by a dialog before `ensure-ready`
  started is classified by `status_summary`; `ensure-ready` points there
  instead of raising `editor_startup_modal_blocked` itself.
- A delivered optional click that fails `expectStateChange` still ends the
  run as `inconclusive`, as any failed UI interaction did before.
- The optional steps and the click wait have not yet been run against a
  real project's scenarios; that check is part of the consumer rollout.

## 0.3.87

Release tag: `v0.3.87`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.87
```

Tests could run old code while the MCP reported the editor as current, a
running test suite could not be stopped, and every Android device step
(install, cold launch, logcat, frame pacing, A/B comparison) had to be
scripted by hand outside the MCP. This release fixes the stale-code verdict,
adds test cancellation and an Android device lane, checks project action
payloads before dispatch, makes error responses smaller, and restores the
package on Unity 6000.5 and 6000.6.

### Added

- `unity_project_action_invoke` checks payload keys and types against the
  catalog entry before dispatch. A key the catalog does not declare, or a
  declared key with the wrong JSON type (for example the string `"1,2,36"` for
  an `int_array` field), used to reach the hook and be dropped silently by its
  JSON binding. The existing token grammar (`bool_*`, `int_*`, `*_array`,
  `float_*`/`decimal_*`, `string_*`/`required_string`, `enum[...]`,
  `list[...]`) is now enforced; other tokens stay descriptive. Problems come
  back as `payload_validation` warnings, and `strictPayload` (tool argument,
  `--strict-payload`, scenario step field, or `strictPayload: true` on the
  catalog entry) refuses with `project_action_payload_contract_violation`
  before anything runs in Unity.
- Android device lane: nine host-side tools that run `adb` directly and keep
  working while the editor is busy, replacing the hand-written shell loops
  device perf work needed. `unity_device_list`, `unity_device_install`
  (classified refusals for signature conflicts, downgrades and conflicting
  providers; the dex is compiled to `verify` by default so cold-start timing is
  not inflated by `run-from-apk`), `unity_device_app` (cold, warm or hot launch
  with Unity command-line args, wait for a logcat marker, stop, info, clear
  data, uninstall), `unity_device_logcat` (capture to a file, grep, tail),
  `unity_device_files` (pull and list from the app's external files dir,
  Download or `/data/local/tmp`), `unity_device_screen` (screenshot with the
  device descriptor), `unity_device_frame_pacing` (SurfaceFlinger present gaps
  of the app's surface: fps, percentiles, counts over 33/50/100/250/500 ms, top
  gaps, sampling holes reported separately), `unity_device_metrics` (meminfo,
  thermal, CPU) and `unity_device_coldstart_ab` (install each build, run N cold
  starts until the ready marker, report ready time and the longest frame gap
  before it, with medians per build).
- Device safety: `serial` is required when more than one device is attached;
  state-changing operations need `allowMutating`; uninstall, clear data and
  `uninstallFirst` also need `approve` and a package listed under
  `device.packages` in the MCP runtime config. A signature conflict names the
  data loss of replacing the installed app. No operation types text into the
  device.
- The frame sampler matches the package exactly (an app id that is a prefix of
  another, such as `com.example.game` and `com.example.gamedev`, no longer picks
  the other app's layer), skips input-sink and activity-record layers that never
  present frames, and keeps re-listing layers until the app's SurfaceView
  appears. An install cut off by the adb transport is retried once and reported
  as `install_transport_failed`, and `unity_device_coldstart_ab` reports how
  often the adb server restarted during the run, because another adb client
  (often an editor's bundled Android SDK) can restart it and silently undo the
  dex compile.
- `unity_tests_cancel {requestId}` stops a running EditMode or PlayMode run
  (`TestRunnerApi.CancelTestRun`, Test Framework 1.4 or newer). Before, a run
  known to execute the wrong code could only be waited out, and nothing else
  could run meanwhile. The run completes with status `cancelled`, the counts so
  far and `not_run`; a PlayMode run returns to Edit Mode; a run whose runner is
  already gone is closed the same way; the journal records a non-retryable
  cancellation and the final status reads `unity_cancelled_confirmed`. Older
  Test Framework versions get `test_framework_has_no_cancel_api`.

### Fixed

- On Unity 6000.5 and newer an asset import worker process overwrote the
  bridge state, so every request was refused with
  `bridge_owned_by_non_main_process`. The lifecycle monitor, the heartbeat
  writer and the compile-input snapshot now stay inactive in import workers.
- The package compiles on Unity 6000.5 and 6000.6 again. `unity_prefab_create`
  used the implicit `SceneHandle` to `int` conversion, which those versions turn
  into compile error CS0619, so the bridge never loaded there. A package
  self-test that loaded the `LegacyRuntime.ttf` built-in font also failed on
  Unity 2021.3, where that font is named `Arial.ttf`.
- Editor-domain currency could report `current` while tests ran old code. A
  forced `unity_project_refresh` that settled after the newest script edit was
  taken as proof that Unity owed no recompile (`v0.3.71`); when the edit landed
  while a test run held assembly reload, Unity imported it but never compiled,
  and the next test run executed the previous assemblies. The scan also ignored
  scripts in embedded and local (`file:`) packages. Currency now compares the
  content of every `.cs`, `.asmdef`, `.asmref` and `.rsp` file under `Assets/`,
  embedded packages and local packages with a snapshot taken when the loaded
  assemblies were compiled: touching a file without changing it stays
  `current`, a real edit without a compile reads `stale` and names the files.
  `unity_project_refresh` requests the missing compile, its verdict is
  `inconclusive` (`editor_domain_stale`) instead of `passed` while sources are
  newer than the loaded code, and `unity_tests_run_editmode` /
  `unity_tests_run_playmode` refuse with `editor_domain_stale` unless
  `allowStaleEditorDomain=true`.
- Error responses no longer repeat the same blocks. Every transport error
  carried `request_final_status` and `bridge_stabilization` twice, once at the
  top level and again inside `error.details`, and the lifecycle-reset error
  embedded the full final status; a full-suite test call that timed out cost
  about 20 KB. The copies inside `error.details` are dropped and the reset
  error carries the compact projection plus the full-payload recovery command.
- Compact `unity_project_action_invoke` keeps one currency verdict (now with
  `currency_reason`) instead of three copies of the preflight.
- A test run without filters and without `timeoutMs` now waits 1.5 times the
  longest of the last journaled runs of the same operation, never less than the
  declared 300000 ms, so a full suite that takes longer than five minutes no
  longer ends in `transport_response_missing` by default.
- A scenario refused as invalid lists every validation error with its step id
  in one message, instead of the first one only.
- `project_defined_hook_poll_until` no longer needs `startPayload` and
  `failWhen` for a plain wait: without `startPayload` no start action runs, and
  `failWhen` defaults to `payload.status == 'failed'`. Explicit predicates still
  take precedence and unmatched successful payloads keep polling.

### Changed

- Hosted integration tests now run fast core protocol, TCP transport, setup,
  launcher and release-gate contracts on Linux and Windows. The full host suite
  and macOS checks run locally; the release gate still requires Integration Tests.
- Core CI jobs report a warning when their duration exceeds 60 seconds. Each
  step has a one-minute limit so a slow check fails instead of running unbounded.

### Validation

- Host Python suite: 1325 tests passed, 14 platform skips.
- Package self-tests in clean generated projects with the package resolved
  from local source, macOS, on Unity 2021.3.58f1, 2022.3.62f3, 6000.0.58f2,
  6000.1.13f1, 6000.2.14f1, 6000.3.23f1, 6000.4.4f1, 6000.5.10f1 and
  6000.6.0b3: EditMode core 216/216 and PlayMode core 6/6 on every version;
  on 2021.3.58f1 also TextMeshPro 6/6, uGUI 57/57, PlayMode uGUI 19 passed
  with 6 skipped.
- Editor-domain currency, live on Unity 6000.0.58f2 with an embedded test
  package: touching a script kept `current`; a content edit made while an
  EditMode test was running read `stale` after the run and named the file;
  the next test run was refused with `editor_domain_stale`; a refresh
  compiled, the domain read `current`, and the test then ran the new code.
- `unity_tests_cancel`, live on Unity 6000.0.58f2: an EditMode run cancelled
  during a long test completed as `cancelled` (1 passed, 2 not run) about
  2.6 s after the call; a PlayMode run cancelled the same way returned the
  editor to Edit Mode.
- Android device lane on a low-end Android 12 phone: one
  `unity_device_coldstart_ab` call installed two builds (downgrade allowed),
  confirmed the dex at `verify`, and ran 3 cold starts per build. The longest
  splash freeze matched an earlier manual measurement (595–607 ms against
  584–606 ms for the faster build). Ready times were about 1.2 s above that
  earlier measurement on the day of the run; the same offset appeared with
  frame sampling turned off, so it is device state, not the sampler.
- Project action payload validation was run against a real project catalog:
  a string passed for an `int_array` field was refused in strict mode before
  any editor call, and reported as a warning otherwise.

### Known limitations

- `Unity Package CI` remains waived (no runner Unity license); the local
  licensed lane above is the package evidence.
- Live Unity runs were on macOS only. Windows and Linux are covered by host
  tests and CI, not by a live editor run.
- The currency fix's forced compile (`RequestScriptCompilation`) is covered by
  unit tests; in the live runs Unity started the compile itself, so that
  branch was not exercised against the exact import-without-compile race.
- Test cancellation needs Test Framework 1.4 or newer; with older versions
  `unity_tests_cancel` reports `test_framework_has_no_cancel_api`.
- The device lane is Android only. Profiler capture, the editor Profiler
  connection to a player, native dialog input and iOS are not included.
- Frame pacing reads SurfaceFlinger; the layer selection is tested against
  layer lists from Android 10, 12 (two devices) and 14 formats, and live on
  one Android 12 phone.

## 0.3.86

Release tag: `v0.3.86`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.86
```

Building a new UI feature end to end (generated art, new prefabs, wiring,
Play Mode checks) still needed a project-side editor hook: the MCP could not
create a prefab, could not point a field at another component, and left an
unfocused editor's Play Mode at 0 fps without saying how to fix it. This
release closes those gaps.

### Added

- `unity_prefab_create` (`unity.prefab.create`) creates a new prefab from a
  typed node spec. It starts from an empty root (RectTransform by default),
  applies the `unity_prefab_mutate` op vocabulary, runs the same
  post-validation, and only then saves. `add_component` accepts any concrete
  component type here (Image, Button, TextMeshProUGUI, layout groups, project
  scripts), because a new asset has nothing to break. Missing folders are
  created, an existing asset is refused unless `overwrite=true`, and the root
  is built in a preview scene; `open_scene_dirtied` reports if an open scene
  was dirtied anyway.
- `unity_prefab_mutate` and `unity_prefab_create` write component and
  `GameObject` references. The target is a path inside the same prefab
  (`Root/Child` or `Root/Child#ComponentType`, including objects created
  earlier in the same transaction) or a prefab asset path or GUID. The target is
  checked against the field's declared type, and an ambiguous or mismatched
  target fails as `prefab_mutation_reference_component_ambiguous` or
  `prefab_mutation_reference_type_mismatch`. Identity fields (`m_Script`,
  `m_GameObject`, hierarchy and prefab links) stay refused, so a component still
  cannot be swapped for another type.
- Array elements: `field.Array.data[i]` with `i` equal to the current size
  appends; `field.Array.size` sets the size. A write past the end fails as
  `prefab_mutation_array_index_out_of_range` instead of padding.
- New op `create_child` (empty child, RectTransform under UI), and
  `siblingIndex` / `afterSibling` placement for it and for
  `create_child_from_template`. `set_rect_transform` also takes `offsetMin`,
  `offsetMax`, `localScale` and `stretch`.
- `unity_playmode_set` takes `backgroundExecution: managed | project_owned`,
  with any action or with the new `action: "configure"`. It persists
  `background_execution_enabled` in the project's bridge config and reports
  `background_execution_mode`, `background_execution_change` and
  `application_run_in_background`.
- `XUUnityLightMcpMutationDelta.FromWrittenAssets(written, created, prefsKeys)`
  and `delta.AttachTo(payloadJson)` let a mutating project hook report a valid
  `xuunity.mutation-delta.v1` in one line.
- `unity_tests_run_editmode` and `unity_tests_run_playmode` take
  `allowDirtySceneDiscard`: saved dirty scenes are reloaded from disk and
  untitled ones dropped before the run.

### Changed

- Managed background execution sets `runInBackground` just before Play Mode
  entry (Unity reads it there) and restores the project's value once Edit Mode
  is re-entered (Unity writes its entry value back after `ExitingPlayMode`),
  instead of holding it for the whole editor session. `ProjectSettings.asset`
  only sees the managed value if the project is saved during Play Mode. Live on
  6000.0.58f2 with the editor unfocused: about 3000 frames per ~1 s liveness sample managed,
  about 14 project-owned; `runInBackground: 0` on disk after Play Mode cycles
  and an editor quit.
- A Play Mode throttled while the editor is unfocused now reports the
  remediation
  `enable_background_execution_with_unity_playmode_set_background_execution_managed_or_focus_the_unity_editor`
  while background execution is not managed. With managed background execution,
  and for a focused throttle, the remediation is unchanged.
- The `dirty_scene` test refusal now describes each dirty scene (untitled, or
  saved with its root count), says that editor startup, a Play Mode cycle or an
  editor script can cause it, and names `allowDirtySceneDiscard`.
- `requireVisible` in UI selectors accepts a transparent raycast hit area that
  has a visible descendant, the same rule `unity_ui_click` uses. Such nodes
  report `visible_via_descendant` and `visible_descendant_path`.
  `unity_ui_query` reports `inactive_subtrees_skipped` when `includeInactive`
  is false.
- `unity_project_action_invoke` and `project_action` scenario steps inject a
  catalog payload field declared as `string_const_<value>` (for example
  `operation: string_const_reset_state`). A hook used to receive no value
  unless the caller repeated it, and could silently run its default branch
  while the action reported success. A caller value that differs from the
  constant is refused as `project_action_payload_const_conflict`.

### Fixed

- `add_component` reported `applied` when Unity refused to attach the
  component (for example a script from an editor-only assembly); the next
  operation then failed with an unrelated `prefab_mutation_component_not_found`.
  It now fails as `prefab_mutation_component_add_failed`.

### Validation

- Host Python suite: 1280 tests passed, 14 platform skips.
- Package self-test lane on Unity `6000.0.58f2` in a clean project with uGUI
  and TextMeshPro, package resolved from the local source: EditMode core
  209/209, TextMeshPro 6/6, uGUI 57/57; PlayMode uGUI 19 passed with 6 skipped,
  PlayMode core 6/6.
- The new tools were driven through the MCP server against a live editor:
  `unity_prefab_create` preview, write, refusal of an existing asset; a
  wrong-type reference rolled back; `unity_prefab_validate` passed on the
  result; `unity_playmode_set` switched background execution both ways while
  keeping the other `bridge_config.json` keys.
- Background execution was measured live with the editor unfocused on
  `6000.0.58f2`: about 3000 frames per ~1 s liveness sample when managed,
  about 14 when project-owned, and `ProjectSettings.asset` kept
  `runInBackground: 0` after Play Mode cycles and an editor quit.

### Known limitations

- `Unity Package CI` remains waived (no runner Unity license); the local
  licensed lane above is the package evidence.
- Live runs were on macOS with Unity `6000.0.58f2` only. Other Unity versions
  and Windows/Linux are covered by host tests and fixtures, not a live run.
- The `allowDirtySceneDiscard` path of the test tools is covered by host tests
  only; it was not exercised against a dirty scene live.
- Catalog payload tokens other than `string_const_` (`*_default_*`,
  `required_*`) remain descriptive; the hook still owns those defaults.

## 0.3.85

Release tag: `v0.3.85`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.85
```

Three results were hard to trust before this release. A PlayMode suite where
every test passed could still report console error pressure because of errors
the tests themselves expected. Suites longer than about 5 minutes could stop
after the Play Mode domain reload even when the caller allowed more time. And
when the editor was in the background in Edit Mode, `unity.editor.quit` was
acknowledged but the editor never closed. This release stops counting
test-expected errors as console error pressure (they are still counted and
reported), lets long test runs wait for the caller's `timeoutMs` (waits over
300 s are covered by host unit tests only), and makes `request-editor-quit`
check that the editor process exited. Update the Unity package pin and the host
side (the launcher and MCP server that run outside Unity) together.

### Changed

- Long EditMode and PlayMode runs no longer stop at a fixed 300 s recovery cap.
  Entering Play Mode reloads the script domain, which drops the request inside
  the editor. The host then waits for the run to finish and recovers its
  result; this is the post-reset recovery wait. That wait used to be capped, so
  suites longer than about 5 minutes ended in `request_lifecycle_reset` even
  when `timeoutMs` was larger. `unity.tests.run_editmode` and
  `unity.tests.run_playmode` now wait for the caller's `timeoutMs`. The longest
  live run in this release took 250 s; waits longer than 300 s are covered by
  host unit tests only. A runtime config `post_reset_recovery_cap_ms` for these
  two operations is ignored and listed in `runtime-config-show`
  `ignored_overrides`; other operations keep their caps. Reset errors, journal
  events (the request event log the host keeps) and recovered responses report
  `post_reset_recovery_mode`, `post_reset_recovery_budget_ms`,
  `post_reset_recovery_elapsed_ms` and `post_reset_recovery_stop_reason`.
- Errors that a passing test expected no longer set
  `console_error_pressure_detected`, the flag meaning "Unity logged console
  errors during this run". The flag used to turn true for any console error
  during the run, including errors a passing test asserted with
  `LogAssert.Expect` or allowed with `LogAssert.ignoreFailingMessages`. Errors
  are now attributed per test through Unity Test Framework's log scope and
  counted as `expected_by_test` only with that evidence. Errors logged off the
  main thread, outside a test, during an interrupted test, before a domain
  reload, or on a Test Framework version without a readable log scope still
  count as pressure. `test_verdict` is unchanged.
  `console_error_count_since_request_start` keeps its raw meaning and still
  includes expected errors. New fields: `console_error_expected_by_test_count`,
  `console_error_not_expected_count`, `console_error_classification_basis` and
  up to 3 `console_error_samples` (message cut to 240 characters, with the
  active test; unexpected errors take slots first). They survive the Play Mode
  exit reload. Older packages keep raw-count pressure, and results from the
  batch lane (Unity run in batch mode against a closed project) report an empty
  basis.
- Request final status for a finished run now reports that run's own counts.
  It used to read the live editor error counter, which later runs keep moving.
  Counts are stored with the result (`console_error_count_at_completion`,
  `console_error_count_trust_class_at_completion`,
  `console_error_not_expected_count_at_completion`); a result stored without
  them reports `lower_bound_from_recorded_attribution` or `unavailable`.
- Test results record the editor test setup in `test_environment`: Game View
  render size, preset label, `preset_kind` and pixel size,
  `render_matches_preset`, size group, build target and `capture_status`. When a
  layout test fails, you can see the resolution it actually ran at. The capture
  never opens, focuses or waits on a window. It appears in compact MCP test
  payloads, request final status and the compact CLI envelope; older packages
  and batch-lane results omit it.
- The compact CLI envelope, the short JSON summary the launcher prints, keeps
  the verdict when it runs over its 8 KB budget. It now drops
  `console_error_samples` first, then `test_environment`, then shortens
  `first_failure` text, and only then falls back to the reduced form. Dropped
  fields are listed in `compact_omitted_fields` with `compact_truncated: true`.
  The reduced form keeps `test_verdict`, `total`, `passed`, `failed`,
  `skipped`, `failure_count` and the console error pressure fields.
- `unity.editor.quit` now runs when the editor is in the background. On Unity
  `6000.0.58f2` on macOS, Unity skipped `EditorApplication.delayCall` while the
  editor was in Edit Mode and was not the active app, so a quit sent to an
  unfocused editor was acknowledged and never ran. The quit now fires from a
  one-shot `EditorApplication.update` tick after the response is written. The
  quit intent is kept in `SessionState` for 120 s so that it survives a domain
  reload; that part is covered by EditMode and unit tests only and was not
  shown live. The journal records `editor_quit_executing` (or
  `editor_quit_expired`), and the acknowledgement (the bridge's reply that it
  accepted the quit) adds `quit_mechanism: editor_update_one_shot`,
  `quit_expires_at_utc`, `editor_pid`, `editor_application_focused`,
  `is_playing` and `scene_dirty`. Older packages report `quit_mechanism:
  legacy_delay_call`. `EditorApplication.Exit` is still forced and discards
  unsaved scene or Prefab Mode changes without a prompt. That is unchanged, but
  the quit now actually happens while the editor is unfocused, so check
  `scene_dirty` in the acknowledgement.
- Behaviour change: `request-editor-quit` now waits for the editor process to
  exit by default (`--exit-timeout-ms` default 30000). Before, it returned at
  the acknowledgement unless `--wait-for-exit` was passed. If the editor is
  still running, the command exits non-zero with `editor_quit_ack_without_exit`
  and reports `editor_pid`, `live_project_editor_pids`,
  `quit_executing_observed`, `quit_expired_observed`,
  `editor_application_focused` and `scene_dirty`. It sends no signal. The
  recovery command is `restore-editor-state --require-closed` for a host-opened
  editor; otherwise close the editor by hand and run `verify-editor-closed`.
  `--force-after-ms` is reported as `explicit_escalation_command`. A project
  still pinned to the v0.3.84 package uses the old `legacy_delay_call` quit.
  With the editor unfocused in Edit Mode, that quit does not run, and the
  command fails after about 30 s with `editor_quit_ack_without_exit`; a focused
  editor still quits. Update the package pin together with the host.
  `--no-wait-for-exit` restores the old ack-only result as
  `closeout_classification: quit_ack_unverified` with
  `process_exit_verified: false`. A quit the bridge rejects now fails at once
  with `editor_quit_request_rejected` (`closeout_classification:
  quit_request_rejected`, `quit_request_error_code`) instead of waiting for an
  exit that was never scheduled. Only an explicit `--force-after-ms` still
  escalates (`quit_rejected_force_terminated`).
- `unity.game_view.configure` now selects only fixed-resolution Game View
  sizes. It used to accept the first size with matching width and height of any
  type, so `9x16` selected Unity's built-in `16:9 Portrait` aspect-ratio preset
  and reported `resolution_applied`. An aspect-ratio-only match now returns an
  error that explains the preset is not a fixed resolution. With
  `allowCreateCustomSize`, a fixed custom size is created instead. The resolved
  `game_view` adds `preset_kind` (`fixed_resolution`, `aspect_ratio`, `free`,
  `unknown`). If Unity's Game View internals lack `GameViewSize.sizeType`, the
  capability now reports unsupported instead of adding duplicate custom sizes.
- Recovery and next-action commands printed by the host now start with the
  quoted absolute path of the launcher, so they can be pasted and run outside
  the project directory. PowerShell commands get a `& ` prefix. This covers
  `recommended_recovery_command`, `recovery_command`, `cleanup_command`,
  setup-plan manual actions and `recommended_refresh_command`; cancel,
  quit-closeout and Play Mode cleanup commands also include a quoted project
  root. An unknown, missing or mismatched launcher path falls back to the bare
  launcher name, which does not run from an arbitrary directory. Only runs on
  macOS from the home directory were checked live; cmd and PowerShell quoting
  were not run live. Restart MCP clients to pick this up. After upgrading an
  installed launcher, restart twice, because the first start still runs the
  previous refresh launcher.
- Compact `ensure-ready` output no longer reports a declared package as missing.
  `package_import_state.dependency_declared` now reads the manifest
  declaration, so a git-pinned dependency no longer shows `false` while
  `status-summary` reports it ready. `diagnostic-retro-bundle` package entries
  now carry the real `manifest_declared`, `dependency_mode` and `alignment`
  fields.
- Documentation separates the focused `v0.3.84` checks from older
  multi-version measurements and reports the actual host test pass/skip totals.

### Validation and limitations

- Host Python suite: 1279 tests OK, 14 skipped on macOS. Release safety, docs
  freshness and version consistency checks passed. Remote CI on Windows, Ubuntu
  and macOS runs after the push and had not run when these notes were written.
  Remote Unity Package CI remains waived because its runner has no Unity
  license.
- Live checks on macOS with Unity `6000.0.58f2` in two consumer projects:
  package EditMode self-tests `186/186` with `console_error_pressure_detected`
  false; a 428-test PlayMode suite with 426 passed, 2 skipped, 0 failed in
  237 s and pressure false (before this release it reported pressure true from
  errors the tests expected); a 39-test PlayMode fixture whose test expects one
  exception, `39/39`, pressure false, `expected_by_test` 1 (previously pressure
  true).
- `test_environment` was correct at the `1080x1920` and `1440x3200` fixed
  presets and under an aspect-ratio preset (`render_matches_preset` empty). A
  layout test that fails at `1440x3200` shows the 20:9 render size in its own
  result. Request final status for a completed run returned that run's own
  counts after later runs. Printed recovery commands ran unchanged from the
  home directory on macOS.
- Editor quit while unfocused in Edit Mode: on v0.3.84 the quit was
  acknowledged but the editor did not exit (20-30 s, then ack-without-exit).
  With this release the editor exited in about 1.4-1.8 s without SIGTERM on a
  fresh editor, after a PlayMode run, after a refresh and after a forced domain
  reload (6 runs). In the domain reload case the quit was sent after the reload
  finished. One more run used `--no-wait-for-exit`; that mode does not check
  process exit, so it is not part of the exit times above.
- `unity.game_view.configure` with `9x16` now returns the explanatory error
  instead of selecting `16:9 Portrait`; `1080x1920` and `1440x3200` still
  select fixed presets.
- Not verified live: a post-reset recovery wait longer than 300 s (the longest
  live suite took 250 s; covered by host unit tests only); a quit armed before a
  domain reload and fired after it (EditMode and unit tests only); Unity 2021.3
  (only compiled offline at C# 9 against 2021.3 assemblies); Windows and Ubuntu
  editors; printed commands in cmd and PowerShell on Windows hosts;
  `allowCreateCustomSize: true` after an aspect-ratio-only match; and quit with
  a dirty scene.

## 0.3.84

Release tag: `v0.3.84`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.84
```

Developers could mistake empty error fields for failed tests, or idle Unity state
for a completed refresh after a domain reload. This release makes those verdicts
explicit and preserves real click and capture evidence during UI validation.

### Changed

- Compact terminal results ignore semantically empty error fields while preserving
  failed operation/test statuses and nonzero process exits. Passing test totals
  no longer appear as a tool failure solely because Unity serialized empty error fields.

- UI clicks reconcile the existing Game View's screen context before projecting
  the target and running EventSystem raycasts. Fixed portrait presets and zoom
  stay unchanged; unresolved coordinate mismatches return an explicit refusal,
  and real overlays still block delivery. Click receipts include the original
  dimensions, synchronization result and pointer coordinates.
- Scenario refresh completion now requires the same request's settled evidence
  plus stable idle ticks. Lost evidence remains unresolved, rather than becoming
  success from idle alone. Summaries distinguish applied and pending project
  actions and separate execution from settle waiting; unavailable elapsed time
  is explicitly unmeasured instead of a stale or misleading zero duration.
- Startup diagnostics distinguish Safe Mode prompts, entered mode and exit
  markers. Changed provisional blockers can appear on stderr while readiness
  continues; a moving log no longer implies an early terminal dialog failure.
- Opt-in host timing reports measured phases and the unattributed remainder.
  Context discovery now reads the request journal once per stale-artifact
  inspection instead of once for every candidate, preserving evidence order
  without a persistent cache.
- Prefab render results distinguish a written capture from visual acceptance.
  The operator recipe covers visible preview content, delayed UI transitions,
  terminal reconciliation, scoped queries and compile-first validation.

- Cancel superseded discovery, site UI, and integration CI runs for the same
  pull request. Keep all platform tests and independent push, tag, and manual
  evidence runs; release and deployment workflows are unchanged.

### Validation and limitations

- Focused live checks on macOS with Unity `6000.0.58f2`: refresh EditMode
  `29/29`, prefab EditMode `23/23`, fixed-portrait PlayMode `4/4`, and asynchronous
  interaction PlayMode `4/4`, without skips. Portrait clicks covered three canvas
  modes and a real occluder at `1440x3200`, zoom `0.35`, on the primary display.
- A no-reload refresh completed with matching identity. A controlled domain
  reload produced explicit unresolved accounting without replay. Runtime and
  test-assembly compile-negative fixtures failed; restored controls passed.
- These local checks do not establish other Unity versions, operating systems,
  secondary displays, or full application acceptance. Remote Unity Package CI
  remains waived because its runner has no Unity license.
- Host timings exclude launcher startup and client latency. Prefab capture
  production does not itself establish visual acceptance.

## 0.3.83

Release tag: `v0.3.83`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.83
```

### Why this matters

- `batch-compile` and the other `batch-*` helpers opened a GUI editor instead
  of running Unity batchmode on projects whose licensing probe had once merely
  run out of time. The probe classifier read the routine
  `[Licensing::IpcConnector] Channel ... doesn't exist` startup line as
  `licensing_client_ipc_failure`, recorded `batchmode_supported=false`, and the
  project-local cache reused that verdict indefinitely, so a later proven
  probe on a sibling project never reached it. When such a project also had
  compile errors, the GUI editor showed Unity's Safe Mode dialog, and the
  compile refusal the bridge returned was dropped from the batch summary,
  which reported only `gui_operation_failed` with `unity_outcome=unknown`.
- `unity_prefab_mutate`, and the transient overrides of `unity_prefab_render`,
  could not assign a sprite from a texture imported in single-sprite mode. In
  that mode the `Texture2D` main asset and its `Sprite` sub-asset share one
  name, and the lookup returned the first object with the requested name, which
  is the texture. `path#Name`, `assetSubAssetName`, a plain path and a GUID all
  failed as `prefab_mutation_asset_type_mismatch` ("... is a Texture2D, which
  is not in the type chain of the declared Sprite field"), and the mutator's
  own inverse patch for such a sprite (`restoreValue: "path#Name"`) could not
  be replayed.

### Changed

- Released `v0.3.83` package metadata, server metadata, package manifests, and Git UPM examples.
- The batchmode probe classifier no longer counts the routine
  `[Licensing::IpcConnector]` lines that every editor start writes (`Channel
  ... doesn't exist`, `Successfully connected to`, `channel disconnected
  successfully`) as `licensing_client_ipc_failure` evidence. The blocker
  patterns themselves are unchanged, so connection-loss, reconnection-failure
  and other IPC failure lines classify as before. A probe that times out, or
  exits non-zero, with only those routine lines is `unknown_batch_failure`
  (`batchmode_supported=null`, `recommended_execution_lane=batch_diagnostic_required`),
  so `--batch-fallback-mode auto` tries the batch lane instead of GUI.
- License capability cache: a proven `batchmode_supported=true` verdict for
  the same Unity executable and version is shared across projects. A project
  whose own verdict is missing, inconclusive or negative adopts a newer proven
  host-wide verdict (`probe_skipped_reason=host_probe_cache`), so one proven
  probe lifts every sibling project onto the batch lane. Negative verdicts
  stay project-local and are re-probed after 24 hours, but only when no Unity
  editor is live; while an editor is live, or process visibility is
  unavailable, the stale verdict is reused with `cache_verdict_stale=true` and
  `probe_skipped_reason=stale_cache_editor_live`, so the lane never changes on
  a busy host. Proven and inconclusive verdicts do not expire.
  `--refresh-license`, the `licensed_editor_live` skip, `licensing_busy` and
  the Hub channel forwarding are unchanged.
- A GUI fallback whose bridge operation returns an error carries that error
  into the batch summary as `gui_operation_error_code` and
  `top_actionable_error` (also in the terminal record and the compact CLI
  output), for example the bridge's "Unity has compilation errors" refusal.
- Asset-typed object references in `unity_prefab_mutate` and
  `unity_prefab_render` overrides resolve against the field's declared type. A
  named sub-asset (`assetSubAssetName` or a `path#SubAsset` suffix) prefers
  the same-named object whose type fits the field, so a single-mode sprite
  resolves to the `Sprite`, not its `Texture2D`. A plain path or GUID whose
  main asset does not fit the field resolves to the only sub-asset that does,
  so a texture path assigns its sprite. When several sub-assets fit, as in a
  sliced sheet, none is guessed: the write still fails as
  `prefab_mutation_asset_type_mismatch` until a sub-asset is named. A name
  that matches only objects of the wrong type keeps
  `prefab_mutation_asset_type_mismatch`, and a name that matches nothing keeps
  `prefab_mutation_asset_not_found`.

### Validation

- Host Python suite on macOS: 1161 tests, OK (14 skipped).
- Classifier replay over the 27 real probe logs on the development host: the
  15 timed-out logs that carried the false `licensing_client_ipc_failure`
  verdict now classify as `unknown_batch_failure`, the one log with a genuine
  connection-loss message keeps `licensing_client_ipc_failure`, and the 11
  finished logs are unchanged.
- Live: `license-capabilities` on a project holding a 20-day-old negative
  verdict adopted a sibling project's proven verdict from the previous day
  (`from_cache=true`, `probe_skipped_reason=host_probe_cache`,
  `recommended_execution_lane=batch`) without launching Unity.
- Host Python suite on macOS after the asset-reference change (tool
  description and its `tools/list` parity baseline): 1162 tests, OK (14
  skipped).
- Package EditMode self-tests on Unity `6000.0.58f2` in a uGUI consumer
  project resolving the local package source: `XUUnity.MCP.SelfTest` 182/182.
  New fixtures: a single-mode sprite texture (resolve by name, resolve by plain
  path, wrong-type name match) and an asset holding two meshes under a
  non-mesh main asset (ambiguous plain path).
- Mutation reds on `XUUnity.MCP.PrefabMutation` (25 tests): restoring the
  previous lookup fails exactly the by-name and plain-path sprite tests with
  the original "is a Texture2D" message; dropping the single-fit check fails
  only the ambiguous-mesh test; dropping the wrong-type name fallback fails
  only the wrong-type test (`prefab_mutation_asset_not_found` instead of
  `prefab_mutation_asset_type_mismatch`).
- Live on Unity `6000.0.58f2`: a `unity_prefab_mutate` preview against a
  project texture imported as a single sprite resolved `path#Name`,
  `assetSubAssetName` and the bare GUID to its `Sprite`, and a
  `unity_prefab_render` override with `path#Name` rendered that sprite.
  This change was not run on Unity `2022.3`.

### Known limitations

- `Unity Package CI` stays waived (no runner Unity license), so the package
  EditMode proof for this release is the local consumer-project run above,
  on Unity `6000.0.58f2` only.
- A plain path to a texture with several sprites (a sliced sheet) still
  needs a sub-asset name; the lookup refuses to pick one.
- A project with no license verdict still takes the GUI lane while another
  licensed editor is live, a successful batch run does not yet record a
  proven verdict, and the batch lane does not forward `-licensingIpc`.

## 0.3.82

Release tag: `v0.3.82`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.82
```

### Why this matters

- `unity_ui_click` refused a common uGUI button shape that a real finger clicks
  fine: a `Button` whose own `Image` is an alpha-0 hit area (`raycastTarget`
  on) with a visible child icon that does not take raycasts. The target read
  `visible=false` and was refused as `ui_target_not_visible`, and selecting the
  icon instead was refused as `ui_target_does_not_block_raycasts`, so the only
  way through was a temporary project hook that called the production API.

### Changed

- Released `v0.3.82` package metadata, server metadata, package manifests, and Git UPM examples.
- `unity_ui_click` gates on pointer reachability instead of render alpha. After
  the handler is resolved it looks for a `Graphic` that a real pointer at the
  target's centre would land on: the target's own, or any `Graphic` under the
  handler whose click bubbles to it. The check applies the `GraphicRaycaster`
  and `Graphic.Raycast` filters (`raycastTarget`, active and enabled, an active
  owning `Canvas` with an enabled `BaseRaycaster`, `CanvasRenderer.cull`,
  `raycastPadding`, enabled `CanvasGroup.blocksRaycasts` with
  `ignoreParentGroups` and override-sorting canvases, `Image` alpha hit test
  and other `ICanvasRaycastFilter` components) with the event camera
  `GraphicRaycaster.eventCamera` would use. Depth and occlusion stay with the
  existing live `EventSystem.RaycastAll`.
- The click payload adds `pointer_targetable`, `pointer_target_status`,
  `pointer_target_path`, and `pointer_target_blocked_by`. When the `Graphic`
  carrying the click renders nothing it adds `transparent_hit_area`,
  `transparent_hit_area_evidence` (`visible_descendant_renders` with
  `transparent_hit_area_visible_path`, or `no_visible_descendant` plus the
  `ui_click_transparent_hit_area_without_visible_content` warning). The click
  is still delivered either way.
- Active UI tree nodes with a uGUI `Graphic` and requested bounds report
  `pointer_targetable` and `pointer_target_status` for their own `Graphic` at
  their centre; inactive nodes, prefab-asset nodes, and reads without bounds
  stay `not_evaluated`. `visible` keeps its render-visibility meaning for
  `requireVisible`, snapshot signatures, and region explanations. The scenario
  `ui_click` step block and the host interaction record carry
  `pointer_target_status`, `pointer_target_blocked_by`, `transparent_hit_area`,
  and `transparent_hit_area_evidence`.
- Refusals: an inactive target stays `ui_target_not_visible`, and so does a
  render-invisible target unless it is interactable, has a click handler, and a
  pointer target reaches that handler, so hidden panels and hidden disabled
  buttons refuse exactly as in `v0.3.81`. A visible target nothing reaches is
  `ui_target_does_not_block_raycasts` when a `CanvasGroup` blocks it and the
  new `ui_target_not_pointer_targetable` otherwise (for example an alpha hit
  test that rejects the pixel, a `RectMask2D` that excludes the centre, or a
  canvas without a `GraphicRaycaster`).
- A `Graphic` counts as rendered only when its colour, its `CanvasRenderer`
  alpha and colour (`CrossFadeAlpha`/`CrossFadeColor`), culling, and its
  `CanvasGroup` chain all leave it visible.
- An `Image` whose sprite texture is not readable or is Crunch-compressed is
  accepted without sampling, matching Unity, which accepts it after logging an
  error, so UI reads never write that error to the console.

### Validation

- Host Python suite on macOS: 1157 tests, OK (14 skipped).
- Package EditMode self-tests in scaffolded consumer projects through the
  wrapper's GUI fallback lane: Unity `6000.0.58f2` uGUI 178/178, Unity
  `2022.3.67f2` uGUI 178/178, Unity `6000.0.58f2` no-uGUI 128/128.
- Mutation reds on the `XUUnity.MCP.UiRenderClick` category (taken before the
  review fixes, 20 tests then): restoring the render-alpha gate fails the two
  transparent-hit-area tests; restoring the target CanvasGroup gate fails the
  icon-child test and the hidden-target refusal-precedence test; skipping the
  alpha hit test fails only the alpha hit test case. The review-fix pass added
  fixtures for `canvas_group_blocks_raycasts`, `raycast_filter_rejected`,
  `outside_raycast_area`, `no_pointer_targetable_graphic`, `graphic_inactive`,
  and `no_raycaster` without re-running the mutations.
- PlayMode on Unity `6000.0.58f2`: the uGUI PlayMode assembly passes 17 with
  2 environment skips, and the transparent-hit-area test run alone passes 1/1:
  a live `EventSystem` raycast reaches an alpha-0 `Image` with
  `cullTransparentMesh` stacked over an opaque button and resolves to its
  handler (`event_system_raycast_resolves_to_handler`). PlayMode was not run
  on `2022.3`.

### Known limitations

- The static gate does not model `Graphic.depth` (a Graphic the canvas has not
  drawn yet) or cross-canvas sort order; those stay with the live raycast, and
  without an `EventSystem` the click still carries a synthesized raycast and the
  existing `ui_click_pointer_raycast_synthesized` warning.
- `transparent_hit_area_evidence` counts any active, unculled descendant
  `Graphic` with positive alpha as rendered content; an empty `Text` or a
  sibling drawn over the hit area is not distinguished.
- Unity Package CI is still waived, so the Unity counts above are local evidence.
- The fix was not re-checked live in the consumer project that reported the
  refusal: that project had already worked around it with a hit-area alpha of
  1/255, and its gameplay was not reachable in the editor at release time. The
  alpha-0 case is covered by the scaffolded-project tests above.

## 0.3.81

Release tag: `v0.3.81`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.81
```

### Why this matters

- A one-hour consumer session on `v0.3.80` completed every Unity request, yet the
  wrapper reported three failures Unity had already resolved (a readiness verdict
  after the editor left Safe Mode, a scenario compile dispatched into a
  recompiling editor, and a frozen-editor recovery for a slow import) and the
  operator path lacked four evidence surfaces (a complete failure list, a
  complete anchored log search, a session-bound console search, and a way to
  read a serialized asset field). Each cost extra tool rounds or a raw 55 MB log
  read.

### Changed

- Released `v0.3.81` package metadata, server metadata, package manifests, and Git UPM examples.
- `ensure-ready` no longer fails on the `Exiting safe mode` line: it classifies
  as `compile_errors_after_safe_mode_exit`, the readiness wait keeps polling
  while Editor.log still moves, `startup_safe_mode_dialog_observed` is raised
  only once the log has been quiet for 20 s with the dialog markers present (or
  at the deadline, with `dialog_block_basis`), and a healthy bridge whose editor
  still reports compile errors returns `verdict=ready_with_compile_errors`
  with `startup_log_observation` and the `request-project-refresh` recovery.
- Compact EditMode/PlayMode test payloads, `request-final-status`, and the
  compact terminal envelope carry `failures[]` (up to 25 name/message rows),
  `failure_count`, `failures_truncated`, and `test_result_path`;
  `first_failures` stays for compatibility.
- The scenario `compile_player_scripts` step waits for editor idle (compile,
  update, domain reload, package, and import activity) before it dispatches,
  retries one `editor_busy` refusal, reports `dispatch_gate_wait_seconds`,
  `dispatch_attempt_count`, and `dispatch_gate_busy_observed`, and fails as
  `compile_dispatch_gate_timeout` when idle never arrives. An `apply_then_gate`
  profile hook now needs only `status` and `compile_player_scripts` after it;
  the `wait` step is optional.
- Anchored `unity_console_grep` / `request-console-grep` search the whole
  anchored scope up to the 10,000,000-character hard cap when `maxSearchChars`
  is omitted (`search_window_auto_extended`, `requested_search_chars`); an
  explicit budget still bounds the window. `source=console` and scenario
  `console_grep` steps accept `since=playmode_start`, backed by a console-buffer
  anchor captured on Play Mode entry, and report `since_anchor_resolved`,
  `since_anchor_reason`, `since_scope_complete`, and `search_verdict`.
- `editor_idle_timeout` details classify a live editor pid whose heartbeat is
  stale for at most 600 s during import, update, compile, package, or
  domain-reload activity as `editor_busy_heartbeat_stale` with
  `retry_recommended=true` and `wait_for_editor_idle_then_retry`; longer stalls,
  dead pids, and idle busy reasons stay `editor_state_frozen`. The stderr
  failure line and compact envelopes carry `retry_recommended`. A GUI-fallback
  lane that already quit the editor it opened rewrites the recovery advice to
  `retry_same_command` with `editor_quit_by_wrapper=true`.
- Batch and GUI-fallback summaries carry one lane-independent
  `terminal_record` (`lane`, `compile_status`, `error_count`,
  `rebuilt_assembly_count`, `cached_assembly_count`, `license_blocker_code`,
  `lane_fallback_reason`, ...), also emitted as the last progress NDJSON line
  (`event=batch_terminal_record`) and in the compact CLI output; the
  multi-project runner reads it plus `error_code` and `retry_recommended` into
  each project status and the summary line.
- A reconciled PlayMode test result labels the post-run domain reload
  `expected_domain_reload` with
  `lifecycle_churn_classification=expected_playmode_exit_domain_reload`
  instead of `stale_risk`; EditMode churn and unreconciled results keep
  `stale_risk`.

### Added

- `unity_asset_snapshot` / `unity.asset.snapshot`: a read-only, depth-limited
  snapshot of the serialized fields of a ScriptableObject or any other main
  asset as path/type/value rows, with array sizes, bounded array elements, and
  object references rendered as `type:name@path`, so a configuration question
  is answered without Play Mode or asset YAML.

### What this gives developers

- Fewer false failures: an editor that recovered on its own, a compile that only
  needed to wait, and a slow import are no longer reported as manual-recovery
  incidents.
- Fewer evidence rounds: every failure, the whole play session, the current
  console session, and a serialized asset field are readable from the tool
  surface instead of the raw log or the asset file.

### Validation

- Host suite: `1156` tests OK with `14` expected platform skips; the new
  `tests/test_retro_readiness_and_evidence_surfaces.py` reproduces each retro
  case (classifier, readiness wait, compact failures, expected reload, grep
  auto-extension, retry hint, GUI-lane quit annotation, terminal record); the
  tool-list parity fixture was regenerated for the added tool.
- Live consumer hub project on Unity `6000.0.58f2` in devmode: package EditMode
  self-tests `128/128`, `6/6`, and `39/39` including seven new tests (validator
  sequence, dispatch-gate timeout, console anchor, asset snapshot); a profile
  hook that changed scripting defines followed by only a 2 s wait let the
  compile step gate for `16.0` s (`dispatch_gate_busy_observed=true`, one
  attempt) and compile `87` rebuilt / `189` cached assemblies with zero errors,
  the scenario passing in `41` s where the retro's run failed with
  `editor_busy`; a play smoke `console_grep since=playmode_start` resolved the
  anchor with a complete scope (`64` matches, an absent marker `not_matched`);
  `unity_asset_snapshot` read an enum override field from the consumer's build
  configuration asset without Play Mode.

### Known limitations

- The 600 s retry bound for a stale heartbeat comes from two observations
  (180 s stalls that recovered on re-run, a 1522 s stall that was frozen); it is
  a classification boundary, not a measured editor limit.
- The console-buffer anchor survives domain reloads through `SessionState`, but
  items logged between Play Mode entry and the reload are not retained by the
  recreated buffer; the payload says so with `console_buffer_recreated_after_anchor`.
- Hosted Unity Package CI remains waived; the package proof above is a local
  devmode run.

## 0.3.80

Release tag: `v0.3.80`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.80
```

### Changed

- Released `v0.3.80` package metadata, server metadata, package manifests, and Git UPM examples.

### Why this matters

- Receipt metadata could hide warnings, cached-only compilation or post-settle
  errors in a saved Unity helper response and incorrectly pass release acceptance.

### What changed

- The offline evaluator now takes diagnostics, rebuild measurements, test counts,
  post-settle errors and execution blockers directly from the saved helper
  response. Metadata cannot replace missing measurements with passing claims.

### What this gives developers

- Acceptance follows the saved Unity evidence even when receipt metadata
  contradicts it. Raw receipts keep their existing producer-supplied facts.

### Validation

- Full host suite: `1134` tests OK with `14` expected platform skips;
  focused offline evaluator suite: `38` tests passed. The new regression cases
  reproduce contradictory warning, rebuild, test-count, post-settle and timeout
  metadata. No Unity execution was needed for this offline-only change.

### Known limitations

- This change checks saved evidence; it does not run Unity or attest that an
  operator-supplied raw receipt is truthful. Package-scoped warning evidence
  requires a separate raw receipt with ownership evidence.
- Hosted Unity Package CI remains waived because runner license secrets are
  absent; there is no hosted EditMode/PlayMode proof for this release.

## 0.3.79

Release tag: `v0.3.79`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.79
```

### Changed

- Released `v0.3.79` package metadata, server metadata, package manifests, and Git UPM examples.

### Added

- Offline validation-acceptance evaluator
  `scripts/testing/evaluate_validation_evidence.py` with strict plan, receipt
  and acceptance-report schemas under `templates/workflows/`. It joins an
  owner plan with saved helper responses or a consumer release verdict,
  matches rows on exact stage, dimensions, scene and execution channel,
  applies warning/rebuild/test/semantic policy separately from the operation
  outcome, keeps the full required denominator, marks reused evidence, and
  prints one bounded compact envelope. Exit `2` is invalid input and is never
  a blocked row.

### What this gives developers

- A compile with one warning under a zero-warning policy, an APK build
  offered for a device-runtime row, or helper health offered as native
  MCP-client proof can no longer be summarized as release acceptance; the
  report says `1/2 pass, 1 blocked` with a stable reason code.

### Validation

- Host suite: `1132` tests OK with `14` expected platform skips, including
  `36` focused validation-acceptance tests (policy, path safety, adapters,
  compact bound, CLI exit contract). A reference consumer release verdict
  re-evaluated to its own denominator (`40` platform rows: `23` pass of which
  `15` reused, `17` blocked). Unity was not launched; this change has no
  bridge or transport effect.
- Public site checks passed `42/42` across desktop, mobile, and narrow browser
  profiles. The source installer also completed the required Codex and Claude
  launcher refresh before the final test run.

### Known limitations

- Hosted Unity Package CI remains waived because its runners do not have Unity
  license secrets. This release has no CI-recorded EditMode or PlayMode proof
  for the release SHA; the change itself is an offline evidence evaluator and
  did not launch Unity.

## 0.3.78

Release tag: `v0.3.78`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.78
```

### Why this matters

- The multi-project batch compile runner can intentionally close an editor that
  it previously opened so a closed-project batch lane can start. That behavior
  was described in help, but the live output and final summary did not say when
  it actually happened.

### What changed

- Released `v0.3.78` package metadata, server metadata, package manifests, and
  Git URL package manager examples.
- Multi-project batch compile output now prints a
  `BATCH_EDITOR_CLOSE_NOTICE` immediately after a verified editor close and
  before compilation continues. Per-project and aggregate summaries retain the
  editor process id, closeout classification, close path, and a readable
  side-effect notice. Missing recovery evidence remains `unavailable` instead
  of being reported as no close.

### What this gives developers

- Developers can see an editor-close side effect as soon as it happens and can
  trace the exact process in the saved batch results instead of discovering the
  close after the compile has already started.

### Validation

- The full host suite passed `1096` tests with `14` expected platform skips;
  focused runner and process-contract coverage passed `21/21`; and public site
  checks passed `42/42` across desktop, mobile, and narrow browser profiles.
- A Unity `6000.0.58f2` package consumer passed the live batch compile matrix
  `6/6` with no warnings. That run also proved that an explicit no-close receipt
  is reported as `editor_closed_before_batch=false`.

### Known limitations

- This release does not infer editor-close results from a successful recovery
  exit code. Missing, malformed, or incomplete closeout evidence stays
  unavailable. The actual close-notice path is covered deterministically; the
  live Unity run did not need to close an editor.

## 0.3.77

Release tag: `v0.3.77`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.77
```

### Changed

- Released `v0.3.77` package metadata, server metadata, package manifests, and Git UPM examples.

### Fixed

- Editor-log health diagnoses now identify themselves as heuristic pattern
  matches. The `-accept-apiupdate` launch flag no longer counts as evidence of
  an API Updater dialog, while real updater markers beside that flag still do.
  This prevents the non-interactive recovery flag from being reported as the
  startup problem it was supplied to avoid.

## 0.3.76

Release tag: `v0.3.76`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.76
```

### Changed

- Released `v0.3.76` package metadata, server metadata, package manifests, and Git UPM examples.

### Why

- A Unity project could remain blocked by a compiler error captured before the
  developer fixed the named source file. The host treated that undated cache as
  current, while idle timeouts repeated an old busy reason without saying when
  it was observed or whether the editor process and heartbeat were still live.
- Recovery output was also incomplete: wrapper help omitted supported commands,
  readiness could recommend running readiness again, pre-submission refusals
  were absent from the journal, and a successfully delivered zero-test run could
  look like a passing test from completion status alone.

### Fixed

- Compiler diagnostics now carry their capture time and bridge generation.
  Source changes, unknown capture metadata, and prior-generation diagnostics
  trigger one project refresh; the original compile-gated operation runs only
  after a confirmed clean post-settle verdict. Fresh compiler errors still stop
  before submission with a literal recovery command.
- Idle timeouts now report editor PID liveness, frozen-state classification,
  the last busy detail and its timestamp. Host-side compile and idle refusals
  write atomic `request_refused` events without pretending that Unity received
  a request.
- Completion journal events retain the actual error reason and a separate test
  verdict, so transport success cannot hide `test_filter_no_match` or a failed
  test result.
- Wrapper help is generated from all 77 parser commands and includes their
  required arguments. Readiness, compile and idle guidance use one recovery
  command renderer, while missing or empty project-action catalogs point to the
  existing hook scaffold.
- Optional uGUI capabilities now distinguish a missing dependency from an
  installed package whose optional MCP assembly did not register. That optional
  failure stays local instead of degrading unrelated bridge operations, and the
  probe is invalidated when the bridge generation changes.
- Setup reports when a running editor still needs to import and attach a newly
  declared bridge package. It recommends an out-of-band restart only when a
  normal import or refresh does not attach the bridge.

### Validation

- The final host suite passed `1093` tests with `14` expected platform skips.
- Unity `6000.0.58f2` passed `121/121` package EditMode tests in a clean
  no-uGUI project. A separate uGUI fixture reproduced the old false
  missing-dependency diagnosis, verified the corrected
  `disabled_unregistered` state with healthy core operations, and returned to
  supported after the optional assembly was restored.
- A live bridge refused one fresh compiler error, then—after the source was
  fixed without a manual refresh—performed one refresh and passed the requested
  test. An isolated mutation check proved that removing the source-mtime gate
  makes the intended regression test fail.

### Known limitations

- Hosted Unity Package CI remains waived because its runners do not have Unity
  license secrets. The local Unity run covers `6000.0.58f2`; this change does not
  add current editor evidence for every supported Unity version or host OS.
- The historical evidence establishes an inline Android build crash context,
  but it does not establish the native fault's root cause or explain why a
  previously reported build artifact was later absent.

## 0.3.75

Release tag: `v0.3.75`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.75
```

### Changed

- Released `v0.3.75` package metadata, server metadata, package manifests, and Git UPM examples.

### Why

- Release version synchronization could relabel older measured validation rows as evidence for the new release
  even when those Unity checks had not been rerun. That turned a stale documentation label into a false public
  test claim.

### Fixed

- Release docs can now mark a line as historical evidence so future version bumps preserve the release that
  actually produced its measurements. The rebuilt/cache and compact-batch rows that exposed the defect are
  corrected and protected by regression tests.

### What this gives developers

- Validation tables keep pointing to the release that actually ran each measurement, so maintainers and Unity
  developers can distinguish current release proof from useful historical evidence.

### Validation

- Focused release-version and release-commit coverage passed `40/40`. The full host suite passed `1076` tests
  with `14` expected platform skips, and both desktop and narrow site lanes passed `42/42` checks.

### Known limitations

- Historical evidence still needs an explicit maintainer marker; the tooling cannot infer whether an arbitrary
  versioned sentence records a measurement or describes the current release.
- Unity Package CI remains waived because the hosted runners do not have Unity license secrets. This release
  changes release tooling and documentation, not Unity package runtime behavior; no new Unity editor run was
  claimed for this slice.

## 0.3.74

Release tag: `v0.3.74`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.74
```

### Changed

- Released `v0.3.74` package metadata, server metadata, package manifests, and Git UPM examples.

### Why

- Concurrent project checks could launch several Unity license probes at once, while a GUI editor launch
  could race those probes. On macOS, Hub discovery could also forward the operating-system pipe name even
  though the editor expects its normalized channel name. The resulting failures looked like missing or
  lost licensing connections and made multi-project automation unreliable.

### Fixed

- Hub licensing discovery now preserves a redacted fingerprint of the discovered pipe while forwarding the
  normalized editor channel. Launch evidence verifies that the editor connected to that exact channel.
- Batch license probes now share a per-user host lock and executable/version cache across projects and helper
  processes. Waiting callers reuse the completed probe, and GUI launches fail promptly with
  `licensing_busy` while a probe owns the lane.
- A verified licensed editor can satisfy GUI admission without being misreported as proof of batch
  entitlement. Status, readiness, and launch summaries expose `license_state`, the redacted channel
  fingerprint, and whether a probe is active.
- Licensing-client connection loss and failed reconnection now make readiness fail closed until fresh
  entitlement evidence confirms recovery. Externally launched editors receive an explicit recovery route.
- Bridge recovery uses the supported `setup-plan` / `setup-apply` flow, and build summaries separate recovered
  licensing startup errors from build errors while retaining Unity's original total.

### Validation

- The full host suite passed 1,074 tests with 14 expected platform skips; focused licensing regressions passed
  44 tests.
- Live Unity `6000.0.58f2` validation restored two GUI editors with licensed entitlement and an exact forwarded
  channel match. A 12-project contention sweep launched one real probe, served 11 waiters from its cache, and
  refused a competing GUI launch with `licensing_busy` in 0.0019 seconds.

### Known limitations

- The real batch probe timed out on this host, so batch entitlement remains unproven. The licensed GUI lane
  remains the verified fallback, and four-project operation is supported through serialized admission rather
  than four simultaneous license probes.
- Hosted Unity Package CI remains waived because no Unity license secrets are configured for the runners.

## 0.3.73

Release tag: `v0.3.73`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.73
```

### Changed

- Released `v0.3.73` package metadata, server metadata, package manifests, and Git UPM examples.

### Why

- A passing compile matrix could not say whether Unity rebuilt the assemblies under test or reused cached
  results. That made a green error/warning report easy to overread as proof that a recent source edit had
  actually been compiled.

### Added

- Direct and matrix compile results now report `rebuilt_assembly_count`, `cached_assembly_count`,
  `rebuild_evidence_status`, and `rebuild_evidence_basis`. Unity `2022.1+` uses its native
  `assemblyCompilationStarted` and `assemblyCompilationNotRequired` events, so the evidence follows Unity's
  own rebuild decision instead of guessing from output files or log text.
- Compact MCP, batch, and multi-project summaries preserve the same rebuild/cache counts. Matrix compact
  output also keeps a bounded per-configuration evidence list, while the full result retains every row.

### Validation

- The full host suite passed `1058/1058` tests with `14` expected platform skips, and the public-site
  Playwright suite passed `42/42` checks.
- Current-source package EditMode tests passed `161/161` on Unity `2022.3.62f3` and `161/161` on Unity
  `6000.0.58f2`. Live player-script compile responses reported `9` rebuilt / `30` cached assemblies on
  Unity `2022.3.62f3` and `76` rebuilt / `181` cached assemblies on Unity `6000.0.58f2`, each with zero
  compiler errors or warnings and `rebuild_evidence_status: measured`.
- Work-commit Integration Tests, Discovery Checks, Site UI Checks, and GitHub Pages deployment passed for
  `1f836abfaae0cd2d07b29fe1ace69f97e14171a1` before the release sweep.

### Known limitations

- Unity `2021.3` exposes the rebuild-start event but not the cache-not-required event used by this evidence
  lane. It reports `rebuild_evidence_status: rebuilt_only_cache_status_unavailable`; cache-hit counts become
  decision-grade on Unity `2022.1+`.
- Hosted Unity Package CI remains waived because no Unity license secrets are configured for the runners.
  This release has live Unity `2022.3` and Unity `6000.0` consumer evidence, but not CI-recorded package
  EditMode/PlayMode proof for the release SHA.

## 0.3.72

Release tag: `v0.3.72`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.72
```

### Changed

- Released `v0.3.72` package metadata, server metadata, package manifests, and Git UPM examples.

### Why

- Two capabilities were broken in a way that reported success. `unity.game_view.configure`
  could not set a resolution on any iOS-targeted project, while the capability probe kept
  advertising Game View support because it only ever tested the one build group that always
  resolves. `unity.ui.click` reported `delivered: true` for clicks that the target's own
  handler then discarded, because the pointer event carried no raycast for the handler to
  recognise. In both cases the honest answer was available and the tool did not give it.
- A release landed as one commit carrying the product change, its tests, the whole
  documentation sweep and the version bump. That left the changelog as the only
  description of the change, made a revert of the release also revert the product, and let
  a version bump ride inside a feature commit unnoticed.

### Fixed

- `unity.game_view.configure` failed on every iOS-targeted project with
  `Requested value 'iPhone' was not found`. The resolver mapped `BuildTarget.iOS` to the
  string `"iPhone"` and parsed it against `GameViewSizeGroupType`, whose member is `iOS`;
  `BuildTargetGroup` still reports the obsolete `iPhone` alias, which is where the wrong
  name came from. The active group now comes from Unity's own
  `GameViewSizes.currentGroupType`, falling back to
  `BuildTargetGroupToGameViewSizeGroup`, and the enum value goes straight to `GetGroup`
  with no name round-trip. A caller-supplied `group` still has to match the active one,
  with `iOS` and `iPhone` accepted as aliases of each other. The reflection probe resolves
  the active group too, so the capability report no longer claims
  `game_view_reflection` works on a project where `configure` cannot.
- `unity.ui.click` left `pointerCurrentRaycast` unset, so any handler that validates
  raycast identity — the common `eventData.pointerCurrentRaycast.gameObject == gameObject`
  guard in hand-written button components — silently dropped the click while the operation
  reported `delivered: true` with no state change. The click now runs a live
  `EventSystem.RaycastAll` at the target's centre and carries the observed result, so such
  handlers run their production path. Where the raycast produces no hit the event carries a
  synthesized result naming the resolved handler and the payload says so, and where it
  resolves to a *different* handler the click is refused as `ui_target_occluded` instead of
  faking reachability. New `pointer_raycast_evidence`, `pointer_raycast_target_path`,
  `pointer_raycast_hit_count` and `occluded_by_path` fields carry the evidence.
- Follow-up to the Game View repair, found by re-auditing it: the
  `BuildTargetGroupToGameViewSizeGroup` fallback was inoperative on every Unity 6.x, where
  that method takes a `BuildTarget` and not the `BuildTargetGroup` the resolver passed, and
  its failure message claimed the method was absent when it was merely a different
  signature. The resolver now passes whichever type the method declares and says which of
  the two resolution paths failed. `GetActiveGroupName` no longer guesses a group name from
  the build target when resolution fails — it guessed `Standalone` for every target outside
  Android and iOS — and reports an empty group instead of a fabricated one.
- The capability report is cached on a key that did not include the active build target,
  while the Game View probe verdict now depends on it. A build-target switch therefore left
  a stale supported/unsupported verdict for `game_view_reflection`, refusing Game View
  operations on a target where they work, or admitting them on one where they do not. The
  cache key now carries the active build target.
- Package self-tests left an empty `Assets/XUUnityLightMcpGenerated/` and its `.meta`
  behind in the consumer project. `templates/smoke/run_package_self_tests.sh` removes that
  root on exit, using `rmdir` so a non-empty directory is never touched.

### Added

- `scripts/tools/sync_release_version.py` now records the compile-warning evidence row in
  `HISTORICAL_VERSION_CLAIMS`. That row holds a measurement taken for `v0.3.70` and the
  sweep had relabelled it twice, publishing the same untouched numbers first as `v0.3.71`
  evidence and then as `v0.3.72` evidence. A version printed beside a measured result is
  evidence, not a version reference, and the sweep now leaves it alone.
- `scripts/testing/check_release_commit_shape.py` enforces the two-commit release shape,
  so a release can be reverted without reverting the product change it published. A
  `release:` commit may carry only what the version sweep writes, the changelog section it
  opens, and the release bookkeeping docs. Every other commit must bump no version and must
  describe itself under `## Unreleased`; a commit that changes shipped package or host
  source and adds no line there is refused as `undescribed_work_commit`, so the release
  that promotes that section cannot silently omit a shipped change. Test-, docs-, script-
  and skill-only commits are exempt. The check names the exact files to move, runs over a
  single commit or a range, and derives its allowlist from
  `scripts/tools/sync_release_version.py` so a newly swept document does not need a second
  edit to stay releasable. The release checklist and publishing checklist now require it.

### Validation

- Host Python suite via `scripts/testing/run_host_python_tests.sh`: 1057 tests, 0 failures,
  14 skipped.
- Unity package self-tests on Unity 6000.0.58f2 in a consumer project whose active build
  target is iOS — the configuration the Game View defect needed: EditMode 159/159 passed;
  PlayMode 23 total, 21 passed, 2 conditional skips, 0 failed.
- Game View repair proven live, not only by unit test: a six-resolution sweep scenario ran
  19/19 steps on that iOS-targeted project, each capture's PNG header matching the
  requested size exactly (1080x1920, 1170x2532, 1284x2778, 1440x3200, 1536x2048,
  1080x2400), with the group reported as `iOS`. A caller-supplied `group` of `iPhone` was
  accepted and a `group` of `Android` was still refused against the active iOS group.
- Click repair proven live against a real identity-guarding button component in Play Mode:
  `pointer_raycast_evidence: event_system_raycast_resolves_to_handler`, `status: effective`,
  and the editor log shows the component's own click handler running its production path
  through to the network call it triggers. Before this change the same click reported
  `delivered: true` with no state change.
- Release gates green for this SHA: version consistency, release-docs freshness,
  public-release safety, and release-commit shape.

### Known limitations

- `Unity Package CI` remains waived: the runners have no Unity license, so the shipped
  package carries no CI-recorded EditMode/PlayMode proof for this release SHA. Every Unity
  result above was produced on a maintainer workstation, not by CI.
- The `ui_target_occluded` refusal engages only when the event-system raycast actually
  returns a hit. Where it returns none — Edit Mode, or a canvas the raycaster cannot reach —
  the click is still delivered with a synthesized raycast and occlusion is left unproven;
  the payload reports which case applied and warns on the synthesized one.
- That occlusion refusal has no automated coverage: the isolated self-test scene produces no
  event-system raycast hit, so the occlusion test skips itself rather than asserting a pass.
  It is proven only by the live run described above.

## 0.3.71

Release tag: `v0.3.71`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.71
```

### Why

- A project action could be blocked forever. The editor-domain currency gate compared
  file timestamps against the last domain reload, but it also counted scripts in folders
  Unity never imports, and a file touched without a content change is imported without a
  recompile. Both states reported `editor_domain_stale` with a remediation
  (`unity_project_refresh`) that could not change either number.
- The bridge set `Application.runInBackground = true` on every heartbeat. In the editor
  that property is backed by the project setting `PlayerSettings.runInBackground`, so the
  bridge was writing a value into consumers' `ProjectSettings.asset`, with no opt-out and
  no restore. The `v0.3.69` notes claimed the opposite.
- Point-of-use liveness evidence defaulted to `editor_truth_confirmed`. A scenario step
  that had not run yet, a step the run never reached, and a payload that could not be read
  all claimed confirmed editor truth with no sample behind them.
- The package self-test runner carried a hand-maintained `--assembly-name` filter and only
  failed when a whole run reported zero tests, so a capability-gated test assembly could be
  skipped for weeks while the lane printed a pass.
- Every wrapper CLI or smoke invocation is a fresh host process with a fresh
  `client_session_id`, so running them against one's own editor raised the foreign-client
  alarm on the operator's own server.

### Fixed

- The editor-domain currency scan now skips the entries Unity itself ignores (a name
  starting with `.`, ending with `~`, or named `cvs`) and prunes those directories instead
  of walking them, so a script under a folder such as `Samples~` can no longer pin the gate.
- The gate converges. A forced `unity_project_refresh` that settled at or after the newest
  editor-input timestamp is now evidence that Unity saw the file and owed no reload:
  `currency_basis` reports
  `settled_forced_asset_refresh_covers_newest_assets_editor_input`. A genuinely stale domain
  still blocks, and a failing script compilation blocks with
  `fix_script_compilation_errors_before_invoking` instead of a refresh that cannot help.
- The editor-domain load time is stamped once per domain by the bridge bootstrap before the
  bridge-enabled gate, so a project without the bridge enabled, a batch-mode editor, and a
  consumer running the shipped package tests all report it. Enabling the bridge inside one
  domain can no longer advance that timestamp and mask a stale domain.
- Background execution is opt-in (`background_execution_enabled` in the project's bridge
  config, default off). When enabled, the previous value is captured and restored on bridge
  disable or editor quit, the assignment happens once per domain instead of on every
  heartbeat/status/currency call, and `background_execution_mode` reports `managed` or
  `project_owned`. `setup-apply` now preserves operator-set keys in `bridge_config.json`.
- `result_trust_class` defaults to empty instead of `editor_truth_confirmed`. Every sampled
  payload keeps the value it reported before.
- A playing loop with no liveness sample yet reports
  `wait_for_playmode_liveness_sample_and_retry` instead of the throttle remediation, which
  told the operator to focus an editor when the correct action was to wait.
- Compiler diagnostic codes are read from the diagnostic, not from the file path. A message
  for a file under a folder such as `Physics2020` reported `CS2020` as the warning code.
- The compact compile response reads each field from the layer that owns it: the verdict
  from the nested result, the settle id from the envelope. A matrix nested under `result`
  now keeps its configuration evidence.
- Unity Hub is detected on Linux. The matcher only accepted a process whose final path
  segment was exactly `unityhub`, so the `unityhub-bin` and AppImage forms every real Linux
  install runs were invisible, which reported `no_hub_session` and, with the admission gate
  below, blocked those hosts.
- Request attribution separates the operator's own tooling from another agent. Host journal
  events carry a `client_kind` of `mcp_server` or `cli`, a host publishes its
  `client_session_id` to its child host processes, and `foreign_request_activity_detected`
  is scoped to a different non-CLI client session. CLI traffic is reported separately in
  `cli_requests_since_client_start`. A journal row from a host older than `client_kind`
  still counts as foreign, so version skew cannot silence the alarm.
- The compact wrapper envelope keeps a bounded `child_stderr_tail` when the child failed or
  returned a typed error, so a traceback beside a typed error is no longer dropped. A
  successful run still suppresses child output.
- The wrapper's compact payload extraction prefers the child's actual payload over a
  trailing log line that merely contains a JSON object.
- The `unity.project_action.currency` probe no longer activates or raises the editor window;
  it is a read, and the release that added it stated that XUUnity does not mutate OS focus.

### Changed

- The package self-test runner derives its per-mode assembly plan from the package source:
  every shipped test assembly whose tests carry the selected mode's category and whose
  `versionDefines` capability dependencies are installed in the consumer. The plan is
  reported as `editmode_plan=` / `playmode_plan=`, each planned assembly runs as its own
  filtered request and must contribute at least one test
  (`package_self_tests_assembly_contributed_no_tests`), and the discovery counter attributes
  tests to the owning assembly instead of guessing from a path segment.
- A host whose GUI editor licenses itself without a running Unity Hub can admit the GUI lane
  with `XUUNITY_LIGHT_UNITY_MCP_GUI_ADMISSION_OVERRIDE=1`. The refusal is unchanged by
  default and now names the override; when used, the override is recorded in the lane payload
  with the blocker it waived, so it is never silent.
- Released `v0.3.71` package metadata, server metadata, package manifests, and Git UPM examples.

### Added

- `docs/reference/GLOSSARY.md` now carries one table of every trust, outcome, warning and
  gap value this system publishes, with its producer and reader, so the next drift is visible.
- Regressions that would have caught these defects: the editor-log search bounds are one
  shared constant across the tool schema, the protocol refusal and the CLI clamp; a
  cross-language pin holds the `project_action` step expansion in Python and C# to the same
  step-id suffixes, refresh flags and `dependsOn` wiring; source sweeps hold
  `Application.runInBackground` to a single opt-in call site applied once per domain; and the
  Hub matcher is fed real `ps` output through the actual parser, including lookalikes that
  must not match.

### Benefits

- A project action that is genuinely invokable stops being refused, and a refusal now names
  an action that can change the outcome.
- A validation tool no longer edits the project it is validating.
- An empty trust class is never read as a confirmation, so a scenario result cannot look
  proven because a step never ran.
- The uGUI EditMode, uGUI PlayMode and TextMeshPro EditMode suites are under execution
  proof, and a project without `com.unity.ugui` or `com.unity.textmeshpro` still passes
  because those assemblies drop out of the plan instead of failing it.
- The foreign-client alarm keeps its meaning: another client session is driving this editor.

### Validation

- Host Python suite passes `1035` tests with `14` expected platform skips.
- Public site UI and accessibility checks pass `42/42` across desktop, mobile and
  narrow Chromium viewports.
- Release version consistency, documentation freshness and public-release safety pass;
  `git diff --check` is clean and every Python source parses.
- A clean uGUI consumer scaffolded from this source passes package EditMode `154/154`
  across all three shipped EditMode assemblies on both Unity `2022.3.67f2` and
  `6000.0.58f2`, and the consumer's `ProjectSettings.asset` is unchanged by the run.
- The full bridge lane (`run_package_self_tests.sh --mode all`) on Unity `2022.3.67f2`
  executed every assembly in the derived plan and reported each separately: EditMode core
  `110`, TextMeshPro `6`, uGUI `39`; PlayMode uGUI `13` passed with `1` expected skip, and
  PlayMode core `5/5`. That run also carried one EditMode probe that is deliberately not
  shipped, which is why the shipped EditMode total is `154`.
- The bridge reported `background_execution_mode=project_owned` throughout, which is the
  opt-in default.

### Known limitations

- Hosted `Unity Package CI` remains explicitly waived because its runners have no Unity
  license credentials. The local licensed Unity lanes above are the package evidence for
  this release.
- Live Unity validation was performed on macOS. Windows and Linux host behavior is covered
  by the portable host contracts and by fixtures, not by a live run. In particular the new
  Linux Unity Hub process forms are asserted through the real process-listing parser rather
  than observed on a Linux host.
- The helper-owned licensing-child termination path still has no live exercise: in this
  release's runs the child had already exited, so the guard was again not reached. It is now
  covered per platform shape (POSIX signal, native Windows `taskkill`, WSL `taskkill.exe`,
  and the refusal path) by tests instead of by a live kill.
- Restoring an opted-in `background_execution_enabled` value depends on a graceful bridge
  disable or editor quit. A force-killed editor cannot restore it, so an opted-in project
  can retain the enabled value.
- The GUI admission override waives the preflight, not the license. A host that genuinely
  cannot license an editor will still fail at launch, with the same evidence as before.
- `playmode_throttled` still serves as both a warning code and a trust-class value, and the
  request-status and liveness `result_trust_class` namespaces are still distinct sets under
  one field name. Both renames are breaking and are deliberately not done in a patch
  release; the full published vocabulary is now one table in `docs/reference/GLOSSARY.md`.
- The full bridge self-test lane needs a warm project on Unity `6000`: a cold first import
  can exceed the lane's `ensure-ready` timeout, which is why the `6000.0.58f2` evidence here
  comes from the batch lane.

### Errata for earlier releases

- The `v0.3.69` statement that background execution "does not change `PlayerSettings`" was
  wrong. An editor-time `Application.runInBackground` assignment reaches
  `PlayerSettings.runInBackground` and can be serialized into a consumer's
  `ProjectSettings.asset`. Consumers that ran `v0.3.69` or `v0.3.70` should check
  `ProjectSettings/ProjectSettings.asset` for an unintended `runInBackground` change.
- The package self-test runner's EditMode filter omitted the optional uGUI EditMode assembly
  from its introduction on `2026-07-30` until `v0.3.68`, and the TextMeshPro EditMode
  assembly from its introduction on `2026-07-31` until this release. EditMode counts in
  release notes whose evidence came from that runner therefore covered fewer assemblies than
  the package ships. The `v0.3.66` line "EditMode `95/95` in both uGUI and no-uGUI lanes" is
  the clearest instance: identical counts in both lanes prove the uGUI assembly contributed
  nothing.
- The `v0.3.63` statement that a host-opened editor was restored "without terminating the
  shared Hub licensing client" was not exercised. That run had no helper-owned licensing
  child, so the guard was never reached and the claim was unproven rather than proven.
- `v0.3.70` also repaired the default compact response of `unity_compile_player_scripts`
  without listing it. A direct compile nests its outcome under `result`, and the compact
  envelope had been reading `status`, `error_count`, `errors`, `compiled_assembly_count` and
  `duration_seconds` from the outer envelope, where those keys do not exist. From `v0.3.34`
  through `v0.3.69` that default response therefore carried no field from the compile itself.

## 0.3.70

Release tag: `v0.3.70`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.70
```

### Changed

- Released `v0.3.70` package metadata, server metadata, package manifests, and Git UPM examples.

### Why

- A passing compile matrix proved the absence of compiler errors but could not
  answer whether a warning-cleanup change actually removed warnings. Operators
  had to grep large raw Unity logs, and a newly introduced warning could hide
  behind an otherwise green compile verdict.

### Added

- Direct and matrix player-script compile results now report every warning
  occurrence through `warning_count`, deduplicate warning identities through
  `unique_warning_count`, and retain a deterministic bounded `warnings` sample
  with file, line, code, severity, and message evidence.
- Compact bridge, batch, and multi-project summaries preserve the warning
  counts and bounded evidence instead of discarding them.

### Benefits

- Warning-cleanup work can distinguish “compiled without errors” from
  “compiled without warnings” without scraping raw logs.
- The existing error-only compile verdict remains backward compatible: warnings
  are evidence and do not convert a successful compile into a failure.

### Validation

- Focused host regression coverage passes `211` tests; full host discovery
  passes `1011` tests with `14` expected platform skips, including live
  localhost TCP framing coverage.
- A clean Unity `2022.3.62f3` current-source consumer passes package EditMode
  `104/104`, PlayMode `5/5`, interactive acceptance `9/9`, compile contract
  `2/2`, and verified editor closeout.
- A clean Unity `6000.0.58f2` current-source consumer passes package EditMode
  `104/104`, PlayMode `5/5`, interactive acceptance `9/9`, compile contract
  `2/2`, and verified editor closeout.
- Public site UI/accessibility coverage passes `42/42`; Python syntax and
  `git diff --check` pass.

### Known limitations

- Warning evidence does not yet distinguish rebuilt assemblies from cache hits;
  that separate P1 finding remains open.
- Hosted `Unity Package CI` remains waived because the repository does not
  provide Unity license secrets; local licensed Unity `2022.3.62f3` and
  `6000.0.58f2` package lanes provide the release evidence instead.
- Live Unity validation for this release was performed on macOS; Linux and
  Windows host behavior remains covered by the existing portable and CI-backed
  host contracts rather than a live editor run.

## 0.3.69

Release tag: `v0.3.69`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.69
```

### Why

- A green player-script compile did not prove that Unity had reloaded the
  editor assembly used by a project action. An action could therefore execute
  older editor code and make a correct change look ineffective.
- A catalog action that read assets edited outside Unity could run before the
  AssetDatabase imported those edits and return a confident result for stale
  data.
- Forcing operating-system focus is disruptive and does not itself prove that
  the player loop advances. The bridge needed a background-execution aid that
  kept measured liveness as the source of truth.

### Changed

- Released `v0.3.69` package metadata, server metadata, package manifests, and Git UPM examples.

### Added

- Every catalog-backed `project_action` now runs a persisted
  `project_action_currency` preflight before its project hook. The gate compares
  the loaded editor-domain timestamp with the newest `.cs`, `.asmdef`,
  `.asmref`, or `.rsp` input under `Assets` and blocks stale or unknown state.
- Catalog entries can declare `requiresFreshAssets: true`. Their invocation
  automatically performs and settles a forced AssetDatabase refresh, then
  rechecks editor-domain currency before calling the hook.
- `unity_project_action_currency`, `unity_project_action_invoke`, and
  `unity_status_summary` expose the same currency evidence and recovery action.
- While the bridge is active it keeps runtime
  `Application.runInBackground=true`. It does not change `PlayerSettings` or
  operating-system focus, reports `native_autofocus_enabled=false`, and keeps
  measured player-loop liveness authoritative.

### Benefits

- Project actions no longer silently use editor code or asset state older than
  the files on disk. A stale invocation stops before the hook and names the
  refresh needed to continue.
- Asset-reading hooks declare freshness once in `project_actions.yaml` instead
  of relying on every caller to remember a manual refresh.
- Unfocused Unity automation can continue when Unity supports background
  execution without stealing the developer's active window.

### Validation

- Full host discovery passed `1009` tests with `14` expected platform skips,
  including live localhost TCP framing coverage.
- Clean current-source package compilation and probe v4 passed on Unity
  `2022.3.62f3`, `2022.3.67f2`, `6000.0.58f2`, `6000.1.13f1`,
  `6000.2.14f1`, `6000.3.23f1`, `6000.4.4f1`, `6000.5.10f1`, and
  `6000.6.0b3`. Every probe reported `game_view_reflection_v1` supported and
  exposed both Game View operations plus `unity.project_action.currency`.
- Package EditMode tests passed `102/102` with post-settle compilation green on
  Unity `2022.3.67f2` and `6000.6.0b3`.
- An unfocused Unity `6000.6.0b3` editor completed the full interactive
  enter-Play-Mode/exit-Play-Mode scenario with
  `application_run_in_background=true` and
  `native_autofocus_enabled=false`.

### Known limitations

- A first cold-project interactive run on Unity `6000.3`, `6000.5`, or
  `6000.6` can still encounter the existing transient Import Worker ownership
  guard during refresh. The warmed Unity `6000.6` rerun and its package tests
  passed; the guard fails closed and does not indicate a C# or Game View API
  incompatibility.
- `Application.runInBackground` is an execution preference, not proof that the
  player loop advanced. Callers must continue to use the reported liveness
  fields for Play Mode conclusions.
- Live Unity validation was performed on macOS. Native Windows and Linux host
  sessions were not rerun for this release.
- The hosted `Unity Package CI` workflow remains explicitly waived because its
  runners do not have Unity license credentials. Local clean-project Unity
  validation is the package evidence for this release.

## 0.3.68

Release tag: `v0.3.68`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.68
```

### Why

- Play Mode-dependent operations could report a missing UI control or capture a
  screenshot while an unfocused Unity Editor was not advancing frames. The
  dedicated state tool knew the loop was throttled, but that truth did not
  travel with the action where a developer needed it.
- Unity's editor `Screen.*` dimensions can differ from the Game View render
  target. Without both measurements, a captured layout could appear to prove
  behavior that actually ran against a different frame size.
- Greenfield authoring also required operators to hand-compose UI actions,
  project-hook boilerplate, and console diagnosis outside the persisted
  scenario/test evidence path.

### Changed

- Released `v0.3.68` package metadata, server metadata, package manifests, and Git UPM examples.

### Added

- UI read/click payloads, Game View screenshots, and persisted scenario steps
  now report point-of-use player-loop liveness, editor focus, remediation, and
  a result trust class. Throttled Play Mode evidence is explicitly downgraded.
- UI and screenshot evidence separates the effective Game View render target
  from Unity `Screen.*` dimensions and flags mismatches.
- Scenarios support `ui_exists` and `ui_get_text` alongside guarded `ui_click`.
  `unity_scenario_capabilities` exposes the complete schema, and scenario
  validation accepts a project-scoped JSON file path.
- EditMode and PlayMode test envelopes report console-error pressure since the
  request baseline, including a lower-bound trust class across domain reloads.
- The package exposes `XUUnityLightMcpMutationDelta.Create(...)`; the host adds
  approval-gated `xuunity_project_hook_scaffold` and scalar
  `xuunity_setup_plan.projectRoot` support.
- The package self-test runner includes the optional uGUI EditMode assembly
  whenever that dependency is present, closing a silent coverage gap.

### Documentation

- Added the greenfield project-hook authoring contract and the liveness/render
  evidence boundaries to the integration, smoke, architecture, status,
  roadmap, and continuation guides.

### Benefits

- UI interactions and captures now explain when the player loop is not live,
  so an unfocused Editor is not misdiagnosed as broken game logic.
- Scenario authors can keep boot, UI assertions, interaction, and capture in one
  ordered evidence record, while project-specific scene creation stays behind
  an explicit approval-gated hook.
- Test stalls expose concurrent console-error pressure, and package consumers
  no longer silently omit the optional uGUI EditMode assembly from self-tests.

### Validation

- Full host discovery passes `1007` tests with `14` expected platform skips,
  including live localhost TCP framing coverage.
- Clean Unity `2022.3.67f2` and `6000.0.58f2` core consumers pass
  compile/interactive acceptance, EditMode `99/99`, and PlayMode `5/5`, with
  verified editor closeout. A separate uGUI-enabled Unity 2022 consumer passes
  the corrected package-runner EditMode lane `138/138`.
- Release-document freshness and public-safety checks pass; public site UI and
  accessibility checks pass `42/42` across desktop, mobile, and narrow
  Chromium viewports.

### Known limitations

- XUUnity reports editor-focus and player-loop remediation but does not
  automatically focus Unity or mutate operating-system focus state.
- The hosted `Unity Package CI` workflow remains explicitly waived because its
  runners do not have Unity license credentials. Local clean-project Unity
  validation is the package evidence for this release.

## 0.3.67

Release tag: `v0.3.67`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.67
```

### Why

- A successful GUI-fallback compile matrix could return Unity's authoritative
  `passed` result with all six configurations green, while the multi-project
  runner reported `failed_wrapper_unity_unproven`, printed `total=0`, and
  exited with code 1. The runner understood the older full response but not the
  compact response that batch commands now emit by default.

### Fixed

- The multi-project compile runner resolves outcome evidence in a stable order:
  nested `result_summary`, compact top-level fields, the named summary artifact,
  then a Unity-confirmed result artifact. Reusing an already-open editor no
  longer changes a passing GUI-fallback matrix into a wrapper failure merely
  because that lane returned the compact response shape.
- Per-project status records identify which source supplied the Unity outcome,
  transport outcome, and matrix. Missing matrix counters are now reported as
  `unavailable` instead of measured zeroes.
- Regression coverage exercises compact top-level success, summary-artifact
  recovery, confirmed result-artifact recovery, and unavailable-counter output.

### Benefits

- A successful Unity compile matrix remains successful at the portfolio layer,
  so release and maintenance workflows no longer stop on a false wrapper
  failure or require manual inspection of the result JSON.

### Validation

- Release consistency, documentation freshness, and public-safety checks pass.
- The focused multi-project runner suites pass `12/12` tests, including compact
  top-level, summary-artifact, and confirmed result-artifact recovery.
- Full host discovery passes `996` tests with `14` expected platform skips,
  including live TCP loopback transport coverage.
- Public documentation UI checks pass `42/42` in desktop and narrow Chromium
  viewports.
- A fresh local Unity package-matrix attempt was blocked before package tests by
  the host Unity Licensing Client channel. The package C# source is unchanged
  from `v0.3.66`; this release relies on that release's green Unity 2022.3 and
  Unity 6000 package evidence for the unchanged package lane.

### Known limitations

- Compile-matrix warning totals and rebuilt-versus-cache-hit assembly counts
  remain separate open evidence gaps; this patch fixes verdict aggregation only.
- The `Unity Package CI` workflow remains explicitly waived because hosted
  runners do not have Unity license credentials.

## 0.3.66

Release tag: `v0.3.66`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.66
```

### Changed

- Released `v0.3.66` package metadata, server metadata, package manifests, and Git UPM examples.
- Batch helper CLIs now emit compact decision summaries by default; full nested
  evidence remains available with `--output full`.

### Why

- Two consumer retros found several trustworthy-looking but incomplete
  outcomes: delivered UI clicks with no visible effect, malformed scalar test
  filters that widened to a full suite, log anchors reused across editor
  processes, unattributed requests from another client, and applied mutations
  reported as not completed after lifecycle churn.

### Fixed

- UI click receipts separate event delivery from observable semantic effect.
  Delivered no-ops return `success=false`,
  `status=delivered_no_observable_effect`, and `ui_click_no_state_change`
  remediation.
- Declared MCP argument types are validated before execution, so scalar test
  filters cannot silently become an unfiltered test run.
- Editor-log anchors carry their writer PID and refuse cross-process offsets;
  `maxSearchChars` provides an in-tool continuation for truncated anchored
  grep, while Console tail suppresses stack traces unless requested.
- Requests carry a stable host `client_session_id` through transport, Unity
  journal events, and domain reloads. Status reports own, foreign, and
  unattributed request counts, and completed journal rows now carry the real
  editor PID.
- Applied project-hook mutations remain applied through passive wait/status
  steps and a later refresh or compile-settle failure. Mutation replay is
  disabled until state is verified, including lifecycle-recovered delivery
  ambiguity.
- Plain `project_defined_hook` object payloads are promoted to
  `hookPayloadJson`; conflicting or invalid aliases fail explicitly instead of
  validating and then disappearing at runtime.

### Benefits

- Operators can distinguish transport success from product effect, current
  client work from foreign editor activity, and a real negative log search
  from an inconclusive process/window mismatch.
- Test selection and mutating project actions now fail closed, preventing broad
  accidental suites and duplicate state changes.

### Validation

- Release-version consistency, documentation freshness, and public-release
  safety pass. The full host suite passes `992` tests with `14` expected
  platform skips, including live loopback transport coverage.
- The public site suite passes `42/42` browser checks.
- Clean Unity `2022.3.67f2` and `6000.0.58f2` projects pass EditMode `95/95` in
  both uGUI and no-uGUI lanes. uGUI PlayMode passes `18` tests with one expected
  skip; dependency-free PlayMode passes `5/5`, with authoritative post-settle
  compilation green in every lane.

### Known limitations

- Click effectiveness is based on the existing semantic snapshot comparison;
  custom UI effects without a modeled state change need log or project-hook
  evidence.
- `maxSearchChars` remains bounded at 10,000,000 characters; a larger log needs
  a nearer request/session anchor or direct artifact inspection.
- The `Unity Package CI` workflow remains explicitly waived because hosted
  runners do not have Unity license credentials. Local Unity validation is the
  release evidence for package changes.

## 0.3.65

Release tag: `v0.3.65`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.65
```

### Changed

- Released `v0.3.65` package metadata, server metadata, package manifests, and Git UPM examples.

### Why

- Unity 6000.5 marks `SerializedProperty.objectReferenceInstanceIDValue` as an
  error-level obsolete API (`CS0619`). The prefab validator used that API to
  distinguish an unassigned object reference from a serialized reference whose
  target was deleted, preventing the Editor assembly from compiling.

### Fixed

- Restored Unity 6000.5+ package compilation by using the supported
  `SerializedProperty.objectReferenceEntityIdValue` API for missing serialized
  object-reference detection while retaining the legacy instance-ID path on
  Unity 2021.3 through 6000.4.
- Added EditMode and source-contract regressions that preserve the distinction
  between unassigned and missing/deleted serialized object references and reject
  an unconditional legacy API use.

### Benefits

- The core Editor assembly and conditional uGUI assembly compile on Unity
  6000.5 and 6000.6 without losing prefab missing-reference diagnostics.
- Unity 2021.3, Unity 2022.3 LTS, and Unity 6000.0 through 6000.4 retain the
  established instance-ID implementation behind a version guard.

### Validation

- Focused/static contracts pass `52/52`. The full host suite collected `982`
  tests with `14` expected platform skips; six loopback-socket cases were
  sandbox-denied in that run, and the affected TCP module passed `11/11` when
  rerun with loopback access.
- Clean local-package projects compile both the core Editor and conditional
  uGUI assemblies with zero errors on Unity `2022.3.62f3`, `6000.0.58f2`,
  `6000.4.4f1`, `6000.5.10f1`, and `6000.6.0b3`.
- Unity `2022.3.62f3`, `6000.5.10f1`, and `6000.6.0b3` each pass EditMode
  `92/92` and PlayMode `18/19` with one expected skip. No `CS0619` occurs on
  Unity 6000.5 or 6000.6.

### Known limitations

- Unity `2021.3.45f2` was installed but could not begin package import because
  the local machine had no available license token. Its compatibility remains
  protected by the legacy compile branch and static regression coverage.
- Unity 6000.1 through 6000.3 were not run individually; Unity `6000.0.58f2`
  and `6000.4.4f1` exercise the same pre-6000.5 conditional branch.
- Live Editor compilation in this cycle covered macOS only. Windows and Linux
  retain host/static coverage.
- The `Unity Package CI` workflow remains explicitly waived because hosted
  runners do not have Unity license credentials; the local Unity matrix above
  is the release evidence for this package change.

## 0.3.64

Release tag: `v0.3.64`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.64
```

### Changed

- Released `v0.3.64` package metadata, server metadata, package manifests, and Git UPM examples.

### Why

- Two independent consumer retros showed that a capped UI tree search could
  report `ui_node_not_found` even though the requested control was simply
  beyond the scanned prefix. The same incomplete search could also find one
  candidate without proving that it was unique.

### Fixed

- `unity_ui_click` now refuses an incomplete selector search as
  `ui_selector_search_truncated`, whether the scanned prefix found zero or one
  candidate. It never delivers a click when absence or uniqueness is
  unproven.
- Direct and scenario click receipts now preserve the searched target and
  scenes, scanned node count, match count, depth/node limits, truncation flag,
  and truncation reason.

### Added

- Scenario `ui_click` steps now accept `maxDepth` and `maxNodes`, with the same
  `12` / `500` defaults as the direct tool. Recovery tells callers to narrow
  the target or scene, or deliberately raise the budget and retry.

### Benefits

- Automation can distinguish a real complete-search negative from an
  inconclusive partial search instead of silently skipping an existing button.
- A single match from a partial tree can no longer be mistaken for a safe
  unique target, preventing the wrong UI element from receiving the click.

### Validation

- Focused host contracts pass `153/153`; the full host suite completes `981`
  tests with `14` expected platform skips, and the public site UI suite passes
  `42/42` browser checks.
- Clean local-package projects on Unity `2022.3.67f2` and `6000.0.58f2` each
  pass EditMode `91/91` and PlayMode `18/19` with one expected skip and no
  failures.
- The development-system Unity `2022.3.62f3` consumer passes the same
  EditMode `91/91` and PlayMode `18/19` package gates, then returns to its
  original `v0.3.63` package pin.
- The primary Unity `6000.0.58f2` consumer passes its build-configuration
  compile matrix `6/6`, acceptance scenario `10/10`, contract scenario, both
  PlayMode lifecycle regressions, final health/settle checks, and corrected
  project-action catalog consistency lane. Its package pin is restored to
  `v0.3.63` before release.
- Release-version consistency, documentation freshness, public-release safety,
  and diff hygiene pass on the release tree.

### Known limitations

- A truncated selector search is not widened automatically. The caller must
  narrow the target or scene, or raise `maxDepth` / `maxNodes`, then retry.
- Guarded click delivery remains a uGUI capability and requires
  `com.unity.ugui`; UI Toolkit interaction is not added by this release.
- Live package validation covered macOS Unity `2022` and Unity `6000`. Windows
  and Linux keep fixture/host coverage rather than a live UI-click run in this
  cycle.
- The `Unity Package CI` workflow remains explicitly waived because the hosted
  runners do not have Unity license credentials. Local Unity validation is the
  release evidence for this package change.

## 0.3.63

Release tag: `v0.3.63`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.63
```

### Changed

- Released `v0.3.63` package metadata, server metadata, package manifests, and Git UPM examples.

### Fixed

- Added fail-closed, cross-platform Unity Hub licensing IPC discovery for GUI
  admission. One live Hub-owned candidate is forwarded automatically; zero or
  multiple candidates produce typed outcomes, and raw channels are redacted.
- Explicit Unity applications must now match `ProjectVersion.txt`, preventing a
  wrong-version launch from mutating `Library` outside an explicit matrix.
- Wrapper `--compact-summary` now emits one bounded JSON envelope instead of a
  full nested payload followed by a footer.
- Successful PlayMode requests that complete after domain reload now use the
  fresh bridge state to confirm Edit Mode and clean compilation, producing one
  `confirmed_success_after_lifecycle_churn` verdict with retry disabled.
- Host session cleanup tracks and revalidates only licensing clients spawned by
  the helper-owned editor and never claims the shared Hub client.

### Added

- Added `diagnostic-retro-bundle`, a bounded, sanitized, read-only licensing,
  readiness, request-lifecycle, test, and restore diagnostic.

### Validation

- A live macOS launch smoke on Unity `2022.3.62f3` passed automatic Unity Hub
  licensing IPC discovery without an explicit licensing argument. The editor
  reached a healthy bridge in Edit Mode with clean compilation, and the
  restore flow verified exact editor exit without terminating the shared Hub
  licensing client.
- The full host suite passes `979/979` tests with `14` expected platform skips,
  and the public documentation UI suite passes `42/42` browser checks.
- Release-version consistency, documentation freshness, and public-release
  safety checks pass on the release tree.

### Known limitations

- Live automatic Hub licensing handoff was exercised on macOS. Windows and
  Linux Hub process and endpoint shapes are covered by host fixtures, not by a
  live editor launch in this release cycle.
- The `Unity Package CI` continuous integration workflow remains explicitly
  waived because the hosted runners do not have Unity license credentials.
  Local validation covers the release, but the release commit has no
  CI-recorded EditMode or PlayMode proof.

## 0.3.62

Release tag: `v0.3.62`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.62
```

### Changed

- Released `v0.3.62` package metadata, server metadata, package manifests, and Git UPM examples.

### Added

- Added `scripts/testing/run_consumer_rollout.py` for safely moving several
  Unity projects to one published Git package tag used by Unity Package Manager
  (UPM). Before any package file changes, it compares the expected project list
  with an ignore-independent scan, refuses a dirty canary project, and checks
  the Unity version, batch-mode license, write access, running Unity processes,
  and cleanup ownership. It updates and compiles one canary first, then updates
  the remaining clean projects only after that canary passes. An atomic
  per-project ledger supports reviewed resume; the generated worker packet
  cannot diagnose, release, or terminate processes; and root cleanup rechecks
  the current process identifier, project, and log before termination. Compact
  output is the default, overall deadlines can stop before wider updates, and
  credential-shaped process arguments are redacted before evidence is saved.

### Validation

- Focused rollout and timeout-contract tests pass `23/23`. The full host suite
  passes `966/966` tests with `14` expected platform skips, and the public
  documentation UI suite passes `42/42` browser checks.
- Clean projects on Unity `2022.3.67f2` and `6000.0.58f2` each pass package
  EditMode `91/91`, PlayMode `5/5`, interactive acceptance `9/9`, refresh
  contract `2/2`, compile contract `2/2`, and batch compilation. Both editors
  closed with no owned Unity process left for cleanup.
- Release-version consistency, documentation freshness, and public-release
  safety checks pass on the release tree.

### Known limitations

- The rollout helper proves Git package resolution and script compilation. It
  does not replace each game's Edit Mode, Play Mode, UI, or product tests.
- Projects with a dirty package manifest or lock at the frozen baseline are
  skipped. One ledger covers one selected Unity version, and a licensing or
  global-process blocker stops the run before package mutation.
- The `Unity Package CI` continuous integration workflow remains explicitly
  waived because the hosted runners do not have Unity license credentials.
  Local Unity validation above covers the release, but the release commit has
  no CI-recorded EditMode or PlayMode proof.

## 0.3.61

Release tag: `v0.3.61`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.61
```

### Changed

- Released `v0.3.61` package metadata, server metadata, package manifests, and Git UPM examples.
- `open-editor` and `ensure-ready --open-editor` accept ordered, repeatable
  `--unity-arg` values and report the effective launch arguments. This lets a
  developer supply a Unity licensing IPC channel, cache-server option, or other
  required editor flag without bypassing XUUnity's duplicate-editor guard.
  Existing editors are reused with requested arguments only when the process
  command proves them, and the package self-test runner forwards the same
  repeated arguments.
- Every host helper subcommand accepts `--json-only`, which suppresses progress
  chatter while keeping stdout as the final JSON result for scripts.
- `project_defined_hook_poll_until` keeps polling unmatched successful payloads
  until timeout when `continueWhen` is omitted. Scenario authors can still use
  an explicit `continueWhen` as a stricter payload contract.
- UI-evidence guidance now requires a fixed Game View size before Play Mode and
  a bounds query after a surprising capture, because responsive UI can collapse
  to zero size while a visibility flag remains true.

### Fixed

- `ensure-ready` no longer ends a live-editor/no-bridge launch as a generic
  timeout. It reports the editor PID, Editor.log path and idle time, and the
  last matched licensing or startup-dialog line; known blockers use
  `launch_blocked_probable_modal`. A later successful licensing handshake or
  entitlement resolution supersedes earlier transient channel errors. Fresh
  licensing errors receive a five-second recovery window because Unity 2022
  can briefly report a missing channel before its local licensing client is
  ready; stale invalid-license evidence still fails immediately.
- `scenario_invalid` includes its first validation cause. A missing hook can
  name the source candidate's assembly definition constraints and active player
  defines, so the developer can apply the profile that enables the hook before
  rerunning the scenario.
- Catalog authors can mark actions `hostScoped` and name
  `requiredPayloadFields`; invocation refuses with `hook_is_host_scoped` when a
  project-specific value is missing. Profile mutations can declare
  `mutationSettlePolicy: apply_then_gate`, which rejects refresh-after-apply and
  requires `wait`, `status`, then `compile_player_scripts`.
- `request-editor-quit --force-after-ms` adds an opt-in escape from modal-blocked
  quit. It terminates only one current, identity-verified editor for the target
  project and verifies process exit; ambiguous or invisible processes are
  refused.

### Validation

- The host suite passes `966/966` tests with `14` expected platform skips, and
  the public documentation UI suite passes `42/42` browser checks.
- Clean projects on Unity `2022.3.67f2` and `6000.0.58f2` each pass package
  EditMode `91/91` and PlayMode `5/5` from the current source.
- A Unity `2022.3.62f3` consumer passes package EditMode `91/91`; its broader
  PlayMode environment passes `18` tests with one expected environment skip.
  A Unity `6000.0.58f2` consumer passes an Android compile, the profile
  apply-then-gate scenario `7/7`, a fixed-Game-View GUI scenario `18/18`, and
  the profile-restore compile scenario `8/8`.

### Known limitations

- `Unity Package CI` remains explicitly waived because the hosted runners do
  not have Unity license credentials. Local Unity validation above covers the
  release, but the release commit has no CI-recorded EditMode or PlayMode proof.
- Live editor-launch and forced-quit validation was performed on macOS. Windows
  and Linux host paths are covered by the host suite, not by a live editor run
  in this release cycle.

## 0.3.60

Release tag: `v0.3.60`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.60
```

### Changed

- Released `v0.3.60` package metadata, server metadata, package manifests, and Git UPM examples.

### Changed

- The release closeout now requires a published GitHub Release after the tag
  gate, not only a Git tag. Release notes follow a fact-locked, junior-friendly
  structure that explains the developer pain, the concrete behavior change,
  the practical benefit, exact validation, and every known gap. Host automation
  may then update private consumer pins and the external product site without
  putting private paths or project names in this public repository.

### Fixed

- Unity Asset Import Workers no longer attach the Model Context Protocol (MCP)
  bridge. These headless
  child processes load editor code while importing assets, but they do not own
  the main Unity Editor's compile state. The bridge now exits before creating a
  session, transport, heartbeat, or journal file in an import worker. The host
  also refuses older worker-owned state with
  `bridge_owned_by_non_main_process`, reports compile health as unknown instead
  of `false` / `0`, and blocks runtime requests until the main editor writes a
  trusted state. Bootstrap journal entries now include the writer process id,
  process class, and editor-log path for later diagnosis.

### Validation

- The host suite passes `938/938` tests with `14` expected platform skips.
  Focused bridge-ownership regression passes `220/220` tests, and the
  separate-process file inter-process communication (IPC) simulator passes
  `3/3` ownership and delivery tests.
- Clean projects on Unity `2022.3.62f3` and `6000.0.58f2` each pass package
  EditMode `86/86`, PlayMode `5/5`, acceptance, refresh, and compile contracts.
- A Unity `2022.3.62f3` consumer passes package EditMode `86/86` and PlayMode
  with `18` passed and one expected environment skip. A Unity `6000.0.58f2`
  consumer passes compile preflight `6/6`, acceptance `10/10`, refresh/compile
  contract, PlayMode lifecycle recovery, and project-action consistency.
- Public documentation checks pass `42/42` desktop, mobile, and narrow-layout
  browser tests.

### Known limitations

- An older bridge state with no process class and no worker-shaped editor-log
  path stays compatible until host process discovery can attribute its process
  id. This avoids breaking older package/host combinations while still
  refusing a proven non-main writer.
- The `Unity Package CI` continuous integration workflow remains explicitly
  waived because the runners have no Unity license secrets. The release
  therefore has no CI-recorded EditMode or PlayMode result for its exact
  commit; the local Unity validation above is the available package proof.
  Restore the gate after configuring the documented Unity license secrets.

## 0.3.59

Release tag: `v0.3.59`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.59
```

### Changed

- Released `v0.3.59` package metadata, server metadata, package manifests, and Git UPM examples.

### Changed

- `Unity Package CI` is suspended in the release gate through an explicit waiver instead of being required.
  Runner Unity license secrets do not exist yet, so the workflow cannot produce a run for any SHA and the
  `Release Tag Gate` failed on the `v0.3.58` tag with `Unity Package CI: missing`. The gate now keeps the
  workflow in `RELEASE_GATE_WORKFLOWS`, reports a `waived_gates` record carrying the reason, the concrete
  evidence gap (`no CI-recorded EditMode/PlayMode proof for the release SHA`), and the restore condition, and
  reports `status=ok_with_waived_gates` — never plain `ok` — so a waived gate cannot be read as a passed one.
  `--require "Unity Package CI"` re-arms it for a single run. `v0.3.58` was validated locally on both Unity
  lines instead (EditMode `121/121` ugui on `2022.3` and `6000.0`, `84/84` no-ugui, PlayMode `18` with one
  environment skip); that evidence is not CI-recorded.
- `Discovery Checks` no longer path-filters its master push trigger. The release gate requires a run per
  release SHA, so the filter made the gate unsatisfiable for any commit outside it: the tag gate for a
  test-only commit polled its full 30-minute budget waiting for a run that could never be created, and
  earlier releases passed only because they happened to touch `docs/` or `templates/`. The contract test now
  enforces the no-filter rule for every workflow in the gate's set, not just `Unity Package CI`.
- The post-reset recovery budget is covered by the deadline handed to the recovery poll and by direct unit
  tests of `resolve_post_reset_recovery_timeout_ms`, instead of a wall-clock bound that failed on a slow
  Windows runner (`0.735s` against `0.65s`) while the logical behavior was correct — and that a fresh-budget
  mutation passed unnoticed.

### Fixed

- Anchored `unity_console_grep source=editor_log` searches keep the fixed-size window beside the anchor instead
  of keeping the end of a long anchored scope, so early boot/init evidence is no longer displaced by later log
  volume. The payload now promotes `search_verdict`, `search_verdict_reason`, `scope_truncated`, and
  `search_window_direction`; a zero-match from any partial scope is `inconclusive`, carries a recovery action,
  and uses `session_scoped_editor_log_partial_scope` instead of looking like proof of absence. Complete anchored
  zero-match searches remain `not_matched`. The existing recent-tail behavior of `unity_console_tail` is
  unchanged. (2026-08-19 anchored-scope truncation retro, P1)
- Readiness fail-fast no longer reports `interactive_compile_block_detected` as though a compile ran when its
  only evidence is compiler-diagnostic text in `Editor.log`. The top-level error now names the observed live
  condition (`editor_not_ready_bridge_not_attached`, `editor_identity_changed`, `editor_busy_compiling`,
  `editor_busy_importing`, or a log-only startup observation), stamps `compile_state=unmeasured`, and reserves
  compile truth for the compile surfaces. Transient attach/import/identity conditions keep polling and are only
  returned if readiness never settles; their recovery is a non-destructive status poll instead of editor recovery.
  Enriched errors also add the condition to the readiness gate, so `host_prerequisites.ready=true` with empty
  blocking codes cannot contradict a blocking readiness result.

## 0.3.58

Release tag: `v0.3.58`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.58
```

### Changed

- Released `v0.3.58` package metadata, server metadata, package manifests, and Git UPM examples.

### Added

- Compact `unity_project_action_invoke` envelope. The tool now returns the action id, outcome, catalog-declared
  evidence scalars (`project_defined_hook_summary`), and the mutation trust verdict by default, dropping the verbatim
  scenario echo and the nested full scenario summary that previously repeated ~8-10 KB of constant host lifecycle
  payload per invocation. `includeFullPayload=true` (stamped in `full_payload_tool_arguments`) restores the full
  envelope, consistent with the released compact scene/view/playmode behavior. (2026-08-17 play-mode liveness retro,
  P1-2)
- Play-mode liveness evidence. The bridge heartbeat now samples `Time.frameCount` between heartbeats and reports
  `playmode_frame_count`, `playmode_frames_advanced_last_interval`, `playmode_frame_sample_interval_seconds`,
  `editor_application_focused`, and a derived `playmode_loop_liveness` (`advancing` / `throttled` / `paused` /
  `not_playing` / `unknown`) on `bridge_state.json`, `unity_playmode_state`, and `unity.status`.
  `unity_status_summary` surfaces the same fields when the package reports them. When play mode is on but the game
  loop is not advancing frames, the payloads carry an explicit `playmode_liveness_warning`
  (`playmode_throttled_editor_unfocused` when the editor lost OS focus, `playmode_throttled` otherwise) with the
  remediation `focus_the_unity_editor_or_set_interaction_mode_to_no_throttling`. An editor heartbeat is not a
  game-loop heartbeat: previously `is_playing=true`, `health_status=healthy`, and a fresh heartbeat all stayed green
  while the unfocused editor throttled the update loop to near zero. (2026-08-17 play-mode liveness retro, P0-1)

### Changed

- `unity.scenario.run` is no longer refused at dispatch while compilation is broken. Scenarios are ordered
  remediation flows (play-mode exit, refresh, compile), and step-level gates already own correctness inside the
  editor: scenario test steps refuse with `compile_broken` editor-side and Unity natively refuses Play Mode entry
  while compilation is broken. The host compile gate now covers direct one-shot operations only, and the
  direct-tool-versus-scenario-step gating contract is recorded in `docs/architecture/DESIGN.md` and asserted by a
  membership test. (2026-08-17 play-mode liveness retro, P0-3)

### Fixed

- `event_system_present` names its scope. The `unity_ui_click` payload now carries
  `event_system_scope=eventsystem_current_at_delivery` next to the boolean: the value is `EventSystem.current` at
  click-delivery time, not a project-wide or scene-file audit — a `false` no longer reads as "this project has no
  EventSystem". (2026-08-17 play-mode liveness retro, P2-1)
- `unity_status_summary` warns up front about a split log lane. When the running editor was not opened through the
  host wrapper (or the recorded host launch is a different editor pid), the summary carries
  `editor_launch_lane=not_opened_by_host` with the risk (`host_default_editor_log_path_may_be_stale`) and the
  remediation (pass `editorLogPath`, or reopen through `ensure-ready --open-editor`) — instead of every later log
  query discovering the stale lane on its own. (2026-08-17 play-mode liveness retro, P2-2)
- The catalog `payload.action` contradiction is resolved instead of silent. The invoker always injects the catalog
  action id into the hook payload's `action` key; a catalog whose `payload:` block declares a different `action`
  value is now reported as a `payload_action_conflict` validation error on `unity_project_action_list`, and invoking
  that action refuses with `project_action_catalog_payload_action_conflict` instead of silently contradicting the
  catalog's own declaration. The contract — hooks must accept the fully-qualified action id — is stated in the
  README scenario section. (2026-08-17 play-mode liveness retro, P1-3)
- Compiler diagnostics now carry provenance. Every payload built from bridge-state compiler evidence — the
  `compile_broken` refusal details and `unity_status_summary` — stamps `compiler_diagnostics_trust_class`
  (`confirmed` / `deferred_during_playmode` / `flag_only_not_verdict`, reusing the post-settle trust vocabulary) plus
  a `compiler_diagnostics_note` naming the remediation. A refusal can no longer quote diagnostics that a later
  recompile has already cleared, or a bare `script_compilation_failed` flag, as a current authoritative verdict
  without labelling them. (2026-08-17 play-mode liveness retro, P1-1)
- The mutation-delta warning is actionable. `passed_unverified_mutation_delta` and `passed_invalid_mutation_delta`
  verdicts now name the `xuunity.mutation-delta.v1` schema in the warning text and carry `mutation_delta_schema` plus
  `mutation_delta_contract_doc` pointing at the worked contract example
  (`docs/operations/SMOKE_TESTS.md#4c-mutating-project-action-delta-contract`), so a hook author no longer has to
  already know the shape the warning asks for. (2026-08-17 play-mode liveness retro, P1-4)
- The host-side compile gate no longer refuses `unity.playmode.set` for `exit`, `pause`, or `resume`. Exiting play
  mode is the remediation that lets Unity run the deferred recompile, so gating it created an in-band deadlock: a
  compile-broken play session could not be exited through the direct tool while the same transition expressed as a
  scenario step succeeded. Only `action=enter` remains compile-gated (fail-fast with diagnostics before Unity's own
  native refusal). (2026-08-17 play-mode liveness retro, P0-2)

## 0.3.57

Release tag: `v0.3.57`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.57
```

### Changed

- Released `v0.3.57` package metadata, server metadata, package manifests, and Git UPM examples.

### Added

- Compact scene and view envelopes. `unity_scene_open`, `unity_scene_snapshot`, and `unity_game_view_configure`
  now return compact operation envelopes by default, matching the released compact behavior of refresh, compile,
  test, Play Mode, and screenshot responses: the duplicated host lifecycle evidence block is dropped, the
  operation's own facts are preserved (scene transition, scene content with `root_object_count`, resolved game
  view), and `includeFullPayload=true` opts back into the full bridge payload. Live measurement: a scene-open
  response shrank from ~12,000 to ~540 bytes with identical decision content. The Game View screenshot
  image-byte budget is documented: base64 inlines only within `imageBudgetBytes` (default `48000`), otherwise
  `image_omitted_reason=payload_budget` directs the operator to read `file_path`.
- Byte-bounded console tail. `unity_console_tail` / `request-console-tail` and the `console_tail` scenario step now
  enforce a deterministic payload byte ceiling (`maxPayloadBytes` / `--max-payload-bytes`, default `16384`; `-1`
  returns the unbounded raw tail). Oldest items are dropped first; a single oversized newest item is
  content-truncated with an explicit marker. Every response carries the accounting fields `max_payload_bytes`,
  `byte_budget_enforced_by` (`unity_bridge` for the current package, `host` fallback for older packages),
  `byte_budget_truncated`, `items_dropped_for_byte_budget`, `newest_item_truncated`, and `payload_bytes_estimate`,
  and on truncation names `unity_console_grep` as the compact recovery tool. Raw `-1` behavior and existing
  `limit`/type filters are unchanged.
- Automated Unity package CI and a release tag gate. The `Unity Package CI` workflow compiles the package and runs
  its shipped EditMode/PlayMode self-tests on two supported Unity lines (`2022.3` and `6000.0`) through pinned
  `unityci/editor` images, each in two consumer lanes: `ugui` and a `no-ugui` project that proves the package and its
  core test assemblies work without uGUI. Consumer projects are scaffolded by the tested
  `scripts/testing/scaffold_unity_ci_project.py`, which pins `com.unity.test-framework` through the same policy the
  setup wizard uses. A missing Unity license secret fails the workflow loudly instead of skipping it. Release/tag
  preparation is now blocked on CI evidence: `scripts/testing/check_release_ci_gates.py` requires a completed,
  successful `push`/`workflow_dispatch` run of `Integration Tests` (Python on Windows/macOS/Linux),
  `Unity Package CI`, and `Discovery Checks` for the release SHA before the tag may be pushed, and the tag-push
  `Release Tag Gate` workflow re-verifies the same contract in CI. Contract tests pin workflow names, Unity version
  pins, lanes, and license-failure behavior to the gate script and documentation
  (`docs/operations/UNITY_PACKAGE_CI.md`).
- A scenario `project_refresh` step that times out waiting for settle now explains itself instead of leaving a bare
  `project_refresh_timeout`. The Unity step captures settle evidence at the timeout instant (settle phase, pending
  flag, compiling/updating flags, Play Mode state, stable idle ticks) and classifies it as `package_settle_timeout`,
  `compile_import_churn_timeout`, `editor_busy_timeout`, `idle_confirmation_incomplete`, or `lost_final_accounting`.
  Scenario summaries and the run-and-wait decision verdict promote a `refresh_timeout_recovery` block with the
  classification, its source, editor reachability, a concrete recovery command, and an explicit note that the Unity
  operation may have completed even though the waiter timed out. When the editor is reachable the recommended next
  action becomes `request_status_summary_then_compile_gate`; when host health says the editor is unreachable the
  classification is `editor_failure` and the action is `recover_editor_session`. Results written by an older package
  classify as `unclassified_legacy_payload` and still carry the guidance. The released
  `applied_mutation_settle_timeout` and cleanup verdicts keep their existing actions.

### Fixed

- Direct EditMode and PlayMode test responses no longer silently overwrite the
  callback-time Play Mode state with the host's post-idle observation. They now
  retain both observations, identify the source used by the compatibility field,
  flag a disagreement without changing test totals or verdicts, and reconcile
  the matching persisted test-result artifact after Unity has finished writing it.
  Final-status recovery retains the same provenance, legacy artifacts receive an
  explicit source label, and lifecycle churn cannot contradict the settled-state
  trust class.
- Consolidated the host-side UTC timestamp parser used by bridge heartbeat, journal, scenario polling, operation
  evidence, and Editor.log health paths. Every consumer now shares the timezone- and DST-independent conversion
  while retaining its existing invalid/empty timestamp contract.

## 0.3.56

Release tag: `v0.3.56`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.56
```

### Changed

- Released `v0.3.56` package metadata, server metadata, package manifests, and Git UPM examples.

### Fixed

- Refresh, compile, and direct-test post-settle envelopes now promote structural assembly-definition failures
  from the current bridge generation of `Editor.log`, even when Unity's in-memory diagnostic list still contains
  older C# rows. Duplicate references, unresolved references, invalid `.asmdef` JSON, and assemblies Unity refuses
  to compile are typed as `assembly_definition_error`, placed before secondary compiler diagnostics, and retained
  in compact output with a no-cache-cleanup recovery action. The fallback refuses an unusable log anchor instead
  of presenting a prior-session error as current truth.

## 0.3.55

Release tag: `v0.3.55`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.55
```

### Changed

- Released `v0.3.55` package metadata, server metadata, package manifests, and Git UPM examples.

### Added

- Declared-required tool arguments are enforced by the server before a call reaches Unity. `inputSchema.required`
  was advisory on both sides, so a client that ignored it could invoke a mutating operation with a missing
  argument; the host opened a Unity editor, attached a bridge generation, delivered the request, and only then
  did Unity reject it. The refusal now quotes the schema's own type, description, and enum values, and says
  `Nothing was executed`. Supplied falsy values are not treated as missing, so `approve=false` still reaches the
  operation that exists to refuse it, and `width=0` still reaches the game-view configure path.

### Fixed

- A quiet Editor.log is no longer mistaken for a rotated one. The rotation guard refused an anchor whenever the
  log's mtime predated the stamp describing it, but a live editor can leave its log untouched for minutes and
  still be the writer — measured on a real project as a `request_started` stamped seven minutes after the log's
  last write, which broke `since=` on any idle editor. Rotation is now claimed only when a replacement candidate
  exists and looks like the newer file, and `anchor_log_rotated` is reserved for a rotation whose sibling cannot
  serve the recorded offset.
- A dead editor's state no longer reports itself as ready. `build_bridge_stabilization_summary` accepted an
  `editor_running` argument but defaulted it to `True`, and four of its five callers relied on the default, so a
  stale state file produced `stabilized: true` and `safe_to_retry: true` in the same payload whose
  `host_health_classification` said `offline`. Liveness is now derived from the pid the state itself carries; only
  a state with no pid keeps the old optimistic answer.
- `transport_state.ready` and `transport_ready_for_requests` now mean "a request can be delivered", not "the
  recorded transport config looks usable". A dead editor's file still says `listener_state: listening`, which read
  as `ready: true`. The config-only verdict is preserved as `transport_config_usable`, with `bridge_state_live`,
  `not_ready_reason`, and `listener_state_source` beside it.
- `searched_scenes` no longer claims scenes the UI walk never opened. Roots share one node budget and are walked
  in scope order, so truncation stops the walk wherever the budget runs out, and `DontDestroyOnLoad` is appended
  last so it was the first scope to disappear. The budget semantics are unchanged; the new
  `target.scenes_not_reached` and the `ui_scope_truncated_before_all_scenes` warning name what was skipped.
- Compile argument validation now runs before the editor-busy guard. A caller in Play Mode with a bad argument was
  told to exit Play Mode, and the argument was still wrong afterwards.

### Added

- Every `source=editor_log` operation that opens a Unity editor as a side effect now says so in the payload
  itself: `editor_opened_by_this_call`, `editor_open_started_utc`, `editor_open_completed_utc`,
  `editor_open_duration_seconds`, and a note. The fact previously lived only inside
  `_xuunity_lifecycle.activation`, so a caller reading the payload — or a compact envelope, which whitelists
  fields — went on reporting the editor as not running after a call had launched it.

### Changed

- Argument validation inside the editor reports `operation_arguments_invalid` instead of
  `<operation>_failed`. The shared code carried by `XUUnityLightMcpEditorBusyException` is now an
  `IXUUnityLightMcpCodedException` contract, so any typed refusal maps through one resolver. Reporting a bad
  argument as `compile_player_scripts_failed` read as a compile verdict for a compile that never ran, and was
  misread that way in practice. Compile argument errors now name the parameter, list valid `BuildTarget` values,
  and state that nothing was compiled.

## 0.3.54

Release tag: `v0.3.54`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.54
```

### Changed

- Released `v0.3.54` package metadata, server metadata, package manifests, and Git UPM examples.

### Added

- `unity_ui_query`, `unity_ui_exists`, `unity_ui_get_text`, `unity_ui_get_bounds`, `unity_ui_tree_snapshot`, and
  `unity_ui_click` accept `targetKind=all_loaded_scenes`, plus `sceneName` and `includeDontDestroyOnLoad`, so an
  additive multi-scene project whose active scene is a bootstrap scene can be read and clicked. Every UI read now
  reports `scene_scope`, `searched_scenes`, `loaded_scenes`, and `dont_destroy_on_load_included`, and each node
  carries `scene_name`.
- `ui_target_out_of_scope`: a distinct diagnostic for a target that exists in a loaded scene outside the searched
  scope. `ui_target_not_found` now means only "no such object anywhere".
- `unity_console_grep` and `unity_console_tail` accept
  `since=playmode_start|bridge_generation|request_id` for `source=editor_log`, and echo
  `since_anchor`, `searched_from_line`, and `line_numbering_basis`. The editor package records the Editor.log byte
  offset at Play Mode entry and at bridge-generation start into `bridge_state.json`, and per request into the
  request journal — one stat per operator-issued request, never one inside the 0.5 s request pump. `since=request_id`
  also needs `sinceRequestId`, and answers "did *this* call log it", which a play-session anchor cannot. The same
  anchors are available on the CLI as `--since` / `--since-request-id`.
  A `session_start` anchor was implemented and then dropped: the host stamps the log size *before* launching
  Unity, but Unity truncates the log on start, so the recorded offset belongs to the previous log. It is either
  caught as `anchor_stale` or — once the new log grows past it — silently points at an arbitrary byte.
- `editor_in_play_mode`: a distinct refusal code for `unity.compile.player_scripts`, `unity.compile.matrix`, and
  `unity.build_player`, carrying both valid next actions instead of a generic "editor is busy".
- `post_settle_compile_trust_class` (`confirmed` / `editor_still_busy` / `deferred_during_playmode`) on refresh,
  compile, and test payloads, so a refresh that settles while the editor is playing no longer looks like a
  trustworthy green.
- `imageBudgetBytes` on `unity_game_view_screenshot` (default 48000). Above the budget the base64 is dropped and
  the payload reports `image_omitted_reason=payload_budget` with `file_path` intact.
- `payload_mode: compact_operation` now covers `unity.playmode.state`, `unity.playmode.set`, and
  `unity.game_view.screenshot`, each with an `includeFullPayload` opt-out.
- `projects_blocked`, `blocked_projects`, and an `aggregate_hint` in the multi-project batch compile rollup, plus a
  `blocked_by_live_editor` operator verdict, so a live-editor refusal no longer reads as a compile failure.

- `out_of_scope` on `unity.ui.query` / `exists` / `get_text` / `get_bounds`: a zero-match selector re-probes the
  widest scope before answering, so "no match here" and "no match anywhere" are distinguishable. Reported as a
  warning where zero matches are legal, and as the `ui_target_out_of_scope` error where a single match is required.
- `log_lane` on every `source=editor_log` payload, naming which log the read actually used and whether the editor
  writes it: `host_owned_logfile`, `editor_reported_platform_log`, `rotated_sibling`,
  `host_default_not_editor_reported`, `stale_not_written_by_live_editor`, or `unverified_editor_log`. Carries
  `editor_log_mtime_utc`, `editor_log_age_seconds`, and `heartbeat_age_seconds` so a stale log next to a live
  heartbeat is visible in one call, plus `log_lane_caveat` on the stale lane.
- `ui_scope_probe_incomplete`: a zero-match answer whose wider-scope probe was itself cut short by `maxNodes` or
  `maxDepth` no longer claims "no node in any loaded scene".
- `ui_scene_selector_ambiguous` and `target.scene_selector_ambiguous` when `sceneName` matches several loaded
  scenes, which previously widened the scope silently.

### Fixed

- `unity_console_grep` / `unity_console_tail` no longer default to a log the editor is not writing.
  `resolve_editor_log_path()` now prefers `bridge_state.editor_log_path` when a live bridge reports one; an
  explicit `editorLogPath` still wins. The host default is only correct for editors the host launched with
  `-logFile`, so for a Hub-opened editor the default could search a file untouched for hours while a healthy
  editor logged elsewhere — measured on a live project as a 12-hour-stale log returning a match with no
  staleness signal. The backing state is now read for every `source=editor_log` call, not only anchored ones.
- A `since` anchor is refused as `anchor_stale_dead_session` when `bridge_state.json` belongs to an editor that is
  no longer running. The liveness verdict existed one call away but an `or` fallback re-admitted the stale state,
  so a dead session's offsets were applied to the next session's log once it grew past them — the failure mode
  that got the `session_start` anchor removed.
- A `since` anchor no longer trusts a rotated log path. Unity renames `Editor.log` to `Editor-prev.log` when a
  second editor starts, and the first editor keeps writing the renamed file while `Application.consoleLogPath`
  still returns the static path; path equality, file size, and editor liveness all pass while the offset points
  into another editor's log. A log older than the stamp that describes it now forward-resolves onto its
  `-prev` sibling (`forward_resolved_editor_log_path`) or is refused as `anchor_log_rotated`. Searching the
  sibling directly is no longer reported as `anchor_log_mismatch`, and the sibling is a discovery candidate for
  `build_editor_log_identity`.
- The mid-line fabricated-match defect was also reachable at the `max_chars` truncation boundary, not only at the
  anchor: a truncated window began mid-line, so a grep for `MARKER` could match the tail of `xxNOMARKER` while
  the payload claimed `session_scoped_editor_log`. Reproduced on a real 1,187,704-byte scope and fixed.
- `unity_console_tail` reported line numbers several lines early: blank lines were filtered before numbering
  while the payload claimed `editor_log_absolute`. Numbering now happens before filtering.
- `since=request_id` verified nothing about log identity, because the offset comes from the request journal while
  the path check reads `bridge_state`, which `recover-editor-session` deletes. The editor now stamps
  `editor_log_path` beside `editor_log_offset_bytes` in the `request_started` event, and an offset with no
  identity is refused as `anchor_identity_unverified`.
- `request-console-tail` never ran: it was registered in the parser but `cmd_request_console_tail` was missing
  from the `server_cli_commands` re-export, so `build_parser()` bound no callable and the command printed help and
  exited 1 — including its documented `--since` anchors. `ui-vision-packet`, `ui-vision-submit`, and
  `ui-interaction-validate` were dead the same way. A sweep test now fails if any subcommand loses its callable.
- `unity.ui.click` reported a bare "matched no node" when the target lived in an unsearched scene, because the
  root-canvas out-of-scope case arrives as a warning and only errors were inspected. It now surfaces the scope
  diagnostic and names the scenes it searched.
- `out_of_scope` was only set on the zero-match path, so a target whose *root* was out of scope returned the
  `ui_target_out_of_scope` error with `out_of_scope: false`.
- Out-of-scope remediation no longer tells a `game_object_name` / `game_object_path` caller to retry with
  `targetKind=all_loaded_scenes`, which would discard `targetValue` and return an unrelated tree; it advises
  `sceneName` and keeps the kind.
- An Edit Mode zero-match at `all_loaded_scenes` no longer pays a second full tree walk that cannot find
  anything: `DontDestroyOnLoad` is unreachable in Edit Mode, and the widest-scope test required its flag.
- `target.scene_name` / `scene_path` no longer name a scene the call never searched, so a mistyped `sceneName`
  stops reporting the active scene as its target.

- A `since` anchor is refused as `anchor_log_mismatch` when the editor measured its offset against a different
  Editor.log than the one being searched. The editor stamps offsets against `Application.consoleLogPath`, while
  the host defaults to the project-local log — the same file only when the host launched the editor with
  `-logFile`. An editor opened from the Hub writes to the platform Editor.log, and applying its offset to the
  project-local one would have scoped the search to an arbitrary byte while still reporting
  `session_scoped_editor_log`.
- A `since` offset that lands mid-line no longer keeps the partial leading line. The editor records
  `FileInfo.Length` at a moment in time, so it can split a line being written: an offset splitting
  `xxNOMARKER here` left `MARKER here`, which a grep for `MARKER` reported as a hit on a line that literally
  says `NOMARKER` — a false positive carrying `result_trust_class: session_scoped_editor_log` and no caveat.
  The anchor now reports `starts_mid_line` and `partial_leading_line_dropped`.
- A truncated anchored scope no longer mixes numbering bases. `read_editor_log_scope` keeps the tail of the
  scope, so the window does not start at the anchor; `searched_from_line` now starts the window's own numbering
  at 1 alongside `line_numbering_basis: anchored_scope_relative`, and the anchor's absolute line moves to
  `since_anchor.anchor_line`.
- `unity.ui.click` re-resolved its target with `GameObject.Find(node.path)`, which cannot address every object the
  widened scope can now reach and silently picks the first same-named object across scenes. The click target is now
  the exact `Transform` the tree walk matched.
- `dont_destroy_on_load_status` reported `included` while `dont_destroy_on_load_included` was `false` under a
  narrower scope: the `DontDestroyOnLoad` scene is discovered for `loaded_scenes` under every scope but only
  *searched* under some. It now reports `out_of_scope_for_target_kind` in that case.

## 0.3.53

Release tag: `v0.3.53`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.53
```

### Changed

- Released `v0.3.53` package metadata, server metadata, package manifests, and Git UPM examples.

### Added

- Added a capability-gated uGUI PlayMode test assembly that exercises the real
  guarded-click scenario-step path. The tests prove exactly-once delivery, a
  decision-bearing `ui.interaction.v1` receipt, before/after semantic state
  change, `playmode_state=playing`, and refusal without a minted receipt. The
  package self-test runner now includes the assembly when `com.unity.ugui` is
  available while retaining the dependency-free core PlayMode lane.

### Fixed

- Fixed the clean-project EditMode gate by removing an accidental uGUI
  dependency from the core prefab-mutation test. The allowlisted component test
  now uses Unity's built-in `MeshFilter` and proves both the add and remove
  transactions. Clean Unity `2022.3.62f3` and `6000.0.58f2` projects each pass
  EditMode `62/62` and the dependency-free PlayMode lane `5/5`.

## 0.3.51

Release tag: `v0.3.51`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.51
```

Two things land together: the residuals from the first consumer run of the
reference-driven UI acceptance surface, and the repair of `v0.3.50`, whose TMP
test assembly did not compile. That defect is the reason the editor package is
now built and tested by a real editor before a tag is cut rather than after — the
first blocker in
[`XUUNITY_MCP_ENTERPRISE_READINESS_DESIGN_2026-07-31.md`](docs/architecture/designs/XUUNITY_MCP_ENTERPRISE_READINESS_DESIGN_2026-07-31.md).

### Fixed — v0.3.50 package repair

- The TMP EditMode test assembly introduced in `v0.3.50` did not compile:
  `XUUnityLightMcpUiTreePayload` is internal and the new assembly had no
  `InternalsVisibleTo` grant, and the tests used `Is.AnyOf`, which the NUnit
  version Unity ships does not define. `v0.3.50` therefore shipped a package
  whose tests could not build for any consumer that lists it in `testables`.
- The TMP and prefab-defect fixtures failed headless. Creating a TMP label logs
  a graphics-device message on a 2021.3 runner, and the prefab-defect test
  deliberately imports a broken prefab; the test framework fails a test on any
  unhandled error log. Both now scope `LogAssert.ignoreFailingMessages` to the
  fixture that needs it and reset it in teardown.
- A TMP reader test asserted that a label with no font assigned reports
  `unresolved`. TMP substitutes its default font asset when one is available, so
  the assertion was wrong in a normal project and the corrected form was wrong in
  a bare one, where TMP Essential Resources are absent. It now asserts the
  invariant the explanation lane depends on — the status and the named font
  agree — which holds in both environments.
- Validated by execution on both supported lines rather than asserted: Unity
  `2021.3.45f2` and `6000.0.58f2` each report 99 EditMode tests, 98 passed, 0
  failed, and the one graphics-device render test correctly self-skipping
  headless. The TMP reader tests and the prefab script-GUID defect test — retro
  section 9 case 4, previously uncovered — execute for the first time. The core
  assembly was checked for the constraint-gating claim directly against the built
  DLL: `com.xuunity.light-mcp.Editor.dll` carries no `UnityEngine.UI` or
  TextMeshPro assembly reference while both satellites do.

Closes the four residuals from the first post-release consumer run of the
reference-driven UI acceptance surface, recorded in
`docs/archive/retros/2026-07-31_shipped_ui_acceptance_toolchain_first_run_retro.md`.
The protocol held end to end in that session; what it exposed was a mutation
receipt that could report success for a write that did nothing, a semantic
acceptance lane that could not be reached from the isolated-render lane, and two
surfaces whose default output was mostly noise.

### Fixed

- `unity_prefab_mutate` reports `status: "no_op"` for a value-setting operation
  whose serialized value did not change, and carries `no_op_count` on the
  transaction. It previously reported `applied` with `before == after`, no
  warning, and a passing `post_validation` — a false-positive receipt on the one
  surface where `expectedSha256`, atomic rollback, `post_validation`, and
  `reversible_patch_json` all presume the change report is truthful. An operator
  who did not re-measure the render shipped the wrong value believing it.
- Enum properties are refused rather than clamped when the supplied index is out
  of range, as `prefab_mutation_enum_value_invalid`, naming the valid
  `name=index` pairs. `SerializedProperty` addresses an enum by member index
  while a caller naturally supplies the enum's underlying value, so the natural
  call was silently discarded.
- `unity_ui_reference_compare` returns a successful envelope whenever the
  comparison ran. A passing visual lane was previously delivered inside an
  `<error>` envelope whenever an optional interaction lane or a pending semantic
  lane left overall `reference_acceptance` short of `passed`, forcing the
  operator to re-read a large payload to confirm the tool had not malfunctioned.
  The error channel is now reserved for a comparison that could not compute a
  visual verdict at all.

### Added

- `unity_prefab_render` and `unity_prefab_snapshot` persist the `ui.read.v1`
  snapshot beside the capture and return `snapshot_path`. The comparison surface
  consumes a snapshot by path, so while the snapshot was returned inline only, a
  reference declaring `acceptance.semantic: "required"` was structurally
  unsatisfiable outside Play mode and reported
  `not_evaluated / no_ui_snapshot_supplied` permanently.
- `unity_prefab_render` accepts `overrides`, the same typed operation list as
  `unity_prefab_mutate`, applied to the preview-scene instance only and never
  written to the asset, reported back as `applied_overrides`. Rendering a second
  runtime-driven UI state previously required mutate → render → inverse-mutate on
  a prefab shared by twelve projects; 54% of one session's mutation calls existed
  only to work around its absence. A failing override fails the render instead of
  capturing the un-overridden state.
- `set_serialized_field` writes asset-typed object references — `Sprite`,
  `Material`, `TMP_FontAsset`, meshes, ScriptableObjects — addressed by
  project-relative path or 32-character GUID, with `assetSubAssetName` (or a
  `path#SubAsset` suffix) for a sub-asset such as a sliced sprite, and
  `valueKind: "null"` to clear. Component and `GameObject` references stay
  refused, which is the guardrail that actually prevents swapping a component for
  another type. Refusing asset references was the only remaining reason to
  hand-edit prefab YAML.
- `unity_prefab_validate` accepts `unassignedReferenceScope`
  (`project_scripts` | `required` | `all`), defaulting to `project_scripts`, and
  always reports `unassigned_reference_suppressed_count`. One call with
  `reportUnassignedReferences` previously returned ~57 findings that were all
  standard-empty uGUI/TMP optional fields, and the one genuinely interesting
  empty field in the prefab was indistinguishable from them. `required` reads the
  project's own convention — a field attribute whose type name starts with
  `Required` — and is empty for a project that uses no such convention.
- `unity_console_grep` accepts `excludePattern` and suppresses build-pipeline
  progress lines (`CopyFiles`, `[n/m ...]`) by default on both the console-buffer
  and Editor.log lanes, reporting `excluded_count` and
  `build_pipeline_suppressed_count`. A grep for a feature keyword returned 159
  matches that were all `CopyFiles` lines, because the compile job had been named
  after the feature. `includeBuildPipelineNoise: true` restores them. A
  cross-language test pins the two lanes to the same pattern.
- `unity_prefab_mutate` reports `drift_guard`: `precondition_matched`,
  `unguarded`, or `drifted`. An Editor-API write goes through the editor's
  in-memory copy, so a serialized asset edited on disk without an intervening
  `unity_project_refresh` was silently overwritten, and nothing warned. Whether
  the editor's copy still matches the file is only decidable from the caller's
  own `expectedSha256`: from inside the editor, a file rewritten by an external
  tool and a file Unity itself reimported are indistinguishable, and an inferred
  check refuses legitimate writes. A transaction without a precondition therefore
  says so and carries the observed hash to pass next time, rather than implying
  the check ran.

### Changed

- A stale `expectedSha256` now fails as `prefab_mutation_asset_drifted` rather
  than `prefab_mutation_precondition_failed`, and names `unity_project_refresh`
  as the remedy for a stale editor import. Callers matching the old code must
  update.
- `unity_prefab_render`'s `includeSnapshot` defaults to `false`. The inline
  snapshot is large and the comparison tool cannot consume it; `snapshot_path` is
  what closes the semantic lane. Pass `includeSnapshot: true` to restore the
  previous response shape.
- An enum's `before`/`after` in the mutation change table name the enum member
  instead of its index, so the emitted `reversible_patch_json` carries a
  `restoreValue` that can be replayed through `stringValue`.

## 0.3.50

Release tag: `v0.3.50`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.50
```

This release closes the findings of an independent external audit of the
reference-driven UI acceptance surface shipped in `v0.3.49`. Several of them were
false passes: evidence that had not been earned, a mask policy that measured a
different quantity than the comparison applied, and a similarity grid that failed
the identical design captured at another resolution. Each fix is re-checked by
`scripts/testing/check_audit_regressions.py`, which also asserts the opposite
direction — that captures which are legitimately the same screen still pass.

### Security

- A scenario result only counts as an editor receipt when it is read from the
  editor's own results directory. A file the caller named anywhere else is
  reported as `evidence_source=unverified_result_path` and cannot reach
  `visual_determinism=proven`. Previously a hand-written JSON file passed as
  `fixtureResultPath` earned `reference_acceptance=passed` and
  `decision_ready=true` across every lane, because the only thing separating a
  receipt from a caller assertion was which argument the JSON arrived through.
- `judges_required` and `allow_self_review` are covered by `packet_hash`, so the
  independence half of the vision bar cannot be lowered after a judgement while
  stored reviews still read as valid.
- PNG decompression is bounded by the size the declared image needs. A 782 KB
  file declaring a 1x1 image drove peak RSS to 1.6 GB and decoded successfully;
  it now costs 32 MB and a typed `ui_reference_image_too_large`.
- PNG chunk CRCs are verified. A tampered `IHDR` silently changed the decoded
  dimensions, and those dimensions are what the registry records as the
  reference viewport.

### Changed

- **Breaking.** A reference that declares a single full-screen region is refused.
  One whole-screen average dilutes a missing element by the share of the screen
  it occupied, so a missing button or body paragraph scored above the floor and
  passed. Existing references with one full-screen region must be re-registered
  with a region per meaningful UI area.
- **Breaking.** `fixtureResultPath` and `interactionResultPath` outside the
  editor's results directory no longer produce decision-ready evidence.
- Comparison-grid cells are area weighted, so each source pixel contributes to
  the cells it overlaps in proportion. The identical design captured at 2x, 3x or
  4x now scores as identical instead of failing on binning phase.
- Masks are charged the grid-cell footprint they actually suppress rather than
  their declared pixel area, and the per-region cap applies to every declared
  region rather than only required ones.
- The `blocked_lanes` filter matches `failed_lanes`: an `optional` lane that ran
  and could not decide now gates the verdict instead of being dropped from it.
- `device` is a first-class acceptance lane with a pass/fail vocabulary and
  capture-resolution reconciliation. An acceptance key that a manifest does not
  declare takes its documented default, so references registered before a lane
  existed stay valid.
- `serialized_reference_type_mismatch` is severity `error`. Only `error`
  increments the failure count, so an unassignable serialized reference left
  prefab validation passing.

### Added

- Per-region content-coverage check, independent of region area, so a missing
  element inside a larger region fails even when cell similarity stays above the
  floor.
- `capture_below_comparison_grid` refusal for a capture smaller than the
  comparison grid, which previously raised `IndexError` mid-comparison.
- `scripts/testing/check_audit_regressions.py`: 25 executable checks that
  reproduce each audit finding and assert it stays closed, including a
  benign-variation sweep against false rejections.
- Cross-language pins for `playmode_state`, `targetKind`, clip/material/font
  states, bridge refusal codes and the file-IPC layout; `bridgeOperation`
  coverage widened from the ui/prefab subset to every declared editor operation.
- TMP EditMode test assembly and a prefab-defect test for an unresolvable script
  GUID, both previously uncovered.
- Added `unity_sdk_package_restore` and `request-sdk-package-restore`, a
  closed-project Unity batch lane that waits for Package Manager's registered
  graph to become idle-stable, then atomically records package ids/versions,
  direct dependencies, dependency-XML hashes, and manifest/lock hashes. The
  verdict is decision-ready only when Unity publishes a successful run-bound
  receipt and the same-project editor process is proven closed after exit.

### Fixed

- A rejected `overwrite=true` re-registration restores the previous
  `expected.png` instead of deleting it and leaving a manifest with no image,
  which permanently broke a working reference.
- Nested scenario operations pass through the capability gate. A
  constraint-gated operation threw out of the step handler and the scheduler
  persisted `scenario_runner_failed` without jumping to cleanup, stranding the
  editor in Play mode.
- `unity_prefab_render` builds its snapshot before detaching the render target,
  so node screen rects are not scaled by the editor display size.
- A vision review the normalizer rejects is refused rather than stored, a second
  submission by the same judge is refused rather than silently overwriting a
  previous verdict, and an unreadable review file blocks instead of being
  indistinguishable from no review.
- Duplicate or case-variant rubric criterion keys are an error instead of
  silently overwriting a low score; the vision score floor is 1, so a manifest
  cannot declare a bar no review can fail.
- A region that could not be compared reports `passed: false` rather than
  `null`, which read as a pass to any caller testing `is not False`.
- The region background is the dominant colour that actually occurs in the
  region; an independent per-channel median invented a colour the image never
  contained.
- The `sdk_package_restore` tests built a macOS-shaped Unity installation and
  failed on Windows and Linux, and an assembly-ownership assertion compared a
  native path separator against `"Ugui/"`. Both predate this release.

## 0.3.49

Release tag: `v0.3.49`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.49
```

This release adds reference-driven UI acceptance: a supplied design image becomes a
hash-pinned contract, a Game View or prefab capture is compared against it on a
resolution-independent similarity grid, and the verdict is decided across four lanes —
visual, semantic, interaction, and AI vision. Pixel equality is never the bar.

### Changed

- Released `v0.3.49` package metadata, server metadata, package manifests, and Git UPM examples.
- An acceptance lane marked `optional` that was actually evaluated and failed now fails
  the comparison. `optional` means the lane may be skipped, not that its failures do not
  count; only `not_required` opts a lane out of the verdict. This previously let a failing
  optional semantic lane pass silently.

### Added

- Added the reference-driven UI acceptance surface: `unity_ui_reference_register`,
  `unity_ui_reference_validate`, `unity_ui_reference_compare`, and the matching
  `ui-reference-register` / `ui-reference-validate` / `ui-reference-compare` host
  commands. A supplied design PNG becomes a hash-pinned `xuunity.ui-reference.v1`
  contract with declared viewport, comparison regions, reviewable masks, tolerance
  profile, and per-lane acceptance requirements.
- UI comparison is tolerance-based similarity on a resolution-independent cell grid
  (exact box average, local contrast, and per-region layout bounding boxes) rather
  than pixel equality, so a Game View capture whose resolution differs from the
  reference is valid input. `strict`, `balanced`, and `lenient` profiles plus
  per-reference numeric overrides control how close counts as accepted. Orientation
  or aspect mismatch is refused as `comparison_not_comparable` with recommended
  same-aspect capture resolutions and no score.
- Comparisons publish `actual.png`, `overlay.png`, `diff.png`, `metrics.json`, and
  `verdict.json`, and return `reference_acceptance` of `passed`, `failed`, `blocked`,
  `pending_lanes`, or `pending_manual_style` with a separate `decision_ready` flag.
  A passing verdict requires proven capture stability, and required semantic or
  interaction lanes that no tool can yet evaluate keep the reference pending instead
  of reporting acceptance.
- Added the read-only uGUI and prefab inspection surface (`xuunity.ui.read.v1`):
  `unity_prefab_snapshot`, `unity_prefab_validate`, `unity_ui_tree_snapshot`,
  `unity_ui_query`, `unity_ui_exists`, `unity_ui_get_text`, and `unity_ui_get_bounds`.
  Nodes carry a stable-within-snapshot path, active state, components, effective
  CanvasGroup alpha, raycast blocking, canvas sort order, screen-space bounds, and —
  where a backend reader is present — text, resolved font/material, interactability,
  and clip state. Every response reports `proof_class`, truncation, and ambiguity
  instead of hiding them, and no answer is ever derived from a screenshot or OCR.
- `unity_prefab_validate` reports typed pre-PlayMode defects: `missing_script_guid`,
  `serialized_reference_missing_component`, `serialized_reference_type_mismatch`,
  `missing_prefab_instance`, and opt-in `serialized_reference_unassigned`. Lanes that
  need an unavailable backend are listed in `lanes_not_evaluated` rather than passing
  silently.
- The uGUI and TextMeshPro readers ship as constraint-gated satellite assemblies
  (`com.xuunity.light-mcp.Editor.Ugui` / `.Tmp`), so the core editor assembly keeps
  zero package references and a project without `com.unity.ugui` still compiles — it
  simply reports the UI surface as `semantic_ui_partial` with the reason.
- `unity_ui_reference_compare` accepts `uiSnapshotPath` and stitches every failed
  region to the UI nodes whose bounds cover it, converting Unity's bottom-left screen
  pixels to top-left reference pixels with the transform recorded in the payload. Each
  failed region gains `explained_by` (ranked candidate nodes, per-node suspicions, a
  `likely_cause`, and a plain-language summary), so "region body is 0.59 similar"
  becomes "'Canvas/Body' overlaps this region and its font asset did not resolve". A
  region no node covers is reported as its own finding.
- The semantic acceptance lane is now real: when a snapshot is supplied, the
  reference's declared `requiredUi` selectors are checked against it and the lane
  reports `passed`/`failed` with typed failures (`ui_node_not_found`,
  `selector_ambiguous`, `ui_text_mismatch`, `ui_node_not_interactable`,
  `ui_node_not_visible`). A required-lane failure fails the reference even when the
  pixels match.
- Added the `xuunity.ui-fixture.v1` readiness contract plus `unity_ui_fixture_validate`
  and the `ui-fixture-validate` host command. A project hook reports `ui_fixture`
  (fixture and semantic state id, frozen clock, pinned locale, data source, resolved
  viewport/safe-area, and ready-predicate evidence) inside its payload; the host
  validates it, surfaces it in scenario hook summaries, and derives
  `visual_determinism`. Live or mixed data without a recorded immutable payload hash,
  an unfrozen clock, or an unpinned locale downgrade a comparison automatically
  instead of by convention.
- `unity_ui_reference_compare` / `ui-reference-compare` accept `fixtureResultPath`, so
  fixture evidence is read from the scenario result the editor wrote, with a hashed
  receipt naming the run, step, and hook. Caller-supplied `fixtureEvidence` is still
  accepted but is never receipt-backed and can no longer make a comparison
  `decision_ready`. `project-hook-scaffold --ui-fixture` generates a compliant hook
  that ships unsatisfied so it fails closed until the project fills it in.
- Added `unity_prefab_render`: renders a prefab in an isolated preview scene
  under a controlled Canvas at the declared viewport and safe area without booting the
  application, and returns both the PNG and the `ui.read.v1` snapshot it rendered, in
  render-pixel space, ready to feed straight back into `unity_ui_reference_compare`.
- Added `unity_prefab_mutate`: a typed, atomic prefab transaction through the
  Editor API — `set_serialized_field`, `set_rect_transform`, `set_canvas_group`,
  `set_active`, `delete_child`, `create_child_from_template`, `add_component`,
  `remove_component`. It previews by default, requires `approve` plus
  `previewOnly=false` to write, supports an `expectedSha256` precondition, re-validates
  bindings after mutating and discards the batch if validation fails, emits a
  reversible inverse patch, refuses ambiguous selectors and non-allowlisted components,
  and excludes object-reference fields so a component can never be swapped for another
  type.
- Added `unity_ui_click`: one guarded semantic click delivered through the
  EventSystem to a unique selector, never a coordinate click. It requires explicit
  `approve=true` and `action="click"`, refuses ambiguous, hidden, non-interactable,
  raycast-transparent, and handler-less targets, and records the matched node, the
  delivery mechanism, and before/after snapshot signatures.
- Added the device acceptance lane: `captureLane` (`game_view` | `device`) plus
  a `device` descriptor recording model, OS, resolution, orientation, safe-area insets,
  and build revision. A Game View comparison reports the device lane as
  `not_evaluated` and is never presented as device parity; a device capture with an
  incomplete descriptor blocks that lane instead of passing it.
- Added the AI-vision acceptance lane (`xuunity.ui-vision-review.v1`):
  `unity_ui_vision_packet` / `ui-vision-packet` renders one side-by-side review sheet
  (reference left, candidate right, scaled to a shared panel height, failed regions
  outlined on both panels) and ships the rubric with it; `unity_ui_vision_submit` /
  `ui-vision-submit` records a judgement and returns the lane. This answers what a
  cell-similarity score cannot: whether the candidate is recognisably the same screen in
  style, placement, and size. Every required criterion needs a score and a stated
  observation, the overall score is clamped to the worst required criterion plus one, the
  review is hash-bound to one exact image pair and expires as `vision_packet_stale` when
  either image changes, and `judge.role` records whether the judge was the agent that
  authored the UI. Numeric scores are withheld from the packet by default so the
  judgement is not anchored to the number the grid already produced. The bar moves with
  the `strict`/`balanced`/`lenient` profile and can be overridden or have criteria waived
  per reference through `visionPolicy`; no profile requires the top score.
- A comparison now reports `lane_disagreement`. Grid-passed with review-failed is
  `vision_contradicts_similarity` and fails the comparison, because cell similarity cannot
  see a wrong icon, a different type family at the same weight, or a mirrored arrangement.
  Grid-failed with review-passed is `similarity_may_be_over_strict` and names the looser
  tolerance profile that matches the observed similarity, so an over-tight bar is a
  deliberate reference-level decision rather than a per-comparison override.
- The interaction lane is real instead of a permanent `not_evaluated`. A new `ui_click`
  scenario step delivers a guarded click inside a Play-mode scenario and emits a
  `xuunity.ui-interaction.v1` receipt; `required_interactions` on the reference declares
  what must be proven, and `unity_ui_reference_compare` reads the receipt from
  `interactionResultPath`, defaulting to `fixtureResultPath` so one Play-mode run can
  establish the fixture and prove the interactions. Delivery in Edit mode **blocks** the
  lane rather than passing it: it proves handler wiring, not a running user path. A
  refused, undelivered, or effect-free click fails the lane. Added
  `unity_ui_interaction_validate` / `ui-interaction-validate` for the evidence on its own.
- `unity_ui_reference_register` / `ui-reference-register` accept `requiredInteractions`
  and `visionPolicy`, and `acceptance` gained a `vision` lane (default `optional`).

## 0.3.48

Release tag: `v0.3.48`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.48
```

### Changed

- Released `v0.3.48` package metadata, server metadata, package manifests, and Git UPM examples.

### Added

- Added capability-gated `unity.sdk.android_resolve`,
  `unity_sdk_android_resolve`, and `request-sdk-android-resolve`. The typed lane
  uses EDM4U's completion callback, requires active Android plus Android Build
  Support, waits for declared generated outputs to be SHA-256 stable across
  consecutive idle ticks, and verifies explicit expected coordinates before
  returning a decision-grade rollout verdict.
- Added a standardized `xuunity.mutation-delta.v1` trust contract for mutating
  project actions. Hook summaries promote before/after/added/removed/changed
  counts, while `unity_project_action_invoke` distinguishes successful Unity
  execution from decision readiness and warns on missing, invalid, or
  destructive-drop evidence. Mutating hook scaffolds now emit the contract.
- Extended `unity_sdk_generated_diff_guard` / `sdk-generated-diff-guard` to
  cover Git-untracked generated outputs with an explicit, fingerprint-bound
  `Library/` baseline. Capture refuses a dirty tree apart from the selected
  untracked outputs; comparison fails closed when the project path, Unity
  version, package-lock hash, configured SDK versions, or snapshot integrity
  no longer matches the captured provenance.
- SDK generated-diff guard reports are now registered automatically as
  `sdk_generated_diff_report` artifacts after the JSON evidence is published.
  Passing and failed verdicts return the report hash plus the artifact-registry
  path, so rollout evidence stays durable and directly discoverable.

### Fixed

- Typed Android resolver callback failure/loss, missing or unstable generated
  output, missing expected coordinates, and inactive/unsupported Android target
  now produce explicit failed-closed classifications. Deferred completion state
  is atomically persisted, package-operation busy state is cleared after
  response handoff, and cached capability reports invalidate when EDM4U or
  Android support availability changes.
- Android `unity_edm4u_resolve` now fails closed with
  `edm4u_android_target_not_active` unless `BuildTarget.Android` is active, and
  rejects a missing Android Build Support module. Successful requests report
  the confirmed target precondition while explicitly keeping resolver-output
  freshness unproven and the rollout verdict non-decision-ready.
- `project_defined_hook_poll_until` now treats a passive hook payload with
  `status: not_started` as keep-waiting instead of an immediate unmatched-status
  failure. Explicit `passWhen` and `failWhen` matches retain precedence, all
  other unmatched statuses fail closed, and the existing timeout remains the
  terminal bound.

### Validation

- Typed resolver coverage passes focused host protocol/parity/atomicity tests
  `77/77`; current-source Unity `2022.3` package EditMode `24/24` and PlayMode
  `5/5`; real EDM4U callback failure and local-Maven success routes; a
  development-system consumer `14/14` + `5/5`; and a Unity `6000.0` consumer
  compile matrix `6/6`, acceptance `10/10`, contract/lifecycle, and
  project-action consistency route. The full host suite passes `476/476` with
  13 expected platform skips.
- Android-target precondition coverage passes focused host tests `61/61` and
  the full host suite `476/476` with 13 expected platform skips. Current-source
  package self-tests pass on Unity `2022.3`: EditMode `20/20` and PlayMode
  `5/5`. A Unity `6000.0` consumer passes compile matrix `6/6`, acceptance
  scenario `10/10`, and the refresh/compile contract. Its PlayMode and focused
  EditMode test requests correctly fail closed on a pre-existing unsaved scene;
  that unrelated user state was preserved. Both consumer package manifests and
  locks were restored byte-identically.
- SDK artifact-registration coverage passes focused guard/protocol/parity tests
  `80/80` and the full host suite `476/476` with 13 expected platform skips.
  A live Unity `6000.0` consumer guard passes across five Git-tracked Android
  outputs with zero changes and returns a registered report hash/pointer.
- Focused mutation-delta/protocol/parity tests pass, and the full host suite
  passes all `475` tests with `13` expected platform skips.
- A Unity `2022.3` development-system consumer passes package EditMode `14/14`
  and PlayMode `5/5`. A Unity `6000.0` consumer passes compile matrix `6/6`,
  acceptance scenario `10/10`, refresh/compile contract, PlayMode settled-state
  and lifecycle recovery, healthy final status, and project-action catalog
  consistency. Consumer package manifests and locks remain byte-identical.
- Focused SDK guard, protocol/parity, launcher-flavor, and subprocess-contract
  tests pass for the Git-tracked and Git-untracked baseline lanes.
- Host regression passes all `471` tests with `13` expected platform skips.
- Current-source package self-tests pass on a Unity `2022.3` consumer:
  EditMode `18/18` and PlayMode `5/5`, including passive `not_started` polling
  and explicit-failure precedence. A Unity `6000.0` consumer passes its compile
  preflight `6/6`, acceptance scenario `10/10`, refresh/compile contract,
  PlayMode lifecycle recovery, final-health, and project-action consistency
  routes.

## 0.3.47

Release tag: `v0.3.47`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.47
```

### Changed

- Released `v0.3.47` package metadata, server metadata, package manifests, and Git UPM examples.
- Requested EditMode and PlayMode filters that select zero tests now report the
  non-passing `test_filter_no_match` verdict with the requested-filter summary,
  direct counts, and one-refresh recovery guidance; unfiltered zero-test runs
  remain `no_tests`.
- The EditMode resolver safely attempts to load an explicitly requested test
  assembly before cataloguing its test names, and the public cold-discovery
  smoke refreshes once before requiring its fully qualified target.

### Fixed

- Removed catastrophic regex backtracking from Unity-process classification on
  long non-Unity command lines.
- Kept package self-tests from overwriting an active bridge test-run state and
  removed their temporary generated scene root when the test created it.

### Validation

- Consumer-project Unity validation passed the package self-test lane: EditMode
  `16/16`, PlayMode `5/5`, and the cold-discovery targeted EditMode smoke
  selected and passed `1/1` fully qualified test after one refresh.
- Host Python unittest suite passed: `466` tests with `13` expected platform
  skips.
- Public site Playwright checks passed: `42/42`.
- Release metadata consistency, documentation freshness, and public-release
  safety checks passed for `0.3.47`.

## 0.3.46

Release tag: `v0.3.46`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.46
```

### Changed

- Released `v0.3.46` package metadata, server metadata, package manifests, and Git UPM examples.
- Hardened `unity_sdk_generated_diff_guard` / `sdk-generated-diff-guard` with
  structure-aware defaults: XML comparison is order-insensitive, Gradle
  comparison ignores comments/formatting and normalizes adjacent generated
  block order, and other text uses conservative line normalization. Required
  markers are token-aware and comment-safe, so reformatted calls do not fail
  while markers that survive only in comments cannot pass. Malformed structured
  outputs now fail with typed `invalid_generated_files` evidence, and per-path
  rows report the selected diff mode, semantic-change state, and marker proof.

### Fixed

- Detect the "Enter Safe Mode?" startup dialog blocking the editor even when
  Editor.log contains no "Safe Mode" marker (Unity does not log the marker while
  the prompt is displayed). `build_editor_log_diagnosis` now records
  `log_idle_seconds`, and project-health classification reports
  `startup_modal_dialog_block` with a
  `dismiss_editor_startup_dialog_or_quit_editor_then_retry` recovery when a live
  editor has compile errors, no live bridge heartbeat, and a quiescent
  Editor.log. Previously this degraded to a generic compile-block signal whose
  batch-gate recovery cannot run while the modal holds the project Library.

### Validation

- Host regression passed `461` tests with `13` expected platform skips.
- The guard passed against real Git-tracked XML/Gradle generated files in a
  Unity 6000 consumer and a tracked line-normalized file in a Unity 2022
  consumer. The same projects passed the package EditMode/PlayMode self-test
  lane and the compile/scenario/lifecycle post-change lane respectively.

## 0.3.45

Release tag: `v0.3.45`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.45
```

### Changed

- Released `v0.3.45` package metadata, server metadata, package manifests, and Git UPM examples.
- Made setup fail closed on stale canonical Git UPM pins, helper versions,
  helper integrity manifests, and client launcher flavor mismatches. Setup plans
  now upgrade older pins after approval, refuse automatic downgrades or custom
  source rewrites, and reject apply when the reviewed manifest changed.
- Reworked the public one-prompt install contract around the canonical
  `v0.3.45` source and tagged README. Existing helpers are verified before use,
  native Windows Codex blocks migrate from `bash`/`run.sh` to
  `cmd.exe`/the refresh `.cmd` without replacing unrelated config, and client
  restart plus live-tool proof is required before tests.

### Fixed

- Prevented stale/reused bridge PIDs from being trusted as Unity process
  identity. Automatic recovery no longer treats editor-open permission as
  force-termination permission, revalidates exact project ownership before an
  explicitly authorized termination, and Windows `taskkill` no longer uses
  the descendant-tree `/T` flag.
- Added a safety-epoch, hash-verified helper install manifest and published the
  legacy `server.py` version marker last, so interrupted or mixed-version
  helper rollouts are refreshed instead of executed.

### Validation

- Host Python unittest suite passed: `452` tests with `13` expected skips.
- Public site Playwright checks passed: `39/39`, including the 320 px viewport
  and clipboard safety-contract assertion.
- Release metadata consistency, documentation freshness, and public-release
  safety checks passed for `0.3.45`.

### Added

- Added `unity_sdk_generated_diff_guard` and `sdk-generated-diff-guard`, a
  compact, host-side SDK rollout proof for Git-tracked generated files. It
  compares each requested path to a named Git baseline and fails closed when a
  required marker is absent, a tracked generated file disappears, an expected
  previous native version remains, or an unallowlisted generated-file change is
  present. The guard writes a JSON proof
  under the project's ignored MCP evidence directory by default.

## 0.3.44

Release tag: `v0.3.44`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.44
```

### Fixed

- Restored macOS/Linux GUI-client startup after the Windows launcher work:
  installed POSIX refresh launchers now prefer their sibling virtual
  environment over `PATH`, generated client configs persist an absolute Bash
  path and avoid login profiles, explicit `PYTHON` overrides keep priority, and
  a forwarded `APPDATA` variable alone no longer misclassifies a POSIX host as
  Windows.
- Made `tcp_loopback` responses compact newline-delimited JSON frames and let
  the host return as soon as one complete JSON value is received, instead of
  waiting for socket close. TCP requests can also recover a completed file
  outbox fallback.
- Added decision-grade accounting for Unity operations that completed but whose
  original host delivery is unproven. Final status preserves confirmed Unity
  success, reports `unity_completed_host_delivery_unproven`, and explicitly
  prevents blind retry. MCP and CLI final/latest status surfaces are compact by
  default with an explicit full-payload opt-in.
- Made post-change validation select and report its execution lane before batch
  preflight. A live same-project editor now stays on the interactive MCP lane,
  including direct bridge-state recovery when the status-summary probe fails;
  unknown editor liveness blocks instead of falling through to batch mode.
- Made multi-project compile evidence lane-agnostic: GUI fallback now preserves
  its matrix counters from the bridge payload, and both the aggregate and GUI
  subset selector use the same normalized evidence. Explicit batch-result
  selection emits coverage accounting and fails before worker launch when the
  selected set is malformed or incomplete. Compact batch rows also report
  license-cache provenance and probe age when available.

### Validation

- Release metadata, documentation freshness, public-release safety, and public
  site checks passed for `0.3.44`.
- Host Python unittest suite passed: `430` tests with `13` expected skips.
- Live Unity validation in a representative host project passed the GUI-fallback compile
  matrix (`6/6`) and the selected GUI subset: EditMode `778/778`, PlayMode
  `279/279`.

## 0.3.43

Release tag: `v0.3.43`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.43
```

### Changed

- Scenario decision verdicts now distinguish a project-hook mutation that was
  confirmed as applied from an immediately following refresh-settle timeout.
  Such runs remain inconclusive rather than passing, but expose
  `applied_mutation_settle_timeout`, `mutation_applied_unsettled`, and a compact
  mutation/settle summary so the hook is not misread as failed.
- Refresh responses now qualify `playmode_state_after_settle` with an explicit
  source and trust class. When bridge identity changes during post-request
  settle, compact and full responses report `stale_risk` plus a
  `confirm_via_unity_playmode_state` next action instead of presenting the
  sampled PlayMode value as definitive.
- Hardened native Windows installation and launch paths: self-hosted refresh
  launchers, safe paths with spaces, predictable non-zero error propagation,
  Python 3.10+ gating, UTF-8 process handling, and client configs that point to
  the resolved launcher path.
- Improved cross-platform Unity discovery and readiness recovery, including
  extra Unity Hub installation locations, host-native recovery commands, and
  faster failure when interactive readiness cannot be achieved.
- Made bridge file IPC and request artifacts safer under lifecycle churn with
  atomic writes, torn-read resistance, process identity checks, subprocess
  timeouts, and editor-main-thread-safe runtime paths.
- Added end-to-end host regressions for Windows launchers, PowerShell setup,
  MCP stdio, installed delegate recovery, hostile code pages, and simulated
  file-IPC bridge behavior.
- Added public issue templates, contribution and conduct guidance, and an
  explicit independent-project notice.

### Validation

- Release metadata, public documentation, release-safety, host regression, and
  public-site checks passed before tagging.

## 0.3.42

Release tag: `v0.3.42`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.42
```

### Changed

- Released `v0.3.42` package metadata, server metadata, package manifests, and Git UPM examples.
- Changed `templates/smoke/run_post_change_validation.sh` to run a
  closed-project `batch-build-config-compile-matrix` preflight before
  `ensure-ready --open-editor` when the runner would otherwise open Unity,
  keeping post-C#-edit compile failures out of GUI Safe Mode startup.

### Validation

- Release version consistency, release-doc freshness, and public-release safety
  checks passed for `0.3.42`.
- Host Python unittest suite passed for `0.3.42`: `310` tests with `1`
  expected skip.
- Same-host Unity validation passed against two consumer projects: a Unity
  2022 package self-test lane with EditMode `14/14` and PlayMode `5/5`, and a
  Unity 6000 post-change route with compile preflight `6/6`, acceptance
  scenario `10/10`, and contract scenario passed.

## 0.3.41

Release tag: `v0.3.41`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.41
```

### Changed

- Released `v0.3.41` package metadata, server metadata, package manifests, and Git UPM examples.
- Made `transport_response_missing` and `editor_idle_timeout` compact by
  default while preserving full-payload recovery commands and tool arguments.
- Changed `unity_console_tail` / `request-console-tail` to use path-backed
  `Editor.log` by default, with explicit stale-buffer caveats when callers opt
  into the in-memory Unity Console buffer.
- Added Safe Mode compile-dialog classification for first-open/GUI readiness
  failures, with observe-only recovery guidance through the batch compile gate
  or manual Safe Mode handling.
- Annotated offline or unverified `editor_log_diagnosis` output with freshness
  fields so prior-session compile blockers are not mistaken for current working
  tree truth.
- Documented the manual-manifest/manual-open bridge enablement boundary and the
  "compile-green is not editor-startup-clean" validation caveat.

### Validation

- Release version consistency, release-doc freshness, and public-release safety
  checks passed for `0.3.41`.
- Host Python unittest suite: `309` tests passed with `1` expected skip.
- Public site Playwright checks passed: `39/39`.

## 0.3.40

Release tag: `v0.3.40`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.40
```

### Changed

- Released `v0.3.40` package metadata, server metadata, package manifests, and Git UPM examples.
- Tightened `--output compact` batch helper CLI output so compact mode
  whitelists decision fields, normalized lane/verdict fields, and artifact
  pointers instead of copying the full batch result summary. Full output remains
  unchanged for deep debugging.
- Made `ensure-ready --open-editor` auto-enable the project-scoped bridge
  configuration when it is missing or disabled, without mutating user-level MCP
  client configs.
- Changed host-facing console grep defaults to path-backed `Editor.log` and
  added stale-console-buffer warnings for explicit empty Console error searches.
- Added first-open Unity upgrade/API-Updater modal-block diagnosis with
  `relaunch_noninteractive_accept_apiupdate` recovery guidance, and pass
  `-accept-apiupdate` through host-opened Unity launch and batch validation
  paths.
- Clarified setup-plan review output so client config paths are separate wiring
  review targets, not planned setup mutations.

### Validation

- Added regression coverage that keeps successful compact batch summaries under
  a 500-byte per-project budget and prevents raw log, probe-log, command, and
  workspace side-effect details from re-entering compact output.
- Added regression coverage for first-open project bridge auto-enable,
  `Editor.log` console grep defaults, stale Console false-empty warnings,
  API-Updater modal-block health classification, and project-only setup-plan
  review output.
- Release version consistency, release-doc freshness, and public-release safety
  checks passed for `0.3.40`.
- Host Python unittest suite: `300` tests passed with `1` expected skip.
- Public site Playwright checks passed: `39/39`.

## 0.3.39

Release tag: `v0.3.39`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.39
```

### Changed

- Released `v0.3.39` package metadata, server metadata, package manifests, and Git UPM examples.
- Added `--output compact|full` to batch helper CLI commands, including
  `batch-compile`, `batch-compile-matrix`,
  `batch-build-config-compile-matrix`, `batch-editmode-tests`, and
  `batch-build-player`. The default remains `full`; compact output emits the
  decision summary and artifact pointers without the full command vector or
  nested batch payload.

### Validation

- Release version consistency, release-doc freshness, and public-release safety
  checks passed for `0.3.39`.
- Host Python unittest suite: `291` tests passed with `1` expected skip.
- Public site Playwright checks passed: `39/39`.
- Compact batch helper dry-run output was validated against two local consumer
  projects, and full dry-run output still preserved the legacy command vector.

## 0.3.38

Release tag: `v0.3.38`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.38
```

### Changed

- Released `v0.3.38` package metadata, server metadata, package manifests, and Git UPM examples.
- Added a release-facing public-safety guard that fails when public docs contain
  host-local paths or locally configured denylist tokens before release tagging.
- Added `unity_scene_open`, `request-scene-open`, and scenario `scene_open`
  steps for deterministic Edit Mode scene setup before Play Mode and boot-flow
  validation. Scene opens fail closed during Play Mode, on missing scene paths,
  and on dirty open scenes unless `allowDirtySceneDiscard=true` is explicit.

### Validation

- Release version consistency, release-doc freshness, and public-release safety
  checks passed for `0.3.38`.
- Host Python unittest suite: `288` tests passed with `1` expected skip.
- Unity 2022.3 and Unity 6000 consumer-project local package validation passed
  package EditMode and PlayMode self-test lanes with the new scene-open tests.
- A Unity 6000 consumer-project project-local smoke suite passed readiness,
  acceptance and contract scenarios, compile matrix `6/6`, and a live health
  probe reporting `unity.scene.open` in `24` supported operations.

## 0.3.37

Release tag: `v0.3.37`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.37
```

### Changed

- Released `v0.3.37` package metadata, server metadata, package manifests, and Git UPM examples.
- Scenario `playmode_set` steps now preserve the direct
  `unity.playmode.set` payload outcome in compact summaries, so `enter` calls
  that resolve as `already_playing` are visible without full payload recovery.
- `unity_scenario_run_and_wait` compact decision verdicts now include a
  `playmode_guard_summary`; a passed scenario whose PlayMode entry reused an
  already-playing editor is marked with `trust_class=stale_risk` and a rerun
  recommendation when a fresh PlayMode start is required.

### Validation

- Release version consistency and release-doc freshness checks passed for
  `0.3.37`.
- Host Python unittest suite: `282` tests passed with `1` expected skip.
- A Unity 2022.3 consumer-project local package validation passed fast package
  self-tests: EditMode `12/12` and PlayMode `5/5`, plus a focused
  already-playing scenario guard probe with `trust_class=stale_risk`.
- A Unity 6000 consumer-project local package post-change validation passed
  readiness, compile matrix `6/6`, acceptance scenario `10/10`, contract
  scenario, PlayMode/lifecycle checks, and cleanup/restore.

## 0.3.36

Release tag: `v0.3.36`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.36
```

### Changed

- Released `v0.3.36` package metadata, server metadata, package manifests, and Git UPM examples.
- `transport_response_missing` errors now embed a compact final-status
  projection instead of the full final-status/artifact payload, while preserving
  the `request-final-status` command for full evidence recovery.
- Discovery-enriched stale-session transport failures now replace generic retry
  recovery commands with the actionable `ensure-ready --open-editor` command
  when host/session evidence proves recovery is needed before retrying.
- `ensure-ready` now defaults to a compact readiness envelope with verdict,
  health, bridge identity, package import summary, editor-log identity,
  recovery commands, and Play Mode exit hints. Use `--include-full-payload` for
  the previous nested discovery/package/import/lifecycle payload.
- `unity.status`, bridge heartbeat state, and compact status summaries now
  surface the active editor log path. Status summaries also flag newer
  project-matching foreign Editor.log candidates when practical.
- `unity_console_grep` and `request-console-grep` now support
  `source=editor_log` / `--source editor_log` for path-backed Editor.log grep,
  and docs call out Unity Console clear-on-play and ring-buffer eviction false
  negatives.
- `unity_scenario_run_and_wait` full-payload mode now omits duplicated
  `run_start.steps` by default; pass `includeStepPayloads=true` or
  `--include-step-payloads` to preserve that launch-time step copy.
- `templates/smoke/run_post_change_validation.sh` now emits durable phase lines,
  quiet-tail cleanup/auxiliary heartbeats, and classifies bridge churn as
  `non_blocking_churn` or `actionable_churn`.
- Added public-safe config-applying project-action build templates under
  `templates/project_actions/` for projects whose representative build lane
  must call project-owned config/apply/build methods instead of raw
  `unity_build_player`.

### Validation

- Release version consistency and release-doc freshness checks passed for
  `0.3.36`.
- Source checkout helper install refreshed neutral, Codex, and Claude tool
  installs; all reported package metadata version `0.3.36`.
- Host Python unittest suite: `279` tests passed with `1` expected skip.
- Public site Playwright checks passed: `39/39`.
- Same-host Unity validation passed readiness, status-summary, and health-probe
  checks across two consumer projects, plus a project-local post-change route
  with compile matrix, acceptance scenario, contract scenario, lifecycle checks,
  and project-action catalog consistency.

## 0.3.35

Release tag: `v0.3.35`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.35
```

### Changed

- Released `v0.3.35` package metadata, server metadata, package manifests, Git
  UPM examples, public site version references, and package documentation.
- `unity_status_summary` now defaults to a compact polling payload for MCP
  callers and omits nested discovery, transport, state-group, timing, and
  artifact details unless `includeFullPayload=true` is provided. The compact
  payload keeps the decision fields needed for readiness, recovery, compiler
  state, lifecycle stabilization, host health, reconciliation, and process
  visibility.
- Added explicit `payload_mode=compact_status_summary` /
  `payload_mode=full_status_summary` markers so agents can tell whether nested
  diagnostics were intentionally omitted.
- Added `includeFullPayload` to the `unity_status_summary` tool schema and
  preserved the full previous nested summary shape for deep lifecycle and
  transport debugging.
- Kept the CLI `request-status-summary` helper on its existing full diagnostic
  default so shell smokes and local wrapper scripts continue to parse nested
  prerequisite fields without migration churn.
- Updated the token-efficiency retro registry to mark status-summary slimming
  complete and leave only batch/multi-project compact ceilings, token ledger,
  and fast-path profiles as remaining response-envelope backlog.

### Validation

- Release version consistency check passed for `0.3.35`.
- Source checkout helper install refreshed neutral, Codex, and Claude tool
  installs; all reported package metadata version `0.3.35`.
- Host Python unittest suite: `267` tests passed with `1` expected skip.
- Public site Playwright checks passed: `39/39`.

## 0.3.34

Release tag: `v0.3.34`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.34
```

### Changed

- Released `v0.3.34` package metadata, server metadata, package manifests, and Git UPM examples.
- MCP tool responses for `unity_project_refresh`,
  `unity_compile_player_scripts`, `unity_compile_matrix`,
  `unity_compile_build_config_matrix`, `unity_tests_run_editmode`, and
  `unity_tests_run_playmode` now default to a compact operation summary that
  preserves authoritative post-settle verdict fields while omitting full
  `_xuunity_lifecycle` snapshots. Pass `includeFullPayload=true` to recover the
  previous full bridge payload for lifecycle debugging or raw artifact
  inspection.
- Compact operation summaries keep the authoritative post-settle verdict fields
  that agents need for closeout: status, error counts, first diagnostics,
  settle phase, completion basis, timing/artifact references, and full-payload
  recovery arguments.
- The compact/full bridge response conversion is centralized in
  `templates/server_bridge_payloads.py`, reducing duplicated response shaping
  across refresh, compile, build-config compile, and direct EditMode/PlayMode
  test tools.
- Public docs and retro registries were updated to record that normal MCP tool
  calls no longer dump lifecycle snapshots by default.

### Validation

- Host Python unittest suite: `267` tests passed with `1` expected skip.
- Release version consistency check passed for `0.3.34`.
- Public site Playwright checks passed: `39/39`.
- Source checkout helper install refreshed neutral, Codex, and Claude tool
  installs; all reported package metadata version `0.3.34`.
- Live MCP compact response validation passed on two local consumer projects,
  including post-settle compile truth without default lifecycle dumps.
- Unity 2022.3 consumer package self-test fast lane passed: EditMode `12/12`
  and PlayMode `5/5`.

## 0.3.33

Release tag: `v0.3.33`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.33
```

### Changed

- Released `v0.3.33` package metadata, server metadata, package manifests, and Git UPM examples.
- Reduced monolithic ownership on the Unity package side while preserving public
  MCP operation names, JSON payload shapes, scenario timing semantics, and
  persisted bridge state contracts. The existing scenario runner, project-action
  normalizer, bridge runtime state, and model entrypoints remain compatibility
  facades over smaller DTO, runtime, compiler, scheduler, catalog, and handler
  units.
- Reduced monolithic ownership on the Python server side across batch
  orchestration, bridge runtime, CLI command routing, editor-host lifecycle,
  setup wizard, summaries, and tool specs while keeping public command and MCP
  tool contracts stable.
- Tightened `unity_scenario_run_and_wait` compact/full payload semantics:
  public smoke helpers that need step-level evidence now request
  `includeFullPayload`, while compact summaries remain the default contract for
  agent-facing verdicts.
- Added regression coverage for the compact payload contract, scenario decision
  verdict parity, server parity baselines, and Windows/WSL process visibility
  routing.

### Fixed

- Fixed native Windows CI routing for `HostPlatformAdapter(platform_kind="linux")`
  so WSL-simulated PID checks do not accidentally use the host Windows
  `OpenProcess` path and report unrelated live PIDs as Unity processes.
- Hardened smoke validation docs and reusable smoke scripts so compact scenario
  results are not misread as missing per-step evidence.

### Validation

- Host Python unittest suite: `264` tests passed with `1` expected skip.
- Project devmode MCP post-change smoke passed, including readiness,
  compile matrix, acceptance, contract, playmode settled-state regression,
  lifecycle retry, and project-action catalog consistency.
- Project devmode package self-tests passed: EditMode `12/12` and PlayMode
  `5/5`.

## 0.3.32

Release tag: `v0.3.32`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.32
```

### Changed

- Released `v0.3.32` package metadata, server metadata, package manifests, and Git UPM examples.
- `unity_scenario_run_and_wait` now returns a compact decision verdict by
  default: verdict, trust class, failure class, recommended next action,
  terminal scenario status, short step summaries, UI smoke fields, and path
  coverage. Full raw scenario payloads remain available with `verbose` or
  `includeFullPayload`.
- Scenario lifecycle recovery now attributes editor cold starts and relaunches
  with `editor_relaunched`, `previous_editor_pid`, `current_editor_pid`,
  `bridge_generation_before`, `bridge_generation_after`, and
  `cold_start_reason` so latency is explainable without weakening the verdict.
- Scenario compile steps now prefer post-settle compile truth from
  `idle_wait_after`, keeping request-time transport success separate from
  final Unity compiler state.
- Infrastructure timeouts are classified as `infrastructure_timeout`, while UI
  smoke summaries continue to distinguish product assertions, preconditions,
  blocking popups, cleanup, and unproven Unity completion.
- Release version consistency now covers both MCP protocol metadata sources so
  `initialize.serverInfo.version` stays aligned with package metadata.

## 0.3.31

Release tag: `v0.3.31`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.31
```

### Changed

- Released `v0.3.31` package metadata, server metadata, package manifests, and Git UPM examples.

### Fixed

- Cleared Unity's editor progress bar after MCP-triggered compile, refresh, and build so the "Importing assets"/"Compiling" dialog no longer stays stuck on Unity 2022.3. Added `EditorUtility.ClearProgressBar()` to the compile-utility `finally` (covers every `PlayerBuildInterface.CompilePlayerScripts` caller, including matrix and scenario steps) and to the request-pump completion path (covers `AssetDatabase.Refresh` / `BuildPipeline.BuildPlayer`). Unity 6 already auto-cleared the bar; this restores parity on 2022.3.

## 0.3.30

Release tag: `v0.3.30`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.30
```

### Changed

- Released `v0.3.30` package metadata, server metadata, package manifests, and Git UPM examples.
- Native Windows Codex config generation now uses `cmd.exe` and
  `run_installed_or_refresh_xuunity_mcp.cmd`; an existing Windows `bash` block
  is reported as `windows_codex_launcher_mismatch` instead of duplicated.
- Windows setup docs now prefer `.cmd`, quote project paths, and call out
  PowerShell ExecutionPolicy risk for `.ps1`.
- `validate-setup` now reports offline readiness scope and package import-state
  evidence instead of presenting manifest/config validation as live Unity
  readiness.

### Fixed

- Added raw/resolved project-root diagnostics and Windows launcher hints for
  `project_not_found`, making path-with-spaces truncation diagnosable from one
  error payload.
- Added package import-state evidence to `ensure-ready` success and error
  payloads. A declared-but-unresolved package with a live bridgeless editor now
  recommends `reopen_project_for_clean_resolve` instead of generic editor
  recovery.
- Added an already-closed editor closeout fast path that clears stale host
  session/bridge/test state without quit or terminate attempts when process
  visibility proves no same-project editor is live.

### Validation

- Host Python suite: `243` tests passed on macOS, with one expected native
  Windows `.cmd` smoke skipped on this host.

## 0.3.29

Release tag: `v0.3.29`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.29
```

### Added

- Added `project_defined_hook_poll_until`, a first-class scenario operation for
  project-defined hook smokes that starts one hook action, polls another until a
  payload predicate reaches `passed`, `failed`, or timeout, and keeps the latest
  terminal payload in scenario results.
- Added scenario summary promotion for poll-until hook name, terminal status,
  failure class, requested scalar payload fields, screenshot path, console-tail
  evidence count, and cleanup result.

### Changed

- Released `v0.3.29` package metadata, server metadata, package manifests, and Git UPM examples.
- Scenario JSON now accepts `operation` as an alias for `kind` and accepts
  object-shaped `startPayload` / `pollPayload` inputs, which are normalized for
  both Python MCP tool callers and direct Unity bridge callers.

### Validation

- Validated package EditMode self-tests on a temporary Unity `2022.3.67f2`
  project with the local `com.xuunity.light-mcp` package: `12/12` passed.
- Validated an end-to-end temporary project hook scenario:
  `request-scenario-validate` returned `valid`, `request-scenario-run-and-wait`
  returned `passed` with `poll_count=3`, and compact summary promoted
  `selected_tab`, `user_path`, `before_value`, `after_value`, and
  `cleanup_result=passed`.
- Re-ran the host Python suite after live Unity validation: `237` tests passed
  with one expected native Windows `.cmd` smoke skipped on macOS.

## 0.3.28

Release tag: `v0.3.28`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.28
```

### Changed

- Released `v0.3.28` package metadata, server metadata, package manifests, and Git UPM examples.

### Changed

- Removed the legacy bash wrapper body (`xuunity_light_unity_mcp_legacy.sh`)
  and the `XUUNITY_LIGHT_UNITY_MCP_LEGACY_WRAPPER` escape hatch after the
  Python launcher core was proven by green Windows, macOS, and Linux CI legs
  on `v0.3.27`. The golden dual-run parity suite retired with its subject;
  cross-flavor (.sh/.cmd/.ps1) parity, the bash-spawn canary, and the full
  contract suite remain as regression guards.

## 0.3.27

Release tag: `v0.3.27`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.27
```

### Changed

- Released `v0.3.27` package metadata, server metadata, package manifests, and Git UPM examples.


### Added

- Added `xuunity_light_unity_mcp.cmd` and `xuunity_light_unity_mcp.ps1` wrapper siblings using the proven `run.cmd`/`run.ps1` Python discovery chain and executing `templates/server_launcher.py`, so Windows operators get the full wrapper surface without bash.
- Promoted shared subprocess helpers (Git Bash resolution, process-tree kill, run-to-files) into `scripts/testing/process_support.py`, consumed by both the orchestrator and the test suite.
- Added an optional `XUUNITY_LIGHT_UNITY_MCP_WORKER_TIMEOUT_SECONDS` watchdog that kills stuck worker process trees with exit code 124.
- Added cross-flavor launcher parity tests (`test_launcher_flavor_parity`) and thread-pool parallelism tests (`test_multi_project_parallelism`).

### Changed

- Ported the operator wrapper body from bash to `templates/server_launcher.py`, which owns source/repo/install-dir resolution, helper sync, compact summary emission, devmode/prodmode, and server dispatch. Client-context and install-dir resolution delegate to `server_setup_wizard` to remove duplicate bash/python logic.
- Shrank `xuunity_light_unity_mcp.sh` to a thin 28-line launcher with legacy flag checking and Python discovery (`PYTHON` env, `py -3`, `python3`, `python`, `py`). Preserved the previous bash body as `xuunity_light_unity_mcp_legacy.sh` (callable via `XUUNITY_LIGHT_UNITY_MCP_LEGACY_WRAPPER=1`).
- Ported both multi-project runners into `scripts/testing/run_multi_project.py` (subcommands `batch-compile-matrix` and `gui-test-subset`) using `ThreadPoolExecutor` workers, removing `xargs -P` and enabling identical parallelism overlap across macOS, Linux, and Windows.
- Expanded offline CI checks to run on `master` pushes and pull requests (previously tags only), smoke-executing `templates/run.cmd` and `templates/run.ps1` on the Windows leg.

### Fixed

- Fixed parity test path normalization for Windows path representations, resolving WSL/POSIX temp differences, 8.3 short names (`RUNNER~1`), and JSON-escaped backslashes.

## 0.3.26

Release tag: `v0.3.26`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.26
```

### Changed

- Released `v0.3.26` package metadata, server metadata, package manifests, and Git UPM examples.

## 0.3.25

Release tag: `v0.3.25`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.25
```

### Changed

- Added `test-results-table` for reusable markdown, JSON, and TSV summaries
  from persisted Unity test-result JSON files.
- Improved multi-project GUI test subset reporting with per-project request
  ids, result paths, count summaries, lifecycle churn flags, failure grouping,
  package-source closeout, and workspace side-effect accounting.
- Documented completed test-result JSON as the immutable source of truth for
  portfolio closeout and aggregate operator verdicts.
- Released `v0.3.25` package metadata, server metadata, package manifests, and Git UPM examples.

## 0.3.24

Release tag: `v0.3.24`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.24
```

### Changed

- Fixed Windows Git Bash wrapper delegation so setup and server commands use
  the resolved Python interpreter, including `python`, `python3`, and `py -3`
  launcher paths.
- Hardened setup plan/apply JSON loading for UTF-8, UTF-8 BOM, and UTF-16 plan
  files produced by common PowerShell capture flows.
- Improved Windows and WSL editor discovery, PID liveness checks, and path
  conversion for Windows-installed Unity editors used from WSL helpers.
- Added cross-platform compatibility regression tests for Windows, WSL, macOS,
  Linux, and shell wrapper Python launcher handling.
- Released `v0.3.24` package metadata, server metadata, package manifests, and Git UPM examples.

## 0.3.23

Release tag: `v0.3.23`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.23
```

### Changed

- Added `unity.console.grep`, `unity_console_grep`, `request-console-grep`,
  and a reusable `console_grep` scenario template for compact Unity console
  inspection without raw log dumping.
- Added `request-loading-timing` and `unity_loading_timing` on top of console
  grep so agents can collect compact scene/loading timing evidence.
- Added `project-hook-scaffold` and profile mutation summary helpers for
  reusable project action and scenario authoring flows.
- Added public-safe completed retro archive entries and refreshed the public
  retro registry split between active backlog and completed history.
- Released `v0.3.23` package metadata, server metadata, package manifests, and Git UPM examples.

## 0.3.22

Release tag: `v0.3.22`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.22
```

### Changed

- Added centralized neutral helper installation with Codex/Claude delegate
  launchers, isolated `.venv` discovery, and Antigravity IDE setup guidance.
- Hardened full-reset uninstall planning so client-specific cleanup preserves
  the shared neutral helper unless explicitly requested.
- Updated wrapper auto-resolution, setup wizard tests, and release-facing
  validation coverage for neutral helper workflows.
- Released `v0.3.22` package metadata, server metadata, package manifests, and Git UPM examples.

## 0.3.21

Release tag: `v0.3.21`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.21
```

### Changed

- Fixed license capability classification so recovered Unity licensing startup
  warnings, such as transient access-token or IPC-channel messages followed by
  successful entitlement resolution and a clean batchmode exit, no longer force
  GUI fallback.
- Added explicit portfolio batch fallback-mode forwarding and compact operator
  verdicts so multi-project compile summaries distinguish `passed_via_batch`
  from `passed_via_gui_fallback`.
- Released `v0.3.21` package metadata, server metadata, package manifests, and Git UPM examples.
- Tightened the MCP release gate so `sync_release_version.py` and
  `check_release_version_consistency.py` now treat the GitHub Pages site and
  listing metadata as release-bound surfaces that must be updated before
  tagging.

## 0.3.20

Release tag: `v0.3.20`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.20
```

### Added

- Added `uninstall-plan` and `uninstall-apply` host helper commands plus
  `xuunity_uninstall_plan` and `xuunity_uninstall_apply` MCP tools for safe
  project cleanup and current-user reset flows.
- Added uninstall guidance across install, agent, client, template, and
  reference docs, including project-only cleanup and full reset modes.
- Added a GitHub Pages-ready public site surface for `XUUnity MCP`, including
  install, comparison, use-case, alternatives, and client-guide landing pages.
- Added SEO/discovery operational docs, including listing metadata, publishing
  checklist, SERP tracking guidance, and a live execution backlog.

### Changed

- Renamed the public repository slug from
  `FoxsterDev/xuunity-light-unity-mcp` to `FoxsterDev/xuunity-mcp`.
- Updated the canonical Git UPM install path to the new repository URL while
  keeping the package directory at `packages/com.xuunity.light-mcp`.
- Updated release-facing docs, package metadata, MCP metadata, GitHub Pages
  canonicals, and helper/client examples to use the new repo/site path.
- Documented uninstall as a preflight-first flow that removes only the selected
  `xuunity_light_unity` client config block, selected helper install, and
  explicit project-level MCP setup after approval.
- Released `v0.3.20` package metadata, server metadata, package manifests, and
  Git UPM examples.

## 0.3.19

Release tag: `v0.3.19`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.19
```

### Added

- Added compact lifecycle churn output to the post-change validation runner,
  including bridge generation/session transition, request abandoned and
  reclassification counts, final health, final Play Mode state, compiler
  errors, stale request count, and warning codes.
- Added package self-test discovery output to the package self-test smoke
  runner, including testables visibility, Test Framework version, package
  source/hash, test asmdef count, test counts, and discovered MCP categories.

### Fixed

- Fixed package EditMode self-test compilation on Unity versions where
  `Object.DestroyImmediate` is ambiguous between `UnityEngine.Object` and
  `object`.
- Fixed package self-test smoke accounting so an explicit package self-test
  request fails on `no_tests` or `total=0` instead of reporting a top-level MCP
  success as a test pass.
- Fixed package self-test discovery blind spots so a requested self-test lane
  fails before execution when the expected package test asmdefs, categories, or
  lane test counts are not visible.

### Changed

- Released `v0.3.19` package metadata, server metadata, package manifests, and
  Git UPM examples.

## 0.3.18

Release tag: `v0.3.18`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.18
```

### Added

- Added catalog-backed `project_action` scenario steps as a Unity-native
  scenario contract. Unity now resolves `project_actions.yaml`, enforces
  explicit approval for mutating actions, and executes the declared
  `project_defined_hook` without requiring host-side scenario rewriting.
- Added host-side `project_action` scenario preflight so MCP tools and wrapper
  commands can fail early with the same mutation and catalog diagnostics before
  dispatching to Unity.
- Added host-side project action tools and commands for listing and invoking
  catalog-backed project actions.
- Added artifact registry/report helpers for project validation pipelines that
  need stable report artifacts without importing them into Unity `Assets`.
- Added regression coverage for typed project action scenario expansion,
  mutation approval guards, `payloadJson` support, artifact registry helpers,
  and Unity-side raw `project_action` normalization.

### Changed

- Updated scenario schemas and docs so `project_action` is documented as a
  Unity-side contract with host preflight, rather than a host-only authoring
  convenience.
- Released `v0.3.18` package metadata, server metadata, package manifests, and
  Git UPM examples.

## 0.3.17

Release tag: `v0.3.17`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.17
```

### Added

- Added `sync_release_version.py` to synchronize package metadata, server
  metadata, package manifest templates, and current release-facing docs from the
  package version source of truth.
- Added `check_release_version_consistency.py` and host-suite coverage so stale
  current-version references fail before release tagging.

### Changed

- Released `v0.3.17` package metadata, server metadata, package manifests, and Git UPM examples.

## 0.3.16

Release tag: `v0.3.16`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.16
```

### Added

- Added Unity bridge/status compiler diagnostics:
  `script_compilation_failed`, `compiler_error_count`,
  `recent_compiler_diagnostics`, and `compiler_diagnostics_source`.
- Added host-side compile-red fail-fast for EditMode tests, PlayMode tests,
  Play Mode transitions, and scenario runs before long editor-idle waits.
- Added operator-visible pre-dispatch progress phases: `activation`,
  `wait_for_idle_before`, `dispatching`, `waiting_for_response`, and
  `wait_for_idle_after`.
- Added scenario DSL dependency and cleanup support through `dependsOn`,
  `runIfStepPassed`, and `cleanupSteps`.
- Added compact scenario wait heartbeat output that reports active step, first
  failed step, wait deadline, remaining seconds, and editor health context.
- Added a visual Codex Desktop custom MCP setup guide with sanitized screenshots
  and guidance for natural Unity requests through the `xuunity_light_unity`
  server.

### Changed

- Scenario `stopOnFirstFailure` now jumps to cleanup steps when configured, so
  project state can be restored even after the scenario body fails.
- Released `v0.3.16` package metadata, server metadata, package manifests, and
  Git UPM examples.

## 0.3.15

Release tag: `v0.3.15`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.15
```

### Changed

- Added license-aware batch lane selection: `license-capabilities`,
  `unity_license_capabilities`, `--batch-fallback-mode auto|off|require-batch`,
  GUI fallback summaries, and Unity-side `unity.build_player` for player-build
  fallback when real batchmode is blocked.
- Added `XUUNITY_LIGHT_UNITY_MCP_INSTALL_TARGET=codex|claude|auto` for wrapper
  helper resolution so Codex contexts prefer `.codex-tools` without breaking
  Claude-side `.claude-tools` installs.
- Documented optional Codex/Codex-style MCP client wiring for trusted local
  Unity projects.
- Released `v0.3.15` package metadata, server metadata, package manifests, and
  Git UPM examples.

## 0.3.14

Release tag: `v0.3.14`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.14
```

### Changed

- Released `v0.3.14` package metadata with Unity `2021.3` as the default
  minimum and removed the hard `com.unity.test-framework` dependency.
- Added optional Test Framework capability wiring through asmdef Version
  Defines and `XUUNITY_LIGHT_MCP_TESTS_CAPABILITY`.
- Added setup wizard commands and MCP tools for per-project setup planning,
  approved setup application, setup validation, and approved Test Framework
  installation.
- Added capability statuses for optional test support, including missing and
  too-old dependency states that do not make core MCP health fail.
- Added closed-editor batch lifecycle hardening: explicit editor-close
  verification, process visibility diagnostics, `request-editor-quit
  --wait-for-exit`, and `restore-editor-state --require-closed`.
- Hardened public source-root/package-mode selection so the wrapper resolves the
  operation package source before generic `AIRoot/templates` paths.
- Fixed installed-helper setup planning so the default Git UPM dependency uses
  the package metadata version instead of falling back to `v0.0.0`.
- Added a README install simulation audit covering single-project, hub,
  mixed-version, nested-repo, and optional Test Framework setup paths.
- Added README guidance for collecting a sanitized chat retro before opening a
  GitHub issue about MCP setup or automation failures.
- Added an install-specific retro prompt for collecting structured MCP setup
  evidence before opening a GitHub issue.
- Changed `prodmode` to pin the published package release tag, such as
  `#v0.3.14`, instead of a raw source commit SHA.

## 0.3.13

Release tag: `v0.3.13`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.13
```

### Changed

- Restored Git UPM as the default production package source for project setup.
  `init_xuunity_light_unity_mcp.sh --enable-project` now enables the bridge
  without rewriting `Packages/manifest.json`.
- Kept local `file:` package wiring behind explicit wrapper mode switches only:
  `devmode` for local MCP package iteration and `prodmode` for returning to the
  published Git-backed source.
- Updated project-package alignment checks so a Git-pinned dependency is treated
  as the default healthy production state instead of warning about local-source
  expectations.
- Added a reusable clean-project Android APK smoke runner that creates a Unity
  project, installs the package from Git UPM, proves MCP readiness, restores
  the editor session, and runs a regular Unity batch APK build.
- Added Android Build Support preflight reporting for the clean-project smoke
  runner, including a structured fail-fast summary and an explicit
  `--allow-no-android` MCP-only readiness mode.
- Updated installer docs, client docs, AI integration docs, smoke contracts,
  and package examples to document the Git-default / devmode-only package
  source model consistently.

## 0.3.12

Release tag: `v0.3.12`

Current Git UPM install URL:

```text
https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.12
```

### Changed

- Moved the Unity package from `templates/unity-package` to the registry-native
  `packages/com.xuunity.light-mcp` path.
- Updated package metadata so Unity Package Manager and future package registries
  can identify the canonical package directory as `packages/com.xuunity.light-mcp`.
- Updated Git UPM install examples, local `file:` package examples, package
  discovery, installer wiring, wrapper `devmode` / `prodmode`, workflow
  templates, package manifests, and tests to use the new package path.
- Added the README preview banner asset and refreshed top-level install
  messaging around the new package path.

### Migration Notes

- New installs should use:
  `https://github.com/FoxsterDev/xuunity-mcp.git?path=/packages/com.xuunity.light-mcp#v0.3.12`
- Local MCP development should use:
  `file:/absolute/path/to/xuunity-mcp/packages/com.xuunity.light-mcp`
- Projects pinned to `v0.3.11` can continue using
  `templates/unity-package`; that old path is now migration-only.
- To migrate a Unity project, replace
  `?path=/templates/unity-package#v0.3.11` with
  `?path=/packages/com.xuunity.light-mcp#v0.3.12`, remove the
  `com.xuunity.light-mcp` entry from `Packages/packages-lock.json`, and let
  Unity re-resolve packages.

### Notes

- OpenUPM publication is still pending; Git UPM is the supported install route
  for this release.
- The package remains editor-only and disabled by default, with no player-build
  footprint by default.
- Post-tag documentation refinements may exist on `master`; the package release
  tag for Unity consumers remains `v0.3.12`.

## 0.3.11

- Added wrapper help and agent workflow guidance for MCP `devmode` and `prodmode` package-source switching.
- Added client-specific MCP payload examples, structured evidence schema, and machine-readable workflow templates for agent validation workflows.

- Replaced placeholder client docs with production-ready MCP configs for Claude Code, Claude Desktop, Cursor, Windsurf, Codex-style agents, and generic stdio MCP clients.
- Added reusable client config templates under `templates/clients/`.
- Added native Windows client config templates and `run.cmd`/`run.ps1` launchers.
- Replaced the zsh-only Unix launcher with a bash-compatible launcher for Linux/macOS.
- Expanded `docs/reference/FEATURES.md` with competitive differentiators and the full MCP/host helper surface.
- Clarified feature maturity levels, implementation evidence, and compatibility validation status in `docs/reference/FEATURES.md`.
- Clarified `docs/reference/COMPARISON.md` source confidence, maturity terminology, and validation caveats.
- Added `AndreySkyFoxSidorov/UnifiedUnityMCP` to `docs/reference/COMPARISON.md` as a broad but young Unity automation reference.
- Added `docs/agents/AGENT_WORKFLOWS.md` to close Priority 15 with production-grade example agent workflows for Unity validation, triage, scenario replay, SDK checks, batch lanes, recovery, and release closeout.
- Updated installer wording and Claude Code user-scope config generation for the production stdio path.

## 0.3.10

- Extracted XUUnity Light Unity MCP into a standalone public repository.
- Added landing README, `llms.txt`, discovery metadata, install guide, feature table, security model, glossary, and client setup docs.
- Updated package metadata to point at `FoxsterDev/xuunity-mcp`.
- Preserved detailed legacy implementation notes in `docs/reference/STATUS.md`.

## 0.3.9

- Added Claude MCP wiring and robust batch matrix parsing in the source package.
- Preserved the working host-side server, Unity editor package, smoke runners, and package self-tests from the previous public-core layout.
