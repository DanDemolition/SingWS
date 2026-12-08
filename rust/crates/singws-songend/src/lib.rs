//! Offline port of the host-side decisions that start the background music at the end of a karaoke song (0.2.18.1.py).
//!
//! Pure: no I/O, no clock (the caller passes the event time), no engine. `Machine::event` takes one event of the replay produced by
//! tools/songend_scenarios.py (the REAL Python methods run there) plus a snapshot of everything those methods could read, and returns
//! the commands the Python code issued (bg/host calls, single-shot timers, QTimer start/stop, log lines) in order. Proof only.
//! Design, rules and surprises: docs/design/stage-e-songend-handoff.md.
use serde_json::{json, Value};
use std::collections::HashMap;

const NS: f64 = 1e9;
const MAX_CREDITED_SILENCE_S: f64 = 8.0;
// KaraokeApp.__init__ values (0.2.18.1.py ~23116)
const DB_THRESHOLD: f64 = -38.0;
const MIN_S: f64 = 2.5;
const NEAR_END_WINDOW_S: f64 = 20.0;
const MIN_ELAPSED_S: f64 = 20.0;
const CONFIDENT_REMAIN_S: f64 = 6.0;
const CONFIDENT_MIN_S: f64 = 0.7;
const CDG_SECTOR_THRESHOLD: f64 = 120.0;
const END_OVERLAP_MS: i64 = 3200;

/// `float(text)` for ASCII text: the six ASCII whitespace characters are stripped, a single underscore is allowed between digits, and inf/nan spellings
/// parse. None is a ValueError (the app's `except` then uses its fallback). Non-ASCII text is treated as a ValueError (Python also accepts other scripts' digits).
fn py_float_from_text(s: &str) -> Option<f64> {
    if !s.is_ascii() {
        return None;
    }
    let t = s.trim_matches(|c| matches!(c, ' ' | '\t' | '\n' | '\r' | '\x0b' | '\x0c'));
    let b = t.as_bytes();
    let mut cleaned = String::with_capacity(t.len());
    for (i, &c) in b.iter().enumerate() {
        if c == b'_' {
            let ok = i > 0 && i + 1 < b.len() && b[i - 1].is_ascii_digit() && b[i + 1].is_ascii_digit();
            if !ok {
                return None;
            }
        } else {
            cleaned.push(c as char);
        }
    }
    if cleaned.is_empty() {
        return None;
    }
    cleaned.parse::<f64>().ok()
}

enum Deferred {
    Audio { path: String, duration: f64, trailing: f64, source: String, runs_to_end: bool },
    Visual { path: String, safe: bool, visual_end: Option<f64>, conf: f64, reason: String },
}

/// The pre-start rule of `update_time_left` (0.2.18.1.py): with crossfade on, the music starts under the song once the time left is inside the window (`lead_s`
/// clamped to 2..8 s, but more than 150 ms away from the end), once per song, when the playlist is non-empty, nothing is playing and both settings are on.
/// One function, used by the tick below AND answered live over the FFI for the opt-in drive (`songend_drive_prestart`).
#[allow(clippy::too_many_arguments)]
pub fn prestart_due(crossfade: bool, remaining_ns: i64, lead_s: f64, prefired: bool, has_playlist: bool, bg_playing: bool, bg_enabled: bool, bg_autoplay: bool) -> bool {
    let window = (2.0_f64.max(8.0_f64.min(lead_s)) * 1_000_000_000.0) as i64;
    crossfade && remaining_ns <= window && remaining_ns > 150_000_000 && !prefired && has_playlist && !bg_playing && bg_enabled && bg_autoplay
}

/// `_effective_karaoke_duration_ns`: the media duration floored by the real AUDIO duration (MP3+G graphics streams run short). Never shorter than the media duration.
pub fn effective_duration_ns(dur_ns: Option<i64>, audio_s: f64) -> Option<i64> {
    let d = dur_ns?;
    if audio_s <= 0.0 {
        return dur_ns;
    }
    let audio_ns = (audio_s * NS) as i64;
    if audio_ns <= d {
        dur_ns
    } else {
        Some(audio_ns)
    }
}

/// `_apply_audio_end_floor`: the verified end of the audio, in seconds (None = no trailing silence found, the full duration plays). Silence beyond
/// `MAX_CREDITED_SILENCE_S` is credited only up to the cap.
pub fn audio_end_s(duration: f64, trailing: f64, runs_to_end: bool) -> Option<f64> {
    let trailing = 0.0_f64.max(trailing);
    if trailing <= 0.0 && runs_to_end && duration > 0.0 {
        return Some(duration);
    }
    if trailing <= 0.0 {
        return None;
    }
    let credited = if trailing > MAX_CREDITED_SILENCE_S { MAX_CREDITED_SILENCE_S } else { trailing };
    Some(0.0_f64.max(duration - credited))
}

/// The least confidence a visual end needs before it may end a song early (`_apply_visual_end_floor`, `confidence < 0.85`).
pub const VISUAL_CONFIDENCE_MIN: f64 = 0.85;

/// `_prefire_bgm_at_verified_audio_end`'s gate: the music may start under a verified dead audio tail. Not with auto-advance, not without the crossfade, not twice,
/// and only when the playlist has tracks, nothing is playing and both background-music settings are on.
pub fn verified_end_allowed(auto_advance: bool, crossfade: bool, prefired: bool, has_playlist: bool, bg_playing: bool, bg_enabled: bool, bg_autoplay: bool) -> bool {
    !auto_advance && crossfade && !prefired && has_playlist && !bg_playing && bg_enabled && bg_autoplay
}

/// `_lyric_end_cue_ready`: a CDG song is past its last lyric wipe by `delay` seconds with at least `need` seconds still to play (the end-of-song animation then starts
/// over the song; it never ends it). `delay` and `need` arrive already clamped to 0 or more, as the Python reads them.
pub fn lyric_cue_ready(enabled: bool, cdg_mode: bool, cue: Option<f64>, delay: f64, need: f64, elapsed: f64, remain: f64) -> bool {
    if !enabled || !cdg_mode {
        return false;
    }
    match cue {
        None => false,
        Some(c) => elapsed >= c + delay && remain >= need,
    }
}

/// `_apply_visual_end_floor`'s gate: a visual end is trusted only when the scan called it safe, found an end, and is at least `VISUAL_CONFIDENCE_MIN` sure.
pub fn visual_end_trusted(safe: bool, visual_end: Option<f64>, confidence: f64) -> bool {
    !(!safe || visual_end.is_none() || confidence < VISUAL_CONFIDENCE_MIN)
}

/// The ticks of near-end silence the fallback end-of-stream detector waits for before it ends a song (`_eos_guard >= 2`).
pub const EOS_GUARD_TICKS: i64 = 2;
/// The silent ticks without movement the stalled-position detector waits for (`_stalled_pos_ticks >= 20`, about 10 s of 500 ms ticks).
pub const STALL_TICKS: i64 = 20;
/// Movement smaller than this (20 ms, in nanoseconds) is jitter, not progress.
pub const PROGRESS_NS: i64 = 20_000_000;

/// The fallback end-of-stream detector of `update_time_left`, one tick: within 200 ms of the end and no live audio for two ticks in a row ends the song. Returns the
/// new `_eos_guard` and whether to end the song now (the guard is then back at 0).
pub fn eos_step(guard: i64, near_end: bool, audio_live: bool) -> (i64, bool) {
    if near_end && !audio_live {
        let g = guard + 1;
        if g >= EOS_GUARD_TICKS {
            (0, true)
        } else {
            (g, false)
        }
    } else {
        (0, false)
    }
}

/// The stalled-position detector, one tick: the position has not moved by 20 ms, nothing is paused, no audio is live, a song is playing, past the start and not at the end,
/// for 20 ticks. Returns the new last position, the new tick count and whether to end the song now (the count is then back at 0 and the caller also clears `_eos_guard`).
pub fn stall_step(last_pos: Option<i64>, ticks: i64, pos: i64, paused: bool, audio_live: bool, karaoke_playing: bool, near_end: bool) -> (Option<i64>, i64, bool) {
    let advanced = match last_pos {
        None => true,
        Some(l) => (pos - l) >= PROGRESS_NS,
    };
    let mut t = ticks;
    if advanced || paused || audio_live {
        t = 0;
    } else if karaoke_playing && pos > 0 && !near_end {
        t += 1;
    } else {
        t = 0;
    }
    if t >= STALL_TICKS {
        (Some(pos), 0, true)
    } else {
        (Some(pos), t, false)
    }
}

/// `_maybe_trim_end_silence`, the pre-start overlap: with the verified-tail setting on and an overlap above 0, the music starts under the last notes once the song is within
/// `overlap_s` of the verified audio end (and not past it).
pub fn overlap_window(overlap_s: f64, trim_tail: bool, audio_end: f64, elapsed: f64) -> bool {
    overlap_s > 0.0 && trim_tail && audio_end - overlap_s <= elapsed && elapsed < audio_end
}

/// `_maybe_trim_end_silence`, the verified tail: the hold after the audio end (`threshold_s`) is over and, when a level meter exists, it reads quiet (`db` None = no meter).
pub fn tail_cleared(elapsed: f64, audio_end: f64, threshold_s: f64, db: Option<f64>, db_threshold: f64) -> bool {
    !(elapsed < audio_end + threshold_s) && !db.is_some_and(|d| d > db_threshold)
}

/// `_maybe_trim_end_silence`, the legacy dwell: the seconds of confirmed silence after the visual end. With a meter the count grows only while it
/// reads at or below the threshold and restarts at zero otherwise; with no meter (`db` None) time past the verified end IS the silence.
pub fn silence_accum(accum: f64, dt: f64, db: Option<f64>, db_threshold: f64) -> f64 {
    if db.map_or(true, |d| d <= db_threshold) {
        accum + dt
    } else {
        0.0
    }
}

