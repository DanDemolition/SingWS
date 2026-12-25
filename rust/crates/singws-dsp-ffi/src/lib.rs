//! C ABI over `singws-dsp` (Stage 2 of RUST_MIGRATION_PLAN.md).
//!
//! The point of this crate: `singws_master_dsp_proc` has exactly BASS's `DSPPROC` signature, so Python hands BASS
//! *this function's address* and a pointer to a `Master` as the `user` argument, and the audio thread never runs
//! Python. Configuration (parameters, stream format, reset) arrives from the GUI thread through a tiny side
//! channel that the audio thread only ever `try_lock`s, so neither side can make the other wait.
//!
//! Lifetime rule for the caller: remove the DSP from BASS (`BASS_ChannelRemoveDSP`) before `singws_master_destroy`.
#![deny(unsafe_op_in_unsafe_fn)]

use std::ffi::c_void;
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering::Relaxed};
use std::time::Instant;

use std::ffi::{CString, c_char};
use std::sync::OnceLock;

use singws_dsp::{MasterProcessor, PARAM_COUNT, PARAM_NAMES};

/// Bump when any exported signature or the stats layout changes; the Python wrapper checks it.
pub const ABI_VERSION: u32 = 1;
/// Number of u64 values `singws_master_stats` writes.
pub const STAT_COUNT: usize = 8 + HIST_BUCKETS;
const HIST_BUCKETS: usize = 9;
/// Upper edges (ns) of the per-block processing-time histogram; the last bucket is "slower than all of these".
const HIST_EDGES_NS: [u64; HIST_BUCKETS - 1] = [100_000, 250_000, 500_000, 1_000_000, 2_000_000, 5_000_000, 10_000_000, 25_000_000];
const RESTART_GAP_NS: u64 = 2_000_000_000;

struct Pending {
    params: Option<[f64; PARAM_COUNT]>,
    stream: Option<(f64, usize)>,
    reset: bool,
}

pub struct Master {
    inner: Mutex<MasterProcessor>,
    pending: Mutex<Pending>,
    has_pending: AtomicBool,
    enabled: AtomicBool,
    sample_rate_bits: AtomicU64,
    epoch: Instant,
    gain_db_bits: [AtomicU64; 3],
    // timing counters (see STAT_COUNT)
    blocks: AtomicU64,
    total_ns: AtomicU64,
    max_ns: AtomicU64,
    over_budget: AtomicU64,
    gap_max_ns: AtomicU64,
    gaps_100ms: AtomicU64,
    gaps_500ms: AtomicU64,
    restarts: AtomicU64,
    hist: [AtomicU64; HIST_BUCKETS],
    last_start_ns: AtomicU64,
}

impl Master {
    fn new(sample_rate: f64, channels: usize) -> Self {
        Self {
            inner: Mutex::new(MasterProcessor::new(sample_rate, channels)),
            pending: Mutex::new(Pending { params: None, stream: None, reset: false }),
            has_pending: AtomicBool::new(false),
            enabled: AtomicBool::new(false),
            sample_rate_bits: AtomicU64::new(sample_rate.to_bits()),
            epoch: Instant::now(),
            gain_db_bits: [AtomicU64::new(0f64.to_bits()), AtomicU64::new(0f64.to_bits()), AtomicU64::new(0f64.to_bits())],
            blocks: AtomicU64::new(0),
            total_ns: AtomicU64::new(0),
            max_ns: AtomicU64::new(0),
            over_budget: AtomicU64::new(0),
            gap_max_ns: AtomicU64::new(0),
            gaps_100ms: AtomicU64::new(0),
            gaps_500ms: AtomicU64::new(0),
            restarts: AtomicU64::new(0),
            hist: std::array::from_fn(|_| AtomicU64::new(0)),
            last_start_ns: AtomicU64::new(u64::MAX),
        }
    }

