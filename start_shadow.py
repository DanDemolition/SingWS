"""Stage A5 shadow hook (playback orchestrator, step 1): compares the route `play_next_file` actually takes for a picked song with the Rust ``singws-start`` rules and LOGS
disagreements.

SHADOW ONLY. The Rust answer never drives anything; every method swallows its own errors, so a missing dylib, an odd ``song_info`` or a crash in here cannot affect a
show. Setting ``start_shadow`` (default on through the evidence migration; Python still wins every disagreement).

The app calls :meth:`check` at each point of its start chain where it commits to a route, passing the route it is about to take (``observed``) and every fact it has
already computed at that point (nothing extra is read from disk). Rust walks the same chain with the same facts and must end on the same route.

Log lines (grep ``START-SHADOW``):
  * ``decision``  first time each route is seen, e.g. route mp4 agree=1
  * ``MISMATCH``  Rust chose a different route than the app (the app's route was used)
  * ``summary``   running totals every SUMMARY_EVERY checks
"""

from __future__ import annotations

import ctypes
import json
import time

_OUT_CAP = 512
_TEXT_CAP = 4096
SUMMARY_EVERY = 25
PLAN_MAX_SINGERS = 400          # a queue longer than this is not sent: the call must stay far below a frame
PLAN_SLOW_SECONDS = 0.025       # one plan call slower than this switches the plan shadow off for the rest of the session
UNPLANNED_ROUTES = ("external_karafun", "reject_missing_file", "zip_prepare")   # taken before the plan is armed, so not part of the live plan comparison
START_ROUTES = ("mp4", "mp3", "cdg_mp3_dual", "mp3g_zip")   # the routes that start a song (the others reject or prepare, so the plan has no transport or display part)

ROUTES = ("external_karafun", "reject_missing_file", "zip_prepare", "cdg_mp3_dual", "mp4", "mp3", "mp3g_zip", "reject_unsupported_tuple", "reject_invalid_zip",
          "reject_missing_cdg_audio_pair", "reject_unsupported_format")


def select_start_decision(python_value, rust_value, enabled, agree=None):
    """Choose a start decision while keeping Python as the retained oracle (the same contract as ``transport_shadow.select_drive_decision``).
    Returns (selected, disagreed, owner). Rust's answer is selected only when it equals Python's (`agree`, or plain equality when not given); Python wins every disagreement,
    and wins when Rust gave no answer or the drive is off."""
    if not enabled or rust_value is None:
        return python_value, False, "python"
    same = (python_value == rust_value) if agree is None else bool(agree)
    if not same:
        return python_value, True, "python-fallback"
    return rust_value, False, "rust"


def info_request(song_info):
    """`song_info` as the Rust input describes it: text, a sequence (only the first three items matter), or anything else."""
    if isinstance(song_info, str):
        return {"str": song_info[-_TEXT_CAP:]}
    if isinstance(song_info, (tuple, list)):
        items = []
        for x in list(song_info)[:3]:
            if isinstance(x, str):
                items.append({"s": x[-_TEXT_CAP:]})
            else:
                try:
                    shown = str(x)
                except Exception:
                    shown = ""
                items.append({"o": shown[-_TEXT_CAP:]})
        return {"seq": items}
    return {"other": True}