/// `_maybe_trim_end_silence`: once the track is demonstrably over (the last `confident_remain_s` seconds, at or past the visual end) the
/// silence the song must show before it ends shrinks to `max(0.3, confident_min_s)` (never raised above `threshold`).
/// What `_handle_media_end_safe` does about the background music once the karaoke teardown is done (`resume_after_karaoke`): start it after a short delay
/// (resetting stale "playing" flags first), arm the verifier when the overlap deck is already audible, or leave it blocked.
pub fn resume_plan(has_bg: bool, has_playlist: bool, raw_playing: bool, effective_playing: bool, end_silence: bool) -> Value {
    if has_bg && has_playlist && !effective_playing {
        json!({"action": "schedule", "reset_stale": raw_playing, "delay_ms": if end_silence { 60 } else { 120 }})
    } else if has_bg && has_playlist {
        json!({"action": "verify", "reset_stale": false, "delay_ms": 0})
    } else {
        json!({"action": "blocked", "reset_stale": false, "delay_ms": 0})
    }
}

/// `_handle_media_end_safe`: may the background music fade in UNDER the end of the song (a true overlap) instead of after the teardown?
pub fn can_overlap(crossfade: bool, early_auto: bool, end_silence: bool, early_reason: bool, has_bg: bool, has_playlist: bool, bg_playing: bool, bg_enabled: bool, bg_autoplay: bool) -> bool {
    crossfade && !early_auto && !end_silence && !early_reason && has_bg && has_playlist && !bg_playing && bg_enabled && bg_autoplay
}

/// `_auto_play_next_if_generation`: "play", or why not ("stale" when a newer song start won, "yielded" while another play command is active).
pub fn auto_advance(ended: i64, current: i64, pending_token: bool, next_in_progress: bool) -> &'static str {
    if current != ended {
        "stale"
    } else if pending_token || next_in_progress {
        "yielded"
    } else {
        "play"
    }
}

pub fn confident_threshold(threshold: f64, remain: f64, elapsed: f64, visual_end: f64, confident_remain_s: f64, confident_min_s: f64) -> f64 {
    if remain <= confident_remain_s && elapsed >= visual_end {
        threshold.min(0.3_f64.max(confident_min_s))
    } else {
        threshold
    }
}

/// `_maybe_trim_end_silence`, the visual gate: a trusted visual end (at least `VISUAL_CONFIDENCE_MIN` sure) that the song has reached.
pub fn visual_end_reached(visual_end: Option<f64>, confidence: f64, elapsed: f64) -> bool {
    match visual_end {
        Some(v) if confidence >= VISUAL_CONFIDENCE_MIN => !(elapsed < v),
        _ => false,
    }
}

/// The live questions Python may ask (`{"op":"prestart_due", ...}`), answered as `{"v": bool}`; anything else is an error object. Never panics on bad input.
pub fn answer_json(request: &str) -> String {
    let req: Value = match serde_json::from_str(request) {
        Ok(v) => v,
        Err(_) => return json!({"err": "bad json"}).to_string(),
    };
    let flag = |k: &str| req.get(k).and_then(Value::as_bool);
    match req.get("op").and_then(Value::as_str) {
        Some("prestart_due") => {
            let (Some(crossfade), Some(prefired), Some(has_playlist), Some(bg_playing), Some(bg_enabled), Some(bg_autoplay)) =
                (flag("crossfade"), flag("prefired"), flag("has_playlist"), flag("bg_playing"), flag("bg_enabled"), flag("bg_autoplay"))
            else {
                return json!({"err": "missing flag"}).to_string();
            };
            let (Some(remaining_ns), Some(lead_s)) = (req.get("remaining_ns").and_then(Value::as_i64), req.get("lead_s").and_then(Value::as_f64)) else {
                return json!({"err": "missing number"}).to_string();
            };
            json!({"v": prestart_due(crossfade, remaining_ns, lead_s, prefired, has_playlist, bg_playing, bg_enabled, bg_autoplay)}).to_string()
        }
        Some("effective_duration") => {
            let Some(audio_s) = req.get("audio_s").and_then(Value::as_f64) else {
                return json!({"err": "missing number"}).to_string();
            };
            let dur = match req.get("dur_ns") {
                Some(Value::Null) | None => None,
                Some(v) => match v.as_i64() {
                    Some(n) => Some(n),
                    None => return json!({"err": "bad dur_ns"}).to_string(),
                },
            };
            json!({"v": effective_duration_ns(dur, audio_s)}).to_string()
        }
        Some("audio_end") => {
            let (Some(duration), Some(trailing), Some(runs_to_end)) = (req.get("duration").and_then(Value::as_f64), req.get("trailing").and_then(Value::as_f64), flag("runs_to_end")) else {
                return json!({"err": "missing field"}).to_string();
            };
            json!({"v": audio_end_s(duration, trailing, runs_to_end)}).to_string()
        }
        Some("verified_end_allowed") => {
            let names = ["auto_advance", "crossfade", "prefired", "has_playlist", "bg_playing", "bg_enabled", "bg_autoplay"];
            let mut f = [false; 7];
            for (i, n) in names.iter().enumerate() {
                match flag(n) {
                    Some(b) => f[i] = b,
                    None => return json!({"err": "missing flag"}).to_string(),
                }
            }
            json!({"v": verified_end_allowed(f[0], f[1], f[2], f[3], f[4], f[5], f[6])}).to_string()
        }
        Some("lyric_cue_ready") => {
            let num = |k: &str| req.get(k).and_then(Value::as_f64);
            let (Some(enabled), Some(cdg_mode), Some(delay), Some(need), Some(elapsed), Some(remain)) = (flag("enabled"), flag("cdg_mode"), num("delay"), num("need"), num("elapsed"), num("remain")) else {
                return json!({"err": "missing field"}).to_string();
            };
            let cue = match req.get("cue") {
                Some(Value::Null) | None => None,
                Some(v) => match v.as_f64() {
                    Some(c) => Some(c),
                    None => return json!({"err": "bad cue"}).to_string(),
                },
            };
            json!({"v": lyric_cue_ready(enabled, cdg_mode, cue, delay, need, elapsed, remain)}).to_string()
        }
        Some("visual_end_trusted") => {
            let (Some(safe), Some(confidence)) = (flag("safe"), req.get("confidence").and_then(Value::as_f64)) else {
                return json!({"err": "missing field"}).to_string();
            };
            let end = match req.get("visual_end") {
                Some(Value::Null) | None => None,
                Some(v) => match v.as_f64() {
                    Some(e) => Some(e),
                    None => return json!({"err": "bad visual_end"}).to_string(),
                },
            };
            json!({"v": visual_end_trusted(safe, end, confidence)}).to_string()
        }
        Some("eos_step") => {
            let (Some(guard), Some(near_end), Some(audio_live)) = (req.get("guard").and_then(Value::as_i64), flag("near_end"), flag("audio_live")) else {
                return json!({"err": "missing field"}).to_string();
            };
            let (g, fire) = eos_step(guard, near_end, audio_live);
            json!({"v": {"guard": g, "fire": fire}}).to_string()
        }
        Some("stall_step") => {
            let (Some(ticks), Some(pos), Some(paused), Some(audio_live), Some(playing), Some(near_end)) =
                (req.get("ticks").and_then(Value::as_i64), req.get("pos").and_then(Value::as_i64), flag("paused"), flag("audio_live"), flag("karaoke_playing"), flag("near_end"))
            else {
                return json!({"err": "missing field"}).to_string();
            };
            let last = match req.get("last_pos") {
                Some(Value::Null) | None => None,
                Some(v) => match v.as_i64() {
                    Some(l) => Some(l),
                    None => return json!({"err": "bad last_pos"}).to_string(),
                },
            };
            let (l, t, fire) = stall_step(last, ticks, pos, paused, audio_live, playing, near_end);
            json!({"v": {"last_pos": l, "ticks": t, "fire": fire}}).to_string()
        }
        Some("overlap_window") => {
            let num = |k: &str| req.get(k).and_then(Value::as_f64);
            let (Some(overlap_s), Some(trim_tail), Some(audio_end), Some(elapsed)) = (num("overlap_s"), flag("trim_tail"), num("audio_end"), num("elapsed")) else {
                return json!({"err": "missing field"}).to_string();
            };
            json!({"v": overlap_window(overlap_s, trim_tail, audio_end, elapsed)}).to_string()
        }
        Some("tail_cleared") => {
            let num = |k: &str| req.get(k).and_then(Value::as_f64);
            let (Some(elapsed), Some(audio_end), Some(threshold_s), Some(db_threshold)) = (num("elapsed"), num("audio_end"), num("threshold_s"), num("db_threshold")) else {
                return json!({"err": "missing field"}).to_string();
            };
            let db = match req.get("db") {
                Some(Value::Null) | None => None,
                Some(v) => match v.as_f64() {
                    Some(d) => Some(d),
                    None => return json!({"err": "bad db"}).to_string(),
                },
            };
            json!({"v": tail_cleared(elapsed, audio_end, threshold_s, db, db_threshold)}).to_string()
        }
        Some("silence_accum") => {
            let num = |k: &str| req.get(k).and_then(Value::as_f64);
            let (Some(accum), Some(dt), Some(db_threshold)) = (num("accum"), num("dt"), num("db_threshold")) else {
                return json!({"err": "missing field"}).to_string();
            };
            let db = match req.get("db") {
                Some(Value::Null) | None => None,
                Some(v) => match v.as_f64() {
                    Some(d) => Some(d),
                    None => return json!({"err": "bad db"}).to_string(),
                },
            };
            json!({"v": silence_accum(accum, dt, db, db_threshold)}).to_string()
        }
        Some("resume_plan") => {
            let b = |k: &str| req.get(k).and_then(Value::as_bool);
            let (Some(a), Some(p), Some(r), Some(e), Some(z)) = (b("has_bg"), b("has_playlist"), b("raw_playing"), b("effective_playing"), b("end_silence")) else {
                return json!({"err": "missing field"}).to_string();
            };
            json!({"v": resume_plan(a, p, r, e, z)}).to_string()
        }
        Some("can_overlap") => {
            let b = |k: &str| req.get(k).and_then(Value::as_bool);
            let (Some(a), Some(c), Some(d), Some(e), Some(f), Some(g), Some(h), Some(i), Some(j)) =
                (b("crossfade"), b("early_auto"), b("end_silence"), b("early_reason"), b("has_bg"), b("has_playlist"), b("bg_playing"), b("bg_enabled"), b("bg_autoplay")) else {
                return json!({"err": "missing field"}).to_string();
            };
            json!({"v": can_overlap(a, c, d, e, f, g, h, i, j)}).to_string()
        }
        Some("auto_advance") => {
            let n = |k: &str| req.get(k).and_then(Value::as_i64);
            let b = |k: &str| req.get(k).and_then(Value::as_bool);
            let (Some(ended), Some(current), Some(p), Some(q)) = (n("ended"), n("current"), b("pending_token"), b("next_in_progress")) else {
                return json!({"err": "missing field"}).to_string();
            };
            json!({"v": auto_advance(ended, current, p, q)}).to_string()
        }
        Some("confident_threshold") => {
            let num = |k: &str| req.get(k).and_then(Value::as_f64);
            let (Some(threshold), Some(remain), Some(elapsed), Some(visual_end), Some(cr), Some(cm)) =
                (num("threshold"), num("remain"), num("elapsed"), num("visual_end"), num("confident_remain_s"), num("confident_min_s")) else {
                return json!({"err": "missing field"}).to_string();
            };
            json!({"v": confident_threshold(threshold, remain, elapsed, visual_end, cr, cm)}).to_string()
        }
        Some("visual_end_reached") => {
            let (Some(confidence), Some(elapsed)) = (req.get("confidence").and_then(Value::as_f64), req.get("elapsed").and_then(Value::as_f64)) else {
                return json!({"err": "missing field"}).to_string();
            };
            let end = match req.get("visual_end") {
                Some(Value::Null) | None => None,
                Some(v) => match v.as_f64() {
                    Some(e) => Some(e),
                    None => return json!({"err": "bad visual_end"}).to_string(),
                },
            };
            json!({"v": visual_end_reached(end, confidence, elapsed)}).to_string()
        }
        _ => json!({"err": "unknown op"}).to_string(),
    }
}