    /// The audio-thread entry. Never blocks: if the processor is momentarily held by another caller the block is
    /// left unprocessed rather than waited for.
    fn run(&self, buf: &mut [f32]) {
        let Ok(mut inner) = self.inner.try_lock() else { return };
        if self.has_pending.swap(false, Relaxed) {
            match self.pending.try_lock() {
                Ok(mut p) => {
                    if let Some(v) = p.params.take() {
                        inner.set_params(&v);
                    }
                    if let Some((sr, ch)) = p.stream.take() {
                        inner.configure_stream(sr, ch);
                    }
                    if p.reset {
                        p.reset = false;
                        inner.reset_state();
                    }
                }
                Err(_) => self.has_pending.store(true, Relaxed),
            }
        }
        if !self.enabled.load(Relaxed) {
            return;
        }
        let start = Instant::now();
        inner.process_interleaved(buf);
        let end = Instant::now();
        let gr = inner.gain_reduction_db();
        drop(inner);
        for (slot, v) in self.gain_db_bits.iter().zip(gr) {
            slot.store(v.to_bits(), Relaxed);
        }
        self.record(start, end, buf.len());
    }

    fn record(&self, start: Instant, end: Instant, floats: usize) {
        let dur = end.duration_since(start).as_nanos() as u64;
        self.blocks.fetch_add(1, Relaxed);
        self.total_ns.fetch_add(dur, Relaxed);
        self.max_ns.fetch_max(dur, Relaxed);
        let rate = f64::from_bits(self.sample_rate_bits.load(Relaxed)).max(1.0);
        // Interleaved stereo assumed for the budget: a block is `floats / 2` frames long.
        let block_ns = (floats as f64 / 2.0 / rate * 1e9) as u64;
        if block_ns > 0 && dur * 2 > block_ns {
            self.over_budget.fetch_add(1, Relaxed);
        }
        let idx = HIST_EDGES_NS.iter().position(|&e| dur <= e).unwrap_or(HIST_BUCKETS - 1);
        self.hist[idx].fetch_add(1, Relaxed);
        let now = start.duration_since(self.epoch).as_nanos() as u64;
        let prev = self.last_start_ns.swap(now, Relaxed);
        if prev != u64::MAX {
            let gap = now.saturating_sub(prev);
            if gap > RESTART_GAP_NS {
                self.restarts.fetch_add(1, Relaxed);
            } else {
                self.gap_max_ns.fetch_max(gap, Relaxed);
                if gap > 100_000_000 {
                    self.gaps_100ms.fetch_add(1, Relaxed);
                }
                if gap > 500_000_000 {
                    self.gaps_500ms.fetch_add(1, Relaxed);
                }
            }
        }
    }
}

#[unsafe(no_mangle)]
pub extern "C" fn singws_dsp_abi_version() -> u32 {
    ABI_VERSION
}

#[unsafe(no_mangle)]
pub extern "C" fn singws_master_param_count() -> u32 {
    PARAM_COUNT as u32
}

/// Comma-separated parameter names in the order `singws_master_set_params` expects, so the caller can check
/// them against `DEFAULT_PARAMS` and refuse to run on a mismatch. The pointer is valid for the life of the library.
#[unsafe(no_mangle)]
pub extern "C" fn singws_master_param_names() -> *const c_char {
    static NAMES: OnceLock<CString> = OnceLock::new();
    NAMES.get_or_init(|| CString::new(PARAM_NAMES.join(",")).unwrap_or_default()).as_ptr()
}

#[unsafe(no_mangle)]
pub extern "C" fn singws_master_stat_count() -> u32 {
    STAT_COUNT as u32
}

#[unsafe(no_mangle)]
pub extern "C" fn singws_master_create(sample_rate: f64, channels: u32) -> *mut c_void {
    catch_unwind(|| Box::into_raw(Box::new(Master::new(sample_rate, channels as usize))) as *mut c_void)
        .unwrap_or(std::ptr::null_mut())
}

/// # Safety
/// `h` must come from `singws_master_create`, must not be used afterwards, and no audio thread may still be inside the callback.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_master_destroy(h: *mut c_void) {
    if !h.is_null() {
        drop(unsafe { Box::from_raw(h as *mut Master) });
    }
}

fn master<'a>(h: *mut c_void) -> Option<&'a Master> {
    if h.is_null() { None } else { Some(unsafe { &*(h as *const Master) }) }
}

