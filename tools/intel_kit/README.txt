SingWS Intel test kit
=====================

FOR TESTING: quit SingWS and run   bash tools/testing_switches.sh on
  It turns on every Rust switch and also AUTO-PLAY NEXT (the next singer starts by itself when a song ends).
  Before a show where you do not want that, quit SingWS and run   bash tools/testing_switches.sh off

After installing an update (and after every show), on the Intel Mac:

  1. bash run_intel_checks.sh 1.0.6.0        (use the version you just installed)
     It checks the installed app, runs its bundled Rust programs on small known cases
     (it does NOT play anything, sign in to KaraFun or touch your queue), reads the
     saved settings and the newest log, and prints PASS / WARN / FAIL lines and a
     RESULT line. A copy is saved on the Desktop.
       - FAIL  = something is wrong: send me the saved report.
       - WARN  = look at it; often "open SingWS once on the new version, then run this again".
       - First run right after installing, BEFORE opening SingWS, the settings and log
         parts will WARN: that is normal.

  2. Open SingWS, run bash run_intel_checks.sh 1.0.6.0 again. Section 4 and 5 should be green.

  3. During the show, do the hand checks printed at the end of the report (section 6).

  4. After the show, quit SingWS and run:  bash tools/after_show.sh
     It makes one zip on the Desktop (show logs, stall stacks, the KaraFun display log).
     Send me the zip. Run run_intel_checks.sh once more: section 5 summarises the show.

If KaraFun fails mid-show: set  karafun_web_engine  to  python  in Settings (the old player).

Other tools in tools/ (optional, on the logs):
  karafun_rehearsal.sh   steps for rehearsing KaraFun
  karafun_web_preshow_check.sh   a quick pre-show check of the KaraFun player
  karafun_rust_report.py / shadow_report.py / stall_report.py   readable reports from a log

New in the 1.0.5.4 kit (2026-12-20): launch is about 0.13 s quicker (soundboard clips load just after the window opens).

New in the 1.0.5.3 kit (2026-12-20): fixes the freeze that 1.0.5.2 still had at launch.

New in the 1.0.5.2 kit (2026-12-19)
  The report now also checks, from the saved settings and the newest log:
    - every Rust shadow and driver flag is ON (now including queue_drive, plan_drive, store_drive, wire_drive and drive_ready_gate)
    - the library analysis engine is Rust, and the USB-drive keepalive is 8 s or less
    - Rust matched Python on every host queue edit (a "QUEUE-STATE-SHADOW MISMATCH cmd=" line is a WARN: send the log)
    - Rust agreed with every song-start decision
    - whether an external drive went to sleep, and whether any song had to wait for a slow drive

New in the 1.0.5.5 kit (2026-12-24): auto-play next advances after a song ends normally; a requested file that is missing plays the KaraFun version
when the artist and title match exactly; more of the song-end and audio work runs in Rust.

New in the 1.0.5.6 kit (2026-12-27): opening a GIF from the chat no longer freezes the window.

At the next show, also try:
  - the hand checks at the end of the report (screens plugged in before opening, a KaraFun title with an accent, time the first KaraFun song,
    full screen and back during a KaraFun song)
  - auto-play next ON for a few songs
  - a request for a song you do not have a file for (the KaraFun version should play)
  - before or after the show: rescan the library, then quit and run  bash tools/after_show.sh  and send the zip

Comparing the Rust library scan (once, NOT before or during a show: the scan is heavier and the window may stall):
  1. Quit SingWS, then:   bash tools/compare_scan.sh on
  2. Open SingWS and rescan the library. Leave it alone for 15 minutes after the scan finishes.
  3. Quit SingWS, then:   bash tools/compare_scan.sh off
  4.                      bash tools/after_show.sh     and send the zip.

New in the 1.0.5.7 kit (2026-12-28, a test build, not published): the log records how long each part of startup takes
([STARTUP-PHASE] lines), and the check no longer warns when a show ran past midnight. Just open SingWS once and send the zip.

New in the 1.0.5.8 kit (2026-12-28, a test build, not published):
  - The Rust library scan is now ON (its result is used; the app's own scan runs if it fails). After your first rescan, check the song
    count looks right. It can use a few GB of memory on a large library, so do not rescan during a show.
  - A quick library update after changes takes seconds instead of about a minute.
  - The comparison above is still worth doing once: it checks the Rust scan against the app's own on your real library.

New in the 1.0.5.9 kit (2026-12-29, the published release): the app accepts more queue commands from the new window still being
built (drag to reorder, top of rotation, skip a song, lock, clear, undo). Your normal window looks and works as before. Just check that
Clear Queue and undo still behave, then use it at a show as usual.

New in the 1.0.6.0 kit (2026-12-30, the published release): the new window (still being built) can edit singer history and control more of
playback and background music. Your normal window looks and works as before. New: testing_switches.sh (above).