pub struct Machine {
    audio_end: Option<f64>,
    audio_dur: Option<f64>,
    audio_end_path: String,
    visual_end: Option<f64>,
    visual_conf: f64,
    visual_path: String,
    visual_reason: String,
    prefired: bool,
    tail_started: bool,
    triggered: bool,
    accum: f64,
    last_tick: f64,
    last_reason: String,
    mode: String,
    auto_advance_next: bool,
    eos_guard: i64,
    last_pos: Option<i64>,
    stalled: i64,
    handoff_active: bool,
    cleanup_gen: i64,
    sched_gen: i64,
    cleanup_est: bool,
    cleanup_sbr: bool,
    overlay_eligible: bool,
    resume_reason: String,
    verify_gen: i64,
    verify_retried: bool,
    verify_recovered: bool,
    floor_logged: bool,
    unknown_logged: bool,
    no_level_logged: bool,
    cdg_gen: Option<i64>,
    cdg_gen_ts: f64,
    hold_log_ts: f64,
    debug_ts: f64,
    visual_unknown_ts: f64,
    suppress_ts: f64,
    pending_intro: bool,
    library_path: String,
    // per event
    out: Vec<Value>,
    now: f64,
    settings: Value,
    snap: Value,
    bg_playing: bool,
    deliver_seq: i64,
    deferred: HashMap<i64, Deferred>,
}

fn pyb(b: bool) -> &'static str {
    if b {
        "True"
    } else {
        "False"
    }
}

fn truthy(v: &Value) -> bool {
    match v {
        Value::Null => false,
        Value::Bool(b) => *b,
        Value::Number(n) => n.as_f64().map(|x| x != 0.0).unwrap_or(true),
        Value::String(s) => !s.is_empty(),
        Value::Array(a) => !a.is_empty(),
        Value::Object(o) => !o.is_empty(),
    }
}

fn base(p: &str) -> &str {
    p.rsplit('/').next().unwrap_or(p)
}

fn upper_or(mode: &str, dflt: &str) -> String {
    if mode.is_empty() {
        dflt.to_string()
    } else {
        mode.to_uppercase()
    }
}

impl Default for Machine {
    fn default() -> Self {
        Self::new()
    }
}

impl Machine {
    pub fn new() -> Self {
        Machine {
            audio_end: None,
            audio_dur: None,
            audio_end_path: String::new(),
            visual_end: None,
            visual_conf: 0.0,
            visual_path: String::new(),
            visual_reason: String::new(),
            prefired: false,
            tail_started: false,
            triggered: false,
            accum: 0.0,
            last_tick: 0.0,
            last_reason: String::new(),
            mode: String::new(),
            auto_advance_next: false,
            eos_guard: 0,
            last_pos: None,
            stalled: 0,
            handoff_active: false,
            cleanup_gen: 0,
            sched_gen: 0,
            cleanup_est: false,
            cleanup_sbr: false,
            overlay_eligible: false,
            resume_reason: "default".into(),
            verify_gen: 0,
            verify_retried: false,
            verify_recovered: false,
            floor_logged: false,
            unknown_logged: false,
            no_level_logged: false,
            cdg_gen: None,
            cdg_gen_ts: 0.0,
            hold_log_ts: 0.0,
            debug_ts: 0.0,
            visual_unknown_ts: 0.0,
            suppress_ts: 0.0,
            pending_intro: false,
            library_path: String::new(),
            out: Vec::new(),
            now: 0.0,
            settings: Value::Null,
            snap: Value::Null,
            bg_playing: false,
            deliver_seq: 0,
            deferred: HashMap::new(),
        }
    }

    pub fn state(&self) -> Value {
        json!({
            "audio_end_s": self.audio_end, "audio_duration_s": self.audio_dur, "audio_end_path": self.audio_end_path,
            "visual_end_s": self.visual_end, "visual_conf": self.visual_conf, "visual_path": self.visual_path, "visual_reason": self.visual_reason,
            "prefired": self.prefired, "tail_started": self.tail_started, "triggered": self.triggered, "accum_s": self.accum,
            "last_tick": self.last_tick, "last_reason": self.last_reason, "mode": self.mode, "auto_advance_next": self.auto_advance_next,
            "eos_guard": self.eos_guard, "last_pos_ns": self.last_pos, "stalled_ticks": self.stalled,
            "handoff_active": self.handoff_active, "cleanup_gen": self.cleanup_gen, "scheduled_cleanup_gen": self.sched_gen,
            "cleanup_end_silence": self.cleanup_est, "cleanup_schedule_resume": self.cleanup_sbr, "overlay_eligible": self.overlay_eligible,
            "resume_reason": self.resume_reason, "verify_gen": self.verify_gen, "verify_retried": self.verify_retried,
            "verify_recovered": self.verify_recovered, "soundboard_pending": "",
            "duration_floor_logged": self.floor_logged, "unknown_logged": self.unknown_logged, "no_level_logged": self.no_level_logged,
            "cdg_gen": self.cdg_gen, "cdg_gen_ts": self.cdg_gen_ts, "hold_log_ts": self.hold_log_ts, "debug_ts": self.debug_ts,
            "visual_unknown_ts": self.visual_unknown_ts, "suppress_ts": self.suppress_ts,
            "bg_playing": self.bg_playing, "pending_intro": self.pending_intro,
        })
    }

    // ------------------------------------------------------------------------------------------------ helpers
    fn log(&mut self, s: String) {
        self.out.push(json!({"c": "log", "a": [s]}));
    }
    fn cmd(&mut self, name: &str, a: Vec<Value>) {
        self.out.push(json!({"c": name, "a": a}));
    }
    fn timer(&mut self, ms: i64, kind: &str, args: Vec<Value>) {
        self.out.push(json!({"c": "timer", "a": [ms, kind, args]}));
    }
    fn qstart(&mut self, name: &str, ms: i64) {
        self.out.push(json!({"c": "timer_start", "a": [name, ms]}));
    }
    fn qstop(&mut self, name: &str) {
        self.out.push(json!({"c": "timer_stop", "a": [name]}));
    }
    fn sb(&self, key: &str, dflt: bool) -> bool {
        match self.settings.get(key) {
            None => dflt,
            Some(v) => truthy(v),
        }
    }
    /// float(settings.get(key, dflt)): None when Python would raise (null / non-number)
    fn sf(&self, key: &str, dflt: f64) -> Option<f64> {
        match self.settings.get(key) {
            None => Some(dflt),
            Some(Value::Number(n)) => n.as_f64(),
            Some(Value::Bool(b)) => Some(if *b { 1.0 } else { 0.0 }),
            Some(Value::String(t)) => py_float_from_text(t),
            _ => None,
        }
    }
    fn bg_has_playlist(&self) -> bool {
        self.snap["bg"]["playlist"].as_bool().unwrap_or(false)
    }
    fn bg_enabled_setting(&self) -> bool {
        self.sb("bg_enabled", true)
    }
    fn bg_autoplay_setting(&self) -> bool {
        self.sb("bg_autoplay_on_idle", true)
    }
    fn bg_effective(&self) -> bool {
        self.bg_playing && self.snap["bg"]["audible"].as_bool().unwrap_or(true)
    }
    /// bg_music.fade_in(target, ms, allow_during_karaoke): the harness stand-in records the call; the snapshot says whether it starts.
    fn bg_fade_in(&mut self, target: Value, ms: i64, allow: bool) {
        self.cmd("bg:fade_in", vec![target, json!(ms), json!(allow)]);
        let starts = self.snap["bg"][if allow { "starts_allow" } else { "starts_normal" }].as_bool().unwrap_or(false);
        if starts {
            self.bg_playing = true;
        }
    }
    fn crossfade_enabled(&self) -> bool {
        self.sb("seamless_transitions_enabled", true) && self.sb("karaoke_bgm_crossfade_enabled", false)
    }
    fn early_trim_enabled(&self) -> bool {
        if self.sb("karaoke_trim_verified_tail", true) {
            return true;
        }
        self.sb("seamless_transitions_enabled", true) && self.sb("karaoke_allow_early_silence_trim", false) && self.sb("end_silence_trim_enabled", false)
    }
    fn end_trim_threshold(&self) -> f64 {
        let v = self.sf("end_silence_trim_threshold_sec", MIN_S).unwrap_or(MIN_S);
        0.5_f64.max(60.0_f64.min(v))
    }