class StartShadow:
    def __init__(self, log, lib=None):
        self._log = log
        self._lib = lib if lib is not None else _load_lib()
        self.available = self._lib is not None
        self.checks = 0
        self.mismatches = 0
        self._seen = set()
        self._plan = None            # the armed whole-start plan context of the song being started (see plan_arm)
        self.plan_off = False        # set after one plan call was too slow
        self.drive = False           # setting start_drive, refreshed by the app on every lookup (see _start_shadow_for); default off
        self.drive_disagreements = 0
        self.own = False             # setting start_rust_owns_rules: on a difference Rust's pick and artist/title are used (the app applies last_pick / last_display)
        self.last_pick = None
        self.last_display = None
        self._perf_pending = False   # the shadow's own model of "a song is stored, waiting for its sung / not-sung decision"

    def _say(self, text):
        try:
            self._log(f"[START-SHADOW] {text}")
        except Exception:
            pass

    def _drive(self, name, agree, python_value, rust_value):
        """Stage A5 start drive (setting `start_drive`, default off): one `[START-DRIVE]` line per compared decision, naming the retained Python answer, Rust's, the one selected and who owns it.
        Rust's answer is selected only when it agrees with Python's, so the selected value is always the Python value and behaviour cannot change. No extra Rust call is made.
        Returns the selected value, or None when the drive is off. Never raises."""
        try:
            if not self.drive:
                return None
            selected, disagreed, owner = select_start_decision(python_value, rust_value, True, agree)
            if disagreed:
                self.drive_disagreements += 1
                if self.own and name in ("pick", "display"):
                    selected, owner = rust_value, "rust"

            def show(v):
                return json.dumps(v, default=str, sort_keys=True)[:400]
            self._log(f"[START-DRIVE] decision={name} python={show(python_value)} rust={show(rust_value)} selected={show(selected)} owner={owner} disagreement={int(disagreed)}")
            return selected
        except Exception:
            return None

    def _call(self, request):
        if not self.available:
            return None
        try:
            payload = json.dumps(request, allow_nan=False)
        except (TypeError, ValueError):
            return None
        buf = ctypes.create_string_buffer(_OUT_CAP)
        n = self._lib.singws_start_json(payload.encode(), buf, _OUT_CAP)
        if n < 0:
            self._say(f"start call failed code={n}")
            return None
        return json.loads(buf.raw[:n].decode()).get("route")

    def check_engine(self, observed, want_rust, supports, engine, voice_error=False):
        """Compare who plays the sound of the song about to start (`observed` = {"voice": bool, "reason": str, "set_shadow_audio": None|bool}) with Rust.
        Never raises; returns agree, or None when skipped."""
        try:
            if not self.available:
                return None
            req = engine_facts(want_rust, supports, engine, voice_error)
            buf = ctypes.create_string_buffer(_OUT_CAP)
            n = self._lib.singws_start_json(json.dumps(req).encode(), buf, _OUT_CAP)
            if n < 0:
                self._say(f"engine call failed code={n}")
                return None
            got = json.loads(buf.raw[:n].decode())
            want = {"voice": bool(observed.get("voice")), "reason": str(observed.get("reason") or ""), "set_shadow_audio": observed.get("set_shadow_audio")}
            self.checks += 1
            agree = got == want
            self._drive("engine", agree, want, got)
            kind = f"engine voice={int(want['voice'])} reason={want['reason'] or '-'}"
            if not agree:
                self.mismatches += 1
                self._say(f"MISMATCH engine app={want} rust={got} facts={ {k: v for k, v in req.items() if k != 'op'} }")
            elif kind not in self._seen:
                self._seen.add(kind)
                self._say(f"decision route={kind.replace(' ', '_')} agree=1")
            if self.checks % SUMMARY_EVERY == 0:
                self._say(f"summary checks={self.checks} mismatches={self.mismatches}")
            return agree
        except Exception as exc:
            self._say(f"check_engine error: {exc!r}")
            return None

    def check_display(self, artist, title, entry_artist, entry_title, fallback):
        """Compare the artist and title the app published for the song that just started with Rust. `entry_artist` / `entry_title` are the entry's raw values as text,
        `fallback` is the library display name the app looked up (None when it did not need one). Never raises; returns agree, or None when skipped."""
        try:
            if not self.available:
                return None
            req = {"op": "display", "artist": str(entry_artist), "title": str(entry_title)}
            if fallback is not None:
                req["fallback"] = str(fallback)
            buf = ctypes.create_string_buffer(_OUT_CAP * 8)
            n = self._lib.singws_start_json(json.dumps(req, allow_nan=False).encode(), buf, _OUT_CAP * 8)
            if n < 0:
                self._say(f"display call failed code={n}")
                return None
            got = json.loads(buf.raw[:n].decode())
            self.last_display = got
            want = {"artist": str(artist), "title": str(title)}
            self.checks += 1
            agree = got == want
            self._drive("display", agree, want, got)
            if not agree:
                self.mismatches += 1
                self._say(f"MISMATCH display app={want!r} rust={got!r} entry=({str(entry_artist)[:60]!r}, {str(entry_title)[:60]!r}) fallback={str(fallback)[:80]!r}")
            elif "display" not in self._seen:
                self._seen.add("display")
                self._say("decision route=display agree=1")
            if self.checks % SUMMARY_EVERY == 0:
                self._say(f"summary checks={self.checks} mismatches={self.mismatches}")
            return agree
        except Exception as exc:
            self._say(f"check_display error: {exc!r}")
            return None

    def _ask(self, request, cap=_OUT_CAP * 2):
        """One JSON round trip to the start entry point; None (after a log line) when the call fails."""
        buf = ctypes.create_string_buffer(cap)
        n = self._lib.singws_start_json(json.dumps(request, allow_nan=False).encode(), buf, cap)
        if n < 0:
            self._say(f"{request.get('op')} call failed code={n}")
            return None
        return json.loads(buf.raw[:n].decode())

    def _verdict(self, kind, agree, app, rust, facts):
        self._drive(kind, agree, app, rust)
        self.checks += 1
        if not agree:
            self.mismatches += 1
            self._say(f"MISMATCH {kind} app={json.dumps(app, default=str)[:300]} rust={json.dumps(rust, default=str)[:300]} facts={json.dumps(facts, default=str)[:300]}")
        elif kind not in self._seen:
            self._seen.add(kind)
            self._say(f"decision route={kind} agree=1")
        if self.checks % SUMMARY_EVERY == 0:
            self._say(f"summary checks={self.checks} mismatches={self.mismatches}")
        return agree

    def check_transport(self, req, observed):
        """Compare the arguments `_start_karaoke_transport` received (`observed`: audio_path, video_path, mode, semitones, start_seconds, loop_seconds, duration_seconds) with what
        Rust says the wrapper (`req` from :func:`transport_facts`) forwards. Never raises; returns agree, or None when skipped."""
        try:
            if not self.available or req is None:
                return None
            got = self._ask(req)
            if got is None:
                return None
            want = {k: observed.get(k) for k in TRANSPORT_KEYS}
            return self._verdict(f"transport_{req['kind']}", got == want, want, got, {k: v for k, v in req.items() if k != "op"})
        except Exception as exc:
            self._say(f"check_transport error: {exc!r}")
            return None

    def check_zip_args(self, req, observed):
        """Compare the start / loop / duration `play_mp3g_zip` ended up forwarding (`observed` = (start, loop, duration)) with Rust's merge of the call and the values stashed for
        that ZIP (`req` from :func:`zip_facts`). Never raises; returns agree, or None when skipped."""
        try:
            if not self.available or req is None:
                return None
            got = self._ask(req)
            if got is None:
                return None
            want = dict(zip(("start_seconds", "loop_seconds", "duration_seconds"), observed))
            return self._verdict("zip_args", got == want, want, got, {k: v for k, v in req.items() if k != "op"})
        except Exception as exc:
            self._say(f"check_zip_args error: {exc!r}")
            return None

    def check_confirmed(self, req, observed):
        """Compare what the app published once a started song was confirmed (`observed`: any of the keys Rust answers: singer_name, singer_display, eta_hold, song_path, artist, title,
        singer_id, request_id, command_source, ctx_*, countdown_*, perf_*) with Rust's answer for `req` (from :func:`confirmed_facts`). Only the keys the app could read are compared.
        Never raises; returns agree, or None when skipped."""
        try:
            if not self.available or req is None or not observed:
                return None
            got = self._ask(req, _OUT_CAP * 8)
            if got is None:
                return None
            want = dict(observed)
            return self._verdict("confirmed", all(k in got and got[k] == v for k, v in want.items()), want, {k: got.get(k) for k in want}, {k: v for k, v in req.items() if k != "op"})
        except Exception as exc:
            self._say(f"check_confirmed error: {exc!r}")
            return None

    def check_performance(self, event, action, has_request_id=False, complete_remote=False, record_history=False, tombstone=False, reason="", tombstone_reason=""):
        """Compare what the app did with the pending performance record at `event` (confirmed | media_end | stop) with Rust, which also tracks whether a record is stored across
        the whole show. `action` is what the app did (set / overwritten / commit / discard / none); the flags say which of its effects it reached. Never raises; returns agree."""
        try:
            if not self.available:
                return None
            got = self._ask({"op": "performance", "pending": self._perf_pending, "event": event, "has_request_id": bool(has_request_id)})
            if got is None:
                return None
            want = {"action": action, "pending": event == "confirmed", "complete_remote": bool(complete_remote), "record_history": bool(record_history), "tombstone": bool(tombstone),
                    "reason": reason, "tombstone_reason": tombstone_reason}
            facts = {"event": event, "model_pending": self._perf_pending, "has_request_id": bool(has_request_id)}
            self._perf_pending = event == "confirmed"   # what the app did decides the model, so one disagreement is not repeated for the rest of the show
            return self._verdict(f"performance_{event}_{action}", got == want, want, got, facts)
        except Exception as exc:
            self._say(f"check_performance error: {exc!r}")
            return None

    # ---- Stage A5 step 9: the whole start plan, compared with what the app did -------------------------------------------------------------------------------
    def plan_arm(self, facts, queue_snapshot, queue_after, singer, song_index, rotation_mode, setting_locked, lock_cleared, song_info, primary_path, key, start_seconds, loop_seconds,
                 duration_seconds, entry, zip_paths):
        """Remember what the app has decided so far for the song it is about to start: the queue as it was before the pick (`queue_snapshot`, with `facts` = :func:`pick_facts`
        of it taken BEFORE the pick loop popped the song), the queue after the pick loop
        (`queue_after`, without the picked singer), the picked `singer` and the index of their song, the mode flags, and the song's own facts. Cheap: nothing is sent to Rust here.
        Never raises."""
        try:
            self._plan = None
            if self.plan_off or not self.available:
                return
            if len(queue_snapshot) > PLAN_MAX_SINGERS:
                self.note("plan_skipped_long_queue", f"queue_len={len(queue_snapshot)}")
                return
            if facts is None or len(facts) != len(queue_snapshot):
                return
            index = {id(s): i for i, s in enumerate(queue_snapshot)}
            if id(singer) not in index or any(id(x) not in index for x in queue_after):
                return
            primary = primary_path if isinstance(primary_path, str) else ""
            cdg = mp3 = ""
            if isinstance(song_info, (tuple, list)) and len(song_info) == 2 and all(isinstance(x, str) for x in song_info):
                cdg, mp3 = song_info
            elif isinstance(song_info, str) and song_info.endswith(".cdg"):
                cdg, mp3 = song_info, song_info[:-4] + ".mp3"
            elif isinstance(song_info, str) and song_info.endswith(".zip") and zip_paths:
                cdg, mp3 = zip_paths
            if not (isinstance(cdg, str) and isinstance(mp3, str)):
                cdg = mp3 = ""
            self._plan = {"facts": facts, "singer": index[id(singer)], "song": song_index, "queue": [index[id(x)] for x in queue_after], "lock_cleared": bool(lock_cleared),
                          "rotation_mode": bool(rotation_mode), "setting_locked": bool(setting_locked), "song_info": song_info, "primary": primary, "cdg": cdg, "mp3": mp3,
                          "key": key, "start": start_seconds, "loop": loop_seconds, "duration": duration_seconds,
                          "artist": str(entry.get("artist") or "").strip() if isinstance(entry, dict) else "",
                          "title": str(entry.get("title") or "").strip() if isinstance(entry, dict) else "", "route": None, "route_facts": None, "transport": None}
        except Exception as exc:
            self._plan = None
            self._say(f"plan_arm error: {exc!r}")

    def plan_route(self, route, song_info, facts):
        """The route the app took (called from the same place as :meth:`check`). A route that rejects the start finishes the plan comparison here: no transport or display follows.
        Never raises."""
        try:
            plan = self._plan
            if plan is None:
                return
            if route in UNPLANNED_ROUTES:   # decided before the plan was armed: whatever is armed is left over from an earlier start that was refused by the transport
                self._plan = None
                return
            plan["route"], plan["route_facts"] = route, dict(facts or {})
            if route not in START_ROUTES:
                self._plan = None
                self.plan_finish(plan, None, None, None)
        except Exception as exc:
            self._plan = None
            self._say(f"plan_route error: {exc!r}")

    def plan_transport(self, observed):
        """The arguments `_start_karaoke_transport` received for the armed start. Never raises."""
        try:
            if self._plan is not None:
                self._plan["transport"] = {k: observed.get(k) for k in TRANSPORT_KEYS}
        except Exception:
            pass

    def plan_started(self, artist, title, fallback):
        """The song started: compare the whole plan with the route, the transport arguments and the published artist and title. Never raises."""
        try:
            plan, self._plan = self._plan, None
            if plan is not None and plan["route"] in START_ROUTES:
                self.plan_finish(plan, artist, title, fallback)
        except Exception as exc:
            self._plan = None
            self._say(f"plan_started error: {exc!r}")

    def plan_finish(self, plan, artist, title, fallback):
        """One Rust call for the armed plan, one verdict. Never raises, drops the call when the library errors, and switches itself off after one slow call."""
        try:
            if self.plan_off or not self.available:
                return None
            route, rf = plan["route"], plan["route_facts"] or {}
            info = plan["song_info"]
            req_route = {"external": False, "info": info_request(info), "has_primary": bool(rf.get("has_primary", bool(plan["primary"])))}
            for k in ("primary_exists", "zip_cached", "mp3g", "pair"):
                if rf.get(k) is not None:
                    req_route[k] = bool(rf[k])
            try:
                semitones, start, loop, duration = _num(plan["key"] or 0, False), _num(plan["start"]), _num(plan["loop"]), _num(plan["duration"])
            except ValueError:
                return None   # a key or time the rule does not model (not a plain number): nothing to compare
            entry = {"route": req_route, "artist": plan["artist"], "title": plan["title"], "song": plan["primary"], "cdg": plan["cdg"], "mp3": plan["mp3"],
                     "semitones": semitones, "start": start, "loop": loop, "duration": duration}
            if fallback is not None:
                entry["fallback"] = str(fallback)
            singers = [dict(f) for f in plan["facts"]]
            singers[plan["singer"]]["entry"] = entry
            req = {"op": "plan", "singers": singers, "rotation_mode": plan["rotation_mode"], "setting_locked": plan["setting_locked"]}
            started = time.perf_counter()
            got = self._ask(req, cap=_OUT_CAP * 4 + 12 * len(singers))
            if time.perf_counter() - started > PLAN_SLOW_SECONDS:
                self.plan_off = True
                self._say("NOTE plan_shadow_off a plan call was slow, not checking any more this session")
            if got is None:
                return None
            want = {"singer": plan["singer"], "song": plan["song"], "queue": plan["queue"], "lock_cleared": plan["lock_cleared"], "route": route}
            have = {k: got.get(k) for k in want}
            if route in START_ROUTES:
                want["transport"] = plan["transport"]
                want["display"] = {"artist": str(artist), "title": str(title)}
                have["transport"], have["display"] = got.get("transport"), got.get("display")
            else:
                have["transport"] = have["display"] = None
                want["transport"] = want["display"] = None
            agree = have == want
            self._drive("plan", agree, want, have)
            self.checks += 1
            if not agree:
                self.mismatches += 1
                self._say(f"MISMATCH plan app={json.dumps(want, default=str)[:400]} rust={json.dumps(have, default=str)[:400]} route={route}")
            else:
                self._say("decision route=plan agree=1")
            if self.checks % SUMMARY_EVERY == 0:
                self._say(f"summary checks={self.checks} mismatches={self.mismatches}")
            return agree
        except Exception as exc:
            self._say(f"plan error: {exc!r}")
            return None

    def reweave_order(self, queue):
        """Rust's new order (indices into `queue`) for the rotation lock's reweave, or None when it cannot answer."""
        try:
            facts = reweave_facts(queue)
            if not self.available or facts is None:
                return None
            size = _OUT_CAP + 12 * len(facts)
            buf = ctypes.create_string_buffer(size)
            n = self._lib.singws_start_json(json.dumps({"op": "reweave", "queue": facts}).encode(), buf, size)
            if n < 0:
                return None
            return json.loads(buf.raw[:n].decode())["order"]
        except Exception:
            return None

    def note(self, kind, text=""):
        """A one-time `NOTE` line for something the shadow cannot compare but a report reader should know happened. Never raises."""
        try:
            key = f"note:{kind}"
            if key not in self._seen:
                self._seen.add(key)
                self._say(f"NOTE {kind} {text}".rstrip())
        except Exception:
            pass

    def check_rotation(self, facts, queue_after):
        """Compare the singers' marker / round / has-sung flags after the app committed a started song with Rust. Never raises; None when skipped."""
        try:
            if not self.available or facts is None:
                return None
            objects = facts["_objects"]
            payload = json.dumps({k: v for k, v in facts.items() if k != "_objects"}, allow_nan=False)
            size = _OUT_CAP + 160 * (len(facts["queue"]) + 1)
            buf = ctypes.create_string_buffer(size)
            n = self._lib.singws_start_json(payload.encode(), buf, size)
            if n < 0:
                self._say(f"rotation call failed code={n}")
                return None
            answer = json.loads(buf.raw[:n].decode())
            got = [dict(row, order=i) for row, i in zip(answer["queue"], answer["order"])]
            index = {id(o): i for i, o in enumerate(objects)}
            want = [dict(row, order=index.get(id(s), -1)) for row, s in zip(rotation_after(queue_after), queue_after)]
            self.checks += 1
            agree = got == want
            self._drive("rotation", agree, want, got)
            if not agree:
                self.mismatches += 1
                self._say(f"MISMATCH rotation app={json.dumps(want)[:240]} rust={json.dumps(got)[:240]} before={json.dumps({k: v for k, v in facts.items() if k != '_objects'})[:240]}")
            elif "rotation" not in self._seen:
                self._seen.add("rotation")
                self._say("decision route=rotation agree=1")
            if self.checks % SUMMARY_EVERY == 0:
                self._say(f"summary checks={self.checks} mismatches={self.mismatches}")
            return agree
        except Exception as exc:
            self._say(f"check_rotation error: {exc!r}")
            return None

    def check_pick(self, facts, singer, song, queue=None, lock_cleared=False, rotation_mode=False, setting_locked=False):
        """Compare who the app picked to sing next (`singer` = index in the queue as it was before the pick, `song` = index in that singer's songs; both None when
        nobody could sing) with Rust. `facts` is :func:`pick_facts` of the queue taken before the loop ran. Never raises; returns agree, or None when skipped."""
        try:
            if not self.available or facts is None:
                return None
            payload = json.dumps({"op": "pick", "singers": facts, "rotation_mode": bool(rotation_mode), "setting_locked": bool(setting_locked)}, allow_nan=False)
            size = _OUT_CAP + 12 * len(facts)
            buf = ctypes.create_string_buffer(size)
            n = self._lib.singws_start_json(payload.encode(), buf, size)
            if n < 0:
                self._say(f"pick call failed code={n}")
                return None
            got = json.loads(buf.raw[:n].decode())
            self.last_pick = got
            want = {"singer": singer, "song": song, "queue": list(queue) if queue is not None else got["queue"], "lock_cleared": bool(lock_cleared)}
            self.checks += 1
            agree = got == want
            self._drive("pick_none" if singer is None else "pick", agree, want, got)
            kind = "pick_none" if singer is None else "pick"
            if not agree:
                self.mismatches += 1
                self._say(f"MISMATCH pick app={want} rust={got} locked={int(bool(setting_locked))} mode={int(bool(rotation_mode))} queue={json.dumps(facts)[:200]}")
            elif kind not in self._seen:
                self._seen.add(kind)
                self._say(f"decision route={kind} agree=1")
            if self.checks % SUMMARY_EVERY == 0:
                self._say(f"summary checks={self.checks} mismatches={self.mismatches}")
            return agree
        except Exception as exc:
            self._say(f"check_pick error: {exc!r}")
            return None

    def check(self, observed, song_info, *, external=False, has_primary=False, primary_exists=None, zip_cached=None, mp3g=None, pair=None):
        """Compare the route the app is taking (`observed`) with Rust's. Never raises; returns agree, or None when skipped."""
        try:
            if not self.available:
                return None
            req = {"external": bool(external), "info": info_request(song_info), "has_primary": bool(has_primary)}
            for key, value in (("primary_exists", primary_exists), ("zip_cached", zip_cached), ("mp3g", mp3g), ("pair", pair)):
                if value is not None:
                    req[key] = bool(value)
            got = self._call(req)
            if got is None:
                return None
            self.checks += 1
            agree = got == observed
            self._drive("route", agree, observed, got)
            if not agree:
                self.mismatches += 1
                shown = repr(song_info)
                self._say(f"MISMATCH app={observed} rust={got} info={shown[:160]} facts={ {k: v for k, v in req.items() if k != 'info'} }")
            elif observed not in self._seen:
                self._seen.add(observed)
                self._say(f"decision route={observed} agree=1")
            if self.checks % SUMMARY_EVERY == 0:
                self._say(f"summary checks={self.checks} mismatches={self.mismatches}")
            return agree
        except Exception as exc:
            self._say(f"check error: {exc!r}")
            return None


