//! The relay's JSON messages: building and validating what the shell sends, parsing what the app reports. Pure: no sockets, no clocks except where a caller passes `now`.

use serde_json::{Value, json};
use std::sync::atomic::{AtomicU64, Ordering};

static COUNTER: AtomicU64 = AtomicU64::new(0);

/// Sortable unique id: milliseconds since the epoch, a process counter, 4 random bytes. The app applies each id once and the server orders by it.
pub fn new_request_id() -> String {
    use std::io::Read;
    let ms = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_millis()).unwrap_or(0);
    let n = COUNTER.fetch_add(1, Ordering::SeqCst) % 10_000;
    let mut rnd = [0u8; 4];
    let _ = std::fs::File::open("/dev/urandom").and_then(|mut f| f.read_exact(&mut rnd));
    format!("{ms:013}-{n:04}-{}", rnd.iter().map(|b| format!("{b:02x}")).collect::<String>())
}

const TRANSPORT_NO_ARGS: &[&str] = &["play_pause", "skip", "restart", "stop", "key_up", "key_down", "tempo_up", "tempo_down", "bg_play_pause"];
const DIRECTIONS: &[&str] = &["up", "down", "top", "bottom"];

fn text<'a>(args: &'a Value, key: &str) -> Option<&'a str> {
    args.get(key).and_then(Value::as_str).filter(|s| !s.trim().is_empty())
}

/// text of at most `max` characters with no control characters (`required`: not blank)
fn line(args: &Value, key: &str, max: usize, required: bool) -> bool {
    args.get(key).and_then(Value::as_str).is_some_and(|t| t.chars().count() <= max && !t.chars().any(char::is_control) && !(required && t.trim().is_empty()))
}

/// a whole JSON number (7 and 7.0 are NOT the same: only integers) from `lo` to `hi`
fn whole(args: &Value, key: &str, lo: i64, hi: i64) -> bool {
    args.get(key).and_then(Value::as_i64).is_some_and(|v| (lo..=hi).contains(&v))
}

fn number(args: &Value, key: &str) -> Option<f64> {
    args.get(key).and_then(Value::as_f64).filter(|v| v.is_finite())
}

/// The settings the shell may change, with the shape of each value. KEEP IN STEP with `KaraokeApp._SHELL_SETTINGS_SCHEMA` (both are tested against
/// docs/design/settings_set_cases.json). Only keys with no live side effect on a native surface and no secret: never a key, PIN, URL, user or path.
pub const SETTINGS_SCHEMA: &[(&str, SettingKind)] = &[
    ("ticker_custom_enabled", SettingKind::Bool),
    ("ticker_custom_message", SettingKind::Text { max_chars: 200 }),
    ("loudness_scan_holds_for_playback", SettingKind::Bool),
    ("karaoke_auto_advance", SettingKind::Bool),
    ("bg_end_silence_trim_enabled", SettingKind::Bool),
    ("karaoke_bgm_crossfade_enabled", SettingKind::Bool),
    ("end_silence_trim_threshold_sec", SettingKind::Float { min: 0.5, max: 60.0 }),
    ("ui_record_confirm", SettingKind::Bool),
    ("karafun_include_online_search", SettingKind::Bool),
    ("rotation_estimate_include_all_songs", SettingKind::Bool),
    ("rotation_padding_sec", SettingKind::Int { min: 0, max: 600 }),
    ("bg_to_karaoke_gap_sec", SettingKind::Float { min: -3.0, max: 3.0 }),
    ("karaoke_normalize_enabled", SettingKind::Bool),
    ("daw_singer_screen_preview_enabled", SettingKind::Bool),
];

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum SettingKind {
    Bool,
    /// text of at most `max_chars` characters with no control characters (empty clears)
    Text { max_chars: usize },
    /// a finite number from `min` to `max` (whole numbers are fine)
    Float { min: f64, max: f64 },
    /// a whole number from `min` to `max` (a fractional number such as 90.0 is refused, like the app)
    Int { min: i64, max: i64 },
}

fn validate_setting(args: &Value) -> Result<(), String> {
    let key = args.get("key").and_then(Value::as_str).ok_or("key is required")?;
    let Some((_, kind)) = SETTINGS_SCHEMA.iter().find(|(k, _)| *k == key) else {
        return Err(format!("{key} cannot be changed from the shell"));
    };
    let value = args.get("value").ok_or("value is required")?;
    match kind {
        SettingKind::Bool => {
            if !value.is_boolean() {
                return Err(format!("{key} must be true or false"));
            }
        }
        SettingKind::Float { min, max } => {
            if !value.is_number() || !value.as_f64().is_some_and(|v| v.is_finite() && (*min..=*max).contains(&v)) {
                return Err(format!("{key} must be a number from {min} to {max}"));
            }
        }
        SettingKind::Int { min, max } => {
            if !value.as_i64().is_some_and(|v| (*min..=*max).contains(&v)) {
                return Err(format!("{key} must be a whole number from {min} to {max}"));
            }
        }
        SettingKind::Text { max_chars } => {
            let Some(t) = value.as_str() else { return Err(format!("{key} must be text")) };
            if t.chars().count() > *max_chars || t.chars().any(char::is_control) {
                return Err(format!("{key} must be at most {max_chars} characters with no control characters"));
            }
        }
    }
    Ok(())
}