    // ------------------------------------------------------------------------------------------------ dispatch
    pub fn event(&mut self, t_ms: i64, ev: &str, a: &Value, snap: &Value) -> (Vec<Value>, Value) {
        self.out = Vec::new();
        self.now = t_ms as f64 / 1000.0;
        self.snap = snap.clone();
        self.settings = snap["settings"].clone();
        self.bg_playing = snap["bg"]["is_playing"].as_bool().unwrap_or(false);
        let mut ret = Value::Null;
        match ev {
            "tick" => self.tick(),
            "song_start" => self.song_start(a),
            "set" => {}
            "karafun_complete" => self.schedule_bg_resume(120, "external_karafun_complete"),
            "karafun_return" => self.schedule_bg_resume(120, "external_karafun_return"),
            "manual_stop" => {
                self.cancel_pending("manual_stop", true);
                self.reset_end_silence_state();
            }
            "eos" => self.handle_media_end(a["trigger"].as_str().unwrap_or("eos")),
            "eos_during_stop" => self.handle_media_end(a["trigger"].as_str().unwrap_or("eos")),
            "timer" => ret = self.fire_timer(a),
            "qtimer" => match a["name"].as_str().unwrap_or("") {
                "bg_resume" => {
                    self.start_bg_with_fade("resume_timer");
                }
                "handoff_guard" => self.handoff_active = false,
                "media_end_cleanup" => self.run_media_end_cleanup(),
                _ => {}
            },
            "deliver" => self.deliver(a["id"].as_i64().unwrap_or(-1)),
            _ => {}
        }
        (std::mem::take(&mut self.out), ret)
    }

    fn fire_timer(&mut self, a: &Value) -> Value {
        let kind = a["kind"].as_str().unwrap_or("");
        let args = a["args"].as_array().cloned().unwrap_or_default();
        match kind {
            "_handle_media_end_safe" => {
                let trig = args.first().and_then(|v| v.as_str()).unwrap_or("eos").to_string();
                self.handle_media_end(&trig);
                Value::Null
            }
            "_verify_bg_resume_started" => {
                self.verify_bg_resume(args.first().and_then(|v| v.as_i64()).unwrap_or(0));
                Value::Null
            }
            "_auto_play_next_if_generation" => {
                let gen = args.first().and_then(|v| v.as_i64()).unwrap_or(0);
                let reason = args.get(1).and_then(|v| v.as_str()).unwrap_or("").to_string();
                let reason = if reason.is_empty() { "early_media_end".to_string() } else { reason };
                json!(self.auto_play_next(gen, &reason))
            }
            "update_bg_button_state" => {
                self.cmd("host:update_bg_button_state", vec![]);
                Value::Null
            }
            _ => Value::Null,
        }
    }

    fn deliver(&mut self, id: i64) {
        match self.deferred.remove(&id) {
            Some(Deferred::Audio { path, duration, trailing, source, runs_to_end }) => self.apply_audio_end_floor(&path, duration, trailing, &source, runs_to_end),
            Some(Deferred::Visual { path, safe, visual_end, conf, reason }) => self.apply_visual_end_floor(&path, safe, visual_end, conf, &reason),
            None => {}
        }
    }

    fn run_on_ui_thread(&mut self, d: Deferred) {
        self.deliver_seq += 1;
        let id = self.deliver_seq;
        self.cmd("deliver_later", vec![json!(id)]);
        self.deferred.insert(id, d);
    }

    // ------------------------------------------------------------------------------------------------ per-song state
    fn reset_end_silence_state(&mut self) {
        self.mode = String::new();
        self.triggered = false;
        self.accum = 0.0;
        self.last_tick = 0.0;
        self.debug_ts = 0.0;
        self.no_level_logged = false;
        self.suppress_ts = 0.0;
        self.cdg_gen = None;
        self.cdg_gen_ts = 0.0;
        self.auto_advance_next = false;
        self.last_reason = String::new();
        self.tail_started = false;
        self.audio_end = None;
        self.audio_end_path = String::new();
        self.visual_end = None;
        self.visual_path = String::new();
        self.visual_conf = 0.0;
        self.visual_reason = "analysis_unavailable".into();
        self.visual_unknown_ts = 0.0;
        self.hold_log_ts = 0.0;
        self.unknown_logged = false;
        self.prefired = false;
    }

    fn setup_end_silence_state(&mut self, mode: &str) {
        self.mode = mode.to_string();
        self.triggered = false;
        self.accum = 0.0;
        self.last_tick = 0.0;
        self.debug_ts = 0.0;
        self.no_level_logged = false;
        self.suppress_ts = 0.0;
        self.cdg_gen = None;
        self.cdg_gen_ts = self.now;
        self.auto_advance_next = false;
        self.last_reason = String::new();
        self.tail_started = false;
        self.hold_log_ts = 0.0;
        if mode == "cdg" || mode == "mp4" {
            self.log(format!("[END-SILENCE] {} detector armed", mode.to_uppercase()));
        }
    }

    fn song_start(&mut self, a: &Value) {
        let mode = a["mode"].as_str().unwrap_or("").to_string();
        self.library_path = a["library_path"].as_str().unwrap_or("").to_string();
        let audio_path = a["audio_path"].as_str().unwrap_or("/t/x.mp3").to_string();
        let visual_path = a["visual_path"].as_str().unwrap_or("/t/x.cdg").to_string();
        let hint = a["duration_hint"].as_f64();
        self.reset_end_silence_state();
        self.setup_end_silence_state(&mode);
        self.arm_audio_end_floor(&audio_path, hint);
        self.arm_visual_end_floor(&visual_path, &mode);
    }

    fn arm_audio_end_floor(&mut self, audio_path: &str, hint: Option<f64>) {
        self.audio_end = None;
        self.audio_dur = None;
        self.floor_logged = false;
        self.audio_end_path = audio_path.to_string();
        if audio_path.is_empty() {
            return;
        }
        if !self.early_trim_enabled() {
            return;
        }
        let mut duration = 0.0_f64.max(hint.unwrap_or(0.0));
        if duration <= 0.0 {
            duration = match &self.snap["db_duration"] {
                Value::Number(n) => n.as_f64().unwrap_or(0.0),
                _ => 0.0, // None, or the "raise" marker: Python falls back to 0.0 either way
            };
        }
        let lib = self.library_path.clone();
        if !lib.is_empty() {
            let rec = &self.snap["arm"]["cached"][lib.as_str()];
            if rec.is_object() {
                let rec_dur = rec["duration"].as_f64().unwrap_or(0.0);
                if let Some(rec_end) = rec["audio_end"].as_f64() {
                    if rec_dur > 0.0 {
                        let tail = 0.0_f64.max(rec_dur - rec_end);
                        if tail >= 0.3 {
                            self.apply_audio_end_floor(audio_path, rec_dur, tail, "library-cache", false);
                            return;
                        }
                    }
                }
            }
        }
        let cached = self.snap["arm"]["trailing_cached"][audio_path].as_f64();
        let true_dur = self.snap["audio_true_duration"][audio_path].as_f64().unwrap_or(0.0);
        if let Some(c) = cached {
            // a cached 0.0 is ambiguous (see audible_through_end in phrase_detect.py), so it is re-scanned, never trusted
            if c > 0.0 && true_dur > 0.0 {
                self.apply_audio_end_floor(audio_path, true_dur, c, "cache", false);
                return;
            }
        }
        // worker thread (runs at once in the harness; its answer is delivered later)
        self.cmd("spawn", vec![json!("singws-audio-end-scan")]);
        let mut scan_duration = duration;
        let probe = match &self.snap["arm"]["scan_probe"] {
            Value::Number(n) => n.as_f64().unwrap_or(0.0),
            _ => 0.0,
        };
        if probe > 0.0 {
            scan_duration = probe;
        }
        if scan_duration <= 0.0 {
            self.log(format!("[END-AUDIO] duration unknown; end-of-song floor unavailable file={}", base(audio_path)));
            return;
        }
        let trailing = match &self.snap["arm"]["scan_trailing"] {
            Value::Number(n) => n.as_f64().unwrap_or(0.0),
            _ => {
                self.log(format!("[END-AUDIO] scan failed; retaining normal end-of-file file={} error=RuntimeError('scan failed')", base(audio_path)));
                return;
            }
        };
        // trailing == 0.0 is ambiguous: only a clearly audible last half second proves the audio runs to the end of the file
        let runs_to_end = trailing <= 0.0 && self.snap["arm"]["scan_audible_end"].as_bool().unwrap_or(false);
        self.run_on_ui_thread(Deferred::Audio { path: audio_path.to_string(), duration: scan_duration, trailing, source: "scan".into(), runs_to_end });
    }

    fn apply_audio_end_floor(&mut self, path: &str, duration: f64, trailing: f64, source: &str, runs_to_end: bool) {
        if path != self.audio_end_path {
            return;
        }
        let mut trailing = 0.0_f64.max(trailing);
        if duration > 0.0 {
            self.audio_dur = Some(duration);
        }
        if trailing <= 0.0 && runs_to_end && duration > 0.0 {
            self.audio_end = Some(duration);
            self.log(format!("[END-AUDIO] audio runs to the end of the file; end verified at {:.2}s source={} file={}", duration, source, base(path)));
            return;
        }
        if trailing <= 0.0 {
            self.audio_end = None;
            self.log(format!("[END-AUDIO] no trailing silence found; full duration will play source={} duration={:.2}s file={}", source, duration, base(path)));
            return;
        }
        if trailing > MAX_CREDITED_SILENCE_S {
            self.log(format!("[END-AUDIO] trailing silence {:.2}s capped to {:.1}s source={} file={}", trailing, MAX_CREDITED_SILENCE_S, source, base(path)));
            trailing = MAX_CREDITED_SILENCE_S;
        }
        let end = audio_end_s(duration, trailing, runs_to_end).unwrap_or(0.0);
        self.audio_end = Some(end);
        self.log(format!(
            "[END-AUDIO] last audible audio at {:.2}s (trailing_silence={:.2}s duration={:.2}s source={}) file={}",
            end, trailing, duration, source, base(path)
        ));
    }