def engine_facts(want_rust, supports, engine, voice_error=False):
    """The request for `_karaoke_rust_voice_for_song`'s decision. `engine` is "none", "headless" or "running"."""
    return {"op": "engine", "want_rust": bool(want_rust), "supports_shadow_audio": bool(supports), "engine": str(engine), "voice_error": bool(voice_error)}


def pick_override(got, snapshot):
    """Rust's pick applied to the queue as it was before the pick: (singer, song index, queue without that singer). None when the answer names nobody or does not
    fit the queue exactly (every other singer once), so the app's own pick stands."""
    try:
        singer, song, order = got["singer"], got["song"], list(got["queue"])
        if not isinstance(singer, int) or not isinstance(song, int) or singer < 0 or song < 0:
            return None
        if sorted(order + [singer]) != list(range(len(snapshot))) or song >= len(snapshot[singer].get("songs", [])):
            return None
        return snapshot[singer], song, [snapshot[i] for i in order]
    except Exception:
        return None


def pick_facts(queue):
    """The queue as the pick loop sees it: [{"skipped", "songs": "dds..", "marker", "lock_new", "lock_order"}] with d = dict entry not skipped, s = dict entry skipped,
    t = older tuple entry. None when the queue holds something the pick loop itself would raise on (a singer that is not a dict, `songs` that is not a list) or a lock
    order the app could not turn into a whole number."""
    out = []
    for singer in queue:
        if not isinstance(singer, dict):
            return None
        kinds = _kinds(singer.get("songs", []))
        if kinds is None:
            return None
        try:
            order = int(singer.get("rotation_lock_order", 0) or 0)
        except Exception:
            return None
        out.append({"skipped": bool(singer.get("skipped", False)), "songs": kinds, "marker": bool(singer.get("rotation_marker", False)),
                    "lock_new": bool(singer.get("rotation_lock_new", False)), "lock_order": order})
    return out