/// Refuse anything the app would reject for its shape, so a bug in the shell can never put a malformed command on the wire.
pub fn validate_command(command: &str, args: &Value) -> Result<(), String> {
    if !(args.is_object() || args.is_null()) {
        return Err("args must be an object".into());
    }
    let need = |ok: bool, what: &str| if ok { Ok(()) } else { Err(format!("{command}: {what}")) };
    match command {
        c if TRANSPORT_NO_ARGS.contains(&c) => Ok(()),
        "set_key" => need(number(args, "value").is_some_and(|v| v.fract() == 0.0 && v.abs() <= 12.0), "value must be a whole number of semitones, -12 to 12"),
        "set_tempo" => need(number(args, "value").is_some_and(|v| (0.25..=4.0).contains(&v) || (25.0..=400.0).contains(&v)), "value must be a ratio 0.25-4.0 or a percent 25-400"),
        "set_bg_volume" | "set_karaoke_volume" => need(number(args, "value").is_some_and(|v| (0.0..=1.0).contains(&v)), "value must be between 0 and 1"),
        "seek_to" => need(number(args, "seconds").is_some_and(|v| v >= 0.0), "seconds must be zero or more"),
        "queue.noop" => Ok(()),
        "queue.move_singer" => {
            need(text(args, "singer_id").is_some(), "singer_id is required")?;
            if args.get("direction").and_then(Value::as_str) == Some("position") {
                return need(args.get("position").and_then(Value::as_u64).is_some_and(|p| p >= 1), "position must be a whole number, 1 or more");
            }
            need(args.get("direction").and_then(Value::as_str).is_some_and(|d| DIRECTIONS.contains(&d)), "direction must be up, down, top or bottom")
        }
        "queue.skip_song" => {
            need(text(args, "entry_id").is_some(), "entry_id is required")?;
            need(args.get("skipped").is_some_and(Value::is_boolean), "skipped must be true or false")
        }
        "queue.mark_top" => need(text(args, "singer_id").is_some(), "singer_id is required"),
        "queue.set_lock" => need(args.get("locked").is_some_and(Value::is_boolean), "locked must be true or false"),
        "queue.clear" | "queue.undo" => Ok(()),
        "queue.move_song" => {
            need(text(args, "entry_id").is_some(), "entry_id is required")?;
            need(args.get("direction").and_then(Value::as_str).is_some_and(|d| DIRECTIONS.contains(&d)), "direction must be up, down, top or bottom")
        }
        "queue.remove_singer" => need(text(args, "singer_id").is_some(), "singer_id is required"),
        "queue.remove_song" => need(text(args, "entry_id").is_some(), "entry_id is required"),
        "queue.add_song" => {
            let singer = args.get("singer").and_then(Value::as_str).map(str::trim).unwrap_or("");
            need(!singer.is_empty() && singer.chars().count() <= 60 && !singer.chars().any(char::is_control), "singer must be a name of 1-60 characters with no control characters")?;
            need(args.get("song_id").and_then(Value::as_u64).is_some_and(|id| id >= 1), "song_id must be a whole number from the library search")?;
            need(args.get("key").is_none_or(|k| k.as_i64().is_some_and(|v| (-4..=4).contains(&v))), "key must be a whole number from -4 to 4")
        }
        "queue.set_song_key" => {
            need(text(args, "entry_id").is_some(), "entry_id is required")?;
            need(args.get("key").and_then(Value::as_i64).is_some_and(|v| (-5..=5).contains(&v)), "key must be a whole number from -5 to 5")
        }
        "queue.set_song_tempo" => {
            need(text(args, "entry_id").is_some(), "entry_id is required")?;
            need(args.get("tempo_percent").and_then(Value::as_i64).is_some_and(|v| (70..=130).contains(&v)), "tempo_percent must be a whole number from 70 to 130")
        }
        "queue.rename_singer" => {
            need(text(args, "singer_id").is_some(), "singer_id is required")?;
            let name = args.get("name").and_then(Value::as_str).map(str::trim).unwrap_or("");
            need(!name.is_empty() && name.chars().count() <= 60 && !name.chars().any(char::is_control), "name must be a name of 1-60 characters with no control characters")
        }
        "queue.set_singer_brand" => {
            need(text(args, "singer_id").is_some(), "singer_id is required")?;
            let brands = args.get("brands").and_then(Value::as_str);
            need(brands.is_some_and(|b| b.chars().count() <= 200 && !b.chars().any(char::is_control)), "brands must be text of at most 200 characters, such as KV, SC, SBI (empty clears)")
        }
        "queue.message_singer" => {
            need(text(args, "singer_id").is_some(), "singer_id is required")?;
            let m = args.get("message").and_then(Value::as_str).map(str::trim).unwrap_or("");
            need(!m.is_empty() && m.chars().count() <= 500 && !m.chars().any(|c| c.is_control() && c != '\n' && c != '\t' && c != '\r'), "message must be 1-500 characters")
        }
        "chat.media" => need(args.get("ref").and_then(Value::as_str).is_some_and(valid_media_ref), "ref must be a picture or GIF reference from the chat"),
        "chat.say" => {
            let channel = args.get("channel").and_then(Value::as_str);
            need(matches!(channel, Some("group" | "host")), "channel must be \"group\" (Everyone) or \"host\" (one singer's Host chat)")?;
            let t = args.get("text").and_then(Value::as_str).map(str::trim).unwrap_or("");
            need(!t.is_empty() && t.chars().count() <= 300 && !t.chars().any(char::is_control), "text must be 1-300 characters with no control characters")?;
            if channel == Some("host") {
                need(line(args, "singer_key", 200, true), "singer_key is required for Host chat")?;
            }
            Ok(())
        }
        "queue.replace_song" => {
            need(text(args, "entry_id").is_some(), "entry_id is required")?;
            need(args.get("song_id").and_then(Value::as_u64).is_some_and(|id| id >= 1), "song_id must be a whole number from the library search")
        }
        "settings.set" => validate_setting(args).map_err(|e| format!("{command}: {e}")),
        "waitlist.remove" | "waitlist.restore" | "waitlist.add" => need(args.get("request_id").and_then(Value::as_u64).is_some_and(|id| id >= 1), "request_id must be a whole number, 1 or more"),
        "waitlist.edit" => {
            need(args.get("request_id").and_then(Value::as_u64).is_some_and(|id| id >= 1), "request_id must be a whole number, 1 or more")?;
            need(line(args, "singer", 60, true), "singer must be 1-60 characters with no control characters")?;
            need(line(args, "artist", 100, false), "artist must be at most 100 characters with no control characters")?;
            need(line(args, "title", 100, true), "title must be 1-100 characters with no control characters")?;
            need(whole(args, "key", -12, 12), "key must be a whole number from -12 to 12")?;
            need(whole(args, "tempo", -30, 30), "tempo must be a whole number from -30 to 30")
        }
        "history.delete_song" | "history.queue_song" => {
            need(line(args, "singer_key", 200, true), "singer_key is required")?;
            need(line(args, "song_key", 400, true), "song_key is required")?;
            need(command == "history.delete_song" || line(args, "singer", 60, true), "singer must be a name of 1-60 characters with no control characters")
        }
        "history.edit_song" | "history.add_song" => {
            need(line(args, "singer_key", 200, true), "singer_key is required")?;
            if command == "history.edit_song" {
                need(line(args, "song_key", 400, true), "song_key is required")?;
            }
            need(line(args, "artist", 100, false), "artist must be at most 100 characters with no control characters")?;
            need(line(args, "title", 100, true), "title must be 1-100 characters with no control characters")?;
            need(line(args, "disc_id", 40, false), "disc_id must be at most 40 characters with no control characters")?;
            need(line(args, "song_type", 10, false), "song_type must be at most 10 characters with no control characters")?;
            need(whole(args, "key", -24, 24), "key must be a whole number from -24 to 24")?;
            need(whole(args, "tempo_percent", 50, 200), "tempo_percent must be a whole number from 50 to 200")
        }
        "bg.next" | "bg.previous" | "bg.stop" => Ok(()),
        "bg.play_track" => {
            need(args.get("index").and_then(Value::as_u64).is_some(), "index must be a whole number, 0 or more")?;
            need(text(args, "track").is_some(), "track (the playlist row's file name) is required")
        }
        "eq.set" => {
            need(args.get("target").and_then(Value::as_str).is_some_and(|t| t == "bgm" || t == "karaoke"), "target must be bgm or karaoke")?;
            let ok = args.get("gains").and_then(Value::as_array).is_some_and(|g| g.len() == 10 && g.iter().all(|x| x.is_number() && x.as_f64().is_some_and(|v| v.is_finite() && v.abs() <= 12.0)));
            need(ok, "gains must be ten numbers from -12 to 12")?;
            need(args.get("enabled").is_some_and(Value::is_boolean), "enabled must be true or false")
        }
        "queue.skip_singer" => {
            need(text(args, "singer_id").is_some(), "singer_id is required")?;
            need(args.get("skipped").is_some_and(Value::is_boolean), "skipped must be true or false")
        }
        other => Err(format!("unknown command: {other}")),
    }
}