    fn arm_visual_end_floor(&mut self, visual_path: &str, mode: &str) {
        self.visual_end = None;
        self.visual_path = visual_path.to_string();
        self.visual_conf = 0.0;
        self.visual_reason = "analysis_unavailable".into();
        let mode = mode.to_lowercase();
        if visual_path.is_empty() {
            let m = if mode.is_empty() { "unknown".to_string() } else { mode.clone() };
            self.log(format!("[END-VISUAL] early completion unavailable mode={}; using normal EOS", m));
            return;
        }
        if !self.early_trim_enabled() {
            return;
        }
        let rec = self.snap["arm"]["cached"][visual_path].clone();
        if rec.is_object() {
            let cached_end = rec["visual_end"].as_f64();
            let conf = rec["visual_confidence"].as_f64().unwrap_or(0.0);
            if let Some(ce) = cached_end {
                if conf >= 0.85 {
                    let reason = rec["safety_reason"].as_str().filter(|s| !s.is_empty()).unwrap_or("cached_visual").to_string();
                    self.apply_visual_end_values(visual_path, &mode, ce, conf, &reason, "cache");
                    return;
                }
            }
            self.log(format!(
                "[TRANSITION] {} cached visual metadata is uncertain; using physical-duration fallback file={}",
                mode.to_uppercase(),
                base(visual_path)
            ));
        }
        if mode != "cdg" {
            self.log(format!(
                "[TRANSITION] {} visual analysis unavailable; using physical-duration fallback file={}",
                upper_or(&mode, "VIDEO"),
                base(visual_path)
            ));
            return;
        }
        self.cmd("spawn", vec![json!("singws-cdg-visual-end-scan")]);
        let r = self.snap["arm"]["cdg_scan"].clone();
        let safe = r["safe"].as_bool().unwrap_or(false);
        let visual_end = r["visual_end"].as_f64();
        let conf = r["confidence"].as_f64().unwrap_or(0.0);
        let reason = r["reason"].as_str().filter(|s| !s.is_empty()).unwrap_or("analysis_unavailable").to_string();
        self.run_on_ui_thread(Deferred::Visual { path: visual_path.to_string(), safe, visual_end, conf, reason });
    }

    fn apply_visual_end_floor(&mut self, path: &str, safe: bool, visual_end: Option<f64>, conf: f64, reason: &str) {
        if path != self.visual_path {
            return;
        }
        self.visual_reason = reason.to_string();
        if !visual_end_trusted(safe, visual_end, conf) {
            self.visual_end = None;
            self.visual_conf = 0.0;
            self.log(format!("[END-VISUAL] CDG early completion suppressed reason={} file={}", reason, base(path)));
            return;
        }
        self.apply_visual_end_values(path, "cdg", visual_end.unwrap(), conf, reason, "scan");
    }

    fn apply_visual_end_values(&mut self, path: &str, mode: &str, visual_end: f64, conf: f64, reason: &str, source: &str) {
        if path != self.visual_path {
            self.log(format!("[TRANSITION] stale visual endpoint ignored source={}", source));
            return;
        }
        if visual_end < 0.0 || conf < 0.85 {
            return;
        }
        self.visual_end = Some(0.0_f64.max(visual_end));
        self.visual_conf = conf;
        self.visual_reason = if reason.is_empty() { "verified_visual_end".into() } else { reason.to_string() };
        self.log(format!(
            "[TRANSITION] verified {} visual end={:.2}s confidence={:.2} reason={} source={} file={}",
            upper_or(mode, "VISUAL"),
            0.0_f64.max(visual_end),
            conf,
            reason,
            source,
            base(path)
        ));
    }

    fn effective_dur(&mut self, dur: Option<i64>) -> Option<i64> {
        let d = dur?;
        let audio_s = self.audio_dur.unwrap_or(0.0);
        if audio_s <= 0.0 {
            return dur;
        }
        let effective = effective_duration_ns(dur, audio_s);
        if effective == dur {
            return dur;
        }
        let audio_ns = effective.unwrap_or(d);
        if !self.floor_logged {
            self.floor_logged = true;
            self.log(format!(
                "[END-AUDIO] engine duration {:.2}s is short of the scanned audio {:.2}s; using the audio length (MP3+G graphics stream ends early)",
                d as f64 / NS,
                audio_s
            ));
        }
        Some(audio_ns)
    }

    // ------------------------------------------------------------------------------------------------ the 500 ms tick
    fn tick(&mut self) {
        let (dur, pos) = match self.snap["times"].as_array() {
            Some(a) if a.len() == 2 => (a[0].as_i64(), a[1].as_i64()),
            _ => (None, None),
        };
        let dur = self.effective_dur(dur);
        if let (Some(dur), Some(pos)) = (dur, pos) {
            if dur > 0 {
                self.tick_playing(dur, pos);
                return;
            }
        }
        self.last_pos = None;
        self.stalled = 0;
        self.eos_guard = 0;
    }

    fn tick_playing(&mut self, dur: i64, pos: i64) {
        let crossfade = self.crossfade_enabled();
        let remaining = dur - pos;
        let lead = self.sf("bgm_fallback_prestart_sec", 5.0).unwrap_or(5.0);
        if prestart_due(crossfade, remaining, lead, self.prefired, self.bg_has_playlist(), self.bg_playing, self.bg_enabled_setting(), self.bg_autoplay_setting()) {
            self.prefired = true;
            self.resume_reason = "karaoke_end_overlap".into();
            self.bg_fade_in(Value::Null, 3000, true);
            self.log(format!("[CROSSFADE] BG pre-start fired ({:.1}s remaining)", remaining as f64 / 1e9));
        }
        if self.maybe_trim_end_silence(dur, pos) {
            return;
        }
        let audio_db = self.snap["level_db"].as_f64();
        let mut audio_is_live = audio_db.map(|d| d > -45.0).unwrap_or(false);
        if self.snap["engine_at_end"].as_bool() == Some(false) {
            audio_is_live = true;
        }
        let near_end = (dur - pos) <= 200_000_000;
        let (guard, end_now) = eos_step(self.eos_guard, near_end, audio_is_live);
        self.eos_guard = guard;
        if end_now {
            self.timer(0, "_handle_media_end_safe", vec![]);
            return;
        }
        let paused = self.snap["paused"].as_bool().unwrap_or(false);
        let playing = self.snap["karaoke_playing"].as_bool().unwrap_or(false);
        let (last, ticks, stalled) = stall_step(self.last_pos, self.stalled, pos, paused, audio_is_live, playing, near_end);
        self.last_pos = last;
        self.stalled = ticks;
        if stalled {
            self.eos_guard = 0;
            self.log("[TIME] Position stalled ~10s with silence; forcing end-safe handler".into());
            self.timer(0, "_handle_media_end_safe", vec![]);
        }
    }

    fn prefire_bgm_at_verified_audio_end(&mut self) -> bool {
        if !verified_end_allowed(self.sb("karaoke_auto_advance", false), self.crossfade_enabled(), self.prefired, self.bg_has_playlist(), self.bg_playing, self.bg_enabled_setting(), self.bg_autoplay_setting()) {
            return false;
        }
        self.prefired = true;
        self.resume_reason = "karaoke_verified_audio_tail".into();
        self.bg_fade_in(Value::Null, 3000, true);
        self.log("[CROSSFADE] BG fade started at verified audio end; karaoke visuals retained until their safe endpoint".into());
        true
    }

    fn db_text(db: Option<f64>) -> String {
        match db {
            None => "n/a".to_string(),
            Some(d) => format!("{:.1}", d),
        }
    }