/// Replace all parameters (in `DEFAULT_PARAMS` order). Returns 0 on success, -1 on a bad pointer or count.
///
/// # Safety
/// `values` must point to `count` readable f64s.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_master_set_params(h: *mut c_void, values: *const f64, count: u32) -> i32 {
    let (Some(m), false) = (master(h), values.is_null()) else { return -1 };
    if count as usize != PARAM_COUNT {
        return -1;
    }
    let mut arr = [0.0f64; PARAM_COUNT];
    arr.copy_from_slice(unsafe { std::slice::from_raw_parts(values, PARAM_COUNT) });
    let Ok(mut p) = m.pending.lock() else { return -1 };
    p.params = Some(arr);
    m.has_pending.store(true, Relaxed);
    0
}

#[unsafe(no_mangle)]
pub extern "C" fn singws_master_set_enabled(h: *mut c_void, enabled: i32) {
    if let Some(m) = master(h) {
        m.enabled.store(enabled != 0, Relaxed);
    }
}

#[unsafe(no_mangle)]
pub extern "C" fn singws_master_configure(h: *mut c_void, sample_rate: f64, channels: u32) {
    if let Some(m) = master(h) {
        m.sample_rate_bits.store(sample_rate.to_bits(), Relaxed);
        if let Ok(mut p) = m.pending.lock() {
            p.stream = Some((sample_rate, channels as usize));
            m.has_pending.store(true, Relaxed);
        }
    }
}

#[unsafe(no_mangle)]
pub extern "C" fn singws_master_reset(h: *mut c_void) {
    if let Some(m) = master(h) {
        if let Ok(mut p) = m.pending.lock() {
            p.reset = true;
            m.has_pending.store(true, Relaxed);
        }
    }
}

/// Process `floats` interleaved f32 samples in place (tests and the Python fallback; the audio thread uses the DSPPROC below).
///
/// # Safety
/// `buf` must point to `floats` writable f32s.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_master_process_f32(h: *mut c_void, buf: *mut f32, floats: u32) -> i32 {
    let (Some(m), false) = (master(h), buf.is_null()) else { return -1 };
    let slice = unsafe { std::slice::from_raw_parts_mut(buf, floats as usize) };
    match catch_unwind(AssertUnwindSafe(|| m.run(slice))) {
        Ok(()) => 0,
        Err(_) => -2,
    }
}

/// Write gate, compressor and limiter gain (dB) as of the last processed block into `out[3]`.
///
/// # Safety
/// `out` must point to 3 writable f64s.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_master_gain_reduction(h: *mut c_void, out: *mut f64) {
    if let (Some(m), false) = (master(h), out.is_null()) {
        for i in 0..3 {
            unsafe { *out.add(i) = f64::from_bits(m.gain_db_bits[i].load(Relaxed)) };
        }
    }
}

/// Copy the timing counters into `out[STAT_COUNT]` and (if `reset != 0`) zero them. Layout:
/// blocks, total_ns, max_ns, over_budget, gap_max_ns, gaps_over_100ms, gaps_over_500ms, restarts, then the histogram buckets.
///
/// # Safety
/// `out` must point to `STAT_COUNT` writable u64s.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_master_stats(h: *mut c_void, out: *mut u64, reset: i32) {
    let (Some(m), false) = (master(h), out.is_null()) else { return };
    let take = |a: &AtomicU64| if reset != 0 { a.swap(0, Relaxed) } else { a.load(Relaxed) };
    let mut values = [0u64; STAT_COUNT];
    values[0] = take(&m.blocks);
    values[1] = take(&m.total_ns);
    values[2] = take(&m.max_ns);
    values[3] = take(&m.over_budget);
    values[4] = take(&m.gap_max_ns);
    values[5] = take(&m.gaps_100ms);
    values[6] = take(&m.gaps_500ms);
    values[7] = take(&m.restarts);
    for (i, slot) in m.hist.iter().enumerate() {
        values[8 + i] = take(slot);
    }
    unsafe { std::ptr::copy_nonoverlapping(values.as_ptr(), out, STAT_COUNT) };
}

/// BASS `DSPPROC`: `void CALLBACK (HDSP handle, DWORD channel, void *buffer, DWORD length, void *user)`.
/// `user` is the pointer from `singws_master_create`; `length` is in bytes of interleaved f32.
///
/// # Safety
/// Called by BASS on its audio thread with a valid buffer and the `user` pointer given to `BASS_ChannelSetDSP`.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_master_dsp_proc(_handle: u32, _channel: u32, buffer: *mut c_void, length: u32, user: *mut c_void) {
    if buffer.is_null() || length == 0 {
        return;
    }
    let Some(m) = master(user) else { return };
    let floats = (length / 4) as usize;
    let slice = unsafe { std::slice::from_raw_parts_mut(buffer as *mut f32, floats) };
    // A panic must never unwind into BASS's thread.
    let _ = catch_unwind(AssertUnwindSafe(|| m.run(slice)));
}