StartShadow.pick_facts = staticmethod(pick_facts)  # the app calls it on the instance it already holds

def _kinds(songs):
    if songs is None:
        songs = []
    if not isinstance(songs, (list, tuple)):
        return None
    return "".join(("s" if x.get("skipped", False) else "d") if isinstance(x, dict) else "t" for x in songs)


def _rot_singer(singer):
    if not isinstance(singer, dict):
        return None
    kinds = _kinds(singer.get("songs", []))
    if kinds is None:
        return None
    try:
        order = int(singer.get("rotation_lock_order", 0) or 0)
    except Exception:
        return None
    return {"skipped": bool(singer.get("skipped", False)), "songs": kinds, "round_sung": (bool(singer["round_sung"]) if "round_sung" in singer else None),
            "marker": bool(singer.get("rotation_marker", False)), "has_sung": bool(singer.get("has_sung", False)),
            "lock_new": bool(singer.get("rotation_lock_new", False)), "lock_order": order}


def rotation_facts(queue, singer, rotation_mode, marker_was_top, setting_locked=False):
    """The rotation state right before a started song is committed: the queue WITHOUT the singer, the singer, the mode flags and the saved lock. None for anything odd."""
    rows = []
    for other in queue:
        r = _rot_singer(other)
        if r is None:
            return None
        rows.append(r)
    me = _rot_singer(singer)
    if me is None:
        return None
    facts = {"op": "after_start", "queue": rows, "singer": me, "rotation_mode": bool(rotation_mode), "marker_was_top": bool(marker_was_top), "setting_locked": bool(setting_locked)}
    facts["_objects"] = list(queue) + [singer]   # identities, to read the new order back; never sent to Rust
    return facts