    fn maybe_trim_end_silence(&mut self, dur_ns: i64, pos_ns: i64) -> bool {
        if !self.early_trim_enabled() {
            return false;
        }
        if self.mode != "cdg" && self.mode != "mp4" {
            return false;
        }
        if self.tail_started {
            return false;
        }
        if dur_ns <= 0 || pos_ns <= 0 {
            return false;
        }
        let elapsed = pos_ns as f64 / NS;
        let remain = (dur_ns - pos_ns) as f64 / NS;
        if elapsed < MIN_ELAPSED_S {
            self.accum = 0.0;
            self.last_tick = self.now;
            return false;
        }
        let db = self.snap["level_db"].as_f64();
        let meterless = db.is_none();
        if meterless {
            if !self.no_level_logged {
                self.log("[END-SILENCE] no level tap on this engine; using the file scan's verified audio endpoint alone".into());
                self.no_level_logged = true;
            }
        } else {
            self.no_level_logged = false;
        }
        let now = self.now;
        let last = self.last_tick;
        let dt = if last <= 0.0 { 0.5 } else { 0.0_f64.max(1.0_f64.min(now - last)) };
        self.last_tick = now;
        let mut threshold = self.end_trim_threshold();
        let dbt = Self::db_text(db);

        let audio_end = match self.audio_end {
            None => {
                self.accum = 0.0;
                if !self.unknown_logged {
                    self.unknown_logged = true;
                    self.log(format!("[END-AUDIO] trim suppressed; verified audio endpoint unavailable (pos={:.2}s remain={:.2}s db={})", elapsed, remain, dbt));
                }
                return false;
            }
            Some(e) => e,
        };
        let overlap = self.sf("bgm_overlap_before_audio_end_sec", 2.0).unwrap_or(0.0);
        if overlap_window(overlap, self.sb("karaoke_trim_verified_tail", true), audio_end, elapsed) {
            self.prefire_bgm_at_verified_audio_end();
        }
        if elapsed < audio_end {
            self.accum = 0.0;
            if (now - self.hold_log_ts) >= 5.0 {
                self.hold_log_ts = now;
                self.log(format!("[END-AUDIO] holding; audio continues to {:.2}s (pos={:.2}s db={})", audio_end, elapsed, dbt));
            }
            return false;
        }
        let gate = self.snap["gate"].clone(); // true / false / "raise" / "missing"
        if self.sb("karaoke_trim_verified_tail", true) {
            if !tail_cleared(elapsed, audio_end, threshold, db, DB_THRESHOLD) {
                return false;
            }
            self.prefire_bgm_at_verified_audio_end();
            if !visual_end_reached(self.visual_end, self.visual_conf, elapsed) {
                return false;
            }
            if self.mode == "cdg" && gate.as_bool() != Some(true) {
                return false; // missing, raising or not finished
            }
            self.tail_started = true;
            self.triggered = true;
            self.last_reason = "verified_audio_tail".into();
            self.auto_advance_next = self.sb("karaoke_auto_advance", false);
            self.log(format!("[END-SILENCE] skipping scanned silent tail at {:.2}s audio_end={:.2}s remaining={:.2}s", elapsed, audio_end, remain));
            self.timer(0, "_handle_media_end_safe", vec![json!("verified_silent_tail")]);
            return true;
        }

        // legacy (non-verified-tail) path
        self.prefire_bgm_at_verified_audio_end();
        let vend = match self.visual_end {
            Some(v) if self.visual_conf >= 0.85 => v,
            _ => {
                self.accum = 0.0;
                if (now - self.visual_unknown_ts) >= 10.0 {
                    self.visual_unknown_ts = now;
                    self.log(format!("[END-VISUAL] handoff suppressed; visual endpoint unverified mode={} reason={}", self.mode, self.visual_reason));
                }
                return false;
            }
        };
        if elapsed < vend {
            self.accum = 0.0;
            return false;
        }
        self.accum = silence_accum(self.accum, dt, if meterless { None } else { db }, DB_THRESHOLD);
        let mut cdg_stale_for = 0.0_f64;
        let mut rem_sectors: Option<f64> = None;
        let mut cdg_done = false;
        if self.mode == "cdg" {
            if let Some(g) = self.snap["generation"].as_i64() {
                if self.cdg_gen != Some(g) {
                    self.cdg_gen = Some(g);
                    self.cdg_gen_ts = now;
                }
                let ts = if self.cdg_gen_ts == 0.0 { now } else { self.cdg_gen_ts };
                cdg_stale_for = now - ts;
            }
            rem_sectors = self.snap["sectors"].as_f64();
            if let Some(r) = rem_sectors {
                cdg_done = r <= CDG_SECTOR_THRESHOLD;
            }
        }
        let confident_end = remain <= CONFIDENT_REMAIN_S && elapsed >= vend;
        threshold = confident_threshold(threshold, remain, elapsed, vend, CONFIDENT_REMAIN_S, CONFIDENT_MIN_S);
        if (now - self.debug_ts) >= 30.0 {
            self.debug_ts = now;
            self.log(format!(
                "[END-SILENCE] db={} remain={:.2}s silent={:.2}/{:.2}s confident_end={} cdg_done={} cdg_stale={:.2}s",
                dbt,
                remain,
                self.accum,
                threshold,
                confident_end as i32,
                pyb(cdg_done),
                cdg_stale_for
            ));
        }
        if self.accum >= threshold {
            let near_end = remain <= NEAR_END_WINDOW_S;
            let mut reason = "";
            if near_end && elapsed >= vend {
                reason = "verified_audio_and_visual_tail";
            }
            if self.mode == "cdg" && reason.is_empty() {
                if let Some(r) = rem_sectors {
                    if (now - self.suppress_ts) >= 1.5 {
                        self.suppress_ts = now;
                        self.log(format!("[END-SILENCE] suppressed; CDG still active (sectors={:.0}, stale={:.2}s, remain={:.2}s)", r, cdg_stale_for, remain));
                    }
                }
                self.accum = self.accum.min(threshold);
                return false;
            }
            if !reason.is_empty() && self.mode == "cdg" && gate.as_str() != Some("missing") {
                let finished = match gate.as_bool() {
                    Some(b) => b,
                    None => true, // the gate raised: treated as finished
                };
                if !finished {
                    if (now - self.suppress_ts) >= 1.5 {
                        self.suppress_ts = now;
                        self.log("[END-SILENCE] suppressed; lyrics still ahead (CDG final-frame gate)".into());
                    }
                    self.accum = self.accum.min(threshold);
                    return false;
                }
            }
            if reason.is_empty() {
                return false;
            }
            self.tail_started = true;
            self.triggered = true;
            self.last_reason = reason.into();
            self.auto_advance_next = self.sb("karaoke_auto_advance", false);
            self.log(format!(
                "[END-SILENCE] verified tail complete reason={}; ending karaoke before EOS (db={}, silent={:.2}s, remain={:.2}s, cdg_done={}, cdg_stale={:.2}s)",
                reason,
                dbt,
                self.accum,
                remain,
                pyb(cdg_done),
                cdg_stale_for
            ));
            self.timer(0, "_handle_media_end_safe", vec![json!("verified_silent_tail")]);
            return true;
        }
        false
    }

    // ------------------------------------------------------------------------------------------------ media end hand-off
    fn handle_media_end(&mut self, trigger: &str) {
        let stop_active = self.snap["stop_in_progress"].as_bool().unwrap_or(false);
        let handoff = self.handoff_active;
        if stop_active || handoff {
            if !stop_active && handoff {
                self.log("[END] duplicate media-end ignored: handoff already active".into());
            }
            return;
        }
        let trigger = {
            let t = trigger.trim().to_lowercase();
            if t.is_empty() { "eos".to_string() } else { t }
        };
        self.overlay_eligible = trigger != "error";
        self.handoff_active = true;
        self.qstart("handoff_guard", 6000);
        self.cmd("host:_schedule_idle_full_gc", vec![]);
        let est = self.triggered;
        let early_reason = self.last_reason.clone();
        let mut early_auto = self.auto_advance_next;
        self.reset_end_silence_state();
        if !early_auto && self.snap["intro_loop"].as_bool().unwrap_or(false) {
            early_auto = true;
            self.pending_intro = true;
            self.log("[INTRO-LOOP] media-end → auto-advance into next song's intro loop".into());
        }
        if !early_reason.is_empty() {
            self.log(format!("[END] early-end handoff reason={} auto_advance={}", early_reason, pyb(early_auto)));
        }
        let mut can_overlap = can_overlap(self.crossfade_enabled(), early_auto, est, !early_reason.is_empty(), true, self.bg_has_playlist(), self.bg_playing, self.bg_enabled_setting(), self.bg_autoplay_setting());
        if can_overlap {
            self.resume_reason = "karaoke_end_overlap".into();
            self.log("Karaoke track ended, starting BG overlap fade...".into());
            can_overlap = self.start_bg_with_fade("media_end_overlap");
            if can_overlap {
                let overlap_ms = END_OVERLAP_MS.max(0);
                self.log(format!("Finishing karaoke teardown after {}ms overlap", overlap_ms));
                self.schedule_media_end_cleanup(overlap_ms, est, false);
                return;
            }
        }
        self.finish_media_end_cleanup(est, !early_auto);
        if early_auto {
            self.log(format!("[END] scheduling next queued karaoke after early end ({})", early_reason));
            let gen = self.snap["gen_current"].as_i64().unwrap_or(0);
            self.timer(450, "_auto_play_next_if_generation", vec![json!(gen), json!(early_reason)]);
        }
    }

    fn auto_play_next(&mut self, ended: i64, reason: &str) -> bool {
        let current = self.snap["gen_current"].as_i64().unwrap_or(0);
        match auto_advance(ended, current, self.snap["pending_token"].as_bool().unwrap_or(false), self.snap["next_in_progress"].as_bool().unwrap_or(false)) {
            "stale" => {
                self.log(format!("[PLAY-COMMAND] stale auto-advance ignored reason={} ended_generation={} current_generation={}", reason, ended, current));
                return false;
            }
            "yielded" => {
                self.log(format!("[PLAY-COMMAND] auto-advance yielded to active command reason={}", reason));
                return false;
            }
            _ => {}
        }
        self.cmd("host:play_next_file", vec![]);
        true
    }

    fn schedule_media_end_cleanup(&mut self, delay_ms: i64, est: bool, sbr: bool) {
        self.cleanup_gen += 1;
        self.sched_gen = self.cleanup_gen;
        self.cleanup_est = est;
        self.cleanup_sbr = sbr;
        self.qstop("media_end_cleanup");
        self.qstart("media_end_cleanup", delay_ms.max(0));
    }

    fn run_media_end_cleanup(&mut self) {
        if self.sched_gen != self.cleanup_gen {
            self.log("[END] stale media-end cleanup ignored".into());
            return;
        }
        if self.snap["stop_in_progress"].as_bool().unwrap_or(false) {
            self.log("[END] media-end cleanup skipped: teardown already in progress".into());
            return;
        }
        let (est, sbr) = (self.cleanup_est, self.cleanup_sbr);
        self.finish_media_end_cleanup(est, sbr);
    }

    fn cancel_pending(&mut self, reason: &str, clear_handoff: bool) {
        self.cleanup_gen += 1;
        self.qstop("media_end_cleanup");
        self.cleanup_est = false;
        self.cleanup_sbr = false;
        if clear_handoff {
            self.qstop("handoff_guard");
            self.handoff_active = false;
        }
        self.log(format!("[END] pending media-end cleanup cancelled reason={}", reason));
    }

    /// The harness stand-in for KaraokeApp.stop_playback: the parts that touch song-end state, in the real order.
    fn stop_playback(&mut self) {
        self.cmd("host:stop_playback", vec![]);
        self.cancel_pending("stop_playback", true);
        self.reset_end_silence_state();
    }

