# Rust window: screen by screen, and the stages (2026-12-28)

From a read of the code and the Stage E design notes. Nothing was run for this list. Where a page is marked "seen" the notes say it was looked at on screen, not used in a show.

## The main point

The Slint window (`rust/slint-trial/singws-slint`, the chosen toolkit) is a **remote control for the Python app**. It reads files the app writes and sends commands the app carries out. Finishing its pages does not remove Python: the queue, requests, history, settings, song starting and audience windows are still Python. So the stages below alternate between the window and what sits behind it.

## Screen by screen

| Python screen | In the Slint window now | Missing | Stage |
|---|---|---|---|
| Show: now singing | Read-only "Now playing" card | Live card, progress and seek, level meter | 2 |
| Show: queue | Rotation list, read-only; message a singer | Reorder (drag), remove, skip, top of rotation, rename, key, speed, brand, replace track, duet, lock, undo, clear | 2 |
| Show: transport | Play/pause, restart, next, stop (never tried against the live app) | Tempo, key, seek, volume, audio output, add file | 1-2 |
| Show: library search | Search, add with key | Edit song details, preferred version, KaraFun filter and results, filter buttons | 2 |
| Show: soundboard | Nothing | All of it | 5 |
| Show: video preview | Nothing | All of it | 5 |
| Show: music card / BGM | Playlist search, play, next, volume | Add and remove tracks, playlists, shuffle, previous, stop, analysis options | 2 |
| Singer History | Read-only | Add, edit, delete, queue a song from history | 2 |
| Chat | Read, send, pictures (pictures not seen) | Private replies, moderation, GIF search, unread counts | 2 |
| Waitlist | Add, remove, restore, edit | A live rehearsal | 1 |
| Network | Server, venue and PIN on the Controls tab | Keys, location detection, sync checks, QR captions | 2 |
| Show Rotation (audience) | Preview window only | The real audience screen and its effects | 5 |
| Show Karaoke (TV) | Nothing | The TV window, ticker, next-up cards | 5 |
| EQ | Bands, on/off, presets (presets not seen) | A live rehearsal | 1 |
| Settings | View only; ticker message editor | Changing settings (about 60 checkboxes plus devices and paths), backgrounds, ticker styling | 2 |
| Library locations, duplicate manager | Nothing | All of it | 2 |
| Status, Diagnostics | Done, read-only | Nothing for now | - |

## Stages

Each stage ends with something you can test, and the Python window stays available until the last one.

| Stage | What | You test by | Size |
|---|---|---|---|
| 1. Prove the remote | Run the Slint window against the live app: log in, transport, add a song, waitlist, EQ, chat. Fix what breaks. Package it. | One rehearsal here | Small |
| 2. Finish the host screens | Everything marked 2 above, still sending commands to Python. In three parts: Show screen and queue; history, chat, music; settings, network, library tools. | A rehearsal per part, then use it beside the old window at a show | Large |
| 3. Rust owns the data | Queue, rotation, requests, waitlist, singer history and settings are kept and saved by Rust. Python asks Rust. | Replay tests, then clean shows. Most risk to a live night | Very large |
| 4. Rust runs the show | Starting, stopping and ending songs, auto-advance, music hand-off, the KaraFun player's app side. | Rehearsals, then clean shows on both Macs | Very large |
| 5. Audience screens | TV picture, preview, ticker, rotation screen, effects, soundboard. | By eye on a real TV (tests cannot judge these) | Large |
| 6. Remove Python | Scan, uploads, updates, logs, packaging; the old window goes. | Full show on the Intel Mac with no Python installed | Medium |

Windows comes after stage 6 and is not sized here.

## Progress

**Stage 1 passed (2026-12-28).** Tried against a local stand-in first, which found and fixed: tabs and buttons ignoring accessibility presses, the result banner moving the buttons, the volume bar drawn from the middle, and wrong "read-only" labels. The operator then ran it against the real app and reported that it all worked. A test copy is in Downloads (`SingWS New Window Test.app`); it is not part of the build or the installers. The table above describes the window before stage 2.

**Stage 2, queue (2026-12-28):** a Queue tab (move, rename, brands, message, skip, remove; per song move, remove, key, speed, replace). Every command reached the local stand-in, and the operator reported it all worked against the real app. The missing actions (drag to reorder, Mark Top of Rotation, skip/unskip a song, undo, clear, lock) were added on 2026-12-29 and each was tried on screen against the local stand-in. They need app changes, so they work with the real app only after a new SingWS build is installed. There is no duet button to add: duets come from the singer names on requests.

**Stage 2, playback controls (2026-12-30):** seek bar, key and tempo steps and singer volume on the Controls tab, tried on screen against the local stand-in (which only pretends a song is loaded). No app change needed; also tried against the real app (1.0.5.9), where the window showed changes a few seconds late. Still missing from the show screen: level meter, audio output, add file, library song editing, preferred version and KaraFun results.

**Stage 2, music (2026-12-30):** Previous and Stop on the Music tab. Commands tried against the local stand-in; the buttons have not been pressed on screen. They need app changes, so they work with the real app only after a new SingWS build. Still missing: add and remove tracks, playlists, shuffle.

## Order

Stage 1 first: no command from the Slint window has ever been sent to the live app, so everything built on it is unproven until then. A small audience-screen trial (transparent ticker over the picture on a TV) should run early, alongside stage 2, because if Slint cannot do it, stage 5 changes.

## Pace

No dates. Stage 1 is the first real measurement; size the rest from how long it takes including your test. Stages 3-5 are limited by how often there is a show to prove them on, especially on the Intel Mac.

2026-12-30: Singer history in the new window can add a song and edit one (click it). Uses the app's existing `history.add_song` / `history.edit_song`; tried on the practice stand-in. Delete (second click confirms) and "Add to tonight" followed (new `history.delete_song` / `history.queue_song`, so they need a new app build). The message bar once stayed blank after a save; not reproduced after a rebuild.

Ticker trial (`rust/ticker-trial`): a borderless see-through Slint ticker showed the screen behind it and the operator found scrolling smooth on Apple Silicon. Not yet tried on a TV or the Intel Mac.