/// Stage D4 shadow hook: what `requests` would put on the wire for one call. `request` is a JSON object `{method, url, params?, data?, json?}`;
/// the output is `{ok, method, url, body, content_type, content_length}` or `{ok:false, error}`. PURE COMPUTATION: the `singws-wire` crate has no
/// networking code or dependency (a test inspects it), so this export cannot send anything. Returns the output length, or a negative code (-1 bad
/// input, -2 output buffer too small, -3 panic). Never panics across the ABI.
///
/// # Safety
/// `request` must be a NUL-terminated string; `out` must be writable for `cap` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_wire_json(request: *const std::os::raw::c_char, out: *mut u8, cap: usize) -> i64 {
    if request.is_null() || out.is_null() {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let q = unsafe { std::ffi::CStr::from_ptr(request) }.to_str().map_err(|_| ())?;
        singws_wire::handle_json(q).map_err(|_| ())
    }));
    match r {
        Err(_) => -3,
        Ok(Err(())) => -1,
        Ok(Ok(json)) => {
            let b = json.as_bytes();
            if b.len() > cap {
                return -2;
            }
            unsafe { std::ptr::copy_nonoverlapping(b.as_ptr(), out, b.len()) };
            b.len() as i64
        }
    }
}

/// Stage D1 shadow hook: the pure settings-store operations (`parse`, `fill_defaults`, `serialize`) as JSON in, JSON out. The file
/// WRITE is deliberately not exported, so nothing in the app can make Rust write a live profile file through this library. Returns the
/// output length, or a negative code (-1 bad input, -2 output buffer too small, -3 panic). Never panics across the ABI.
///
/// # Safety
/// `request` must be a NUL-terminated string; `out` must be writable for `cap` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_settings_json(request: *const std::os::raw::c_char, out: *mut u8, cap: usize) -> i64 {
    if request.is_null() || out.is_null() {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let q = unsafe { std::ffi::CStr::from_ptr(request) }.to_str().map_err(|_| ())?;
        singws_store::settings::settings_bridge(q).map_err(|_| ())
    }));
    match r {
        Err(_) => -3,
        Ok(Err(())) => -1,
        Ok(Ok(json)) => {
            let b = json.as_bytes();
            if b.len() > cap {
                return -2;
            }
            unsafe { std::ptr::copy_nonoverlapping(b.as_ptr(), out, b.len()) };
            b.len() as i64
        }
    }
}

/// Stage D compatibility hook: parse `text` (JSON) and write it back in the Python-compatible `style` (a JSON `Style`), byte for
/// byte as `json.dumps` would. The output is the rewritten document as plain UTF-8. Returns its length, or a negative code (-1 bad
/// input, unsupported value or parse failure; -2 output buffer too small; -3 panic). Never panics across the ABI.
///
/// # Safety
/// `text` and `style` must be NUL-terminated strings; `out` must be writable for `cap` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_store_roundtrip(
    text: *const std::os::raw::c_char,
    style: *const std::os::raw::c_char,
    out: *mut u8,
    cap: usize,
) -> i64 {
    if text.is_null() || style.is_null() || out.is_null() {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let t = unsafe { std::ffi::CStr::from_ptr(text) }.to_str().map_err(|_| ())?;
        let s = unsafe { std::ffi::CStr::from_ptr(style) }.to_str().map_err(|_| ())?;
        singws_store::roundtrip_bridge(t, s).map_err(|_| ())
    }));
    match r {
        Err(_) => -3,
        Ok(Err(())) => -1,
        Ok(Ok(doc)) => {
            let b = doc.as_bytes();
            if b.len() > cap {
                return -2;
            }
            unsafe { std::ptr::copy_nonoverlapping(b.as_ptr(), out, b.len()) };
            b.len() as i64
        }
    }
}