    fn finish_media_end_cleanup(&mut self, est: bool, sbr: bool) {
        self.cmd("host:_commit_pending_performance", vec![json!("song_completed")]);
        self.stop_playback();
        self.cmd("host:_flush_deferred_remote_adds", vec![]);
        if self.overlay_eligible {
            self.cmd("host:_mark_next_up_overlay_pending_after_completion", vec![json!("media_end")]);
        } else {
            self.cmd("host:_clear_next_up_overlay_pending", vec![]);
        }
        self.cmd("host:clear_now_singing", vec![]);
        self.cmd("host:_detach_video_sinks_now", vec![]);
        self.cmd("host:_recreate_video_surfaces", vec![]);
        self.cmd("host:_show_idle_background_after_karaoke", vec![json!("media_end_cleanup")]);
        if sbr {
            self.resume_after_karaoke(est);
        }
        // finally:
        self.qstop("media_end_cleanup");
        self.qstop("handoff_guard");
        self.handoff_active = false;
    }

    fn resume_after_karaoke(&mut self, est: bool) {
        self.log("Karaoke track ended, attempting to start background music...".into());
        let has_bg = true;
        let has_playlist = self.bg_has_playlist();
        let raw_playing = self.bg_playing;
        let effective = self.bg_effective();
        let plan = resume_plan(has_bg, has_playlist, raw_playing, effective, est);
        if plan["action"] == "schedule" {
            if plan["reset_stale"] == true {
                self.log("[BG] stale is_playing detected at karaoke end; forcing BG reset".into());
                self.cmd("bg:stop", vec![]);
                self.bg_playing = false;
                self.cmd("bg:preload_current_track_paused", vec![]);
            }
            let delay = plan["delay_ms"].as_i64().unwrap_or(120);
            self.log(format!("Starting background music with {}ms delay (end_silence={})...", delay, pyb(est)));
            self.schedule_bg_resume(delay, "karaoke_end");
        } else {
            self.log(format!(
                "Cannot start background music: has_bg_music={}, has_playlist={}, is_playing={}, effective_playing={}",
                pyb(has_bg),
                pyb(has_playlist),
                pyb(raw_playing),
                pyb(effective)
            ));
            if plan["action"] == "verify" {
                self.verify_gen += 1;
                let gen = self.verify_gen;
                self.verify_retried = false;
                self.verify_recovered = false;
                self.log(format!("[BG-HANDOFF] overlap already active at karaoke end; verification armed generation={}", gen));
                self.timer(1500, "_verify_bg_resume_started", vec![json!(gen)]);
            }
        }
    }

    // ------------------------------------------------------------------------------------------------ background music start
    fn schedule_bg_resume(&mut self, delay_ms: i64, reason: &str) {
        self.qstop("bg_resume");
        self.resume_reason = reason.to_string();
        self.qstart("bg_resume", delay_ms.max(0));
    }

    fn start_bg_with_fade(&mut self, _source: &str) -> bool {
        let reason = self.resume_reason.clone();
        self.cmd("bg:ensure_audible", vec![json!("bg_resume")]);
        self.resume_reason = "default".into();
        self.cmd("host:_clear_bg_transition_timers", vec![]);
        if !self.bg_enabled_setting() {
            self.cmd("bg:stop", vec![]);
            self.bg_playing = false;
            return false;
        }
        if !self.bg_autoplay_setting() {
            self.cmd("bg:stop", vec![]);
            self.bg_playing = false;
            return false;
        }
        if !self.snap["session_started"].as_bool().unwrap_or(false) && !self.snap["karaoke_played"].as_bool().unwrap_or(false) {
            self.log("[BG-HANDOFF] resume blocked: no BGM play pressed and no song played yet this session".into());
            return false;
        }
        if !self.bg_has_playlist() {
            return false;
        }
        let target = self.sf("bg_volume", 0.8).unwrap_or(0.8);
        let allow = reason == "karaoke_end_overlap" && self.crossfade_enabled();
        let fade_ms: i64 = if reason == "karaoke_end_overlap" || reason == "manual_stop" { 3000 } else { 1000 };
        self.bg_fade_in(json!(target), fade_ms, allow);
        let started = self.bg_playing;
        if !started {
            self.log(format!("[BG-HANDOFF] fade_in did not start reason={}", reason));
            self.verify_gen += 1;
            let gen = self.verify_gen;
            if reason != "verified_retry" && reason != "verified_recovery" {
                self.verify_retried = false;
                self.verify_recovered = false;
            }
            self.timer(250, "_verify_bg_resume_started", vec![json!(gen)]);
            return false;
        }
        self.timer(100, "update_bg_button_state", vec![]);
        self.timer(fade_ms + 100, "update_bg_button_state", vec![]);
        self.log(format!("[BG-HANDOFF] fade_in started reason={} duration_ms={}", reason, fade_ms));
        self.verify_gen += 1;
        let gen = self.verify_gen;
        if reason != "verified_retry" && reason != "verified_recovery" {
            self.verify_retried = false;
            self.verify_recovered = false;
        }
        self.timer(1500, "_verify_bg_resume_started", vec![json!(gen)]);
        true
    }

    fn verify_bg_resume(&mut self, generation: i64) {
        if generation != self.verify_gen {
            return;
        }
        if self.snap["karaoke_playing"].as_bool().unwrap_or(false) {
            return;
        }
        if !self.bg_has_playlist() || !self.bg_enabled_setting() || !self.bg_autoplay_setting() {
            return;
        }
        if self.bg_effective() {
            self.log(format!("[BG-HANDOFF] playback verified generation={}", generation));
            return;
        }
        if self.verify_retried {
            if self.verify_recovered {
                self.log(format!("[BG-HANDOFF] playback still inactive after bounded recovery generation={}", generation));
                return;
            }
            self.verify_recovered = true;
            self.log(format!("[BG-HANDOFF] playback still inactive after verified retry; advancing or rebuilding deck generation={}", generation));
            self.cmd("bg:recover_failed_resume", vec![]);
            if !self.snap["bg"]["recover_ok"].as_bool().unwrap_or(true) {
                self.log(format!("[BG-HANDOFF] bounded deck recovery failed generation={}", generation));
                return;
            }
            self.resume_reason = "verified_recovery".into();
            self.start_bg_with_fade("verified_recovery");
            return;
        }
        self.verify_retried = true;
        self.log(format!("[BG-HANDOFF] playback verification failed; resetting deck and retrying generation={}", generation));
        self.cmd("bg:stop", vec![]);
        self.bg_playing = false;
        self.cmd("bg:preload_current_track_paused", vec![]);
        self.resume_reason = "verified_retry".into();
        self.start_bg_with_fade("verified_retry");
    }
}

#[cfg(test)]
mod prestart_tests {
    use super::*;

    #[test]
    fn overlap_and_auto_advance_rules() {
        assert!(can_overlap(true, false, false, false, true, true, false, true, true));
        assert!(!can_overlap(true, false, false, false, true, true, true, true, true));
        assert!(!can_overlap(true, true, false, false, true, true, false, true, true));
        assert_eq!(auto_advance(3, 4, false, false), "stale");
        assert_eq!(auto_advance(3, 3, true, false), "yielded");
        assert_eq!(auto_advance(3, 3, false, false), "play");
    }

    #[test]
    fn resume_plan_rules() {
        assert_eq!(resume_plan(true, true, false, false, true), json!({"action": "schedule", "reset_stale": false, "delay_ms": 60}));
        assert_eq!(resume_plan(true, true, true, false, false), json!({"action": "schedule", "reset_stale": true, "delay_ms": 120}));
        assert_eq!(resume_plan(true, true, true, true, false)["action"], "verify");
        assert_eq!(resume_plan(true, false, false, true, false)["action"], "blocked");
        assert_eq!(resume_plan(false, true, false, false, false)["action"], "blocked");
    }

