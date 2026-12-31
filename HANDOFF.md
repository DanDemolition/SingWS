# SingWS handoff

**2026-12-30 (1.0.6.0, RELEASED).** New (unshipped) Slint window: seek, key, tempo, singer volume, previous/stop music, singer history add/edit/delete/add to tonight. Intel kit adds testing_switches.sh. Not yet run on the Intel Mac.

**2026-12-29 (1.0.5.9, RELEASED).** Includes 1.0.5.7 and 1.0.5.8. Adds queue commands for the new (unshipped) Slint window: skip song, top of rotation, lock, clear, undo, move to position. Stages: docs/design/rust-window-stages.md. Not yet run on the Intel Mac.

**2026-12-28 (1.0.5.8, built, NOT released).** The Rust library scan is ON (`scan_engine` "rust"; a saved "shadow" moves once; the app's own scan runs if the helper fails). Quick library update no longer walks the whole song list per changed folder (69 s to 4.4 s on a 133k synthetic library, both scans, identical results). Tried on this Mac with 1.0.5.7: auto-play next into a KaraFun song, and a phone request for a missing song through a local stand-in server. Not yet run on the Intel library: watch the song count after the first rescan; the helper peaked around 2.5 GB.

**2026-12-28 (1.0.5.7, built, NOT released).** `[STARTUP-PHASE]` timing lines (the Intel launch freeze, 2.4-5.3 s on 2026-12-27, has no stall dumps to explain it); the Intel check reads the pre-midnight log; `compare_scan.sh` in the kit (the scan shadow skips libraries over 20,000 tracks).

**2026-12-27 (1.0.5.6).** 1.0.5.5 plus: a chat GIF opens through `/usr/bin/open` so the window does not wait (6.8 s freeze at the 2026-12-24 Intel show, which was otherwise clean). The Rust library scan is still `shadow`: no scan has been compared on the Intel Mac.

**2026-12-24 (1.0.5.5).** KaraFun version plays when a requested file is missing (`karafun_fallback_for_missing`, not yet tried live). The Python EQ and master-chain audio maths left the app: `singws_eq.py` and `singws_master_audio.py` now hold settings only; the maths lives in `reference_dsp/` for tests and tools. If the Rust music engine fails to start, the libmpv fallback now takes its EQ (`RustGraphicEq`) and master chain from the Rust DSP library. Rust now has the last word on auto-advance too (agreed in rehearsal on this Mac, not yet on a show).

**2026-12-24 (later, NOT released).** A phone request for an online-songbook song with no local file now plays KaraFun's version when KaraFun's catalog has the exact artist and title (`_karafun_fallback_entry`, setting `karafun_fallback_for_missing`, default on, needs `karafun_provider_enabled`; `test_karafun_fallback.py`). Otherwise it goes to the waiting list as before. Same day, rehearsed on this Mac: queue reorder, duet with auto-play, host deletion, phone requests. Not yet tried live with a missing file.

**2026-12-24 (after 1.0.5.4, on main, NOT released).** More moved to Rust and a lot of Python removed. Rust now decides: song-end timing and every song-end rule except auto-advance, who sings next and the artist/title shown (`start_rust_owns_rules`). The library scan is wired to Rust but off (`scan_engine` stays "shadow"). REMOVED: the six compare-only shadows (logpack, update, platform, settings migration, relay message, network slice; their Rust crates and build scripts stay, the helpers are no longer bundled); about 1,000 lines nothing called; the Phrase Start / waveform editor (unreachable since 2026-06-23; `phrase_markers.py` stays only for `tools/dbw_parity.py`, `_resolve_phrase_start` still returns 0); the old Play confirmation, the unreached "Next up" overlay entry points (the drawing code stays), the BGM volume retry and the manual "Add KaraFun" dialog. Installed build of a25db76 (still numbered 1.0.5.4). Rehearsal on this Mac 2026-12-24: two CDG songs played to the end, song-end and start decisions all agreed, queue-state and wire shadows no mismatches, library scan identical (189 tracks). FOUND, not from today's changes (1.0.5.4 has the same wiring): "Auto-play the next song when one ends" did not advance after a normal end; `_handle_media_end_safe` only advanced after the verified-silent-tail skip. FIXED in code (`_auto_advance_after_end`, `test_auto_advance.py`): a normal end advances too, not after an error, and not when nobody is waiting (the background music resumes). Tried in the rebuilt app on this Mac: the next singer started by itself (`source=automatic:media_end`), and with nobody waiting the background music came back. To check: singer requests from a phone, a host deletion, launch stall timing on the Intel Mac.

**2026-12-20 (1.0.5.4, RELEASED).** 1.0.5.3 plus: soundboard clips decode 2 s after launch instead of while the window is built (about 130 ms off the ~1.1 s launch stall; the rest is Qt Quick layers 0.4-0.5 s and the Rust audio engine 0.2 s, neither safely deferrable). Full suite: 2750 passed, 78 skipped. No server changes since v1.0.4.9, so no server deploy.

**2026-12-20 (1.0.5.3, RELEASED).** 1.0.5.2 still froze 1-2.5 s at launch: `singws_eq` imported scipy at module top and the EQ is built on the main thread. `sosfilt` is now loaded on first use (`test_startup_imports.py`). Full suite before release: 2747 passed, 78 skipped. The drive wait is still unproven on a real sleeping drive.

**2026-12-19 (1.0.5.2, RELEASED).** (1) Startup no longer freezes ~3 s (scipy import moved off the main thread, commit 57b5652). (2) A sleeping or hung external drive can no longer freeze the screen at song start: if no worker has read the song's files lately, the start waits on a worker (150 ms grace, then the queue is restored and Play held, resume as `drive_resume`, 30 s limit then "Drive not responding" and the song stays queued); setting `drive_ready_gate` (default on). Drive keepalive 25 s -> 8 s; `_path_exists_cached`. (3) One-time migration `rust_testing_defaults_migrated`: a saved `analysis_engine` "libmpv" -> "rust" and a keepalive over 8 s -> 8. (4) New log-only host-edit shadow (`[QUEUE-STATE-SHADOW] MISMATCH cmd=`) for move/remove/skip. (5) Intel kit refreshed (`tools/intel_kit`, zip `~/Downloads/SingWS-intel-kit-1.0.5.2.zip`): checks the new flags, engine, keepalive, host-edit/start mismatches, sleeping drives. Tests: 2745 passed, 78 skipped. The full suite used to segfault at random (Python's cyclic GC freeing a test module whose Qt slot was still queued); `conftest.py` now disables the collector for the test session. The first arm64 DMG attempt failed once with "hdiutil: Resource temporarily unavailable" and worked on retry. Not run on a live show yet; the Slint screens (singer picker, waitlist edit, ticker editor, library key/search thread, TV window) have never been used against the live app.
**2026-12-17 (after 1.0.5.1, rebuilt under the same number, public download not replaced).** Fixes: Replace Track never finishing on a .cdg song, full GC skipped while swapping, cut-off text across windows. Open: intermittent segfault in the full test run (posted Qt event calling a Python slot), 2 of 4 runs; branch `karafun-split` unmerged.

**2026-12-17 (1.0.5.1, RELEASED).** Rust takeovers, preferred version first in Replace Track, song-end cut-off fix. Full suite: 2822 passed, 74 skipped. Branch `karafun-split` (not in this release) removes the unused Python KaraFun code.

**2026-12-16.** Rust takeovers, on by default: `plan_drive`, `queue_drive`, `store_drive`, `wire_drive` (each `false` = back to Python). Replace Track lists the preferred version first. Old KaraFun player NOT removed (the Rust host subclasses it). Fixed: a song no longer ends when mpv reaches end of file while the Rust audio still has sound ("The Chair", 2026-12-14 show log).

**2026-12-13 (1.0.5.0, RELEASED 2026-12-13).** Same code as 1.0.4.11, renumbered at the operator's request.

**2026-12-13 (1.0.4.11, RELEASED 2026-12-13).** Per-song preferred version: right-click a library search result -> "Choose Preferred Version…" (saved in ~/SingWS/song_version_preferences.json). Order: singer's own priority, then this choice, then the host disc priority. The rule is Rust (`singws-discbrand::version_pref`, via the DSP library's `singws_version_pref_json`); Python is only the fallback. Full suite: 2812 passed, 74 skipped.

**2026-12-13 (1.0.4.10, RELEASED 2026-12-13).** Adds `[MEMORY-BURST]`: every 2 s reads `sys.getallocatedblocks()` and on a +2 M jump logs each thread's Python stack (at most 12 per run). For James's 2.9 M -> 12.5 M bursts and 24-32 s full-GC freezes; read it in his next log. Full suite before release: 2808 passed, 74 skipped.

**2026-12-12 (1.0.4.9, RELEASED 2026-12-12).** The 2026-12-10 Intel show froze picture and sound for 2-17 s every 10 minutes: the native-memory sampler the 1.0.4.8 kit auto-started (vmmap/heap suspend the app). The sampler is DELETED and SingWS now pkills any leftover copy at launch and every 60 s. Never attach a process inspector to a live show. Log packages now carry recent crash reports and the freeze stacks. Still open: James's `_path` TypeError at song end and his 24-32 s freezes (4.3 GB, swapping, full GC on the GUI thread; source of ~10M temporary objects unknown); one unexplained 7 s freeze on the Intel show at 01:16.

**2026-12-09 (1.0.4.8, RELEASED 2026-12-09).** Rust ports and defaults, plus show instrumentation. Queue-state model now covers replacement tracks (incl. CDG pairs), library-match failures and the rotation lock cleared by playback; song-end has `resume_plan`, `can_overlap`, `auto_advance` rules (asked live, Python keeps the last word, `[SONGEND-DRIVE] ... disagreement=1` on a difference); the shadow checks waitlist/attention rows by default and its snapshot now carries `duet_display` (fixed the alias-cap mismatch). One-time migration `queue_state_all_on_migrated` turns the queue-state shadow/driver (default `apply`: only removes requests the host deleted) and song-end gates on. Crash probe: an empty-traceback crash now logs the hook caller's stack and every thread's stack (for James's `_path` TypeError). IINA `isPlaying` is read by a background poller (GUI thread uses the fresh cached value; `[PERF-DIAG] bridge isPlaying took N ms on the calling thread` when it still blocks). Intel kit: `run_intel_checks.sh` starts `native_memory_sample.sh --auto` (samples under ~/SingWS/memory-samples, zipped by `after_show.sh`); `tools/proof_steps.py add <zip> --label ...` checks off the proof steps from each show zip. Still open: memory creep owner (read the samples), flipping the Rust drives to owner after a clean show, Python KaraFun host removal.

**2026-12-03 (1.0.4.7, RELEASED 2026-12-03).** From the 2026-11-29 Intel show (no crash on 1.0.4.6; pre-warm signed KaraFun in by itself at 22:37; memory 390 -> 1160 MB in the first 5 min when the audience window opened, then ~+0.8 GB over 42 songs, native not Python; ~1,800 stalls >120 ms, 6 over 1 s) and James's show (clean, 314 -> 734 MB). Changes: the library-scan final cache save runs on a worker thread (it froze the GUI 4.4 s: `transition_analysis.save` -> `dataclasses.asdict`); `[TICKER] native window ordering took N ms` (logged only when >= 80 ms; ~14 of 153 stall dumps sat in `_order_surface_above_output`, NOT yet fixed, only measured); `[MEMORY-SONG]` now carries `malloc_mb` / `malloc_blocks_k` to split malloc growth from window/GPU memory; stall-stack file cap 4 -> 1 MB. A reconcile 'skip the queue scan' guard was tried and REVERTED (it broke queue-state parity: the queue gains entries during the same poll). Rust: queue-state models the waitlist stale-by-timestamp purge (`waitlist_stale_hours`, tests + parity; the live shadow still skips waitlist polls); song-end has `silence_accum` / `confident_threshold` (legacy dwell branch, `songend_drive_steps`, default path unaffected); `singws-songend --ask` + `tools/songend_rule_probes.py` (1,722 probes) let `tools/mutate_songend.py` reach the JSON rule answers (463/653 killed, 0 undocumented survivors). Still open: memory creep owner (read `malloc_mb` at the next show), the window-ordering cost, replacement tracks / library-match failures / lock-cleared-by-playback in the queue-state model, music-resume timers and media-end hand-off bodies in song-end.
**2026-11-29 (1.0.4.6, the fix for a night of crashes; RELEASED 2026-11-29).** A friend's Mac (MacBookPro18,2, M1 Max, macOS 27.3, SingWS 1.0.4.5, arm64) crashed THREE times on 2026-11-28/29 (23:18:58 after 1 h 43 m, 23:19:21 only 19 s after the relaunch, 01:36:35 after 2 h 17 m; launchd: "exited due to SIGSEGV"). All three are SIGSEGVs on the main thread INSIDE faulthandler's all-threads dump (`faulthandler_user` -> `_Py_DumpTracebackThreads` -> `tstate_is_freed` / `_PyFrame_SafeGetCode`) with the main thread blocked on a lock (`lock_PyThread_acquire_lock`): OUR stall-stack capture, on by default for every machine since 2026-11-22. Reproduced on Python 3.14.5 with a 20-line script (all_threads=True + thread churn + blocked main thread: SIGSEGV 4/4; all_threads=False: 0/4; `test_faulthandler_dump_is_safe.py`). Fixes in `0.2.18.1.py` (commit 1456f15): (1) the dump is MAIN-THREAD ONLY (`all_threads=False`; the other threads' names are listed in the dump header, never their frames); (2) no dump in the first 60 s after launch (`STALL_STACK_QUIET_AFTER_LAUNCH_S`); (3) `logs/.stall_dump_inflight` is written before the signal and removed 0.3 s after; a launch that finds it means the last run died dumping and switches capture off by itself (`stall_stack_capture_tenant_off=true`, logged `[STALL] the last run ended while a stack dump was being written`), so the diagnostic can never take a show down twice; (4) the log pipeline is bounded: `queue.Queue(maxsize=20000)` instead of an unbounded `SimpleQueue`, one message template is capped at 1000 lines per 10 s with ONE `[LOG] flood guard: dropped N lines of '...'` summary, a full queue drops and counts (`[LOG] the log queue was full`), and `[LOG-VOLUME] N lines in 600 s; busiest: [TAG]=n, ...` names the busiest tags when a ten-minute stretch carried 6000+ lines (`test_log_flood_guard.py`). Other files of that report set: the jetsam event killed nothing of ours (SingWS was just the largest process, 1.6 GB); disk-writes report = 2.1 GB written in 3 h (190 KB/s, almost exactly a stereo 48 kHz 16-bit stream's rate) from the Python log-writer thread; SingWS memory grew 637 -> 1695 MB in 80 minutes; the WindowServer report is 58% CPU for 2.5 min compositing stacked windows (informational); the skylight hitch and the two Analytics files are noise. The write volume and the memory growth are NOT root-caused (no log from that Mac): the unbounded log queue is the leading suspect and the new `[LOG-VOLUME]` / flood lines will name the flooder; the next zip from that Mac (`after_show.sh`) plus `ls -laS ~/SingWS ~/SingWS/logs` settles it. The Intel self-check kit now also lists SingWS crash reports in `~/Library/Logs/DiagnosticReports` (FAIL: send them), resource reports, oversized files and the new log lines.

**2026-11-28: 1.0.4.5 RELEASED (the work below; both installers built and verified, nothing run on a real Intel show yet).** From the 2026-11-26 Intel show (zip `singws-show-20261127-0147.zip`, 1.0.4.4 from 21:33): 48 songs, no tracebacks, every shadow clean; 7 KaraFun songs played (the first took 44 s: sign-in, reload, sign-in again; the later ones 7-10 s); the restart rules never fired (nothing got stuck); the picture was placed on the SONY TV with the audience window full screen (the placement log now says so) and `karafun_display_stderr.log` is in the zip. **One real bug: a KaraFun song with a non-ASCII title could not start** ("Tonghua (童话)": `song machine declined: repr of non-ASCII or control text`, four times, back to the queue). Transitions ran at a median 54 fps on all three screens incl. AirPlay (the `show_transition_fps_cap` 30 does NOT cap: Qt's Metal path ignores the swap interval; `[SHOW-VFX] effect ran` shows the real rate). The queue-state shadow compared NOTHING all night (it skipped every reconcile that carried terminal rows / sort_order / order timestamps / delivered rows) which is also why the Rust queue model had drifted unnoticed.
Done since 1.0.4.4 (all committed, full suite 238/238, none released): (1) `ca082e5`: `host.rs` `repr()` = CPython's for every character (crate `unicode-general-category`; 32 test strings made by Python 3.14.5 / Unicode 16.0.0); **KaraFun pre-warm** (`karafun_prewarm`, default on: a KaraFun request entering the queue sends the driver `retry_service`, once per 2 min, via `KaraFunWebHostRust.warm()`; tested end to end with the real driver and the scripted display: starting -> ready, no song asked; the first real-sign-in timing is UNTESTED); queue-state Rust model: the 2026-11-16 name rule (it had drifted: parity at HEAD was 96/119) and the host-key guard (a stale terminal row that reuses a live host request's id is ignored; replay op `set_host_key`, profile `keyed`; parity 239/239 on core/full/keyed). (2) `0baac6a` the queue-state shadow now checks reconciles with terminal rows, sort_order, order timestamps, delivered rows and the skipped/active/delivered states; its snapshot carries each entry's `host_key` and the singer rename `aliases` (the replay found both missing); skips are counted by reason and summarised in the log (`not checked so far: ...`, counts only). Still skipped: waitlist states/rows and setting, duets, KaraFun rows, rotation lock, hold-while-playing setting. (3) Song-end rules as single Rust functions in `singws-songend` (used by its machine, answered over `singws_songend_json`; machine parity IDENTICAL 497 scenarios / 125,955 events after each step) and driven from the app by `songend_drive.py` (Python keeps the last word; a difference is logged as `[SONGEND-DRIVE] ... disagreement=1`): pre-start (`songend_drive_prestart`), effective-duration floor and audio-end cap (`songend_drive_floors`), verified-end music gate, lyric-cue readiness, visual-end trust (`songend_drive_gates`), end-of-stream and stall detectors, overlap window, cleared tail, reached visual end (`songend_drive_steps`; `_eos_step`/`_stall_step` wrap `_eos_step_python`/`_stall_step_python`). Each real Python method matches Rust over a full input grid or random tick sequences (needs `SINGWS_DSP_LIB` pointing at a rebuilt libsingws_dsp_ffi; `rust/build_dsp.sh`). (4) `83280f3` **every shadow and drive is on by default** (operator 2026-11-28): the four that were off (`songend_drive_prestart/floors/gates`, `mac_shim_keep_awake`; later `songend_drive_steps`) default True and `_migrate_rust_evidence_defaults` switches saved profiles on once (`songend_gates_default_on_migrated`; a later off sticks). `queue_state_driver` stays `dry_run`: its apply mode changes the queue. (5) the parity tools `karafun_host_parity.py` / `karafun_service_parity.py` now set `SINGWS_KF_OLD_RULES=1` like the driver parity (the Python host has none of the newer rules).
Test-running notes: `test_karafun_driver.py` needs the DEBUG build of the driver (its Keychain stand-in): `CARGO_TARGET_DIR=~/.cache/singws-rust-target-karafun-svc cargo build -p singws-karafun-svc`; the queue-state parity/shadow tests SKIP when `singws-queue-state` is not built (that is how the model drifted unseen): build it with `cargo build --release -p singws-queue-state` and point `SINGWS_QUEUE_STATE_BIN` at it. The scratch runner `runall.sh` is recreated from the notes in this entry when the scratchpad is wiped (per-file pytest, `--ignore=vendor`, `-x`, `< /dev/null`).
**WHAT IS LEFT (the Rust migration is NOT finished):** (a) RELEASE 1.0.4.5 (the non-ASCII title bug is live on the Intel Mac). (b) A real show on 1.0.4.5: read `prewarm requested`, the first KaraFun start time, `[QUEUE-STATE-SHADOW] not checked so far`, any `[SONGEND-DRIVE] ... disagreement=1`, the picture placement line (full screen vs windowed). (c) After one clean show: `queue_state_driver` dry_run -> apply; delete the Python KaraFun host (`tools/oracle/` holds the frozen reference; plan `docs/design/karafun-python-rules-removal.md`). (d) Queue-state rules not modelled in Rust: waitlist stale-by-timestamp purge, replacement tracks, library-match failures (`_unmatched_request_sigs`), the lock cleared by playback; the shadow must then stop skipping waitlist/duet/lock/KaraFun reconciles. (e) Song-end still Python-only: the end-silence trim's meter/dwell legacy branch, the music-resume timers and the media-end hand-off bodies are in the Rust machine (parity) but only the decisions above are driven; none of it is "Rust decides" yet. (f) Mac shim: only keep-awake is switched over; nothing live uses front-app name / Accessibility / AppleScript; the live CoreLocation caller needs a real permission prompt to test. (g) The UI port (toolkit decision; Slint trial exists; 19 pages, the rotation screen, ticker, audience windows) and removing Python and Qt from the package are months of work and need the real screens. (h) Not yet run: the mutation tools over the new queue-state guard and the new song-end rules.

**2026-11-25: 1.0.4.4 RELEASED (the work of 2026-11-24 below; both installers built, smoke-launched on a scratch profile on Apple Silicon: no tracebacks, keep-awake held by Rust).** From the 2026-11-22 Intel show (log `singws-show-20261123-0140.zip`, build 1.0.4.3): KaraFun played all night EXCEPT Bankrobber, which sat on "Waiting for KaraFun to sign in..." for 4 minutes after `Chromium's page stopped; loading it again` (22:01:04; four Stops, restart of SingWS at 22:10 fixed it). The new stuck-clock and ignored-stops rules never fired (the player never got stuck). Operator also reported: black audience screen when the audience window was full screen (windowed worked; screens: laptop, HDMI audience, AirPlay rotation), and animations slowing on all screens with an AirPlay screen (later: "30fps seemed to fix the speed"; phone recorder fix confirmed working 2026-11-24). Changes, all with tests (full suite 237/237 after the last one):
(1) `b1e702b` **3.5 s freeze fixed**: `transition_analysis_cached` took the cache lock while the loader thread held it for the whole file read; it now returns None while `_transition_analysis_cache_loading` (test `test_playback_transition_cache_read_does_not_wait_for_the_loader`). Found from the stall stack dump at 21:46:22 (main thread in `transition_analysis_cached`, lock wait).
(2) `8236bfc` `host.rs`: a page error starting with "Chromium's page stopped" while a song is asked restarts the player (`recover`, up to 3); `singws-karafun-display/src/main.rs`: the picture window gets `CanJoinAllSpaces | FullScreenAuxiliary | IgnoresCycle` so it follows a full-screen audience window into its own Space (the likely cause of the black screen; COMPILES, NOT SEEN ON A SCREEN).
(3) `1a96509` `host.rs` `PLAYER_NOT_READY_S = 60`: a song still waiting (play not sent) with the service in `starting`/`preparing` for 60 s restarts the player (not while `sign_in`: the operator may be typing a login); stall watchdog writes a SECOND all-thread stack once a stall has run 0.6 s longer than the one that got the first and is over 1 s (`_request_stall_dump(gap, force=True)`; checked on the real watchdog code with a forced 2.2 s freeze in both light and debug mode: two distinct dumps, the main thread inside the blocked function); the status/waitlist snapshot files are saved with `durable=False` (no fsync) and the browser search of the snapshot probe is cached 10 min (6 of 213 stall stacks were `find_browser` Popen on the main thread, 7 were fsync); `after_show.sh` now always includes `karafun_display_stderr.log` (it sorted first and `tail -8` dropped it); the placement log line adds the audience window's full-screen state and frames.
(4) `e724e20` logs: `[SCREEN] refresh rates: ...` with every screen event, and `[SHOW-VFX] effect ran Xs, N frames (F fps) on screen=... Hz, K screens, cap C fps` per transition (use it to judge the AirPlay slowdown).
(5) `c78cd5c` **song-end drive, opt-in** (`songend_drive_prestart`, default OFF): `singws-songend::prestart_due` is the pre-start rule of `update_time_left` (used by its own tick too; parity IDENTICAL, 497 scenarios/125,955 events); `songend_drive.py` asks it through `singws_songend_json` (libsingws_dsp_ffi, rebuilt for both archs into `native/singws_dsp/<arch>/`, gitignored) and `transport_shadow.select_drive_decision` keeps Python when they differ or Rust cannot answer (log `[SONGEND-DRIVE]`). Needs a rehearsal with the setting on; the other song-end rules are still Python.
Also done: all remaining `host.rs` mutants (144-264) and the constant mutants run; every survivor is killed or documented in `tools/mutate_karafun_driver.py` (8 new tests; the 60 s stray window was the one constant survivor).
READ AT THE NEXT SHOW (after a 1.0.4.4 release): `[KARAFUN-WEB] the player has not come up after`, `the player stopped ... Chromium's page stopped`, the placement line's `audience window full screen/windowed`, `[SCREEN] refresh rates`, `[SHOW-VFX] effect ran`, `[STALL] main-thread stack ~1s into the stall`, `[SONGEND-DRIVE]` (only with the setting on), and `karafun_display_stderr.log` in the zip. (6) **Mac shim slice 1, opt-in** (`mac_shim_keep_awake`, default OFF): `mac_keep_awake.KeepAwake` takes the assertion through `singws_macshim_keep_awake` (libsingws_dsp_ffi, `singws-mac` linked in) and falls back to PyObjC when Rust cannot start; the log line says `held by rust|pyobjc`; verified with `pmset -g assertions` (held while begun, gone after end). Needs a show or rehearsal with the setting on. NOT done: Python KaraFun removal (needs a clean show), item 3 queue-state gaps (host_request_key collision guard, waitlist stale purge, replacement tracks, library-match failures: need a server round trip in the replay harness), item 5 (Python callers to the `singws-mac` shim), item 6 (UI port).

**2026-11-22: 1.0.4.3.** Rust driver: a song whose clock stays at 0 for 8 s restarts the player; a player that ignores 3 stops in 60 s is closed (`SINGWS_KF_OLD_RULES=1` turns both off for the parity tools; mutation-tested, all killed or documented). Stall stack capture is ON for every tenant (opt out: `stall_stack_capture_tenant_off`). Fixes from the Intel logs: the song start no longer reads the whole CDG on the GUI thread; Replace Track finds the MP3 on a worker. The KaraFun picture's screen is logged (`the picture is placed on screen ...`). DAW page: `#` button moves a singer to a place (`queue.move_singer` with `direction:'position'`; server `daw.js` deployed after this release). Not done: mutants 1-144 of the older host.rs code were run on 2026-11-18; the remainder (145+ of the old numbering) are still unrun; Python KaraFun removal waits for a clean show (`tools/oracle/` holds a frozen copy).

**2026-11-22 (after the 2026-11-21 Intel show on 1.0.4.2): KaraFun never really played.** Six starts, the page said playing but its clock stayed at 0 (the night before it read 9-10 s at the same point); after the last Stop the page ignored 620 stops over 45 minutes. The AirPlay display ('My TV f9bb') was removed at the first start and screens/audio devices flapped. Cause NOT proven. Added in `host.rs` (not released): a song the page calls playing whose position has not left 0 after `STUCK_CLOCK_S`=8 s restarts the player (up to 3 times, then the song fails); a player that ignores `STRAY_STOPS_BEFORE_CLOSE`=3 stops within 60 s is closed (the next song starts a new one). `karafun_rust_report.py` lists both as problems. Next show: collect `~/SingWS/logs/karafun_display_stderr.log` and note whether the picture/audio appeared on the AirPlay screen.

**2026-11-21 (LATEST): 1.0.4.1 + the first Intel show on 1.0.4.0 (Rust KaraFun player in a real show).** Findings from the 2026-11-20 show logs (20:56 to 01:40, two launches): the Rust driver played 4 KaraFun songs (rehearsal 2 more) with no unexpected stop and four saved-login sign-ins; the transition swap interval was set to 2 (30 fps cap) on the Intel Mac; host commands ran in apply mode; no tracebacks. THREE BUGS OF MINE, all fixed in 1.0.4.1: (1) the end-of-song cue HANDED THE SONG OVER at the last lyric wipe and cut the audio (5 times, one song lost 84 s of tail; SONGEND-SHADOW flagged 2 as disagreements): it now only starts the end animation, the audio plays to the end of the track, the real end does not show the outro twice, and it works whatever `karaoke_trim_verified_tail` says; (2) the start hold animated TWICE for ZIP songs (37 of 51 starts: a ZIP start rolls back for file preparation and comes back as `zip_resume`): a resume is never held; (3) both from the operator's show notes. The operator had turned "skip verified silence at the end of karaoke songs" OFF during the show because of (1); it can go back on. `tools/stall_report.py` reads a show's UI stalls: 1,098 stalls, 203 s in all over 4.7 h (p50 151 ms, p90 252 ms, p99 525 ms, 12 over 500 ms, 5 over 1 s; the two 3.4 s ones were at launch; `stall_stack_capture` is off so there are no stacks): the biggest outside launch were `server_sync` 1.2 s (2.6 s stall), the first song start (`ui_songstart_play_next` 683 ms, `ui_update_time_left` 1.1 s) and song ends (`ui_songend_handler` 556 ms incl. `gc_young` 271 ms); `ui_update_queue_display` averages 25 ms and sits beside half of all stalls. No code change was made for stalls: enable `stall_stack_capture` for ONE rehearsal to get stacks before changing anything. DAW page: queue rows now have to-top / to-bottom buttons (server `daw.js`, deployed 2026-11-21, backup `daw.js.pre-top-bottom-20261121`).


**2026-11-20 (LATEST): 1.0.4.0 = the Rust KaraFun player on by default + the fixes from the 2026-11-19 Intel show (all unverified on a real show; read the first show's log with `tools/karafun_rust_report.py` and `tools/shadow_report.py`).** (1) `karafun_web_engine` defaults to `rust` (saved `shadow` profiles move once, `python` is never touched; the Python host stays the fallback when the Rust program is missing at launch; a driver that dies mid-song fails that song and the next one starts a fresh driver). (2) `shell_commands` defaults to `apply` (saved `dry_run` moves once; `off` stays): the DAW page's move singer up/down, skip, remove, key/tempo now do what they say instead of "Dry run: nothing changed". (3) Search: rows of an older query no longer land under a newer one (a finished search's 10-row batch chain kept adding after the next search had cleared the list: "vandals" showed the "va" results), and the typo pass needs the same first letter and gives two typos only from nine letters. (4) Transitions: `show_transition_fps_cap` 30 (swap interval; `[SURFACE] transition swap interval=` in the log says what was set; whether Qt's Metal path honours it is NOT verified) and the 720-line offscreen layer is now opt-in (`show_transition_render_lines`, 0 = off): the show found transitions slower with it. (5) End of song: a CDG song is handed over 3 s after its LAST lyric wipe (`last_change` of the existing CDG analysis; `[END-CUE]` log lines; settings `karaoke_end_on_lyric_cue`, `karaoke_lyric_cue_delay_sec`, `karaoke_lyric_cue_min_remaining_sec`; arms only after 30 s and past 60% of the graphics) instead of waiting for the instrumental tail; in the 2026-11-19 log the outro began about 1 s after the last audible audio, so the delay the operator saw is the tail after the last lyrics. (6) Start of a native song: the singer-start animation plays first and the audio starts after it (`show_start_animation_hold_s` 3.1; `[START-HOLD]` log lines; Stop cancels; KaraFun has its own 3.5 s hold; only when nothing is playing). (7) DAW announcement recorder (server `v2/assets/announce.js`, committed in the server repo, NOT deployed): the page sets `navigator.audioSession` to play-and-record while recording and back to ambient after, so Hue / Bluetooth lighting audio is not interrupted and the preview uses the speaker (iOS Safari 16.4+; NOT tried on a phone). Mutation testing of the driver: `host.rs` mutants 1-144 of 240 run (30 survivors: 13 killed by new tests, 17 documented in `tools/mutate_karafun_driver.py`), 145-240 NOT run; constants run complete. NOT done from the operator's list: a "move to position" control beyond up/down on the DAW page; the Intel Mac has not run the Rust KaraFun player.


**2026-11-16 night (LATEST) - step 1 of the Rust migration: the KaraFun DRIVER is built, wired behind `karafun_web_engine=rust`, and proven against the real Python host+service (NOT used in a show yet; default stays `shadow`).** (1) `rust/crates/singws-karafun-svc/src/driver.rs` (W10): `Driver<I: Io>` owns the service machine, the song machine, the timers (1 s watchdog, countdown hold; the earliest due timer fires first) and the routing (service first, then song). The song start runs in two halves (`Event::StartPrefix` up to `ensure_service`, then `StartBranch` with the service state AFTER the set-up, as the Python reads it; `Event::Start` stays both halves for the replay tools). `Io::restart_error()` feeds a failed restart during a recovery into the machine (the failure path then has no web object, as the real `service.stop()` forgets it first). (2) `runtime.rs` (W11): the real Io, `singws-karafun-svc --drive --display PATH [--profile DIR] [--email EMAIL]`; JSON lines in/out (ops start_song / toggle_pause / seek / key_tempo / finish / world / display / retry_service / shutdown; events effect / done / state / status); the app's monotonic clock is carried in each op's `t`; the saved login is read with the `security` tool backend (`credentials::tool`) and goes straight to the display program, never over the pipes to the app; the profile reset keeps one `.engine-crash-*` copy as the Python does. Tests: `test_karafun_driver.py` (real process + fake display script). (3) `karafun_web_host_rust.py`: `KaraFunWebHostRust(KaraFunWebHost)` keeps the Python picture-window code and replaces the song logic by calls to the process; effects are carried out in order on the calling thread before the answer; `_apply` maps the effect names (entry_set/entry_wall/entry_pop/entry_status/notify/verified_duration/show_key_tempo/fade_bg/start_frames(_hidden)/stop_frames/save/update_queue/log/diag/finish_complete/page_message); Chromium question and download stay Python's. `0.2.18.1.py _karafun_web_host()` uses it only when the setting is `rust` AND the svc program and display program are found, else the Python host (logged). Tests: `test_karafun_host_rust.py`. (4) GLUE PARITY: `tools/karafun_driver_parity.py` replays whole shows (starts, player messages, time, pause/seek/key/finish, a dying player, saved login found/missing/error, Chromium missing, failed restarts) through the REAL `KaraFunWebHost` + `KaraFunWebService` (scripted clock and QTimer, fake player and app) and through the Rust driver (`{"kind":"driver"}` replay): seeds 1-5 x 3000 = 15000 identical, 0 different; host, service parity still IDENTICAL; svc crate 15 tests. Bugs the proof found: stale service state in the song start (fixed by the two halves), tick order, `web_pause`/`web_resume` not mapped, the error message passed whole instead of its text. UPDATE (later 2026-11-16): (a) DONE - `rust/build_karafun_svc.sh` builds `native/singws_karafun_svc/<arch>/singws-karafun-svc` (both archs, signed, macOS 12.3 minimum; gitignored like the other helpers), both build scripts call it (a failure only warns: the adapter then uses the Python host), both specs bundle it next to the display program (`find_svc` finds it in the bundle). (c) DONE for dialogs/threads/timer: `test_karafun_host_rust_qt.py` runs the adapter in a real QApplication (real QMessageBox answered by clicking, real queued signal for `_run_on_ui_thread`, real QTimer picture placement and overlay restack) and found a REAL bug (the Chromium download failure handler used `error` after its except block ended: NameError on the UI thread, which aborts the app) - fixed. Still untested: real picture windows on screen and timing with the real display program. Remaining: (b) a real-show rehearsal + ledger entry; was NOT done before this update: (a) the svc binary is not in the app build; (b) a real-show rehearsal with `karafun_web_engine=rust` (needs (a) or `SINGWS_KARAFUN_SVC=<path>`), and a ledger entry for it; (c) the adapter's Qt side (picture windows, dialogs, timing with the real display) is only tested with fakes; (d) page `helper` messages and the no_frames notice are mirrored in the replay by hand (the adapter code is tested by `test_karafun_host_rust.py` only for the common path).


Updated 2026-11-15.

**1.0.3.8 (2026-11-15; built for Intel as a test, NOT yet released) - changes after the 2026-11-14 Intel show (all KaraFun songs started in 3-4 s; one failed).** (1) **Picture flicker behind the ticker (operator):** the ticker (`DetachedPainterTicker._order_surface_above_output`) and the KaraFun picture window both ordered themselves "directly above the audience window", so they swapped places at every re-order (the ticker's 1 s guard only runs while SingWS is the active app, which is why opening Notes did not show it). Now the display program tells Python each picture window's NSWindow number (`{"type":"helper","state":"window","id","number"}`), `KaraFunWebHost.stack_base()` returns the picture's number while it covers a window, and the ticker and the preview bar (`_order_overlay_above_host`) order themselves over THAT: stack = audience window < picture < ticker. Verified with a harness of real windows (ticker re-ordering every 100 ms): old ordering 1278/1757 samples inverted, new 0/1737. Not yet seen on the real TV. (2) **Held song:** a KaraFun song asked for while the player is starting/signing in waits up to `SIGN_IN_HOLD_S`=240 s (status "Waiting for KaraFun to sign in...") instead of failing at 60 s; after play is sent it has `NEVER_STARTED_AFTER_S`=60 s counted from `sent_at`. (3) **Sign-in (`karafun_web.py`):** the saved login is used 8 s after the page starts (`LOGIN_AFTER_STATUSES`=16, was 30 s); if the player is signed out again 20 s after the post-login reload the saved login is used ONCE more (`RELOGIN_AFTER_STATUSES`=40; the logs suggest the reload can lose the session on the Intel Mac); KaraFun's "Add a TV" browser page opens only with NO saved login (after 30 s) or after 4 minutes of a saved login that did not work (`BROWSER_FALLBACK_STATUSES`=480; it had opened by mistake at 1 minute on 2026-11-14 while the page was still signing in). The page still takes about 2 minutes to show "signed in" after launch on that Mac; whether the re-login shortens it is unknown - look for `signed out again after the reload` in the next Intel log. Test folder: `local-installs/intel-1.0.3.8/` (checksum starts b11526bb). **Rust plan docs updated 2026-11-15** (`RUST_APP_LOGIC_PLAN.md` "Update 2026-11-15", `RUST_MIGRATION_PLAN.md`, `docs/design/stage-e-karafun-web-rust-plan.md`): the KaraFun Mac-app Rust work is recorded as removed, the display program and today's Python changes as added, and the gap found that day (the web host never fed the Rust transport machine, so each web KaraFun song logged a TRANSPORT-SHADOW MISMATCH, 5 of 6 songs on 2026-11-14) is FIXED the same day: `karafun_web_host._shadow_observe` feeds playing / end_clock / idle / note_seek (tests `TransportFeedTests`, one against the real Rust machine); check the next show's log for `MISMATCH app auto-completed`. The `TRANSPORT-DRIVE:watchdog` gate was RETIRED (operator; `tools/gate_ledger.py`, no caller left). Cleaned up the same day: all older DMGs/test folders, `dist`/`build`, and `~/SingWS/Chrome-*` were deleted at the operator's request (1.0.3.7 stays on GitHub).
**2026-11-15 (later), done in this order at the operator's request:** (1) transport feed from the web host + `watchdog` evidence (tests `TransportFeedTests`); (2) **phrase (waveform editor) shadow wired, default ON**: `phrase_shadow.py`, `singws_phrase_json` in `libsingws_dsp_ffi` (new dependency `singws-phrase`; `singws_phrase::answer` is shared with the `singws-phrase` tool), setting `phrase_shadow` (DEFAULTS only, deliberately NOT in `_RUST_EVIDENCE_FLAGS`), hooks in `_BpmDetectWorker.run` and `WaveformDecodeWorker.run`, 6 tests in `test_phrase_shadow.py`, `tools/phrase_parity.py` still AGREE 0.992 after the refactor; first real data comes from the next editor use (`grep PHRASE-SHADOW`); (3) **gate ledger updated** (show 2026-11-14 intel 1.0.3.7; `TRANSPORT-SHADOW:session` REGRESSED until the next clean show; watchdog gate retired); (4) **`singws-karafun-svc` re-synced** with today's Python (service + host parity IDENTICAL, see `RUST_APP_LOGIC_PLAN.md`); (5) **Intel null bridge cause found**: libmpv's `mpv_create` returns NULL when LC_NUMERIC is not "C"; the Rust bridge never reset it (the Python app does); `core.rs::init_core` now does; test `core::locale_tests` (fails without the line); NOT yet confirmed on the Intel Mac: send it a new `SingWS Shell.zip` and run `check_python_free.sh <song.zip>`. Operator preference saved in memory: Rust is to own everything, including stall detection.

**2026-11-16 evening (LATEST): the four 1.0.3.9 rules ported to Rust (parity-proven, nothing calls them yet) + a build mistake found.** (h) **`singws-misc`** got `capitalize_singer_name` (Python `\\S+` words, `str.upper/lower`; Python's `isspace` includes U+001C..001F), `voice` (`cache_key` sha1 of path|size|mtime, `copy_is_usable`, `afconvert_args`, `conversion_ok`, `prune_plan` with Python's stable newest-first sort) and `announce` (the whole `AnnouncementBox`: strict base64, begin/chunk/end/play/discard/tick, WAV check modelled on Python's `wave` reader, expiry, music duck/unduck; effects are returned as a list). `tools/rules_parity.py` runs the REAL Python (the name rule by AST, `voice_audio_fallback.convert/_prune` on a scratch folder with a fake converter, `AnnouncementBox` with a fake engine and pad) against the Rust: **6000 names, 12000 voice, 4486 announce scripts IDENTICAL** (1514 announce scripts DECLINED: ids/numbers sent as text, WAVE_FORMAT_EXTENSIBLE; declined are never guessed); `test_rules_rs.py` runs 600. Not mutation-tested. (i) **Countdown hold in the Rust host machine** (`singws-karafun-svc/src/host.rs`: `COUNTDOWN_HOLD_S`, `hold_s`, `play_not_before`, `hold_armed`, `hold_timers`, `play_after_hold`, event `HoldOver`, effect `hold_timer`); `tools/karafun_host_parity.py` now has `countdown_story` scenarios with `hold_s` and a `hold_over` event (the real Python hold timer is told apart from the watchdog by `_hold_over` in the lambda): **9000 scenarios identical, 0 different** (`hold_timer` seen 280 times in 3000), 4 Rust unit tests. The LIVE shadow runtime (`session.rs`) creates its Rust host with `hold_s = 0` because Python still tells the twin the player is "starting" until it SENDS the play; the translation in `karafun_web_host._state_changed` goes away when Rust drives. (j) **Gate ledger:** the 2026-11-16 dev-Mac rehearsal (3 KaraFun songs on 1.0.3.9: 0 MISMATCH, KFWEB-SHADOW incl. svc_message and TRANSPORT-SHADOW clean, re-login after the reload in about 6 s) is recorded and all 61 decisions are READY; `gate_ledger.py` now orders entries by an `at` time stamp (it compared date|label as text and ranked "show..." after "rehearsal..."). (k) **BUILD MISTAKE (mine):** I installed 1.0.3.9 from `dist/SingWS.app`, which has NO KaraFun helper apps (`tools/make_karafun_helpers.sh` runs only on the STAGING copy that goes into the DMG): KaraFun showed "Chromium's page stopped (code 1003)" and never signed in. Always install from the DMG. Fixed 14:5x by installing from `SingWS-1.0.3.9-arm64-installer.dmg`; KaraFun then played 3 songs.
**2026-11-16 later (LATEST): announcement recorder (operator request) + transition cap.** (f) Transitions capped at 60 fps (`_apply_double_buffered_quick_format` sets swap interval 2 on a display over 90 Hz; unverified on a 120 Hz screen, Qt's Metal path may ignore it; 60 Hz screens already ran at 60). (g) **Announcement recorder** (use the phone as a mic from the v2 DAW page): `SingWS-Server/v2/assets/announce.js` (record, UI) + `announce-dsp.js` (pure DSP: 90 Hz high-pass, noise gate with a threshold from the clip's own noise floor and a gentler range when the room is noisy, 3:1 compressor, voiced loudness normalized to -17 dB RMS, look-ahead limiter and a hard ceiling at -1.5 dBFS so it cannot clip, silence trimmed, 10 ms fades), output 32 kHz mono 16-bit WAV; the operator listens on the phone (the preview is the exact bytes that are sent), approves, and the clip goes to the app over the relay as `announce.begin/chunk/end` (24 kB raw per chunk, one ack each, WebSocket only); PLAY LIVE sends `announce.play`. App: `announcement_box.py` holds the clip IN MEMORY (max 30 s / 3 MB, expires after 15 min), checks mono 16-bit PCM and refuses a clip at or near full scale, writes one temp WAV only while the Rust engine decodes it for a pad (deleted at once), plays it through the soundboard pad path and releases the slot when it ends; stale `announce_*.wav` are swept at first use; no full state publish after upload commands. NOTHING is stored on the server (the relay only forwards; a test fails if announce.js uses fetch/storage). Tests: `test_announcement_box.py` (9, includes `tools/test_announce_dsp.js` via node). NOT verified: a real phone recording, iOS Safari microphone permission and `MediaRecorder` output, the production relay's frame size limit (chunks are 32 kB base64), listening quality of the chain, playing through the real Rust engine with music running (the fake engine was used); the music ducks to half (-6 dB) while the clip plays and returns after (not heard on a real engine yet). Server files need an rsync outside a show (DAW page: `v2/host-controls/index.php`, `v2/assets/{daw.js,daw.css,announce.js,announce-dsp.js}`); app side is in no installer yet.
**2026-11-16 (LATEST), after the 2026-11-15 Intel show (1.0.3.8, 7 KaraFun songs, all played; no failure, no black picture).** Log findings: (a) 7 of 7 songs logged a false `KFWEB-SHADOW MISMATCH host_status python=[complete] rust=[]`: the finish runs INSIDE the status event that ended the song, so Rust heard the finish first; `Tap.event` now sends an inner event after the outer one (`_Bracket.inner`), tests `test_an_event_inside_another...` and `RealHostTwin.test_the_finish_that_runs_inside...` (both fail without the fix). (b) 7 of 7 logged `TRANSPORT-SHADOW MISMATCH app auto-completed`: the page can still say playing when the song is gone, so the machine never heard idle; `_complete` now observes `idle` (unthrottled, before `asked` is cleared). (c) `signed out again after the reload` at both launches: the reload loses the session; the one re-login came 28 s later; `RELOGIN_AFTER_STATUSES` 40 -> 16 in Python AND Rust (about 16 s), corpus extended with 15/16/17 after the reload, service parity IDENTICAL (6000 + 5000 cases); the cause of the lost session is NOT known (it happened 2 of 2 launches with the earlier 8 s login too; in the 1.0.3.7 logs the reload also sometimes lost it). (d) **Operator request: KaraFun countdown hold.** The play of a fresh KaraFun song is sent `COUNTDOWN_HOLD_S = 3.5` s after the start (`karafun_web_host.py`: `_hold_left`, `_play_after_hold`, `_hold_over`, instance field `countdown_hold_s`, 0 switches it off); the countdown animation and the background music run meanwhile (the music fades only when the player confirms the song, `_started`); a song stopped during the hold is never played; a recovery or a player that became ready after the hold plays at once. The Rust twin is told the player is "starting" until the play is really sent (no Rust change; `tools/karafun_host_parity.py` sets the hold to 0 because it compares the rules, not the delay); tests `CountdownHoldTests` and `RealHostTwin.test_a_song_whose_play_is_held...`. NOT yet confirmed on a real show: whether 3.5 s is the right length and whether the KaraFun start is no longer cut off. (d2) **Operator requests, same day:** singer names are first letter capital and the rest lowercase for everyone (`_capitalize_singer_name` now lowercases the rest of each word: DAN -> Dan, McKay -> Mckay; used by every add, remote request and by renames, test `test_every_singer_name_is_first_letter_capital...`); the singer-transition animations (`QML_SHOW_SCREEN_VFX_SOURCE`) render into an offscreen picture of at most 720 lines while `active` (`layer.textureSize`, scale = 720/height when taller), so the Intel Mac fills about 0.9 M pixels instead of 2 M (not measured on the Intel Mac yet; idle and the small preview are untouched). (d3) **MP4 audio skipping (operator, MxPx "Responsibility", sung by Dan):** in that show 8 other MP4s and every CDG song were played by the Rust audio engine; ONLY that song fell back to mpv's own audio (`[KARAOKE-RUST] falling back to mpv audio ... aac too complex`: Symphonia cannot decode that AAC variant), and that is the song with 1 ms skips. Fix: `voice_audio_fallback.py` converts a sound the Rust engine cannot open into a cached WAV with the system's `afconvert` (about 50 ms to 0.2 s, cache `<SingWS>/cache/voice_wav`, newest 12 kept) and the Rust engine plays that copy (`_voice_load` in `mpv_karaoke_transport.py`; any failure still falls back to mpv exactly as before; mpv still shows the picture of the original file). Verified end to end on this Mac with a real file the Rust decoder rejects (AC-3 in an MP4): rejected, converted in 49 ms, copy opens. NOT reproduced with the Intel Mac's own file (the library copy here, `RSK - MxPx - Responsibility.mp4`, opens fine in Rust; the Intel one is `RSK 00 - ...` in the VIDEO folder) and NOT confirmed that the mpv path was the cause of the skips (strong correlation, no measurement). Log lines to look for next show: `converted the sound of ... for the Rust engine` / `the Rust engine plays the converted copy`. Both specs bundle the module (lazy import). (e) The show was recorded in the ledger (19 decisions clean; `KFWEB-SHADOW:*` and `TRANSPORT-SHADOW:session` REGRESSED until a clean show with the fixes). Everything here is committed locally and NOT built or released (next build 1.0.3.9).
**2026-11-15 (end of day, LATEST): 1.0.3.8 IS RELEASED.** Order done: Rust DSP rebuilt (both libs were stale), arm64 build, Intel build, `tools/write_manifest.py 1.0.3.8`, commit `13ee505` ("Release v1.0.3.8"), tag `v1.0.3.8` pushed, draft release, both DMGs uploaded and size-checked (arm64 151,676,595 B sha256 `440f5475...`; x86_64 176,815,907 B sha256 `aa2fced8...`), published as latest, `main` pushed last (`379da61..13ee505`), both download URLs return 200. Memory note: next build is 1.0.3.9. **Intel kit:** `local-installs/intel-1.0.3.8` now holds the PUBLISHED Intel DMG (the old morning DMG was replaced; `.sha256` files updated) and a rebuilt universal `SingWS Shell.zip` (rebuilt with `rust/package_shell.sh`, includes the `LC_NUMERIC` null-bridge fix); zipped to `~/Desktop/intel-1.0.3.8-rebuilt.zip` (the older `~/Desktop/intel-1.0.3.8.zip` is stale). The kit README still calls this an unreleased test build: ignore that. **Operator runs on the Intel Mac tonight (2026-11-15 show):** `install_on_intel.sh <dmg>`, `check_launch.sh`, `karafun_web_preshow_check.sh`, optionally `check_python_free.sh <MP3+G song.zip>` after dropping the new Shell into /Applications, then queue a KaraFun song BEFORE the player signs in (held-song check), watch ticker over the picture, then `after_show.sh` and send the zip. **Next session:** grep the log for `KFWEB-SHADOW` (no `MISMATCH`, required decisions seen), `MISMATCH app auto-completed`, `signed out again after the reload`, `PHRASE-SHADOW`, `DRIVE-KEEPALIVE`; if clean, `python3 tools/gate_ledger.py add <log/zip> --label ...`. The release paragraph below that says "NOT built or released" and "commits not pushed" is superseded by this one.
**2026-11-15 (latest), at the operator's request:** (1) **KaraFun web player Rust twin, live and log-only**: `karafun_web_shadow.py`, `singws_kfweb_json` in `libsingws_dsp_ffi` (rebuilt for both archs with `rust/build_dsp.sh`, freshness check passes), `singws-karafun-svc/src/session.rs`, taps in `karafun_web.py` and `karafun_web_host.py`, setting `karafun_web_engine` (`shadow` default | `python` off | `rust` reserved, does not drive), report row `KFWEB-SHADOW` and ledger decisions `KFWEB-SHADOW:{svc_message,host_start,host_status,host_stall,host_finish}` (details in `RUST_APP_LOGIC_PLAN.md`, items 6 to 9 of "Update 2026-11-15"); `grep KFWEB-SHADOW` in the next show log: no `MISMATCH`, then add the show to the ledger. (2) **Both specs now bundle `phrase_shadow.py` and `karafun_web_shadow.py`** (`phrase_shadow` was missing: the first 1.0.3.8 build attempt would have lacked it). (3) **Full suite runs**: `SINGWS_TEST_PYTHON=$PWD/.venv/bin/python ./tools/run_tests.sh` (about 22 min; pytest comes from `~/.cache/singws-pytest`, never installed into `.venv`), 2479 passed + 97 in the four secondary modules; four old failures fixed (discbrand `Path.stem`, diagnostics text, song-identity test, migrate-shadow thread race). (4) **Drive keepalive tested** on a real mounted volume (see the plan); a really sleeping drive is still untested. (5) **Commits not pushed, 1.0.3.8 NOT built or released**: the first arm64 build attempt was stopped by the operator (clean `build/` and `dist/` before rebuilding); the Rust DSP and video libraries were rebuilt first (both were stale). Release order: arm64 build, Intel build (`SINGWS_NATIVE_PYTHON=.venv-build-arm64/bin/python SINGWS_BUILD_PYTHON=.venv-build-intel-rosetta/bin/python bash build_singws_mac_intel.sh`), `tools/write_manifest.py 1.0.3.8`, commit, tag, push the tag, `gh release create --draft`, upload, size check, publish, push `main` last. The Intel Mac test (held song, ticker over the picture, null-bridge fix) is still unconfirmed.

**1.0.3.7 (2026-11-14) - KaraFun black screen on the Intel show Mac: FOUND AND FIXED (operator confirmed picture in the audience window AND the host preview, transitions visible, a whole song plus seek played).** Root cause: KaraFun's playback engine (`KaraFunEngine.wasm`, a threaded SIMD WebAssembly worker) crashed with `RuntimeError: memory access out of bounds` about 45 ms after KaraFun logged "Restoring or initialising session" - it choked on the session saved in the display program's profile (`~/SingWS/KaraFun-Display`) on that Intel Mac. The same Chromium plays with an EMPTY profile; real Chrome on that Mac plays KaraFun fine; nothing about CPU features, trap handler, wasm tiers, threads, GPU path or single-process mattered (all tried with `local-installs/intel-1.0.3.7/karafun_engine_matrix.py`). **Fix (Python only, `karafun_web.py`):** `KaraFunWebService._reset_profile_after_engine_crash` - when the page's diag line carries that error, the profile folder is renamed to `KaraFun-Display.engine-crash-<time>` (only the newest such copy is kept; nothing else is deleted), the helper restarts from an empty profile and the saved login signs in again by itself (about a minute before the first song after a reset; a song queued in that window fails once). ONE reset per run, so no loop (test in `test_karafun_web.py`). Why the profile broke is NOT known (earlier failed runs are the suspect); watch the next Intel logs for `KaraFun's engine crashed on the saved profile` and tell the operator if it comes back.
**Also in 1.0.3.7:** (1) Earlier layers of the same black screen, both real: KaraFun's player runs on page animation frames and the page was throttled to 1 fps until a song had started - so frames now flow when play is sent (`_send_play` -> `_start_frames(show=False)`; idle rate `IDLE_FPS=10` in `cef_host.rs`) and the picture windows only go over the audience/preview windows once the song really starts (`_started` -> `_start_frames()`), because showing them earlier covered the singer transition (it "showed for a split second and disappeared" when the song then failed). (2) Diagnostics kept in: `karafun_bridge.js` `runDiag` (frames per second, GPU renderer, codecs, the page's last errors, KaraFun's player/media state) 3 s after ready and 12 s after play; the display program's stderr goes to `~/SingWS/logs/karafun_display_stderr.log` and the file `~/SingWS/karafun_trace` turns on Chromium's full logging; `after_show.sh` in the Intel test folder bundles it. (3) `SINGWS_KARAFUN_GPU=high` is the opt-in for forcing the AMD GPU (default OFF: Intel UHD via ANGLE Metal draws fine on MacBookPro15,1); `--gpu software` is a diagnostic only, never a fallback (operator: keep GPU). (4) Drive keepalive (commit fba04b1): an uncached 4 KB read of a random offset every 25 s per external volume holding library files (`keep_library_drives_awake`, `drive_keepalive_seconds`) so a sleeping USB drive stops freezing the GUI at song start; NOT yet tried on a real sleeping drive. (5) `tools/karafun_gpu_test.sh` (GPU test kit).
**Not verified / still open after 1.0.3.7:** Intel Mac saved-login sign-in after a relaunch sometimes takes 30-60 s or falls to the browser sign-in page; QR/effects inside the audience window are still hidden under the picture during a KaraFun song; stacking on a real TV / AirPlay not verified; James' Mac (KWJ) is still on 1.0.2.8; `test_discbrand_rs` fails (pre-existing). Test kit for the Intel Mac: `local-installs/intel-1.0.3.7/` (install_on_intel.sh, check_launch.sh, after_show.sh, karafun_engine_matrix.py).

**KaraFun now plays in `singws-karafun-display` (2026-11-13, operator: "like his", i.e. the approach of datkinson82/SingWS2 branch `karafun-cef`, `src/karafun_cef.rs`; re-released as 1.0.3.6 with the same number).** The old path (hidden headless Chrome / Chrome for Testing + JPEG screencast repainted by Qt) is GONE. New crate `rust/crates/singws-karafun-display` (`main.rs` = JSON-line protocol, native window; `cef_host.rs` = port of his CEF host): Chromium (CEF **150.0.14**, Rust crate `cef =150.2.1`) runs INSIDE the program, windowless; each frame is an IOSurface (GPU, no copy, no JPEG) set as the layer contents of a borderless native window. Same commands as the old helper (`play/pause/seek/key/tempo/volume/signin/login/top/audience/output/reload/screencast/quit`) plus `window {on,x,y,w,h,level,above}`, `refresh {rate}`, `stats`; subcommands `installed` (exit 0/3) and `get` (downloads the framework with JSON progress lines). Logs go to stderr (stdout is the protocol). **Limits (operator): page never above 720p (`limit_page`, `MAX_PAGE`, scale factor 1) and drawing never above 60 fps (`MAX_FPS`, even when the screen is 120 Hz); both unit-tested in `cef_host.rs`, and a live run asked for 1080p/120 Hz and got 59.8 fps.** **Why CEF 150 and not 156:** CEF 156's framework has `minos 13.0`; CEF 150's is **12.0**, so macOS 12.3+ works (Intel too). Do not bump the `cef` crate without re-checking `otool -l ... | grep minos` on the framework.
**Python side:** `karafun_web.py` now = `find_display_helper`, `display_installed`, `find_browser`, `ensure_browser(progress, allow_download)` (raises `BrowserMissing` unless the user agreed; runs `singws-karafun-display get`), `KaraFunWeb(profile, helper_path=)` with `window()/refresh()/stats()/output()`; profile folder is `~/SingWS/KaraFun-Display` (the Chrome profile's cookies are not readable by CEF: the saved login signs in again by itself). `karafun_web_host.py`: `_start_frames` asks for the 720p page, sends `refresh` (the screen's refresh), places the picture window over the audience window with `_place_picture` (global points; `_ns_window_number` = `[[view window] windowNumber]` so the picture sits DIRECTLY above SingWS's audience window and the ticker/QR windows stay above it; re-checked every 500 ms), `_stop_frames` hides it; a missing Chromium shows a Yes/No dialog (`_ask_for_browser`: about 125 MB from cef-builds.spotifycdn.com into `~/SingWS/KaraFun-Chromium`, once; "No" fails the song and is not asked again that session). **Sound:** the page moves its own audio to SingWS's AirPlay-safe output (`_route_sound` -> `app._safe_local_audio_output_name()` -> `output` command -> `singwsOutput` in `karafun_bridge.js`, `setSinkId` on audio elements and Web Audio contexts; device names are readable because of the Chromium switch `use-fake-ui-for-media-stream`; NEVER add `--use-fake-device-for-media-stream`: it replaces the real outputs with "Fake Audio Output"; entries named "default"/"communications" are skipped because they follow the macOS default that AirPlay takes over). **Two real bugs found while testing this and fixed:** the `output` command's field was called `name`, which collided with `command(name, ...)` (TypeError swallowed by `_route_sound`, so the routing had NEVER run); it is `device` now (regression tests `OutputCommandTests`); and closed AudioContexts stayed in the list and threw `setSinkId on a closed AudioContext` every 4 s, stopping later songs' contexts from being switched (per-item try/catch, closed ones dropped).
**Build:** `rust/build_karafun_display.sh` builds BOTH architectures (Intel cross-built from Apple Silicon works, min macOS <= 12.3 verified) into `native/singws_karafun_display/<arch>/` (program + `libEGL/libGLESv2/libvk_swiftshader.dylib` + `vk_swiftshader_icd.json`, which Chromium loads from BESIDE the program; without them the GPU process dies: "Failed to load libGLESv2.dylib"). It needs CEF's development files per architecture in `native/cef150-arm64` and `native/cef150-x64` (git-ignored; URLs and sha1s at the top of the script; unpack with `tar -xjf`; the script writes the `archive.json` marker the `cef-dll-sys` build step wants, because its own download of CEF's 10 MB index fails with "response body is larger than request limit"). The installer scripts call it (and now STOP if it fails) and both specs bundle the program and libraries. **Chromium inside an app bundle needs five helper bundles (found 2026-11-13, the first re-release showed a BLACK SCREEN):** outside a bundle Chromium starts its page/graphics processes from the program itself (`browser_subprocess_path`), but INSIDE `SingWS.app` it ignores that and launches `Frameworks/SingWS KaraFun Helper (Renderer).app/Contents/MacOS/SingWS KaraFun Helper (Renderer)` (and `(GPU)`, `(Plugin)`, `(Alerts)`, plain `Helper`); those did not exist (exit 127), the renderer never started and the log said only `Chromium's page stopped; loading it again` (code 1003). `tools/make_karafun_helpers.sh <app>` now makes the five (copies of the program, LSUIElement, graphics libraries linked from `Frameworks`) on the staged app before signing; both installer scripts call it; `test_karafun_helpers_script.py`. Debug aids added to the program: `SINGWS_CEF_TRACE=1` (verbose logs of every Chromium process on stderr), `SINGWS_CEF_SWITCHES="single-process,renderer-cmd-prefix=/path/wrap.sh"` (extra Chromium switches; `single-process` turned the silent renderer crash into a working page, `renderer-cmd-prefix` revealed the missing helper path). The pre-show script and `~/SingWS/KaraFun-Chromium/chromium.log` are the first places to look.
**Removed (nothing used them any more):** crate `singws-karafun-web` and `rust/build_karafun_web.sh` and `native/singws_karafun_web/`; `native/karafun_capture/*.dylib` (ScreenCaptureKit capture of the removed KaraFun Mac-app path); the Chrome-for-Testing/Chromium-snapshot download code, `tools/karafun_browser_parity.py` and `tools/karafun_frames_parity.py`; the `browser.rs` and `frames.rs` models in `singws-karafun-svc` (and their ops in its CLI and in `tools/mutate_karafun_svc.py`); the JPEG frame path, `_audience_size`, `FRAME_INTERVAL_MS`. Rust model `frames.rs`/`browser.rs` mutation stats in older notes below are history. `tools/karafun_web_preshow_check.sh` and `tools/karafun_web_probe.py` now check/run the display program.
**NOT done / NOT verified (read before a show):** (1) stacking of the picture window against the Qt ticker/QR/effects windows and a fullscreen audience screen (the code orders it directly above the audience window; nobody has seen it on a TV or with AirPlay screens); (2) the host PREVIEW pane (top right of the main window) now gets the same picture through a second window, id `preview`, placed over the pane and ordered directly above the MAIN window (`_place_preview`, hidden when the pane is on another tab / the main window is minimised; one GPU frame set as the contents of both windows, no copy; the main window is not re-checked while the app is in the background); ALSO covered by the picture: anything Qt paints inside the audience window or the preview pane during a KaraFun song (QR code, show-screen effects), because the pictures are windows ABOVE theirs (a transparent audience window with the picture underneath would fix it, not started); (3) the picture window ignores the mouse (a double-click on the picture reaches the Qt audience window beneath it instead; the old cover's drag-to-move is gone); (4) Intel hardware, macOS 12.x, and a real KaraFun song with sound on AirPlay; (5) the frame pacing/CPU numbers (59.8 fps, 0.7% late) are from a signed-out static page on Apple Silicon, not a playing song. First thing to send back from the next show: the log lines `[KARAFUN-WEB] player sound goes to:` and `audio output set to`, and `stats` pacing (`{"cmd":"stats"}`).
**Stacking lesson (2026-11-13, operator: "it showed for a second then went away"):** `orderWindow:relativeTo:` is a ONE-TIME stacking: the moment the operator clicks SingWS's main (or audience) window, macOS brings it in front of the picture window and the picture is hidden behind it (a screenshot of the picture window itself still showed the picture: use `screencapture -l <window number>` and a window list sorted front to back, `CGWindowListCopyWindowInfo`, to tell "black" from "covered"). So the host re-sends `order {id, above}` on EVERY focus change (`QGuiApplication.focusWindowChanged` / `applicationStateChanged`) and every 200 ms (`PICTURE_REPLACE_MS`); verified with the real main window: place above = in front, activate SingWS = behind, `order` = in front again. Also: **a KaraFun song must NOT open the audience window** (the operator's lives on the second screen; an earlier build called `toggle_karaoke_window`); with it hidden or minimised only the host preview picture shows.
**Audience window and black screen, fixed the same day (2026-11-13, found by the operator testing the installed app):** (a) black screen = the five helper bundles (above); (b) the picture first appeared loose over the main window because the audience window ("Karaoke Video Output", `video_window`) is not shown for a KaraFun song by itself: `_start_frames` now shows it (`toggle_karaoke_window`), `_audience_rect` returns None while it is hidden or minimised (the picture hides with it), and the picture follows it (re-placed every 500 ms). Operator confirmed with screenshots that the picture plays inside the window, fullscreen works and the ticker window stays on top.
**Same day, in this release:** waitlist Add button resolves the song on a worker thread (`_waitlist_add_request_async`; a sleeping external drive froze the GUI up to 8 s on 2026-11-11); `scan_shadow` skips libraries over 20,000 tracks (`scan_shadow_max_tracks`; it kept ~300 MB and started a 2 GB helper after a 133k-track scan); automatic update check at lowest thread priority; stall stack capture is ON for tenant `kwj` only (`stall_stack_capture_tenant_off` opts out; it crashed shows on 2026-08-09 and 2026-10-30, so turn it off first if his show crashes). `test_discbrand_rs` fails on a clean checkout too (not from this work). docs/verification screenshots can be rewritten by the test suite: do not commit them by accident.
**1.0.3.6 RE-RELEASED under the same version (2026-11-13, operator: "build and release using the same version number")**: the first 1.0.3.6 (published earlier the same day) still had the Chrome/JPEG path; the replacement assets carry the display program. Same version = no update prompt: anyone who installed the first 1.0.3.6 must download again. Tag `v1.0.3.6` was moved to the new release commit. **Re-released THREE times on 2026-11-13** (display program; helper bundles after the black screen; preview picture and stacking). **FINAL assets (tag at 874ad60):** arm64 `d616a172bd11...` (151,828,148 B), x86_64 `15f515cc716f...` (177,413,170 B); both re-downloaded and equal to `docs/release.json`; both DMGs verify, are strictly signed, carry the five helper bundles; the Intel program was also run from its signed installer under Rosetta with the Intel Chromium framework (ready in 10 s, 57.7 fps, no stop). Anything with another checksum is an older copy: download again. The operator tested arm64 on the dev Mac (picture in the audience window and fullscreen confirmed; the preview-pane picture and the re-stacking fix were released on the operator's instruction before being seen, and the operator then confirmed on the dev Mac (2026-11-13): "works perfectly". Still unseen: Intel hardware, macOS 12.x, a second screen / TV, AirPlay sound; if the preview is black again, read the stacking lesson above first).

**End-state direction (operator 2026-11-10): Rust only, no Python AND no Qt, eventually.** Written down in `docs/design/stage-e-no-python-no-qt.md`: measured Qt footprint (68k-line PyQt app, 50 files; the Rust shell is Qt Quick via cxx-qt, 19 QML pages / 3.7k lines), toolkit options (Slint, iced, egui, webview, native AppKit, wgpu), the recommended order (logic into UI-agnostic crates first, Qt Quick only as the interim UI, a toolkit spike before choosing, swap last) and decisions since: **Windows is a goal; the project will be open source** (so the toolkit must be cross-platform and GPL/permissive licences are fine); a webview UI CAN be Rust (Rust compiled to WebAssembly via Dioxus/Leptos/Tauri, drawn by WKWebView/WebView2) but it is not Rust at runtime; shortlist for the spike = Slint first, Dioxus/Tauri as the comparison. Nothing started.

**Rust migration queue (operator 2026-11-10: "we are in the middle of converting everything to Rust, add that to the process"):** the web player's Python (`karafun_web.py`, `karafun_web_host.py`, `karafun_credentials.py`, `karafun_top100.py`) is now in the migration process: plan `docs/design/stage-e-karafun-web-rust-plan.md` (milestones W1-W7: service state machine, song lifecycle, browser provisioning, Keychain through the Security framework keeping the `h:<hex>` format, Top 100, frames via the Rust shell, JS-vs-Rust matching parity), listed in `stage-e-no-python-gap.md` section 1.3b. NOT started. The Objective-C bridge retirement plan (`rust-only-video-bridge.md`) is the other queued Rust step.

**KaraFun web Rust port, W1 DONE (2026-11-10, branch `claude/karafun-web-rust-4a4a02`, offline only, nothing calls it, in no installer):** new crate `rust/crates/singws-karafun-svc` (lib + `--batch` JSON CLI, only dependency `serde_json`, already in the workspace) = the `KaraFunWebService` state machine (set-up states, progress %, the 4/60/120-status rules, saved login once, browser sign-in page once, reload once after a saved-login sign-in, 8 s settle, "Chrome stopped"/"player stopped" errors, stop/start resets) as `Machine::step(event, now) -> actions`. It never sees the password: it emits `ReadSavedLogin` and is told found / none / error(type name). Parity `tools/karafun_service_parity.py` runs the REAL Python class (fake player, fake thread, scripted monotonic clock and saved-login callable) against it: **12,000 scenarios IDENTICAL** (trace of every state set, log line, player command, saved-login read, forward; 121 declined = plan names that are floats/lists, whose Python spelling is not modelled); a broken constant (settle 7 s) is caught (29 differences). Test `test_karafun_service_rs.py`. Build: `CARGO_TARGET_DIR=~/.cache/singws-rust-target-karafun-svc cargo build --release --offline -p singws-karafun-svc` in `rust/` (note: `rust/Cargo.lock` was already stale from the removed `singws-karafun` crate; I added only the new crate's entry, do not let cargo's rewrite sneak into a commit). NOT done: mutation run of the crate; W2 (song lifecycle) not started; no shadow hook. Order from the plan still holds (W7, W5 before W1 was reversed here at the operator's request).

**KaraFun web Rust port, W2 + W3 DONE offline, mutation clean (2026-11-10..12, branch `claude/karafun-web-rust-4a4a02`, last commit after 18c08b1; nothing calls any of it, in no installer):** crate `rust/crates/singws-karafun-svc` now holds `lib.rs` (W1 service machine), `host.rs` (W2: the `KaraFunWebHost` song lifecycle as `Host::step(event, world, now) -> effects`: start gate, heard start, display clock/pause, end rules, never-started 60 s and recovery 150 s watchdog with up to 3 restarts, stray audio stop, seek clamp 8 s, key/tempo, finish) and `browser.rs` (W3: `ensure_browser` rules over a SCRIPTED world: newest complete Chrome for Testing folder, platform key, index parsing, https + the three Google hosts (urlparse hostname incl. userinfo/port/case), progress per 1 MiB chunk, Content-Length size check, unpack failure, program present, `--version` check; NO real download, `singws-http` is the planned transport). Parity tools against the REAL Python: `tools/karafun_service_parity.py` (12,000 identical), `tools/karafun_host_parity.py` (8,000+ identical; storm and zero-clock stories), `tools/karafun_browser_parity.py` (7,500 identical; declines = non-ASCII/odd URLs, string-valued numbers). Tests in `test_karafun_service_rs.py`. **Mutation `tools/mutate_karafun_svc.py` (scratch copy of the crate, oracle = Python run once; a mutant that declines where the original did not counts as killed): lib.rs + host.rs 278 mutants: 255 killed + 23 documented equivalent, 0 undocumented; browser.rs 86 mutants: 76 killed + 10 documented, 0 undocumented** (reasons are in the tool's NOTES; the equivalents are initial values overwritten before use, driver-contract defaults and a mutation inside a comment). Findings: Python `ensure_browser` raises `NotADirectoryError` if a plain FILE has the version's name; a version containing `/` or `..` would escape the browser folder (the Rust port declines such versions; Google's index is trusted but this is worth a guard in the Python); the shared mutation tool once reused a stale mutant build because copytree kept old mtimes (fixed). Lesson: a generator edit that silently does not apply (string replace on text that differs) leaves survivors that look like corpus gaps: grep for the new inputs. NOT done: W4 Keychain, W5 Top 100, W6 frames, W7 JS matching parity; no shadow hook; nothing driven.

**KaraFun web Rust port, W4 DONE offline (2026-11-12, same branch; nothing calls it):** `rust/crates/singws-karafun-svc/src/credentials.rs` = the saved KaraFun login rules of `karafun_credentials.py` (data `h:<hex of UTF-8>`, email trimmed and refused with `"` `\` CR LF, empty email/password refused, `save` replaces ONE account, delete one / delete all up to 5 passes, foreign/odd stored data read as None; `security -w` prints data with any control or non-ASCII byte as hex, so such data is None) with two backends: `tool` (drives `/usr/bin/security` exactly like the Python) and `keychain` (the Security framework, new macOS-only dependency `security-framework`, already in the lock). **KEY FINDING (measured): an item is readable without a prompt only by the program that created it.** A login saved by the Python app (through `security`) cannot be read by the Security framework from another program (errAuthFailed -25293 with prompts disabled, a dialog otherwise) and an item the framework creates makes `security -w` hang on a dialog. So while Python and Rust coexist use the `tool` backend; the native backend needs a one-time approval or a re-save of the login to take over an old item. Proof `tools/karafun_credentials_parity.py` against the REAL Python module: 1,565 cases IDENTICAL (round trips both directions through the tool backend, stored bytes, refused emails/passwords, replace-one, delete one/all, 40+ foreign stored values; the native backend round-trips on its own); it uses ONLY a `SingWS-TEST-<random>` service (the Rust test CLI refuses any other, including the real "SingWS KaraFun account"), made-up passwords that are never printed, and deletes every item it made (0 left). Mutation (pure rules in `credentials.rs`, oracle from the real Python): 25 mutants, 23 killed + 2 documented equivalent; the Keychain I/O wrappers are not mutated (checked by the parity run). W7 premise note: the Rust `pure.rs` accept/reject rule the plan names was DELETED with the Mac-app path, so W7 needs a Rust twin of the page script's `choose` first.

**KaraFun web Rust port, W7 DONE offline + two `ensure_browser` fixes (2026-11-12, same branch; nothing calls the Rust):** (1) `matching.rs` in `singws-karafun-svc` = the page script's matching rules (`words`, `stripQualifiers`, `titleKey`, `artistMatches`, `choose`, the search-term ladder). The oracle is the REAL JavaScript: `tools/karafun_match_oracle.js` cuts the block from `karafun_bridge.js`'s own text and runs it in Node; `tools/karafun_match_parity.py`: **20,000 requests IDENTICAL, repeated over seeds** (qualifier brackets, "&"/"and", accents, curly apostrophes, CJK, Cyrillic, Greek, Turkish İ, ligatures, full-width, astral letters, combining marks, NBSP/BOM/NEL, JS-vs-Rust whitespace sets). Unicode: new dependency `unicode-normalization` (NFKD; already in the lock) and `match_tables.rs`, GENERATED from Node by `tools/gen_match_tables.js` (the `\p{L}\p{N}` ranges; no regex crate). Mutation: 47 mutants, 45 killed + 2 documented equivalent. Note: the Rust `pure.rs` accept/reject rule the plan named was deleted with the Mac-app path, so this is a fresh twin, not a comparison with an old one. (2) At the operator's "fix both" I fixed the two `ensure_browser` findings in `karafun_web.py`: a version that is not a plain name (`[0-9A-Za-z][0-9A-Za-z._-]*`, no `..`) is refused before anything is created (it could escape the browser folder), and a plain FILE with the version's name is removed instead of failing the install; tests in `test_karafun_web.py`, the Rust browser rules and parity follow. These two are the only edits to Python app code in this port.

**KaraFun web Rust port, FINAL STATUS W1-W7 (2026-11-12; branch `claude/karafun-web-rust-4a4a02`; everything offline, NOTHING calls it, in no installer):** one crate `rust/crates/singws-karafun-svc` with `lib.rs` (W1), `host.rs` (W2), `browser.rs` (W3), `credentials.rs` (W4), `top100.rs` (W5: state file, 20 h rule, exact upload request/body, how every answer is read, the chart-read loop; the "under 20 songs" refusal is the SERVER's), `frames.rs` (W6 offline part: newest frame only, skip undecodable, what start/stop do), `matching.rs` (W7). Each is proven against its real oracle (Python module, or the real JavaScript in Node) by `tools/karafun_*_parity.py` and mutation-tested by `tools/mutate_karafun_svc.py`: **0 undocumented survivors in all seven modules** (top100.rs 115 mutants, frames.rs 17, all others as listed above). Full table, what still must be wired, and the safe SHADOW-FIRST order are in `docs/design/stage-e-karafun-web-rust-plan.md` ("Final status of the port"). NOT done: the runtime (I/O owner), the real download, W6 painting on a real screen, any shadow hook, Intel/TV rehearsal. Keychain hand-over finding: use the `tool` backend while Python coexists. The usage limit was reached at the very end; the final commit contains the plan doc, this entry and the tools.
## TO DO ON THE INTEL MAC before/for tonight's test (operator 2026-11-12): convert the background loops to H.264

The `VJ Loops` Photo-JPEG `.mov` files cost a lot of CPU to decode (software decode; measured: bound by the 70-93 Mbit data rate, half-resolution decode does not help). H.264 copies cut decoder work ~80% on the Apple Silicon dev Mac and looked identical. The loops live on the Intel Mac, not the dev Mac, so run this THERE, when no show is running (it runs at the lowest priority with one thread, originals are never touched):

    tools/convert_bg_loops.sh --dry-run "/path/to/VJ Loops"     # list what it would do
    tools/convert_bg_loops.sh "/path/to/VJ Loops"               # writes "/path/to/VJ Loops H264"

Then point Settings > Background Video at the new "VJ Loops H264" folder; going back is one setting. Needs ffmpeg (`brew install ffmpeg`). Script: `tools/convert_bg_loops.sh` (uncommitted, tested only on a 5 s clip and a dry run; not seen on screen, full conversion time not measured). Look at a converted loop on screen before the show.
Also pending from the same session (source only, uncommitted, NOT in any build): KaraFun paint timer 33 -> 16 ms (`FRAME_INTERVAL_MS`, karafun_web_host.py) for 60 fps, and the `beta.wskar.com` fallbacks in 0.2.18.1.py changed to `https://wskar.com`; both need a build and an on-screen check (a song playing) before the show.

## STATE 2026-11-10 (video bridge steps 1-2, branch claude/retire-objc-bridge-e1b66e, NOT built/installed/published, UNLAUNCHED)
`docs/design/rust-only-video-bridge.md` steps 1 and 2 only. (1) `SINGWS_VIDEO_BRIDGE` now defaults to rust (`mpv_playback_iina._open_bridge_library` and the launch hook); a saved `video_bridge: "objc"` is migrated to "rust" at launch (`[VIDEO-BRIDGE] saved video_bridge=objc migrated to rust`); any use of the Objective-C fallback logs `[VIDEO-BRIDGE] ERROR ...` and calls `set_operator_notifier` -> `_show_video_bridge_notice` (status line + non-modal message box). (2) New setting `video_bridge_fallback` (default True); False (env `SINGWS_VIDEO_BRIDGE_FALLBACK=0`) = retry creating the core once, then `loadSingWSMedia` fails with a "No picture" error and the operator is told; no switch. Tests in `test_video_bridge_selection.py` (11; incl. a forced failure with the real Rust dylib and a bad `SINGWS_LIBMPV`). LAUNCHED from source 2026-11-10 (scratch home, cocoa): default path logs `using the Rust video bridge`; forced failure (fallback off + bad SINGWS_LIBMPV) shows the warning box on the host window (screenshot seen). Fixed two bugs found: the notice code used a nonexistent `status_label` (message never showed) and `_load_mpv_playback_backend` required the Objective-C dylib even in Rust mode. Sound-only continuation now built (`VoiceOnlyClock` in `mpv_karaoke_transport.py`: when the picture fails twice in Rust-only mode and the Rust voice is attached, the voice becomes the clock; seen in a source launch: voice position advanced 2.9 s in 3 s, 20 s duration; not listened to). Without the Rust voice (`karaoke_audio_engine` mpv) a failed picture still raises. Was NOT done: audio-only continuation (a failed load raises to the song-start error path; the sound-without-picture case is NOT implemented, decide with the operator), Settings checkbox, Qt-using suites not run here (no signed plugin copy). The notifier hops threads with `QTimer.singleShot`, fine from the GUI thread (song loads) but unverified from a worker thread. Steps 3-4 untouched.

## STATE 2026-11-10 (night): THE KARAFUN MAC-APP PATH IS REMOVED; the web player is the only way (**1.0.3.4 PUBLISHED on GitHub as Latest, main 97d1e8d; arm64 DMG `1c0b2582...` installed here, backup `/Applications/SingWS-1.0.3.3-pre-1.0.3.4-20261109.app`; x86_64 `543ff84f...` in `local-installs/intel-1.0.3.4`; the full suite ran 2516 passed with 3 old-path test failures that were then fixed and re-run in isolation, the whole suite was NOT re-run after those three fixes**; version 1.0.3.4, operator: "completely get rid of the old way ... i dont care theres no fallback")

**Removed:** about 3,800 lines of `0.2.18.1.py` (72 methods: the search/launch automation `_automate_karafun_search_and_play`, the completion monitor, all AppleScript builders and runner, the show-screen hand-off and restore, the ScreenCaptureKit preview capture, the companion dialog, key/tempo and seek by menu clicks, accessibility/Apple-events prompts) plus the module-level preview/geometry helpers; Python modules `karafun_capture.py`, `karafun_fullscreen.py` and the four `karafun_*_shadow.py`; `native/karafun_capture`; the Rust crate `singws-karafun` and `rust/build_karafun.sh`; ~30 parity/mutation/replay tools; ~35 test files; the screen-recording and Apple-events permission texts (Info.plist, installer note); the settings `karafun_web_player`, `karafun_auto_queue_enabled`, `karafun_open_automatically`, `karafun_manage_show_screen`, `karafun_dual_renderer_capture`, audio-output-follow, host link and auto-submit options (all popped from saved profiles at launch). **Kept (the player or shared code uses them):** `_start_external_karafun_playback` (web only now), `_finish_external_karafun_playback`, the query ladder `_karafun_search_queries_for_entry`, status/duration/key-tempo display helpers, `_reassert_show_window_surface` (the audience-window re-raise also used on every show-window open: it was nearly deleted by mistake), manual KaraFun references (played by title and artist with id 0), the Top 100, saved login, `normalize_karafun_duration_seconds`. Settings > KaraFun now has one "KaraFun player" card (status, set-up/sign-in, saved login) and a Requests card (Top 100 sender, catalog search).
**Also fixed tonight:** the "played too quickly" failure (page playing but the app never saw it start: black screen, no music fade, stuck): a moving position counts as playing, a sounding song is never failed, stray audio is stopped, KaraFun's own queue can no longer autostart, a dead player browser is restarted and the song resumed at its position (up to 3 times), the player uses ONLY its own Chrome for Testing (never the installed Chrome).
**KNOWN GAP (decide with the operator):** the old path pinned KaraFun's audio to SingWS's saved output device (`karafun_audio_output_*`). The web player plays through the SYSTEM DEFAULT output (Chrome has no per-app device flag). A venue whose speakers are not the macOS default output needs either the default set in Sound settings or an `AudioContext.setSinkId` hook in the page script (not built). **Also still true:** Intel has never run the web player (Rosetta only); the real TV has not been rehearsed; the operator must re-save the KaraFun login (a test run wiped it earlier).

## STATE 2026-11-10 (newest, read first): 1.0.3.3 PUBLISHED (GitHub Latest, main d230dca; arm64 DMG `1c5f3eb2...` INSTALLED here, backup `/Applications/SingWS-1.0.3.2-pre-1.0.3.3-20261109.app`; x86_64 DMG `f0042eb0...` in `local-installs/intel-1.0.3.3`)

Contains everything in the two sections below plus: **(1) song matching with the app's OWN search rules** (`karafun_bridge.js` `choose`: the query ladder from `_karafun_search_queries_for_entry`, qualifiers like "(live)" ignored, artist confirmation, unique-title fallback; the failing case was "Amor de cana (live)" not matching "Amor de cana"); **(2) a song that ends by itself now stops the picture stream and calls `_show_idle_background_after_karaoke(reason="karafun_web_end")`** (`on_finish` used to return early because `_complete` clears `asked` first); **(3) SingWS's own Chrome for Testing is preferred over the installed Chrome** (`ensure_browser`; a separate app identity, background-only, so nothing done in the everyday Chrome can reach it; the installed Chrome is only the fallback when the download is impossible); **(4) KEYCHAIN BUG FIXED: a full test run wiped the operator's real saved KaraFun login** (`save()` called a no-argument `delete()` and the tests used the real service name). The operator MUST re-save the login (`python3 tools/karafun_web_save_login.py`); tests now patch `SERVICE` to a test-only name. Full suite 2777 passed, 53 skipped. NOT verified: the slideshow returning on screen after a web song (logic and tests only), the real TV, Intel hardware (Rosetta only), a real upload of the Top 100 from the app after the operator flips the dashboard switch (the list was already on the server).

## STATE 2026-11-09 (night): Top 100 ideas on the request page + web player fixes; server DEPLOYED, app REBUILT and INSTALLED (arm64 here), Intel in `local-installs/intel-1.0.3.2-top100`

**Released 1.0.3.2 (GitHub, Latest, 2026-11-09)** = the build before these fixes; its web player (off by default) has the post-login search bug below. Everything in this section is committed locally (app 6814a81 and earlier; server c7eb98c), NOT in a release.
**Web player fixes:** after a saved-login sign-in the page's search answers nothing until the page is reloaded once (found by testing a fresh profile): `KaraFunWebService` now reloads once after that sign-in and calls the player ready when it is signed in again (statuses ignored for 8 s after the reload); the page script retries an empty search 3 times; the browser "Add a TV" fallback waits 30 s longer; the host waits up to 60 s for a song to start.
**Top 100 ideas (request page).** Source: KaraFun Discover > Top > "Top US" (chart id 7, 100 songs; same as the operator's singws.com example). KaraFun blocks plain downloads (bot check) and serves the chart only to a real browser, so the Mac reads it: `karafun_top100.py` + the helper command `top` (`singwsTop` in `karafun_bridge.js`: opens `/discover/tops/7`, scrolls the list until all rows load, no sign-in needed; 100 songs in ~11 s) -> `POST /api/v1/top100_sync.php?user=<venue>` (venue API key in `X-API-Key`, JSON `{source, songs:[{title,artist,seconds}]}`; refuses under 20 songs so a half-read chart never replaces a good one) -> `tenants/<user>/top100.json`. App setting `karafun_top100_sync` (DEFAULT OFF, Settings > KaraFun > Requests): hourly check, at most one send per 20 h (`~/SingWS/karafun_top100_state.json`), log tag `[KARAFUN-TOP100]`. Server: `top100.inc.php`, `top100.php` (JSON for the page; 404 `disabled` unless the venue switch `show_top100` is on, set in the dashboard under the Catalog options), `index.php` (menu item "Top 100 ideas" next to Karaoke Roulette + overlay; a tap calls the existing `openSheet`, so the normal request/location/token logic applies; a song matched in the KaraFun catalog is posted as `kf_<id>` with source `karafun` when the venue includes KaraFun songs), `dashboard.php` (checkbox), `tools/test_top100.php`. **Deployed to wskar.com 2026-11-10 02:55 UTC** (index.php and dashboard.php were byte-equal to the pre-change commit first; hashes verified; undo: `ssh -i ~/.ssh/id_ed25519_wskar root@74.208.174.180 bash /root/singws-chat-deploy/top100-20261110T025523Z/rollback.sh`). The server repo's commit is NOT pushed. Verified live: pages 200, `top100.php?user=wsk` = disabled, sync without a key = 401, config.inc blocked. NOT verified: a real upload to wskar.com (needs the app setting on + the dashboard switch), a real phone, and the Intel Mac.
**Builds:** arm64 DMG sha256 `43b28e82...` installed here 2026-11-09 (backup `/Applications/SingWS-1.0.3.2-pre-top100-20261109.app`); x86_64 DMG `3296bbb8...` in `local-installs/intel-1.0.3.2-top100` (hdiutil valid, strict signature, x86_64, Rosetta scratch launch clean; never on real Intel). The spec lists now include `karafun_web`, `karafun_web_host`, `karafun_credentials`, `karafun_top100` (verified inside the frozen app).

## STATE 2026-11-09 (newest, read first): KaraFun WEB PLAYER in SingWS 1.0 (setting `karafun_web_player`, DEFAULT OFF; local commits only, NOT pushed; arm64 BUILT and INSTALLED here 2026-11-09 18:04, label still 1.0.3.2, DMG sha256 `927e9841...`, backup `/Applications/SingWS-1.0.3.2-pre-webplayer-20261109.app`; Intel built too: x86_64 DMG sha256 `cf248e53...` in `local-installs/intel-1.0.3.2-webplayer` (README with the rehearsal steps), verified here: hdiutil valid, strict signature, x86_64, helper x86_64 signed, Rosetta scratch launches clean, never run on real Intel)

**What it is.** KaraFun songs can play through KaraFun's web player (karafun.com/web) in a windowless Google Chrome driven by a Rust helper, instead of automating the KaraFun Mac app. Copied from the friend's SingWS2 (`datkinson82/SingWS2`, branch `karafun-mac`, `src/karafun_chrome.rs` + `karafun_bridge.js`): headless Chrome over its DevTools pipe (`--remote-debugging-pipe`), a page script that calls KaraFun's own Pinia stores, JPEG `Page.startScreencast` frames. The page script `karafun_bridge.js` is COMPILED INTO the helper (`include_str!`): changing it needs a rebuild (`rust/build_karafun_web.sh`, then both installers). KaraFun has not approved this and can change its site at any time.
**Pieces.** `rust/crates/singws-karafun-web` (helper `singws-karafun-web`; commands play/pause/resume/stop/seek/key/tempo/volume/signin/signout/login/audience/screencast/reload/quit; bundled by both specs, git-ignored under `native/singws_karafun_web/<arch>/`, built by `rust/build_karafun_web.sh` which both build scripts call), `karafun_web.py` (client, `ensure_browser` = installed Chrome else Chrome for Testing downloaded once into `~/SingWS` with progress and a host/size/`--version` check, `KaraFunWebService`), `karafun_web_host.py` (`KaraFunWebHost`: start, follow status, controls, song end, frames to the audience and preview via the existing `set_karaoke_frame` path), `karafun_credentials.py` (Keychain), hooks in `0.2.18.1.py` (DEFAULTS, start path branch `web_playback`, `_toggle_karafun_playback`/`_karafun_seek_to`/`_karafun_apply_key_tempo` use `getattr(self, "_karafun_web_active", ...)`, `_finish_external_karafun_playback`, shutdown, startup timer, Settings card). `_automate_karafun_search_and_play` is UNTOUCHED (the Rust parity harnesses read it by AST; a source test guards it).
**Verified (offline and live, real KaraFun Pro account).** Real app from source in a scratch profile with the setting on: NOFX Linoleum started from the queue (waits for the player to log itself in, ~25 s after launch), full 130 s track, picture on the audience screen (seen), key/tempo applied, pause/resume, seek, natural end completed once and the rotation advanced, no tracebacks. Picture is captured at 1920x1080 JPEG q92 (it was the window size at q80 and looked pixelated). Saved login: a fresh profile signed itself in as Pro ~33 s after launch from the Keychain.
**Findings to remember.** (1) KaraFun's web ids differ from the catalogue ids SingWS uses (Linoleum 58970 vs kf_3241559): the page script falls back to artist+title matching and reports the ASKED id to the host. (2) KaraFun's `auth.login` takes `{login, password}` (not `email`). (3) The profile (`~/SingWS/Chrome-KaraFun`) signs itself in ~20 s after the page starts; the sign-in is only acted on after 30 s signed out (saved login first, then the browser "Add a TV" page once). (4) Chrome must exit gracefully (`Drop` waits up to 5 s, Python waits 10 s) or the session cookies are lost; a kill/crash means the saved login signs it in again. (5) The Connect page ("Unable to find device for code ...") in the user's browser is a harmless leftover of a finished sign-in attempt.
**Saved login.** Email in settings (`karafun_web_email`), password ONLY in the macOS Keychain (service "SingWS KaraFun account", stored as `h:<hex>` because `security -w` prints non-ASCII as hex; passed on stdin via `security -i`, never in argv). Settings > KaraFun has the fields; `python3 tools/karafun_web_save_login.py` saves it from Terminal with a hidden prompt (`--forget` removes it). The helper never logs the password and redacts malformed commands.
**NOT done / untested.** The real TV and the real audience window (only the scratch app window and a saved frame were seen); a song at the venue; Intel hardware (the Intel helper builds and signs but has never run); a full-show soak; Intel build and the packaged app on a real show (the arm64 packaged app was launched on a scratch profile: helper found, Chrome driven, clean shutdown; full suite 2758 passed, 53 skipped); the FREE-plan 27 s preview happens when signed out (the host then waits 60 s and fails with the sign-in message). Probe: `tools/karafun_web_probe.py --profile ~/SingWS/Chrome-KaraFun --play 3241559 "NOFX Linoleum" --seconds 60` (`--signin`, `--screencast`).

## STATE 2026-11-08 (late night; newest, read first)

**INTEL SHOW 2026-11-08 on the REBUILT 1.0.3.2 (21:17 to 01:49, 42 songs; zip `~/Downloads/singws-show-20261109-0149.zip`; the 21:09 launch was the old build): CLEAN, ledger entry added (`show 2026-11-08 intel 1.0.3.2 rebuild (queue driver dry_run)`, 55 of 56 decisions have a clean show; only the KaraFun watchdog drive has none).** Operator: no dead air or anything, music came in at the right time after songs. 8 PASS, 0 FAIL: no traceback/freeze/error, transport drives karafun_end 6 + media_end 35 with 0 disagreements, 17 fades from a verified end, 18 fallback pre-starts (median 4.9 s), -40 dB floor, 4 automatic KaraFun starts all succeeded, memory 1583 -> 3343 MB, 10 other shadows clean incl. the new `KARAFUN-BUILDER-SHADOW` (first check clean). The queue-state shadow/driver (`driver=dry_run`) compared NOTHING again (no driver lines), so `apply` is still unjustified; the CDG seek guard and the watchdog drive did not fire. The readiness folder in the zip is the old stale Intel run (song steps fail: no song zip), so the Python-free road is still unproven.

**REBUILT AND INSTALLED 2026-11-08 ~20:30 (label stays 1.0.3.2; not published):** arm64 installed here from the DMG (sha256 `c84ba9c3...`, backup `/Applications/SingWS-1.0.3.2-pre-rebuild-20261108.app`); x86_64 DMG `ecfb049f...` is in `local-installs/intel-1.0.3.2-rebuild` (README, scripts, Shell zip; the operator carries it to the Intel Mac). Both: hdiutil valid, strict signature, version, arch, scratch launches clean (Intel under Rosetta only), `QUEUE-STATE-SHADOW enabled ... driver=dry_run`. Contains everything committed through bdf83d9: queue-state driver dry_run, Apple TV guard fix, builder shadow, settings.set group 4. After the show: `grep "QUEUE-STATE-SHADOW\|KARAFUN-BUILDER-SHADOW\|MISMATCH"`. The tracked mpv bridge dylibs under native/mpv_runtime/artifacts show as modified (rebuilt by the build; not committed).

**Live KaraFun worker run DONE (dev Mac, real KaraFun, NOFX / Linoleum, 2:10).** `singws-karafun-live run <artist> <title>` (feature `live`; `worker::run_live`) runs the WHOLE proven worker (intake, setup, ladder, prelude, flow, finish) with every question answered by the real KaraFun through `singws-mac` instead of a scripted answer; sleeps really sleep and the clock follows the wall clock (`World.live`/`t0` in `flow.rs`, None in every parity run: worker parity re-run after the change, 4000 scenarios IDENTICAL). Result with `SINGWS_LIVE_FAST=0` (the verified-start path): search found the song at query 1, the Accessibility double-click only SELECTED the row (state stayed IDLE, as the app's own comment says), the worker's native-double-click retry started it (`playback verify attempt=2 state='PLAYING'`), `search, queue, and play succeeded`, no declines, no order errors. Two earlier attempts failed because my live stand-in lacked what the app does: the Play press needs a real mouse click at the point the script returns (`tools/native_click.py`, same CGEvent calls as `_macos_native_mouse_click`) and the native double-click retry is an app-side call. NOT covered live: the fast-start path (`SINGWS_LIVE_FAST` unset), the managed show-screen hand-off and capture (need the app and the TV), key/tempo adjustment, the audio-route guard (answered "not checked"), and a song to its natural end under the Rust monitor (an earlier `play` command, which skipped the real start flow, showed the monitor reading ENDED then PLAYING correctly on live KaraFun). Nothing is installed or drives the app.

**Queue-state driver now defaults to `dry_run`** (was off; operator decision): with the shadow on (default) it logs `QUEUE-STATE-SHADOW` driver lines naming the stale local copies of host-removed requests it WOULD remove and removes nothing. `apply` stays a manual setting until a real show's dry_run lines have been read. In no installer yet (1.0.3.2 has the older `off` default / no driver).

**Mutation loose ends closed (documented in `tools/mutate_rust_file.py` NOTES; `equivalent:` reasons for cdg_visual and loudcache were reached by reading the code, not proved; `GAP:` ones say what the corpus lacks):** CD+G/MP4 visual 13 survivors (12 equivalent, #93 killed by hand with a sharper unit test: the tool's own re-run still reported it, probably a stale same-second cargo build), loudcache 9 survivors (equivalent), tail silence 18 survivors after new unit tests (6 equivalent, 12 GAPs that need exactly-tied floats or hand-built percentile cases), dupes: see the next paragraph. The tail test corpus now reaches the adaptive hiss branch (one steady hiss floor per file); parity still IDENTICAL on 3000 cases. LESSON: a mutant that makes the program loop forever hangs `mutate_rust_file.py` (no timeout): the dupes run sat 2.5 h on `n == 0` -> `n == 1` in the SHA read loop until the Rust child was killed by hand; `/private/tmp/claude-501/hangguard.sh` now kills any `singws-scan-cli` older than 4 minutes.

## STATE 2026-11-08 (evening; newest, read first)

**The WHOLE KaraFun worker now has a Rust twin and a real-method oracle.** (1) `rust/crates/singws-karafun/src/worker.rs` chains the proven stretches (intake, setup, ladder, prelude, flow, finish) on ONE world (one scripted answer list, one clock, one entry, one counted session) with the REAL nested closures (once-only BGM fade and early hand-off, the watcher thread, the native double-click, the learn-native rule; `helpers.rs` now holds them on shared `World` state: `bgm_scheduled`, `handoff_scheduled`, `event_flag`, `native`, `session_restored`). `World::unified` switches the per-stretch stubs to whole-method behaviour (counted session reads, `_run_session_script` checks the session before and after, UI thread inline). (2) `tools/karafun_worker_replay.py` runs the REAL `_automate_karafun_search_and_play` (read by AST, compiled unchanged, with its real closures, inline threads, one scripted world; UI-thread and thread exceptions are swallowed as in the app) and `tools/karafun_worker_parity.py` compares it with `worker.rs`: **4000 scenarios IDENTICAL** (return value, entry, every call, log line, sleep, final clock; ~700 reach a queued song, plus stubborn-menu and slow-menu modes for the retry, learn-native and give-up paths). Test: `test_karafun_worker_rs.py`. (3) `tools/karafun_chain_parity.py`: intake, setup, prelude, flow, finish run in order on one entry on both sides, 3000 seeds identical (`test_karafun_chain_rs.py`). (4) Mutation: prelude/setup/finish/intake (249 mutants) triaged: 9 killed with new scenarios, 17 documented equivalent; `helpers.rs` 8 documented; the `methods.rs` L195 gap is equivalent (Rust never parses a non-ASCII digit, the failure branch declines the same). A mutation run over `worker.rs` and `helpers.rs` (166 mutants) was started at the end of the day: log `/private/tmp/claude-501/mutkf19.log` (NOT triaged); NOTE indices shift whenever a Rust file changes, recompute with `mk.generate`. (5) Full suite 2026-11-08 (explicit `test_*.py`, minus `test_dbw_parity`): **2687 passed, 53 skipped**; the first two attempts of the day never ran because the file list was malformed (zsh does not split an unquoted variable: use a script file such as the one in /private/tmp/claude-501/runsuite.sh). (6) The full song-end mutation re-run (507 mutants) was started at about 14:50: log `/private/tmp/claude-501/mutse2.log`; its summary line gives the confirmed numbers replacing the computed 385/67/35/32. Everything is committed on local `main` and NOT pushed; nothing is in an installer.

**Later the same evening (2026-11-08):** (a) **Song-end mutation CONFIRMED (507 mutants, full run): 386 killed, 66 survivors (36 documented equivalent, 30 open GAPs), 55 do not compile, 0 undocumented** (the computed 385/67/35/32 was within one). (b) **`settings.set` group 4** (committed): `karaoke_normalize_enabled` and `daw_singer_screen_preview_enabled`, each running the one apply hook the Settings dialog runs; Python schema, Rust validator and `docs/design/settings_set_cases.json` in step, 6 new mutants all killed. The rest of the Settings dialog is deliberately NOT remote: every other key either restyles a live window, runs a multi-step apply, or is a secret/path/URL. (c) **Library scan QUICK update ported** (`rust/crates/singws-scan/src/quick.rs`, committed): folder signatures, one stat per cached file, reuse of unchanged tracks, old order kept with new files sorted by normalized name, `trust_cached_identity` in the dedupe, `tracks_baseline_ns` (the age of tracks.json) as request data; `tools/scan_parity.py --quick-cases N` builds a library, changes the disk (replaced, touched, removed, renamed, moved, added files and folders), and compares the app's own quick scan with the Rust one: **600 cases identical** (0 declined, 0 raised; 1186 tracks changed, 2651 reused). `scan_shadow.py` no longer skips quick updates (it sends the baseline). A mutation run of `quick.rs` (`tools/mutate_scan_quick.py`, 102 mutants, log `/private/tmp/claude-501/mutsq1.log`) was started; it rewrites `quick.rs` IN PLACE and restores it at the end: do not commit the scan crate while it runs. (d) **Not built, on purpose:** the queue-state DRIVER (it would change the show-critical reconcile and its shadow has never compared anything in a real show) and the live KaraFun runner (needs live KaraFun on a free screen). The display layout IS mutation-tested (`tools/mutate_display.py`, 394 mutants, 0 survivors); an older note saying otherwise was wrong.

**Later still (2026-11-08 night), all offline Rust ports, each checked against the app's own Python and NOT driving anything:** (1) `singws-loudcache` (new crate): the loudness cache rules (`_loudness_gain_from_lufs`, `loudness_info_cached`, `loudness_gain_db_cached`, `loudness_failed_cached`, the failure record, and the cache + checkpoint replay), `tools/loudcache_parity.py`, 4000 cases identical (a finding: LLVM rewrites `10f64.powf(x)` to `exp10`, which differs from Python's `**` by one ulp; `black_box` on the base fixes it: look for this in any other port that compares `10 ** (x / 20)` exactly). (2) `singws-cdg` `visual.rs`: `analyze_cdg_visual_bytes` and `analyze_video_tail_samples` (the CD+G and MP4 "provably dead tail" rules the song end relies on), `tools/cdg_visual_parity.py`, 3000 + 3000 cases identical. (3) `singws-scan` `dupes.rs`: the duplicate-song audit (own SHA-256, no new dependency), `tools/dupes_parity.py`, 600 libraries of real temp ZIPs identical. (4) `singws-analysis` `tail.rs`: the numpy cores of `detect_lead_silence`, `detect_trailing_silence` (adaptive hiss rule) and `audible_through_end`, `tools/tail_silence_parity.py`, 3000 synthetic programmes identical. The tempo/beat/section DSP in `phrase_detect.py` (waveform editor only) is NOT ported: it is tolerance-based numeric work for a UI feature; decide whether to port or retire it. (5) `singws-wire`: multipart/form-data uploads (songbook, support logs, chat pictures) byte for byte like requests 2.34 + urllib3 2.7 (`tools/wire_multipart_parity.py`, 1692 identical; names urllib3 escapes are declined; the app's bundled urllib3 version must match when this is ever wired). (6) Machine-facing KaraFun decisions (`machine.rs`): verified duration, Apple-events check, audio-route guard, app launch and AppleScript runner, 6000 identical; **fixed a real bug there: the audio-route guard listed "apple tv" but compared it with a name whose spaces were removed, so an Apple TV route was never refused (now "appletv", in Python and Rust; in no installer yet).** (7) Full suite 2026-11-08 night: 2699 passed, 53 skipped, 1 failed (`test_rust_video_bridge ... destroyed_player`), which passes alone (a timing flake under the CPU load of three background mutation runs). The BGM scheduler already has its proof (`singws-bgm-policy`, no open gaps); nothing more to code there without a clean show. Mutation runs of the four new modules were queued in `/private/tmp/claude-501/runmut.sh` (log `/private/tmp/claude-501/mutall.log`): they rewrite the source files in place, so do not edit `visual.rs`, `singws-loudcache/src/lib.rs`, `tail.rs` or `dupes.rs` while they run.

**And three more small ports (same night, same method):** `singws-discbrand` (the disc / brand rules: aliases, canonical brand, priority lists, which disc version a request gets, the picker list, the library scan report; `tools/discbrand_parity.py`, 5962 identical), and in `singws-misc`: `LocationFixCollector` (`tools/locfix_parity.py`, 5000 identical) plus the audio output priority, the tombstone artist/title rule, the next-active-song rule and the request timestamp rule (ISO times WITH an offset only; naive times and other spellings are declined because they depend on the time zone or on Python's looser parser) (`tools/misc_rules_parity.py`, 5600 identical). The queue-state DRIVER and the live KaraFun runner are still deliberately not built.

**Operator decisions 2026-11-08 night and what was built for them:** (1) *Waveform editor analysis: "rebuild it in Rust"* -> `rust/crates/singws-phrase` (FFT for any length, peaks, RMS envelope, suggested start, tempo and beat grid, structural sections with scipy-style `find_peaks`, mel/chroma/DCT features, Foote novelty). numpy 2.x runs these FFTs in float32, so the proof is a TOLERANCE one (`tools/phrase_parity.py`: BPM within 0.05, beat phase within 0.02 s, sections within 0.26 s and equal labels, peaks and the moving average exact): about 99.6% agreement on synthetic songs (the misses are `suggest_start` answering 0.0 versus None at the one-hop boundary). Nothing calls it; the waveform editor is still Python. (2) *Queue-state driver: "go ahead and do it just in case"* -> `queue_state_shadow.py`, setting `queue_state_driver` (**default "off"**, "dry_run", "apply"), requires the shadow to be on. It is deliberately NARROW: when a checked reconcile mismatches, the only thing it may do is remove stale LOCAL copies of requests the HOST removed (tombstoned or in the removed set) that the Rust queue rules do not keep, through the host's own `shell_queue_remove_song`, scheduled on the UI thread, re-checked there, never the song that is playing, at most 5 per check. It never adds, reorders or edits (the Rust model carries no titles/paths/timestamps, so adopting its queue wholesale would lose data). `dry_run` logs `[QUEUE-STATE-DRIVER]`-style lines under the `QUEUE-STATE-SHADOW` tag; the announce line shows `driver=<mode>` only when on. Tests: `test_queue_state_driver.py`. In no installer yet. (3) *Live KaraFun runner: "finish what we are doing, then do it now"* -> NOT started: it needs the operator at a woken, unlocked Mac with KaraFun open and signed in and the screen free.

**Honest limit of the whole-method oracle:** the app runs the worker on a real thread and the UI callables on the Qt event loop; the oracle runs both inline, in program order. It proves the decision logic and the call order in that serialization, not a race between the watcher thread and the worker. The `Event.wait` timeout branch is unreachable inline (the dispatch always sets the event first).

## STATE 2026-11-08 (later)

**Everything below is committed on local `main` and NOT pushed (HEAD after `f476c6c`); nothing of it is in an installer except the shell zip.** (1) **Readiness tool (shell, installed here, in `local-installs/intel-1.0.3.2/SingWS Shell.zip` sha256 `835b912d...`, RECOPY IT to the Intel Mac):** the TV question now goes through `osascript` (the in-process runner never showed a dialog from a worker thread, so the question never appeared) and the libmpv check compares the PROCESS architecture (an x86_64 shell under Rosetta needs the x86_64 slice). Verified on this Mac: the question appears and the answer is recorded. (2) **Native and Rosetta readiness runs on this Mac (arm64 `20261108-085323`, Rosetta `...-rosetta`, `...-rosetta2`):** host spike, a whole 261 s song through the Rust picture and voice, Accessibility, System Events all PASS. Under Rosetta the bridge create returned null ONLY while the shell borrowed the arm64 `libmpv` of /Applications/SingWS.app; with `SINGWS_LIBMPV` pointing at the x86_64 `libmpv` it passed create, refresh, playback and destroy. So the Intel Mac null is NOT a general x86_64 problem and is still unexplained: rerun `check_python_free.sh` there with a valid CDG zip and the new shell zip (the `mpv_create` logging is in it). (3) **KaraFun start flow now fully ported to Rust, each stretch with a replay harness over the REAL Python (AST, unchanged), a parity tool and a test:** `prelude.rs` (between the search ladder and the activation: found-answer checks, verified duration, queue-and-adjust through the Playback menu; 3000 scenarios identical), `setup.rs` (top of the worker: stale flags, launch, cold-start wait, permission and audio checks; 3000), `finish.rs` (the `_finish` closure: queued / failed state, notifications, clean-up; 3000), `intake.rs` (duplicate guard, key/tempo clamps with Python `int()` semantics, pending state, logged queries; 4000), `helpers.rs` (once-only BGM fade and early handoff, native double-click retry, the watcher that LEARNS the native click and writes a setting; 4000). All are in `tools/mutate_karafun.py` (FILES + oracle). Mutation: geometry.rs 29 survivors (20 killed by boundary scenarios, 8 documented equivalent, the ninth killed by a small-height fill case); methods.rs 51 survivors (11 killed, 39 documented, one GAP: the non-ASCII-digit decline guard on line 195). The prelude/setup/finish/intake/helpers run (about 300 mutants) was started at 10:3x and is NOT triaged: log `/private/tmp/claude-501/mutkf17.log` (indices shift when ANY earlier file changes: recompute them with `mk.generate`, never reuse old numbers). (4) **New live shadow `karafun_builder_shadow` (default ON, `karafun_builder_shadow.py`):** the 19 static KaraFun AppleScript builders are wrapped ONCE at launch (one hook block in `0.2.18.1.py` next to the shadow announce loop; nothing is wrapped when the setting is off or the helper is missing); each distinct call (max 3 argument sets per builder) is also built by the Rust helper on a low-priority thread and only a DIFFERENCE is logged as `[KARAFUN-BUILDER-SHADOW] MISMATCH <builder> line N`, plus `enabled available=0/1` and `first check clean`. The wrapper returns exactly what the builder returned. Verified: a real scratch-profile launch (Cocoa platform; an offscreen launch segfaults in PyObjC, an environment artifact) logs `enabled available=1`, clean shutdown, live log unmoved. In NO installer yet. After the next show: `grep KARAFUN-BUILDER-SHADOW`. (5) Unchanged pending items: the KaraFun watchdog drive has never fired in a show; full song-end mutation re-run for confirmed numbers (the 385/67/35/32 figures are computed); Python-free readiness on the Intel Mac; nothing from 11-08 pushed.

## STATE 2026-11-07 (newest; read first)

**Song-end mutation 2026-11-08 (`tools/mutate_songend.py`, 507 mutants):** full run: 373 killed, 79 survivors (28 documented equivalent, 51 open GAPs), 55 do not compile, 0 undocumented. Then 19 of the open gaps were retried with new scenarios in `tools/songend_scenarios.py` (tiny and zero durations, tiny scan values, cached visual end 0.0 / 0.5 / exact confidence, a SECOND song on the same audio path so the cached-trailing branch runs, audio slightly longer than the media): **12 killed** (#46, 59, 62, 63, 69, 71, 88, 122, 125, 130, 132, 141) and **7 proved equivalent and documented** in `tools/mutants_songend.py` (#51, 77, 81, 84, 87, 131, 142: each reason is in the NOTES). Song-end parity stays IDENTICAL (the prebuilt `~/.cache/singws-rust-target-songend/release/singws-songend` had been STALE and showed 32 false differences until rebuilt: `CARGO_TARGET_DIR=~/.cache/singws-rust-target-songend cargo build --release -p singws-songend` in `rust/`). Expected totals by arithmetic, NOT re-run in full: 385 killed, 67 survivors (35 documented equivalent, 32 open GAPs). **Full suite 2026-11-08 (explicit `test_*.py`): 2656 passed, 53 skipped; the only failures were `test_dbw_parity` (the known SQLite-version false failure) and three source guards that pin the shadow announce tuple, fixed (`karafun_flow_shadow` added).**

**Static audit 2026-11-08 (no app change):** `tools/find_missing_nonlocal.py` (AST scan for the 2026-11-06 monitor bug class: a nested function assigns a name its enclosing function sets before and reads after, without `nonlocal`) reports **0 candidates across the app modules**, guarded by `test_find_missing_nonlocal.py` (it flags the bug shape, ignores `nonlocal`/parameters/rebinding). `pyflakes` over `0.2.18.1.py`: no undefined names, no use-before-assignment; 34 "assigned but never used" locals, all style variables or harmless except three COMPUTED-BUT-UNUSED values in the show path that were left alone on purpose (changing end-silence behaviour on inference is forbidden): `cdg_stale` and `post_content_elapsed` in `_maybe_trim_end_silence`, and `tempo_percent` in `process_external_request`. `tools/show_checklist.py` now defaults to the NEWEST real show in an input holding several nights (it had read last night's out of a two-night zip).

**2026-11-08: LIVE LADDER COMPARISON DONE (details in `docs/design/stage-e-karafun-rust-plan.md`).** Rust and Python make the same decisions against the real KaraFun on 3 entries (found at query 1 twice; no-match: all four queries, one diagnosis, the same raise). Findings: **(1) in a command-line process (no Cocoa run loop) the in-process `NSAppleScript` runner never finishes a multi-word search; `osascript` does in ~6 s. The Python app runs scripts in-process on purpose and that works in the Qt app, so this is NOT shown to affect the shell (untested there); `singws_mac::run_applescript` keeps the in-process default, `SINGWS_APPLESCRIPT_RUNNER=osascript` selects a killable osascript runner (set by `singws-karafun-live`).** (single-word queries work in both; probe scripts work). **(2) `py_repr` declined real KaraFun text (curly apostrophe): extended and verified; ladder parity IDENTICAL, 0 declined.** Also new today: `flow.rs` (the post-ladder start flow in Rust, replay harness `tools/karafun_flow_replay.py` + `tools/karafun_flow_parity.py`, 6,000 scenarios identical, `test_karafun_flow_rs.py`); housekeeping (17 old DMGs/app backups/Intel folders moved to the Trash; kept: current app, the 3 newest app backups, Shell + 2 backups, intel-1.0.2.9 to 1.0.3.2, root DMGs 1.0.3.1 and 1.0.3.2); two mutation runs started at low priority (song-end: 507 mutants, flow.rs added to `mutate_karafun.py`: results NOT yet triaged, logs `/private/tmp/claude-501/mutse1.log` and `mutkf8.log`, will be gone when /tmp is cleaned). **To resume mutation triage: rerun `tools/mutate_karafun.py` (flow.rs now included) and `MUTATE_WORKERS=2 .venv/bin/python tools/mutate_songend.py`.**

**INTEL SHOW 2026-11-07 on 1.0.3.2 (21:30 to ~01:45, 52 songs; zip `~/Downloads/singws-show-20261108-0146.zip`): CLEAN, ledger entry added (`show 2026-11-07 intel 1.0.3.2`, 55 of 56 decisions have a clean show; only the KaraFun watchdog drive has none).** Operator: no dead air or blips noticed, nothing bad. 6 PASS, 0 FAIL: no traceback/freeze/error, transport drives karaoke_end 5 + media_end 47 with 0 disagreements, 27 fades from a verified end, 19 fallback pre-starts (median 4.8 s), -40 dB floor, memory 1835 -> 2866 MB. **ALL shadows quiet with ZERO MISMATCH lines: the song-end shadow fix is confirmed (7 mismatches last show, 0 now), `KARAFUN-FLOW-SHADOW` startflow + readback clean (watchdog check never fired: no song outlasted its duration), monitor shadow clean over 204 passes, script shadow clean.** The zip also held the previous night's logs (the checklist reads the wrong files when handed the whole zip: pass it only the show's log files; the 11-07 show spans `singws_2026-11-07.log.2026-11-07` + `singws_2026-11-07.log`). **Python-free readiness: the song steps did not run** (the song zip could not be unpacked; the path typed is unknown), so the bridge-create failure is STILL unexplained; the KaraFun UI check PASSED (150 elements in 254 ms), as did Accessibility/System Events/helpers/libmpv. `tools/intel_kit/check_python_free.sh` now validates the song zip first (missing / unreadable / no .cdg / no .mp3) with a plain message (f6a0344, copied to `intel-1.0.3.2`; the shell zip is unchanged). **Next: rerun `check_python_free.sh` on the Intel Mac with a valid CDG zip, send the zip from `after_show.sh` (it now carries the whole newest readiness folder).**

**1.0.3.2 BUILT 2026-11-07 (supersedes the 1.0.3.1 line below; version commit `abd95b2`): INSTALLED here (arm64, backup `/Applications/SingWS-1.0.3.1-pre-1.0.3.2-20261107.app`) and Intel folder `local-installs/intel-1.0.3.2` (DMG sha256 `72f748cd...`, arm64 DMG `d374030a...`; the `.sha256` file in the folder is authoritative; same `SingWS Shell.zip` as the replaced 1.0.3.1 one, with the readiness UI-probe change and the `mpv_create` logging; `after_show.sh` now bundles the whole newest readiness folder).** NOT published. Contains over 1.0.3.1: the song-end shadow fix (audio-floored duration, tie rule) and the log-only `karafun_flow_shadow` (watchdog, readback, start decisions), plus the `mpv_create` logging in the video bridge. Verified: both DMGs hdiutil-valid, strict signature, 1.0.3.2, right arch, helpers bundled; scratch launches (arm64 native, Intel under Rosetta only) exit 0, no traceback, clean shutdown, 14 shadows `enabled available=1` incl. `KARAFUN-FLOW-SHADOW`, live log unmoved. Intel not run on real hardware yet for 1.0.3.2.

**1.0.3.1 is BUILT and INSTALLED here (arm64, backup `/Applications/SingWS-1.0.3.0-pre-1.0.3.1-20261106.app`, scratch launch clean, 13 shadows `enabled available=1`) and the Intel folder `local-installs/intel-1.0.3.1` (x86_64 DMG sha256 `2af99328...`, arm64 DMG `5a69ef46...`; use the `.sha256` file in the folder; `SingWS Shell.zip` was replaced twice after the Intel show, see below) was taken to the Intel Mac.** NOT published. Version commit `05ba376`; main pushed (latest `70eb707` plus the commit of this note).

**FIRST INTEL SHOW ON 1.0.3.1 (2026-11-06 21:27 to ~01:40, 54 songs; zip `~/Downloads/singws-show-20261107-0147.zip`; `tools/show_checklist.py`): 16 PASS, 3 FAIL (all Python-free readiness), 6 NOT EXERCISED.** Clean run (no traceback/freeze/error), audio-end rule fired (47 ends scanned), fallback pre-start 24 times (median 4.8 s), 22 fades from a verified end, -40 dB floor, transport drives karafun_end 5 + media_end 47 with 0 disagreements, memory 1652 -> 3826 MB. **`KARAFUN-SCRIPT-SHADOW` and `KARAFUN-MONITOR-SHADOW` were CLEAN on a real show for the first time** (the monitor's first song: 231 passes, same actions). Not exercised: CDG seek guard, queue-state/update shadows, KaraFun watchdog drive, SHELL-COMMANDS. The operator has not said whether he heard blips/dead air.

**SONGEND-SHADOW showed 7 MISMATCH lines: all SHADOW-SIDE, music decisions were right.** The shadow read the raw transport duration (for MP3+G only the CDG graphics length, often 50-70 s short) instead of the app's audio-floored `_effective_karaoke_duration_ns`; replaying songs 18 and 34 through the model with the app's real facts reproduced the app exactly. Fixed in `songend_shadow.note_music_start` (+ `verified_end`/`prestart` within 0.5 s counted as a tie); tests added (the new one fails on the old code); findings in `docs/design/stage-e-songend-shadow.md`. **In NO installer yet** (the 1.0.3.1 build has the old shadow).

**Python-free readiness on the Intel Mac still FAILS (3 runs: `20261106-021527` incomplete, `20261106-021658`, `20261107-015836` = the newest and the one that applies):** `singws_bridge_create returned null` in BOTH the selfcheck and the play-demo, with NOTHING logged (the only bridge lines are "render thread mode=off" and "clean shutdown"), i.e. `mpv_create` returned null (the only silent failure path before the first bridge log line; `Renderer::new` had passed). The same bridge works in the Python app on that Mac. The libmpv, Accessibility, System Events, helpers and BGM-engine steps pass. **Committed (8c12288): `mpv_create returned null` is now logged with LC_NUMERIC/LANG/LC_ALL, and the selfcheck failure carries the bridge log.** **The operator must recopy the NEW `SingWS Shell.zip` (replaced again after that for the readiness UI probe) to the Intel Mac and rerun `bash check_python_free.sh <song.zip>`, then send the newest `~/SingWS/readiness/<time>/` folder (`after_show.sh` does not copy `selfcheck.json`/`play_demo.json`: send the folder).** The cause is NOT known; do not guess. The KaraFun UI readiness check: the 11-06 run (old shell) read 0 elements, the 11-07 run (probe-fixed shell) timed out at 40 s on the Intel Mac; the shell now reads the top-level count first, gives the full tree 120 s and downgrades a timeout to a warning (commit 70eb707).

**KaraFun work this stretch (all pushed):** (1) `playback_clock_origin` missing `nonlocal` fixed (5f98e47; behaviour change on the show path for uncontrolled starts; in the 1.0.3.1 build). (2) **`feat.`/`ft.` regex fixed on operator request**: `feat\\.?` in a raw string was a literal backslash so "feat." was never stripped; now "Hello (feat. X)" searches "Hello" (Python + Rust; in the 1.0.3.1 build). (3) `startflow.rs` (post-activation start decisions) found a bug in its own first version (it used the probe answer on a fast start; Python uses the ASSUMED state): fixed, `tools/karafun_startflow_parity.py` 16,576 cases identical. (4) **New live shadow `karafun_flow_shadow` (default ON; `karafun_flow_shadow.py`, 3 try/except hooks in `0.2.18.1.py`: the duration-watchdog check, the key/tempo readback, the start decisions; logs `[KARAFUN-FLOW-SHADOW]` field names only): committed, in NO installer, announce line seen in a scratch source launch, 7 + related tests pass.** (5) **Mutation: 511 mutants (lib/pure/ladder/monitor/readback/watchdog/startflow), 423 killed, 44 documented survivors, 44 do not compile, 0 undocumented** (9 of the new files' 14 first survivors killed by new parser boundary texts and a watchdog grid; 5 documented equivalents). (6) Full suite (explicit `test_*.py`, excluding `test_dbw_parity`): 2647 passed, 53 skipped, 1 failed = `test_dbw_parity` under the 3.13 venv (SQLite 3.53, a known false failure; IDENTICAL under `.venv`).

**NOT done / still open:** (a) the LIVE LADDER comparison (Rust vs Python on real KaraFun): attempted 2026-11-07 twice; once Rust timed out on queries 1-2 at a 60 s limit while Python found the first query at once (load from the mutation run; not resolved), then KaraFun was not running and the screen was locked/asleep (black screenshot) so UI scripting cannot work: needs the operator at a woken, unlocked Mac with KaraFun open and signed in, no mutation run in the background. (b) The part of `_automate_karafun_search_and_play` between the search and the monitor (handoff ordering, sleeps, UI-thread calls) is not ported or replayed; only its pure decisions (`startflow.rs`, TRANSCRIBED with a source guard, plus the new shadow). (c) The watchdog/readback/startflow/other-builder shadows and the songend fix are in no installer: the NEXT build (1.0.3.2 if the operator wants a number) carries them. (d) After the next Intel show: `grep "KARAFUN-FLOW-SHADOW\|SONGEND-SHADOW\|KARAFUN-MONITOR-SHADOW"` in the log; the songend shadow should now be quiet except genuine stalls.

## STATE 2026-11-05 (read second)

**KaraFun automation in Rust (2026-11-06; plan: `docs/design/stage-e-karafun-rust-plan.md`):** new crate `singws-karafun` (helper `singws-karafun`, built by `rust/build_karafun.sh`, bundled by both installers, git-ignored under `native/singws_karafun/`). It builds the KaraFun SEARCH AppleScript exactly like `KaraokeApp._karafun_search_script` (the ~230 fixed lines are GENERATED from the Python by `tools/gen_karafun_script_rs.py`, `--check` guards drift) and ports the pure rules around the automation: title qualifiers, AppleScript quoting, KaraFun clock parsing, remaining-time and key/tempo "needs attention" rules, the search QUERY LADDER with its title/artist cleaning (regexes verbatim, uses the `regex` crate, new runtime dependency, MIT/Apache) and the accept/reject rule for a search answer (transcribed from the inline Python; source guard in `test_karafun_script_rs.py`). Parity `tools/karafun_script_parity.py` runs the REAL Python functions (read by AST, the app is not imported) against the Rust CLI: 6096 scripts, 2892 titles, 5488 literals, 1572 durations, 1080 accept/reject cases, 1663 cleaned strings, 1740 entries/query ladders: IDENTICAL (it found and I fixed two Rust differences: a blank `display_name` and booleans in the remaining-time rule). Mutation `tools/mutate_karafun.py` (lib.rs and pure.rs): 133 mutants, 111 killed, 16 survive and are all documented (equivalent or Python types the app never passes), 6 do not compile, 0 undocumented. **LIVE SHADOW `karafun_script_shadow` (DEFAULT ON; `karafun_script_shadow.py`, one log-only hook at the end of `_karafun_search_script`, 11 lines in 0.2.18.1.py):** every search script the app builds is also built by the helper on a low-priority thread and `[KARAFUN-SCRIPT-SHADOW]` logs a difference as a line number or a length (never the query), `enabled available=0/1` at launch and `first check clean` once; verified with the real helper (clean on a real script, MISMATCH when a line is dropped), 108 related tests OK. It is in NO installer yet (next build: `rust/build_karafun.sh` is called by both build scripts, built for both arches and checked here). **Live check on this Mac (macOS 27.3, real KaraFun):** the Rust-built and the Python-built search script are byte-identical and both returned `FOUND|404|202|04:12` for a real search (so the app's own scripts work on macOS 27). **Quirk found, kept on purpose:** `_karafun_clean_search_part` writes `feat\\.?` in a raw string, which is a literal backslash, so "feat." is NOT stripped from a query ("Hello (feat. X)" searches "Hello feat X"); Rust matches it exactly; fixing it would be a behaviour change for the operator to decide. **Inline scripts extracted (2026-11-06, the show-critical file `0.2.18.1.py` IS edited here, no behaviour change, in no installer yet):** all 19 inline AppleScript lists of the KaraFun methods (preflight, window state, play press, playback menu state, raise results, read/apply key-tempo, seek, play/pause toggle, result double-click, show-screen hand-off and restore, click point, play-now queue, key/tempo menu adjust, renderer ready, start probe, set key/tempo sliders, completion-monitor probe) were moved, verbatim, into static builder methods by `tools/karafun_extract.py apply`; `tools/karafun_extract.py check d2d9975` proves each moved list has the IDENTICAL syntax tree as the inline list in the commit before (d2d9975), plus call sites and parameters; 27 call sites checked for `self` in scope. All 19 builders, the search script, the diagnosis script and the preview probe have GENERATED Rust twins (`builders.rs`, `--check` guards drift) and the parity tool compares every fixed script and every parametrised one (key/tempo grids, counts, coordinates, rectangles): IDENTICAL; mutation unchanged (133 mutants, 111 killed, 16 documented, 0 undocumented). Source-slicing tests that looked for script text inside the old method bodies (test_karafun_provider, test_recent_regressions, test_karafun_startup, test_karafun_cold_start, test_karafun_live_controls, test_karafun_monitor_safety, test_karafun_lifecycle) were updated to start their slices at the builder above the method or to give their fake host the builder. **Lesson:** a fake host without the new builder made the monitor replay retry forever and wrote 750 MB of log lines before I killed it: run such tests with capped output (`| head -c`). **Search LADDER ported (2026-11-06, `ladder.rs`, offline):** the 8 statements of `_automate_karafun_search_and_play` from `found = ""` to the final raise (queries most specific first, same-query retry on "window not ready", artist confirmation, one diagnosis on no match, permission errors stop everything) run as a pure function over scripted script answers; `tools/karafun_ladder_parity.py` executes the REAL Python statements (read by AST, no refactor) against the same answers: 6000 scenarios IDENTICAL on the result, the error raised, every log line, the scripts requested with their arguments and the sleeps (296 declined: text with characters whose Python `repr` is not modelled). **Completion MONITOR core ported (2026-11-06, `monitor.rs`, offline):** (mutation over the whole crate `lib.rs`+`pure.rs`+`ladder.rs`+`monitor.rs`: 401 mutants, 325 killed, 39 survivors each documented as equivalent with its reason, 37 do not compile, 0 undocumented; the hand-built boundary scenarios in `scripted()` exist because of it) one `poll` per probe as a pure state machine (probe parsing, playing/idle/ended evidence, clock progress, pause tracking, playback confirmation, the one recovery Play press, the 40 s operator warning, the three completion reasons, the decision to start a key/tempo read). `tools/karafun_monitor_parity.py` runs the REAL Python method (AST, scripted probe answers, fake clock) against the same events: 4000 scenarios (a few dozen hand-built around exact thresholds, the rest random) IDENTICAL on every log line, recovery presses, warnings, completions, the entry fields, key/tempo reads, probes and the final clock (coverage in the tool's report: recoveries 1427, failed presses 373, warnings 1319, key/tempo reads 1266, pauses 766, all three completion reasons). **BUG FOUND IN THE PORT AND FIXED 2026-11-06 (operator: "fix the bug"; in NO installer yet):** `_confirm_playback` in `_start_karafun_completion_monitor` assigned `playback_clock_origin` WITHOUT `nonlocal`, so it was a throw-away local: the comment promised the fallback (expected-end) clock is "rebased at the first confirmed playback signal" (the 2026-08-16 fix for a ~45 s launch overhead being charged to the song) but the outer variable stayed None and the fallback ALWAYS counted from `started` while the log still said "rebased ... excluded". It mattered for songs whose start SingWS did not control (`karafun_playback_clock_started_at` unset; for a controlled start origin == started either way): their expected end came up early by the launch overhead, so a corroborated idle could complete the song early and the 'cannot verify' warning could fire early. Fix: `playback_clock_origin` added to the `nonlocal` line (one word, behaviour change on the show path: the expected end of an uncontrolled start now moves later by the time it took to confirm playback). New tests in `test_karafun_monitor_safety.py` (`test_the_expected_end_counts_from_the_confirmed_playback_not_from_the_launch` FAILS on the old code, `test_the_rebased_end_still_completes_when_it_really_arrives`); the Rust monitor follows the fix and the parity tool (the real Python is the oracle) is IDENTICAL again on 5000 scenarios. Watch in the next show: a KaraFun song that starts slowly should complete at confirmation + duration, not at start + duration. **LIVE SHADOW `karafun_monitor_shadow` (2026-11-06, DEFAULT ON, in NO installer yet):** `karafun_monitor_shadow.py` + 11 hook lines in `_start_karafun_completion_monitor` (a do-nothing object unless the host has a settings dict; one `note_pass` per loop pass, `event` calls at the Play press, the operator warning, the completion and the key/tempo read decision, `finish` when the loop ends however it ends). At the end the recorded run (probe times and answers, status/seek/key-tempo flags, never the song text) is replayed through the bundled `singws-karafun` (op `monitor_replay`, NO new helper to bundle) on a low-priority thread and `[KARAFUN-MONITOR-SHADOW] MISMATCH pass N: app=[..] rust=[..]` names a pass whose ACTIONS differ; `enabled available=0/1` at launch, `first song clean (N passes ...)` once. Verified: the real monitor with the shadow on, replayed through the real helper, was clean on 700 of 700 scripted runs; 8 tests (`test_karafun_monitor_shadow.py`). NOT seen in a real show; real timing differs from the scripted clock (the Python reads `time.monotonic()` several times per pass, the machine one `now`), so a rare MISMATCH at an exact threshold is possible and should be read, not assumed to be a bug. In the next show log read `grep KARAFUN-MONITOR-SHADOW`. **Not done (plan: `docs/design/stage-e-karafun-rust-plan.md`):** the part of `_automate_karafun_search_and_play` after the ladder (verified duration, key/tempo queue, hand-off ordering, play, verify), the duration-watchdog timer and the key/tempo read body, the live runner through `singws_mac`, the shadow for the other builders and the search-and-play flow, capture/hand-off (needs the real TV), driving behind a flag. The Python is still the only thing that drives KaraFun.

**CORRECTION 2026-11-06 (retracts the two notes that said macOS 27 breaks `entire contents`):** only the ONE-LINE form `count of (entire contents of w)` answers 0 on macOS 27.3; `set x to entire contents of w` then counting `x` returns the real list (KaraFun window: 139 elements; Finder menu bar 314). Every script in `0.2.18.1.py` uses the working form (a real read-only app script, `_karafun_search_diag_script`, found 139 elements unpatched), so the Python app needs NO change (an attempted rewrite was written, found unnecessary and reverted; nothing of it was committed). The bug was only the shell's readiness probe, fixed in `readiness.rs` (set the list first, then count) and verified: the rebuilt shell reads 139 KaraFun controls in 174 ms. The shell with the fix is installed in /Applications (backup `SingWS Shell-pre-kfprobe-*.app`) and in `local-installs/intel-1.0.3.0/SingWS Shell.zip` (the operator must recopy that zip to the Intel Mac).**

**INTEL SHOW 2026-11-05/06 on 1.0.3.0 (log from the app's bug-report send, `singws_logs_wsk_20261106_100316.zip` in ~/Downloads; 21:17-01:55, 48 songs; read 2026-11-06 with `tools/show_checklist.py`): 7 PASS, 0 FAIL.** No traceback/freeze; audio-end rule fired (42 ends scanned, 1 proved to the last sample); fallback pre-start 21 times (median 4.8 s); 22 fades from a verified end; -40 dB floor active; SETTINGS-MIGRATE and UPDATE shadows ran and agreed; transport drives karafun_end 5 + media_end 43, 0 disagreements; memory 1721 -> 3383 MB. NOT exercised: CDG seek guard, queue-state shadow (ran, compared nothing), KaraFun watchdog, SHELL-COMMANDS. Operator has NOT yet said whether he heard dead air or blips; ledger NOT updated (waiting for his word). **James's show 2026-11-04/05 (1.0.2.8, 30 songs, Intel): also clean** (media_end 30, 0 disagree). **OPEN: the Python-free readiness run on the Intel Mac (report `~/SingWS/readiness/20261106-021658` on THAT Mac) FAILED the host spike and the song step with `finished=true exit=0` and an empty result `{}`; the other checks passed (Accessibility, System Events, libmpv, helpers; KaraFun UI read 0 controls as on this Mac). Cause unknown: need that folder's `selfcheck.json` and `readiness.txt` (the operator will send them later). Do not call the Python-free road proven for Intel until that is understood.**

**(Superseded 2026-11-06, see CORRECTION below: the KaraFun `entire contents` to-do was a false alarm; the probe is fixed.)**

**1.0.3.0 BUILT LOCALLY 2026-11-05 (NOT installed, NOT published; docs/release.json still says 1.0.2.8).** Version commit `eb6d9b1`. arm64 `SingWS-1.0.3.0-arm64-installer.dmg` sha256 `7bdb69d6...` (133 MB); x86_64 `SingWS-1.0.3.0-x86_64-installer.dmg` sha256 `bae603cb72aee3e2c0adff75f68a47c99f0b14d6fbc0694796e6d25a324382c0` (162,797,379 B); both in the repo root. Verified here: both DMGs mount, strict signature, version 1.0.3.0, right arch everywhere, helpers bundled; arm64 scratch launch: all shadows `enabled available=1`, first checks clean, clean shutdown, no traceback; Intel launched under ROSETTA only (not Intel-hardware evidence); live log unmoved (875 lines). Suite 2618 passed, 53 skipped, 3 failed (explained and fixed afterwards, affected tests re-run green, full suite not re-run after those two small fixes); `test_dbw_parity` IDENTICAL under `.venv`. Intel folder `local-installs/intel-1.0.3.0` (README with 3 steps, DMG, sha256, install/check/after_show/set_overlap scripts, `check_python_free.sh`, `SingWS Shell.zip` universal, strict signature OK). **Packaged shell readiness run on this Mac (app identity, no TV):** machine/native/helpers/keep-awake/libmpv (found in /Applications/SingWS.app)/KaraFun installed/host spike/whole song (261 s) through Rust picture + voice PASS; Accessibility and System Events (Automation) FAIL because the SHELL (com.singws.shell) has no grant yet (operator must grant in Privacy & Security); TV question unanswered (one display). Still unproven: real TV, KaraFun UI from the shell, Intel hardware, any real show with the new shadows or the audio-end rule.

**Housekeeping + audio end + mutation gaps (all LOCAL on main; `main` was pushed to origin at f4fb9a3 on 2026-11-05 at the operator's request, the two commits below are NOT pushed; nothing is in an installer).** (1) The five idle worktree sessions were archived and the duplicate lock/duet branches `claude/vibrant-mccarthy-a5b043` (3f4a4ed) and `claude/lockduet-on-main` (3076c4a) deleted (the leftover detached worktree `.claude/worktrees/vibrant-mccarthy-a5b043` still holds 3076c4a). (2) **Audio end for songs whose end could not be verified** (`aac7e52`): `detect_trailing_silence` answers 0.0 for four different cases (music to the last sample, silent tail, quiet outro, hiss), so 0.0 was never a proof. New `phrase_detect.audible_through_end` (last 0.5 s above -40 dBFS) now makes the file end a VERIFIED audio end when it holds; a cached 0.0 is re-scanned, never trusted; the Rust `singws-songend` mirrors it (songend parity IDENTICAL on 547 scenarios). In the local logs that is about 3 of 38 songs; songs with no scan result and KaraFun stay unverified (no file to scan). Log line: `[END-AUDIO] audio runs to the end of the file; end verified at N s`. NOT seen in a real show. (3) **Songend mutation** (`cef102c`): 35 new scenarios (omitted settings keys via `_omit`, exact boundaries, single-failing-operand cases): 507 mutants, 369 killed (was 349 of 491), 83 survive (was 88): GAP-default 31, GAP-tie 32, GAP-return 10, GAP-other 5, equivalent 5; what is left needs clock-exact ties or return values no path observes. **Later the same day (all local, unpushed, in no installer):** (a) `tools/show_checklist.py` (commit e1c43a3) + `docs/handoff/2026-11-05-next-show-checklist.md`: one PASS/FAIL/NOT EXERCISED/MANUAL line per thing a show should prove, read from a show zip/log; finding: `cdg_seek_guard.clamp_seek` wrote NO log line, so a show could never prove the seek guard fired; FIXED the same day: `[CDG-SEEK-GUARD] start|seek asked Xs -> moved back to Ys (graphics-free stretch As to Bs)` in `mpv_karaoke_transport.py` and the Rust twin `karaoke_proto.rs` (the transport parity: all 80 scenarios IDENTICAL, zone cases included), and the app now routes the transport's own log to `_diag` for EVERY song (before, a song with no voice printed to stdout); in no installer yet. (b) **New crate `singws-settingsmig`** (409f4c1): the 14 startup settings migrations of `KaraokeApp.__init__` in Rust; parity `tools/settings_migrate_parity.py` extracts the REAL block from 0.2.18.1.py at run time and runs it unchanged (IDENTICAL on 3018 cases, ints beyond 64 bits and non-ASCII numeric text declined), mutation `tools/mutate_settingsmig.py` 126 mutants, 115 killed, 9 documented equivalent, 0 undocumented. Nothing calls it. (c) Songend: ~70 new scenarios in all; they found that the Rust model rejected a numeric STRING in a numeric setting (`"3.5"`) where Python's `float()` accepts it; fixed; parity IDENTICAL on 578 scenarios; mutation now 507 mutants, 372 killed, 80 survive, 27 documented equivalent, 53 open GAPs (was 85). Test environment (also in AGENTS.md): `.venv-test-arm64-fresh` runs everything except `test_dbw_parity` (needs SQLite 3.50, run it under `.venv`); several modules run PREBUILT Rust binaries from `~/.cache/singws-rust-target/` and fail or hang when stale (rebuilt `singws-shell` today).

**Live shadows for the two new Rust ports (2ad8fac and the commit after it; LOCAL, UNPUSHED, in NO installer; nothing installed):** (1) **`settings_migrate_shadow`** (default ON): `settings_migrate_shadow.py` hooks the startup migration block in `KaraokeApp.__init__`; the migration-related settings keys only (never secrets) go to the bundled `singws-settingsmig` helper (`rust/build_settingsmig.sh`, called by both installer build scripts, optional like the other helpers, git-ignored under `native/singws_settingsmig/`) and `[SETTINGS-MIGRATE-SHADOW]` logs a difference as key NAMES only; `enabled available=0/1` at launch, `first check clean` once. Verified: 68 tests (the REAL block against the REAL helper), and a source launch on a scratch profile logs `enabled available=1` + `first check clean` on a fresh profile (every migration runs) and on the migrated one; live log unmoved. The operator's own profile is already migrated, so on his Mac it proves the no-op; a fresh install proves the real migration. (2) **`songend_shadow`** (DEFAULT ON since the operator asked on 2026-11-05; it was built opt-in because of AGENTS rule 9; `"songend_shadow": false` switches it off): `songend_shadow.py` + 4 `_songend_shadow_note` calls (song start in `_start_mpv_karaoke_transport`, and just before the three real music starts: verified end, pre-start, `_start_bg_with_fade`); a low-priority thread drives the Rust song-end model (new `singws-songend --lines` mode, bundled via `rust/build_songend.sh`) through an idealised run of the same song and `[SONGEND-SHADOW]` logs a MISMATCH only when the music-start position differs by more than 1.5 s or the reason differs. Design and caveats (a stalled song is flagged on purpose): `docs/design/stage-e-songend-shadow.md`. Proof: `tools/songend_predict_parity.py` (driver vs the real Python code on every uneventful scenario: 0 different), the song-end parity still IDENTICAL after the hooks, and an end-to-end run through the real `update_time_left` (normal songs clean, a stalled one flagged). NOT seen in a real show.

**Python-free readiness kit (so a completed show/rehearsal closes the TV, KaraFun and Intel gates; LOCAL, unpushed, in no installer; needs the packaged shell):** the Rust shell has two new Qt-free modes in `rust/crates/singws-shell/src/readiness.rs`: `--readiness FILE` (machine, Rosetta or native, graphics and attached displays, every bundled helper's architecture, the SHELL's own Accessibility grant via `singws-mac`, KaraFun installed/running and a read-only read of its front window's UI through NSAppleScript) and `--readiness-run DIR [--song ZIP]` (those plus, with a song zip: the existing `--selfcheck` one-process host spike, a whole song through the Rust picture + Rust voice (`--play-demo-full`), and the `--display-demo --display-place` audience window with screenshots of every display and one yes/no dialog). It must be launched as an app (`open -W -n -a "SingWS Shell" --args --readiness-run ...`) so the grants checked are the shell's, which `tools/intel_kit/check_python_free.sh` does; `tools/intel_kit/after_show.sh` bundles the newest report into the show zip and `tools/show_checklist.py` prints `py-free:` rows + a **Python-free road verdict** (PASS only on an x86_64 Mac with native process, Accessibility, KaraFun UI, host spike, song and TV all passing). Verified on THIS Apple Silicon Mac with the debug binary and a real library song (no TV, KaraFun installed but not running): machine, Accessibility, System Events, helpers all pass; the song (261 s) through the Rust picture + voice PASSED; the display window drew the real CDG picture (screenshot read by me); the selfcheck's `bgm_engine` item hears no sound for a song that starts with ~6 s of silence, so the verdict accepts that case when the engine itself ran cleanly (position advanced, no underruns, gaps or dropped commands). The debug binary has no bundled `libmpv` (it failed with exactly that message until `SINGWS_LIBMPV` pointed at the runtime): use the packaged app. NOT run: on the TV, on the Intel Mac, with KaraFun running, or as the packaged app (`rust/package_shell.sh`, which needs the Qt kit). Honest limit: KaraFun automation itself (search, start, end monitor, capture) is not ported; this proves the shell can REACH KaraFun's UI. Doc: `docs/design/stage-e-python-free-readiness.md`. **The CDG seek guard now logs** `[CDG-SEEK-GUARD] start|seek asked Xs -> moved back to Ys (graphics-free stretch As to Bs)` (Python transport + Rust twin, 80 transport scenarios IDENTICAL; the app routes the transport's own log to `_diag` for every song).

**Music-policy mutation (`tools/mutate_bgm_policy.py`) re-run: 211 mutants, 175 killed, 36 survivors ALL documented equivalent/model, 0 open gaps** (the earlier "~16 corpus gaps" are not in that tool's list). **Full suite NOT completed on this tree:** the first fail-fast run stopped at `test_dbw_parity` (`0.30000000000000004` vs `0.3`: NOT a stale binary and not the Rust writer. It is the SQLite version of the Python used: `.venv-test-arm64-fresh` (Python 3.13) links SQLite 3.53.4, which stores the REAL `0.1+0.2` into a TEXT column as `0.30000000000000004`, while `.venv`/system 3.14 (SQLite 3.50.4) and the Rust crate's bundled SQLite (libsqlite3-sys 0.35) give `0.3`. Confirmed 2026-11-05 in a clean checkout: fails on 3.13 with fresh AND old binaries at every commit tried (150950c, ef39558, c1989d0, 2c2a314); passes IDENTICAL on `.venv` (3.14, SQLite 3.50.4) with both. Run `test_dbw_parity` under `.venv`: `SINGWS_HOME=$(mktemp -d) .venv/bin/python -m unittest test_dbw_parity`. It ran 152 passed before it in the fail-fast run), and the suite crawled ~10x slow while the mutation runs held the CPU; 205 related tests, `test_end_audio_credit_cap`, `test_phrase_detect.DetectTrailingSilenceTests` and the songend parity pass. The next build (operator: it will be numbered 1.0.3.0; source is still 1.0.2.9) would carry the audio-end change and the queue-shadow slices B-E; none of it is installed or published.

## STATE 2026-11-03 (read second)

**1.0.2.9 is built LOCALLY ONLY (not published, not pushed, not installed on either Mac):** version commit `ef39558`; arm64 `25d3bc9a...` (132,532,248 B), x86_64 `d0e7723b...` (161,241,751 B), repo root; Intel folder `local-installs/intel-1.0.2.9` (README, install/check/after_show scripts, DMG, sha256). New since 1.0.2.8: `bgm_fallback_prestart_sec` (default 5.0; the music start-lead before the END OF THE FILE for songs whose audio end could not be verified, was a fixed 3.2 s; from the dead air the operator noticed in the 2026-11-01 show: 5 normal song ends plus the 3 KaraFun ends, which are unchanged), and the Rust queue-state model now covers the waitlist, rotation lock and duets (log-only shadow, parity verified: 429/429 identical on my own 400-seed run; commits 9e46853, e0a29f8, 93c95b7, 3546ee8). Verified: full suite 2606 OK (1 skipped); both DMGs hdiutil-valid, 1.0.2.9, strict signature, 8/8 helpers, scratch launches exit 0, no traceback, clean shutdown, default prestart 5.0 present (Intel under Rosetta only). **Offline Rust parity pieces, ALL MERGED into local main by 2026-11-05 (verified by me in separate worktrees; nothing pushed; none drives anything; Python is the oracle):** queue-state model `singws-queue-state` now covers waitlist, rotation lock, duets, server-terminal rows (slice A) (merges e0a29f8, 3546ee8, f9b65d1; my own parity runs 429/429, 444/444); transport protocol parity `singws-karaoke-proto` (67 scenarios identical; merge e9643d3, with two fixes by me: `+ Send` on `Protocol.on_log` and the parity tool restoring patched modules); BGM player policy `singws-bgm-policy` (merge 604d014; 12 Python oddities in `docs/design/stage-e-bgm-policy.md`, notably a fade-out can be cancelled by the next scheduler tick; 25 mutants survive, ~16 corpus gaps); song-end hand-off `singws-songend` (merge 254e2cd; 85 non-equivalent mutant survivors; 11 oddities incl. `karaoke_bgm_crossfade_enabled` defaulting to False). **NOT merged on purpose:** `claude/vibrant-mccarthy-a5b043` and `claude/lockduet-on-main` (duplicate lock/duets work). **Queue-state slices B, C, D MERGED 2026-11-05** (sort_order/order stamps with revisions and pending host orders, server singer ids and sessions, deferred remote adds; branch `claude/amazing-bouman-e59500` tip b1d7b5e; my own run: parity 477/477 identical, 130 related tests OK incl. the 3 that slice B had broken; two harness tests were re-pinned because the harness now runs the REAL `_sync_remote_singer_order` instead of a stub, which also answers the old finding that production pushes the host's order first). The log-only `queue_state_shadow.py` now also carries order state and skips polls while `defer_remote_adds_until_between_singers` is on. **Slice E (rename/merge of singers) MERGED 2026-11-05 too (046e93d; my own run: parity 489/489 identical, 130 related tests OK).** The Rust queue-state model now covers everything its header listed as NOT modelled; it is still a log-only shadow (Python wins) and the new fields/skip rule in `queue_state_shadow.py` are in no installer yet. What it needs next is a real show with the shadow running.

## Transport parity (offline, merged 2026-11-03)

Karaoke transport parity (offline): 67 scripted scenarios give IDENTICAL logs from the real Python `MpvKaraokeTransport` and the Rust protocol machine; `tools/mutate_karaoke_proto.py` ~190 mutants, all killed or documented equivalent. NOT compiled here: `singws-shell` (the worktree's vendored Signalsmith sources are missing, so its build fails in `singws-stretch`); `play_demo.rs` should still compile (new trait methods have defaults, `Event` is no longer `Copy`) but that is unverified. Details and Python oddities: docs/design/stage-e-no-python-host-spike-2.md, last section.

Merge fixes by me: `Protocol.on_log` needed `+ Send` (the shell crate did not compile; the session could not build it), and `tools/karaoke_transport_parity.py` left `QTimer`, `time`, `print` and `cdg_seek_guard.load_gap` replaced on the shared modules, which broke `test_cdg_seek_guard` when run after it (now restored in a finally).

## STATE 2026-11-02 (read second)

**1.0.2.8 PUBLISHED 2026-11-01** (operator: "release to github"; tag v1.0.2.8, main `c1989d0` pushed, arm64 `c589d0ec...`, x86_64 `a5416039...`; downloads re-verified against docs/release.json; installed on the dev Mac (arm64, backup `SingWS-1.0.2.6-pre-1.0.2.8-20261101-192028.app`); Intel rehearsal folder `local-installs/intel-1.0.2.8`, whose `install_on_intel.sh` also sets overlap 3.0 and `bgm_fade_in_floor_db` -40). **FIRST INTEL SHOW ON 1.0.2.8 (2026-11-01 21:22 to 01:48, logs in ~/Downloads/singws-show-20261102-0218; ledger entry added, commit 67239ef, NOT pushed):** 44 songs (35 CDG, 6 MP4, 3 KaraFun), no traceback or error, transport drives karafun_end 3 and media_end 41 all agreed, start drive and all shadows clean, 55 of 56 ledger decisions have a clean show (only the KaraFun watchdog drive has none). The `-40 dB` fade-in floor was active (`[BG-ENGINE] fade-in start floor -40 dB`). The end-of-song guard fired 4 times (`voice kept its place`; worst case picture clock 20 s behind the song) and the operator confirmed by ear: **no blips, fade-in good**. The CDG seek guard never fired (no seek into a dead zone), still unproven. Memory 2.0 to 3.15 GB, flattening (+969 MB first 22 songs, +126 MB next 21). GUI stalls over 1 s only at launch (max 4.2 s). Song-end handler avg 315 ms, max 549 ms. Local main is ahead of origin by the ledger commit and this note.

## STATE 2026-11-01 (read second; the 1.0.2.8 "NOT published/installed" text below is superseded by the section above)

**1.0.2.8 is built LOCALLY ONLY and NOT installed anywhere, NOT published, NOT pushed** (operator said "not yet" to installing; publishing is a separate decision, wait until the fade-in and a song end have been heard). REBUILT 2026-11-01 18:24/18:26 from main `e92eba3` (+ uncommitted HANDOFF): arm64 `c589d0ec...` (132,435,294 B), x86_64 `a5416039...` (161,151,418 B), repo root. They contain the update shadow and the CDG seek guard. Verified: full suite on merged main 2602 OK (1 skipped), live log unmoved; both DMGs hdiutil-valid, version 1.0.2.8, strict signature, right arch, all 8 helpers bundled for the right arch, `cdg_seek_guard.py` bundled; scratch-profile launches exit 0 with no traceback, Rust BGM engine ready, all ten quiet-shadow announce lines present (UPDATE-SHADOW and QUEUE-STATE-SHADOW included); Intel (under Rosetta) logged `UPDATE-SHADOW first check clean` and a clean shutdown (I did not see the clean-shutdown line for arm64). Intel has still never run on the physical Intel Mac. Local main is 38 commits ahead of origin/main. Build note: a stale cargo build cache in the shared `~/.cache/singws-rust-target-main` pointed at a deleted worktree; `cargo clean --release -p singws-stretch` fixed it. The next Intel folder `local-installs/intel-1.0.2.8` does NOT exist yet.
**New since 1.0.2.7:** quiet shadows announce themselves (`enabled available=0/1` once per launch, `first check clean (...)` once; tags PLATFORM/LOGPACK/RELAY-MSG/SCAN/NET-SLICE/QUEUE-STATE, update shadow; `tools/shadow_report.py` section `QUIET_TAGS`); the five Rust port steps (netslice slices 1-4, queue-state shadow with the queue replay harness `tools/queue_event_replay.py`, update-check rules `singws-update` with `tools/update_parity.py` and `tools/mutate_update.py`); setting `bgm_fade_in_floor_db` (default -60; raises the start of fades FROM silence only, never fades out; operator sets -40: table in the engine docs, -40 dB floor reaches -25 dB under final level at 1.0 s of a 3 s fade; set on this Mac 2026-11-01, applied by the Intel installer script); `waitlist_snapshot` default-on migration (`waitlist_snapshot_default_on_migrated`); skipped-row indent fix in `QueueCardDelegate` (operator confirmed); karaoke voice resync diagnostics and an end-of-song guard (`[KARAOKE-RUST] voice re-synced to the picture clock...` / `voice kept its place (...)`; END_GUARD_S 2.0, JUMP_ERR 5.0, JUMP_CONFIRM_S 1.5) for the blip the operator heard at the end of the Radiohead CDG (it did not happen on the plain mp3; UNPROVEN until a real show log shows the new lines).
**CDG seek guard (merged to main, in the rebuilt 1.0.2.8 installers):** some CDGs (e.g. "Let Down") have a long stretch with no graphics packets (22 s after 278 s); an exact seek there made mpv wait for the next frame, jumping the picture to the end and ending the song, and the mpv clock fell back before the natural end. `cdg_seek_guard.py` (bundled by both specs) clamps a seek or start target that lands in a dead zone (a frame-less stretch over 5 s, or the terminal tail over 1 s) back to the last frame before it; used by `MpvKaraokeTransport.start/seek`; Rust twin `singws-cdg` `dead_zones` and the shell's `karaoke_proto.rs`. Tests: `test_cdg_seek_guard.py` (10) and `singws-cdg` (55) pass on main. Not seen on screen with a real disc in the app.
**Operator settings:** `bgm_overlap_before_audio_end_sec` 3.0 (this Mac; the Intel installer script `local-installs/intel-1.0.2.7/install_on_intel.sh` now sets 3.0 and `bgm_fade_in_floor_db` -40 on every install, after its settings backup; a future `intel-1.0.2.8` folder must carry the same step; `set_overlap.sh` stays for later changes). Housekeeping done by the operator: the plain-mp3 rehearsal file and the "Test" singer are deleted.
**Cleanup 2026-11-01:** old DMGs and `local-installs` backups were deleted at the operator's request, keeping the three newest SingWS app backups plus the Shell backup (`/Applications/SingWS Shell-backup-0.1.0-20261031.app`). Lesson saved: list exactly what is kept versus deleted before deleting backups.
**Verification state:** full suite on merged main 2026-11-01: 2602 OK, 1 skipped. Not seen on screen: the Host chat tab and a real send. Still waiting for a clean real show: the KaraFun watchdog drive and the START/queue shadows' ledger entries; `shell_commands` stays `dry_run` until a show exercises shell/phone edits.
**Next:** create `local-installs/intel-1.0.2.8` (DMG, sha256, README, install/check/after_show scripts incl. the settings step and crash-report collection), operator rehearses (fade-in floor by ear, a CDG song end, a seek near the end), then decide on publishing. Items from `docs/design/stage-e-no-python-gap.md` (authoritative state, hosting, KaraFun automation, audience windows, dialogs) remain the long road to the Python-free package.

## STATE 2026-10-31 (read second; the 1.0.2.7 text below said "NOT in any installer" for several shadows that 1.0.2.7 and 1.0.2.8 now contain)

**1.0.2.7 PUBLISHED 2026-10-31** (operator: "build and release for both intel and silicon"; tag v1.0.2.7, release commit 0a475fe, main pushed, arm64 sha256 080b9a30..., x86_64 4fb31fde...; downloads re-verified against docs/release.json; Intel rehearsal folder `local-installs/intel-1.0.2.7`; NOT yet installed on this Mac or the Intel Mac; Intel build launched only under Rosetta; the download page docs/index.html had been stuck on 1.0.1.4 links and is fixed). Built from main with suite 2465 OK; mutation tools were run by the sessions (logpack also by me, no survivors). New since 1.0.2.6 (all log-only shadows ON by default, Python wins every disagreement): `start_drive` (Rust start decisions selected only when equal to Python's), `scan_engine=shadow` (`singws-scan`), `platform_shadow` (`singws-mac-probe`), `logpack_shadow` (`singws-logpack`; also closes a real gap: QUOTED secret values are now redacted in bug-report logs, in Python and Rust), `relay_msg_shadow` (`singws-relaymsg`); room chat (relay summary, shell Chat tab with Everyone/Private/Host chat, `chat.say`, read-only pictures/GIFs); web remote Chat panel DEPLOYED by the operator 2026-10-31 (server branch `web-remote-chat` c437b26 not merged to server main; undo script path printed by the deploy). Left OFF on purpose: `shell_commands` stays `dry_run`; `stall_stack_capture` stays off. **The dev Mac is Apple Silicon (M1 Max); the Intel Mac is the separate rehearsal Mac** (AGENTS.md corrected). Helper binaries (`singws-mac-probe`, `singws-logpack`, `singws-relaymsg`) are built by `rust/build_mac.sh`, `build_logpack.sh`, `build_relaymsg.sh` into git-ignored `native/singws_*/<arch>/` and bundled by the specs; the installer build scripts rebuild logpack. Not seen on screen: the Host chat tab and a real send; no show evidence yet for the new shadows or the start drive. Docs: `docs/design/stage-e-*`, `docs/handoff/2026-10-31-queued-actions.md`.

## STATE AS OF 2026-10-26 (read this first)

**Host relay message shadow (2026-10-31, committed locally on its branch, NOT in any installer, not pushed):** new crate `singws-relaymsg` rebuilds the four host relay messages (`playback_tick`, `state`, `queue` with `queue_sig`, `chat`) from an input snapshot; `relay_msg_shadow.py` + a small hook in `_publish_host_state_ws` (setting `relay_msg_shadow`, default True) compare them every 30 s on a low-priority helper and log ONLY differences as `[RELAY-MSG-SHADOW] MISMATCH <kind> at <path>` (no text/names/ids). Python's message is always the one sent. Findings and the pick: docs/design/stage-e-host-relay-findings.md. Parity `tools/relay_msg_parity.py` (real `_publish_host_state_ws` as oracle; IDENTICAL on 1650 messages), `tools/mutate_relay_msg.py` (191 mutants, all killed or documented). Needs `rust/build_relaymsg.sh` before an installer build (optional bundle, like logpack); not yet run for either arch.

**Versions.** **FIRST INTEL SHOW ON 1.0.2.4 (2026-10-29 21:13 to 02:30, logs in ~/Downloads/singws-show-20261030-0233; ledger entry added):** 5.3 h, 44 songs (41 CDG, 3 KaraFun), no traceback, clean shutdown; prewarm 53 reads, max 105 ms; GUI stalls over 1 s only at startup and the first BG track (max 4.2 s), after 21:30 the worst was 914 ms; the full (not light) watchdog ran (threshold 120 ms) because performance_debug is on there; WIRE/STORE/SETTINGS/PLAN/TRANSPORT-SHADOW and TRANSPORT-DRIVE (karafun_end 3, media_end 40) CLEAN. **START-SHADOW DISAGREED 41 times, cause = STALE Rust library in BOTH 1.0.2.4 installers: `native/singws_dsp/*/libsingws_dsp_ffi.dylib` (git-ignored) dated 2026-10-26 predates the transport/zip_args/performance/confirmed/plan ops, so those calls returned code=-1; Python won every time, no show effect. The ledger therefore shows the START-SHADOW decisions REGRESSED for that reason only. Fix: `CARGO_TARGET_DIR=... ./rust/build_dsp.sh` before EVERY installer build (done 2026-10-30 12:04, verified the ops answer); the fixed library is NOT in any released installer yet (needs 1.0.2.5).** **1.0.2.4 PUBLISHED 2026-10-29 (operator: "build and release for both intel and silicon"; tag v1.0.2.4, release commit 159d236, main pushed; arm64 sha256 199ddf1f..., x86_64 715ee104...; downloads re-verified against docs/release.json; full unittest suite 2251 OK on the tree; release.sh's pytest step and its build step were skipped because pytest is not installed and build_all.sh builds only the host arch: Intel was built with SINGWS_NATIVE_PYTHON=.venv-build-arm64 SINGWS_BUILD_PYTHON=.venv-build-intel-rosetta ./build_singws_mac_intel.sh). Intel rehearsal folder: local-installs/intel-1.0.2.4. The v1.0.1.8 draft was deleted; SingWS-Server main 4cfacbb (Waitlist panel) is deployed.** **Web remote Waitlist panel DEPLOYED 2026-10-29 22:37 UTC (SingWS-Server 4cfacbb = 4fba041 + ui-port-waitlist; live hashes verified; undo: `ssh -i ~/.ssh/id_ed25519_wskar root@74.208.174.180 bash /root/singws-chat-deploy/web-remote-waitlist-20261029T223733Z/rollback.sh`; script `server-deployments/web-remote-waitlist/deploy.sh`; needs app 1.0.2.3).** Published and latest: **1.0.1.6**. Installed on the dev Mac (Apple Silicon): **1.0.1.7** (built, never published). **Web remote redeployed 2026-10-26 20:57 UTC (SingWS-Server 4fba041: adds Brand priority, direct message, Swap; all three live hashes verified; undo: `ssh -i ~/.ssh/id_ed25519_wskar root@74.208.174.180 bash /root/singws-chat-deploy/web-remote-add-song-20261026T205709Z/rollback.sh`; 4fba041 is NOT pushed to GitHub). **Web remote deployed 2026-10-26 20:00 UTC (SingWS-Server 15677fd, run by the operator; live hashes verified; undo: `ssh -i ~/.ssh/id_ed25519_wskar root@74.208.174.180 bash /root/singws-chat-deploy/web-remote-add-song-20261026T200005Z/rollback.sh`): rotation editor, add a song, song Key/Speed, singer Rename; SingWS-Server is NOT pushed to GitHub.** **Fixed 2026-10-26 (in the working tree for 1.0.2.1, not yet in an installed build):** with every singer skipped the old `play_next_file` started the last skipped singer's song and queued that singer twice (found by START-SHADOW's pick rule); the loop now forgets a skipped singer, so nothing starts. **Gate policy (operator, 2026-10-26): one clean show per decision, rehearsals count as shows, gates and building run side by side** (see RUST_APP_LOGIC_PLAN.md "Order and gates"). **PARALLEL SESSIONS (2026-10-26, merged into main locally after tests; nothing pushed):** (1) A5 orchestrator session: shadows for the transport arguments (`op transport`/`zip_args`), the confirmed-start payload (`op confirmed`) and when a song counts as sung (`op performance`, a show-long state machine); design doc steps 6-8; finding to watch: a confirmed start over a still-pending performance record overwrites it (`NOTE pending_performance_overwritten`; not reachable from the Play button). (2) CDG display session: new crate `singws-cdg` (CD+G decoder, pixel-identical to FFmpeg's `cdgraphics` decoder on 22,190 frames in 44 streams: `python3 tools/cdg_diff.py`), shell `--display-demo FILE.cdg` window (`KaraokeDisplay.qml`; see docs/design/stage-e-karaoke-display-window.md), `tools/mutate_cdg.py`; the app has no Python CDG renderer (libmpv draws CDG through FFmpeg). Its dump CLI source lives in `src/dump_cli.rs` because the repo `.gitignore` ignores `bin/` folders. (3) UI-port inventory session: MERGED locally (79ba427) after tests: inventory doc docs/design/stage-e-ui-port-inventory.md plus Rust view models for the ticker, waitlist rows and hero text in `singws-uimodel`, parity-tested against the real Python (`tools/{hero,ticker,waitlist}_parity.py`, all IDENTICAL; `test_stage_e_ui_text_parity.py` needs the CLIs built with CARGO_TARGET_DIR=rust/target and skips otherwise), mutation via `tools/mutate_uimodel_text.py`. Full suite 2166 OK (3 skipped without the CLIs, 3 pass with them). No QML page yet. **Stage A5 step 9 (2026-10-27, tested only, no live hook): `"op":"plan"` / `start_plan` in singws-start chains pick, route, engine, transport args and display in the app's order; `test_start_shadow_plan.py` compares it with the REAL `play_next_file` over 300 random queues; mutants 154-166 in `tools/mutate_start.py` (2 documented equivalent); full suite 2167 OK. Next: a live hook (after a clean show of steps 1-8), then Rust drives the plan behind a flag.** **MERGED locally 2026-10-29 (main 9784b7e + this note), full suite 2219 OK, every parity/mutation tool clean: (a) UI-port: app commands `waitlist.add/remove/restore` (shared bodies with the page buttons; mutation 35 of 36 + 1 equivalent), waitlist rows in the relay queue message (`_shell_waitlist_summary`), and `settings.set` for EIGHT reviewed keys only (`_SHELL_SETTINGS_SCHEMA` in 0.2.18.1.py, kept in step with `SETTINGS_SCHEMA` in singws-control/protocol.rs and `docs/design/settings_set_cases.json`; ticker custom message/enabled, loudness_scan_holds_for_playback, karaoke_auto_advance, bg_end_silence_trim_enabled, karaoke_bgm_crossfade_enabled, end_silence_trim_threshold_sec, ui_record_confirm; mutation 26 killed + 2 equivalent; NOTE karaoke_auto_advance is a live playback behaviour a phone with the host PIN can flip); the web-remote Waitlist panel is on the SingWS-Server branch `ui-port-waitlist` (4b6f6cb) and is NOT merged or deployed (operator's call). (b) CDG display: clock rule `render_at_position`, video in the Rust display window via libmpv software render (`--display-demo-video`, libmpv loaded at runtime only), real ticker text and show-screen effects in the demo window, window placement rule `rect_on_attached_screen` (3000 cases, 0 differences). Display parity 0/11922. The display layout and window-rule code IS mutation-tested (`tools/mutate_display.py`: 0 survivors), but the on-screen/bridge compare tools (`cdg_window_compare.py`, `cdg_bridge_compare.py`, `video_sw_compare.py`) were run by the session only. **CDG display step 2 MERGED locally 2026-10-27 (540d4d4): blur and side-fill now ported from the real video bridge's SHADER (fill modes 1 and 2) as `compose_bridge`, plus `cdg_window_compare.py` (audience window vs compose, within 2/255 on every pixel: the SESSION ran it, I did not: it opens real windows). Verified by me: crate tests, shell builds, display parity 0 differences in 11922 comparisons, FFmpeg decoder diff 0 of 44 streams, full suite 2181 OK. (Superseded: the display layout IS mutation-tested by `tools/mutate_display.py`, 394 mutants, 380 killed, 14 documented equivalent, 0 survivors; see docs/design/stage-e-karaoke-display-window.md section 6.) **MERGED AGAIN locally 2026-10-27 (main after a803f68): ui-port pre-show diagnostics + song-row text view models (`diagnostics`, `rows`; parity tools `tools/diagnostics_parity.py`, `tools/rows_parity.py` IDENTICAL; 102 Rust tests; my mutation passes: diagnostics 14 killed + 1 equivalent, rows 33 killed + 3 equivalent after I added unit tests for the 24-hour boundary, out-of-range minutes and old-format entries) and CDG display-mode layout (`fit`, `sidefill`, `stretch`; display parity 0 differences in 11922 comparisons). Full suite 2181 tests OK with `CARGO_TARGET_DIR=~/.cache/singws-rust-target-main`. NOT run: `tools/cdg_bridge_compare.py` (needs a CDG + MP3 and real windows: run it at the Mac). Still open in the CDG display: blur mode and the shader-composition check. **MERGED locally 2026-10-27 after tests (main a29a708): ui-port header chips/status module (cfb863e; 89 Rust tests, header/ticker/hero/waitlist parity IDENTICAL, header mutants 27 killed + 1 equivalent) and CDG display near-black clean-up + side-fill colour (da0fc07; `tools/cdg_display_parity.py` 0 differences in 11670 comparisons; its `--clean`/`--sidefill` flags were only in a git-ignored `src/bin/dump.rs` and are now in the tracked `src/dump_cli.rs`). Full suite 2179 tests: 3 failures, all caused by ANOTHER SESSION rebuilding the shared `~/.cache/singws-rust-target-ui` binaries from its own worktree; with binaries built in a private folder (`CARGO_TARGET_DIR=~/.cache/singws-rust-target-main`) they pass. RULE: verify the main checkout with its own CARGO_TARGET_DIR, never one a session uses (a5 = -a5, cdg = -cdg, ui = -ui). The sessions have newer UNMERGED commits (cdg ce8dcac display layout; ui-port diagnostics/rows modules): verify and merge them the same way.** **Screens port started (2026-10-27): the shell has a read-only Ticker tab (`ticker_panel.rs`, `TickerPage.qml`; the audience's ticker text from queue.json + settings.json). The Waitlist tab reads `waitlist_snapshot.json`, which the Python app writes when the new setting `waitlist_snapshot` is on (default OFF; to try it set it true in settings.json; the app never reads the file back; `test_waitlist_snapshot.py`). It lands in the next app build (1.0.2.2) and the next shell install.** The session limit was reached once (the CDG session reported a usage limit): do not start more than about three parallel sessions at a time. **GATE LEDGER (2026-10-26): `python3 tools/gate_ledger.py status` lists every decision with how many clean shows/rehearsals it has (policy: 1 = READY); after each rehearsal run `python3 tools/gate_ledger.py add <log> --all --label "rehearsal <date> intel"` (the file is `docs/gates/ledger.json`, committed). Seeded from the dev-Mac logs of 10-23, 10-25 and 10-26: 17 of 29 decisions already READY; STILL NEEDING A CLEAN SHOW: queue tombstone, the media_end and watchdog drives, and every START-SHADOW decision (mp4, mp3, cdg, mp3g_zip, external karafun, engine, pick, display, rotation).** **Cleaned 2026-10-26 at the operator's request:** every old rollback folder in `local-installs/` (the dated pre-release backups, the `*-gate-1.0.1.4` checkpoints, `installed-before-*`, `pre-*-dsp-dylibs`) and the moved "superseded" installers were deleted (git-ignored backups of old builds; released versions are on GitHub). Mentions of those folders in this file and in docs/verification/2026-10-23-rust-transport-shadow-a0.md are history only. Kept: `local-installs/intel-1.0.1.6` to `intel-1.0.1.10`, the soak log, and the /Applications app backups. **1.0.2.3 is built LOCALLY ONLY and INSTALLED on the dev Mac (2026-10-29; arm64 DMG `SingWS-1.0.2.3-arm64-installer.dmg` in the repo root, sha256 ff88c1d6...; backups `/Applications/SingWS-1.0.2.2-pre-1.0.2.3-20261029.app` and `SingWS Shell-pre-waitlist-actions-20261029.app`; the Rust shell with the waitlist Add/Remove/Restore buttons and the Ticker message editor also installed; scratch-profile launch of the app clean for 40 s and the shell drew its snapshot; full suite 2219 OK; no Intel folder for 1.0.2.3: `local-installs/intel-1.0.2.1` is still the rehearsal build). New since 1.0.2.2: `waitlist.add/remove/restore` and `settings.set` (eight reviewed keys) shell commands, waitlist rows in the relay queue message. docs/release.json is still the published 1.0.1.6. **1.0.2.2 is built LOCALLY ONLY and INSTALLED on the dev Mac (2026-10-27; arm64 DMG `SingWS-1.0.2.2-arm64-installer.dmg` in the repo root, sha256 18af9773...; backup `/Applications/SingWS-1.0.2.1-pre-1.0.2.2-20261027.app`; the Rust shell with the Ticker and Waitlist tabs also installed, backup `SingWS Shell-pre-ticker-waitlist-20261027.app`; scratch-profile launch clean for 40 s; no Intel folder for 1.0.2.2: `local-installs/intel-1.0.2.1` is still the one for the rehearsal, it lacks only the off-by-default `waitlist_snapshot` setting). Build note: `./install_dev_singws.sh --build` fails its bundle verification on this machine; use `./build_singws_mac_arm64.sh` and install from the DMG. New since 1.0.2.1: the `waitlist_snapshot` setting (default off) that writes `waitlist_snapshot.json` for the shell's Waitlist tab; the full suite (2178 tests) passed on this tree. **1.0.2.1 is built LOCALLY ONLY and INSTALLED on the dev Mac (arm64; backup `SingWS-1.0.2.0-pre-1.0.2.1-20261026.app`; Intel folder `local-installs/intel-1.0.2.1` with a rehearsal checklist in its README; the Intel build script now falls back to `.venv-build-arm64`): adds the rotation LOCK to the START-SHADOW pick and commit rules and fixes the all-singers-skipped bug (nothing starts, nobody queued twice). **1.0.2.0 was built LOCALLY ONLY and INSTALLED on the dev Mac (arm64; backup `SingWS-1.0.1.10-pre-1.0.2.0-20261026.app`; Intel folder `local-installs/intel-1.0.2.0`; tests 2128 OK; scratch-profile launch clean; `start_shadow` is ON for fresh AND already-migrated profiles through the DEFAULTS fill). New since 1.0.1.10: the Stage A5 START-SHADOW (five Rust rules shadowing `play_next_file`: start route, who plays the sound, who sings next, published artist/title, rotation flags after a start; see docs/design/stage-a5-playback-orchestrator.md), the BASS leftovers renamed (`[BG-BASS]` log tag is now `[BG-ENGINE]`). After the next Intel show run `python3 tools/shadow_report.py` and read the START-SHADOW row (CLEAN needs at least one compared start and no disagreement; `NOTE singer_already_in_queue` is the all-skipped finding). **1.0.1.10 was built LOCALLY ONLY and INSTALLED on the dev Mac (arm64; backup `SingWS-1.0.1.9-pre-1.0.1.10-20261026.app`; Intel folder `local-installs/intel-1.0.1.10`; the Rust shell with all dialogs also installed, backup `SingWS Shell-pre-dialogs-20261026.app`; the next build is 1.0.2.0). **1.0.1.9 was built LOCALLY ONLY (both DMGs in the repo root, `local-installs/intel-1.0.1.9`; not tagged, uploaded, committed as a release or pushed; the suite passed 2085 tests; the Intel build needed `SINGWS_NATIVE_PYTHON=.venv-build-arm64/bin/python` because `.venv-repair` is gone). **1.0.1.8 is a DRAFT** GitHub release (tag `v1.0.1.8` pushed, both DMGs uploaded and size-verified, `main` NOT pushed, manifest not live): publish with `gh release edit v1.0.1.8 --draft=false --latest`, then `git push origin main` (and `git -C SingWS-Server push origin main`). The operator said "not yet" on 2026-10-26. `local-installs/intel-1.0.1.8/` holds the Intel folder (install_on_intel.sh, check_launch.sh, after_show.sh, DMG + sha256). Code newer than the 1.0.1.8 build (committed, in no installer): the relay's background-music fields (`bg_playing/bg_volume/bg_index/bg_track`) and the live Music tab, EQ tab, music/settings panels' later changes: they need the next build (1.0.1.9).

**What 1.0.1.7/.8 contain.** Rust evidence collectors ON by default through a one-time settings migration (`rust_evidence_defaults_migrated`: all shadows, `publish_live_state`, `shell_commands: dry_run`, the two A2 drives; Python still wins every disagreement); the KaraFun-end shadow fix (the monitor now feeds the machine Python's expected-end timer as `expected_end`); the native-memory probe (`native_memory.py`, `[MEMORY-NATIVE]` lines: macOS `footprint` categories at launch, every 5 min and each song start/end); 1.0.1.8 adds `queue.add_song` (library song by id, quiet add, refuses limit / locked rotation / duplicate / missing file) and `library.search` (read-only, rows only, never paths).

**Show evidence (Intel Mac, 2026-10-25, 1.0.1.6, 4.5 h, 43 songs).** media-end drive 37/37 agreed; KaraFun-end 4 of 6 disagreed (cause found and fixed in 1.0.1.7, needs a real show to confirm); queue/plan/wire/store shadows CLEAN; settings shadow clean; watchdog never exercised; shell commands not used. Memory: 887 MB at launch, 1,577 MB before any karaoke song (BGM only), +342 MB on the first song, flattening near 3.0-3.2 GB, Python blocks flat: native growth; the probe will name the category.

**Analyse a show:** `python3 tools/show_report.py <zip from after_show.sh>` (joins the pre-midnight rotated log `singws_YYYY-MM-DD.log.YYYY-MM-DD`, prints shadows, drive agreement, every KaraFun-end disagreement with its explaining lines, the memory trail and native-memory growth). The plan for the next show and what flips each switch: `docs/handoff/2026-10-26-next-show-checklist.md`.

**Server (production, deployed by the operator):** relay `/var/www/wskar-relay` (Node, `wskar-relay.service`) extended on 2026-10-25 with host-control rooms and the HMAC browser token (`server-deployments/relay-host-controls/`, undo: `/root/singws-chat-deploy/relay-host-controls-20261025T203200Z/rollback.sh`); web remote rotation editor deployed 2026-10-26 (`server-deployments/web-remote-queue/`, undo `.../web-remote-queue-20261026T152657Z/rollback.sh`). **Written, NOT deployed:** `server-deployments/web-remote-add-song/deploy.sh` (the ADD A SONG section; SingWS-Server commit `cdead23`, local only). The relay refuses connections without `app_version` >= 0.3.0.1 for apps; browsers (the shell, the phone page) are exempt. `server-deployments/` is git-ignored like the other deploy scripts.

**Rust shell** (`rust/crates/singws-shell`, Qt Quick, installed at `/Applications/SingWS Shell.app`, built by `rust/package_shell.sh OUT`, universal, signed with the local certificate only: the operator has NO Apple developer account, so there is no notarization step and none is planned; another Mac opens it with right-click > Open the first time): tabs Library (typo-tolerant search; Add button per result), Singer history, Rotation, Controls (live: PIN login, transport, rotation edits, seek/volume), Music, EQ, Settings (never shows keys/PINs/tokens). The installed shell predates Music-live, EQ and Add: rebuild with `rust/package_shell.sh` and ask before installing. Every read-only panel is parity-tested against the app's real code (tools/*_parity.py) and mutation-tested.

**Test hygiene learned the hard way.** (1) A full suite run (about 13 min, 2049 tests) must use its own process id when waiting (an old 36-hour-old unittest process once made a wait loop look busy). (2) An unhandled exception in a Qt slot used to open a modal dialog and hang the run forever; `_test_profile.py` now turns every QMessageBox static into a non-blocking no-op. (3) `test_bgm_master` leaves `QTimer.singleShot` replaced by a recorder and some later tests only pass because real timers never fire: do NOT "fix" that leak without fixing them (conftest.py documents it); `test_bgm_stop_fade` takes the real timer captured at import time. (4) `test_shell_add_song` patches `song_index.db_path` and restores it in `tearDownModule`.

**Still open.** Real-show evidence for KaraFun-end, watchdog and shell/phone dry-run; then `apply` mode (steps in the checklist); the rest of Stage E (queue editing beyond live controls, TV window built; karaoke display window documented, not built; dialogs: Key, Speed, Rename, Brand priority, Direct Message and Replace Track built; phrase start is dead code and library locations is deliberately not remote); moving the remaining logic to Rust; the Python-free package; a real-Intel run of the Rust shell. Do not remove any Python rule before clean real-show reports.

## 2026-10-24 SHOW-LOG MEMORY FOLLOW-UP (the telemetry half is DONE: see the probe above; the A/B rehearsal and any cache/buffer change still wait for the probe's evidence)

The latest 1.0.1.4 show reached about 2.52 GB RSS with flat Python blocks,
widgets, timers, threads, and file descriptors. The evidence points to native
high-water allocations rather than a Python/UI-object leak, but the run differs
from the lower-memory 1.0.1.3 comparison in Qt Quick surfaces and audio mode.
Do not change playback or rendering during the current Rust work. Afterwards,
add opt-in native-memory telemetry and run the documented Quick-surfaces A/B
rehearsal before changing the mpv cache, Qt Quick lifetime, or ScreenCaptureKit
cleanup. Full evidence and acceptance gates:
`docs/handoff/2026-10-24-show-log-memory-followup.md`.

## VERSION POLICY (operator instruction, 2026-09-29)

**Do not bump the version for test builds.** 1.0.0.7 (re-released 2026-10-03 evening) is the latest release; rebuild for testing without changing it
and bump only when the operator says release. (1.0.0.5 was published 2026-09-29 and re-released with host chat on 2026-09-30.)
Iron rule: iCloud "Desktop & Documents" sync is ON and the project folder is ~24 GB, so builds make fileproviderd/cloudd/bird
saturate the Mac (load average >50) and cause video slowdowns while the capture itself logs a steady 29 fps. Do not build while the
operator is testing playback. Menu bar hidden on the virtual test screen in full screen is BetterDisplay's max-level overlay, not
SingWS; the operator decided full screen works as is.

## RELEASED 1.0.1.4 - 2026-10-22, RE-RELEASED TWICE the same day (published, latest; `main` pushed; installed on this laptop (Apple Silicon) = the FINAL build, operator: "works"; Intel Macs NOT updated)
Operator: "full commit push build and release" (bumped 1.0.1.3 -> 1.0.1.4 so auto-update reaches a friend's slow Intel Mac), then "build and release under the same version" twice. **Final assets** (tag `v1.0.1.4` force-moved to the last release commit): arm64 `e09ab63e...` (128,633,725 B), x86_64 `a49a2f40...` (157,052,481 B), plus `SingWS-1.0.1.4-media-runtime-source.tar.xz` (the unchanged source offer, renamed). Installed arm64 exe `4e7066bd...` = the DMG's. The two earlier 1.0.1.4 sets (`7a1e10e6.../621eff7c...` and `a45dd81d.../0290e4a9...`) are superseded: anyone on them must download again (same version number, no auto-update prompt). Backups of the previous installs: `local-installs/20261022-before-final-1014/` and `.../20261022-before-second-rerelease/` (private, git-ignored, contain credentials). Verified for the final builds: re-downloaded `latest/download` SHA-256 and sizes equal `docs/release.json`, Pages serves them, hdiutil valid, strict signature, version, right arch, bgm/dsp/video libs + `singws-analyze` bundled, no BASS, Intel min macOS <= 12.3 (353 Mach-O files), scratch-profile launches clean with clean shutdown (Intel under Rosetta), new code present and the removed Now Singing card absent in both frozen bundles. Full suite 1,642 pass. Apple Silicon needs macOS 13.
**Contents (since 1.0.1.3):**
- **Fixes:** BGM resumes after a song even if Play was never pressed this session (`_start_bg_with_fade` gate also opens once a karaoke song has played: `_karaoke_played_this_session`, read from `__dict__`; a blocked resume logs `[BG-HANDOFF] resume blocked`); the Rust karaoke voice is no longer dropped when only the PICTURE is slow to load (`mpv_karaoke_transport._voice_step`: the voice's 4 s counts from when the picture is loaded, hard cap 20 s; found in a friend's log where `detected media format=cdg` came 1-2 s AFTER every fallback); **end-of-song audio end measured from the MP3's own length** (ZIP duration hints come from the CDG's SIZE = graphics length, so on a disc whose graphics stop a minute short, e.g. CC "Mr. Crowley", `audio_end = hint - trailing` put the BGM fade-in a minute early; `_arm_audio_end_floor` now uses the library record's audio duration or `probe_duration_seconds` of the extracted MP3, same rule for ZIP and loose CDG+MP3; operator: "zips shouldnt take a different path"; NOT yet confirmed against the real Mr. Crowley file or a show log); selected queue row highlighted in the current/next singer cards too (the band was tied to the soft-tint condition); singers with no song dimmed to grey; DAW state for KaraFun songs (real artist/title, KaraFun clock for position/duration/countdown, DAW seek via Skip 10s); hero time-left keeps its minus; idle-screen music card near-solid; `[PLAYNEXT-STEPS]` log line when a song start takes > 500 ms (`_StepClock` in `play_next_file`); the Now Singing card was REMOVED.
- **New UI (operator requests this day):** the host preview's transport bar (`PreviewControlsWindow`) is **draggable** inside the picture (position kept as fractions in setting `preview_overlay_frac`; drags snap back within 28 px of the default, on double-click, or from its right-click menu), **more see-through** (alpha 184 -> 140), and **hidden until the pointer is over the preview** (`PreviewWindow.poll_overlay_hover`, a 300 ms cursor poll: the idle-timer test allows nothing faster than 250 ms; fade in/out; stays up while dragging or its menu is open; setting `preview_overlay_autohide` default on, switchable from its right-click menu); the hero **spinning record is a failsafe button** (click = play/pause, Shift-click = stop, through the transport buttons' own handlers; asks first, setting `ui_record_confirm` default on, Settings > Display checkbox); **Shift-click on the Play button** restarts the song that is on from the beginning without a prompt (and resumes if paused; KaraFun and an idle player are untouched). Project rule re-learned: NO `PointingHandCursor` anywhere (`test_ui_uses_the_system_arrow_cursor`).
**Seen on screen / by the operator:** the bar's drag, snap, reveal and fade were driven in the real window with a faked cursor and looked at (a real screen capture of the revealed bar over the preview); the operator then installed the final build here and said "works". NOT seen: transparency over real lyrics (operator can tell me to lower alpha further), the Mr. Crowley case, the new build on any Intel Mac.
**Open / next:** (1) read `[PLAYNEXT-STEPS]` from the friend's slow Mac (8 GB, 4-core 2.7 GHz i7, macOS 12.7, library on an external "Transcend" drive): `ui_songstart_play_next` averaged 2.2 s and peaked 7.9 s on the GUI thread with nothing logged inside; (2) `ui_tick_live_state_polish` ran 5,310 times at 34 ms on that Mac (~3 min of GUI time a night; styles re-applied every tick, left alone on purpose); (3) the server repo `SingWS/SingWS-Server` is clean and equal to origin (`84ed134`); nothing deployed this round; a stale copy at `~/Documents/SingWSPro/SingWS-Server` is far behind, do not deploy from it; (4) this laptop is Apple Silicon, so the Intel build still needs a real Intel rehearsal; (5) the Mr. Crowley fix needs one CC ZIP song played on the Intel Mac with `[END-AUDIO]` lines read afterwards.

## INTEL SHOW 2026-10-17/18 on 1.0.1.3 (same exe `da64ab4b...`; log `singws_last_show_2026-10-18_01-30-34.log`, 21:20-01:30, 249 min, one run): CLEAN, no KaraFun songs this night
50 songs on the Rust karaoke voice (`[KARAOKE-RUST]` 50, no fallback lines), 0 tracebacks, 0 ERROR/WARNING lines, 0 FREEZE_DETECTED. `[AUDIO-DIAG]` 249 minutes / 1,400,666 blocks: EVERY line over_budget 0, gaps>100ms 0, gaps>500ms 0, mixer_stalled_polls 0 (better than the night before, which had one imperfect minute). Song-end handler: 49 logged, avg 144 ms, max 372 ms. GUI stalls over 1 s: only 2, both in the first 10 s after launch (5.4 s and 1.0 s, system load 15 with the Mac just started; none afterwards). "Cannot start background music ... is_playing=True" lines (5 seen) are the benign case where the BGM overlap was already running at song end. Pads: 1 press logged on the Rust backend. **Memory:** rss 1,482 MB at the first song start, 1,800 MB after the first song (the ~320 MB first-song step again), 2,291 MB at song 50 = about +10 MB/song afterwards, ~+120 MB/h; widgets flat (448-470) and py_blocks_k flat (5,998-6,060k): native growth, not Python/Qt (the previous night: ~+240 MB/h). Two nights now agree: growth is slow, native, and not a leak in Python objects.

## INTEL SHOW 2026-10-16/17 on 1.0.1.3 (installed exe `da64ab4b...`; log `singws_last_show_2026-10-17_01-37-30.log`, 21:30-01:37, 247 min, one run, no restart): CLEAN
51 songs on the Rust karaoke voice (no fallback lines), 0 tracebacks, 0 FREEZE_DETECTED. `[AUDIO-DIAG]` 247 minutes / 1,389,388 blocks: gaps>100ms 0, gaps>500ms 0; ONE imperfect minute at 23:24:12 (over_budget=2, slowest block 17.7 ms, mixer_stalled_polls=2, gap_max 0 ms): that minute contains the KaraFun launch for Bill F / Freddie Scott (23:23:15-25: app launch, search, capture start, 3 s BGM fade-out) and the stalls around it, so it is most likely a scheduling hiccup under GUI/KaraFun load; nothing else in the window is wrong and it was not repeated in 246 other minutes (the operator did not notice any pop or dropout there). KaraFun: 2 songs, both FOUND on attempt 1 (6-7 s query to result). Song-end handler: 50 logged, avg 139 ms, max 367 ms. GUI stalls over 1 s: only 3, all within 2 min of launch (21:30:12 8 s with system load 79 and Notification Center/chronod busy; 21:30:14 1.6 s; 21:31:54 1.2 s); none after. **Memory (`[MEMORY-SONG]`, 105 lines):** rss 1,516 MB at the first song start, 1,868 MB at its end (a ~350 MB first-song step), 2,473 MB at the last song end = about +14 MB/song, ~+240 MB/h afterwards; `widgets` flat (448-464) and `py_blocks_k` flat (5,994-6,040k), so the growth is NATIVE (mpv / Rust / Metal), not Python/Qt objects. Earlier Intel nights grew ~350-470 MB/h (different build and loops). No change made; revisit only if a longer night runs into memory pressure. The log header mentions old crash_report files from 2026-10-10 (stale pad-crash reports bundled into the export, not new crashes).

## INTEL MAC TEST RESULTS - 2026-10-11 (1.0.1.1) and 2026-10-16 (1.0.1.3), the dev Mac IS the Intel Mac (i9-8950HK, x86_64)
**1.0.1.1, installed 2026-10-11 ~20:56, operator rehearsal 21:05-21:15: "all works perfectly"; log agrees.** CDG + MP4 songs both logged `[KARAOKE-RUST] the Rust audio engine plays this song` (no fallback), `[VIDEO-BRIDGE] using the Rust video bridge`, `karaoke_render_thread=on`, `[BG-BASS] Rust background engine ready platform=macOS Intel`, `[MASTER-AUDIO] ... engine=rust`; ~25 soundboard presses all `backend=Rust` (layered rapid hits included); 20 min of `[AUDIO-DIAG] master-dsp[rust-engine]` = over_budget 0, gaps 0, stalls 0 (mean 9-13 us, max 103 us); 0 tracebacks, no FREEZE_DETECTED, no new crash reports; song-end handler 317 ms (in line with earlier Intel shows). Four GUI stalls over 1 s: two at launch (iCloud cloudd/bird busy), two at the first song start and during the pad barrage (SingWS cpu 255%/162%); one KaraFun catalog lookup timed out (4 s read timeout to wskar.com, a network blip). Lyrics-vs-voice sync, key/tempo/seek/pause, song end into BGM, TV picture and window resize/hide were judged by the operator's eyes and ears, not by me.
**1.0.1.3 (re-release of 2026-10-16, installed 10:57 that day), quick check 21:2x:** signature strict OK, x86_64, bgm/dsp/video/mpv-bridge libs all x86_64, no BASS in the bundle; scratch-profile launch (installed binary, `SINGWS_HOME` scratch) clean: Rust BGM ready, render thread on, `clean shutdown`, live log unmoved (8,341 lines). The operator's real 2026-10-16 log: 14 songs through the Rust karaoke engine, every AUDIO-DIAG line over_budget 0 / gaps 0, no tracebacks, no FREEZE_DETECTED, no fallback lines, no SingWS crash reports. **NOT checked:** the redesigned pages, pinned singer, glass ticker and dimmed singers on the real TV; memory growth over a full show (the Mac had been up 8 min). **After the next Intel show:** `grep MEMORY-SONG ~/SingWS/logs/*.log` (growth tracking `d_widgets`/`d_blocks_k` = Python/Qt objects; rss alone with flat blocks = native). Uncommitted at the time of writing: edits to `rust/crates/singws-video/src/core.rs` and `lib.rs` (not looked at, not in the installed build).

## REHEARSAL BUILDS 2026-10-16 05:48/05:51 (commit `dbfe05d`, NOT installed, NOT released, label stays 1.0.1.3): arm64 `4b7f13df...` (128,947,360 B), x86_64 `03148a7f...` (157,862,395 B)
Supersede the 05:35 hashes below. Added the karaoke-screen **Now Singing card** (REMOVED again 2026-10-16 at the operator's request: class, setting, checkbox and hooks are gone; these builds still contain it) (`ui_singer_card`, was default on: `SingerCardWindow`, a see-through window ordered like the ticker, lower left for the first 8 s of each song; hooked 900 ms after each song-start memory hook). All ten redesign/ui settings default ON (verified on fresh-profile launches). Verified: DMGs valid, signed, arch, libs, no BASS, Intel min macOS <= 12.3, clean launches. Full suite 1,616 passed; 3 failures (two `test_show_screen_vfx` outro timing, `test_mp4_through_the_real_transport`) pass when run alone: load flakes. NOT seen: singer card on a real TV or on Intel, real data in the new pages, pinned singer with a live queue. When releasing as 1.0.1.4: the Apple Silicon floor is macOS 13, fix any "12.3" wording for arm64. After the next Intel show: `grep MEMORY-SONG` for the memory growth.

## REHEARSAL BUILDS 2026-10-16 05:35 (commit `9d2a355`, repo root, NOT installed, NOT released, label stays 1.0.1.3): arm64 `0e195cf3...` (128,954,316 B), x86_64 `8b6464e2...` (157,862,013 B)
Contain every redesign (all ON by default), glass ticker, pinned current singer, per-song memory log, arm64 numpy 11.0 wheel (arm64 floor macOS 13). Verified: hdiutil valid, strict signature, arch, bgm/dsp/video libs + analyzer bundled, no BASS, Intel min macOS <= 12.3 (707 files), fresh-profile launches clean (Intel under Rosetta) with all nine ui settings True and a clean shutdown; the one full-suite failure (`test_karafun_lifecycle`, the memory hook on a stand-in app) was fixed and re-run (the full suite was last run before that one-line fix: 1,615 passed). NOT seen: real data in the new pages, the pinned singer with a live queue, the ticker on a TV, anything on a physical Intel Mac. Install by hand (same version label, no auto-update).

## 2026-10-16 (later): everything on by default + audience ticker + pinned singer + per-song memory log (committed + pushed; rehearsal DMGs built earlier today do NOT contain the last two)
All redesign settings default to ON (`ui_show_redesign`, `ui_preview_overlay`, `ui_bgm/history/waitlist/chat/dialogs_redesign`, `ui_ticker_glass`, `ui_queue_pin_current`); the hero sync timer is 250 ms only while a song plays (1 s idle) because the idle-ticker test caught it. **Ticker style B** (`ui_ticker_glass`): glass pill inside the same opaque bar for the painter ticker (Intel) and the QML ticker, rounded purple countdown, rounded lime SPECIALS tag on the rotation screen; painted only, window and stacking untouched; NOT seen on a real TV or on Intel. **Pinned singer** (`ui_queue_pin_current`): the current singer's card (+ songs) is drawn once in `queue_pinned_view` above the queue and its rows are hidden in the list with `setRowHidden` (hidden rows keep their index; the queue model is never reordered or edited); known quirk: Move Up/Down past a hidden row takes two presses. **Per-song memory trail:** `[MEMORY-SONG] phase=start|end n= rss_mb= d_rss= py_blocks_k= d_blocks_k= widgets= d_widgets= timers= threads= fds= singer=` at every native and KaraFun song start/end (`_log_song_memory`; cheap counters only). Read it with `grep MEMORY-SONG` after the next Intel show: growth that tracks `d_widgets` or `d_blocks_k` is Python/Qt objects, growth in rss alone with flat blocks is native (mpv/Rust/Metal). The karaoke-screen "singer card" in the mockup was only an idea (a new overlay), not built.

## PAGE REDESIGNS 2026-10-16 (committed + pushed, NOT built, NOT installed, NOT released; all off by default, each with its own Settings > Display checkbox)
Mockups: `design/mockups/pages_redesign.html` (operator: "i like those all a lot", ticker style B, Network + Settings wanted). Built in order: **BGM** (`ui_bgm_redesign`, `BackgroundMusicManager.apply_bgm_redesign`, `BgmPlaylistDelegate`), **Singer History** (`ui_history_redesign`, `_apply_ui_history_redesign`, `HistoryRowDelegate`, admin tools fold behind a toggle), **Waitlist** (`ui_waitlist_redesign`, `WaitlistRowDelegate` parses the row text), **Chat** (`ui_chat_redesign`; the message bubbles are generated HTML and keep their look), **Dialogs** (`ui_dialogs_redesign`: Network, EQ, Settings and the other dialogs get an extra stylesheet appended inside `dialog_stylesheet`, applies the next time a dialog opens). Same method each time: styles + a row painter only, every handler untouched, off restores the stylesheets/delegates exactly (checked on screen: 0 differing pixels on BGM, History, Waitlist, Chat), CSS lives in `singws_theme.py` (`bgm_styles`, `history_styles`, `chat_styles`, `dialog_extra_css`), `_set_css` is the one inline setStyleSheet call, token-ratchet baselines lowered (321 inline / 5 radii / 189 hex). Tests: `test_bgm_redesign.py`, `test_history_redesign.py`, `test_waitlist_redesign.py`, `test_chat_redesign.py`, `test_dialogs_redesign.py`.
**NOT done / not verified:** the audience screens (ticker style B, show screen singer card, rotation screen): deliberately last and separate because they sit on native video layers (AGENTS rules 4 and 6: look at them on the real TV, never change surface ordering mid-show). Real drags in the BGM list, a real library of singers (History) and real waitlist rows were not seen (fabricated rows in a scratch profile only); Intel not run.

## NEXT (operator, 2026-10-16): redesign order BGM tab -> Singer History -> Waitlist -> audience ticker / show screen / rotation screen
Each needs the operator's mockup first (the Show tab's mockup file was lost when the scratchpad was cleaned), behind its own off-by-default setting, off = original verified on screen. **Waiting on the BGM mockup.** Committed but NOT built (for 1.0.1.4): hero subtitle two-line cap, chips never overlap, hero name steps down to fit (`05188bb`, `9591bd2`); `.venv-build-arm64` now has numpy 2.5.3 (macosx_11) and scipy 1.18.1 (macosx_12) wheels with bundled OpenBLAS so the arm64 floor drops from macOS 14 to 13 (Qt 6.11 itself needs 13; 12.3 would need a Qt downgrade; the build script's 14.0 check still passes). Open: Intel stalls at 00:55 and memory +1.1 GB/h on the 2026-10-16 Intel show (no older Intel log on this Mac to compare).

## RELEASED 1.0.1.3 - 2026-10-15 (published, latest; main pushed; the redesign is OPT-IN; the arm64 rehearsal build installed here is the PREVIOUS commit, not this release; Intel Mac NOT installed)
Operator: "build and release for both intel and silicon". Tag `v1.0.1.3`. arm64 `07c0ffe3...` (111,841,826 B), x86_64 `fff9c86b...` (157,003,167 B) plus `SingWS-1.0.1.3-media-runtime-source.tar.xz` (the unchanged GPL source offer, renamed). Verified: re-downloaded `latest/download` sizes and SHA-256 equal `docs/release.json`; both DMGs hdiutil-valid, strict signature, version 1.0.1.3, right arch, bgm/dsp/video libs + `singws-analyze` bundled, no follow exports, no BASS; Intel min macOS <= 12.3 (707 files); scratch launches clean with clean shutdown (Intel under Rosetta); live log unmoved. Full suite 1,590 pass (a test-cleanup bug that hung it at 43% was fixed: redesign tests no longer close a leftover KaraokeApp window). The Intel build needs `SINGWS_NATIVE_PYTHON=$PWD/.venv-build-arm64/bin/python SINGWS_BUILD_PYTHON=$PWD/.venv-build-intel-rosetta/bin/python ./build_singws_mac_intel.sh` on this Mac (`.venv-repair` is gone). The arm64 DMG is ~27 MB smaller than 1.0.1.2's with the same file count (packaging/compression difference, not investigated).
Contents: the opt-in Show tab redesign (see the section below), Lock beside Clear, whole-card tint for the current singer, blank hero title with no singer, overlay bar stays visible. Not tested: Intel hardware with the redesign (record animation CPU), the other tabs (not redesigned).

## SHOW TAB REDESIGN REHEARSAL - 2026-10-15 night: installed arm64 build `8b2f2bc4...` (DMG `5c1398d9...`, commit `a954a00`), operator: "works now"
Operator rehearsed on the real profile with a real MP4 song: Settings switches, Lock (rotation mode only, left of Clear), queue/Up Next, record spin, preview + overlay bar all confirmed working. Two bugs found and fixed along the way: the overlay window did not appear when launched with the redesign saved ON (`_preview_overlay_resettle` now runs 1.2 s after launch), and the bar disappeared when the app went to the background / the show screen opened (WA_MacAlwaysShowToolWindow + a 1.5 s guard calling `place_overlay`). Pushed to main; NOT released; version stays 1.0.1.2; Intel not tested (CPU cost of the record animation unmeasured there).

## FUTURE (operator, 2026-10-15, NOT now): redesign the audience ticker, show screen and rotation screen like the Show tab
Same approach as the Show tab: mockup first, off-by-default setting, off = original look verified. Not started. Other host screens (BGM, Singer History, Chat, Waitlist, Network, EQ, Settings) also still to do.

## SHOW TAB REDESIGN - 2026-10-15, committed locally (not pushed), NOT built, NOT installed, NOT released; off by default
Setting `ui_show_redesign` (Settings > Display > "Use the new Show tab layout"; default False; applies live; off = today's look exactly). Built to match the operator's mockup (`scratchpad/show_redesign.html`, rendered with headless Chrome for side-by-side checks). Everything lives behind `_apply_ui_show_redesign()` (+ `_apply_redesign_polish`, `_apply_redesign_right_column`, `_apply_redesign_bg_card`, `_fit_right_column`).
**What it contains:** hero card (14 px purple gradient, vinyl record that spins only while a karaoke track plays, glowing ring, bigger name, level meter on the name's baseline, thin progress bar with glow; the four hero buttons are hidden and replaced by a LAST / NEXT readout; the transport buttons live in the right column); queue as one card per singer (number chip centred on the card, muted song lines, Long badge for songs of 5:00+, whole card lights up when any row is selected and the exact row gets a band); "5 singers . 27 min . CLASSIC" beside UP NEXT; header status as four pills; library: filter pills (All/KaraFun/Local/MP4, view-only), card rows with company pill (KaraFun/SC/CC/KV...), duration and a "+" that runs the double-click add flow, magnifier in the search box, song count when an index exists; right column in the mockup's order (preview card with the video inset, transport bar, TEMPO and KEY row cards, SOUNDBOARD with coloured pads, music card with an interactive 3-track Up Next list: drag to reorder + Queue Next/Move to End/Remove, all through the BGM tab's own playlist); glass cards, page glow, glass bottom nav, letter-spaced caps labels (`SpacedCapsLabel` draws its own spacing).
**Rules kept:** every new control calls the existing handlers; no native video surface was overlaid (the preview video is only inset by 8 px of margin); nothing is stored differently. Inline-stylesheet ratchet is at its baseline (323): new styling goes through the shared loops in `_apply_redesign_polish`.
**Tests:** `test_show_redesign.py`, `test_queue_cards.py`, `test_library_rows.py`, `test_library_filter.py`, `test_header_chips.py`, `test_bg_upnext.py`, `test_redesign_right_column.py`, plus additions in `test_vinyl_avatar.py`; each was checked to FAIL against the broken behaviour it guards. Full suite run 2026-10-15 before the last tweaks: 1,629 tests, failures only the known stop-fade timing flake and a flaky Rust karaoke voice timing test (fails intermittently on HEAD without the redesign too).
**Preview overlay (experimental, separate switch):** `ui_preview_overlay` (Settings > Display, default False, only with the redesign on, macOS only) rounds the HOST preview video (CALayer corner radius via PyObjC on the native mpv view and its subviews) and puts the transport row on top of it (a native QFrame child of the preview window, raised after every native surface change via `_refresh_mpv_video_views` -> `_preview_overlay_resettle`). The audience window is not touched. Seen working on screen with a real clip playing through the real bridge in the real app (scratchpad `ui_realvid.py`, `round_probe.py`); a first attempt with a FAKE native widget showed the opposite (covered, mask ignored), so only real-view results count. NOT verified: a real CDG and the audience window with it on; behaviour across hide/show of the host window, resize, and a long song. Off restores the row and square corners (guard tests).
**Preview sizing (final form):** the host preview box is 16:9 of the column's width (`_fit_preview_aspect`, from the column splitter width), its picture fills the box, it follows the column when the user drags the column splitter wider/narrower, and any spare height sits in a quiet spacer below the music card (`_right_spacer`). When a window is too short for that, dark side bars keep the picture in proportion (`PreviewWindow._apply_video_margins`). The overlay bar is a translucent rounded native layer (`_style_overlay_layer`). The UP NEXT summary no longer shows the ROTATION/CLASSIC word.
**Overlay is now its own window (final form):** `PreviewControlsWindow` (frameless Tool window, WA_TranslucentBackground, slate 72% bar, radius 20) ordered just above the main window like the audience ticker (`_order_overlay_above_host`: same level, hidesOnDeactivate off, NSWindowAbove the host), placed from global coordinates by `PreviewWindow.place_overlay` and re-placed by `WindowFollower` when the main window moves/resizes/minimizes/hides. A child widget CANNOT be see-through over the native mpv view (Qt composites black behind it), which is why. Verified on screen over a real playing clip (video visible through the bar). NOT verified: other apps' windows in front of the host, Spaces/fullscreen, the second display.
**Self-test on this Mac with a REAL CDG (`scratchpad/ui_selftest.py`, silent):** plays at 1x; tempo 125%/80% advance 2.5 s/1.6 s per 2 s; key changes keep speed; seeks land; the overlay stays inside the preview and follows window resizes; hides on minimize and returns on restore; all four transport buttons receive real mouse clicks inside the overlay window; a pad press does not disturb playback; overlay off, redesign off and redesign back on while playing all keep the video running. (The preview stays visible on the other tabs, so the overlay correctly stays too.) **CPU cost found and cut:** the redesign first cost ~+25 points of one core while a song played (original layout ~30%): the full-window backdrop widget (+9) and the 60 fps record spin (+24). Now the window blits a cached backdrop from its own paintEvent and the record runs 30 fps spinning / 12 fps idle: about +4 idle ring, +14 spinning vs the original layout on this Mac. Intel not measured; the Settings checkbox 'Animate the record' turns the animation off (~-17 points).
**Window size:** with the redesign on the smallest window is 841 px tall (old layout 828): the music card's Up Next shows two rows and no hint below 960 px of window height, three rows and the hint above it (`_bg_upnext_adapt`, 250 ms hero sync); found by measuring `minimumSizeHint` and overlaps at 1280x720 / 1440x820 / 1728x984 (`scratchpad/ui_sizes.py`).
**Off = original (verified):** `scratchpad/ui_offcmp.py` runs the pre-redesign commit 658ee9d and HEAD with the setting turned ON then OFF and diffs every visible widget's geometry/stylesheet/text: now identical except one invisible layout detail (the UP NEXT label's width). Found and fixed leftovers: transport and BGM button sizes/fonts/spacing (now recorded the first time the redesign takes over and restored: `_redesign_remember` / `_redesign_restore`), search box height, hero text lines, kicker colour, splitter style. **Pre-existing bug found (not fixed, task spawned):** `_reformat_lists_now` drops the queue's CUE/NOW/SKIP tags on any window resize (reproduced on 658ee9d).
**NOT verified:** a real song through the redesigned Show tab (CDG + MP4: preview inset, record spin, progress glow, key/tempo, seek, a pad press); the audience windows and ticker with it on; the record animation cost on the Intel Mac (measure before any show); real-mouse drags in the queue and the BGM list (only synthesized drops tested); a real library search. Scratch profiles used for screenshots: `/private/tmp/singws-ui-home`, `/private/tmp/singws-ui-multi` (fabricated data). Favorites pill deliberately omitted (no favorites feature).
**Other screens (BGM, Singer History, Chat, Waitlist, Network, EQ, Settings, audience rotation/karaoke windows) are NOT redesigned yet.**

## RELEASED 1.0.1.2 - 2026-10-12 (published, latest; main pushed; NOT installed on this Mac (still 1.0.1.1) or the Intel Mac)
Operator: "build new version, and release." Release commit `7d37a9b`, tag `v1.0.1.2`. arm64 `e9945820...` (138,850,533 B), x86_64 `c39d3e38...` (156,925,287 B), plus the same media-runtime source offer renamed `SingWS-1.0.1.2-media-runtime-source.tar.xz` (runtime unchanged). Verified: re-downloaded `latest/download` sizes and SHA-256 equal `docs/release.json`; Pages manifest serves 1.0.1.2. Both DMGs: hdiutil verify, strict signature, version 1.0.1.2, right arch, bridge/bgm/dsp libs bundled with no follow exports, no BASS, `singws-analyze` present, Intel minimum macOS <= 12.3 (707 files), scratch launches clean with clean shutdown (Intel under Rosetta), live log unmoved. Full suite 1,582 run: two issues, both explained (stop-fade test is a timing flake under load, passes alone; `test_karaoke_engine_selection` source guard was stale, fixed).
**Contents:** rotation rail keeps its scroll position across queue refreshes and starts by itself (was fade-out/reset and could sit still), Settings > Library Tools buttons in two columns (were clipped), parked follower mode removed from the Rust video bridge. Not seen on screen by me: the rail scroll and the Library Tools layout (tested headless / in a replica); the follower removal had no on-screen rehearsal (31 bridge tests with real CDG/MP4 pass).
**Intel show of 2026-10-11/12 on 1.0.1.1 (log read 2026-10-12):** only the last 51 min were in the export (00:55-01:46): 8 karaoke songs all on the Rust voice, 0 tracebacks, 0 fallbacks, over_budget 0, gaps 0; operator says sync, key/tempo, song ends, ticker and pads all perfect over the whole show. **Open:** the app was launched at 00:55:09 and the operator says he did not restart it; cause unknown (crash report check on the Intel Mac not done: `ls -lt ~/Library/Logs/DiagnosticReports | grep -iE "singws|python"`).
**Not removed in the cleanup on purpose:** the per-song mpv-audio fallback, `key_engine`/rubberband (compiled into libmpv; the Objective-C bridge still uses it).

## Singer notifications auto-clear - 2026-10-05 (server code committed and pushed; operator says it has been deployed, as of 2026-10-12; not re-verified live)
Operator: notifications on the server should clear after ~18 h, or go away once seen. Server `a795678`: every singer notification (stage cues AND host/singer chat messages) now expires with the venue's
retention (`chat_retention_hours`, default 18, the same setting that clears room chat) - on every singer fetch (`purge_stale_singer_notifications`) and in the hourly `tools/chat_cleanup.php`
(`purge_expired_singer_notifications`). Opening the singer page's Notifications panel sends `mark_seen=1` (`singer_session_ui.js?v=15`): what it showed gets `read_at`, and rows with `read_at` are no longer listed
(the rows are kept, so the host's Host chat conversation is intact; the singer's own replies, inserted already-read, no longer clutter the panel). Also fixed: the delivered-at update mixed named and `?`
placeholders and only updated some rows (documented SQLite3 behaviour), so the existing "cleared 15 min after delivery" rule now applies to every stage cue. Old rule "chat is NEVER auto-deleted" in
`tools/test_singer_notification_expiry.php` was changed to the new rule; new `tools/test_singer_notification_retention.php` (endpoint, seen marking, host chat intact, per-venue retention in the cron). All 9 PHP suites pass.
**To go live:** operator runs `server-deployments/notification-expiry/deploy.sh` (five existing files; checks live == the previous commit's files first, backs up, php -l, hashes, undo script). Old singer pages (cached JS) keep working but only get the 18 h expiry.

## Bug reports to the developer - 2026-10-05 (server DEPLOYED and verified end to end; app code committed, NOT yet in any build)
Operator asked: permanent bug email to dan@wildstylekaraoke.com on every build (no recipient picker), sending only the LAST SHOW's log, not 3 days.
**Design:** the app never mails anything itself and holds no mail credentials (the app repo is public). It POSTs a sanitized ZIP to the venue's own server (`api/v1/support_logs.php`, venue API key
header); the server keeps a copy (`tenants/<user>/support_logs/`, newest 25) and mails it to the fixed address `SUPPORT_LOG_TO` in `api/v1/_support_mail.inc` via the Resend account password reset already uses
(`resend_email.inc`: untracked, git-ignored, live key; never print it). Limits: 12 MB, 6/hour and 30/day per venue, ZIP magic check; destination cannot be chosen by the app or request.
**App:** `_build_last_show_package` / `prepare_log_email_package` pick the last RUN of the app that lasted >= 10 min (a short relaunch to export logs is skipped), merged across the midnight rotation (files ordered by mtime,
not name), as ONE sanitized log with a header; `send_log_package_to_developer` posts it; Settings > Advanced > Logs & Crash Reporting now has "Send Last Show's Logs" and "Automatically send a bug report ... after a crash"
(default ON, `crash_auto_send_logs`). The recipient box, SMTP fields and all SMTP code are gone; the old keys (`crash_log_email_to`, `log_smtp_*`, including a saved mail password) are removed from settings.json at launch.
The venue API key field in Settings > Network is now always masked. Tests: `test_last_show_logs.py` (18+), server `tools/test_support_logs.php` (17 checks), 1,273 app tests + 96 native pass.
**Server deployed by the operator 2026-10-05** (`server-deployments/support-logs/deploy.sh`; undo path printed by the script under `/root/singws-chat-deploy/support-logs-<time>/rollback.sh`). Verified live from outside: no login -> 400 `missing_user`,
wrong key -> 401, GET -> 405, `resend_email.inc` and `config.inc` -> 403 over the web, and a real multipart upload with the venue key returned `{"ok":true,"stored":true,"emailed":true}`; the operator confirmed both the direct Resend test email and the
end-to-end email arrived. **Still needed:** a new app build installed (installed apps still have the old SMTP settings UI and send nothing to the server).
A real test email was sent 2026-10-05 through the exact server mail code (Resend accepted it); inbox/spam receipt to be confirmed by the operator. **SECURITY:** while reading `resend_email.inc` a session PRINTED the live Resend key into the
conversation: the operator must rotate it in Resend and update `resend_email.inc` on the server. Scans found no secret in the public repo (tree and history), the server repo history or any log. AGENTS.md now has a "Secrets never appear in output" rule.

## Cleaner artist/title on the background-music card — 2026-10-05, committed, NOT built/installed
`track_display.py` (new, pure Python) turns messy BGM file names into a tidy artist/title: drops track numbers ("01.", "00."), pack/album
middle segments ("Ultimix 330"), "(Ultimix By ...)" and trailing BPM, "[Official Video]"/"(Explicit)"/"(Radio Edit)" noise, fixes `Don_t`/`Lil_`,
"F."/"ft." -> "feat.", capitalises all-lowercase titles, and drops the duplicated half of "x- x". Good file tags win; junk tags (Unknown, Various Artists,
Track 01, URLs) are ignored and the file name fills gaps. Used by the audience idle card (`_get_idle_bg_overlay_info`, tags read once per track) and the host
panel (`_bg_track_title_artist`). Nothing is renamed on disk. Tests: `test_track_display.py`; full suite 1309 pass. Look at the card on screen with a few real tracks.

## RE-RELEASED 1.0.1.0 a THIRD time (second build on 2026-10-09) - Rust default; published, latest; NOT installed anywhere
Operator: "DO THE BUILD" after making Rust the default. App code = commit `588e4c8`; release commit `fd19fed`; tag `v1.0.1.0` force-moved (was `e8647fe`); DMGs replaced with `--clobber`; notes updated. arm64 `bf2cb239...` (137,067,939 B), x86_64 `3563ae66...` (155,438,313 B). Verified: re-downloaded `latest/download` SHA-256s equal `docs/release.json`; Pages manifest and download page serve them (took ~1-2 min to update). Both: strict signature, version 1.0.1.0, dylib has `singws_transport_step_json`, `singws-analyze` executable, Intel 708 Mach-O min <= 12.3 (arm64 is enforced at 14.0 by its build script, so the 12.3 check reports 431 exceed: expected), scratch launches clean with clean shutdown (Intel under Rosetta), live log unmoved. Supersedes the earlier 2026-10-09 hashes (`0e3fc657`/`5eb8ef20`) anyone may have downloaded: the same version number, so tell people to re-download. The operator TODO below still applies and now installs THIS build (Rust is its default; the venue Mac already had rust set).

## BGM limiter was dormant - FIXED 2026-10-10 (commit `07ca053`); rebuilt, NOT installed, NOT released, version stays 1.0.1.0
Operator asked that all DSP stages and the EQ be proven active for BGM AND karaoke. Findings: karaoke chain (lavfi `alimiter`) and the BGM EQ (ten BASS PARAMEQ bands) worked; the BGM master LIMITER in `singws_master_audio.py` / Rust `singws-dsp` was a smoothed-detector design that essentially never limited (the output clip at -0.1 dBFS did the work). Replaced in BOTH implementations by a look-ahead brickwall limiter (look-ahead = `limiter_detector_ms`, default 1.2 ms; guarantees output <= ceiling; stereo-linked; release `limiter_release_ms`). Cost: the BGM signal is delayed by L-1 samples (~1.2 ms) while the limiter is on; irrelevant for background music. Python-vs-Rust parity 3e-8. Tests: `test_master_limiter.py` (8), 7 new Rust `limiter_tests`; full suite 1,429 pass (live log unmoved). Proof tools (committed): `tools/master_dsp_stage_check.py` (needs `SINGWS_DSP_LIB=<dylib>`; all stages incl. limiter -1.00 dBFS on, matches Python), `tools/karaoke_dsp_stage_check.py` (all 8 stages on the real mpv af chain), `tools/bgm_eq_check.py` (all 10 bands). Analysis cache is path+mtime+size only, so switching engines never forces a rescan.
**Builds (repo root, git-ignored):** arm64 `d188e959...` (137,059,562 B), x86_64 `3397862c...` (155,441,816 B). Both: DMG strict signature, version 1.0.1.0, bundled `libsingws_dsp_ffi.dylib` code == the fixed build, `singws-analyze` present, bridge has render-thread exports; scratch launches clean (Intel under Rosetta). The x86_64 build needs NO env overrides: `SINGWS_BUILD_PYTHON=$PWD/.venv-build-intel-rosetta/bin/python ./build_singws_mac_intel.sh` (it rebuilds its own bridge; the Frameworks-intel-release override fails the runtime check). **Rollback for the Intel Mac:** `local-installs/20261010-intel-rollback/`.
**Next:** operator installs the arm64 DMG here and rehearses; then re-release both under 1.0.1.0 (procedure above); the Intel Mac gets the first test of this build at the show.

## Key/tempo now run on Signalsmith Stretch (operator decision 2026-10-11: blind test picked plain Signalsmith 10/15 vs rubberband 3/15, formant variant worst 12/15) - committed `5b83de2` + Intel runtime, NOT built into an installer, NOT released
Operator rule: **tempo must never change key.** New mpv audio filter `signalsmith` (`native/mpv_runtime/signalsmith/af_signalsmith.c` + C wrapper `singws_stretch.cpp` around the vendored MIT header, registered by `patches/mpv-signalsmith-filter.patch`, built by `build_runtime.sh`): pitch comes ONLY from `pitch-scale` (the key), tempo ONLY from mpv's `speed` (time ratio), so they cannot interact. The Rust bridge (`core.rs` `apply_audio_filters`) builds `signalsmith=pitch-scale=...` last in the af chain; if a libmpv lacks the filter it logs `signalsmith filter unavailable` and falls back to `rubberband` keeping the DSP chain. Setting `key_engine` ("signalsmith" default | "rubberband"), env `SINGWS_KEY_ENGINE` set at launch. The Objective-C bridge (fallback only) still composes rubberband; rubberband stays compiled into libmpv until the cleanup step.
**Proof (`tools/stretch_pitch_check.py`, pure two-tone signal through mpv offline, FFT pitch):** tempo alone 50-200% = 0.00 cents error at every speed; key alone within ~5 cents on a 440 Hz tone (about 1 cent at 1320 Hz; rubberband is ~0.01 cents on pure tones, Signalsmith is not exact but far below audibility); key+tempo together within the same bound; length within ~1% (a ~60 ms flush tail). Identical on arm64 and on the Intel library under Rosetta (`arch -x86_64 .venv-test/bin/python`, needs `SINGWS_MPV_FRAMEWORKS=native/mpv_runtime/artifacts/<arch>/Frameworks`). Tests: `test_key_engine.py` (4) and updated `test_rust_video_bridge.py`; full suite 1,458 pass. Run the checker WITHOUT `audio-pitch-correction=no` (that makes mpv resample and moves the pitch with the tempo: my harness mistake, not the filter).
**Built 2026-10-11 15:45 (arm64 only, NOT installed, NOT released):** `SingWS-1.0.1.0-arm64-installer.dmg` sha256 `d7cf758f...` (138,465,489 B): DMG app strict signature ok, bundled libmpv and video-bridge code identical to the freshly built ones (`otool -s __TEXT __text` hashes), Signalsmith filter present, scratch launch clean (`Rust background engine ready`, `clean shutdown`), live log unmoved. The x86_64 DMG in the repo root is OLDER (10:22) and does NOT have the filter. **Not done:** **real-song check on screen needed** (CDG + MP4, live key and tempo changes, seek, lyric sync, no clicks when changing either while playing); the Intel Mac has never run it; the cleanup (remove rubberband from the build, the `key_engine` setting and the fallback) waits for a clean show. Rebuild path: `./native/mpv_runtime/build_runtime.sh arm64|x86_64` (a transient curl timeout on the rubberband download just needs a rerun), then `./rust/build_video.sh`, then the installers. Old libmpv builds kept in `local-installs/20261011-libmpv-before-signalsmith/{arm64,x86_64}`.

## RELEASED 1.0.1.1 - 2026-10-11 evening (published, latest; main pushed; installed on this Mac = the PREVIOUS 1.0.1.0-labelled build of the same code, NOT this release; Intel Mac NOT yet installed)
Operator: "flip the default, push commit, build and release both installers to github" (so he can test Intel tonight). **`karaoke_audio_engine` now DEFAULTS to "rust"** (`"mpv"` in settings.json is the way back; any trouble falls back to mpv audio per song). Version bumped with `tools/release_version.py --set 1.0.1.1` (new number on purpose, per the standing "next release bumps to 1.0.1.1" note: auto-update will offer it). Release commit `917125b`, tag `v1.0.1.1` (annotated), pushed in the repo's own order: tag alone -> draft release -> upload -> size check -> publish (`--latest`) -> `main` last (38 commits pushed; scanned first: no sensitive files, no secret-looking strings). Assets: `SingWS-1.0.1.1-arm64-installer.dmg` `4d180696...` (138,533,351 B), `SingWS-1.0.1.1-x86_64-installer.dmg` `855f28eb...` (157,718,552 B), `SingWS-1.0.1.1-media-runtime-source.tar.xz` (48,792,192 B: the GPL source offer, rebuilt from the 1.0.1.0 package: same upstream archives (checksums verified against the pins), the new mpv patch `patches/mpv-signalsmith-filter.patch`, `signalsmith/` sources, vendored Signalsmith Stretch/Linear, current build scripts and licence notes). Verified: re-downloaded `latest/download` sizes and SHA-256 equal `docs/release.json`; Pages manifest and download page serve 1.0.1.1. Both builds: version 1.0.1.1, strict signature, right arch, libmpv with the Signalsmith filter, bridge with `set_shadow_audio`, voice exports (ABI 3), `rust_karaoke_voice.py` shipped, Intel minimum macOS <= 12.3 (707 Mach-O files), scratch launches clean with DEFAULT settings (fresh profile shows `karaoke_audio_engine = rust`; Intel under Rosetta), live log unmoved. Full suite 1,492 + all Rust tests. **Release notes are on the GitHub page.** **First thing on the Intel Mac tonight:** install the x86_64 DMG, play a CDG and an MP4 song and look for `[KARAOKE-RUST] the Rust audio engine plays this song` (or the fallback reason line), `[VIDEO-BRIDGE] using the Rust video bridge`, `[BG-BASS] Rust background engine ready`; check lyrics vs voice by ear (the sound card's own latency is only ever measured on the hardware); then send the log (Settings > Advanced > Send Last Show's Logs). Ways back: `"karaoke_audio_engine": "mpv"`, `"video_bridge": "objc"`, `"key_engine": "rubberband"`.

## KARAOKE AUDIO IN THE RUST ENGINE - BUILT end to end 2026-10-11, default stays "mpv", installers built (NOT installed, NOT released) - NEEDS THE OPERATOR'S REHEARSAL
**Setting `karaoke_audio_engine`** ("mpv" DEFAULT | "rust"; in `~/SingWS/settings.json`, read per song). With "rust": the Rust audio engine (the same sound-card output as the music and pads, i.e. the saved `audio_output_name`) plays the karaoke SOUND through the karaoke VOICE (`rust/crates/singws-bgm/src/karaoke.rs`: streaming decode -> Signalsmith key/tempo -> normalization + volume -> its OWN karaoke EQ -> its OWN exact master chain, added after the music chain). **mpv stays the PICTURE master** with its audio on a NULL output ("shadow audio": `SINGWS_BRIDGE_SHADOW_AUDIO` / `plugin.setShadowAudio`, switchable per song at runtime): CDG/MP4 timing, seeking, tempo and the CDG offset are exactly production's. The voice is SLAVED to mpv's clock (`slave_to(position, rate)` every poll; it extrapolates between reports, so a stalled GUI thread costs ~5 ms) and trims its own tempo (+-1.5% normally, up to 10% for a few seconds after a tempo change; pitch never moves). **Why not "the picture follows the Rust audio" (built and kept as a PARKED alternative, `follow` mode in the bridge, test_karaoke_follow.py):** it works for MP4 (10 ms) but mpv re-bases its clock on a speed change during a static CDG screen (lost seconds) and a CDG seek shows the NEXT screen change.
**Start/seek protocol** (`MpvKaraokeTransport`, `attach_voice`): picture loaded paused + voice loaded paused; when the voice's source is ready the VOICE plays first (its stretcher needs ~130 ms before sound comes out), the picture plays as soon as the voice's clock moves; a seek pauses both, moves both, waits for the voice's source, restarts both the same way. **Fallbacks:** no Rust bridge / no Rust engine / headless engine / voice cannot open the file / not ready in 4 s -> that song plays with mpv audio (`setShadowAudio(False)` BEFORE the load), log `[KARAOKE-RUST] falling back ...` or `this song plays with mpv audio: <reason>`. Success log: `[KARAOKE-RUST] the Rust audio engine plays this song; mpv keeps the picture and its clock`.
**Proof (all headless, no sound card):** real transport + real bridge + real Rust engine, MP4 and a REAL CDG disc from the library (`test_karaoke_transport_integration.py`): sound-vs-picture error median 3-19 ms through steady play, key +2 and tempo 125%, a seek, pause and resume. `test_karaoke_slave.py` (steady, tempo 150/60/100, seek, pause, 5 s stalled control thread: 3-27 ms), voice unit tests incl. "the reported clock is the song instant that is sounding" (+-16 ms at 50/80/100/150%; an earlier version was 120 ms EARLY), `test_karaoke_transport_voice.py` (fake plugin/voice: every branch), `test_karaoke_audio_engine_setting.py`, tempo-never-moves-the-key through the C interface. Full suite 1,490 + all Rust tests. Karaoke-vs-mpv sound comparison (`tools/karaoke_rust_compare.py`): loudness within 0.2 dB; the mpv path's key/tempo output peaks reach +1.6..+3.0 dBFS (stretch after the limiter) while the Rust path holds the -1 dBFS ceiling.
**OPERATOR REHEARSAL on this Mac (arm64), 2026-10-11 ~19:17-19:30, installed build `5bd0ea43...` (= the arm64 DMG `0c890061...`), `karaoke_audio_engine = "rust"` set in his profile (backup `settings.json.bak-karaoke-rust-20261011-191516`): CDG "Landslide" and MP4 "Responsibility" both played through the Rust voice; lyrics-vs-voice sync "perfect"; key changes "perfect and instantaneous now too, sounds so much better than ever" (the old rubberband/mpv path had a delay on key changes); tempo 90-110% in 1% steps "perfect"; seek "works"; pause/resume "works"; song end into the background music "perfect"; MP4 "works great"; a big tempo DECREASE "was fine" (so the ~0.3 s transient is not an issue; leave it). Log: no fallback, 0 tracebacks, no GUI stalls, AUDIO-DIAG over_budget=0 gaps=0. STILL OPEN: the Intel Mac (install the x86_64 DMG, same rehearsal), a real show, then flipping the DEFAULT (his decision after Intel), a Settings checkbox (none yet; the switch is settings.json only).
**(Before the rehearsal) NOT proven (needs the operator, ears and eyes, then the Intel Mac):** (1) the sound card's own latency (the voice is told it via `set_output_latency_seconds(engine stats[4])` and aims ahead of the mix, never measured on hardware: check lyrics vs voice by ear on a CDG song); (2) the ~0.3 s transient after a tempo DECREASE (mpv's clock hiccup; sound slightly ahead of lyrics, fades in ~6 s); (3) a real show; (4) Intel hardware; (5) there is NO Settings UI for the switch yet. **Rehearsal:** quit SingWS, set `"karaoke_audio_engine": "rust"` in settings.json, play a CDG song and an MP4 song; change key and tempo live (up and down), seek, pause/resume, end the song into background music; read the log for the `[KARAOKE-RUST]` lines. Way back: `"mpv"`.
**Builds (repo root, git-ignored, NOT installed):** arm64 `0c890061...` (138,861,050 B), x86_64 `7cab6c25...` (156,915,160 B). Both: DMG strict signature, right arch, libmpv with the Signalsmith filter, `libsingws_video` with `singws_bridge_set_shadow_audio`, `libsingws_bgm_ffi` with the karaoke exports (ABI 3), `rust_karaoke_voice.py` shipped, scratch launches clean (Intel under Rosetta), live log unmoved. Earlier in this stretch: the installed arm64 app (15:51) has the Signalsmith key/tempo but NOT the click fix (`870b41f`) nor any of this.

## ROADMAP ITEM 3 STARTED 2026-10-11: karaoke audio moves into the Rust engine (operator: "yes I still want the full move into Rust. Let's do it.") - step 1 in progress, NOTHING in the app uses it yet
**Today** karaoke audio plays INSIDE mpv (one core owns audio + video, so key/tempo/seek/CDG offset stay in sync for free; the af chain is the retuned lavfi stand-in + the mpv `signalsmith` filter). **Plan (default flips LAST, `karaoke_audio_engine` setting default "mpv" until proven):** (1) offline Rust karaoke audio: decode (MP3 from the CDG zip / the MP4's audio) -> `singws-stretch` key+tempo -> EQ -> exact master chain; compare against mpv's output; (2) Rust engine as the audio master (play/pause/seek/tempo/volume/device/end fade, reports audible time); (3) mpv becomes video-only, muted, and FOLLOWS the Rust audio clock (the old follower design: the real risk, keep `audio-delay`-style CDG offset working); (4) app wiring behind the setting + on-screen rehearsal on this Mac (CDG, MP4, live key/tempo, seek, lyric sync, song end -> BGM) then the Intel Mac; (5) flip the default, `"mpv"` stays the one-line fallback.
**Step 1a DONE (commit after `1a22bfc`):** new crate `rust/crates/singws-stretch` (`Stretcher`: interleaved-stereo streaming wrapper over the SAME C++ wrapper as the mpv filter, `native/mpv_runtime/signalsmith/singws_stretch.cpp`, built with the `cc` build-dependency the project already had). Key (`set_semitones`/`set_pitch_factor`) and tempo (`set_speed`) are separate inputs. 5 tests pass: tempo alone 0.5x-2x = <1 cent pitch error, key alone within 8 cents, both together, abrupt live tempo+key jumps with no click (largest sample step < 0.05 vs 0.019 for the clean tone), flush. Builds for arm64 and x86_64. **Step 1b DONE (committed):** `singws-bgm-render --process` takes `--key SEMITONES --tempo PERCENT` (stretch first, then the graphic EQ and the exact master chain; `singws-bgm` now depends on `singws-stretch`), and `tools/karaoke_rust_compare.py` runs the SAME real songs (3 library tracks, loudest 40 s, the operator's real karaoke EQ + master settings) through today's mpv path (real `af` chain + the mpv `signalsmith` filter + `speed`) and through the Rust path. **Results (average of 3 songs):** identity (key 0, 100%) loudness -0.02 dB, peaks identical (-1.0 dBFS), null -24 dB, dynamics p95 0.42 dB; with key +2 / -3, tempo 90 / 110 %, and key+tempo together loudness within 0.2 dB, dynamics p95 0.6-0.8 dB, worst octave band ~2.5 dB (the known graphic-EQ difference, unchanged); null ~+2 dB there (uncorrelated: time-stretch phase differs, expected). **FINDING (real, current behaviour):** with key or tempo active the mpv path's peaks reach **+1.6 to +3.0 dBFS** (above the limiter ceiling) because mpv must put the stretch filter LAST, after the limiter; the Rust path stretches first and keeps the ceiling exactly (-1.0 dBFS). In float that is just over 0 dBFS; on the real output it can hard-clip. A cheap mitigation for the mpv path exists (another `alimiter` after the stretch filter) - NOT done, decide when the Rust move is closer. **Step 2 DONE (committed):** the karaoke song is a VOICE of the Rust engine (`rust/crates/singws-bgm/src/karaoke.rs`, `KaraokeVoice`): streaming decode source -> `singws-stretch` key/tempo -> normalization + volume slide -> its OWN graphic EQ -> its OWN exact master chain, ADDED after the music chain (music can fade under it). Song-time position (source position minus what the stretcher holds, so it is right at any tempo), seek (resets the stretcher, waits on a pending source), pause/resume, end of song (tail drained, `finished` flag), live key/tempo (separate inputs), volume slide for the end fade. Allocation-free on the audio thread (buffers sized at construction; tempo limited to 0.25x-4x). Commands + published state in `rt.rs`, handles in `system.rs` (`karaoke_eq`, `karaoke_master`), C ABI **3** (`singws_bgm_karaoke_*`), Python `rust_karaoke_voice.RustKaraokeVoice` (+ ABI bump in `rust_bgm_engine.py`). Tests: 9 Rust voice tests, 6 stretch tests, 8 Python tests through the real C interface headless (tempo 50-200% never moves the key, key never moves the clock, live changes do not click, seek, pause, end, fade, own chain). Suite 1,467; all Rust tests pass. NOT in the app: nothing selects it yet. **Next (step 3, the risky one):** mpv becomes video-only and follows the Rust audio clock (position + output latency), keeping the CDG offset and lyric sync; then step 4 app wiring.
**Old next:** the Rust engine as the karaoke audio master (a stretch-wrapping source with seek + reset/preroll and song-time position, play/pause/tempo/volume/device/end fade, audible time reported to Python); then step 3 (mpv video follows the Rust clock).

## KaraFun seek glitch, one occurrence, 2026-10-11 15:54 - no code change
Operator: on "Afterlife" (5:52) the SingWS seek bar moved but KaraFun rolled back to nearly the beginning; on another song seeking then worked fine ("maybe a mistake on my part"). Log: the failing seek was 31 `Skip Forward 10s` clicks (24 s -> 337 s, the largest burst ever logged; earlier good ones were 10-25 clicks) and SingWS then believed the song was at 340-352 s (its clock model only counts clicks, it does not read KaraFun's real time), so later seeks were computed from a wrong base. Hypothesis (untested): a long rapid burst near the end of a streamed song makes KaraFun restart it. If it recurs: smaller click batches with a pause, a larger end margin than `duration - 8`, and re-sync from KaraFun's real clock after a seek. KaraFun 2.18.2 unchanged since Sep 26.

## Karaoke noise gate / expander retuned 2026-10-11 (committed, NOT built; operator holding builds)
`tools/karaoke_gate_tune.py` (256 candidates on the quiet tails of 3 real songs + controlled quiet music, scored on the quiet frames only): the real gate smooths the level in 5 ms then the gain symmetrically over 140 ms, `agate` does neither, so `mpv_audio_filters` now emits `agate ... detection=peak:link=average`, attack = 1.0 x and release = 4.3 x the real release time, threshold +3 dB, knee factor 2.8. Tracking error on quiet material 3.88 -> 0.79 dB (95th pct), song-to-song spread 1.30 -> 0.14 dB; controlled quiet music now within 0.3 dB of the real gate (was up to 2 dB). Only acts below -58 dBFS (fade tails, near-silence). Full-chain numbers unchanged. Suite 1,454.

## Roadmap item 3, step 2 DONE 2026-10-11: karaoke exciter is now an EXACT port, compressor retuned (committed, NOT built into the installers the operator has; he said hold builds while more work is coming)
Per the measurement below the operator asked to retune the compressor and exciter in `mpv_audio_filters.py`. **Exciter:** replaced `aexciter` (a different algorithm, -10 to -26 dB away from the real one) with an exact filter graph of MasterAudioProcessor's `x + 0.5*mix*tanh(2*highpass(x))` (aformat stereo, asplit, `highpass poles=2`, `aeval tanh`, `amix normalize=0`, passed with mpv's `%len%` quoting): matches the reference to -89 to -150 dB; ~176x real time (well under 1% of a core). **Compressor:** `acompressor` now uses `detection=peak:link=average`, attack = 3.9 x and release = 4.4 x the real release time (ffmpeg smooths the level asymmetrically, the real one smooths the gain symmetrically), threshold offset unchanged (3.0), make-up trimmed by -1.3 dB; found with `tools/karaoke_comp_tune.py` (grid then refined search on real karaoke audio, operator + stress settings). **Result vs the exact Rust chain (4 real songs):** compressor-only residual -11.5 -> -25.9 dB, loudness tracking error 1.42 -> 0.45 dB (95th pct), peaks now identical; exciter-only -28 -> -89 dB; **full chain with the operator's settings: loudness difference +0.89 dB -> -0.01 dB, dynamics 0.84 -> 0.37 dB, residual -16 -> -25 dB.** Left as is on purpose: the remaining ~2.5 dB in one octave is the graphic EQ (karaoke's own EQ is the RBJ Q 1.4 curve; the background-music EQ is the Rust one fitted to BASS: two different curves by design and he tuned the karaoke one by ear). **Checked and needing nothing:** limiter (ceiling exact: peaks identical at -1 and -3 dB, loudness within 0.2 dB, -47 dB residual on songs), tilt EQ (-38 dB residual, worst octave 0.1 dB), normalization (both karaoke and background music use the SAME -16 LUFS target and gain formula), gate (matches on real songs at -56 dB; on very quiet material below about -58 dBFS the lavfi `agate` lets 2-4 dB more through: effectively inaudible, a possible later tune). Tests: `test_mpv_audio_filters.py` updated (28), full suite 1,454. **Not built or installed** (operator: more work coming, hold builds); an arm64 DMG built during this work contains the change but was not installed.

## Roadmap item 3, STEP 1 (measurement) DONE 2026-10-11: karaoke chain (mpv/lavfi) vs the exact Rust master chain - no code change
`tools/karaoke_chain_compare.py` (+ full numbers in `docs/verification/2026-10-11-karaoke-chain-compare.txt`): 4-5 real library karaoke tracks (loudest 30-40 s), the SAME audio through (A) the mpv `af` chain exactly as the app builds it and (B) the Rust graphic EQ + master processor (production DSP, headless), aligned, with the operator's real karaoke EQ and master settings, plus a stress setting and one-stage-at-a-time ablations. **Result (averages): with the operator's settings the exact chain is ~0.9 dB louder than karaoke today (-12.1 vs -12.9 dB rms), brighter by ~4.3 dB in the 8 kHz octave and ~1 dB in the lowest three octaves, dynamics differ ~0.8 dB (95th pct), null residual -16 dB.** Per stage: gate, tilt EQ and limiter match (null -38 to -56 dB, <0.1 dB); the graphic EQ matches in level (0.03 dB; worst octave 2.6 dB at an extreme band); the exciter differs by up to 2 dB in one octave; **the COMPRESSOR is the big difference: +1.7 dB louder, peaks -0.1 vs -1.4 dB, dynamics 1.4 dB, null -11.5 dB** (the lavfi `acompressor` stand-in does not behave like the real compressor). **Interpretation:** the operator tunes his master settings by ear on the background music (the exact chain), so karaoke through the approximation sounds ~1 dB quieter and duller than what he tuned. That is a real but modest, mostly-compressor (+ exciter) difference. **Recommendation (not done): retune the lavfi compressor and exciter stand-ins to match the Rust ones (cheap, no A/V-sync risk) BEFORE considering moving karaoke audio into the Rust engine; item 3's remaining case would then be only key/tempo quality (rubberband vs Signalsmith blind A/B, never done).** Awaiting the operator's decision.

## V7 DONE 2026-10-11: `video_bridge` now DEFAULTS to "rust" (with a runtime fallback), installers rebuilt, NOT installed, old DMGs deleted
Default flipped in source (`DEFAULTS["video_bridge"] = "rust"`; `"objc"` still selects the Objective-C bridge); new safety net: a Rust bridge that cannot create a renderer for a song makes the session fall back to the Objective-C bridge and retry that song (logged). Suite 1,452; arm64 + x86_64 DMGs rebuilt (09:45 / 09:47) and verified. **Intel Mac has still never run the Rust bridge (or its render thread): first Intel launch must be rehearsed; "objc" in settings.json is the way back.** Operator asked to delete old DMGs: only `SingWS-1.0.1.0-arm64-installer.dmg` and `SingWS-1.0.1.0-x86_64-installer.dmg` remain in the repo root (20 older/duplicate/empty ones and the Oct 8 Intel rollback copy are gone; the released ones live on GitHub). Nothing released; the published 1.0.1.0 DMGs still crash on a pad press.

## OPERATOR CONFIRMED 2026-10-11 ~09:40 (arm64, installed build, `"video_bridge": "rust"`): "worked much better. no more freezing for the bg video. and the fade in at song end was much better, especially after i fixed my settings a bit."
Log agreed: `[VIDEO-BRIDGE] using the Rust video bridge`, `BG-VIDEO clock` advancing and rolling over to the next file, BGM fade started ~1.8-2.2 s before the audio's last sound on two CC songs. Next: V7 (default flip; add the runtime fallback first), the Intel Mac, a show per architecture; nothing released.

## Rust video bridge: background video "plays one file then freezes" - REAL CAUSE found + BGM-before-audio-end overlap added, 2026-10-11 (installers rebuilt, NOT installed)
**Real cause (the fence fix above was a separate, smaller thing):** in the operator's log, `[BG-VIDEO] clock position_ms=0` on EVERY poll all session (with the Objective-C bridge it advanced) = the app never saw the background clip's position or "ended", so it never advanced to the next loop and the last frame sat there. mpv only calls the wakeup callback again after the app has DRAINED its event queue; in render-thread mode (the app's default) the first background-event job ran on the render queue while `create_bg_core` was still running, found no published handle, returned without draining, and mpv never woke us again. Fix: publish the core handle right after `mpv_initialize`, before any event can exist. Verified with real loop files (`tools/video_bridge_bgloop.py --files ... --pause-cdg`, render-thread mode): position advances and the end signal is seen for every clip, 12/12 runs; with a harness fixed to keep its windows on top (a covered window looks exactly like a frozen picture and gave false "freezes" in BOTH bridges) the frozen-picture count is 0/10 for Rust and 0/10 for Objective-C.
**Overlap change (operator: "have it the end of the audio ... with video tracing so lyrics are not cut"):** new setting `bgm_overlap_before_audio_end_sec` (default 2.0, 0 = old behaviour): the background-music fade now starts that many seconds BEFORE the scanned end of the karaoke audio (audio-only; karaoke itself still ends only by the lyric-aware visual gates, so a song whose lyrics run on is never cut short). The operator's log of the 08:07 run showed the music audible ~4 s after the audio's last sound (the fade-in is near-silent for its first ~1.5 s, the host hold `end_silence_trim_threshold_sec` is 3.0 in his profile, and the generic pre-start counts from the END OF THE FILE, which has 5.5 s of dead tail on that disc). Tests: `test_bgm_fade_starts_before_the_audio_ends_but_never_ends_karaoke`; suite 1,451. Settings advice given: `end_silence_trim_threshold_sec` ~0.5-1.0 for quicker; `bg_to_karaoke_gap_sec` (negative = overlap between the BGM fade-out and the karaoke start, currently -1.0, range -3..+3) stays negative.

## Rust video bridge: FROZEN BACKGROUND VIDEO found by the operator and fixed 2026-10-11 (installers rebuilt, NOT installed)
Operator, rehearsing `"video_bridge": "rust"` on the installed arm64 build: "everything works except the background video plays one file and then freezes before the next". Reproduced with `tools/video_bridge_bgloop.py` (short moving clips that play to their end, the next loaded and dissolved in like the app does): the Rust bridge froze in ~1 of 8 runs (the on-screen picture identical for seconds while the background position still advanced and the render jobs still ran). **Cause:** the BACKGROUND texture had no GPU fence, so the output/preview contexts could keep sampling a stale copy of it (the Objective-C bridge has the same missing fence and only gets away with it by timing). **Fix:** `bg_fence` (fence after every background render and after the outgoing-frame copy; `glWaitSync` on it in every present). After the fix: 0 freezes in 16 runs (main-thread mode) and 0 in 8 (render-thread mode); the 22-image comparison against the Objective-C bridge differs only at noise level (<= 19/255 in a couple of pixels clusters, the Objective-C bridge's own background noise; plus window-border bleed from the live desktop). The fade itself was not the cause. Rebuilt both installers: arm64 `libsingws_video` code identical to the built library, strict signatures, no BASS. Operator re-installs by hand and re-tests.

## Rust video bridge V4-V6 DONE 2026-10-11 (committed, NOT released; the setting defaults to the Objective-C bridge)
V4 (background video + grab_frame) and V5 (rotation/spotlight underlays + private render thread, freeze test passes) are pixel-identical to the Objective-C bridge on 22 on-screen images (see `RUST_VIDEO_BRIDGE_PLAN.md`). **V6 = integration:** `video_bridge` setting ("objc" default | "rust", read at launch, ANY load problem falls back to Objective-C with a `[VIDEO-BRIDGE]` log line), `rust/build_video.sh`, spec entries, both installers rebuilt (arm64 is the one the operator installed by hand 2026-10-11 07:40; the x86_64 DMG is built, NOT installed, never run on a physical Intel Mac). Full suite 1,450. **Operator rehearsal still to do** (a real song through the packaged app with `"video_bridge": "rust"`: CDG + background video, singer transition, rotation screen, resize/hide the audience window, Chrome-freeze test), then the Intel Mac, then a show per architecture, then V7 (flip the default). Windows presenter is separate later work.

## Rust video bridge (roadmap item 2): V1 DONE 2026-10-11 (inventory + plan only, committed, no code/app change)
`RUST_VIDEO_BRIDGE_PLAN.md`: the Objective-C bridge (`native/mpv_bridge/bridge.mm`, 1,956 lines) exports 37 functions used only by `mpv_playback_iina.py`; the plan is a drop-in Rust dylib with the SAME 37-function C ABI (new crate `singws-video`: portable mpv control core + GL compositor + a thin macOS presenter shim), selected by a `video_bridge` setting ("objc" default until proven), libmpv via dlopen. Milestones V2 (headless control plane + silence-scan parity) .. V7 (default flip). **V2 DONE the same day (see the plan's V2 results): `singws-video` exports all 37 functions, headless control plane, parity with the Objective-C bridge proven on real files (`tools/video_bridge_parity.py`, `test_rust_video_bridge.py`); picture surface is V3.** **V3 DONE too (see the plan's V3 results): the picture path (GL render context, shared texture, shader verbatim, output + preview views, hide/show, resize, side fill) is pixel-identical to the Objective-C bridge on 9 on-screen images; lifecycle stress clean; **V4 DONE too: background video (second core, outgoing-frame dissolve, opacity), `grab_frame`, getters: 17/17 on-screen images pixel-identical; **V5 DONE too: rotation/spotlight underlays + the private render thread; 22/22 on-screen images identical in main-thread mode, freeze test passes (0 frames when off, 174 when on), soak/resize/lifecycle clean; next V6 = build script, specs, `video_bridge` setting, packaged launch, then the operator rehearsal + Intel.**

## S5 DONE 2026-10-11: BASS removed from the app and both builds; two show bugs fixed; committed (`afd1e51`, `b4ca419`+), NOT released
Music is Rust-only (libmpv fallback if Rust cannot start; saved `bgm_engine="bass"` is ignored with a log line); pads Rust-only. Deleted: `bass_background_engine.py`, `bass_soundboard_engine.py`, `vendor/bass`, BASS tests/tools (`format_audio_diag` now in `audio_diag.py`; BASS EQ reference responses kept in `tools/data/`). Both specs cleaned. Suite 1,438 pass. Both installers rebuilt from this tree (arm64 `5906e891...`, x86_64 `79842d33...`; repo root, git-ignored): DMG verified, strict signature, NO libbass anywhere, Rust libs bundled, scratch launches clean ("Rust background engine ready"; Intel under Rosetta). **arm64 INSTALLED at /Applications (operator asked, 05:02); backup of the old app + profile in `local-installs/20261011-s5-no-bass/` (private). Intel NOT installed.**
**Show bugs (from the 2026-10-10/11 Intel show):** (1) BGM fade-in after karaoke had more silence / no overlap: the Rust slide-from-silence floor was -80 dB, real BASS_SLIDE_LOG starts at -60 dB (measured with the old BASS libs), so the audible part came ~1 s later; floor now -60 dB + test (`test_fade_in_from_silence_follows_the_curve_measured_on_real_bass`). (2) Ticker vanished when another app's window was in front: Qt Tool windows have `hidesOnDeactivate` on; reproduced with a probe window; `_order_surface_above_output` now turns it off (+ tests). **Both need the operator's ears/eyes on a real show**: let a karaoke song end and listen for overlap; open another app's window on the host screen and watch the audience ticker. Releasing still on hold (published 1.0.1.0 DMGs still crash on a pad press).

## S4 (hardening) DONE 2026-10-11, committed, NOT released
Pads-by-default was already true after S2, release is on hold (operator), so S4 = hardening: (1) FORMAT PARITY found AIFF failing on the Rust pad path (the pad dialog offers mp3 wav m4a aac ogg flac aiff): decoder features `aiff caf mp1 mp2 adpcm` enabled in `singws-bgm`; every dialog format now verified with real files (wav 16/24/float/mono/44.1k, aiff, caf, flac, aac+alac m4a, adts, mp3, ogg vorbis); WMA and Opus-in-Ogg unsupported and not in the dialog; `test_soundboard_formats.py` (ffmpeg-generated, skips missing encoders). (2) A pad that can't load/play shows a warning mark + reason tooltip. **`rust/build_bgm.sh` was rerun, so `native/singws_bgm/<arch>/` has the AIFF-capable library, but NO installer has been rebuilt since the layout fix** (arm64 DMG `294b69b7...` predates the format fix; x86_64 predates S2). Next: S5 (remove BASS) after a clean show on the new pads, and the release (both DMGs, `build_bgm.sh` first) whenever the operator says.

## OPERATOR VERIFIED THE PADS ON THIS MAC (2026-10-11 ~04:30): "verified all those things work... latency seems perfect"
Click fires, a second click layers, Shift-click stops all instances, two pads together, the new Soundboard slider (separate from the music Volume), pads follow the tone chain: all confirmed by ear on the installed arm64 build (`dc3bc46a...`). One cosmetic defect found by him in a screenshot and FIXED (commit `de27dfa`): the BGM card has a hard max height (was 128-154 px) and the extra Soundboard row squashed the Shuffle / Clear Playlist buttons; now 158-188 px, rendered offscreen and looked at (card natural height 171). Rebuilt arm64 DMG `294b69b7...` (NOT installed yet, NOT released). The x86_64 DMG has NOT been rebuilt since S2.

## S2 + S3 DONE - pads wired into the app and verified on the real sound card (2026-10-11), committed + pushed, NOT released
Rules built in: a plain click always fires another layered instance, Shift-click stops ALL instances of that pad, pads use the same EQ + master chain, own NEW soundboard slider in the BGM section ("Soundboard", under the music Volume; setting `soundboard_volume`, default 1.0) that does not follow the music volume. Details + all numbers in the contract doc "S2 + S3 results". Highlights: full suite 1,480 pass; packaged arm64 scratch launch with a pad configured is clean; estimated hit-to-sound median 19 ms (512-frame buffer) / 7 ms (128); 6,278 layered hits in 40 s with 0 dropouts; output change keeps a pad playing; app-level harness with the real widgets clean on headless AND the real device; operator's 6 pad clips = 16 MB in memory. **A candidate arm64 DMG with the pads exists (repo root, `d9580a79...`, git-ignored, NOT installed); the x86_64 one was not rebuilt after S2.** Not released: the PUBLISHED 1.0.1.0 DMGs still crash on a pad press. **Not verified:** the operator has not listened to / clicked the new pads or the slider yet (every test is silent or headless); acoustic latency; Intel hardware for pads (the Intel show used the stopgap). **Next:** S4 = operator listens + decides the release (rebuild both DMGs after `rust/build_bgm.sh`), S5 = remove BASS after a show or two.

## S1 DONE - soundboard pads in the Rust engine (2026-10-11), committed + pushed, NOT released (operator: hold the release "until we do a bit more")
Rules from the operator: pads layer (a hit on a playing pad adds an instance), Shift-click a pad stops ALL its instances, several pads at once, pads follow the SAME EQ + master chain as the music, pads are NOT scaled by the music volume/fades but by a NEW soundboard volume slider (settings or the BGM section; NOT built yet). `rust/crates/singws-bgm/src/pads.rs` + engine/rt/system wiring; 75 crate tests pass; real sound card (silent) with music + layered pads, with and without a hammering control thread: 0 xruns/gaps/underruns/dropped commands, callback max 264 us. Details in the contract doc "S1 results". **Next S2:** C ABI (pad load/play/stop/volume/master + per-pad snapshot reads), Python `RustSoundboardChannel` (BassSoundboardChannel's API: load, play(start_seconds), stop(release), close, set_volume, is_playing, position_seconds, prepare_output_change, complete_output_change) chosen by a factory when the runtime is the Rust engine, Shift-click-stops-all in `SoundboardPad.mousePressEvent`, the soundboard volume slider + persisted setting (name TBD, e.g. `soundboard_volume`, default 1.0) applied through `PadSetMaster`; delete the private-BASS stopgap once pads are on Rust. **Still unreleased:** the rebuilt installers (arm64 `694daa34...`, x86_64 `bfa18e80...`) contain only the stopgap pad fix.

## INTEL SHOW on the Rust BGM engine - PASSED (log read 2026-10-11) + a pad crash found, fixed in source, NOT in the released DMGs
Operator ran the full Intel show 22:21:43-01:41 (199 min) on the Rust engine (`singws_last_show_2026-10-11_01-41-48.log`): **0 crashes/tracebacks, `[AUDIO-DIAG] master-dsp[rust-engine]` 199 lines: 1,193,588 blocks, over_budget 0, gaps>100ms 0, mixer_stalled_polls 0, slowest callback 698 us, mean 1-229 us; GUI stalls: only 2 over 1 s, both in the first 40 s after launch.** That is the first run of the Rust engine on physical Intel hardware: M6's show gate is met for the music engine. Pads worked at the show (Applause 22:22:55, Exitlude 01:37:13) on the stopgap private BASS output.
**The pad crash (operator, 20:34-20:35 on the Intel Mac, `crash_report_2026-10-10_20-35-47.log`, repeated per press):** `AttributeError: '_BassShim' object has no attribute 'BASS_StreamCreateFile'`. Cause: `SoundboardPad._bass_runtime` returns `bg_music._bass_engine`, and my adapter's `bass` attribute was a stub with only `BASS_ChannelPlay`. My tests and rehearsal never pressed a pad: I surveyed engine METHOD calls and missed the soundboard borrowing the engine's BASS runtime. Fixed by another session in `bf03b31` (private BASS output for the pads when the music engine is not BASS; `soundboard_runtime()`; test; build_capture.sh SDK fallback), committed AFTER my release (19:46): **the DMGs published at 19:46 still have the crash**; the Intel show ran on a local build with the fix (exe `a5213ff5...`). Tests added: `test_soundboard_with_rust_bgm.py` (real Rust engine + real BASS pad output, silent: pad plays, music undisturbed, 0 xruns/gaps). Full suite 1,464 pass. **Rebuilt both installers from HEAD `7ff6bbe` (includes the fix):** arm64 `694daa34...` (138,245,712 B), x86_64 `bfa18e80...` (157,417,130 B); strict signatures, arch, bundled libraries, scratch launches on "Rust background engine ready" verified; NOT released yet (operator has not said release).
**Operator's next ask (2026-10-11): "do the full fix which is transferring it all to rust and not bass anymore" = soundboard pads onto the Rust engine, then remove BASS.** Plan: (S1) pad bank inside the Rust engine: clips decoded in memory (symphonia: AAC/M4A included), N pad voices mixed AFTER the BGM chain (pads bypass BGM volume/EQ/limiter as with BASS), commands play(start)/stop/volume/release, snapshot of playing + position per pad; (S2) FFI + Python `RustSoundboardChannel` with `BassSoundboardChannel`'s exact API (load, play(start_seconds), stop(release), close, set_volume, is_playing, position_seconds, prepare_output_change, complete_output_change) chosen by a factory in `SoundboardPad` when the runtime is the Rust engine; (S3) real-device verification: trigger latency, many pads while music plays (xruns/gaps), output change, the pad harness; (S4) default on with BASS pad fallback only when `bgm_engine = "bass"`; release; (S5) after a show or two with no pad/music problems: delete BASS from the build (libbass, bass_*_engine.py, the private-BASS stopgap, tests).

## Rust BGM 4-hour soak PASSED - 2026-10-10 16:39 to 20:39 (log `local-installs/soak-bgm-rust-20261010.log`)
The app's real, unmodified `BackgroundMusicPlayer` on the Rust engine and the real sound card (silent, volume forced to 0), whole tracks, pause/seek/volume/fade exercised between tracks: **74 automatic transitions in 14,400 s, 0 xruns, 0 dropped commands, 0 deck underruns, 0 silent frames, 0 tracebacks, 0 BASS fallbacks, memory 269 -> peak 274 MB.** It ran through the full test suite (twice, one of them hung and was killed), three installer builds and a release on the same Mac, i.e. under real CPU contention. Not covered by it: the Intel Mac, a physical USB interface, unplug/hot-plug, hearing it (silent by design).
**M6 status:** soak DONE, operator listening checks on this Mac DONE (all five + fades + Stop), ONE real show on the Intel Mac: the operator reported "shows done for intel" on 2026-10-11 - his log has NOT been read yet (ask for Settings > Advanced > Send Last Show's Logs output; look for `Rust background engine ready`, `[AUDIO-DIAG] master-dsp[rust-engine]` with over_budget=0 and gaps 0, any `[BG-RUST]` / Traceback / `FREEZE_DETECTED` lines).

## RE-RELEASED 1.0.1.0 a FIFTH time (third build of 2026-10-10) - Rust BGM engine DEFAULT + Stop fade; published, latest; installed on this Mac (arm64) = the PREVIOUS candidate (f92b3302...), NOT this one
Operator: "build both intel and silicon, and release under the same version number." App code = commit `b372843`; release commit `49893f0`; tag `v1.0.1.0` force-moved (was `6f8c508`); DMGs replaced with `--clobber`; notes replaced; `main` pushed last. arm64 `539d6044...` (138,247,565 B), x86_64 `0ec4b8d7...` (157,404,428 B). Verified: re-downloaded `latest/download` SHA-256s and sizes equal `docs/release.json`; Pages manifest and download page serve them (took under ~1 min). Both builds: strict signature, version 1.0.1.0, arch, `libsingws_bgm_ffi.dylib` + `libsingws_dsp_ffi.dylib` + `singws-analyze` bundled for the right arch, scratch launch with DEFAULT settings logs `[BG-BASS] Rust background engine ready` (Intel under Rosetta), clean shutdown, live log unmoved. Full suite 1,460 pass (the 4 environment-group modules not run: no `.venv-universal`). No server deploy needed (app-only release; server repo clean and unchanged since Oct 5).
**What is in it beyond the earlier 1.0.1.0:** Rust background-music engine as default (`bgm_engine`, "bass" opts out, start-up failure falls back to BASS), the Stop button fades out over 1 s (`BGM_STOP_FADE_MS`; Pause instant), `[BG-VOL]` and launch-chain log lines now report the real engine. **Caveats:** auto-update will NOT offer this (same version): the venue Intel Mac needs the x86_64 DMG installed by hand. The Intel Rust engine has only run under Rosetta. This Mac's installed app does not have the Stop fade yet (install the new arm64 DMG to hear it). **Test-suite lesson:** `test_bgm_master.py` permanently replaces the real `QTimer.singleShot` with a stub, and `test_karafun_lifecycle.py` HANGS if real timers are restored (it only passes because of that leak); do not "fix" the leak without fixing that test; `conftest.py` now records the real one for tests that need it. The 4-hour soak was still running at release time (ends ~20:39): its result is not part of this release's evidence.

## M6 acceptance changed to ONE real show - operator decision 2026-10-10
Operator: "can we make it one real show instead?" The gate for the Rust BGM engine (item 1, M6) is now: the 4 h soak (running, ends ~20:39 on 2026-10-10), the operator's listening checks on this Mac (DONE 2026-10-10: crossfades, volume, fade in/out, EQ + master chain, pause/resume/skip all "works"), and ONE real show, preferably on the Intel venue Mac so it also covers "Intel hardware" (the Intel library has only run under Rosetta). Anything earlier in this file that says "two real shows" now means one. BASS stays in the build and one setting away (`"bgm_engine": "bass"`) regardless.

## Rust BGM engine milestone 6 (rehearsal) IN PROGRESS - 2026-10-10
**Done by me:** `tools/bgm_player_rehearsal.py` drives the app's REAL, unmodified `BackgroundMusicPlayer` (stand-in host window) on the Rust engine: playlist advance, the player's own 500 ms scheduler (preload, adaptive crossfade, completion), plus pause/play, seek, volume change, fade out/in between tracks. Headless (no sound card, paced in real time): 8 transitions with the exercise steps, then 6 more: 0 silent frames, 0 xruns, 0 dropped commands, 0 underruns, 0 tracebacks, 0 BASS fallbacks, memory +4-6 MB; real sound card (silent, host volume forced to 0): 3 transitions, same clean result. It also found a cosmetic bug (the `[BG-VOL]` line said `backend=BASS` on Rust; fixed). **Builds with the Rust default** (libraries rebuilt first): arm64 `e2849af4...` (138,243,298 B), x86_64 `9691740c...` (157,402,544 B), repo root, git-ignored, NOT installed, NOT released. Verified: strict signatures, the three Rust libraries bundled and the right architecture, and with NO settings override a scratch launch logs `[BG-BASS] Rust background engine ready` on both (Intel under Rosetta). **4-hour soak STARTED 16:39, ends ~20:39:** the real player on the real sound card, silent, whole tracks, exercise steps on; log `local-installs/soak-bgm-rust-20261010.log` (a status line every 10 min: transitions, xruns, underruns, gap frames, memory; final PASS/FAIL block). If the harness process died early the log just stops: check `pgrep -f bgm_player_rehearsal`.
**Still needs the operator:** (1) install the arm64 DMG here and use background music for real (listen: crossfades, fade in/out, EQ/master chain, volume slider, output-device change in Settings); (2) the Intel Mac: install the x86_64 DMG (the library has only run under Rosetta) and watch `[BG-BASS] Rust background engine ready`, `[AUDIO-DIAG] master-dsp[rust-engine]`; (3) two real shows. Roll back at any time with `"bgm_engine": "bass"` in settings.json (applies at next launch).

## Rust BGM engine is now the DEFAULT - operator decision 2026-10-10, committed, NOT in any installed/released build yet
Operator: "turn on the rust music engine by default." `DEFAULTS["bgm_engine"]` is now `"rust"`; `"bass"` in settings.json is the only way to opt out (unset/empty/unknown = rust). A Rust START-UP failure (library missing, wrong ABI, output cannot be opened) still falls back to BASS with a `[BG-RUST] ... using BASS` line; a Rust engine that starts but misbehaves does NOT fall back automatically. I told him before he chose: the app-level playback rehearsal (M6: the app's own BackgroundMusicPlayer with the Rust engine - playlist advance, scheduled crossfades, fade in/out, volume recovery), the 4 h soak, the Intel Mac and two real shows had NOT happened; BASS stays in the build and is one line away. Takes effect only after a build that contains it: rebuild BOTH installers after `./rust/build_bgm.sh` (and `build_dsp.sh`, `build_analyze.sh`). **First thing to check after installing:** log `[BG-BASS] Rust background engine ready`, `[MASTER-AUDIO] ... engine=rust`, then `[AUDIO-DIAG] master-dsp[rust-engine]` each minute; roll back with `"bgm_engine": "bass"`. The Intel x86_64 library has never run on Intel hardware.

## Rust BGM engine milestone 5 COMPLETE (wired in, OFF by default) - 2026-10-10, committed, NOT released, installers NOT rebuilt for release
New: `rt.rs` (lock-free command queue + snapshot; fixes the M3 weakness: hammer test 2 x 60 s = 0 xruns/0 dropped), `system.rs` (BgmSystem), crate `singws-bgm-ffi` (C ABI, ABI 1), `rust_bgm_engine.py` (`RustBackgroundEngine`, the BASS engine's methods), `rust/build_bgm.sh` (-> `native/singws_bgm/<arch>/`, git-ignored; run it BEFORE building installers), both specs bundle the dylib + module. **Setting `bgm_engine`: "bass" (DEFAULT) | "rust"**, read at launch; ANY Rust failure falls back to BASS with a `[BG-RUST] ... using BASS` log line. Frozen apps load only their bundled library. 21 new Python tests (REAL engine, headless, audio measured) + app-selection tests; full suite 1,455 pass. Verified in the PACKAGED arm64 app on a scratch profile: default = BASS, `rust` = Rust engine ("Rust background engine ready"), `rust` with the library removed = fallback to BASS. A candidate arm64 DMG exists at the repo root (git-ignored; sha256 `40f2eab6...`) but is NOT installed. **To try it for real:** quit SingWS, set `"bgm_engine": "rust"` in `~/SingWS/settings.json`, launch, play background music; log should show `[BG-BASS] Rust background engine ready`, `[MASTER-AUDIO] ... engine=rust`, then `[AUDIO-DIAG] master-dsp[rust-engine]` each minute; switch back by setting `"bass"`. **NOT verified:** BGM playback through the app's own BackgroundMusicPlayer with the Rust engine (playlist advance, scheduled crossfades, fade in/out, volume recovery) - that is the first thing M6 must do; Intel (library built for x86_64, never run); USB interface; unplug. **Remaining for item 1: M6 only** (4 h soak here, the Intel Mac, two real shows; BASS stays until then).

## Rust BGM engine milestone 4 COMPLETE (EQ, master chain, meter) - 2026-10-10, committed, additive only
`eq.rs` (10 peaking biquads; BASS DX8 PARAMEQ response measured with `tools/bgm_eq_response.py` = RBJ peaking at 1.0 octave to 0.12 dB; vs the REAL BASS engine with the operator's curve and a harsh +/-12 dB curve: within 0.29 dB at 40 frequencies), `fx.rs` (the `singws-dsp` master processor as an engine effect, named parameters), renderer `--process --eq ... --master-params FILE` mode, `tools/bgm_rust_engine_check.py` (EQ vs BASS + the unchanged `master_dsp_stage_check.py` run through the Rust ENGINE: all 9 checks pass, 2.98e-08 vs the Python reference). Meter matches BASS to 0.0005. 51 crate tests. `set_master_compressor` deliberately not ported (the app never calls it). **Remaining for item 1: M5** = Python adapter with the BASS engine's method names behind a `bgm_engine` setting (default `bass`, BASS fallback if the Rust engine fails to start), including the lock-free command queue (fixes the M3 try_lock weakness), device selection by the saved output name, rebuild on device change; **M6** = rehearsal (4 h soak here, Intel Mac, two real shows) before the default may change.

## Rust BGM engine milestone 3 COMPLETE (with one noted weakness) - 2026-10-10, committed, additive only
cpal 0.18 added (operator approved). New in `rust/crates/singws-bgm`: `ring.rs` (lock-free SPSC), `resample.rs` (streaming, identical to whole-clip), `stream.rs` (`StreamingDeck`: worker thread, 2 s ring, non-blocking sample-accurate seek via `poll_pending`), `device.rs` (cpal output: device by name with fallback, rate negotiation, timing/latency/error stats), tools `singws-bgm-streamcheck` and `singws-bgm-device list|probe [--hammer] [--audible]`. 42 crate tests, 30 repeated runs 0 failures. **Real evidence:** all 69 local BGM tracks bit-identical to the whole-file decode, seeks ~5e-7; real sound card (built-in speakers) callback mean 17-22 us of a 10.7 ms budget, latency 13.7 ms (4.3 ms at a 64-frame buffer), 0 missed blocks without control traffic. **Weakness:** with a control thread locking the engine every 2 ms plus a seek/second, 1-3 of 5,650 blocks per minute are lost (try_lock miss = a click); 0 without seeks; the fix is a lock-free command queue (M5). **Not tested:** USB interface, unplug, mid-play rate change, Intel. Details: `RUST_BGM_ENGINE_CONTRACT.md`. **Next: M4** = the graphic EQ, compressor, master chain (the existing `singws-dsp` crate as an `Effect`) and the meter inside the engine, with the stage-check tools run against it.

## Rust BGM engine milestone 2 COMPLETE - A/B against BASS - 2026-10-10, committed, additive only
`tools/bgm_ab_compare.py A B` (run with `.venv/bin/python` and `SINGWS_HOME` scratch; needs `cargo build --release -p singws-bgm` first) renders one scenario through BASS (decode-only mixer) and the Rust engine and compares. 6 real pairs (all 44.1 kHz MP3; no 48 kHz/FLAC on this Mac): 0 silent frames both sides, fade level within 0.00-0.42 dB, position 0.02 ms, aligned to the frame, below 10 kHz the difference is 56-58 dB under the signal (only >10 kHz differs: different resampler filters). Found and FIXED two real defects: (1) MP3s with no LAME delay header: BASS drops 1105 start samples, symphonia none (25 ms offset) -> `decode.rs` drops 1105; (2) BASSmix ramps a channel in over 5 ms at start/seek, the engine had no ramp (click on seek) -> `Engine` ramp, test added, 27 crate tests pass. Results table in `RUST_BGM_ENGINE_CONTRACT.md`. **Next: M3** = streaming decode into a ring buffer on a worker thread + the cpal device layer (named output, hot-plug, rate change, latency on the real interface); first needs a decision on cpal (new dependency, MIT/Apache, runtime) per AGENTS.md.

## Rust BGM engine (roadmap item 1) milestone 1 COMPLETE - 2026-10-10, committed, additive only (nothing in the app imports it)
`rust/crates/singws-bgm`: engine core (14 tests, earlier), NEW `decode.rs` (symphonia -> stereo f32 -> rubato `Fft` resample to the engine rate -> in-memory `MemDeck`; 6 tests), NEW offline renderer `singws-bgm-render` (two real files through the engine -> 32-bit float WAV + gap/peak/RMS-per-second report), NEW `RUST_BGM_ENGINE_CONTRACT.md` (every BASS engine method mapped to Rust, behavioural rules, known differences, the M2-M6 gates, how to run). 26 crate tests pass. Real-file run (two local 44.1 kHz MP3s from the BGM playlist, 5 s fade): 0 gap frames, peak -0.91 dBFS; the level step at the fade is the tracks' own ~8 dB loudness difference (normalization gains, not applied in the renderer unless `--norm-a/--norm-b`). **Not done:** streaming decode + ring buffer, cpal device layer (M3), EQ/compressor inside the engine (M4), Python adapter (M5). **Next: M2** = render the SAME two files through the BASS engine (decode-only mixer, no sound card, as `test_bgm_gapless.py` does) and compare gap, level swing, position readouts, per-sample difference of the fade.

## BGM chain now attaches at launch - fixed 2026-10-10 (operator: "fix whatever the issue is"), committed, in the 10:23-10:26 builds, NOT installed, NOT released
The "known quirk" (master chain / EQ / counters missing until Settings was toggled) is FIXED, superseding the 2026-10-08 "declined" note. Cause: `BackgroundMusicPlayer(self)` is built before `self.settings` exists, so the attach in `_init_bass_engine` saw no settings and skipped silently. The attach is now `BackgroundMusicPlayer._attach_host_audio_chain` (called by `_init_bass_engine` and again from `QTimer.singleShot(0, self._attach_bgm_chain_after_init)` right after settings load); log line `[MASTER-AUDIO] BGM chain attached at launch master=N proc=N` (expect 1/1 on a profile with master audio on, then `engine=rust`). Tests: `test_bgm_chain_attach_at_launch.py` (5); full suite 1,434 pass. Builds: arm64 `74d8a510...` (136,736,609 B), x86_64 `337f8501...` (155,445,757 B); both DMG-signature OK and launch clean on scratch (line present, master=0 there because the scratch profile has master audio off). NOT yet seen with the operator's real profile. Limiter fix (above) was operator-tested on the previous arm64 build: "everything seemed to work fine".

## ROADMAP agreed 2026-10-10: more Rust (operator's list, NOTHING started yet)
Why: the BASS licence could change, and the operator wants a Windows port eventually. Operator: "I will add 1, 2, 3 and 4 to the list of stuff to do." In order: **1. Rust background-music (and soundboard) engine replacing BASS** behind a `bgm_engine` setting (default "bass" until the end): M1 write down the BASS contract (~30 operations in `bass_background_engine.py`: load/play/pause/seek, crossfade + preload, volume slides, normalization, EQ, master compressor, meter, times) and build the engine offline on cpal + symphonia (the crossfade mixer core already exists in `rust/crates/singws-bgm`); M2 A/B render against BASS (targets from the plan: gap under 5 ms, crossfade level within 0.5 dB); M3 sound-card handling (named output, hot-plug, sample-rate change, latency on the real interface); M4 parity (normalization, slides, a 10-band EQ ported from `singws_eq.py`, compressor, meter, seek; the Rust master DSP attaches directly); M5 wire in behind the setting; M6 rehearse: 4 h soak here, the Intel Mac, two real shows, only then flip the default, BASS stays in the build until after that. **2. A Rust video bridge driving libmpv** (replaces the macOS-only `bridge.mm`; the key piece for Windows; the render-thread design is built in from the start). **3. Move karaoke audio onto the Rust engine** (gives karaoke the exact master chain instead of the 18-stage lavfi approximation). **4. Keep mpv and FFmpeg as the decoders** until there is a specific reason to replace them (video/hardware decode and rubberband key/tempo are C/C++ libraries Rust would only wrap; mpv carries years of A/V-sync and odd-file fixes).
Not part of the list: karaoke playback stays mpv today; Tauri UI stays on hold; Stage 3 only drives playback after the shadow acceptance (>= 3 clean shows, `tools/transport_shadow_report.py`). Windows port is BIGGER than the audio engine: it also needs the video bridge replaced and a substitute for the KaraFun AppleScript automation. First action when the operator says go: milestone 1 of item 1 (additive, no app change).

## BGM crossfade envelope now verified for Rust - 2026-10-10, committed, NOT in any build/release
Operator asked whether the envelope still needed work. It did not: the old "not equivalent" label (`RUST_ENVELOPE_VERIFIED = False`) was caused by libmpv's 109 ms windows at 44.1 kHz, fixed by the 2026-10-09 `aresample=48000`. Re-measured 2026-10-10 on 40 real local tracks (arm64, `/private/tmp/.../env_parity.py`, libmpv envelope vs Rust envelope, each run through `transition_analysis.build_audio_transition_analysis`): derived `audio_start` identical 40/40, `audio_end` and `fade_start` within 0.1 s, envelope length ratio 0.9992-1.0000, mean envelope difference 0.00 dB after quantisation, no record missing on either side. So in `analysis_engine = "rust"` (the default) BGM envelopes now come from Rust too; falls back to libmpv on any Rust trouble. Tests: `test_rust_analysis.py` (43, incl. the unverified-flag fallback); full suite 1,421 pass. NOT tested: Intel hardware, a full BGM scan in the real app, files other than the 40 sampled (mostly 44.1 kHz MP3/FLAC).

## Rust analyzer ON by default + Stage 3 shadow ON by default and completed - 2026-10-10, committed, NOT in any build/release
Operator: "can we turn the rust analyzer on by default?" and "turn stage 3 on by default and finish it." **Analyzer:** `DEFAULTS["analysis_engine"]` is now `"rust"` (the launch call defaults to "rust"; the module-level state stays "libmpv" until launch applies it, so tests and bare imports never touch the helper; bad values still mean libmpv). Rust answers loudness, peak, duration and the silence boundaries; the BGM crossfade envelope and ANY Rust trouble stay on libmpv (RUST_ENVELOPE_VERIFIED is still False). Evidence: Intel 500 real files loudness 500/500 within 0.1 LU, peak 442/443; arm64 150 real files identical; 3 real library ZIPs on this Mac (the full library lives on the Intel Mac) loudness/peak exact, boundaries within 0.4 ms, one duration 52 ms apart (SC3408 Van Hunt - Dust, VBR MP3: harmless). NOT tested: a large sample of ZIPs for the boundaries (only 3), and a full library scan in the real app. The app extracts the MP3 from a ZIP first and hands the MP3 to the helper, so the zip-reading code in Rust is not on the app's path. `"libmpv"` in settings.json restores the old engine; `"shadow"` compares and logs.
**Stage 3:** `transport_shadow` is now ON by default (log-only; every call wrapped; no dylib symbol = unavailable). Finished: hooks for NATIVE songs (`_start_karaoke_transport` start + playing, `_handle_media_end_safe` media-end/duplicate/stop-in-progress, `_finish_media_end_cleanup` finish, `stop_playback` manual stop) and the KaraFun duration watchdog; `return_to_queue`/stop/skip is a stop (StopRequested), not a manual Complete; events for a session that is not the current one are dropped silently; the CleanupDone/AdvanceRotation result is now logged. New `tools/transport_shadow_report.py FILE...` (one file = one show; `--` no args reads ~/SingWS/logs) prints songs watched, disagreements, rules that fired, and the plan's acceptance verdict (>= 3 shows, all with zero disagreements). Tests: `test_transport_shadow.py` (19, real Rust machine), `test_transport_shadow_report.py` (3). Full suite 1,420 pass. **Deliberately NOT done:** letting the machine DRIVE playback; the plan's own rule requires 0 unexplained disagreements over >= 3 shows first. **Next:** run shows, then `python3 tools/transport_shadow_report.py <last-show exports>`; any MISMATCH is either an app bug or a machine rule to fix.

## RE-RELEASED 1.0.1.0 a FOURTH time (2026-10-10) - render thread default ON, BGM playlist search, stall diagnostic; published, latest; installed on this Mac (arm64) only
Operator: "build the intel one and release them both on github with the same version number." App code = commit `4d0a65f` (HANDOFF-only commits since); release commit `3d433a8`; tag `v1.0.1.0` force-moved (was `7bcb733`); DMGs replaced with `--clobber`; notes replaced. Shipped the arm64 build he had already installed and rehearsed (sha256 `c480b262...`, 136,734,907 B, exe `91ff3e42...`) plus a NEW Intel build (sha256 `aee19351...`, 155,430,586 B). Verified: re-downloaded `latest/download` SHA-256s equal `docs/release.json`; Pages manifest and download page serve them. Intel build: strict signature, version, x86_64, bundled bridge has the render-thread exports, `singws-analyze` + `singws_transport_step_json` present, 708 Mach-O min <= 12.3, scratch launch under Rosetta clean (`karaoke_render_thread=on`, clean shutdown). Suite 1,408 pass; native 96 not run. Supersedes the earlier 2026-10-09 hashes (`bf2cb239`/`3563ae66`): same version number, so tell people to re-download.
**Open risk, accepted by the operator:** the Intel build has the render thread ON by default and has NEVER run on a physical Intel Mac (Intel GPU + multithreaded GL). Fallback: `"karaoke_render_thread": false` in settings.json, applies at next launch. **To check on the Intel Mac after installing:** log lines `[RENDER-THREAD] karaoke_render_thread=on`, `[bridge] render thread mode=ON`, `output view presenting`; play a CDG with background video, resize/hide/show the audience window, and watch for a black or frozen TV picture; `grep "system during a >1s stall"` for any freeze snapshot. Then the earlier Intel TODO (Force BGM rescan; optional `transport_shadow`).

## Karaoke render thread (DEFAULT ON in source since 2026-10-10, UNTESTED in the real app) - committed, NOT in any build or release, version stays 1.0.1.0
Operator: "draw the tv video on its own." Fixes the finding below (the TV picture froze with the GUI thread). **OPERATOR DECISION 2026-10-10: "switch it on by default then we test it"** (I noted that the setting being on gives the same rehearsal as the default, and that the released 1.0.1.0 DMGs are still default-off; he chose default ON anyway). **REHEARSAL RESULT 2026-10-10 (this Mac, arm64): PASSED.** Built `SingWS-1.0.1.0-arm64-installer.dmg` (sha256 `c480b262...`, exe `91ff3e42...`; verified signature, version, bridge exports, scratch launch showed `karaoke_render_thread=on`), operator installed it at /Applications and ran the whole checklist (CDG + background video, singer transition, rotation screen, KaraFun song, resize/hide the audience window, Chrome opened during playback): "worked perfectly". Log evidence: the launch line's exe hash matches the DMG, `[bridge] render thread mode=ON (private render queue)`, output/preview views cycled `presenting` <-> `view-hidden` correctly as the window was hidden/shown, 0 tracebacks, no SingWS crash report (the two `Python-*.ips` reports today are test/probe processes, not the app). **Honest limit:** NO GUI stall over 1 s was logged during the Chrome test (no `[STALL] system during a >1s stall` line), so that run did not actually reproduce a long freeze; the freeze case itself is proven only by `tools/render_thread_probe.py`. **The guard that remains:** the Intel Mac has NOT run this (Intel GPU/driver + multithreaded GL is the open risk): install the Intel build there, run a rehearsal, and keep `"karaoke_render_thread": false` available as the one-line fallback in settings.json until it has run a full show. (Old guard, now satisfied for this Mac:) **do not build a RELEASE or install this on the Intel Mac / a show Mac until the real-app rehearsal on this Mac has passed** (CDG + background video, singer transition, rotation screen, KaraFun song, resize/hide the audience window, the Chrome test); if it fails, set the default back to False (one line, plus `test_render_thread_setting.py`). **Setting `karaoke_render_thread` (default True now; `false` in settings.json restores the old main-thread drawing; read at launch)** sets env `SINGWS_RENDER_THREAD=1`, which `bridge.mm` reads when it creates its renderer. **Off = byte-for-byte the old behaviour** (`_glQueue` is the main queue, so every dispatch is the old main-queue one). **On:** one private serial queue (`com.singws.mpv.render`, QoS user-interactive) owns ALL OpenGL work: mpv render/update, `presentView` into the output/preview/rotation/spotlight views, background-video render, mpv event draining, the load-time clear of the retained targets, `grabFrame`, render-context create/free. Main-thread-only AppKit reads are replaced by a per-view cache (`presentable`, `backingW/H`) refreshed on the main thread by `viewGeometryChanged:` (reshape / viewDidMoveToWindow), a 100 ms main-run-loop timer and the attach/refresh paths; a frozen main thread just leaves it stale. `BridgeVideoView -update` takes `CGLLockContext` in this mode (Apple's multithreaded-GL rule); `_hasFrame`/`_isCdg` are now atomics; rotation/spotlight view pointers are written on the GL queue. `drawRect:` and every other main-thread caller go through `presentView:` which hands the draw to the render queue. New exports: `singws_bridge_set_render_thread`, `_render_thread_active`, `_present_count`.
**Proof (this Mac, arm64, real windows, silent): `tools/render_thread_probe.py`** (`QT_QPA_PLATFORM=cocoa QT_QPA_PLATFORM_PLUGIN_PATH=/tmp/singws-release-qt-platforms .venv-test-arm64-fresh/bin/python tools/render_thread_probe.py --dylib <scratch bridge dylib built with native/mpv_bridge/build_bridge.sh --arch arm64 --frameworks ../mpv_runtime/artifacts/arm64/Frameworks --out <path>> --mode off|on --scenario freeze|cdgshot|resize|soak [--hold-gil]`; a scratch `Frameworks` symlink next to the dylib is needed). **Freeze 5-6 s of the main thread: OFF = 0 frames drawn, screenshots identical (the bug reproduced); ON = 170-232 frames drawn, screenshots differ (picture kept moving), also with the GIL held.** Real CDG song (SC17631 PM Dawn) at the same seek point: ON vs OFF screenshots are pixel-identical (0 of 844,800 differ) and show correct lyrics. Resize 640x360 -> 900x520: picture refills in both modes. 45 s soak (7 freezes, 9 resizes, 2 hide/show, 5 MP4<->CDG loads): survived in both modes, still drawing 120 frames in the last 2 s, no new crash reports. The probe fix that mattered: signals must be emitted from the observer thread (a bare `QTimer.singleShot` from a plain thread never fires, and the first "off" run falsely said the picture kept moving).
**NOT proven:** the real app (Qt-embedded views in the audience window, rotation/spotlight views, KaraFun capture, window transitions, the background video loops together with a CDG), any Intel hardware (the Intel bridge only COMPILES; an Intel GPU/driver may behave differently with multithreaded GL), and a real Chrome-style stall. **Next step:** build, set `"karaoke_render_thread": true` on THIS Mac, run a rehearsal (a CDG with background video, singer transition, rotation screen, KaraFun song, resize/hide the audience window), then try the Chrome test; only then the Intel Mac, and only for a show after that. Do not make it the default before the Intel Mac has run a full show with it.

## Stall diagnostic added - 2026-10-10, committed, NOT in any build, version stays 1.0.1.0
Operator: "add the diagnostic too." New `system_snapshot.py` (+ both specs list it): when the main-thread watchdog sees the GUI blocked for >= 1 s it logs ONE line `[STALL] system during a >1s stall: load=.. mem_pressure=.. ram_free=.. swap=.. singws_cpu=..% cpu: <top 4 processes> | mem: <top 4>` (CPU measured with a real 0.25 s sample on the watchdog thread; setting `stall_system_snapshot`, default on). `FREEZE_DETECTED`'s bogus "SingWS CPU: 0.0%" line is replaced by the load average. Read-only (psutil + one `sysctl kern.memorystatus_vm_pressure_level`, 1 s timeout). Tests: `test_system_snapshot.py` (6); full suite 1,402 pass. Run on this Mac it named `fileproviderd`/`cloudd`/`bird` (iCloud sync) as the busiest processes, the same load source as the iCloud rule above. NOT done on purpose: moving the BASS engine re-init (an audio OUTPUT DEVICE change, `[AUDIO] output pinned` then `BASS background engine ready`, ~2.4 s on Intel) off the GUI thread: inherent to switching devices, operator-initiated, and live audio setup is not worth risking for it.

## FINDING 2026-10-10: the TV karaoke picture is rendered on the MAIN (GUI) thread; the 21:55:16 7.4 s freeze froze the TV too
Operator remembers the 2026-10-09 21:55 freeze: he opened Google Chrome during playback; "the TV video froze too" (audio and the song clock kept running: END-AUDIO position and BG-VIDEO clock advanced in real time through the freeze). Cause of the TV freeze: `native/mpv_bridge/bridge.mm` `scheduleRender` does `dispatch_async(dispatch_get_main_queue(), ... [self renderFrame])` (and `scheduleEvents` drains mpv events the same way), so every karaoke video frame is drawn on the main thread; any main-thread stall freezes the TV picture while audio (separate thread) continues. The "SingWS CPU: 0.0%" in FREEZE_DETECTED lines is an ARTIFACT (`log_freeze_detected` calls `psutil.Process().cpu_percent()` on a fresh object with no interval, which always returns 0.0): do not use it as evidence. Why the main thread stalled when Chrome launched is NOT known (no stack capture by design).
**Options proposed to the operator (not done):** (A) log-only diagnostic on stalls >1 s: memory pressure, load average, top processes by CPU/memory, and a real CPU reading; (B) the real fix: render karaoke frames on a dedicated render thread (the bridge already uses `CGLLockContext`/`flushBuffer`), behind an off-by-default setting, rehearsed by deliberately blocking the main thread and watching the TV; high risk (rendering/surface changes cannot be unit-tested, AGENTS rules 4 and 6), needs a plan and an on-screen rehearsal before any show.

## BGM playlist search + Queue Next - 2026-10-10, committed, NOT in any build/release, version stays 1.0.1.0
Operator: "a search bar for the background music section... make it easier to reorder stuff... on right click you can queue next." `BackgroundMusicManager` (`0.2.18.1.py`): `playlist_search` box above the Current Playlist (debounced 120 ms, every word must appear in the track name, count shows "N of M tracks"); right-click menu on the playlist with **Queue Next** (selected upcoming tracks go right after the current one, order kept) and **Move to End of Playlist** (my addition). The existing rule that hides played and current rows is kept: search never resurrects them, and `highlight_current_track` / drag-drop re-apply the filter. Only rows after the current track can be moved, so `player.current_index` stays valid. New: `_apply_playlist_filter`, `_selected_upcoming_rows`, `_move_playlist_rows`, `queue_selected_next`, `move_selected_to_end`, `_show_playlist_context_menu`. Tests: `test_bgm_playlist_search.py` (9, real manager UI offscreen). Panel rendered offscreen and looked at (search box matches the browser box). NOT seen with real music playing. Full suite 1,396 pass.

## Intel show 2026-10-09/10 log review (build = the second 2026-10-09 re-release, exe `8949594e...` = the released x86_64 DMG) - 2026-10-10
Operator sent `singws_last_show_2026-10-10_01-36-45.log` (the 30-minute fix picked the whole 274 min show, 21:01-01:36). **Healthy:** no errors/tracebacks; `[AUDIO-DIAG] master-dsp[rust]` 91 lines, 97,905 blocks, over_budget 0, gaps>100ms 0, mixer stalls 0, longest gap 64 ms, slowest block 1.2 ms; 46 songs, song-end handler avg 139 ms (max 357); KaraFun 3/3 FOUND on attempt 1 and all three completed by `karaFun_idle_expected_end`; 341 GUI stalls (median 146 ms, 4 over 1 s); memory 911 -> 2,714 MB (known unexplained growth).
**Settings freeze explained (likely):** `ui_settings_build` was 48 ms and 43 ms on Intel, so the dialog is fast. The ~2.4 s stall (21:02:23-25) coincides with the BGM BASS engine being rebuilt twice right after Settings was saved ("BASS background engine ready" x2), and the 2026-10-09 03:13:33-36 freeze ended exactly at the master-DSP attach. Cause: a master-audio settings change rebuilds the engine on the GUI thread (~2.4 s on Intel); only matters when changing audio settings mid-show. Code path NOT yet read to confirm; offer: move the rebuild off the GUI thread (not done, low priority). **2026-10-26 follow-up:** that rebuild was the BASS engine; BASS is gone and the Rust engine's create+close measured 5-20 ms on Apple Silicon (first create 114 ms; `rust_bgm_engine.RustBackgroundEngine`), so the freeze is probably already fixed and nothing was changed. Not measured on Intel. At the next Intel show: open Settings and change the output device once, then `grep -n "ui_settings\|FREEZE_DETECTED\|engine ready"` the log; only if a stall over 1 s still follows it is a thread move worth doing.
**Unexplained:** one 7.4 s GUI freeze at 21:55:16-24 during a KaraFun song (FREEZE_DETECTED, audio kept playing, no operation logged; stack capture is off by design). Once in 4.5 h. **Not seen:** the Force BGM rescan (no analysis lines; crossfades still `verified_dead_tail` 5 s); `transport_shadow` was off.

## TODO for the operator (he asked to be reminded when he reopens, 2026-10-09)
1. Install the x86_64 DMG on the Intel venue Mac by hand (same version, no auto-update; not right before a show). 2. Force rescan of the BGM playlist there. 3. Open Settings once, `grep ui_settings` the log and send it. 4. Optional: `"transport_shadow": true` for a show, then `grep TRANSPORT-SHADOW`.

## Rust is now the DEFAULT master processor - 2026-10-09, committed AND RELEASED in the second 1.0.1.0 re-release (below)
Operator: "rust worked great last night. id say make it default." `DEFAULTS["master_dsp_engine"]` is now `"rust"` (and the getter/`tools/set_master_dsp_engine.py` fall back to "rust" when the key is unset); the Python processor remains the automatic fallback if the dylib is missing or fails to load (logs `Rust master DSP unavailable (...)`), and `"python"` in settings.json still selects it. A profile that explicitly saved `"python"` keeps Python. Full suite 1,387 pass. Shipped in the second 1.0.1.0 re-release of 2026-10-09.

## RE-RELEASED 1.0.1.0 (same version number) AGAIN - 2026-10-09, published, latest; NOT installed on this Mac or the Intel Mac
Operator: "build it...release too under the same version". App code = commit `346f227`; release commit `7fda3b4`; annotated tag `v1.0.1.0` force-moved (was `92621c9`) and force-pushed; both DMGs replaced with `--clobber`; notes replaced (media-runtime source tar untouched). arm64 `0e3fc657...` (136,740,771 B), x86_64 `5eb8ef20...` (155,439,774 B). Verified: re-downloaded `latest/download` SHA-256s equal `docs/release.json`; GitHub Pages manifest and download page serve the new hashes; asset sizes equal the local DMGs.
Both builds: hdiutil, strict signature, version 1.0.1.0, arch (Intel 708 Mach-O min <= 12.3), `libsingws_dsp_ffi.dylib` has `singws_transport_step_json`, `singws-analyze` bundled and executable (arm64 Mach-O), `rust_analysis.py`; scratch-profile launches clean (arm64 clean shutdown; Intel under Rosetta, BASS ready, I stopped it by kill after my wrong exit variable: the variable is `SINGWS_SMOKE_EXIT_MS`); packaged arm64 dylib passes `test_transport_shadow` and `test_native_master_dsp` (3e-8). Live log unmoved (424 lines). Full suite 1,387 pass; native 96 not run (`.venv-universal` missing).
**Contents beyond the 2026-10-08 re-release:** 44.1 kHz BGM envelope fix (true 100 ms windows; effective per track after a Force rescan of the BGM playlist), last-show log 30-minute cut-off, cleaner BGM card names, `analysis_engine` (libmpv default | shadow | rust), `transport_shadow` (off), `ui_settings_*` timing probes. The spec bundling of `singws-analyze` and `transport_shadow.py` is now proven by a build.
**Caveats:** auto-update will NOT offer this to anyone on 1.0.1.0 (same version): the Intel venue Mac needs the x86_64 DMG installed by hand. The Intel build has still only run under Rosetta here. Do not install it right before a show. Next release: bump to 1.0.1.1 unless told otherwise.

## Stage 3 shadow hook - 2026-10-09, committed, OFF by default, NOT in any build, version stays 1.0.1.0
Operator: "do the shadow hook". The Rust `singws-transport` machine is now reachable from Python: `singws_transport_step_json` is exported from the SAME dylib the master DSP uses (`libsingws_dsp_ffi.dylib`, so no new bundling; ABI version unchanged, new symbol only), and `transport_shadow.py` (`TransportShadow`) feeds it events. **Shadow only**: it logs and never acts; every method swallows errors; a dylib built before this (no symbol) just means "unavailable".
**Setting** `transport_shadow` (default False, read lazily, needs a restart to change). **To rehearse:** quit SingWS, set `"transport_shadow": true` in settings.json, play KaraFun songs (the only path hooked so far), then `grep TRANSPORT-SHADOW ~/SingWS/logs/*.log`. Lines: `cmd` (what the machine would do; each Ignore reason once per session), `MISMATCH` (app auto-completed a song the machine had not, or the machine completed one the app never finished within 20 s), `session N summary`.
**Hooks in `0.2.18.1.py`** (all try/except): `_start_external_karafun_playback` (start, stores `_shadow_id` in the active-session dict), the KaraFun monitor (playing / idle / end-clock observations right before `should_complete`), `_complete_near_end` (auto-complete notice), `_finish_external_karafun_playback` (finish; one with no auto notice is treated as a manual Complete). `_transport_shadow()` is the accessor.
**Not hooked yet:** native (non-KaraFun) media end (`_handle_media_end_safe`), the duration watchdog (`WatchdogExpired`), stop/skip. The plan's acceptance (0 unexplained disagreements over >= 3 shows) is far off: first get real KaraFun show data. `rust/build_dsp.sh` must be rerun before a build so the bundled dylib has the symbol. Tests: `test_transport_shadow.py` (10; uses `~/.cache/singws-rust-target/release/libsingws_dsp_ffi.dylib` or `SINGWS_DSP_LIB`, skips if absent), Rust 11 transport tests incl. the JSON bridge. Both specs list `transport_shadow` (untested until the next build).

## Rust Stage 3 + Stage 4 groundwork - 2026-10-09, committed, additive only (nothing in the app imports it), version stays 1.0.1.0
Operator: "lets do 3 and 4. hold off on tauri for now." Both are new crates in the `rust/` workspace; no app code, no build, no behaviour change.
**Stage 3 `singws-transport`:** pure `step(state, event, stop_in_progress) -> (state, commands)` song-lifecycle machine encoding the show-found rules (duplicate media-end ignored during hand-off, stale-session events ignored, external/KaraFun needs two playing hints, idle before confirmation never completes, idle after confirmation completes only with fresh end-clock evidence or elapsed verified duration, watchdog only warns, manual Complete always completes, rotation advances only after cleanup). 10 tests incl. the 2026-08-31 false-completion case and a 2,000-sequence fuzz. **NOT done:** the PyO3/Python shadow hook and log-replay (need an agreed event vocabulary from the app's log lines); the plan requires 0 unexplained shadow disagreements over >= 3 shows before it may drive anything.
**Stage 4 `singws-bgm`:** device-free two-deck mixer core with sample-accurate equal-power crossfade (block-size independent, no allocation in `mix`, gap meter; 6 tests incl. < 0.5 dB level swing). **Stage 4 itself stays GATED** (plan: only if the BASS licence is a problem, BASS has unfixable issues, or a cross-platform port is scheduled; none is true today). No cpal/symphonia, no device code, BASS remains the engine. Run: `export PATH="$HOME/.cargo/bin:$PATH" CARGO_TARGET_DIR=$HOME/.cache/singws-rust-target; cd rust && cargo test --release`. Tauri on hold (operator).

## 44.1 kHz BGM envelope fixed + Settings-open timing probes - 2026-10-09, committed, NOT in any build, version stays 1.0.1.0
Operator said "do 2 and 3". **(2)** `libmpv_media_jobs._configure_ebur128_job` now inserts `aresample=48000` before `asetnsamples=n=4800`, so BGM envelope windows are true 100 ms at every sample rate (were 109 ms at 44.1 kHz, envelope ~8% short, rejected by `bgm_audio_window`'s 1 s check). Checked on 8 real 44.1 kHz MP3s: envelope length now equals true duration within 0.06 s. **Effect:** once a track is re-analysed, crossfades skip its silent head/tail like 48 kHz tracks already did (a crossfade-timing change the operator approved). Already-analysed tracks keep the old (ignored) record until a Force BGM rescan; analysis version NOT bumped (would invalidate karaoke records too). Test: `test_performance_safety.py` pins the filter string.
**(3)** Settings-open ~3.2 s freeze on Intel NOT reproduced or explained; log-only probes added in `configure_settings`: `[PERF-DIAG] ui_settings_audio_devices` (output-device lookup) and `ui_settings_build` (whole build). Open Settings once on the Intel Mac with a build containing this and grep `ui_settings`. Full suite 1,377 pass.

## Last-show export picked the wrong session - fixed in source 2026-10-09, committed, NOT in any build, version stays 1.0.1.0
The operator's "Send Last Show's Logs" file from the Intel Mac (`singws_last_show_2026-10-09_03-22-46.log`) held only the 10 min 11 s settings-tuning session at 03:12-03:22 after the show, not the 4 h show: `LAST_SHOW_MIN_SECONDS` was 10 minutes. Now 30 minutes (`0.2.18.1.py`); three tests added in `test_last_show_logs.py` (a 10-minute and a 25-minute session after a show are not the show; a real 50-minute party counts when nothing longer exists). Full suite 1,377 pass. Edge unchanged: a show split by a mid-show restart exports only the latest run >= 30 min.
What that 10-minute log showed (no errors/crashes): opening Settings froze the GUI ~3.2 s on the Intel Mac (03:13:33-03:13:36, a QDialog in the window list; dialog build cost, not investigated, only matters if Settings is opened mid-show); app_startup 5,554 ms with GUI stalls of 4.8 s and 2.5 s vs 2.3-3.1 s in an older review (one data point, compare at the next launch); 22 `BGM master processor attached` lines = slider steps; no AUDIO-DIAG (no music playing); server_sync 230-600 ms every ~15 s (normal); the saved "External Headphones" output is absent so the system default is used; no external screen attached.

## Intel venue show 2026-10-08/09: FULL-NIGHT totals (Rust master DSP + song-end timing) - 2026-10-09
Operator ran a totals command over the two show log files on the Intel Mac (`singws_2026-10-08.log.2026-10-08` + `singws_2026-10-08.log`, 21:xx-01:40; the Oct 9 file is only a 03:12-03:20 settings-tuning session): **101 `[AUDIO-DIAG] master-dsp[rust]` minutes, 134,091 blocks, over_budget 0, gaps>100ms 0, gaps>500ms 0, mixer stalls 0, longest gap 63 ms, slowest block 1,546 us, 0 tracebacks.** (Only ~56 min of BGM audio actually ran through the chain; the rest of the ~4 h was karaoke.) **Song-end handler: 48 logged, avg 165 ms, max 397 ms** vs ~356 ms on the 2026-10-04 show (1.0.0.8): roughly halved (the young-generation GC change; `ui_songend_gc_young` was 1-5 ms). The errors-only grep earlier found only a KaraFun `no_match` line at 00:18:05 (text contains "ERROR"), no real errors.
Operator reports the show "sounded really clean tonight; less bass than normal but that's fine, it was cleaner" (explanation given: the BGM master chain was on, likely compressor + limiter + exciter; Rust = Python numerically). He then retuned master audio on the Intel Mac: compressor 20% (was 30), tilt +10, exciter 15%, limiter -1 dB (the 22 `BGM master processor attached` lines at 03:13-03:14 are slider steps, not faults). Rust is therefore proven on a physical Intel Mac for a full show; the default for new installs is still `python` (flip only if he says).

## Rust analysis helper wired into the app (opt-in) - 2026-10-09, committed, NOT in any build, version stays 1.0.1.0
Operator said "do that" to the proposed next step. New setting `analysis_engine` = `"libmpv"` (DEFAULT, nothing changes) | `"shadow"` (libmpv stays authoritative; the Rust helper runs alongside on its own thread; disagreements logged as `[ANALYSIS-SHADOW] MISMATCH ...` plus a summary line every 25 files; Rust answer never used; Rust failures swallowed) | `"rust"` (Rust answers the kinds marked verified, libmpv on ANY Rust trouble: missing helper, timeout, damaged/unsupported file, no loudness). Read once at launch (`_set_analysis_engine`).
**Code:** `rust_analysis.py` (helper finder, `run_helper`, `RustAnalysisSession` with the same call surface as `IsolatedLoudnessSession`, `HybridAnalysisSession`, `shadow_run`, `compare_results`, `RUST_*_VERIFIED` flags); app hooks in `0.2.18.1.py`: `DEFAULTS["analysis_engine"]`, `_set_analysis_engine`, `_make_analysis_session` (library scan session), `_measure_loudness_with_engine` and an early branch in `_measure_loudness_lufs` (new keyword `_engine`; only for session-less full-mode calls; paced/live requests run the helper under `nice -n 10`); `rust/build_analyze.sh` builds the helper for both arches into git-ignored `native/singws_analyze/<arch>/`; both specs bundle it if present (UNTESTED until the next build; check `Contents/Frameworks/singws-analyze` is an executable and the strict signature holds); `tools/rust_analysis_parity.py` (needs `.venv/bin/python`, uses ONE libmpv session: two in one process mix messages).
**Parity evidence (arm64, real library files, libmpv vs Rust):** 150/150 identical for loudness, sample peak, duration, audio_start and audio_end (max difference 0.000 s) -> `RUST_LOUDNESS_VERIFIED` and `RUST_BOUNDARIES_VERIFIED` are True. The BGM 100 ms envelope is NOT equivalent -> `RUST_ENVELOPE_VERIFIED` False, BGM envelope analysis always stays on libmpv even in "rust" mode. Speed through this path is only ~1.4x per call (libmpv 100.3 s vs Rust 74.0 s for 150 files, one call at a time, Rust pays a process spawn per file); the real gains are parallel scaling (Intel: 2.85 files/s with just 2 jobs) and no libmpv memory growth.
**FINDING for the operator (NOT changed, decide first):** libmpv's envelope uses 4800-sample windows, which is 109 ms at 44.1 kHz (most MP3s), not 100 ms. Its 44.1 kHz envelopes cover only ~92% of the real song (e.g. 186.8 s vs 203.3 s true). `transition_analysis.bgm_audio_window` discards any analysis whose duration differs from the real one by >1 s, so for 44.1 kHz BGM tracks the "skip silent head/tail" crossfade analysis is silently ignored (safe fallback to full-file bounds); it only works for 48 kHz files. Using Rust's exact 100 ms envelope would switch that feature ON for 44.1 kHz tracks and change crossfade timing: a behaviour change that needs his say-so (AGENTS rule 5).
**Tests:** `test_rust_analysis.py` (42; fake-helper script, failure/timeout/cancel, shadow/rust/fallback, the real app dispatcher, the real binary when built); full suite 1,374 pass. A cancelled or timed-out helper request now closes its pipes (found by the tests as a ResourceWarning).
**To try it:** set `"analysis_engine": "shadow"` in settings.json with SingWS closed, run a library scan, `grep ANALYSIS ~/SingWS/logs/*.log`; expect a few MISMATCH lines at most. A build with `rust/build_analyze.sh` run first is needed for the helper to exist inside the app.

## Intel venue Mac: first real show on the re-released 1.0.1.0 with the Rust master processor - 2026-10-08/09
Operator installed the re-released 1.0.1.0 (exe `c43c86c0be76...`, confirmed in the `[LAUNCH]` line), ran the Intel analyzer test before the show, then switched `master_dsp_engine` to `rust` on the venue Mac himself (against my "try it after the show" advice) and ran the show. Verdict from him: "sounded great".
**Analyzer on the Intel Mac (500 real files, 2 jobs, 12 logical cores):** loudness 500/500 within 0.1 LU (max 0.10, mean +0.006), sample peak 442/443 within 0.1 dB (one file 0.16 dB; 57 legacy placeholder entries not scored), 175.4 s wall = 2.85 files/s, median 655 ms/file, p90 910 ms. libmpv Turbo on that Mac earlier: ~2.16 files/s with 4 helpers (different file mix), so ~2.6x per worker; acceptance met.
**Rust master DSP, same night:** `[MASTER-AUDIO] ... engine=rust (native DSP callback)` at 21:34:20 after the 21:33:28 launch (five launches 21:06-21:33 while setting up). `[AUDIO-DIAG] master-dsp[rust]` lines 21:40 through 01:38 (~4 h; the paste showed only the last 80 matching lines, so ~00:00-01:22 was not seen): over_budget=0, gaps>100ms=0, gaps>500ms=0, mixer_stalled_polls=0 in every line seen; longest gap 63 ms (twice); mean 180-250 us/block, p99 <= 0.5-1 ms, slowest block of the night 1.5 ms; `restarts=1` = BGM paused for a song and resumed (normal). Faster and steadier on Intel than on the arm64 laptop (which was busier).
**Not yet seen:** an errors-only grep (Traceback/ERROR/crash) and the `ui_songend_` and `KARAFUN-AUTO` lines from that night; asked the operator to run them. The venue Mac now has `master_dsp_engine = rust` in its settings (his choice); default for new installs is still `python`; do not flip it unless he says.
**Next options (his call, do not ask about building/releasing):** wire the Rust analyzer in as an isolated helper behind a setting (default libmpv, shadow-compare first); read the song-end freeze lines once he sends them; Stage 3/4/Tauri remain unscheduled.

## RE-RELEASED 1.0.1.0 (same version number) - 2026-10-08, published, latest; installed on this Mac (arm64)
Operator: "build and release with same version number". Shipped exactly the two rehearsed builds (not rebuilt): app code = commit `d9fceb5`. Release commit `b527523`; annotated tag `v1.0.1.0` was **force-moved** (previously `7cfb504`) and force-pushed; both DMGs replaced with `gh release upload --clobber`; notes replaced; the third asset `SingWS-1.0.1.0-media-runtime-source.tar.xz` (48,302,484 B) untouched.
arm64 `c8c0865d...` (135,603,800 B), x86_64 `9a23a8db...` (153,641,280 B); re-downloaded `latest/download` sizes and SHA-256s equal `docs/release.json`; GitHub Pages serves the new manifest and download page (verified).
**Also fixed:** `docs/index.html` had been left on "Version 1.0.0.9" with 1.0.0.9 filenames and hashes by the first 1.0.1.0 release, so its download buttons pointed at files that no longer exist on `latest`; now 1.0.1.0 links, sizes and hashes.
**Contents beyond the first 1.0.1.0:** Rust master processor for BGM (opt-in, `master_dsp_engine`, default `python`), `[AUDIO-DIAG]` counters (on by default, `audio_diag_counters`).
**Caveats:** auto-update will NOT offer this to anyone already on 1.0.1.0 (same version): they must download again (the notes say so). The venue Intel Mac still runs the first 1.0.1.0 until the operator reinstalls. The Intel build has only been launched under Rosetta on a scratch profile, never on a physical Intel Mac. Next release: bump the version as usual (1.0.1.1) unless told otherwise.

## Rust master processor rehearsal result + operator decisions - 2026-10-08
Operator rehearsed on this Mac (arm64): switched `master_dsp_engine` to `rust`, toggled master audio off/on in Settings, listened ("sounds good, maybe better", and "faster working which I'm happy with"). Log: `[MASTER-AUDIO] BGM master processor engine=rust (native DSP callback)` at 16:31:11, then `[AUDIO-DIAG] master-dsp[rust] blocks=2379 mean=471us p99<=5000us max=10044us over_budget=1 gap_max=96ms gaps>100ms=0 gaps>500ms=0 restarts=0 | bass_cpu=4.2% mixer_stalled_polls=0`. No Python baseline was taken (Python never attaches at startup), so there is no Python-vs-Rust timing from the live app, only from the benchmark (277 us vs 174 us per block).
**Reminder when interpreting "better":** Rust matches the Python reference to 3e-8, so any audible gain is the master chain being ON for BGM, not the Rust code sounding different.
**KNOWN QUIRK, operator declined to fix (2026-10-08): do NOT propose it again.** The BGM master chain does not attach at app startup, even with `master_audio_enabled` true: `BackgroundMusicPlayer._init_bass` runs before the main window exists (`self.parent()` is None, which also explains `simple_audio=1` in the launch log), so the master/EQ attach is skipped silently and only `_refresh_master_audio_runtime` (a master-audio settings change in a running session) attaches it. Evidence: 107 launches vs 11 "BGM master processor attached" lines in the Aug-Oct logs. To get the chain (Python or Rust) on BGM: Settings > master audio switch off then on after each launch. The operator is happy as is.
**Current state on this Mac:** `master_dsp_engine = rust` in the live profile (switch back with `python3 tools/set_master_dsp_engine.py python`, SingWS closed). Default for everyone else stays `python`. Not yet tried on the Intel venue Mac; do not flip the default or ship the Intel build to a show before that.

## Rehearsal build with the Rust master processor - 2026-10-08, INSTALLED on this Mac (arm64), NOT published, version stays 1.0.1.0
Built both installers at the same version 1.0.1.0 (not a release; nothing pushed to GitHub releases): `SingWS-1.0.1.0-arm64-installer.dmg` sha256 `c8c0865d...`, `SingWS-1.0.1.0-x86_64-installer.dmg` sha256 `9a23a8db...` (repo root, git-ignored). They contain everything committed through `d9fceb5`: audio counters, the Rust master processor, Intel analyzer is separate.
Verified: hdiutil, strict signature, version, `libsingws_dsp_ffi.dylib` + `rust_master_dsp.py` bundled (arm64 444 KB / x86_64 437 KB), arch (arm64 368 / x86_64 367 Mach-O), x86_64 minimum macOS 12.3 (706 files); arm64 is enforced at 14.0 by `build_singws_mac_arm64.sh` since 1.0.1.0 (operator: Apple Silicon minimum does not matter). Scratch-profile launches of both (Intel under Rosetta) clean, live log unmoved. The PACKAGED arm64 dylib passes all 11 `test_native_master_dsp` checks (3e-8 vs the Python reference, real BASS).
**Installed here:** `/Applications/SingWS.app` = the arm64 candidate (exe `c805cd46...`). Backup of the previous app + 14 profile JSON files: `local-installs/20261008-rust-dsp/` (private; contains credentials). The normal profile was NOT launched by me; `master_dsp_engine` is still `python`.
**Switch for A/B:** quit SingWS, `python3 tools/set_master_dsp_engine.py rust` (or `python`; no argument shows the value); it edits only that key (dated backup, prints nothing else). Applies at next launch.
**Log lines when it works:** `[MASTER-AUDIO] BGM master processor engine=rust (native DSP callback)` when BGM starts with master audio on (the music engine is created before the main window exists, so it does NOT appear at launch), then once a minute `[AUDIO-DIAG] master-dsp[rust] ...`. If the dylib fails: `Rust master DSP unavailable (...); using the Python processor`.
**The Intel build has not been run on a physical Intel Mac.** Do not take it to a show before this Mac's rehearsal passes; the venue Mac currently runs the released 1.0.1.0.

## Rust master processor (Stage 2) - 2026-10-08, committed, NOT built into an installer, default stays "python", version stays 1.0.1.0
Operator decided Rust is the better option regardless of data, so the BGM master chain (gate, tilt EQ, exciter, compressor, limiter, clip) now has a Rust implementation: BASS calls it directly (no Python on the audio thread).
**Files:** `rust/crates/singws-dsp` (safe, allocation-free port of `singws_master_audio.MasterAudioProcessor`), `rust/crates/singws-dsp-ffi` (C ABI + a BASS `DSPPROC`-compatible callback; config changes arrive through a try_lock side channel, so neither thread can block the other), `rust_master_dsp.py` (`RustMasterProcessor`, same API as the Python processor; refuses to load if the ABI or parameter order differs), `rust/build_dsp.sh` (builds arm64 + x86_64 at macOS 12.3 into git-ignored `native/singws_dsp/<arch>/`), spec entries in both `SingWS-*.spec` (bundle the dylib if present; NOT yet exercised by a build).
**Engine:** `BassBackgroundEngine._attach_master_dsp` registers the Rust callback when the processor has `native_dsp`; otherwise the Python callback exactly as before. The `[AUDIO-DIAG]` line now reads `master-dsp[rust]` or `[python]` (native counters come from Rust). `close()` now removes the master DSP before teardown.
**Setting:** `master_dsp_engine` = `"python"` (default, the reference) or `"rust"`; applies at next launch; falls back to Python (with a log line) if the dylib is missing. **To rehearse:** set `"master_dsp_engine": "rust"` in `~/SingWS/settings.json` with SingWS closed, launch, play BGM with master audio on; expect `[MASTER-AUDIO] BGM master processor engine=rust` and `[AUDIO-DIAG] master-dsp[rust]`. Listen A/B against python before making rust the default.
**Evidence:** Rust matches the Python reference to 3e-8 over 2 sample rates x 4 signals x 8 parameter sets; BASS itself (decode mixer, no sound device) calling the Rust callback matches the reference; block-size independent; zero allocations while processing/reconfiguring (per-thread counting allocator); finite and ceiling-bounded on extreme input; Rust tests pass as arm64 and as x86_64 under Rosetta. Full Python suite 1,332 pass.
**Honest numbers:** per 25 ms block Python 277 us mean (max 603) vs Rust 174 us (max 247): only ~1.6x faster and both ~1% of real time. The benefit is removing the GIL/Python allocation from the audio thread, not speed.
**Not done:** a build with the dylib bundled (spec change untested until the next build; check `Contents/Frameworks/libsingws_dsp_ffi.dylib`, strict signature, arch), rehearsal on this Mac, rehearsal on the Intel venue Mac, then flip the default. `native/singws_dsp/` is git-ignored: run `./rust/build_dsp.sh` before building installers. Not covered: karaoke (mpv) master chain, which is approximated with lavfi filters inside mpv.

## Audio counters (Rust plan Stage 0) - 2026-10-08, committed, NOT built/installed, version stays 1.0.1.0
Operator said yes. New `[AUDIO-DIAG]` log line once a minute (only when background music is playing through BASS with the master processor attached): blocks, mean/p99/max time of the Python master-processor callback
that runs on BASS's audio thread (`bass_background_engine._dsp_proc`), blocks over half their own duration, gaps between callbacks (>100 ms, >500 ms, max), BASS CPU, polls where the mixer reported "stalled".
Code: `AudioCallbackStats`, `format_audio_diag`, `BassBackgroundEngine.set_audio_diagnostics / audio_diagnostics_snapshot`, host wiring `BackgroundMusicPlayer._start_audio_diag_counters / _log_audio_diag`.
**Default ON** (setting `audio_diag_counters`, set False to switch off) - changed from the "off by default" I first told the operator, because the cost is two clock reads and a few additions per block (measured 0.52 us per block; a block is ~25,000 us) and otherwise he would have to edit settings.json. Tell him so.
Facts found while doing it: the BGM **EQ uses BASS native effects** (the Python EQ callback only attaches with env `SINGWS_ALLOW_PYTHON_BGM_EQ_DSP=1`); only the **full master processor** is Python on the audio thread. The dev profile has `master_audio_enabled = True`, so it is live when BGM plays. Karaoke (mpv) is not covered: no bridge change was made.
How to read it after a show: `grep AUDIO-DIAG ~/SingWS/logs/*.log`. Healthy: over_budget=0, p99 well under 5000us, gaps>500ms=0, mixer_stalled_polls=0. Anything else is the evidence for or against Rust Stage 2.
Tests: `test_audio_diag_counters.py` (12, drives the real callback through a stub BASS); full suite 1,321 pass (native 96 not run: `.venv-universal` is missing on this Mac). The old `test_bgm_master.py` bare-engine tests needed the engine to create its counter state lazily (`_diag_state`).
Test-env note: the Qt plugin folder `/tmp/singws-release-qt-platforms` was cleared again; rebuild it with `cp -R .venv-test-arm64-fresh/lib/python3.13/site-packages/PyQt6/Qt6/plugins/platforms /tmp/singws-release-qt-platforms` then `codesign --force --sign - /tmp/singws-release-qt-platforms/*.dylib` (venv is python3.13, not 3.14).
Key check 2026-10-08 (operator asked that the Resend key never appear anywhere): no file, no git history of either repo, no log and no Claude data folder contained it; the only copy was in this session's own transcript and was overwritten in place with filler (0 left under `~/.claude`).

## Rust migration planning + Stage 1 prototype - 2026-10-08 (documents committed `5b93269`; prototype files UNCOMMITTED, to finish 2026-10-09)
Operator asked for a Rust architecture audit/plan: `RUST_ARCHITECTURE_AUDIT.md`, `RUST_MIGRATION_PLAN.md`, `RUST_PROTOTYPE_DESIGN.md` (repo root, committed and pushed). Answers given: install Rust yes (done: rustc/cargo 1.99.0 in
`~/.rustup`, `~/.cargo`, targets aarch64+x86_64 apple-darwin, `--no-modify-path`, so `cargo` is NOT on PATH in new shells: use `export PATH="$HOME/.cargo/bin:$PATH"`); Intel stays at macOS 12.3, Apple Silicon minimum does not matter; the operator wants the
highest-end sounding key/tempo (Signalsmith was his guess; shipped code uses mpv rubberband R3: proposed a blind A/B render of both before any switch, NOT done); keep BASS; he DOES use the BGM EQ/master processors in shows, so Python-on-BASS-audio-thread (Stage 2) is a live risk;
documents committed. **The app version stays 1.0.1.0 (operator: keep same version); no app code changed.**
**Prototype (committed `a457340`, additive only, nothing in the app imports it):** `rust/` workspace + `tools/rust_analysis_compare.py`. Build outside iCloud: `export PATH="$HOME/.cargo/bin:$PATH" CARGO_TARGET_DIR=$HOME/.cache/singws-rust-target; cd rust && cargo test --release`.
18 tests pass. Read-only accuracy+speed report built into the binary: `singws-analyze --compare ~/SingWS/loudness.json --jobs 4 [--limit N]`.
Result on this Mac (arm64, 258 real files): loudness 258/258 within 0.1 LU, sample peak 251/251 within 0.1 dB; 8.3 files/s on 4 threads, ~20 MB RSS; libmpv baseline 568 ms/track sequential vs Rust median 475 ms/file (2x speed target NOT yet shown; needs the Intel venue Mac).
The 7 earlier "peak" mismatches were legacy cache entries (unrounded loudness + placeholder peak 0.0) from an older writer, NOT an engine difference; do NOT clamp peak (libmpv stores positive peaks to +1.6 dBFS). The compare mode skips those entries and says so.
**Intel build for tonight:** `~/Downloads/singws-analyze-intel/` (x86_64, min macOS 12.3 verified, signed with the local identity, sha256 `e1454ccb...`; correct under Rosetta here: 60/60 loudness, 55/55 peak). The operator runs it on the venue Mac BEFORE the show (README.txt in that folder) and sends back the 5 lines it prints.
**Still to do:** read the Intel numbers; decide PyO3 module vs command-line helper (recommendation: command-line helper, same pattern as the existing isolated analysis helper); Stage 0 counters are done; blind A/B of rubberband vs Signalsmith not done.

## RELEASED 1.0.0.9 - 2026-10-05 (published, latest; NOT installed on this Mac; operator to install on the venue Intel Mac)
Tag `v1.0.0.9`, release commit `d99bb48` (version bump `6693707`); https://github.com/DanDemolition/SingWS/releases/tag/v1.0.0.9.
arm64 `83a8a0cc...` (127,067,050 B) and x86_64 `db3f4ccc...` (152,864,638 B); re-downloaded `latest/download` sizes and SHA-256s equal `docs/release.json`; download page updated.
GitHub Pages: the builds for today's pushes errored/stalled (GitHub Actions was degraded); a re-requested build (`POST repos/.../pages/builds`) finished and the Pages manifest now reads 1.0.0.9.
Checks (both): hdiutil verify, strict signature, arch (arm64 420 / x86_64 432 Mach-O), macOS min <= 12.3 (816 / 840), launch on scratch SINGWS_HOME as 1.0.0.9 with clean shutdown (Intel under Rosetta), live log unmoved.
Tests: 1,309 pass today; the 96 native tests were NOT run (`.venv-universal` is missing on this Mac). Frozen bytecode was not compared with the source this time (launch proves the new modules import).
**Intel build note:** the shared `native/mpv_bridge/libsingws_mpv_bridge.dylib` is arm64 after the arm64 build, and the old `-intel.dylib` / `Frameworks-intel-release` bridge predated the Sept 20 `bridge.mm` change. The Intel bridge was rebuilt from the current `bridge.mm`
(clang++ -arch x86_64 -mmacosx-version-min=12.0, output in the session scratchpad) and the build run as
`SINGWS_BUILD_PYTHON=.venv-build-intel-rosetta/bin/python SINGWS_MPV_FRAMEWORKS=native_dual_view/Frameworks-intel-release SINGWS_MPV_BRIDGE=<rebuilt bridge> ./build_singws_mac_intel.sh`. Earlier Intel releases may have shipped the older bridge;
`bridge.mm` has not changed since Sept 20, so behaviour should be the same, but watch Intel playback on the first run.
Contents: developer bug-report email path (last show's log, via the server), cleaner BGM artist/title (`track_display.py`), KaraFun skip-ahead end timing + Stop, no false key/tempo note. Server (location help, notification expiry) already live.
Normal auto-update path (new version number). To check on the Intel Mac: send a bug report from Settings > Advanced; BGM card names; a KaraFun song with a skip ahead; then read the log for `ui_songend_` lines.
Rejected ideas, do not suggest again: reusable deploy tool, YouTube Music BGM. **Do NOT remind the operator to rotate the Resend key or revoke the old SMTP password: he told us to stop (2026-10-08); only make sure the key is never printed.**

## Singer page location help - 2026-10-05 (server commit `84ed134`, pushed, NOT deployed)
When a phone cannot get a location, the singer page opens a bottom sheet with steps for that device (Android Chrome, iPhone Safari/Chrome) and a Try again button
(`showLocationHelp` in `index.php`, also `window.SingWSLocation.help`; used by the request form, Singer History add, and the first-run setup). `singer_session_ui.js?v=16`.
Seen at phone width in the browser pane only; real Chrome/iPhone permission behaviour untested. Deploy = `index.php` + `singer_session_ui.js` (no script prepared).
Open: if the complaint is location TIMING OUT with permission on, that is a different fix - ask which phones/message.

## RELEASED 1.0.0.8 — 2026-10-04 (published, latest; installed on this Mac (arm64); the operator plans to install the Intel DMG on the venue Mac on 2026-10-05 and test it there - NOT yet done)
Tag `v1.0.0.8` at release commit `0acb828` (code `40309d9`, bytecode of both installers identical to the source); https://github.com/DanDemolition/SingWS/releases/tag/v1.0.0.8.
arm64 `7bd9870c...` (127,061,222 B) and x86_64 `8a0a0662...` (152,898,047 B); re-downloaded `latest/download` sizes and SHA-256s equal `docs/release.json`; Pages manifest and download page verified.
Published as a normal release on the operator's instruction (he wanted to download it at work to test on the Intel Mac the next day; a pre-release was created first and then promoted).
Normal auto-update path (new version number). Next release: bump to 1.0.0.9, or ask what the operator wants.
What is in it (over the re-released 1.0.0.7):
- **Host chat history vanishing (reported after the 2026-10-03 show, Host chat tab):** sending a host chat message clears `_chat_messages` and re-reads from id 0; a poll already
  in flight asked for "newer than the old last id" and, landing after the reset, became the whole history (only the newest line) until the next send. Fix: the send bumps
  `_chat_data_generation` so the stale poll is discarded (`test_host_chat_send_race.py`, reproduced then fixed).
- **Song-end timing probes (log only):** `@_perf_timed("ui_songend_...")` on ten song-end steps (stop_playback, handler, cleanup, idle background, outro, QR refreshes, video surfaces,
  now-singing, bg button). Slow steps (>16 ms) log `[PERF-DIAG] ui_songend_... took Nms`. Purpose: the ~450 ms hitch at most song ends on the Intel Mac (67 of 102 song ends in the
  2026-10-03 show) has no known cause and stack capture must stay off. Read the next Intel show log for these lines. Ruled out already: logging cost (async queue, 72 lines/min),
  `gc.collect()` at song end (about 2 ms with 134k rows), idle background image decode (images are ~1200x675, 12 ms here), `server_sync` (6% overlap with stalls vs 3% chance).
- **Show-screen preview, singers vs DAW (operator: DAW must stay frequent and clean, singers may be lighter):** server `api/show-screen/snapshot/index.php` records
  `daw_viewer_seen_at` (DAW browser session) and `singer_viewer_seen_at` (singer token) next to `viewer_seen_at` (anyone; unchanged meaning, so old apps behave as before). App: when only
  singers are watching it grabs a frame every 3 s (`_daw_snapshot_singers_only`) at 320x180 JPEG quality 22; a DAW page, or a server that reports no kinds, keeps 0.25 s/1 s timer, 426x240 q28.
  **Server deployed by the operator 2026-10-04** (script `server-deployments/preview-viewer-kinds/deploy.sh`, git-ignored; verified live: the endpoint now returns both new fields; rollback
  path is printed by the script under `/root/singws-chat-deploy/preview-viewer-kinds-<time>/`). Tests: `test_daw_preview_audience.py`, server `tools/test_singer_screen_preview.php` (+3 asserts).
  Why it matters: ~30 preview captures cost ~250 ms each on the Intel Mac's main thread (about 7% of the 335 freezes); the preview was watched ~51 of 215 show minutes.
- **Show-log review of the 2026-10-03 Intel show (21:15-01:32, build = the re-released 1.0.0.7, exe hash matched the DMG):** no tracebacks/errors, no network drops, 3/3 KaraFun searches
  FOUND on attempt 1 (8, 8, 10 s query-to-playing on Intel), fast picture start worked on Intel, 335 GUI freezes over 120 ms (median 194 ms, p90 400 ms, ~78/hour; 3 over 1 s, all near
  startup/idle-overlay change). Quits at the end of nights log `closeEvent` then `network transports stopped` and no `clean shutdown` line (3 of 4 quits in the 3 logs); the operator
  confirmed those were him closing the app and there was no crash, so it is a logging gap, not a fault. Background music coming in late was a settings value (`karaoke_trim_verified_tail`), see below.
**Operator-confirmed 2026-10-05 after the 2026-10-04 show (Intel, build 1.0.0.8, exe `8713fbbd...` = the released DMG): the DAW page and the singers/DAW preview split are good.** Log evidence agrees: singer-only mode ran
(3 s timer, 320x178 frames ~2.9 KB) and DAW mode ran (1 s timer, 426x215 ~15.7 KB); only 1 slow preview capture (18 ms) in 4.1 h, but the preview was watched only ~2 min, so it was barely exercised.
**Show-log findings 2026-10-04 (46 songs, 21:34-01:40):** no errors; 326 GUI freezes (79/h, median 173 ms, total ~80 s): song end 49 x ~439 ms, song start 134 x ~174 ms, other 143 x ~144 ms; the `ui_songend_` probes
show the song-end handler = ~356 ms (cleanup 148, stop_playback 98 inside it, `idle_background` 44, video_surfaces 28, qr_show 22, outro 23), so ~200 ms before cleanup is untimed and by code reading is the full `gc.collect()` on the first
lines of `_handle_media_end_safe` (real-app heap measured here: 7-18 ms; Intel is several times slower and the heap grows) - NOT yet confirmed on Intel. Proposed for 1.0.0.9: young-generation collect (or none) + a gc probe, song-start probes, split cleanup.
Memory on the Intel Mac grows ~350-470 MB/h and does not plateau (same on 10-02, 10-03, 10-04: 749 -> 3,226 MB over the night); cause unknown (native?); last night's BG loops were `VJ Loops/Halloween VJ` (15 mp4, 25% opacity, software decode). Host chat bug: no evidence either way (app logs nothing about chat).
**To check on the Intel Mac (operator, 2026-10-05):** DAW page looks as clean/frequent as before; a singer's phone preview looks acceptable but lighter; send a host chat message while a singer message
arrives and confirm the conversation does not collapse; KaraFun + CDG + MP4 songs; then read the log for `ui_songend_` lines. Intel still has never been run on a physical Intel Mac
with a build from this machine other than through the operator's venue Mac (he runs the released builds there).

## RE-RELEASED 1.0.0.7 (same version number) — 2026-10-03 evening, published, latest; installed on this Mac (arm64)
Tag `v1.0.0.7` force-moved from `2e75508` to release commit `0eecc37`; both DMGs replaced with `gh release upload --clobber`, notes replaced.
arm64 `cf1d09ce...` (127,059,391 B, the exact tested build 4, exe `949b43cf...`) and x86_64 `a752a978...` (152,910,214 B); re-downloaded sizes and
SHA-256s equal `docs/release.json`; Pages (manifest + download page) and `latest/download` verified. Checks: hdiutil, strict signature, arch, version 1.0.0.7,
macOS min 12.3, markers (fixed `delay 3` present, `lowCount` absent, no_match diagnosis, fast picture start, host chat media, shutdown breadcrumbs),
Rosetta smoke launch of the Intel app on scratch data (BASS ready, clean shutdown, live log unmoved; the first attempt did not exit within 40 s right after
the build, a second exited on its own in 9 s: unexplained, probably load). Contents beyond the first 1.0.0.7: the KaraFun search fixed-wait restore
(the first 1.0.0.7 could fail to start a song when KaraFun began on its Discover page), no-match diagnosis log line, duration guard.
**Caveats:** auto-update will NOT offer this to anyone already on 1.0.0.7, so they must download again (the notes say so). Intel has still never run on a
physical Intel Mac; the Intel-only stalls are unexplained. Next release: bump the version as usual (1.0.0.8).

## Rehearsal of the post-1.0.0.7 test build — 2026-10-03 (installed on this Mac: test build 4, label 1.0.0.7, NOT published, 6 local commits pushed)
Installed exe starts `949b43cf...` (arm64). Operator-confirmed on real hardware: KaraFun auto-start of two songs (Avenged Sevenfold / A Little Piece of
Heaven; Bruno Mars / Finesse remix), the fast picture start (`starting at once from the last pane region` then `last pane region confirmed`), seek,
live key/tempo, song end + rotation advance + background music return, an MP4 song, CDG songs with background video, history, waitlist, host/phone chat on a
real phone, a 30 s Wi-Fi cut (relay reconnected in ~5 s, 72 requests reconciled, no duplicates, playback unaffected). No tracebacks or crash reports.
- **KaraFun search wait (the "still isn't starting" bug):** the poll-for-rows version of `_karafun_search_script` (commit 3aa6010) broke every search that
  started from KaraFun's Discover page (window renamed while polling; 16 s, no match, measured twice against twice from a fresh KaraFun). The fixed
  `delay 3` is back (commit 78efa4e, with a warning comment). Kept: cheaper row scans, a result needs a visible length (38b2b98), and a read-only
  `no_match diagnosis` log line (cc1ec5b). The "KaraFun search ~3 s faster" claim below is SUPERSEDED: search is ~5 s again. Do not reintroduce polling without
  testing from a freshly launched KaraFun. The wake-window attempt (b796fef) was reverted (503166f). Still open: ~5 s of "UI not ready" retries on the
  first search after KaraFun is launched hidden.
- **Background music coming in late was a SETTING, not code:** the operator's `~/SingWS/settings.json` had `karaoke_trim_verified_tail: false` (checkbox
  "Skip verified silence at the end of karaoke songs"), which skips the audio-end scan entirely, so the music fell back to the fixed 3 s before the file
  end. After he switched it on, `[END-AUDIO] holding; audio continues to ...` appears and he said the music came in "right when I would have".
  The shipped default is on.
- **Background video loops:** `~/Music/Karaoke/VJ Loops` are Photo-JPEG .mov at 70 Mbit/s (1.3 GB), software-decoded (`hwdec=no` for the background
  player, pinned in test_bg_video_lyrics.py). H.264 copies made in `~/Music/Karaoke/VJ Loops H264 test` (182 MB, same frames, looks identical). On Apple
  Silicon: libavcodec work in a 6 s sample fell ~80% and total busy work ~43%, but overall CPU stayed ~70%; operator felt it ran better. Expected to help Intel
  more (software decode); NOT measured on Intel. Hardware decode for the H.264 loops was proposed, not done.
- **Load facts (dev Mac):** ~190 idle ffmpeg worker threads appear at every song start and vanish at the end (harmless); idle memory steps 594 -> 868 MB
  (first MP4/first song) -> ~1,030 -> ~1,065 MB then plateaus (IOSurface pools 424 MB, constant); no per-song leak seen on CDG. Whether the first step was
  "first song" or "MP4" was not separated (no second MP4 available); the operator chose to drop it.
- **Not done:** Intel never run; Intel-only 120-400 ms stalls unexplained; the commits are on `main` but NOTHING is released. Release 1.0.0.8 only when the operator says.

## Between-singer animations clipped in the host preview — fixed in source 2026-10-03, committed locally, NOT built/installed
Operator report: the applause / singer-start animations looked zoomed in and cut off. Seen in his screenshot: only in the small Karaoke Preview
panel of the main window (about 430x200); the real audience window was fine. Cause: `QML_SHOW_SCREEN_VFX_SOURCE` Text items had fixed
`minimumPixelSize` floors (42/36/30/18/16) that cannot shrink into a small panel, so long names ("Christopher Montgomery") overflowed; three more
lines (GET READY banner, Next Up artist and on-deck) had no fit at all. Now every floor is `Math.max(8, Math.min(N, root.height * 0.07))`
(identical on a TV: 0.07 x 1080 > 42) and those three lines shrink to fit. Checked by rendering the real QML offscreen before/after at 430x200
and 1920x1080 with long names (outro, singer start, next up). The QML itself was never wrong at normal sizes and had not changed in weeks.
Tests: `SmallPanelTextFitTests` in test_show_screen_vfx.py.

## Stall capture on the dev Mac — 2026-10-03, STOPPED at the operator's request (no further runs without asking)
Scratch app copy (SINGWS_HOME=/tmp/kf/cap_home, no server) playing a CDG song, native `sample` of the main thread. First run: ~38% busy, widget
repaints ~23%, Qt Quick sync ~10%. The song end caused no stall on Apple Silicon, so the Intel 400 ms stall cannot be reproduced here, and
Python-level stall stacks mostly end at app.exec (time is inside Qt painting), so only native sampling helps. The effect-toggle comparison
(rotation/ticker/show-screen/Quick surfaces) was inconclusive: results split into two modes (~0% vs ~18% widget repaint) caused by whether the
test window was covered (macOS stops repainting covered windows), not by the setting; a controlled re-run was started and cancelled. These runs
take over the operator's screen, so do the rest in the audit, on the Intel Mac, only when he agrees. Nothing here changed app behaviour.

## KaraFun picture ~2 s sooner — 2026-10-03, committed locally, NOT built/installed, early-start path NOT yet seen on a real song
After the double-click the first frame came ~3-4 s later, mostly because capture waited for the pane-finding probe (~1.8 s, measured live) and
only then started ScreenCaptureKit. Now `_start_karafun_preview_capture` remembers the last pane region (6 h) and, for the next song, starts the
capture at once from it while the same probe checks it; if the pane moved it is re-aimed (`[KARAFUN-CAPTURE] the pane had moved since the last
song; re-aimed`), else `last pane region confirmed`. The first song of a session still waits for the probe. Warm-up frames of an idle player
are held back until the entry status is "playing" (never longer than 6 s: `_karafun_frame_gate_until`), so the TV does not flash KaraFun's
black player. Also: the probe no longer reads element names (1.8 s -> 1.45 s; the pane logic never used them). Exposure: if the operator
moved/resized KaraFun's window or dragged the splitter since the last song, the TV shows the wrong crop for the ~1.5 s until the probe re-aims.
Tests: test_karafun_fast_capture.py (7). To check on a real song: log lines above, and the picture should appear ~2 s earlier than before.

## KaraFun search ~3 s faster — 2026-10-03 — SUPERSEDED: the polling was reverted (see the rehearsal section above); search is a fixed 3 s wait again
`_karafun_search_script` (0.2.18.1.py) took ~6 s per search: 0.45 s to find the search field, 0.2 s typing, a FIXED `delay 3`, then ~2.3 s
scanning rows. Measured live: the results window (the main window retitled "Results for ...") holds ~71 elements until the rows arrive
(~0.6 s after Enter), then jumps to 116-176 and stays. Now: poll `count of entire contents of mainWindow` (0.32 s per poll), carry on once it
changed from the first poll and held for two polls, cap `repeat 9 times` (~3 s, the old wait). The row scans read the slow position/size only
after the cheap name / duration-text checks (same conditions, fewer Accessibility calls). A/B against the old script on 6 queries (incl. a
missing song and an apostrophe mismatch): identical answers every time, 6.0 s -> 2.9-3.3 s for normal searches (nonexistent song 9.8 -> 5.6 s).
Remaining risk: if rows ever arrive in several chunks more than ~0.3 s apart the poll could settle early; the existing retry ladder then
applies. Watch `[KARAFUN-AUTO] search attempt=1 result=` in the next show log (expect FOUND at attempt 1 and ~3 s after the query).
Tests: `SearchTimingTests` in test_karafun_search_fix.py. The harness used is /tmp/kf/search_timing.py (not in the repo).

## RELEASED 1.0.0.7 — 2026-10-03 (published, latest; NOT yet installed on this Mac)
Tag `v1.0.0.7`, release commit `2e75508`; https://github.com/DanDemolition/SingWS/releases/tag/v1.0.0.7. arm64 `20e41877...` (127,052,832 B), x86_64
`0b403a30...` (152,908,214 B); re-downloaded sizes and SHA-256s equal `docs/release.json`; Pages and both `latest/download` links verified.
Checks: hdiutil, strict signature, arch, version 1.0.0.7, macOS min 12.3, new code present and removed code absent in the frozen bytecode, smoke
launch of both (Intel under Rosetta, scratch profile, clean shutdown, live log untouched). Tests: 1,233 + 92 app, 19 server suites. Contents: faster
KaraFun search (~3 s) and picture (~2 s), Host chat pictures/GIFs + phone chat layout (server already deployed), animation text fits the small preview,
Reset-to-defaults fix, ~1,900 lines of dead code removed. Normal auto-update path (new version number). Cleanup moved ~4 GB of old builds/venvs to the Trash.
First thing to do: install, play one KaraFun song and one CDG song, check the new log lines (see the audit report).

## Pre-show audit — 2026-10-03: GO WITH CAUTION (report: docs/verification/2026-10-03-preshow-audit.md)
Done headless; nothing built/installed. Fixed: Reset-to-defaults NameError, animation text clipping in the small preview, plus dead-code removal
(86 definitions / 1,901 lines, 3 unused modules, 4 unused settings, folder clutter moved to ~/.Trash/SingWS-audit-cleanup-20261003). All app (1,232 + 92)
and server (19 suites) tests pass; new headless stability check. NEXT: build both arches, install, and rehearse one KaraFun + one CDG song
(watch for the new `starting at once from the last pane region` / `search attempt=1 result=FOUND` log lines) before the next show.

## Server state vs GitHub — 2026-10-03
Host chat pictures/GIFs + phone chat layout: DEPLOYED by the operator (all seven files hash-equal to server commit `8f6fff6`; singer page serves
`room_chat_ui.js?v=2`; chat endpoints 401 without a key; config.inc 403). Server repo `8f6fff6` and app repo are pushed to GitHub.
Full tracked-file comparison (178 files vs live): everything equal except (1) the three deploy scripts (not meant to be on the server),
(2) `tenants/_template/okjweb.db` and `settings.json` (runtime template data, left alone), and (3) **`global.inc`**: the live copy is the version before
`06ed70d` (July 19, request identity/order sync); that commit was deployed except this one file. The repo version adds `PRAGMA busy_timeout=5000`
and skips a write when the state row exists (server PHP 8.3 already throws on PDO errors by default). Low risk, fixes "database is locked" blank
responses when phones submit at the same moment. One-file deploy prepared (operator says it has since been run, 2026-10-12; not re-verified live): `server-deployments/global-inc-sync/deploy.sh`
(checks live == the old version first, backs up, php -l, hashes, undo script).

## Host chat pictures/GIFs + phone chat layout — 2026-10-03, committed locally, NOT built, NOT deployed, NOT pushed
Operator asked for (1) pictures and GIFs in the app's Host chat window (they existed only in Everyone/Private), (2) a better phone layout
for the chat sheet (close X too small, sheet sitting under the address bar).
**Server** (`SingWS-Server`, one local commit, deploy NOT done): Host chat text still lives in `singer_notifications`; a picture/GIF is a
`chat_messages` row on new channel `host` (thread_key = singer's norm name), so retention, Clear Night and picture authorisation reuse the room-chat
rules. New in `_chat.inc`: `chat_hostchat_send_media`, `chat_hostchat_list_for_singer`. `host_chat_moderation.php say` accepts `channel=host`
(+ `a`, `singer_name`, `media_id`/`gif_id`); `singer_chat.php` `send` accepts `media_id`/`gif_id`, `list` returns `media_messages` with its own
cursor `since_mid`; `chat_media.php` allows uploads when host chat is on; `host_chat.php clear_history` also clears them. Singers are muted /
rate limited as in the rooms; the host never is. The phone Host chat tab only exists when Everyone or Private is on (old text-only overlay
otherwise). `room_chat_ui.js` cache-buster bumped to `?v=2` in `index.php` (phones would otherwise keep the old file).
Phone layout (`room_chat_ui.js`): safe-area padding (page uses viewport-fit=cover, so the header/X sat under the notch/status bar), 44 px round
close button, 44 px tabs/buttons, sheet follows `visualViewport` (address bar, keyboard), page scroll locked while open, Escape closes.
Seen in the browser at 390x760 and 320x568 with a stubbed server (real keyboard/notch behaviour needs a real phone).
**App** (`0.2.18.1.py`): Host chat tab has GIF + Photo buttons (reuse `_room_say_gif/_room_say_photo` with `deliver=`), transcript is a
clickable QTextBrowser merging text and pictures by time (`_render_host_chat_transcript`), `_room_attachment_html` is shared with the room view,
unread counts include singers' pictures, host-channel rows never count as Everyone messages. Tests: 1220 pass (`test_host_chat_media.py` new,
`test_room_chat_tab.py` +1); PHP: 6 suites pass incl. new `test_host_chat_media.php` and an endpoint section in `test_room_chat_http.php`.
**Deploy order:** server first (the app and phone need the new endpoints; old app + new server is fine), then app build.

## Log review 2026-10-03 of the 2026-10-02 show (1.0.0.5 -> 1.0.0.6, Intel venue Mac) — source fix committed, NOT built/installed
No errors or Python tracebacks; all 4 KaraFun songs started (13 s from queue to playing; the AppleScript search is ~7 s of that),
capture 5-7 ms/frame at 24-28 fps. One real fault: **21:26:59 closeEvent ran, no "clean shutdown", app relaunched 2 min later** (a
network blip: server_sync 1.9 s just before). `network_lifecycle.wait_for_idle()` and `QThread.wait()` in `_shutdown_network_transports` have no limit, but the operator does not
remember any hang and this is the only occurrence, so NO behaviour change was made: only `[SHUTDOWN]` breadcrumbs in `closeEvent` and
before the two waits (a forced-exit watchdog was added then removed). If it recurs, the last `[SHUTDOWN]` line shows where it stops.
Not changed (no evidence of harm): ~1 GUI stall/min of 120-400 ms in every state (stack capture is off), ~2 per song change (median
235 ms), 400 ms stall after each song end when "rotation decorative effects resumed" (consistent ~410 ms; the rotation_effects probes
never fired, so the cost is elsewhere), 2-3 s stall at every launch (app_startup 2.3-3.1 s), key/tempo readback returns None every
minute (no stall correlation), host-state POST ~400 ms every ~15 s (new TLS connection per call; TESTED 2026-10-03 against wskar.com: a reused
connection takes 65 ms vs 258 ms fresh when calls are <=3 s apart, but Apache closes idle connections, so at the real 8-60 s spacing
reuse gives no gain (255 ms either way). Not worth doing; only back-to-back bursts would benefit), network_sync_check 3 s (five sequential checks, operator-triggered).

## FINAL 1.0.0.6 (re-released twice, 2026-10-02; installed on this Mac; operator confirmed "works perfectly")
Release commit `c6525f6`, tag `v1.0.0.6` force-moved to it. arm64 `b3d3a277...` (127,080,884 B), x86_64 `3f4a70fb...` (152,934,969 B);
re-downloaded hashes equal `docs/release.json`; Pages and `latest/download` verified. Installed here: the arm64 build (backup of the previous
app + profile in `local-installs/20261002-rebuild/`, private). Beyond the section below: single "Use KaraFun integration" switch +
"Launch KaraFun when SingWS starts"; preview-pane capture is the only method (no video window, no parking, no fallback); picture cropped
to 16:9 x `KARAFUN_FILL_ZOOM_OUT` (1.08) so the corner logo fits; Now Singing card shows KaraFun artist/title. Operator confirmed the
logo and card on a real song. Anyone who installed an earlier 1.0.0.6 must download again (same version number). The parked-window and
fallback descriptions below are SUPERSEDED. Intel still never run on a physical Intel Mac.

## RELEASED 1.0.0.6 — 2026-10-02 (published, latest; NOT yet installed on this Mac)

Tag `v1.0.0.6`, code commit `605c130`, release commit `98bd873`; https://github.com/DanDemolition/SingWS/releases/tag/v1.0.0.6.
arm64 `96d8521b...` (127,082,643 B), x86_64 `82b1f88d...` (152,949,249 B); sizes and re-downloaded SHA-256s equal `docs/release.json`,
live on Pages with the download page and both `latest/download` links. Checks: hdiutil, strict signature, arch (420 / 433 Mach-O),
macOS min <= 12.3 (816 / 842), markers for every feature below, search-abort present in the frozen `song_index`, smoke launch of both
(Intel under Rosetta; scratch `SINGWS_HOME`, live log unmoved). Tests: 1224 + 92 (environment group) pass.
Contents (all from the 2026-10-01 show-log review and the operator's reports):
- KaraFun cold start: `_karafun_wait_until_ready` (KaraFun running + main window + 2 s settle, 60 s limit) before any search; the
  "is it playing" check waits 30 s when KaraFun was just launched (12 s warm). The cold run took ~16 s to start playing and was
  declared failed at 12 s.
- Search result bug: a "length" only had to contain a colon and be under 9 chars, so the label "Display:" became the click target
  (22:03 song took 63 s). Now `isDurationText` (digits and colons only); titles match without trailing "(live)"/"[Remix]".
- KaraFun video window ("Dual Renderer", window level above normal windows) used to open maximised over the host screen. Now parked so
  a 3 px strip stays on one screen edge (`karafun_park_position`, host screen preferred, never touches a second screen); re-checked every
  2 s; if no picture for 10 s it is moved back and parking stops for that song. Setting `karafun_park_video_window` (default on).
- Optional preview-pane capture (`karafun_capture_source` = `preview_pane`, default `video_window`, Settings > KaraFun, off by default):
  captures the preview built into KaraFun's MAIN window via the new native region mode (`singws_karafun_capture_start_region` /
  `set_region`; Retina pane ~1566 px wide, output capped at 1600). Pane found from the accessibility tree (`karafun_preview_pane_rect`:
  right of the tall splitter, below the toolbar, above the overlay controls, minus 14 pt). Shown fitted with bars (the pane is ~2.7:1).
  Automatic per-song fallback to the video window if the pane is not found, the stream will not start, or no picture for 10 s while
  playing. **NOT yet tried on a real song.** Unknown: whether KaraFun keeps drawing when SingWS fully covers its window.
- Network settings: Detect Now runs in a background thread; OK no longer waits for location detection (it ran 25 s on the GUI thread
  each time, replayed clicks made it minutes). Failure text now points at Wi-Fi. Log lines `[NETWORK-DIALOG] ...` time both.
- Search: a cancelled library search stops its SQLite scan (`should_abort` progress handler) and is never cached.
- Emoji button (😀) on the Everyone/Private bar and the Host chat tab.
- Log: `[LAUNCH] clean shutdown (aboutToQuit)` and `main window closing` (a run that just stops was killed/crashed); PERF probes
  `rotation_effects_now_singing` / `rotation_effects_rail` (21 song-end freezes of 0.4-0.8 s have no known cause yet).
Still open: real-song test of the parked window and of preview-pane capture; Intel has run a real show (1.0.0.5, 2026-10-01, no
crash, Detect Now worked at first and failed at the venue with CoreLocation "unknown") but not these features; song-end screen freezes;
KJ Genie research: it is Windows-only and uses KaraFun's Windows-only websocket Player API; the Mac app opens no local port.

## Host can speak in room chat — 2026-09-30 (server LIVE; now INCLUDED in the re-released 1.0.0.5, see below)

Operator asked: host must be able to talk in Everyone, interject in Private conversations, and pick a host name.
**Server** (`c7ea450`, pushed, deployed 2026-09-30 by the operator with `server-deployments/host-say/deploy.sh`; live SHA-256 of all four
files verified equal to the commit): `host_chat_moderation.php` new POST `say` (channel group|dm, a, b, message, gif_id, media_id, host_name)
and `gifs` search; `chat_media.php` accepts host uploads; `_chat.inc` `CHAT_HOST_KEY='@host'`, `chat_host_send`, `chat_host_name` (24 chars,
default "Host"), host messages visible to BOTH singers of a private thread, counted unread, `host:true` flag; `room_chat_ui.js` HOST tag +
highlight. A singer named "@host" is refused (`invalid_sender`/`invalid_recipient`) so nobody can pose as the host. Venue switches still
apply (group/dm/gifs/photos off = refused). Undo: `/root/singws-chat-deploy/host-say-<UTC time>/rollback.sh`. Tests: `tools/test_host_say.php`
(in `tools/run_room_chat_tests.py`, all five suites pass in a disposable copy).
**App** (`f2f3fab`, label stays 1.0.0.5 by the operator's choice; the published 1.0.0.5 DMGs were replaced with builds containing it): message bar under Everyone,
"Interject" link under each private message (target shown as "Interjecting in A <-> B"), GIF picker (server-side GIPHY search) and photo
upload, setting Settings > Network > Connection > "Chat name" (`host_chat_name`, default "Host"). Host's own messages are not counted as new.
Tests: 1152 pass (`test_room_chat_tab.py` +9). Installed exe `bce6f0c6...` (backup `local-installs/20260930-host-chat/`); operator tested
("all good").
Test-env note: the Qt platform plugins in `.venv-test-arm64-fresh` will not load; copy them to `/tmp/singws-release-qt-platforms` and
`codesign --force --sign -` them, then use `QT_QPA_PLATFORM_PLUGIN_PATH` (the folder is lost when /tmp is cleaned).

## RE-RELEASED 1.0.0.5 with host chat — 2026-09-30 (same version number, assets replaced; latest; installed on this Mac)

Operator asked for both chips rebuilt and the existing v1.0.0.5 GitHub release replaced (same version). Done: release commit `6d0c745`;
tag `v1.0.0.5` was **force-moved** from `8300e55` to `6d0c745`; both DMGs replaced with `gh release upload --clobber`, notes extended.
arm64 `3f086e51...` (127,076,211 B) and x86_64 `c2caaac6...` (152,901,891 B); re-downloaded sizes and SHA-256s equal `docs/release.json`,
live on Pages with the download page and both `latest/download` links. Installed here: the arm64 build (exe `bce6f0c6...`), byte-identical
to the released DMG's app. Checks: Intel hdiutil, strict signature, x86_64 (433 Mach-O), macOS min <= 12.3 (842), markers (chat say, chat
name, seek, capture-only), Rosetta smoke launch (BASS ready, clean exit, live log unmoved). Tests: 1152 app tests, five PHP suites.
**Caveats:** auto-update will NOT offer this to anyone already on 1.0.0.5 (same version), so they must download it again (the notes
say so). Intel has still never run on a physical Intel Mac (Detect Now there unconfirmed). Real-TV rehearsal (KaraFun window vs
audience window) still pending. Next release: bump the version as usual.

## Previously released 1.0.0.5 — 2026-09-29 (superseded by the re-release above; hashes below are the FIRST 1.0.0.5 DMGs)

Tag `v1.0.0.5`, release commit `8300e55`, https://github.com/DanDemolition/SingWS/releases/tag/v1.0.0.5. arm64 `65f19e24...`
(127,068,526 B) and x86_64 `20f2f4f4...` (152,919,340 B); sizes and re-downloaded SHA-256s match `docs/release.json`, live on
Pages with the download page and both `latest/download` links. Contains: capture-only KaraFun video (no fullscreen fallback),
placement log, KaraFun seek via Skip 10s, faster end detection, steadier tempo readback, Detect Now fix (see the sections below).
Checks: 1142 tests + 92 environment-group tests (scratch `SINGWS_HOME`, live log unchanged); both DMGs hdiutil-verified, strict
signature, arch (arm64 420 / x86_64 433 Mach-O), macOS minimum <= 12.3 (816 / 842 files), markers present, old fallback absent.
Intel smoke-launched under Rosetta only (BASS ready, clean exit); **never run on a physical Intel Mac** (Detect Now there is
still unconfirmed). Installed here 12:28: the released arm64 DMG (exe `bda75d45...`); backup `local-installs/20260929-release-1.0.0.5/`.
Still open: rehearse on the real TV (KaraFun's window must never cover the audience screen; guard = floating level + 2 s reassert,
skipped when host and audience share a screen); dead code `_renderer_give_up` / `fallback` decision; slow `server_sync` (1-3 s, worker thread).
Server: unchanged today, repo `f5bb7a7` clean and pushed; 4 non-code files differ live vs repo (see 1.0.0.4).
Version policy: next test builds stay at 1.0.0.5 until the operator says release again, then bump.

## Was installed 2026-09-29 12:02 — capture-only KaraFun video + seek (now committed as `b38ac74` and released in 1.0.0.5)

Installed exe `3305f3e5...` (DMG verified, signature ok, identical to installer). Backups of the previous app + profile:
`local-installs/20260929-*` (private). Three changes over commit `170b68e`, all in `0.2.18.1.py`, **not committed yet**:
1. **Fullscreen-handoff fallback removed** (operator: "no failsafe anymore that is too broken"). In `_ensure_renderer_windowed`, when
   System Events cannot see the renderer but CoreGraphics lists it in any Space, capture starts immediately
   (`renderer exists in another Space; starting capture`). If the window never appears the capture just stops (black preview).
   The old `_renderer_give_up` helper and the `fallback` decision in `karafun_renderer_press_decision` are now dead code.
   Real-song results: cold start pressed the video button once, first frame 7 s after play, looked smooth; regular start
   pressed nothing, 29 fps. The earlier black screen (renderer absent, capture gave up after 8 s and never restarted) is fixed.
2. **Placement log** at capture start: `[KARAFUN-CAPTURE] placement renderer=[...] audience=(x,y,w,h) same_screen_as_host=..`.
   On the virtual test screen KaraFun's window lands on the same screen as the audience window (x=1728). The existing guard
   (`_set_show_window_capture_level` floating level + 2 s `karafun_capture_guard` reassert) keeps the audience window above it,
   but is skipped when host and audience share a screen. **Not yet rehearsed on the real TV: watch for KaraFun's window over it.**
3. **KaraFun seek** (`_karafun_seek_to`): dropping the SingWS seek bar clicks Playback > Skip Forward/Back 10s (KaraFun's progress
   bar is not in the accessibility tree), so it lands within ~5 s of the drop, never within 8 s of the end, max 60 clicks. Verified
   on a real song 12:03: +30s, -30s, +150s all clicked fully; end-of-song followed correctly; operator: "seemed perfect".
Tests: 303 related tests pass (`test_karafun_seek.py` is new; source-guard style). Music fade in/out confirmed perfect.

## Earlier today 11:12 — KaraFun black-screen fix (commit `170b68e`, label 1.0.0.5, arm64 only, unpublished)

Black screen at song start was caused by blind toggling of KaraFun's video button. `_ensure_renderer_windowed` now lists
"Dual Renderer" windows across all Spaces (`karafun_dual_renderer_windows`) and presses at most twice, only when the
renderer is absent everywhere (`karafun_renderer_press_decision`; 11 tests in `test_karafun_renderer.py`). Installed exe
`04748d95...` (identical to the DMG; strict signature ok; marker present). Backup of previous app + profile:
`local-installs/20260929-renderer-fix/backup/` (private). NOT yet tested on a real song: watch the log for
`renderer absent in every Space; pressing video button (n/2)` (at most once per song, no black screen).
Operator-confirmed 11:14: a KaraFun cold-start song (Test / Bruno Mars / Dirty Diana) looked right with no slowdowns; renderer
was already present (no presses), capture steady at 29 fps. The renderer-absent case is still untested on real hardware.

## INCIDENT 2026-09-29 04:23 — singer history deletions by mistake (fully restored)

While removing the "Test" singer from Singer History by scripting the UI (System Events), a position click on the
filtered list triggered **five** `history_singer_delete` exports instead of one. Removed: Test (intended) plus **Aryana A.,
Bill F, Codex Capture Test, Codex Playback Test** (not intended; two are real singers). Cause of the extra four not
established. **Restored within minutes from backups, both sides, verified:** local `singer_history.json` +
`singer_preferences.json` from `local-installs/20260929-location-fix/backup/profile/` (pre-restore copies in
`.../pre-restore/`); server `tenants/wsk/history.db` via one transaction from
`/root/singws-chat-deploy/history-before-test-cleanup-20260929T093632Z.db` (safety copy of the pre-restore live DB:
`history-before-restore-20260929T112533Z.db`). The four singers' deletion markers were removed on both sides; Test stays deleted.
After relaunch and sync: local and server both 92 singers / 791 deletion markers; Bill F 19 songs; Test absent; DB quick_check ok.
The rotation's empty "Test" slot also went (expected). **Lesson: do not script clicks/keystrokes against destructive UI
(Delete Singer / Clear ...). Have the operator do those, or use the server tool with an explicit target.**

## RELEASED 1.0.0.4 — 2026-09-29 (published, latest; installed on this Mac)

Fixes "Detect Now" location on Intel Macs (operator report: could not detect no matter how many tries). New
`LocationFixCollector` (pure Python, 10 tests in `test_location_fix.py`): ignores cached fixes older than 30s, keeps the
most accurate fresh fix, treats kCLErrorLocationUnknown/Network as transient (keeps waiting), stops early only within
100 m, accepts up to 3 km at the deadline; Detect Now waits up to 25 s (startup 15 s); logs
`[SESSION-LOCATION] detected accuracy_m=..`. **Verified on real hardware here (Apple Silicon): 35 m in 0.2 s at startup.**
NOT yet verified on a physical Intel Mac - ask the operator to press Detect Now there and check the log line.
Release https://github.com/DanDemolition/SingWS/releases/tag/v1.0.0.4 (commit `3e55987`): arm64 `c39e60eb...`
(127,056,396 B), x86_64 `427c4dba...` (151,828,085 B); sizes and re-downloaded SHA-256s match `docs/release.json`, live
on Pages with the download page. Installed on this Mac: exe `0fd53a23...`, backup in `local-installs/20260929-location-fix/`.
Remaining: 4 non-code server files (.gitignore, config.inc.example, two tools/run_*.py) differ live vs repo (deploy with
`scripts/deploy-wskar-rsync.sh --apply` from a clean `git archive` export, not the private checkout); "Test" singer
history removed 2026-09-29 (see incident note); phone-requested song with key/tempo: operator confirmed working 2026-09-29.

## Previously: 1.0.0.3 (superseded)

Full release, both installers, published at https://github.com/DanDemolition/SingWS/releases/tag/v1.0.0.3 (tag `v1.0.0.3`,
release commit `241367f`). Apple Silicon `2525f183...` (127,054,926 bytes) and Intel `3b68c025...` (151,839,315 bytes);
sizes and re-downloaded SHA-256s match `docs/release.json`, which is live on GitHub Pages (auto-update clients see it)
along with the updated `docs/index.html` download page (was stale at 1.0.0.1). Both builds verified: signature, arch
(arm64 420 / x86_64 433 Mach-O), macOS minimum <= 12.3, new code present, clean launch (Intel under Rosetta only).
Order followed: version bump -> build -> verify -> manifest -> tag pushed alone -> draft + upload -> size/hash check ->
publish -> `main` pushed last. **This Mac still runs the pre-release 1.0.0.2-labelled build (same code); it will be
offered 1.0.0.3 by the updater, or install the 1.0.0.3 DMG.** Intel build not run on physical Intel hardware.

## Chat, GIFs, request expiry — 2026-09-29 (server LIVE and tested, app installers built, NOT installed)

**Server (wskar.com), all deployed and checked:** room chat (Everyone / Private / Host chat on the singer
page), GIPHY GIFs (key in live `config.inc`, before the closing `?>` — a first attempt appended after it and
printed the key on every page for a few minutes; fixed and restored), photos (needed `php8.3-gd`, now installed),
singer show-screen preview, hourly `/etc/cron.d/singws-chat-cleanup`. Chat is OFF for singers until ticked in the
dashboard's chat card. Undo scripts and backups: `/root/singws-chat-deploy/`. Server repo: `17c290c` (chat),
`16ff820` (older request edits), `4e908a4` (expiry).

**Request expiry (fixes "You already have 2 songs in"):** never-sung requests older than 18h (venue setting
`request_expire_hours`, 4-72, no dashboard control yet) no longer count toward the song limit, the waitlist limit,
the duplicate check, or the singer's Requests tab. Nothing is deleted. Cause: requests stayed `pending`/`delivered`
forever; Warren had two Sept 20 "Life On Mars" rows. Verified live: Warren 2 -> 0, venue 7 -> 2. **Warren's
complaint is fixed** (operator could not confirm with him; verified against live data instead).
"Already sung tonight" (6h) was already live since 2026-09-20.

**Also deployed later 2026-09-29:** GitHub `b92ee07` (cross-store request completion conflicts:
`complete_remote_request.php`, `report_pending_request.php`) and a dashboard control for the expiry window
("Old requests clear themselves after (hours)", server commit `efb5b26`). All six changed server files verified
live by hash. Chat was switched on in the dashboard and confirmed working end to end with two phones
(text, GIF, photo, host moderation).

**Installed 2026-09-29 01:05:** Apple Silicon build `e98c719b…` at `/Applications/SingWS.app` (normal profile;
backup of previous app + profile in a backup that has since been deleted, private). Chat page seen on
screen: three tabs, GIF thumbnail, photo, moderation links all work. Its tab bar was plain/unstyled.
**KaraFun real-song test 2026-09-29 (operator confirmed by ear + panel):** three real "Test / NOFX / Linoleum" songs
through the installed Apple Silicon build. Verified: launch, exact search, start, ~29fps capture with no lag, BGM handling,
natural end detection, rotation advance, server-confirmed completion. **Key/tempo:** live SingWS Key +/- (1 semitone) and
Tempo +/- (1% per press) work during play; a queued song's own key/tempo (right-click > Change Key... /
Change Speed / Tempo...) is applied automatically at start (log: `automatic key/tempo ... key=+2 tempo=90% ... ok=1`).
The panel Key/Tempo set BEFORE a song starts does NOT carry to it (start reads the queued entry) - a mistake in my
first test instructions, not a bug. Not tested: a song requested from a phone with a key/tempo (same start path).
Three "Test" performances from these tests are in real history / Fun Stats (clean up if wanted).
Intel installer rebuilt with the tab fixes and verified (signature, x86_64, markers, Rosetta smoke launch): exe
`b871cec0...`, DMG sha256 `d598c159bee42c30...`, NOT installed and not run on real Intel hardware.

**Installed 2026-09-29 01:32 (current):** Apple Silicon build exe `ca6ecbe6…` (commit `3b16397`) at
`/Applications/SingWS.app`. Chat tabs are pill-styled, bright, never elided, left-aligned; seen on screen and readable.
Two earlier tab bugs fixed along the way (labels cut to "Ever...", tabs centred; then dim text). Backups of the
previous apps + profile: `local-installs/20260929-*` (private). Still open: Intel installer needs a rebuild with the
tab fixes; KaraFun end to end with a real song and a real Intel Mac are untested; version bump + release publish is
deferred until the operator is done. GIFs now switch off for the night when the GIPHY allowance runs out (server
`f5bb7a7`, live; button disappears, resets when chat is cleared or after 12h). Server rebooted onto kernel 6.8.0-142.

**App:** commits `4b93f5b` (KaraFun) and `be401f7` (three-tab Chat page, GIF thumbnails) pushed. Installers
`SingWS-1.0.0.2-arm64-installer.dmg` and `-x86_64-installer.dmg` are built, signed, verified and smoke-launched
(scratch profile) but **not installed and not published**; version still 1.0.0.2. Chat page layout not yet seen
on screen. Stray Finder-duplicate refs `main 2` in `SingWS-Server/.git` were moved to `.git/stray-refs-backup/`.

## Earlier (2026-09-06)

## Release 0.4.7.1 candidate — 2026-09-06

Intel was built and packaged first. Both architectures use the approved purple/neon-green rotation design. The later candidate removes the separate animated lyrics preview: live CDG/MP4 remains as the transparent full-screen underlay, while a brief neon sweep, particle burst, and staggered queue pulse spotlights the next singer every 30 seconds without covering the QR code or ticker.

Intel: strict signing, x86_64 architecture, macOS 12 minimum, DMG verification, and clean Rosetta launch/exit passed. Apple Silicon: strict signing, arm64 architecture, macOS 12.3 minimum and DMG verification passed. Installed at `/Applications/SingWS.app` and launched with normal profile/server connection. Backup: a backup that has since been deleted. The system location permission prompt is left for the operator.

Tests: initial Intel root suite 1085 passed; 22 failures were resolved by two test-fixture updates, rerunning the timing test without concurrent build load, and running native-media tests with their matching ARM source runtime. The revised queue spotlight passed 47 focused tests. Actual CDG animation screenshots are in a backup that has since been deleted. Physical Intel hardware and venue TV remain operator rehearsal checks.

Build commands and detailed verification: `docs/verification/2026-09-06-rotation-release.md`.

## Release 0.4.6.7 Apple Silicon build published — 2026-09-04

The existing public 0.4.6.7 release now has a native arm64 installer alongside
the Intel installer. The build uses the current 0.4.6.7 Python source and the
current Apple Silicon native bridge, including the CDG GPU fence correction.
Packaging was made reproducible on Apple Silicon by matching PyQt6 and Qt 6.9.1,
accepting the bundle's actual macOS 12.3 minimum, and locating Homebrew `7zz`
through `PATH` instead of the Intel-only `/usr/local` location.

The exact DMG was mounted and verified: strict signing passes, 417 Mach-O files
contain arm64, 811 Mach-O files have a deployment target no newer than macOS
12.3, and the bundled media core loads. Installer SHA-256:
`228dc6d4aa88d818a8d104d74d6618e5f6f0e85bbfb1f3f17e5fa88272f55e21`.
GitHub reports the same digest and 123,892,502-byte size.

The exact app is installed at `/Applications/SingWS.app` under the normal app
identity and profile. It launched on Apple Silicon, remained running, connected
and synchronized with the configured server, initialized mpv and BASS, and its
main/audience windows, QR artwork, ticker and controls were inspected on screen.
No new SingWS native crash report or logged Python error appeared. The previous
0.4.6.6 app and normal profile are backed up under
a backup that has since been deleted. Automated verification passed 994 tests
plus 39 subtests and 86 native tests. Full-song karaoke playback and a physical
external-display rehearsal remain unverified.

Report: `docs/verification/2026-09-04-release-0.4.6.7-arm64.md`.
Release: `https://github.com/DanDemolition/SingWS/releases/tag/v0.4.6.7`.

## Silicon CDG blanking / request retry fixes — source only, not built

The 2026-09-02 Apple Silicon show logs and the exact 22 local MP3+G archives
were exercised through the native bridge. Every archive produced a non-blank
visible native surface, ruling out damaged CDG content. The bridge had no
explicit completion dependency between the master OpenGL context that renders
libmpv's shared texture and the two contexts that sample it. `bridge.mm` now
publishes a GPU fence after each karaoke render and queues a server-side wait in
each consumer context. This avoids the intermittent Apple Silicon stale/blank
texture race without restoring the GUI-blocking `glFinish` removed previously.

The same probe exposed a separate definite defect: libmpv `screenshot-raw`
returned a uniform black image for CDG rendered into the caller-owned FBO, so
DAW/show-screen snapshot capture was blank even while the room surface was
correct. CDG capture now reads only the retained 300x216 texture; normal video
keeps the non-invasive screenshot path. Before/after on exact `LG208 12 - ZZ
Top - Blue Jean Blues.zip`: raw capture changed from one black color at every
sample to 4–27 palette colors, while the visible surface remained non-blank.
`tools/probe_cdg_render.py` is the reusable read-only exact-file probe.

The logs also showed six durable terminal request records being posted every
2–4 seconds during DNS failure, producing about 1,962 failures and reaching
571 attempts. Terminal retries now use persisted 5/15/30/60/120/300-second
backoff while a newly completed song still sends immediately. Watchdog logging
is rate-limited. The server repository already contains the coordinated
idempotent cross-store completion correction in `complete_remote_request.php`;
it must be included in the server deployment paired with this app build.

Verification: native x86_64 bridge compiles; exact-file native playback and
capture pass; 81 tombstone tests, 33 focused renderer/queue tests, and the PHP
pending-completion integration suite pass. Python compilation and
`git diff --check` pass. The full runner is currently limited by the local Qt
test environment (`minimal`/`offscreen` platform plugins are not discovered in
subprocess tests); it reached 101 passing tests before that environment failure.
Apple Silicon compilation/runtime and external-display hot-plug rehearsal still
require the target machine. No app was built or installed and no server was
deployed.

## Release 0.4.6.6 built and locally installed — 2026-08-31 12:03 PDT

The operator requested publication after testing the normal app. The release
contains the accumulated fixes below, with only APP_VERSION changed from the
tested 0.4.6.5 candidate. Both spec versions match 0.4.6.6. Intel/macOS 12+ only,
matching the prior public release; no untested ARM build is advertised.

991 desktop tests + 39 subtests, 86 native tests, 282 independent focused GUI
tests, five isolated server-history suites and 16 versioned release-tool tests
pass. The first full-runner attempt failed in its documented broken Qt test
environment; it was rerun fully with working Qt, not counted as a pass or
silently skipped. The exact release app is installed/launched, the host toolbar
is visible and relay connected, with no new Python/native errors. The operator
was actively using Settings; it was left untouched. Server config and history
were unchanged at verification. Full KaraFun/external-display rehearsal remains
unverified and is explicitly disclosed in the release notes.

Executable SHA-256:
`422ad95492e1b4f4414289e8b890726137f69719811c17816d68a7d498f2068b`.
Installer SHA-256:
`e1eb87748c23be0210c9faed7b52f07cf297c8e8790019b8e37c591e468dfc41`.
Frozen code/native-load/architecture/macOS/signing checks pass. The mounted
installer's 3,183 entries exactly match the signed app; hdiutil verification,
helper and shortcut checks pass. The old download page was updated to the
new installer-derived version/link/size/hash alongside docs/release.json.
Private backup/build/test receipt: a backup that has since been deleted.
Report: `docs/verification/2026-08-31-release-0.4.6.6.md`.
Published as the latest GitHub release after its remote size and SHA-256
matched the verified local DMG. The final follow-up commit pushes main only
after publication, making docs/release.json visible to auto-update clients.
Release: `https://github.com/DanDemolition/SingWS/releases/tag/v0.4.6.6`.

## Ticker no longer covers host controls — installed 2026-08-31 11:27 PDT

The detached painter's floating Tool window was at native level 3 above the
level-0 host. `DetachedPainterTicker` now matches the audience window's level
and orders only its own window directly above that audience window. The ticker
ignores mouse input, hides when its output is minimized/hidden, and hides on
ordering failure rather than leaving a floating strip. No native mpv view
reparenting, host/audience global raise, audio, queue, history, or server edits.

307 regressions and eight isolated native checks pass. Actual installed host
toolbar is visibly uncovered, and a normal mouse click on its bottom Settings
button opened Settings successfully; closed without changes. No new Python
errors or native crashes. History and server configuration preserved.
Normal app `/Applications/SingWS.app`, still version 0.4.6.5, executable SHA-256:
`2af5d6fe2909af944ea820172d981858285da621e025ff31f4640d261462edfe`.
Frozen code, native loads, architecture/macOS compatibility and strict signing
verified. Previous app/data and private desktop evidence are in
a backup that has since been deleted. Nothing published. Source changes only main
relative to prior candidate. Report and commands:
`docs/verification/2026-08-31-ticker-host-overlap.md`.
The external-display/full-song KaraFun rehearsal remains pending.

## KaraFun false completion fixed and installed — 2026-08-31 11:08 PDT

The operator confirmed they did NOT stop/skip the song. That resolves the audit
question below: the 10:50:25 completion was incorrect. `0.2.18.1.py` no longer
uses empty-queue text as idle, retries only explicit idle before any playing
hint, and completes only on idle corroborated by fresh end-clock evidence or
the verified duration since confirmed playback. Unknown readings, early idle
and watchdog expiry cannot advance rotation. The independent watchdog now
requests manual Complete if it cannot verify an end, rather than forcing it.

18 new state/timer scenarios and 325 combined regressions pass. Manual Complete,
normal-end single-observation transitions and stale-session guards are covered.
No renderer/audio/server changes or history cleanup. The slow accessibility
scrape remains; physical full-song/end/next-video testing is still required.
Normal-app candidate build/receipts: a backup that has since been deleted.
Report: `docs/verification/2026-08-31-karafun-false-completion.md`.
Installed `/Applications/SingWS.app` (normal identity/profile, version 0.4.6.5),
executable SHA-256:
`9adb6b0c305c03bd150a3e0c085b475f699590e7f8c9853d274f66cff1740dff`.
All 18 safety cases also passed against the actual frozen monitor in the new
bundle. Frozen-source, 432 architecture, 840 minimum-macOS, native-load and
strict signing checks pass. Previous app and normal data backed up in the
receipt directory. Launched at 11:08: normal library and relay loaded, requests
closed, audience artwork/ticker visually checked, no new error/crash report.
Server settings and history content remain unchanged. No publication or
physical karaoke playback by this task. Full-song/end/next-video rehearsal is
still needed; do not assume the old permission grant necessarily survives an
ad-hoc rebuilt executable if macOS requests it again.

## Latest actual-app log audit — 2026-08-31 ~10:52 PDT

Read-only audit of the 10:47/10:49 candidate sessions found no new matching
native crash report or Python traceback; server calls are successful. The
earlier Accessibility failure was resolved after the operator restarted:
KaraFun search/activation/fullscreen verification succeeded at 10:49–10:50.

Two monitor behaviors need attention: unknown state (`idle=0 playing=0`) caused
an automatic result retry at 10:50:01, and the first idle reading at 10:50:25
completed a 263-second song with 251 seconds remaining. Local Lol history now
contains one play, acknowledged by the server on its first attempt. Asked the
operator whether they stopped/skipped intentionally; awaiting their answer
before choosing early-stop versus bad-idle handling. Do not delete that test
performance or manipulate their active session without instruction.

Simulated the exact installed frozen monitor with fake UI/network/timers:
unknown -> playing x3 -> idle produces retry at 10s and completion at 34.4s.
No real clicks/playback or live data writes. Probes still take 4.9–10s. The
saved External Headphones device is absent and the normal default fallback is
active. No code/build/settings/server changes were made. Full findings and
smallest proposed changes: `docs/verification/2026-08-31-current-app-log-audit.md`.

## Actual app installed; separate test setup retired — 2026-08-31 10:47 PDT

The operator explicitly requested future manual testing in the actual app with
the normal profile/server, not a separate SingWS Test setup. This preference is
now in AGENTS.md; automated tests still require scratch SINGWS_HOME.

`/Applications/SingWS.app` now contains the same production source hashes as the
private candidate the operator tested, rebuilt using the normal Intel spec and
`com.singws.app` identity. No TEST title/profile hook. Version is still 0.4.6.5;
no publication, installer replacement, or server configuration change occurred.
Installed executable SHA-256:
`4ab3b8f768f4d06081e18f02f5d6acd69289617f568af508b09099f566367751`.

The old app ZIP and 16 normal profile JSON/SQLite files were backed up under
a backup that has since been deleted. The profile backup is private and contains
credentials: do not publish it. Old ZIP integrity/hash, SQLite quick_check,
57 focused regressions, frozen code equivalence, 432 Intel architecture checks,
840 macOS-12 checks, native-library loads and strict deep signing passed.

The installed app was launched, loaded the normal 133,113-track library and
connected its host relay; request accepting remained off. Its exact frozen
catalog method with normal settings returned 94 online KaraFun rows for Adele.
This was a read-only lookup, not a physical playback test. The initial screenshot
shows the audience artwork/ticker and a macOS location-permission prompt. The
operator was asked to choose Allow or Don't Allow; that privacy choice was not
automated. At 10:48:34 the operator started a KaraFun request under Lol and
reached KaraFun launch, but the app reported missing macOS Accessibility
permission. The operator was notified to enable the normal SingWS app in
Privacy & Security > Accessibility, then quit/reopen it. Do not grant that
permission automatically or interrupt the operator's active test. Successful
KaraFun playback/completion/next-video rehearsal remains pending.

The separate app was moved from personal Applications to Trash. Its test data,
ZIP and logs are archived at `../retired-test-builds/20260831-040139/`; the old
launcher is disabled. No test history/settings were imported into the normal
profile. The independent-catalog proposal below is superseded by this choice.
Manual song completions now affect actual history/Fun Stats, as explained to
the operator. Build/install/search receipts: a backup that has since been deleted.

## Private test KaraFun search diagnosis — 2026-08-31

The operator reports the other fixes passed the tests they ran; KaraFun playback
is still untested because catalog results are absent. This is operator-reported
QA, not confirmation of every individual checklist item or hardware scenario.

The installed test executable still matches `19f881e6...76dad`. Its frozen
`SongSearchThread._karafun_rows` returns immediately without a tenant. Both
KaraFun provider/search toggles are enabled, but the current test settings have
no `user`/`tenant` and use `https://beta.wskar.com`. A verified HTTPS catalog GET
to that beta host returns 404; the production public endpoint returns HTTP 200
and 94 Adele results without credentials. Thus there are two configuration
obstacles, not evidence of a KaraFun playback regression. No SingWS bundle
process was running at the diagnostic check.

The private profile's isolation omitted the catalog dependency. Do not fix this
by copying live host credentials: that would reconnect rehearsal queue/history.
The smallest proposed code change is independent public catalog access without
a tenant requirement, using an explicit working catalog URL for the test app.
This diagnosis did not change source, the installed bundle, settings or server.
KaraFun search remains blocked in this test build pending that change.

## Statistics server deployed — 2026-08-31 10:23 PDT

The user explicitly requested production deployment. The five coordinated PHP
files are now live on wskar.com: `api/v1/singer_history_sync.php`,
`api/v1/manage_singer_history.php`, `submitreq.php`, `history_admin.php`, and
`funstats.php`. Deployed hashes match the tested source. WSK requests were
closed, and other open tenant flags had stale/empty queues rather than recent
show activity.

All 16 existing tenant history databases and the previous five PHP files were
backed up under `/root/singws-statistics-deploy/20260831T172139Z/backup`, outside
the webroot in a private directory. Only the additive `provider_metadata`
column was explicitly migrated in WSK history. Every pre-existing WSK history
row and tombstone matches the backup; queue, settings, config and request
accepting flag hashes are unchanged. No history reset or app release occurred.

Five isolated PHP suites passed again. The production PHP interpreter and the
deployed helper each passed a scratch-database probe: twelve syncs preserve one
streaming performance and its provider ID. Live Fun Stats and history admin
return HTTP 200; the updated Fun Stats label confirms new code is served.
Authenticated history sync returns HTTP 200/ok with zero singers/songs/plays;
history management still rejects an unauthenticated request with HTTP 401.

Deployment manifest, HTTP checks and receipt:
`/Users/Daniel/Documents/SingWS/server-deployments/20260831T172139Z/`.
Guarded code-only rollback is prepared at the remote deployment directory's
`rollback.py`; it was not executed. Do not restore an old database over new
performances. Full report: `../SingWS-Server/deploy/2026-08-31-statistics.md`.

The separate SingWS Test profile remains disconnected from the live website;
deployment did not change its credentials or upload its test history. The
operator has confirmed the waveform works in that build. Remaining playback
rehearsal and any deliberate live-client connection are separate steps.

## Private Intel test build — 20260831-040139, not released

The user requested a build to rehearse before releasing. A separately named
and identified app now exists at
`/Users/Daniel/Applications/SingWS Test.app` (bundle ID `com.singws.app.test`).
Executable SHA-256:
`19f881e6fc5ff04ef984afd9f0d7c168a584669bcb1d0616de2d32a00ae76dad`.
The public version remains 0.4.6.5; no release, installer replacement or server
deployment occurred. `/Applications/SingWS.app` is still `ecfcb0e0...a0489`.

The test bundle is frozen from a source snapshot with all pending fixes. Only
that snapshot adds the timestamp to the host window title and a runtime hook
defaulting SINGWS_HOME to a persistent private test profile. The profile,
launcher, ZIP, exact source diffs, manifest and checklist are in
`/Users/Daniel/Documents/SingWS/Test Builds/20260831-040139/`.
It copies the library, playlist, artwork and caches but starts with empty
queue/history, no website credentials and no automatic updates/log emailing.
Real media files are referenced, not duplicated or changed.

Preparing this profile revealed that song_index and three BGM playlist paths
ignored SINGWS_HOME. `song_index.py` and `0.2.18.1.py` now honor the same data
root as the rest of the app; the ordinary default is unchanged. Three tests in
`test_profile_isolation.py` verify database/phrase paths and playlist
load/analysis/save without altering a simulated live profile.

559 desktop regressions, 54 native-backend tests and five isolated PHP suites
pass. The bundle passes 432 Intel architecture checks, 840 macOS-12 checks,
native-library load probes and strict deep signing. Actual frozen main,
BGM engines, transition analysis, song index and profile hook match the build
snapshot. The packaged helper handles a missing file then measures valid audio.

The test app was launched, but its initial GUI inspection reached the macOS
Documents-access permission prompt. The user was asked to click Allow; startup
and physical playback cannot yet be signed off. The old app declined a graceful
AppleScript quit (-128); it was not killed. Ask the operator to close that copy
before playback tests. Only the built-in display is attached. Full status:
`docs/verification/2026-08-31-private-test-build.md`.

## Log audit / safe crash reporting — source fix, not installed

Reviewed the user's three Aug 30–31 logs and macOS crash reports. The four
14:30 Aug 30 native aborts belong to a temporary `/private/tmp/.../SingWS.app`
bundle, not the evening installed session. Their faulting stacks enter
`QMessageBox.critical` through Python's exception hook. The current handler
still tries to construct that widget without checking for a GUI application.

`exception_handler` now shows its existing dialog only on a live QApplication's
GUI thread, never during shutdown or in headless/startup contexts. Report-write
and optional send failures cannot suppress the original exception on stderr;
the dialog no longer claims a report was saved if writing failed. Eight isolated
process tests cover these cases, including a real unhandled exception exiting
with Python status 1 rather than a native abort. Two regressions failed before
the change. The combined app/history/playback/analysis run passes 530 tests.

The 01:35:14 completion conflict for request 1788161651096 recovered at
01:35:20 on attempt 2. No server lifecycle changes were justified by that log.
Older helper timeouts and unsupported-compression records precede the installed
analysis fixes and documented archive recovery below. Preview-server timeouts,
retryable decoder errors, and startup stalls remain observations, not proven
new root causes. Details and exact test command:
`docs/verification/2026-08-31-log-audit.md`.

Installed executable remains `ecfcb0e0...a0489` (0.4.6.5). The app was running
and its live log continued normal polling during this audit; all tests used
scratch SINGWS_HOME. No build, install, server deployment, media edit, or live
show-data reset was performed. Rehearse a rebuilt app before show installation.

## Singer/Fun Stats inflation — source fix in both repos, not deployed

Reproduced the cause of Shawn's growing counts with real app/PHP sync round
trips against scratch SQLite. Python kept KaraFun provider/track identities;
PHP stripped provider metadata and returned the same song as a local row.
Subsequent syncs summed the streaming records into that growing local snapshot.
The pre-reset backup shows this exact pattern (Self Aware: local 2,925 plus two
KaraFun rows of one play each; Apocalypse: local 1,555 plus a KaraFun row of one).
The deployed PHP file hashes match the pre-fix source.

Server history now retains provider metadata in an additive JSON column and
uses the same song keys as the app, including provider-specific deletions.
Duplicate cumulative snapshots merge by maximum, not addition. Desktop remote
merges preserve newly completed plays even when a response has an equal/older
timestamp. Singer totals returned by sync derive from the retained song counts.
Web submission no longer records a performance; the existing host completion
path does. Fun Stats ignores zero-play saved songs. The recent-song card is
accurately labelled with lifetime totals for recently sung songs: the existing
data does not contain dates for every performance, so it cannot calculate true
30-day totals.

514 combined app regressions pass, including actual Python↔PHP round trips,
provider preservation, repeated sync, legitimate repeats, stale responses,
deletion, and duplicate/aborted completion callbacks. Five PHP suites cover
history, Fun Stats, request retries, singer management and pending completion,
using a disposable server copy. Run them safely with
`python3 ../SingWS-Server/tools/run_history_regressions.py`.
Full findings, test commands and rollout boundaries:
`docs/verification/2026-08-31-statistics-counts.md`.

The cleared live history and its backups were not modified. Existing inflated
song snapshots cannot be repaired reliably from aggregate totals; do not
restore the old history. These changes are not in the installed app or on
wskar.com yet. Deploy the coordinated server files outside a show, then build
and validate the app with the other pending fixes before installation.

## Background track transitions — source fix, not installed

The user requests smoother BGM crossfades with no silence between tracks.
The old scheduler selected `verified_dead_tail` but still counted back from
the file's duration, shortening the overlap to two seconds. Show-log examples
include Moliy / Shake It To The Max (21:50:03), Dorothy / TOMBSTONE TOWN
(22:28:25), and Jimin / Who (23:06:37). Their cached silent tails are 2.6,
2.2, and 2.2 seconds respectively: that policy could begin after audible
content had already finished. Paired native logarithmic slides also did not
use the equal-power curve already described in the player.

`0.2.18.1.py` now schedules against validated audible content bounds and
compensates for queued BASS audio. Known incoming silence is skipped with a
small analysis margin; unknown/stale metadata retains the full file bounds.
Late/manual transitions shorten to fit remaining audio, with a 100ms recovery
fade after EOF or detected silence. A worker prepares the next BASS source;
its result is discarded after a playlist, source, or engine change.

`bass_background_engine.py` holds the next source paused, not merely muted,
and applies paired equal-power BASSmix envelopes on the native audio clock.
Normalization and mixer-master fades remain separate. Completion follows the
incoming audible position, so pausing cannot cause a GUI timer to promote an
unfinished fade. The meter ignores paused preloads. The libmpv fallback accepts
the same incoming content offset; its mixing implementation is unchanged.

Native decode-only mixer tests cover continuity, normalized power, untouched
preloaded intros, cancellation, partial envelope failure, EOF and short files.
Scheduler tests cover silent padding, queued audio, late/manual starts,
stop-after-current, pause, and stale preload results. Details and commands:
`docs/verification/2026-08-31-bgm-crossfades.md`.
Installed 0.4.6.5 remains `ecfcb0e0...a0489`. No build/install or physical-output
listening test was performed. Do not present this as an installed/show-tested
fix; a rebuilt app still needs repeated playlist transitions and karaoke
interrupt/resume checks with the actual output device.

## KaraFun premature completion / orphaned launch — source fix, not installed

Dan / Sugarcult / Memory was marked complete at 00:12:59 in
`singws_2026-08-30.log`, while search was still running. The worker activated
the result and published playing at 00:13:09 after the active session and
Complete dialog were already gone. No monitor existed at the premature
completion, and no monitor completion event was logged.

Reproduced a matching trigger against the pre-change dialog: Qt Return invokes
the default Complete button. The dialog was shown/activated after automation
started, while its search sends Return. Actual key routing that night is not
logged, but the old dialog's erroneous Return behavior is reproduced.

The dialog now has no default/auto-default buttons, opens before the launch
worker, and does not activate itself for automatic playback. Explicit Complete
still works. Launch script calls check active-session identity before/after;
queued handoff/fade/success callbacks ignore ended sessions. Monitor results,
queued completions, and dialog buttons are bound to their original active
session, even if the same request object is later replayed. Finish requests now
log action and submission state. Already-running external AppleScript cannot
be interrupted by these Python checks; they prevent subsequent launch actions
and stale result application.

Added `test_karafun_lifecycle.py`: keyboard versus explicit completion,
cancellation during search, old-dialog rejection, and monitor completion versus
a replacement session. 136 focused lifecycle/provider/performance tests pass
with scratch SINGWS_HOME and qtvenv offscreen. Live logs stayed unchanged.
The installed 0.4.6.5 executable is still `ecfcb0e0...a0489`; no new build
has been installed. Before treating this as show-ready, run a built-app test:
KaraFun search → full song → automatic/manual completion → next local CDG/MP4
with visible audience video, ticker, and correct focus; repeat with a cancelled
launch and a returned/replayed request. This is not yet end-to-end validated.

## Respect laptop background work — source fix, not installed

The user reports SingWS raising over other laptop apps. Installed 0.4.6.5
still contains the one-second ticker restack guard and unconditional KaraFun
host activation; its hash remains the documented `ecfcb0e0...a0489`.
The ticker guard now skips restacking while the application is inactive,
without stopping playback or rendering. Delayed startup focus requests only
activate the host if SingWS is still foreground. KaraFun host-return requests
(including the delayed retry) only reclaim focus while SingWS or KaraFun is
foreground; a browser/editor remains in front. Transparent audience restoration
no longer explicitly activates the entire application.

Audience geometry, native child ordering, display placement and playback are
otherwise unchanged. Three regressions cover background ticker restacking,
foreground-app selection and delayed focus restoration. Verify with scratch
`QT_QPA_PLATFORM=offscreen ./qtvenv/bin/python -m unittest
test_performance_safety test_karafun_provider`. Native macOS focus behavior and
audience ticker visibility while switching apps still require an installed
on-screen test; these changes have not been built or installed.

## Live singer-history reset completed 2026-08-31

At the user's request, local and wskar tenant `wsk` singer history were backed
up and cleared while SingWS was closed and the local queue empty. The legacy
server `history` table was also cleared so old totals cannot reappear when a
singer returns. Deletion markers were retained/added to block older sync data.
Live history sync and Fun Stats both verify zero singers and performances.
Backups and reset details:
`../history-reset-backups/20260831-021037/README.md`.
Queue, library and settings were unchanged. This was a data reset, not a fix
for the underlying statistics inflation. Do not restore old history casually.

## Audience rotation: hide singers without songs — source only

At the operator's request, `RotationView.update_rotation` excludes empty and
all-skipped-song slots from the audience rail, displayed count, rotation-start
header and upcoming-singer panels. Host slots, ordering, markers, history and
server data are untouched. The existing model-view regression now verifies
the new audience filtering and preservation of host data. This change is not
built or installed; installed 0.4.6.5 remains unchanged.

## KaraFun activation and slow verification — source fix, not installed

Athena / Mahalia / Sober in `singws_2026-08-30.log.2026-08-30`:
search began 23:56:22, exact result at :30, renderer handoff finished :53
after a retry, first idle probe at 23:57:09, recovery at :09, first positive
playback hint at :28 (with an incorrect manual warning), confirmation at :46.
These are local automation delays; logs do not establish a streaming/network
failure or the exact instant audio started. The installed executable matches
the documented 0.4.6.5 hash and contains the earlier nonblocking handoff fix.

`0.2.18.1.py` now completes result activation and its existing 0.8-second
settling delay before scheduling the renderer handoff, preventing overlapping
coordinate-click sequences. Completion polling reads role plus only relevant
button/static-text attributes, instead of name/description/help/value on every
node; polls taking >=4 seconds log their measured duration. A first positive
playing hint suppresses the erroneous manual-start warning while the second
observation is pending. Existing matching, renderer recreation, screen placement,
two-observation confirmation and end-of-song behavior remain in place.

Focused tests: scratch-data `QT_QPA_PLATFORM=offscreen ./qtvenv/bin/python -m unittest
test_karafun_provider test_performance_safety`. The new monitor simulation covers
idle recovery followed by slow positive observations without a false warning.
The generated monitor script compiles with `osacompile`. No live automation
was executed; actual startup speed and display behavior still need a built-app
song test before shipping. The now-singer animation fix below is also unbuilt.

## Now-singer bar animation — source fix, not built or installed

The operator card's `BarLevelMeter` still expected level samples from retired
audio paths; current mpv playback has no level tap. It now accepts a playback
provider and uses decorative motion when no measurement is available. The host
gates this on karaoke playback and its pause state. Measured silence and stale
samples retain their existing zero-level behavior; stopping still stops the
timer. No audio routing, DSP, transport levels, or end detection changed.

Changed `0.2.18.1.py` and added two regressions in
`test_performance_safety.py`. All 109 tests pass using
`SINGWS_HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen ./qtvenv/bin/python -m unittest test_performance_safety`.
An isolated offscreen widget run also captured distinct timer-driven active
frames and a paused baseline. The live log count remained 99,025 lines.
Installed 0.4.6.5 executable hash still matches `ecfcb0e0...a0489` above;
decompressed main bytecode confirms the legacy provider and absence of this fix.
A built-app playback/visual check remains before shipping.

## Same-version 0.4.6.5 release refresh

The verified running app is packaged in a new Intel installer without changing
APP_VERSION. Release verification and checksum are documented in
`docs/verification/2026-08-30-loudness-release-refresh.md`. The refresh supersedes
the older analyzer blocker below. Existing 0.4.6.5 users need a manual download
because there is no version increase. The live scan was left running.

## Follow-up: continue past individual analysis failures — installed

The first pipe fix stopped the user's real Full scan after White Hot succeeded
and the next track returned `libmpv ebur128 produced no integrated loudness`.
That safeguard incorrectly treated a reported per-track error like a dead
helper. The follow-up introduces `AnalysisTrackError`: a received error response
skips that track without writing a permanent failure, closes its native helper,
and continues. Transport/pipe failures still use `AnalysisHelperError` and stop
the batch safely. The native worker resets its session after reported errors,
so consecutive problem tracks cannot disable subsequent analysis.

Installed `/Applications/SingWS.app` is still 0.4.6.5, executable SHA-256
`ecfcb0e0771c7ff6b33eee267528540117c85d923ac06acc29fc2122a40a0489`.
Previous bundle:
`/Applications/SingWS-0.4.6.5-before-track-error-fix-20260830.app`.
No new cache repair was required: 14,123 valid measurements and 70 structural
failure records were retained. Both scratch and normal installed launches
passed; the scratch app was closed before normal app reopened at 14:31.

Tests: 805 tests + 24 subtests, plus 247 focused GUI/regression tests.
A scratch run of the next 16 actual library items (diagnostic audio timeout
shortened to 8s) completed without cancellation: 7 measurements persisted and
reloaded unchanged, 9 analysis errors left uncached/retryable. These include
native decode timeouts, not only immediate missing-LUFS responses. The Coolio
MP3 produced many decoder `Header missing` errors and format changes; archive
integrity alone does not imply valid audio. No media files were changed.
The packaged helper was separately verified to report a missing-file error and
then successfully measure a valid tone. Strict signing, frozen-code markers,
432 Mach-O architecture and 840 minimum-macOS checks passed; installed and
staged executable hashes match. No full-library completion or new DMG claimed.

## Loudness helper pipe fix — installed 2026-08-30

The analyzer blocker below is now repaired in `/Applications/SingWS.app`
(still version 0.4.6.5, executable SHA-256
`a6f4f1717d16c9a293f9990e9d1ad324bee1c9fb18525b2a2e606d1cace5ccc9`).
The old app is retained at
`/Applications/SingWS-0.4.6.5-before-scan-fix-20260830.app`.

Root cause reproduced against the installed helper: TextIOWrapper.readline
read ahead past the startup log into the result, while select subsequently
waited on an empty OS pipe. The helper had already finished, and was waiting
for another request. Binary unbuffered pipe reads with explicit line assembly
fix this, including partial-line timeout handling. The batch now stops and
cancels companion workers on helper failure without caching it as a bad song;
the UI reports the stop. Fast mode also propagates helper errors. Failure
schema 3 retries ambiguous version-2 failures. Structural ZIP failures remain
cached. The repair utility refuses pending checkpoints requiring clean quit.

SingWS was closed cleanly before repair: 119,276 ambiguous failure records
removed, all 14,122 valid records then present preserved exactly, including
all 14,120 original measurements. Backup:
`~/SingWS/cache-backups/loudness-poison-repair-20260830-141831/loudness.json`.
70 structural failures remain. No full rescan has been started by this task;
normal Full/Turbo can resume without Force.

Verification: 802 tests + 24 subtests in the non-GUI runner; 244 focused
GUI/regression/transport tests; final repair tests 3/3. Three real previously
poisoned ZIPs successfully measured through the staged helper, persisted and
reloaded unchanged in a scratch home. Binary markers, 432-file x86_64 check,
840-file macOS-12 check, bundled media loading, strict signing, scratch launch
and installed launch passed. Installed executable matches staged SHA exactly.
No new DMG/release was published. Full-library completion and external-display
playback were not tested in this task. Source changes remain uncommitted.

## 0.4.6.5 readiness audit: analyzer blocker found

The installed and running app is 0.4.6.5; frozen-code markers, strict signing,
architecture, minimum macOS version, bundled media loading, and DMG checksum
all pass. The non-GUI runner passes 799 tests plus 21 subtests; a separate
matching-Qt run passes 202 GUI/performance tests after correcting two obsolete
test assertions. All 401 repaired ZIPs pass integrity checks, and the 70
quarantined files are absent and no longer indexed. Details and test outputs:
`docs/verification/2026-08-30-show-readiness.md`.

**Do not treat the loudness repair as complete.** The 08:12 live cache contains
68,667 new-version `no measurable loudness` failures and 24 helper timeouts.
After three helper failures, the isolated session disables itself but the batch
keeps marking subsequent unmeasured songs failed. The old-version repair tool
does not remove these version-2 records. No live data or application code was
changed by the audit. Stop further full/Turbo scans pending a session-failure
guard, real installed-helper validation, and a backed-up repair while closed.
External-display playback, audible crossfades, and KaraFun end-to-end acceptance
also remain unverified by this audit.

## Detached OpenKJ-style ticker repair (installed for visual test)

The Intel show Mac now uses the pre-rendered QPainter ticker that was smooth in
the 0.4.1-era builds, hosted in a separate non-activating transient window.
This restores its elapsed-time, refresh-rate-paced fractional pixmap scrolling
without returning the ticker to mpv's native-child stacking hierarchy.  The
uneven QML cached-layer experiment was removed.  Other platforms retain the
render-thread QML ticker.

The installed `/Applications/SingWS.app` is this build and the replaced bundle
is preserved at `/Applications/SingWS-0.4.6.4-qml-ticker-20260830.app`.
The installed app launched at 08:12 with
`backend=detached-openkj-painter`, while the Qt Quick audience transition layer
also initialized normally.  Automated verification passed: 200 focused GUI /
show-screen tests and the full 799-test plus 21-subtest runner.  The build
passed x86_64, bundled-media, macOS-12, and strict signing checks; only DMG
creation hit the machine's recurring `hdiutil: Device not configured` error.
CDG/video and actual scrolling smoothness still require the operator's live
visual test.

The detached painter now also implements the ticker lighting natively in the
same paint pass: moving ribbon/atmosphere, queue-change flash, countdown pill
and pulse, live indicator, and edge glow.  It exposes the existing
`ticker_vfx_enabled` control, while retaining the isolated painter surface and
pre-rendered marquee.  The follow-up build passed 181 focused tests, the full
799-test plus 21-subtest runner, strict signing, and a scratch launch reporting
`backend=detached-openkj-painter effects=available`.  It is staged at
`/private/tmp/singws-painter-vfx.Ru9c2n/dist/SingWS.app`, but is not installed:
the running normal app rejected the clean quit request with `User canceled`,
so its bundle was deliberately left untouched.

## Karaoke archive recovery after loudness-cache audit

All 471 retained structural loudness failures were audited with 7-Zip. Seventy
unusable archives were moved, not deleted, to
`~/.Trash/SingWS-unusable-karaoke-20260830-0745/` with their library-relative
folders preserved: 19 contained CDG graphics but no real MP3, and 51 failed
integrity testing with no individually extractable MP3 member. Nine of the
failed archives still had extractable CDG data, but no usable audio, so they are
included in the same reviewable Trash set.

The other 401 archives were recovered. 397 healthy Deflate64 ZIPs (1.53 GiB)
were extracted with 7-Zip and rebuilt using standard Deflate. Each replacement
was verified by both Python `zipfile` and 7-Zip before being installed; the
post-run audit found zero integrity failures and zero Deflate64 members. Four
more healthy ZIPs were rebuilt after removing only `__MACOSX`/AppleDouble junk
entries which had been mistaken for duplicate MP3/CDG pairs. Original archives
were subsequently moved to Trash at the operator's request under
`~/.Trash/deflate64-repack-20260830-074824/` (397 files) and
`~/.Trash/deflate64-repack-20260830-075352/` (4 files). The converted library
copies were reverified immediately before that move.

All 471 old failure-cache records are now harmlessly stale: 70 source paths no
longer exist and all 401 repaired archives have changed file signatures, so the
normal (non-Force) loudness scan will retry the repaired songs while retaining
every valid LUFS measurement. A normal library rescan is required once so the
70 trashed tracks disappear from search results.

## Installed post-release loudness-cache repair and smoother ticker

The 2026-08-29 Turbo resource failure had actually left 117,532 legacy ZIP
records as `no measurable loudness`, not only the narrower structural message
handled by the first release fix. The live cache was repaired atomically while
SingWS was closed: all 14,120 valid LUFS measurements were preserved, 117,532
poisoned ZIP records plus 2,399 ambiguous legacy non-ZIP/time-out records were
removed for retry, and 471 specific CRC, deflate, header, unsupported-
compression, or invalid-package failures remain cached. Backups are under
`~/SingWS/cache-backups/loudness-poison-repair-20260830-071049/` and
`~/SingWS/cache-backups/loudness-poison-repair-20260830-073214/`.

New failure records carry `failure_version=2`. Legacy ambiguous
`no measurable loudness` and Turbo-helper time-out records are retried once;
if genuinely bad, they are immediately cached at the current version. The
repair utility performs the same narrow cleanup with a backup and atomic
replace while asserting that valid measurements are unchanged.

The detached Intel QML ticker keeps exactly the validated transient-window and
CDG/video stacking path. Only its moving glyph item changed: text is cached as
a smooth texture layer and `XAnimator` moves that layer with subpixel filtering,
avoiding Intel glyph re-rasterization/pixel snapping that looked choppy.

The complete scratch suite passes 797 tests plus 21 subtests. Matching-Qt
ticker/show-surface coverage passes 67 tests, including construction of the
detached render-thread ticker and the unchanged transition plane behavior.
Python compilation and `git diff --check` are clean. Nothing in this section
was published as a new DMG. The Intel bundle passed its architecture, bundled-
media, macOS 12 minimum-version, signing, staged scratch-launch, and installed
scratch-launch checks. It is installed at `/Applications/SingWS.app`; the prior
tested show build is preserved at
`/Applications/SingWS-0.4.6.4-pre-ticker-20260830.app`. The new ticker still
needs operator judgment with a long real queue on the audience display.

## Installed 0.4.6.4 replacement after live CDG/ticker validation

The final Intel build was installed at `/Applications/SingWS.app` after a real
CDG test confirmed the GPU singer transition, CDG video, background video, and
smooth render-thread ticker all work together. The transition QQuickView now
hands its plane back to mpv when inactive; the ticker QQuickView uses a detached,
non-activating transient surface aligned to the audience ticker strip.

The complete scratch suite passes 793 tests plus 21 subtests, focused GUI
surface coverage passes, the bundle passes x86_64 architecture, bundled-media,
macOS 12 minimum-version, strict signing, and installed scratch-launch checks.
The verified installer is `SingWS-0.4.6.4-x86_64-installer.dmg`, SHA-256
`3b1efbe462580dac3aa33d89b12e69173eeb81956c2baab7846dca2980d8c6bc`.
The previous installed copy is preserved at
`/Applications/SingWS-0.4.6.4-pre-20260830-fixes.app`.

## 2026-08-29 show follow-up: Intel surfaces, KaraFun start latency, analysis failures

The complete show logs confirmed that the installed 0.4.6.4 transition-surface
retirement code ran, but the audience CDG video remained occluded. The operator
identified v0.4.6.1 as a known-good visuals-plus-CDG baseline. History traced
the regression to v0.4.6.2's repeated native/Cocoa ancestor reordering, which
could lift a shared native container above the video. The transition layer now
uses the v0.4.6.1 Qt-only `raise_()` behavior again: no native ancestor walk,
no container restack, no delayed repeated restacks, and no zero-size retirement.
The ticker likewise raises only its Qt widget. The v0.4.6.1 periodic Qt-only
ticker guard is restored at a one-second interval, so an AppKit late restack is
repaired promptly without touching a shared Cocoa ancestor.
`quick_gpu_surfaces=auto` remains enabled on Intel, while the explicit
Off/environment override remains as a safety switch.

A real staged-build CDG test then showed both native mpv views presenting while
the picture remained covered after a `star_tunnel` effect. This disproved the
simple v0.4.6.1 overlay revert on the current stack. The transition container
now occupies the top plane only while QML reports `active`; when the animation
ends it is lowered beneath video without resizing, hiding, destroying, or
walking Cocoa ancestors. The ticker stays on its independent guarded plane.
The follow-up live test confirmed CDG video became visible after the effect,
while the Quick ticker remained behind mpv. Its guard now raises both the ticker
widget and its own non-overlapping bottom-strip container every second, without
reordering any shared native ancestor.

A second live test proved that even the ticker's own container raise does not
move its Quick native child above mpv on this Intel/macOS stack. Intel now uses
the reliable painter ticker independently of the Quick transition capability.
GPU transitions remain enabled and retain the verified video-plane handoff;
only the continuously retained ticker backend changes. `SINGWS_QUICK_TICKER=1`
exists solely as a diagnostic override.

The painter ticker was visible in the third live test but the operator confirmed
its scrolling was choppy. The Intel render-thread ticker is therefore retained
but moved out of the mpv native-child hierarchy: its QQuickView is now a
non-activating transient surface positioned over the audience window's ticker
strip and resynchronised by the existing one-second guard. This preserves QML
`XAnimator` scrolling/effects while avoiding the child-plane conflict.

All four automatic KaraFun searches found and activated the intended result;
three completed and one was explicitly returned to the queue.  Each start
nevertheless waited up to 12 seconds for a Dual Renderer handoff which took
longer and completed afterward.  Result activation now proceeds immediately
after scheduling the handoff, while renderer recreation/fullscreening continues
in parallel.  Exact-match, playback verification, one-shot recovery, and the
operator warning remain unchanged.

The logs also exposed a poisoned loudness failure cache: a Turbo run recorded
roughly 119,000 valid ZIPs as lacking a readable MP3 after a temporary resource
failure.  That specific cached structural claim is now revalidated against the
ZIP directory, so valid single-MP3 archives are retried and overwrite the bad
entry while genuinely invalid archives remain skipped.  ZIP extraction no
longer swallows its underlying exception, and temporary filesystem errors stop
the worker without signature-blacklisting the track.

Focused fresh-Qt transition/KaraFun/performance coverage passes 168 tests.  An
additional 30 focused non-GUI tests pass.  Python compilation and
`git diff --check` are clean.  The complete scratch-data runner passes 792 tests
plus 21 subtests; its documented mismatched Qt environment excluded GUI modules,
which are covered by the fresh-Qt run above.  Three request terminal updates
briefly received `cross_store_sync_conflict`, then succeeded through the durable
second push within one to three seconds; no server change was needed.  Nothing
has been built or installed, and the changes still need an after-show on-screen
CDG plus real KaraFun smoke test.

## Same-version 0.4.6.4 show-fix replacement (2026-08-29)

The Intel replacement candidate includes the stuck Show Screen transition
surface fix and the verified audio-tail BGM handoff fix below.  Release
verification passed 790 tests plus 21 subtests in the scratch-data runner and
168 focused fresh-Qt GUI/transition tests.  The app passed x86_64 architecture,
bundled-media loading, the macOS 12 minimum-version sweep, staged strict
signing, and DMG verification.  A hidden scratch-data Cocoa launch from the
mounted DMG reached BASS, Qt Quick VFX, the ticker, and the audience window in
1.53 seconds and honored the timed smoke exit.  Its frozen offline helper
returned valid LUFS/peak values for the real MP4 fixture.  The replacement Intel
DMG is 151,674,726 bytes with SHA-256
`8c4e189e1d6ce2cbdff1058762ff765cc1e79b9339b54829064c627e5f789f98`.
It is being published as a same-version `v0.4.6.4` replacement; it must not be
installed over the running live-show app until the operator explicitly asks.

## Verified audio-tail BGM handoff (2026-08-29, 0.4.6.4 replacement)

Live 0.4.6.4 playback of Sound Choice `SC8671 10 - David Bowie - Changes`
correctly scanned its last audible audio at 219.73s in a 230.43s file, but still
left 10.70 seconds of dead air.  The CDG visual scan conservatively returned
`static_or_active_nonblank_final_screen`, and the playback path incorrectly
required a verified visual endpoint before it would even start the audio-only
BGM crossfade.

The source now starts the configured three-second BGM fade as soon as playback
passes the verified audio endpoint, even if a static/nonblank CDG final card is
retained.  Actual early song completion still requires the existing verified
visual endpoint and final-lyrics gates, so this closes audible dead air without
cutting lyrics or clearing the audience image.  The installed app and live show
were not touched; after-show verification remains required.

## Stuck Show Screen transition surface (2026-08-29, 0.4.6.4 replacement)

During a live 0.4.6.4 show, a CDG track decoded and advanced normally but the
audience display remained black behind the ticker and request QR after the
`mosaic_tile_reveal` singer-start transition.  The 0.4.6.4 transition container
was raised above the retained libmpv view but remained a full-screen native
child after QML made the transition inactive; on macOS, that nominally
transparent child can still occlude libmpv as solid black.

The source now keeps the existing QQuickView alive but collapses only its native
window container to zero size whenever the transition becomes inactive.  It
restores the saved maximum size immediately before each next-up, singer-start,
or outro animation.  This avoids the historically crash-prone hide/recreate
path.  The focused Show Screen VFX suite passes 18 tests in the fresh Qt venv;
Python compilation and `git diff --check` are clean.  The installed app and live
show data/settings were not touched.  This still needs an after-show macOS
on-screen smoke test with transitions enabled before building or installing.

## Turbo first-batch timeout loop (2026-08-29, released in 0.4.6.3)

Live inspection of the installed 0.4.6.3 build found Turbo stopped at 4/120,428
with all four parent workers waiting for isolated-helper responses. A failed
120-second compact-transition request was silently retried through a replacement
helper for another 120 seconds, making one bad first-batch file look like a
four-minute freeze. Turbo now makes one 45-second isolated attempt (plus the
existing five-second protocol grace), logs the filename and reason with
`retry=0`, marks the unchanged file failed, and advances. Normal non-Turbo scans
retain their 120-second behavior. The scratch-data suite passes with 790 tests
plus 21 subtests. The replacement Intel DMG was mounted and its app and frozen
video helper were launched successfully. Its SHA-256 is
`bf408e233a89e5d2daa3c0a27cd15e88a3a57be69ea028a08ecc7f0f7975af15`.

## Duplicate manager select-all (2026-08-29, released in 0.4.6.3)

The duplicate results dialog now has a `Select All Duplicates` action. It checks
only items carrying the cleanup-eligible checkbox flag, so recommended keepers
and same-audio/different-CDG review versions remain unselected. The scratch-data
suite passes with 790 tests plus 21 subtests. It ships in the same replacement
0.4.6.3 installer described above.

## Turbo MP4 visual-scan stall fix (2026-08-29, released in 0.4.6.3)

Live testing of the installed 0.4.6.3 candidate showed Turbo Full Scan advancing
MP4 files in roughly 43–49-second batches, with many KVDM tracks grouped in the
stalls. Four audio helpers were isolated, but each corresponding Qt worker still
started an in-process libmpv tail-thumbnail decode, causing four simultaneous
video decoders, 1.0–1.7-second GUI stalls, and a 244 MB RSS rise in four minutes.

MP4 visual backfills now run through the recyclable offline helper and are
serialized through one cancellable slot while the four audio helpers remain
parallel. Waiting workers and the helper-response boundary poll cancellation
every 250 ms; cancellation terminates a still-decoding helper. The video-only
job disables audio: a real 20-second fixture tail fell from 20 seconds to 2.28
seconds once null audio stopped pacing the decoder near realtime. The progress
dialog identifies the waiting/analyzing-video-ending stage, and start/finish
diagnostics include the file, elapsed time, and cancellation state.

The isolated video protocol and real subprocess path both pass, along with the
focused transition/recent-regression tests. Python compilation and `git diff
--check` are clean. The GUI source guard was added, but this machine's documented
Qt platform-probe abort prevented that GUI module from running in the combined
command. This change is not built or installed; the currently running scan still
has the old behavior.

Transition results now have the same crash-resume property as loudness results.
Each successful batch audio or visual merge appends a compact JSONL checkpoint;
cache load replays both the normal checkpoint and an interrupted-compaction
checkpoint with later rows winning. A successful atomic full-cache replacement
then removes the checkpoint. Abrupt quits between the per-track result and final
Turbo compaction therefore no longer repeat completed MP4 work. Three focused
checkpoint recovery/compaction/malformed-row tests bring the focused total to
52 passing tests with scratch show data.

Same-version release verification ran on 2026-08-29: 790 tests plus 21
subtests passed through the scratch-data release runner. The fresh Qt run made
198 tests, with 197 passing and only the documented stale ticker source
assertion failing; the removed module was excluded because it no longer exists.
The new Intel app passed x86_64 architecture, bundled-media loading, and the
macOS 12 minimum-version sweep. Its staged copy passed strict signing, launched
cleanly with scratch data, and returned valid samples through the frozen offline
video-tail helper. After a host restart cleared the disk-image service failure,
the replacement DMG was created and verified, and the app and frozen video-tail
helper were both run from its mounted image. The same-version `v0.4.6.3` tag,
GitHub release asset, and update manifest were replaced with this build. The
Intel DMG SHA-256 is
`bf487c439ec67a9d2e1aadefe87f32c95d9b4001c22b77459cbba8640d2194d4`.

## Duplicate Song Manager (2026-08-29, released in 0.4.6.3)

Settings > Search/Library > Library Tools now exposes a review-first duplicate
manager for MP3+G ZIPs. It uses central-directory CRC/size only to narrow the
catalog, then SHA-256 verifies candidate MP3 and CDG members before making any
archive cleanup-eligible. Identical audio with different CDG data is displayed
as review-only. Exact audio+CDG groups receive a deterministic recommended
keeper, but no candidate is preselected. Explicitly checked archives move to a
timestamped `~/SingWS/duplicate-recovery/` folder and are removed from the
persisted library/search index; move failures attempt rollback.

The live 130,824-ZIP catalog completed read-only in 150.72 seconds and reported
1,053 exact audio+CDG groups, 1,057 selectable redundant archives, two
same-audio/different-CDG review groups, and 35 unreadable candidates. Four pure
audit/recovery tests and the GUI source safety guard pass; Python compilation
and `git diff --check` are clean. No live archive was moved.

## Full-library analysis acceleration (0.4.6.3 built, not yet published/installed)

The single-worker full scan now uses combined EBU R128 plus compact silence
boundary detection for karaoke instead of generating, transferring, and
persisting a 100 ms RMS envelope. A real library ZIP measured 2.48 seconds on
the old path and 1.17 seconds on the compact path with identical LUFS/peak;
the derived start/end were 4.38/200.69 seconds. BGM retains dense envelopes
for fade analysis. Karaoke transition cache serialization now omits raw
envelopes (the existing cache was already 17 MB for 2,059 records and projected
near 1 GB at library scale), while preserving derived audio/visual safety data.

Full loudness results are appended to a crash-resumable JSONL checkpoint during
the pass instead of rewriting the complete growing loudness JSON every ten
seconds; completion atomically compacts it. Existing CDG/MP4 visual metadata is
preserved and skips repeat decoding during a loudness refresh. Forty-nine
focused transition/post-show/performance tests pass with scratch show data;
Python compilation and `git diff --check` are clean. A broader combined Qt run
reached the documented local Cocoa platform-plugin abort after its completed
test bodies. Turbo multi-process analysis is deliberately the next milestone,
not part of this unbuilt change.

Decoder message collection is now filtered to the LUFS/peak/boundary values the
parsers actually consume and ebur128 per-frame reporting is quiet. ZIP member
extraction measured only 0.014–0.017 seconds and is not a useful optimization.
The complete 130,824-ZIP catalog was also checked through central-directory
MP3 CRC/size identities in 17.1 seconds: only 1,060 decodes (0.81%) are exact
duplicates, too little benefit to justify a duplicate-alias cache contract.
The operator-authorized live caches were moved, while SingWS was stopped, to
`~/SingWS/cache-backups/analysis-reset-20260829-0900/`; no queue, settings, or
history data was touched.

At the operator's request that rollback cache was then permanently deleted.
Turbo Full Scan now partitions pending items across four separately spawned,
recyclable analysis helpers. It bypasses only the single-worker semaphore,
retains the per-cache locks, always holds between tracks while karaoke plays,
supports one-button cancellation across all helpers, and performs one final
cache compaction after every helper exits. An isolated-process benchmark over
12 real full-track measurements produced 1.68 tracks/second with three helpers
and 2.16 tracks/second with four, so four is the measured default on this
six-core show Mac (29% faster than three in that run).

An exact-content cleanup audit distinguishes identical audio from identical
audio+CDG; only the latter is eligible for a recommended keeper. The proposed
review surface shows canonical path/naming and keeps deletion explicit rather
than automatically removing a potentially better lyric rendering.

Release verification for the Intel `0.4.6.3` candidate: 782 tests plus 21
subtests passed through the scratch-data release runner. The fresh Qt
environment ran 197 GUI tests with 195 passing; its two exceptions are baseline
test debt (one removed module name and one source assertion already stale on
`v0.4.6.2`), not changed behavior. The canonical build passed x86_64
architecture, bundled media loading, macOS 12 minimum-version, staged strict
signing, and DMG verification. The signed app from the mounted installer
launched with scratch data in 1.34 seconds with BASS, mpv, Qt Quick VFX, ticker,
and the audience window ready. Its frozen compact analyzer returned LUFS, peak,
duration, and audio edges for a real library MP3. The 151,672,698-byte Intel
DMG SHA-256 is `d0a832784f865db34043cd5f7aa667db8095b597b4166e505887a7093b9c3f3e`.
GitHub publication and local installation remain pending.

## Post-show KaraFun restart hotfix (2026-08-28)

Built and installed locally on the Intel show Mac on 2026-08-28. The signed
0.4.6.0 hotfix bundle is `/Applications/SingWS.app`; the prior bundle is
preserved at `/Applications/SingWS-0.4.6.0-rollback-20260828.app`. The Intel
installer is `SingWS-0.4.6.0-x86_64-installer.dmg` (SHA-256
`9d98e62201760f3853ebafe2763d5a2bb2a97e44b5ec8198a843b00b002d3d75`).
Architecture, bundled media, macOS 12 minimum version, strict signing and DMG
verification passed. Both the staged bundle and installed copy launched with
scratch data in about 1.8 seconds with BASS, mpv, Qt Quick VFX and ticker ready.
The empty scratch queue did not exercise a live transition or real KaraFun
handoff; those remain end-to-end show checks.

The 2026-08-27 live log showed every external KaraFun song restarting on the
first completion-monitor poll. KaraFun already reported `playing=1`, but the
fast-start recovery path still double-clicked the saved search result at
14–15 seconds because two consecutive playing hints were required for full
confirmation. Recovery now remains armed for genuinely idle starts but will
not reactivate a result while the current poll reports playback. The eight
focused KaraFun auto-start recovery tests pass with scratch show data; Python
compilation and `git diff --check` are clean.

The same logs exposed a second full-library analysis leak: RSS rose from
717 MB to 7.7 GB while the combined loudness/transition-envelope path ran.
Batch analysis now uses a recyclable helper process, capped at 100 tracks per
process, so libmpv/filter allocations are reclaimed by macOS without entering
the live show process. A real stereo WAV passed through the helper entry point
and returned LUFS, peak and 30 envelope windows. Batch transition records are
kept in memory and atomically flushed once at completion/cancellation instead
of encoding the 13 MB cache every ten seconds. Playback-side cache reads no
longer wait on the persistence lock. Synthetic external KaraFun references are
also rejected before local loudness lookup, eliminating predictable decoder
failures.

The same log was checked for the reported visual-transition repetition. The
installed 0.4.6.0 build used all 16 enabled transition styles exactly once in
each complete shuffle-bag cycle, so no chooser reset or missing configured
style was found.

The external KaraFun completion monitor now accepts the first explicit idle
state after playback has been confirmed. That state is emitted only when
KaraFun says nothing is playing and exposes no Pause/Stop control; requiring a
second full Accessibility scrape added 13–26 seconds of dead air during the
2026-08-27 show. The pre-playback safeguards are unchanged, so an idle result
cannot complete a track that was never confirmed playing.

Offline analyzer decoder chatter is now explicitly contained in the recyclable
helper's discarded stderr, and regression coverage pins both that boundary and
the existing signature-keyed failure cache for malformed media. The KaraFun
Dual Renderer creation wait is widened from two to six seconds inside the
first handoff attempt; the 2026-08-27 renderer consistently appeared after the
old window expired, causing the complete toggle sequence to run twice. The
outer retry remains as a bounded recovery for a genuinely failed creation.

## 0.4.5.8 cleanup in progress

On `cleanup/dead-media-paths-0.4.5.8`, `BackgroundMusicPlayer` no longer
contains the unreachable GStreamer fallback. The live BASS engine remains the
primary path and `LibmpvBackgroundEngine` remains the recovery path when BASS
initialization fails. Removed code included the old GStreamer pipeline builder,
meter callback, pipeline seek/state probes, timer-driven fades and crossfades,
output rebuild, and stale pipeline bookkeeping (about 940 lines). Playlist
realignment now checks the active native deck rather than a permanently absent
GStreamer object. A regression assertion prevents `Gst.` or the retired
pipeline fields from returning to the background player. Fifty-three focused
background/performance tests pass with scratch data.

The retired `python_karaoke_transport.py`, `ffmpeg_background_engine.py`, and
out-of-process `mpv_playback.py` implementations are also removed. Shipped
builds already excluded them; their remaining consumers were tests of the old
implementations and an obsolete manual smoke script. Intro-loop and CDG-offset
contracts now target the live `mpv_karaoke_transport.py` and
`mpv_playback_iina.py` paths. The duplicate FFmpeg background and Qt-audio
output tests were removed; native BASS/libmpv background and mpv transport
coverage remains. Fifty-four focused transport, release, and removal tests
pass.

The frozen bundle now post-filters Qt plugins automatically collected by
PyInstaller. It keeps Cocoa, Darwin audio, SecureTransport, the native network
reachability/style/SVG support, and ordinary artwork formats; it drops test-only
minimal/offscreen platforms, touch input, the unused Qt FFmpeg player plugin,
two unused TLS backends, and PDF/TGA/WBMP image handlers. Test-only Python
packages are excluded from the frozen graph. A trial Intel app passed
architecture, bundled-media and macOS-12 checks, shrank from 375 MB to 350 MB,
and completed a scratch launch in 1.68 seconds with BASS, mpv, Qt Quick, ticker,
and the show window active. The trial DMG step encountered a transient macOS
`hdiutil` device error after the app checks; the release build must rerun it.

Startup request reconciliation no longer emits a full `REQUEST-DIAG` plus
header refresh for every historical request and every terminal request already
absent from the local queue. Those rows are now summarized by count; terminal
rows that actually remove a live local entry retain their detailed audit. The
header refresh is batched once at the end of reconciliation. The tombstone,
relay, queue-authority, and show-critical suites pass with scratch data.

## Pending 0.4.5.7 show-screen hotfix

The 0.4.5.6 parent-window ticker repair called AppKit's
`orderFrontRegardless()` from the three-second ticker guard. On the installed
build this continuously reordered the audience parent, fought the rotation
window lifecycle, made Show Karaoke Screen appear not to open, and introduced
new GUI stalls. The periodic guard now raises only the ticker child. The whole
audience parent is reasserted once from `VideoWindow.showEvent`, preserving the
operator-observed close/reopen recovery without continuously disturbing other
show windows.

Focused show-screen and rotation safety tests pass. The broader performance
module reaches its known local Qt platform-plugin environment abort after its
non-GUI assertions; release verification must use `tools/run_tests.sh` as
documented in `AGENTS.md`.

## Released as 0.4.5.6 after the 2026-08-21 show

The 0.4.5.5 show exposed three operator-visible KaraFun/show-screen faults and
one pre-show performance freeze. These fixes are published in GitHub release
`v0.4.5.6`; the installed `/Applications/SingWS.app` remains 0.4.5.5.

When fast-start result activation does not actually begin KaraFun playback,
the completion monitor now retries the exact already-matched result once. The
old recovery clicked Play while KaraFun was still idle and had no loaded song,
which logged success without recovering the 22:58 Jazzystics track. The Play
control remains the fallback if the saved result location is unavailable.

The show-screen ticker guard now reorders the parent macOS audience window as
well as its ticker child, without activating it and only while external
KaraFun playback is inactive. This mirrors why closing and reopening the show
screen repaired the ticker after KaraFun had been fullscreened manually; a
child-only `raise_()` cannot repair a parent NSWindow displaced by AppKit.

Full-library loudness job enumeration now runs on a QThread before the progress
dialog is created. The 5.8-second 20:55 freeze occurred before the first worker
result and while the GUI was constructing the 134k-track job, so the existing
10 Hz worker-progress throttle could not address it.

Release verification: 774 tests plus 21 subtests passed. The Intel app passed
architecture, bundled media loading, macOS 12 minimum-version, signing and DMG
checksum checks. The published 165,859,307-byte installer matches the generated
0.4.5.6 update manifest. A scratch-data launch of the built app completed in
1.5 seconds with BASS, mpv, Qt Quick ticker, both displays and the new parent
window reassertion active. Live KaraFun result-retry behavior still requires an
end-to-end song test. Apple Silicon is unavailable for this release.

## Released and installed as 0.4.5.5 after the 2026-08-20 show

The installed 0.4.5.4 bundle exposed a KaraFun AppleScript syntax regression.
The artist-row matching code named an AppleScript variable `aS`; identifiers
are case-insensitive, so the compiler read it as the reserved keyword `as` and
every automatic KaraFun search failed with error -2741. The variable is now
`artistSize`, with a regression assertion in `test_karafun_provider.py`.

Focused KaraFun tests pass (33 tests), and a representative generated search
script for Sugarcult / Memory compiles with macOS `osacompile`. The show log
also reports Accessibility denial -25211, so SingWS must be enabled in System
Settings > Privacy & Security > Accessibility before an end-to-end KaraFun
test.

The same uncommitted work now requests the native macOS Accessibility prompt
once, 3.5 seconds after the first launch with automatic KaraFun queueing
enabled. A persisted marker prevents repeated launch prompts; the existing
song-time permission warning remains the recovery path if access is later
revoked.

The audience rotation screen now shifts the complete composition through a
six-pixel perimeter every 20 seconds (`rotation_burn_in_shift_enabled`) so the
otherwise-static title, sidebar, QR, clock and bottom bars do not occupy the
same pixels all night. Render-thread rail ribbons also keep moving when the
queue is too short to scroll. The 1280x720 offscreen layout was rendered before
and after a shift with no clipping or reflow; native QML rail content cannot be
captured by Qt's offscreen QWidget grab and still needs an installed on-screen
check.

The 8.5-second GUI stall at 21:44 coincided with the library analyzer racing
through its cached invalid-ZIP block. It emitted one queued Qt progress signal
per cached failure, fast enough to swamp the event loop. Progress is now
rate-limited to 10 Hz while always emitting the first and final item; a
5,000-cached-failure regression test observes exactly two updates.

Server queue refreshes no longer discard the host's selected request during
playback merely because another request arrived and shifted its row. Song
selection capture now includes the queue entry's stable ID, and the rebuild
restores the matching entry at its new row. If that request was actually
removed, selection is cleared as before, so a different request is never
silently highlighted.

The audience ticker could still disappear until the operator closed and
reopened the show screen. It was alive but macOS had restacked its native Qt
Quick child surface behind the retained video surface after the bounded
transition callbacks. The show window now reasserts ticker stacking whenever
it becomes visible and has a quiet three-second guard that raises the visible,
enabled ticker without taking keyboard focus. This self-heals late AppKit
restacking during a show.

Verification before release: 147 ticker/KaraFun/performance tests pass,
including the new self-healing invariant. The 124 recent-regression tests also
pass independently (4 skipped). Running both Qt
test groups in one Python process exited 134 during macOS pasteboard teardown
after the test bodies; the same recent-regression group is clean in its own
offscreen process. `git diff --check` is clean.

Release `v0.4.5.5` was published on 2026-08-21 as an Intel/macOS 12+ build.
The official runner passed 774 tests plus 21 subtests; architecture, bundled
media loading, minimum macOS version, signing, DMG checksum and asset-size
verification all passed. The signed DMG was installed at
`/Applications/SingWS.app`; the prior bundle is preserved at
`/Applications/SingWS-0.4.5.4-rollback.app`. A fresh installed launch was
visually checked and logged the native Accessibility preflight. The audience
ticker was visible. Apple Silicon remains unavailable for this release.

## Previous 0.4.5.4 release handoff

## Committed on `work/show-fixes-2026-08-18`, NOT RELEASED, NOT INSTALLED

`APP_VERSION` is `0.4.5.4`. `/Applications/SingWS.app` is now **`0.4.5.4`**, but
it predates the uncommitted post-show fixes above. The
`SingWS-0.4.5.4-x86_64-installer.dmg` in the repo root is **stale** — rebuild
before installing.

The server half (KaraFun catalog id stability + stale-id re-resolve) **is live
on wskar.com**, deployed 2026-08-17 23:55 and verified against the live
88,566-row catalog.

### What is in this branch

From the 2026-08-16 show logs, plus two the operator reported directly:

1. Loudness scan leaked ~1 MB/track (472 MB -> 8,635 MB over five hours); one
   mpv core per scan pass now, measured 1.047 -> 0.025 MB/track.
2. Four "crashes" from the analyze progress dialog: the delayed re-raise
   guarded `QTimer.singleShot()` rather than the callback body.
3. A full-library scan ran all show and produced 744 GUI stalls (worst 6.1s).
   It now holds between tracks while karaoke plays — **as a setting**
   (`loudness_scan_holds_for_playback`), because the operator needs to scan
   during songs or a 134k-track pass never finishes.
4. A crash left a 712-byte ZIP with no end-of-central-directory record;
   packaging builds under `.zip.partial` and renames only on success.
5. KaraFun songs could not be re-added from Singer History (synthetic
   `karafun_streaming:` paths are in neither store).
6. KaraFun played Memory from Cats instead of Sugarcult's: transient AXError
   -1719 failures consumed the query-specificity ladder until only the bare
   title was searched. Same query is retried now, and the artist is confirmed
   on the result row.
7. Background music came up ~30s before a KaraFun song ended: the completion
   fallback counted KaraFun's ~45s startup as song time.
8. The ticker vanished after a KaraFun song — every show-screen restore path
   raises the window and none re-raised the ticker's native surface.
9. The brand picker offered 121,650 raw disc ids (Karaoke Version across
   20,901 of them); now 38 canonical brands.
10. Searches could return nothing for songs that ARE in the library: a
    coalesced query drained only on a results signal from a worker that had
    been interrupted and would never emit again.
11. Undecodable files were re-analysed every pass (40 files + 11 SKK006 ZIPs);
    failures are remembered against size/mtime.
12. The CDG visual offset now reaches the follower backend. **Confirmed
    correct on screen by the operator, 2026-08-18.**
13. A host song-swap stranded the singer's waitlisted replacement. Removing
    their last song holds the rotation row for 180s, but the promotion only
    accepted slots emptied by the SERVER, so `host_remove_song` was refused and
    the operator had to add the song by hand. Widened via
    `_is_replaceable_empty_slot_reason`; repeat-preservation stays server-only,
    and tombstones still prevent resurrecting anything the host deleted.

14. Los Enanitos Verdes never auto-started (01:07). The search succeeded and
    the result was activated, but with fast start on the code does not probe
    KaraFun at all -- it hard-codes `"PLAYING"`, logs "play click skipped
    already playing", and skips both the play click and the verify loop. It was
    not playing; the operator pressed play 32s later. The completion monitor
    now performs the verification that log line always promised: one recovery
    play press at 12s, an operator warning at 40s.

Server-side, also on `work/karafun-catalog-ids-2026-08-18` (`d7f0ce5`) and
**deployed**: KaraFun catalog id stability plus stale-id re-resolve. A later
commit adds stage-cue expiry — a singer logging in days later on a new device
was handed every stage cue ever sent, because the client asks with `since_id=0`
and nothing ever expired. Chat is explicitly excluded from that purge.

### Verification

936 tests under `qtvenv`, plus the 86 that need `.venv-universal` — all green.
The four `qtvenv` failures are the environment, not the code; see the
"Running the tests" section of `AGENTS.md`, which now documents this so it
stops being re-diagnosed as a regression.

### What has NOT been done

- **Never launched.** Items 6, 7, 8 and 12 drive KaraFun/AppleScript, native
  surface ordering and CDG timing. None of that is reachable by tests. Item 12
  in particular needs a real CDG disc checked on screen.
- Not merged to `main`, not tagged, not released, not built into a current DMG.
- arm64 is still a release behind and needs an Apple Silicon Mac.
- No rollback bundle exists in `/Applications`; copy the current app aside
  before installing over it.

## Rollback path

`/Applications` holds only `SingWS.app` — there is no preserved fallback bundle
to switch to mid-show. The rollback is the retained
`SingWS-0.4.5.2-x86_64-installer.dmg` in the repo root, which must be installed
before it can be used. Copy the current app aside before installing over it.

## Superseded

Earlier sections of this file described the same work while it was still
uncommitted, plus a "current state" describing `0.4.5.3` as the tip. All of it
is now covered by the branch above and has been removed: `CLAUDE.md` imports
this file, so anything stale here is read into every session as pending work.