def rotation_after(queue):
    """The three flags the commit changes, per singer, in queue order."""
    out = []
    for s in queue:
        out.append({"marker": bool(s.get("rotation_marker", False)), "round_sung": (bool(s["round_sung"]) if "round_sung" in s else None), "has_sung": bool(s.get("has_sung", False))})
    return out


StartShadow.rotation_facts = staticmethod(rotation_facts)


TRANSPORT_KEYS = ("audio_path", "video_path", "mode", "semitones", "start_seconds", "loop_seconds", "duration_seconds")


def _num(x, allow_none=True):
    """A plain finite number (not a bool), or None for None; raises ValueError for anything the rule does not model."""
    if x is None and allow_none:
        return None
    if isinstance(x, bool) or not isinstance(x, (int, float)) or x != x or x in (float("inf"), float("-inf")):
        raise ValueError("not a plain number")
    return x


def transport_facts(kind, song=None, cdg=None, mp3=None, semitones=0, start_seconds=0.0, loop_seconds=None, duration_seconds=None):
    """The request for the arguments a `_play_*` wrapper forwards to `_start_karaoke_transport` (kind = mp4, cdg or mp3), or None for anything the rule does not model (a path that is
    not text, a key or time that is not a plain number)."""
    try:
        for p in (song, cdg, mp3):
            if p is not None and not isinstance(p, str):
                return None
        req = {"op": "transport", "kind": kind, "song": song or "", "cdg": cdg or "", "mp3": mp3 or "", "semitones": _num(semitones or 0, False)}
        for key, value in (("start", start_seconds), ("loop", loop_seconds), ("duration", duration_seconds)):
            req[key] = _num(value)
        return req
    except ValueError:
        return None