    #[test]
    fn the_prestart_rule_and_its_json_answer() {
        // inside the window, away from the very end, nothing else in the way
        assert!(prestart_due(true, 5_000_000_000, 5.0, false, true, false, true, true));
        // exactly the window is inside, one nanosecond more is not; 150 ms exactly is too late, one ns more is not
        assert!(!prestart_due(true, 5_000_000_001, 5.0, false, true, false, true, true));
        assert!(!prestart_due(true, 150_000_000, 5.0, false, true, false, true, true));
        assert!(prestart_due(true, 150_000_001, 5.0, false, true, false, true, true));
        // the lead is clamped to 2..8 s
        assert!(prestart_due(true, 8_000_000_000, 99.0, false, true, false, true, true));
        assert!(!prestart_due(true, 8_000_000_001, 99.0, false, true, false, true, true));
        assert!(prestart_due(true, 2_000_000_000, 0.5, false, true, false, true, true));
        assert!(!prestart_due(true, 2_000_000_001, 0.5, false, true, false, true, true));
        // every other condition blocks it
        assert!(!prestart_due(false, 3_000_000_000, 5.0, false, true, false, true, true));
        assert!(!prestart_due(true, 3_000_000_000, 5.0, true, true, false, true, true));
        assert!(!prestart_due(true, 3_000_000_000, 5.0, false, false, false, true, true));
        assert!(!prestart_due(true, 3_000_000_000, 5.0, false, true, true, true, true));
        assert!(!prestart_due(true, 3_000_000_000, 5.0, false, true, false, false, true));
        assert!(!prestart_due(true, 3_000_000_000, 5.0, false, true, false, true, false));
        let ok = r#"{"op":"prestart_due","crossfade":true,"remaining_ns":3000000000,"lead_s":5.0,"prefired":false,"has_playlist":true,"bg_playing":false,"bg_enabled":true,"bg_autoplay":true}"#;
        assert_eq!(answer_json(ok), r#"{"v":true}"#);
        assert!(answer_json("not json").contains("err"));
        assert!(answer_json(r#"{"op":"nope"}"#).contains("err"));
        assert!(answer_json(r#"{"op":"prestart_due","crossfade":true}"#).contains("err"));
    }

    #[test]
    fn the_duration_floor_and_the_audio_end_cap() {
        // never shorter than the media duration; None stays None; no audio length means no change
        assert_eq!(effective_duration_ns(Some(234_250_000_000), 256.76), Some(256_760_000_000));
        assert_eq!(effective_duration_ns(Some(300_000_000_000), 256.76), Some(300_000_000_000));
        assert_eq!(effective_duration_ns(Some(256_760_000_000), 256.76), Some(256_760_000_000));
        assert_eq!(effective_duration_ns(None, 256.76), None);
        assert_eq!(effective_duration_ns(Some(10), 0.0), Some(10));
        assert_eq!(effective_duration_ns(Some(10), -3.0), Some(10));
        // the audio end: the trailing silence is credited up to 8 s
        assert_eq!(audio_end_s(200.0, 3.0, false), Some(197.0));
        assert_eq!(audio_end_s(200.0, 8.0, false), Some(192.0));
        assert_eq!(audio_end_s(200.0, 20.0, false), Some(192.0));
        assert_eq!(audio_end_s(200.0, 0.0, false), None);
        assert_eq!(audio_end_s(200.0, 0.0, true), Some(200.0));
        assert_eq!(audio_end_s(0.0, 0.0, true), None);
        assert_eq!(audio_end_s(5.0, 20.0, false), Some(0.0));
        assert_eq!(audio_end_s(200.0, -4.0, false), None);
        // through the JSON answers
        assert_eq!(answer_json(r#"{"op":"effective_duration","dur_ns":234250000000,"audio_s":256.76}"#), r#"{"v":256760000000}"#);
        assert_eq!(answer_json(r#"{"op":"effective_duration","dur_ns":null,"audio_s":256.76}"#), r#"{"v":null}"#);
        assert_eq!(answer_json(r#"{"op":"audio_end","duration":200.0,"trailing":20.0,"runs_to_end":false}"#), r#"{"v":192.0}"#);
        assert_eq!(answer_json(r#"{"op":"audio_end","duration":200.0,"trailing":0.0,"runs_to_end":false}"#), r#"{"v":null}"#);
        assert!(answer_json(r#"{"op":"audio_end","duration":200.0}"#).contains("err"));
    }

    #[test]
    fn the_verified_end_gate_the_lyric_cue_and_the_visual_trust() {
        assert!(verified_end_allowed(false, true, false, true, false, true, true));
        for i in 0..7 {
            let mut f = [false, true, false, true, false, true, true];
            f[i] = !f[i];
            assert!(!verified_end_allowed(f[0], f[1], f[2], f[3], f[4], f[5], f[6]), "flag {i}");
        }
        // the lyric cue: past the cue by the delay with enough left; each condition alone blocks it; the boundaries are inclusive
        assert!(lyric_cue_ready(true, true, Some(100.0), 3.0, 4.0, 103.0, 4.0));
        assert!(!lyric_cue_ready(true, true, Some(100.0), 3.0, 4.0, 102.999, 4.0));
        assert!(!lyric_cue_ready(true, true, Some(100.0), 3.0, 4.0, 103.0, 3.999));
        assert!(!lyric_cue_ready(false, true, Some(100.0), 3.0, 4.0, 200.0, 40.0));
        assert!(!lyric_cue_ready(true, false, Some(100.0), 3.0, 4.0, 200.0, 40.0));
        assert!(!lyric_cue_ready(true, true, None, 3.0, 4.0, 200.0, 40.0));
        // a visual end is trusted only when safe, found, and at least 0.85 sure
        assert!(visual_end_trusted(true, Some(10.0), 0.85));
        assert!(!visual_end_trusted(true, Some(10.0), 0.8499));
        assert!(!visual_end_trusted(false, Some(10.0), 0.99));
        assert!(!visual_end_trusted(true, None, 0.99));
        // through the JSON answers
        assert_eq!(answer_json(r#"{"op":"verified_end_allowed","auto_advance":false,"crossfade":true,"prefired":false,"has_playlist":true,"bg_playing":false,"bg_enabled":true,"bg_autoplay":true}"#), r#"{"v":true}"#);
        assert!(answer_json(r#"{"op":"verified_end_allowed","auto_advance":false}"#).contains("err"));
        assert_eq!(answer_json(r#"{"op":"lyric_cue_ready","enabled":true,"cdg_mode":true,"cue":100.0,"delay":3.0,"need":4.0,"elapsed":103.0,"remain":4.0}"#), r#"{"v":true}"#);
        assert_eq!(answer_json(r#"{"op":"lyric_cue_ready","enabled":true,"cdg_mode":true,"cue":null,"delay":3.0,"need":4.0,"elapsed":103.0,"remain":4.0}"#), r#"{"v":false}"#);
        assert_eq!(answer_json(r#"{"op":"visual_end_trusted","safe":true,"visual_end":12.5,"confidence":0.9}"#), r#"{"v":true}"#);
        assert_eq!(answer_json(r#"{"op":"visual_end_trusted","safe":true,"visual_end":null,"confidence":0.9}"#), r#"{"v":false}"#);
        assert!(answer_json(r#"{"op":"visual_end_trusted","safe":true}"#).contains("err"));
    }

    #[test]
    fn the_end_of_file_and_stall_detectors() {
        // two silent near-end ticks end the song; audio or distance resets the guard
        assert_eq!(eos_step(0, true, false), (1, false));
        assert_eq!(eos_step(1, true, false), (0, true));
        assert_eq!(eos_step(1, true, true), (0, false));
        assert_eq!(eos_step(1, false, false), (0, false));
        // the stall detector: movement, a pause or audio clears it; 20 still ticks end the song
        assert_eq!(stall_step(None, 5, 1000, false, false, true, false), (Some(1000), 0, false));
        assert_eq!(stall_step(Some(1000), 0, 1000 + PROGRESS_NS, false, false, true, false), (Some(1000 + PROGRESS_NS), 0, false));
        assert_eq!(stall_step(Some(1000), 0, 1000 + PROGRESS_NS - 1, false, false, true, false), (Some(1000 + PROGRESS_NS - 1), 1, false));
        assert_eq!(stall_step(Some(1000), 7, 1000, true, false, true, false), (Some(1000), 0, false));
        assert_eq!(stall_step(Some(1000), 7, 1000, false, true, true, false), (Some(1000), 0, false));
        assert_eq!(stall_step(Some(1000), 7, 1000, false, false, false, false), (Some(1000), 0, false));
        assert_eq!(stall_step(Some(0), 7, 0, false, false, true, false), (Some(0), 0, false));
        assert_eq!(stall_step(Some(1000), 7, 1000, false, false, true, true), (Some(1000), 0, false));
        assert_eq!(stall_step(Some(1000), STALL_TICKS - 2, 1000, false, false, true, false), (Some(1000), STALL_TICKS - 1, false));
        assert_eq!(stall_step(Some(1000), STALL_TICKS - 1, 1000, false, false, true, false), (Some(1000), 0, true));
        // through the JSON answers
        assert_eq!(answer_json(r#"{"op":"eos_step","guard":1,"near_end":true,"audio_live":false}"#), r#"{"v":{"fire":true,"guard":0}}"#);
        assert_eq!(answer_json(r#"{"op":"stall_step","last_pos":null,"ticks":0,"pos":5,"paused":false,"audio_live":false,"karaoke_playing":true,"near_end":false}"#), r#"{"v":{"fire":false,"last_pos":5,"ticks":0}}"#);
        assert!(answer_json(r#"{"op":"stall_step","pos":5}"#).contains("err"));
    }

    #[test]
    fn the_overlap_window_the_cleared_tail_and_the_reached_visual_end() {
        // overlap: inside [audio_end - overlap, audio_end), needs overlap > 0 and the verified-tail setting
        assert!(overlap_window(2.0, true, 100.0, 98.0));
        assert!(!overlap_window(2.0, true, 100.0, 97.999));
        assert!(overlap_window(2.0, true, 100.0, 99.999));
        assert!(!overlap_window(2.0, true, 100.0, 100.0));
        assert!(!overlap_window(0.0, true, 100.0, 99.0));
        assert!(!overlap_window(2.0, false, 100.0, 99.0));
        // the tail: past the hold, and the meter (when there is one) quiet; the boundaries are inclusive on the "cleared" side
        assert_eq!(silence_accum(1.0, 0.5, None, -38.0), 1.5);
        assert_eq!(silence_accum(1.0, 0.5, Some(-38.0), -38.0), 1.5);
        assert_eq!(silence_accum(1.0, 0.5, Some(-37.9), -38.0), 0.0);
        assert_eq!(confident_threshold(2.5, 6.0, 90.0, 90.0, 6.0, 0.7), 0.7);
        assert_eq!(confident_threshold(2.5, 6.1, 90.0, 90.0, 6.0, 0.7), 2.5);
        assert_eq!(confident_threshold(2.5, 5.0, 89.9, 90.0, 6.0, 0.7), 2.5);
        assert_eq!(confident_threshold(0.4, 5.0, 91.0, 90.0, 6.0, 0.1), 0.3);
        assert!(tail_cleared(102.5, 100.0, 2.5, None, -38.0));
        assert!(!tail_cleared(102.4, 100.0, 2.5, None, -38.0));
        assert!(tail_cleared(103.0, 100.0, 2.5, Some(-38.0), -38.0));
        assert!(!tail_cleared(103.0, 100.0, 2.5, Some(-37.9), -38.0));
        assert!(tail_cleared(103.0, 100.0, 2.5, Some(-60.0), -38.0));
        // the visual gate: trusted and reached
        assert!(visual_end_reached(Some(100.0), 0.85, 100.0));
        assert!(!visual_end_reached(Some(100.0), 0.85, 99.999));
        assert!(!visual_end_reached(Some(100.0), 0.8499, 150.0));
        assert!(!visual_end_reached(None, 0.99, 150.0));
        assert_eq!(answer_json(r#"{"op":"overlap_window","overlap_s":2.0,"trim_tail":true,"audio_end":100.0,"elapsed":98.0}"#), r#"{"v":true}"#);
        assert_eq!(answer_json(r#"{"op":"tail_cleared","elapsed":103.0,"audio_end":100.0,"threshold_s":2.5,"db":null,"db_threshold":-38.0}"#), r#"{"v":true}"#);
        assert_eq!(answer_json(r#"{"op":"visual_end_reached","visual_end":null,"confidence":0.9,"elapsed":10.0}"#), r#"{"v":false}"#);
        assert!(answer_json(r#"{"op":"tail_cleared","elapsed":1.0}"#).contains("err"));
    }
}