/// Stage C shadow hook: one transition-planning computation. `request` is a JSON object with an `"op"` field
/// (`boundaries`, `fade`, `window`, `crossfade`, `effective_end`); the output is the JSON result. Returns the output length, or a
/// negative code (-1 bad input, -2 output buffer too small, -3 panic). Never panics across the ABI.
///
/// # Safety
/// `request` must be a NUL-terminated string; `out` must be writable for `cap` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_plan_json(request: *const std::os::raw::c_char, out: *mut u8, cap: usize) -> i64 {
    if request.is_null() || out.is_null() {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let q = unsafe { std::ffi::CStr::from_ptr(request) }.to_str().map_err(|_| ())?;
        singws_plan::plan_json(q).map_err(|_| ())
    }));
    match r {
        Err(_) => -3,
        Ok(Err(())) => -1,
        Ok(Ok(json)) => {
            let b = json.as_bytes();
            if b.len() > cap {
                return -2;
            }
            unsafe { std::ptr::copy_nonoverlapping(b.as_ptr(), out, b.len()) };
            b.len() as i64
        }
    }
}

/// Stage A5 shadow hook: the song-start routing decision of `play_next_file`. `request` is a JSON `singws_start::Input`; the output is `{"route":"<name>"}`.
/// Returns the output length, or a negative code (-1 bad input, -2 output buffer too small, -3 panic). Never panics across the ABI.
///
/// # Safety
/// `request` must be a NUL-terminated string; `out` must be writable for `cap` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_start_json(request: *const std::os::raw::c_char, out: *mut u8, cap: usize) -> i64 {
    if request.is_null() || out.is_null() {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let q = unsafe { std::ffi::CStr::from_ptr(request) }.to_str().map_err(|_| ())?;
        singws_start::start_json(q).map_err(|_| ())
    }));
    match r {
        Err(_) => -3,
        Ok(Err(())) => -1,
        Ok(Ok(json)) => {
            let b = json.as_bytes();
            if b.len() > cap {
                return -2;
            }
            unsafe { std::ptr::copy_nonoverlapping(b.as_ptr(), out, b.len()) };
            b.len() as i64
        }
    }
}

/// Stage B shadow hook: the poll-row admission decision. `facts` is a JSON `RowFacts`; the output is
/// `{"admit":"<Admit>","accepts":bool}`. Returns the output length, or a negative code (-1 bad input, -2 output buffer too
/// small, -3 panic). Never panics across the ABI.
///
/// # Safety
/// `facts` must be a NUL-terminated string; `out` must be writable for `cap` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_queue_admit_json(facts: *const std::os::raw::c_char, out: *mut u8, cap: usize) -> i64 {
    if facts.is_null() || out.is_null() {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let f = unsafe { std::ffi::CStr::from_ptr(facts) }.to_str().map_err(|_| ())?;
        singws_queue::admit_json(f).map_err(|_| ())
    }));
    match r {
        Err(_) => -3,
        Ok(Err(())) => -1,
        Ok(Ok(json)) => {
            let b = json.as_bytes();
            if b.len() > cap {
                return -2;
            }
            unsafe { std::ptr::copy_nonoverlapping(b.as_ptr(), out, b.len()) };
            b.len() as i64
        }
    }
}

/// Stage 3 shadow hook: one JSON step of the song-lifecycle machine. Returns the output length, or a negative
/// code (-1 bad input, -2 output buffer too small, -3 panic). Never panics across the ABI.
///
/// # Safety
/// `state`/`event` must be NUL-terminated strings; `out` must be writable for `cap` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_transport_step_json(
    state: *const std::os::raw::c_char,
    event: *const std::os::raw::c_char,
    stop_in_progress: i32,
    out: *mut u8,
    cap: usize,
) -> i64 {
    if state.is_null() || event.is_null() || out.is_null() {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let s = unsafe { std::ffi::CStr::from_ptr(state) }.to_str().map_err(|_| ())?;
        let e = unsafe { std::ffi::CStr::from_ptr(event) }.to_str().map_err(|_| ())?;
        singws_transport::step_json(s, e, stop_in_progress != 0).map_err(|_| ())
    }));
    match r {
        Err(_) => -3,
        Ok(Err(())) => -1,
        Ok(Ok(json)) => {
            let b = json.as_bytes();
            if b.len() > cap {
                return -2;
            }
            unsafe { std::ptr::copy_nonoverlapping(b.as_ptr(), out, b.len()) };
            b.len() as i64
        }
    }
}