def zip_facts(start_seconds, loop_seconds, duration_seconds, pend_start, pend_loop, pend_duration):
    """The request for `play_mp3g_zip`'s merge of its arguments with the values stashed for the ZIP, or None for anything that is not a plain number."""
    try:
        return {"op": "zip_args", "start": _num(start_seconds), "loop": _num(loop_seconds), "duration": _num(duration_seconds),
                "pend_start": _num(pend_start), "pend_loop": _num(pend_loop), "pend_duration": _num(pend_duration)}
    except ValueError:
        return None


StartShadow.transport_facts = staticmethod(transport_facts)
StartShadow.zip_facts = staticmethod(zip_facts)


def confirmed_facts(name, duet, duration, song_info, entry_artist, entry_title, fallback, command_source, singer_id, request_id, remote_request_id, key, tempo_percent):
    """The request for the payload `play_next_file` publishes once a started song is confirmed, or None for anything the rule does not model (a name, duet display or command source
    that is neither text nor None, a duration that is not a whole number, a song path that is not text / too long for the shadow, ids that are not text, values that are not JSON)."""
    try:
        for x in (name, duet, command_source):
            if x is not None and not isinstance(x, str):
                return None
        if isinstance(duration, bool) or not isinstance(duration, int) or not isinstance(singer_id, str) or not isinstance(request_id, str):
            return None
        info = info_request(song_info)
        if "other" in info or ("seq" in info and not info["seq"]):
            return None
        first = info["str"] if "str" in info else (info["seq"][0].get("s") if "s" in info["seq"][0] else info["seq"][0]["o"])
        if len(first) >= _TEXT_CAP:
            return None
        req = {"op": "confirmed", "name": name, "duet": duet, "duration": duration, "info": info, "artist": str(entry_artist), "title": str(entry_title),
               "command_source": command_source, "singer_id": singer_id, "request_id": request_id, "remote_request_id": remote_request_id, "key": key, "tempo_percent": tempo_percent}
        if fallback is not None:
            req["fallback"] = str(fallback)
        json.dumps(req, allow_nan=False)
        return req
    except Exception:
        return None


StartShadow.confirmed_facts = staticmethod(confirmed_facts)


def reweave_facts(queue):
    """The queue as the rotation lock's reweave sees it: [{"active","marker","lock_new","lock_order"}], or None for anything odd (a lock order that is not a number)."""
    out = []
    for singer in queue:
        if not isinstance(singer, dict):
            return None
        songs = singer.get("songs", [])
        kinds = _kinds(songs)
        if kinds is None:
            return None
        try:
            order = int(singer.get("rotation_lock_order", 0) or 0)
        except Exception:
            return None
        out.append({"active": (not singer.get("skipped", False)) and bool(songs) and any(c != "s" for c in kinds), "marker": bool(singer.get("rotation_marker", False)),
                    "lock_new": bool(singer.get("rotation_lock_new", False)), "lock_order": order})
    return out


def _load_lib():
    try:
        from rust_master_dsp import _candidate_paths
        for path in _candidate_paths():
            if not path.exists():
                continue
            lib = ctypes.CDLL(str(path))
            fn = lib.singws_start_json  # AttributeError if this dylib predates the start shadow
            fn.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
            fn.restype = ctypes.c_int64
            return lib
    except Exception:
        pass
    return None