/// The `command` message the relay forwards to the app. `expect_queue_sig` makes a stale edit refuse itself; `source: shell` lets the app apply its
/// shell-commands switch to transport commands too.
pub fn build_command(user: &str, command: &str, args: &Value, expect_queue_sig: Option<&str>, request_id: &str, sent_at: u64) -> Result<Value, String> {
    validate_command(command, args)?;
    let mut a = match args {
        Value::Object(m) => m.clone(),
        _ => serde_json::Map::new(),
    };
    a.insert("source".into(), json!("shell"));
    if let Some(sig) = expect_queue_sig.filter(|s| !s.is_empty()) {
        if !command.starts_with("queue.") {
            return Err("expect_queue_sig only applies to queue commands".into());
        }
        a.insert("expect_queue_sig".into(), json!(sig));
    }
    Ok(json!({ "type": "command", "user": user, "command": command, "args": Value::Object(a), "request_id": request_id, "sent_at": sent_at }))
}

#[derive(Debug, Clone, PartialEq)]
pub struct StateMsg {
    pub connected: bool,
    pub app_version: String,
    pub queue_sig: Option<String>,
    pub rotation: Value,
    pub playback: Value,
    /// the background-music block, from the state's top-level `bg_*` fields: {playing, volume, index, track}
    pub bg: Value,
    pub updated_at: i64,
}

#[derive(Debug, Clone, PartialEq)]
pub struct SongRow {
    pub entry_id: String,
    pub artist: String,
    pub title: String,
    pub skipped: bool,
}

#[derive(Debug, Clone, PartialEq)]
pub struct SingerRow {
    pub singer_id: String,
    pub name: String,
    pub skipped: bool,
    pub marker: bool,
    pub songs: Vec<SongRow>,
}