/// Phrase / waveform-editor analysis for the app's log-only shadow (`phrase_shadow.py`): `request` is the JSON of one op (`peaks`, `suggest_start`, `tempo`, `loop`, `sections`,
/// `smooth`; see `singws_phrase::answer`), `pcm` the mono f32 samples. The answer JSON goes to `out`; returns its length, -1 for a bad request, -2 when `cap` is too small,
/// -3 for a panic. Same code as the `singws-phrase` tool that tools/phrase_parity.py checks against numpy/scipy.
///
/// # Safety
/// `request` must be a NUL-terminated string, `pcm` readable for `pcm_len` f32 values (may be null when `pcm_len` is 0), `out` writable for `cap` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_phrase_json(request: *const std::os::raw::c_char, pcm: *const f32, pcm_len: usize, out: *mut u8, cap: usize) -> i64 {
    if request.is_null() || out.is_null() || (pcm.is_null() && pcm_len != 0) {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let req = unsafe { std::ffi::CStr::from_ptr(request) }.to_str().map_err(|_| ())?;
        let samples: &[f32] = if pcm_len == 0 { &[] } else { unsafe { std::slice::from_raw_parts(pcm, pcm_len) } };
        singws_phrase::answer_json(req, samples).map_err(|_| ())
    }));
    match r {
        Err(_) => -3,
        Ok(Err(())) => -1,
        Ok(Ok(json)) => {
            let b = json.as_bytes();
            if b.len() > cap {
                return -2;
            }
            unsafe { std::ptr::copy_nonoverlapping(b.as_ptr(), out, b.len()) };
            b.len() as i64
        }
    }
}

/// The KaraFun web player's state machines as live sessions (`singws_karafun_svc::session`): one JSON request in, one JSON answer out. Shadow only for now: the app
/// feeds it the events it saw and compares the actions it answers with what the Python did. Returns the answer's length, -1 for a bad request, -2 when `out` is too
/// small, -3 when it panicked (the panic is caught: it never crosses into Python).
///
/// # Safety
/// `request` must be a NUL-terminated string and `out` writable for `cap` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_kfweb_json(request: *const std::os::raw::c_char, out: *mut u8, cap: usize) -> i64 {
    if request.is_null() || out.is_null() {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let req = unsafe { std::ffi::CStr::from_ptr(request) }.to_str().map_err(|_| ())?;
        let value: serde_json::Value = serde_json::from_str(req).map_err(|_| ())?;
        Ok::<String, ()>(singws_karafun_svc::session::session(&value).to_string())
    }));
    match r {
        Err(_) => -3,
        Ok(Err(())) => -1,
        Ok(Ok(json)) => {
            let b = json.as_bytes();
            if b.len() > cap {
                return -2;
            }
            unsafe { std::ptr::copy_nonoverlapping(b.as_ptr(), out, b.len()) };
            b.len() as i64
        }
    }
}

/// One live song-end question as JSON (`singws_songend::answer_json`): the opt-in drive of the pre-start decision (setting `songend_drive_prestart`, default off).
///
/// # Safety
/// `request` must be a NUL-terminated string and `out` writable for `cap` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_songend_json(request: *const std::os::raw::c_char, out: *mut u8, cap: usize) -> i64 {
    if request.is_null() || out.is_null() {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let req = unsafe { std::ffi::CStr::from_ptr(request) }.to_str().map_err(|_| ())?;
        Ok::<String, ()>(singws_songend::answer_json(req))
    }));
    match r {
        Err(_) => -3,
        Ok(Err(())) => -1,
        Ok(Ok(json)) => {
            let b = json.as_bytes();
            if b.len() > cap {
                return -2;
            }
            unsafe { std::ptr::copy_nonoverlapping(b.as_ptr(), out, b.len()) };
            b.len() as i64
        }
    }
}

/// Durable atomic write of a store file: temp file in the same folder, flush to the drive, rename, flush the folder. 0 = written; anything else = the
/// destination is untouched.
///
/// # Safety
/// `path` must be NUL-terminated and `data` readable for `len` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_store_write(path: *const std::os::raw::c_char, data: *const u8, len: usize, durable: i32) -> i32 {
    if path.is_null() || data.is_null() {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let path = unsafe { std::ffi::CStr::from_ptr(path) }.to_str().map_err(|_| ())?;
        let bytes = unsafe { std::slice::from_raw_parts(data, len) };
        store_write_file(std::path::Path::new(path), bytes, durable != 0).map_err(|_| ())
    }));
    match r {
        Ok(Ok(())) => 0,
        _ => -2,
    }
}

fn store_write_file(path: &std::path::Path, bytes: &[u8], durable: bool) -> std::io::Result<()> {
    use std::io::Write;
    use std::os::unix::fs::OpenOptionsExt;
    let dir = path.parent().ok_or(std::io::ErrorKind::InvalidInput)?;
    let name = path.file_name().ok_or(std::io::ErrorKind::InvalidInput)?.to_string_lossy();
    std::fs::create_dir_all(dir)?;
    let nanos = std::time::UNIX_EPOCH.elapsed().map(|d| d.as_nanos()).unwrap_or(0);
    let tmp = dir.join(format!(".{name}.{}.{nanos}.tmp", std::process::id()));
    let result = (|| {
        let mut file = std::fs::OpenOptions::new().write(true).create_new(true).mode(0o600).open(&tmp)?;
        file.write_all(bytes)?;
        if durable {
            file.sync_all()?; // F_FULLFSYNC on macOS
        }
        std::fs::rename(&tmp, path)?;
        if durable {
            let _ = std::fs::File::open(dir).and_then(|d| d.sync_all());
        }
        Ok(())
    })();
    if result.is_err() {
        let _ = std::fs::remove_file(&tmp);
    }
    result
}

/// One server request sent by Rust (`singws_http`), certificates from the PEM file at `roots`. Returns a NUL-terminated JSON answer to be released with
/// `singws_http_free`, or null when nothing was sent.
///
/// # Safety
/// Both arguments must be NUL-terminated strings.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_http_send_json(request: *const std::os::raw::c_char, roots: *const std::os::raw::c_char) -> *mut std::os::raw::c_char {
    if request.is_null() || roots.is_null() {
        return std::ptr::null_mut();
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let req = unsafe { std::ffi::CStr::from_ptr(request) }.to_str().ok()?;
        let roots = unsafe { std::ffi::CStr::from_ptr(roots) }.to_str().ok()?;
        http_answer(req, roots)
    }));
    match r {
        Ok(Some(answer)) => std::ffi::CString::new(answer).map(std::ffi::CString::into_raw).unwrap_or(std::ptr::null_mut()),
        _ => std::ptr::null_mut(),
    }
}

fn http_answer(request: &str, roots: &str) -> Option<String> {
    use singws_http::{Client, Gate, HttpError};
    static CLIENT: std::sync::OnceLock<Option<Client>> = std::sync::OnceLock::new();
    let client = CLIENT
        .get_or_init(|| std::fs::read(roots).ok().and_then(|pem| Client::with_roots(std::sync::Arc::new(Gate::default()), &pem).ok()))
        .as_ref()?;
    let v: serde_json::Value = serde_json::from_str(request).ok()?;
    let field = |k: &str| v.get(k).cloned().unwrap_or(serde_json::Value::Null);
    let req = singws_http::Request {
        method: v.get("method")?.as_str()?.to_string(),
        url: v.get("url")?.as_str()?.to_string(),
        params: field("params"),
        data: field("data"),
        json: field("json"),
        timeout: v.get("timeout")?.as_f64()?,
    };
    Some(match client.send(&req) {
        Ok(r) => serde_json::json!({"status": r.status, "url": r.url, "headers": r.headers.into_iter().collect::<std::collections::HashMap<_, _>>(),
            "body": r.body.iter().map(|b| format!("{b:02x}")).collect::<String>()}),
        Err(e) => {
            let kind = match &e {
                HttpError::Connect(_) => "connect",
                HttpError::Timeout(_) => "timeout",
                HttpError::Other(_) => "other",
                HttpError::Decline(_) | HttpError::ShuttingDown => "declined",
            };
            serde_json::json!({"error": kind, "message": e.to_string()})
        }
    }
    .to_string())
}