#[derive(Debug, Clone, PartialEq)]
pub struct QueueMsg {
    pub queue_sig: String,
    pub singers: Vec<SingerRow>,
    pub rotation_mode: bool,
    pub locked: bool,
    /// What Undo would undo; empty when there is nothing.
    pub undo: String,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Ack {
    pub request_id: String,
    pub ok: bool,
    pub message: String,
}

/// The largest thumbnail address the shell keeps (the app sends at most 60,000).
pub const MEDIA_URI_MAX: usize = 70_000;

/// `photo:<1-12 digits>` or `gif:<1-64 letters, digits, - or _>`: the opaque reference of a chat picture.
pub fn valid_media_ref(r: &str) -> bool {
    match r.split_once(':') {
        Some(("photo", id)) => !id.is_empty() && id.len() <= 12 && id.bytes().all(|c| c.is_ascii_digit()),
        Some(("gif", id)) => !id.is_empty() && id.len() <= 64 && id.bytes().all(|c| c.is_ascii_alphanumeric() || c == b'-' || c == b'_'),
        _ => false,
    }
}

#[derive(Debug, Clone, PartialEq)]
pub enum Incoming {
    Hello { role: String },
    State(StateMsg),
    Queue(QueueMsg),
    Tick { position: f64, duration: f64, remaining: f64, playing: bool },
    Ack(Ack),
    /// relay or app error such as `app_offline`, `bad_token`, `unauthorized`
    Error { request_id: Option<String>, code: String, message: String },
    /// a late outcome the app reports after it already acknowledged a command (a direct message: "sending" first, delivered or failed later)
    Notice { request_id: String, ok: bool, code: String, message: String },
    /// the app's room chat summary (Everyone, Private threads, Host chat); read-only. Anything that is not an object arrives as null.
    Chat(Value),
    /// a thumbnail of one chat picture / GIF the shell asked for (`chat.media`): `uri` is a small JPEG data address, empty while the app is still fetching it
    ChatMedia { media_ref: String, uri: String, pending: bool },
    Other(String),
    NotJson,
}

fn s(v: &Value, k: &str) -> String {
    v.get(k).and_then(Value::as_str).unwrap_or("").to_string()
}

fn b(v: &Value, k: &str) -> bool {
    v.get(k).and_then(Value::as_bool).unwrap_or(false)
}

fn f(v: &Value, k: &str) -> f64 {
    v.get(k).and_then(Value::as_f64).unwrap_or(0.0)
}

/// Parse one relay text frame. Unknown or malformed pieces degrade to defaults; nothing here can panic or fail the connection.
pub fn parse_incoming(text: &str) -> Incoming {
    let Ok(v) = serde_json::from_str::<Value>(text) else { return Incoming::NotJson };
    if !v.is_object() {
        return Incoming::NotJson;
    }
    match v.get("type").and_then(Value::as_str).unwrap_or("") {
        "hello" => Incoming::Hello { role: s(&v, "role") },
        "state" => Incoming::State(StateMsg {
            connected: v.get("connected").and_then(Value::as_bool).unwrap_or(true),
            app_version: s(&v, "app_version"),
            queue_sig: v.get("queue_sig").and_then(Value::as_str).map(str::to_string),
            rotation: v.get("rotation").cloned().unwrap_or(Value::Null),
            playback: v.get("playback").cloned().unwrap_or(Value::Null),
            bg: json!({"playing": v.get("bg_playing"), "volume": v.get("bg_volume"), "index": v.get("bg_index"), "track": v.get("bg_track")}),
            updated_at: v.get("updated_at").and_then(Value::as_i64).unwrap_or(0),
        }),
        "queue" => {
            let singers = v
                .get("singers")
                .and_then(Value::as_array)
                .map(|a| {
                    a.iter()
                        .filter(|x| x.is_object())
                        .map(|x| SingerRow {
                            singer_id: s(x, "singer_id"),
                            name: s(x, "name"),
                            skipped: b(x, "skipped"),
                            marker: b(x, "marker"),
                            songs: x
                                .get("songs")
                                .and_then(Value::as_array)
                                .map(|ss| {
                                    ss.iter()
                                        .filter(|y| y.is_object())
                                        .map(|y| SongRow { entry_id: s(y, "entry_id"), artist: s(y, "artist"), title: s(y, "title"), skipped: b(y, "skipped") })
                                        .collect()
                                })
                                .unwrap_or_default(),
                        })
                        .collect()
                })
                .unwrap_or_default();
            Incoming::Queue(QueueMsg { queue_sig: s(&v, "queue_sig"), singers, rotation_mode: b(&v, "rotation_mode"), locked: b(&v, "locked"), undo: s(&v, "undo") })
        }
        "playback_tick" => Incoming::Tick {
            position: f(&v, "position_seconds"),
            duration: f(&v, "duration_seconds"),
            remaining: f(&v, "remaining_seconds"),
            playing: b(&v, "is_playing"),
        },
        "ack" => Incoming::Ack(Ack { request_id: s(&v, "request_id"), ok: b(&v, "ok"), message: s(&v, "message") }),
        "error" => Incoming::Error {
            request_id: v.get("request_id").and_then(Value::as_str).map(str::to_string),
            code: s(&v, "code"),
            message: s(&v, "message"),
        },
        "chat" => Incoming::Chat(v.get("chat").filter(|c| c.is_object()).cloned().unwrap_or(Value::Null)),
        "chat_media" => {
            let r = s(&v, "ref");
            let uri = s(&v, "uri");
            let good = uri.starts_with("data:image/jpeg;base64,") && uri.len() <= MEDIA_URI_MAX && uri[23..].bytes().all(|c| c.is_ascii_alphanumeric() || c == b'+' || c == b'/' || c == b'=');
            if valid_media_ref(&r) {
                Incoming::ChatMedia { media_ref: r, uri: if good { uri } else { String::new() }, pending: !good }
            } else {
                Incoming::Other("chat_media".to_string())
            }
        }
        "notice" => Incoming::Notice { request_id: s(&v, "request_id"), ok: b(&v, "ok"), code: s(&v, "code"), message: s(&v, "message") },
        other => Incoming::Other(other.to_string()),
    }
}

/// The production relay answers `426 Upgrade Required` to any connection without `app_version` >= 0.3.0.1 (found 2026-10-25: 0.1.0 and
/// non-numeric values are refused, 0.3.0.1 and 1.0.1.5 pass), so the shell sends the app release line whose relay protocol it speaks.
pub const RELAY_APP_VERSION: &str = "1.0.1.5";

/// `ws_url` + the query the web DAW page uses: `role=browser&channel=host&user=&token=`, plus `app_version` for the production relay's gate.
pub fn browser_url(ws_url: &str, user: &str, token: &str) -> String {
    let sep = if ws_url.contains('?') { '&' } else { '?' };
    format!(
        "{ws_url}{sep}role=browser&channel=host&user={}&token={}&app_version={RELAY_APP_VERSION}",
        singws_relay::percent_encode(user),
        singws_relay::percent_encode(token)
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn settings_set_agrees_with_the_shared_case_table() {
        let table: Value = serde_json::from_str(include_str!("../../../../docs/design/settings_set_cases.json")).unwrap();
        let cases = table["cases"].as_array().unwrap();
        assert!(cases.len() > 30);
        for c in cases {
            let ok = c["ok"].as_bool().unwrap();
            assert_eq!(validate_command("settings.set", &c["args"]).is_ok(), ok, "{}", c["args"]);
        }
    }

    #[test]
    fn the_settings_schema_never_holds_a_secret_or_a_surface_setting() {
        for (k, _) in SETTINGS_SCHEMA {
            for bad in ["key", "pin", "token", "password", "secret", "url", "user", "path", "color", "device", "output", "repo", "update"] {
                assert!(!k.contains(bad), "{k} looks like {bad}");
            }
        }
    }

    #[test]
    fn request_ids_are_unique_and_sort_by_creation() {
        let ids: Vec<String> = (0..2000).map(|_| new_request_id()).collect();
        let mut sorted = ids.clone();
        sorted.sort();
        sorted.dedup();
        assert_eq!(sorted.len(), 2000, "no duplicates");
        assert_eq!(ids, {
            let mut s = ids.clone();
            s.sort();
            s
        }, "ids created later never sort earlier");
        assert_eq!(ids[0].len(), 13 + 1 + 4 + 1 + 8);
    }

    #[test]
    fn valid_commands_build_and_carry_the_source_and_signature() {
        let m = build_command("dan", "queue.move_singer", &json!({"singer_id": "a1", "direction": "up"}), Some("abc123"), "rid-1", 1_790_000_000).unwrap();
        assert_eq!(m["type"], "command");
        assert_eq!(m["command"], "queue.move_singer");
        assert_eq!(m["request_id"], "rid-1");
        assert_eq!(m["sent_at"], 1_790_000_000u64);
        assert_eq!(m["args"], json!({"singer_id": "a1", "direction": "up", "source": "shell", "expect_queue_sig": "abc123"}));
        let t = build_command("dan", "play_pause", &json!({}), None, "r", 1).unwrap();
        assert_eq!(t["args"], json!({"source": "shell"}));
        assert!(build_command("dan", "play_pause", &Value::Null, None, "r", 1).is_ok(), "null args are an empty object");
        assert!(build_command("dan", "play_pause", &json!({}), Some("sig"), "r", 1).is_err(), "a signature belongs to queue commands only");
        assert!(build_command("dan", "queue.noop", &json!({}), Some(""), "r", 1).unwrap()["args"].get("expect_queue_sig").is_none(), "an empty signature is not sent");
    }

    #[test]
    fn every_malformed_command_is_refused_before_it_can_be_sent() {
        let bad = [
            ("queue.move_singer", json!({"direction": "up"})),
            ("queue.move_singer", json!({"singer_id": "  ", "direction": "up"})),
            ("queue.move_singer", json!({"singer_id": "a", "direction": "sideways"})),
            ("queue.move_singer", json!({"singer_id": "a"})),
            ("queue.move_song", json!({"direction": "up"})),
            ("queue.move_song", json!({"entry_id": "e", "direction": 3})),
            ("queue.remove_singer", json!({})),
            ("queue.remove_song", json!({"entry_id": ""})),
            ("queue.skip_singer", json!({"singer_id": "a"})),
            ("queue.skip_singer", json!({"skipped": true})),
            ("queue.skip_singer", json!({"singer_id": "", "skipped": true})),
            ("queue.skip_singer", json!({"singer_id": "a", "skipped": "yes"})),
            ("set_key", json!({"value": 1.5})),
            ("set_key", json!({"value": 13})),
            ("set_tempo", json!({"value": 0})),
            ("set_tempo", json!({"value": 1000})),
            ("set_bg_volume", json!({"value": 1.5})),
            ("set_karaoke_volume", json!({"value": -0.1})),
            ("set_karaoke_volume", json!({})),
            ("seek_to", json!({"seconds": -1})),
            ("seek_to", json!({"seconds": "10"})),
            ("queue.add_song", json!({"song_id": 5})),
            ("queue.add_song", json!({"singer": "Dana"})),
            ("queue.add_song", json!({"singer": "  ", "song_id": 5})),
            ("queue.add_song", json!({"singer": "x".repeat(61), "song_id": 5})),
            ("queue.add_song", json!({"singer": "Da\nna", "song_id": 5})),
            ("queue.add_song", json!({"singer": "Dana", "song_id": 0})),
            ("queue.add_song", json!({"singer": "Dana", "song_id": -3})),
            ("queue.add_song", json!({"singer": "Dana", "song_id": 5.5})),
            ("queue.add_song", json!({"singer": "Dana", "song_id": "5"})),
            ("queue.add_song", json!({"singer": "Dana", "song_id": 5, "key": 5})),
            ("queue.add_song", json!({"singer": "Dana", "song_id": 5, "key": -5})),
            ("queue.add_song", json!({"singer": "Dana", "song_id": 5, "key": 1.5})),
            ("queue.add_song", json!({"singer": "Dana", "song_id": 5, "key": "1"})),
            ("queue.set_song_key", json!({"key": 1})),
            ("queue.set_song_key", json!({"entry_id": "e1"})),
            ("queue.set_song_key", json!({"entry_id": "e1", "key": 6})),
            ("queue.set_song_key", json!({"entry_id": "e1", "key": -6})),
            ("queue.set_song_key", json!({"entry_id": "e1", "key": 1.5})),
            ("queue.set_song_key", json!({"entry_id": "e1", "key": "1"})),
            ("queue.set_song_tempo", json!({"tempo_percent": 100})),
            ("queue.set_song_tempo", json!({"entry_id": "e1", "tempo_percent": 69})),
            ("queue.set_song_tempo", json!({"entry_id": "e1", "tempo_percent": 131})),
            ("queue.set_song_tempo", json!({"entry_id": "e1", "tempo_percent": 99.5})),
            ("queue.set_song_tempo", json!({"entry_id": "e1", "tempo_percent": "100"})),
            ("queue.rename_singer", json!({"name": "Dana"})),
            ("queue.rename_singer", json!({"singer_id": "s1"})),
            ("queue.rename_singer", json!({"singer_id": "s1", "name": "  "})),
            ("queue.rename_singer", json!({"singer_id": "s1", "name": "x".repeat(61)})),
            ("queue.rename_singer", json!({"singer_id": "s1", "name": "Da\nna"})),
            ("queue.rename_singer", json!({"singer_id": "s1", "name": 5})),
            ("queue.set_singer_brand", json!({"brands": "KV"})),
            ("queue.set_singer_brand", json!({"singer_id": "s1"})),
            ("queue.set_singer_brand", json!({"singer_id": "s1", "brands": 5})),
            ("queue.set_singer_brand", json!({"singer_id": "s1", "brands": "K\nV"})),
            ("queue.set_singer_brand", json!({"singer_id": "s1", "brands": "x".repeat(201)})),
            ("queue.message_singer", json!({"message": "Hi"})),
            ("queue.message_singer", json!({"singer_id": "s1"})),
            ("queue.message_singer", json!({"singer_id": "s1", "message": "   "})),
            ("queue.message_singer", json!({"singer_id": "s1", "message": "x".repeat(501)})),
            ("queue.message_singer", json!({"singer_id": "s1", "message": "bell\u{7}"})),
            ("queue.message_singer", json!({"singer_id": "s1", "message": 5})),
            ("chat.media", json!({})),
            ("chat.media", json!({"ref": "photo:"})),
            ("chat.media", json!({"ref": "photo:x"})),
            ("chat.media", json!({"ref": "gif:a/b"})),
            ("chat.media", json!({"ref": "file:1"})),
            ("chat.media", json!({"ref": 5})),
            ("chat.say", json!({"text": "hi"})),
            ("chat.say", json!({"channel": "dm", "text": "hi"})),
            ("chat.say", json!({"channel": "GROUP", "text": "hi"})),
            ("chat.say", json!({"channel": "group"})),
            ("chat.say", json!({"channel": "group", "text": "   "})),
            ("chat.say", json!({"channel": "group", "text": 5})),
            ("chat.say", json!({"channel": "group", "text": "x".repeat(301)})),
            ("chat.say", json!({"channel": "group", "text": "two\nlines"})),
            ("chat.say", json!({"channel": "group", "text": "bell\u{7}"})),
            ("chat.say", json!({"channel": "host", "text": "hi"})),
            ("chat.say", json!({"channel": "host", "singer_key": " ", "text": "hi"})),
            ("chat.say", json!({"channel": "host", "singer_key": "a\nb", "text": "hi"})),
            ("chat.say", json!({"channel": "host", "singer_key": "k".repeat(201), "text": "hi"})),
            ("chat.say", json!({"channel": "host", "singer_key": 4, "text": "hi"})),
            ("waitlist.edit", json!({"request_id": 0, "singer": "A", "artist": "", "title": "T", "key": 0, "tempo": 0})),
            ("waitlist.edit", json!({"request_id": 3, "singer": " ", "artist": "", "title": "T", "key": 0, "tempo": 0})),
            ("waitlist.edit", json!({"request_id": 3, "singer": "A", "artist": "", "title": "", "key": 0, "tempo": 0})),
            ("waitlist.edit", json!({"request_id": 3, "singer": "A", "artist": "", "title": "T", "key": 13, "tempo": 0})),
            ("waitlist.edit", json!({"request_id": 3, "singer": "A", "artist": "", "title": "T", "key": 0, "tempo": 31})),
            ("waitlist.edit", json!({"request_id": 3, "singer": "A", "artist": "", "title": "T", "key": 1.0, "tempo": 0})),
            ("waitlist.edit", json!({"request_id": 3, "singer": "A\nB", "artist": "", "title": "T", "key": 0, "tempo": 0})),
            ("waitlist.edit", json!({"request_id": 3, "singer": "A", "artist": "x".repeat(101), "title": "T", "key": 0, "tempo": 0})),
            ("waitlist.edit", json!({"request_id": 3, "singer": "A", "title": "T", "key": 0, "tempo": 0})),
            ("history.edit_song", json!({"singer_key": "ann", "artist": "", "title": "T", "disc_id": "", "song_type": "", "key": 0, "tempo_percent": 100})),
            ("history.edit_song", json!({"singer_key": "ann", "song_key": "k", "artist": "", "title": "", "disc_id": "", "song_type": "", "key": 0, "tempo_percent": 100})),
            ("history.edit_song", json!({"singer_key": "ann", "song_key": "k", "artist": "", "title": "T", "disc_id": "", "song_type": "", "key": 25, "tempo_percent": 100})),
            ("history.edit_song", json!({"singer_key": "ann", "song_key": "k", "artist": "", "title": "T", "disc_id": "", "song_type": "", "key": 0, "tempo_percent": 49})),
            ("history.edit_song", json!({"singer_key": "ann", "song_key": "k", "artist": "", "title": "T", "disc_id": "x".repeat(41), "song_type": "", "key": 0, "tempo_percent": 100})),
            ("history.queue_song", json!({"singer_key": "ann", "song_key": "k", "singer": " "})),
            ("history.delete_song", json!({"singer_key": "ann"})),
            ("history.add_song", json!({"artist": "", "title": "T", "disc_id": "", "song_type": "", "key": 0, "tempo_percent": 100})),
            ("history.add_song", json!({"singer_key": "ann", "artist": "", "title": "T", "disc_id": "", "song_type": "", "key": 0, "tempo_percent": 201})),
            ("history.add_song", json!({"singer_key": "ann", "artist": "", "title": "T", "disc_id": "", "song_type": "ZIPZIPZIPZIP", "key": 0, "tempo_percent": 100})),
            ("waitlist.remove", json!({})),
            ("waitlist.remove", json!({"request_id": 0})),
            ("waitlist.remove", json!({"request_id": -3})),
            ("waitlist.remove", json!({"request_id": "7"})),
            ("waitlist.remove", json!({"request_id": 1.5})),
            ("waitlist.add", json!({})),
            ("waitlist.add", json!({"request_id": 0})),
            ("waitlist.add", json!({"request_id": "3"})),
            ("waitlist.restore", json!({})),
            ("waitlist.restore", json!({"request_id": null})),
            ("waitlist.restore", json!({"request_id": true})),
            ("queue.replace_song", json!({"song_id": 5})),
            ("queue.replace_song", json!({"entry_id": "e1"})),
            ("queue.replace_song", json!({"entry_id": "e1", "song_id": 0})),
            ("queue.replace_song", json!({"entry_id": "e1", "song_id": -2})),
            ("queue.replace_song", json!({"entry_id": "e1", "song_id": 2.5})),
            ("queue.replace_song", json!({"entry_id": "e1", "song_id": "5"})),
            ("bg.play_track", json!({"track": "A.mp3"})),
            ("bg.play_track", json!({"index": -1, "track": "A.mp3"})),
            ("bg.play_track", json!({"index": 1.5, "track": "A.mp3"})),
            ("bg.play_track", json!({"index": "1", "track": "A.mp3"})),
            ("bg.play_track", json!({"index": 0})),
            ("bg.play_track", json!({"index": 0, "track": "  "})),
            ("eq.set", json!({"target": "bgm", "gains": vec![0; 9], "enabled": true})),
            ("eq.set", json!({"target": "bgm", "gains": vec![0; 11], "enabled": true})),
            ("eq.set", json!({"target": "master", "gains": vec![0; 10], "enabled": true})),
            ("eq.set", json!({"gains": vec![0; 10], "enabled": true})),
            ("eq.set", json!({"target": "bgm", "gains": [13, 0, 0, 0, 0, 0, 0, 0, 0, 0], "enabled": true})),
            ("eq.set", json!({"target": "bgm", "gains": [-12.5, 0, 0, 0, 0, 0, 0, 0, 0, 0], "enabled": true})),
            ("eq.set", json!({"target": "bgm", "gains": [true, 0, 0, 0, 0, 0, 0, 0, 0, 0], "enabled": true})),
            ("eq.set", json!({"target": "bgm", "gains": ["1", 0, 0, 0, 0, 0, 0, 0, 0, 0], "enabled": true})),
            ("eq.set", json!({"target": "bgm", "gains": vec![0; 10]})),
            ("eq.set", json!({"target": "bgm", "gains": vec![0; 10], "enabled": 1})),
            ("queue.explode", json!({})),
            ("rm -rf", json!({})),
            ("play_pause", json!([1, 2])),
        ];
        for (c, a) in bad {
            assert!(validate_command(c, &a).is_err(), "{c} {a} must be refused");
        }
        for (c, a) in [
            ("set_key", json!({"value": -12})),
            ("set_key", json!({"value": 3.0})),
            ("set_tempo", json!({"value": 1.1})),
            ("set_tempo", json!({"value": 95})),
            ("set_bg_volume", json!({"value": 0.0})),
            ("set_karaoke_volume", json!({"value": 1})),
            ("seek_to", json!({"seconds": 0})),
            ("queue.skip_singer", json!({"singer_id": "a", "skipped": false})),
            ("bg.next", json!({})),
            ("bg.previous", json!({})),
            ("bg.stop", json!({})),
            ("waitlist.edit", json!({"request_id": 4, "singer": "Ann", "artist": "", "title": "Wonderwall", "key": -12, "tempo": 30})),
            ("waitlist.edit", json!({"request_id": 4, "singer": "x".repeat(60), "artist": "x".repeat(100), "title": "x".repeat(100), "key": 12, "tempo": -30})),
            ("history.edit_song", json!({"singer_key": "ann", "song_key": "oasis|wonderwall", "artist": "Oasis", "title": "Wonderwall", "disc_id": "SC123", "song_type": "cdg", "key": -24, "tempo_percent": 50})),
            ("history.queue_song", json!({"singer_key": "ann", "song_key": "k", "singer": "Bo"})),
            ("history.delete_song", json!({"singer_key": "ann", "song_key": "k"})),
            ("history.add_song", json!({"singer_key": "ann", "artist": "", "title": "T", "disc_id": "", "song_type": "", "key": 24, "tempo_percent": 200})),
            ("waitlist.remove", json!({"request_id": 1})),
            ("waitlist.add", json!({"request_id": 12})),
            ("waitlist.restore", json!({"request_id": 1792000000123u64})),
            ("queue.set_singer_brand", json!({"singer_id": "s1", "brands": ""})),
            ("queue.set_singer_brand", json!({"singer_id": "s1", "brands": "KV, SC, SBI"})),
            ("queue.set_singer_brand", json!({"singer_id": "s1", "brands": "x".repeat(200)})),
            ("queue.message_singer", json!({"singer_id": "s1", "message": "You're up next"})),
            ("queue.message_singer", json!({"singer_id": "s1", "message": "two\nlines"})),
            ("queue.message_singer", json!({"singer_id": "s1", "message": "x".repeat(500)})),
            ("chat.media", json!({"ref": "photo:77"})),
            ("chat.media", json!({"ref": "gif:g-1_X"})),
            ("chat.say", json!({"channel": "group", "text": "Welcome everyone! 🎤"})),
            ("chat.say", json!({"channel": "group", "text": "x".repeat(300)})),
            ("chat.say", json!({"channel": "group", "singer_key": 5, "text": "the key is ignored for Everyone"})),
            ("chat.say", json!({"channel": "host", "singer_key": "ann", "text": "hi Ann"})),
            ("chat.say", json!({"channel": "host", "singer_key": "k".repeat(200), "text": " padded "})),
            ("queue.replace_song", json!({"entry_id": "e1", "song_id": 7})),
            ("queue.set_song_key", json!({"entry_id": "e1", "key": -5})),
            ("queue.set_song_key", json!({"entry_id": "e1", "key": 5})),
            ("queue.set_song_key", json!({"entry_id": "e1", "key": 0})),
            ("queue.set_song_tempo", json!({"entry_id": "e1", "tempo_percent": 70})),
            ("queue.set_song_tempo", json!({"entry_id": "e1", "tempo_percent": 130})),
            ("queue.rename_singer", json!({"singer_id": "s1", "name": "Dana"})),
            ("queue.rename_singer", json!({"singer_id": "s1", "name": "x".repeat(60)})),
            ("bg.play_track", json!({"index": 0, "track": "A.mp3"})),
            ("bg.play_track", json!({"index": 68, "track": "Zara Larsson - Lush Life.flac"})),
            ("eq.set", json!({"target": "bgm", "gains": [5, 4, 3, 1, -1, -1, 1, 3, 4, 5], "enabled": true})),
            ("eq.set", json!({"target": "karaoke", "gains": [12, -12, 0.1, -0.1, 0, 0, 0, 0, 0, 0], "enabled": false})),
            ("queue.add_song", json!({"singer": "Dana", "song_id": 1})),
            ("queue.add_song", json!({"singer": " Amber & Delores ", "song_id": 133158, "key": -4})),
            ("queue.add_song", json!({"singer": "Mom \u{200d}\u{1F469}", "song_id": 7, "key": 4})),
            ("queue.add_song", json!({"singer": "x".repeat(60), "song_id": 9, "key": 0})),
            ("queue.move_song", json!({"entry_id": "local:x", "direction": "bottom"})),
        ] {
            assert!(validate_command(c, &a).is_ok(), "{c} {a} must be accepted");
        }
    }

    #[test]
    fn state_queue_ack_and_error_messages_parse() {
        let st = parse_incoming(r#"{"type":"state","user":"dan","app_version":"1.0.1.4","connected":true,"updated_at":5,"queue_sig":"ab","rotation":{"current":{"singer":"X"}},"playback":{"is_playing":true}}"#);
        match st {
            Incoming::State(s) => {
                assert!(s.connected);
                assert_eq!((s.app_version.as_str(), s.queue_sig.as_deref(), s.updated_at), ("1.0.1.4", Some("ab"), 5));
                assert_eq!(s.rotation["current"]["singer"], "X");
            }
            other => panic!("{other:?}"),
        }
        let q = parse_incoming(r#"{"type":"queue","queue_sig":"zz","singers":[{"singer_id":"a","name":"A","skipped":true,"marker":false,"songs":[{"entry_id":"e1","artist":"X","title":"T","skipped":false},5]},3]}"#);
        match q {
            Incoming::Queue(q) => {
                assert_eq!(q.queue_sig, "zz");
                assert_eq!(q.singers.len(), 1, "non-object singers are dropped");
                assert!(q.singers[0].skipped);
                assert_eq!(q.singers[0].songs, vec![SongRow { entry_id: "e1".into(), artist: "X".into(), title: "T".into(), skipped: false }]);
            }
            other => panic!("{other:?}"),
        }
        assert_eq!(parse_incoming(r#"{"type":"ack","request_id":"r1","ok":false,"message":"stale_view"}"#), Incoming::Ack(Ack { request_id: "r1".into(), ok: false, message: "stale_view".into() }));
        assert_eq!(
            parse_incoming(r#"{"type":"error","request_id":"r2","code":"app_offline","message":"no app connected"}"#),
            Incoming::Error { request_id: Some("r2".into()), code: "app_offline".into(), message: "no app connected".into() }
        );
        assert_eq!(parse_incoming(r#"{"type":"hello","user":"dan","role":"browser"}"#), Incoming::Hello { role: "browser".into() });
        match parse_incoming(r#"{"type":"playback_tick","position_seconds":1.5,"duration_seconds":200,"remaining_seconds":198.5,"is_playing":true}"#) {
            Incoming::Tick { position, duration, remaining, playing } => assert_eq!((position, duration, remaining, playing), (1.5, 200.0, 198.5, true)),
            other => panic!("{other:?}"),
        }
        assert_eq!(parse_incoming(r#"{"type":"novel"}"#), Incoming::Other("novel".into()));
        assert_eq!(parse_incoming(r#"{"no":"type"}"#), Incoming::Other(String::new()));
        for junk in ["", "not json", "[1,2]", "null", "5"] {
            assert_eq!(parse_incoming(junk), Incoming::NotJson, "{junk:?}");
        }
        match parse_incoming(r#"{"type":"state","rotation":{},"playback":{}}"#) {
            Incoming::State(s) => assert!(s.connected, "a state frame that does not say otherwise comes from a live app"),
            other => panic!("{other:?}"),
        }
        // a state with nothing in it is still a state, and a relay "app offline" state says so
        match parse_incoming(r#"{"type":"state","connected":false,"rotation":{},"playback":{}}"#) {
            Incoming::State(s) => assert!(!s.connected),
            other => panic!("{other:?}"),
        }
    }

    #[test]
    fn the_browser_url_encodes_the_user_and_token() {
        assert_eq!(browser_url("ws://h:1/relay", "dan", "a.b-c"), "ws://h:1/relay?role=browser&channel=host&user=dan&token=a.b-c&app_version=1.0.1.5");
        assert_eq!(browser_url("wss://h/relay?x=1", "d an", "t/+="), "wss://h/relay?x=1&role=browser&channel=host&user=d%20an&token=t%2F%2B%3D&app_version=1.0.1.5");
    }
}