/// Releases a string from `singws_http_send_json`.
///
/// # Safety
/// `answer` must come from `singws_http_send_json` and not have been freed.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_http_free(answer: *mut std::os::raw::c_char) {
    if !answer.is_null() {
        drop(unsafe { std::ffi::CString::from_raw(answer) });
    }
}

/// The preferred-version rule (`singws_discbrand::version_pref`).
///
/// # Safety
/// `request` must be a NUL-terminated string and `out` writable for `cap` bytes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_version_pref_json(request: *const std::os::raw::c_char, out: *mut u8, cap: usize) -> i64 {
    if request.is_null() || out.is_null() {
        return -1;
    }
    let r = catch_unwind(AssertUnwindSafe(|| {
        let req = unsafe { std::ffi::CStr::from_ptr(request) }.to_str().map_err(|_| ())?;
        Ok::<String, ()>(singws_discbrand::version_pref::answer_json(req))
    }));
    match r {
        Err(_) => -3,
        Ok(Err(())) => -1,
        Ok(Ok(json)) => {
            let b = json.as_bytes();
            if b.len() > cap {
                return -2;
            }
            unsafe { std::ptr::copy_nonoverlapping(b.as_ptr(), out, b.len()) };
            b.len() as i64
        }
    }
}

/// The macOS keep-awake assertion through the platform shim (`singws-mac`): the opt-in replacement of `mac_keep_awake.py`'s PyObjC call (setting `mac_shim_keep_awake`).
/// `op` 1 = begin (`reason` a NUL-terminated string; returns 1 when held), 0 = end (returns 0), 2 = is it held (1/0). Anything else, or a panic: -1.
///
/// # Safety
/// `reason` may be null for ops 0 and 2; for op 1 it must be a NUL-terminated string.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_macshim_keep_awake(op: i32, reason: *const std::os::raw::c_char) -> i32 {
    catch_unwind(AssertUnwindSafe(|| match op {
        1 => {
            let why = if reason.is_null() { "SingWS session".to_string() } else { unsafe { std::ffi::CStr::from_ptr(reason) }.to_string_lossy().into_owned() };
            singws_mac::keep_awake_begin(&why) as i32
        }
        0 => {
            singws_mac::keep_awake_end();
            0
        }
        2 => singws_mac::keep_awake_active() as i32,
        _ => -1,
    }))
    .unwrap_or(-1)
}
// ---- graphic EQ for the fallback player (the music engine has its own) ------------------------------------------

/// A new flat EQ for interleaved stereo. Free with `singws_eq_destroy`.
#[unsafe(no_mangle)]
pub extern "C" fn singws_eq_create(sample_rate: f64) -> *mut Mutex<singws_dsp::eq::StereoEq> {
    if !(sample_rate > 0.0) {
        return std::ptr::null_mut();
    }
    Box::into_raw(Box::new(Mutex::new(singws_dsp::eq::StereoEq::new(sample_rate))))
}

/// # Safety
/// `eq` comes from `singws_eq_create`; `gains` points to 10 floats.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_eq_set_gains(eq: *const Mutex<singws_dsp::eq::StereoEq>, gains: *const f32) {
    let (Some(eq), false) = (unsafe { eq.as_ref() }, gains.is_null()) else { return };
    let gains: [f32; 10] = std::array::from_fn(|i| unsafe { *gains.add(i) });
    if let Ok(mut inner) = eq.lock() {
        inner.set_gains_db(&gains);
    }
}

/// # Safety
/// `eq` comes from `singws_eq_create`; `samples` points to `floats` interleaved stereo samples.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_eq_process_f32(eq: *const Mutex<singws_dsp::eq::StereoEq>, samples: *mut f32, floats: u32) -> i32 {
    let (Some(eq), false) = (unsafe { eq.as_ref() }, samples.is_null()) else { return -1 };
    let buf = unsafe { std::slice::from_raw_parts_mut(samples, floats as usize) };
    match catch_unwind(AssertUnwindSafe(|| eq.lock().map(|mut inner| inner.process(buf)).is_ok())) {
        Ok(true) => 0,
        _ => -1,
    }
}

/// # Safety
/// `eq` comes from `singws_eq_create` and is not used again.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn singws_eq_destroy(eq: *mut Mutex<singws_dsp::eq::StereoEq>) {
    if !eq.is_null() {
        drop(unsafe { Box::from_raw(eq) });
    }
}

