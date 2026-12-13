//! The host's preferred version of a song (`song_version_prefs.py`): which saved choice a request refers to (any spelling, the app's typo-tolerant "same song"),
//! and whether it applies — the singer's own priority first, then this choice, then the host's disc priority.

use serde_json::{json, Value};
use singws_dbw::pyval::identity_tokens;

const VARIANTS: [&str; 17] = ["acoustic", "live", "remix", "demo", "unplugged", "instrumental", "radio edit", "extended", "reprise", "cover", "a cappella", "acapella",
    "stripped", "piano version", "duet", "medley", "orchestral"];
const MORE_VARIANTS: [&str; 2] = ["slowed", "sped up"];

fn word_char(c: char) -> bool {
    c.is_alphanumeric() || c == '_'
}

fn has_word(blob: &str, word: &str) -> bool {
    blob.match_indices(word).any(|(i, _)| !blob[..i].chars().next_back().is_some_and(word_char) && !blob[i + word.len()..].chars().next().is_some_and(word_char))
}

/// Variant words in a title's brackets or after a spaced dash.
fn variant_tags(title: &str) -> Vec<&'static str> {
    let text: Vec<char> = title.to_lowercase().chars().collect();
    let mut parts: Vec<String> = Vec::new();
    let mut i = 0;
    while i < text.len() {
        if matches!(text[i], '(' | '[') {
            if let Some(off) = text[i + 1..].iter().position(|c| matches!(c, ')' | ']')) {
                parts.push(text[i + 1..i + 1 + off].iter().collect());
                i += off + 2;
                continue;
            }
        }
        i += 1;
    }
    if let Some(at) = (1..text.len().saturating_sub(1)).find(|&k| matches!(text[k], '-' | '\u{2013}') && text[k - 1].is_whitespace() && text[k + 1].is_whitespace()) {
        parts.push(text[at + 2..].iter().collect());
    }
    let blob = parts.join(" ");
    VARIANTS.iter().chain(MORE_VARIANTS.iter()).copied().filter(|w| has_word(&blob, w)).collect()
}

fn levenshtein(a: &str, b: &str) -> usize {
    let (a, b): (Vec<char>, Vec<char>) = (a.chars().collect(), b.chars().collect());
    let mut prev: Vec<usize> = (0..=b.len()).collect();
    for (i, ca) in a.iter().enumerate() {
        let mut cur = vec![i + 1];
        for (j, cb) in b.iter().enumerate() {
            cur.push((prev[j + 1] + 1).min(cur[j] + 1).min(prev[j] + usize::from(ca != cb)));
        }
        prev = cur;
    }
    prev[b.len()]
}

fn dropped_g(a: &str, b: &str) -> bool {
    (a.ends_with("in") && b.strip_suffix('g') == Some(a)) || (b.ends_with("in") && a.strip_suffix('g') == Some(b))
}

fn tokens_close(a: &str, b: &str, min_len: usize) -> Option<usize> {
    if a == b || dropped_g(a, b) {
        return Some(0);
    }
    let n = a.chars().count().min(b.chars().count());
    if n < min_len {
        return None;
    }
    let maxd = if n >= 9 { 2 } else { 1 };
    Some(levenshtein(a, b)).filter(|d| *d <= maxd)
}

fn phrase_close(a: &[String], b: &[String], min_len: usize) -> bool {
    if a.is_empty() || a.len() != b.len() {
        return false;
    }
    a.iter().zip(b).try_fold(0, |typos, (x, y)| tokens_close(x, y, min_len).map(|d| typos + d)).is_some_and(|t| t <= 2)
}

fn artist_keys(raw: &str) -> Option<Vec<String>> {
    let raw = raw.trim();
    let tokens = identity_tokens(raw).ok()?;
    let mut keys = Vec::new();
    if !tokens.is_empty() {
        keys.push(tokens.concat());
    }
    if let Some((left, right)) = raw.split_once(',') {
        let mut reordered = identity_tokens(right).ok()?;
        reordered.extend(identity_tokens(left).ok()?);
        if !reordered.is_empty() {
            keys.push(reordered.concat());
        }
    } else if tokens.len() == 2 {
        keys.push(format!("{}{}", tokens[1], tokens[0]));
    } else if tokens.len() > 2 {
        keys.push(format!("{}{}", tokens[tokens.len() - 1], tokens[..tokens.len() - 1].concat()));
    }
    Some(keys)
}

fn artist_names_match(a: &str, b: &str) -> Option<bool> {
    let right = artist_keys(b)?;
    Some(artist_keys(a)?.iter().any(|k| right.contains(k)))
}

fn artist_close(a: &str, b: &str) -> Option<bool> {
    if artist_names_match(a, b)? {
        return Some(true);
    }
    let (ta, tb) = (identity_tokens(a).ok()?, identity_tokens(b).ok()?);
    let close = |x: &[String], y: &[String]| {
        if x.is_empty() || x.len() != y.len() {
            false
        } else if x.len() == 1 {
            phrase_close(x, y, 5)
        } else {
            x.iter().zip(y).any(|(p, q)| p == q) && phrase_close(x, y, 4)
        }
    };
    let flip = |v: &[String]| v.iter().rev().cloned().collect::<Vec<_>>();
    Some(close(&ta, &tb) || (ta.len() == 2 && close(&flip(&ta), &tb)) || (tb.len() == 2 && close(&ta, &flip(&tb))))
}

fn same_song(aa: &str, ta: &str, ab: &str, tb: &str) -> Option<bool> {
    let title_same = identity_tokens(ta).ok()?.concat() == identity_tokens(tb).ok()?.concat();
    let artist_same = artist_names_match(aa, ab)?;
    if title_same && artist_same {
        Some(true)
    } else if artist_same {
        Some(phrase_close(&identity_tokens(ta).ok()?, &identity_tokens(tb).ok()?, 5))
    } else if title_same {
        artist_close(aa, ab)
    } else {
        Some(false)
    }
}

/// Index of the saved entry this (artist, title) refers to; an exact spelling wins over a typo-tolerant one. `None` = the text cannot be judged here (decline).
pub fn find(entries: &[Value], artist: &str, title: &str) -> Option<Option<usize>> {
    if title.trim().is_empty() {
        return Some(None);
    }
    let tags = variant_tags(title);
    let key = (identity_tokens(artist).ok()?.concat(), identity_tokens(title).ok()?.concat());
    let names = |e: &Value| -> Vec<(String, String)> {
        e.get("names").and_then(Value::as_array).into_iter().flatten()
            .filter_map(|n| Some((n.get(0)?.as_str()?.to_string(), n.get(1)?.as_str()?.to_string()))).collect()
    };
    for (i, e) in entries.iter().enumerate() {
        for (a, t) in names(e) {
            if identity_tokens(&a).ok()?.concat() == key.0 && identity_tokens(&t).ok()?.concat() == key.1 && variant_tags(&t) == tags {
                return Some(Some(i));
            }
        }
    }
    for (i, e) in entries.iter().enumerate() {
        for (a, t) in names(e) {
            if variant_tags(&t) == tags && same_song(artist, title, &a, &t)? {
                return Some(Some(i));
            }
        }
    }
    Some(None)
}

/// Index of the preferred track in `matches`, unless one of them satisfies the singer's own brand.
pub fn choose(matches: &[Value], preferred: &str, brand: &str) -> Option<Option<usize>> {
    if preferred.is_empty() {
        return Some(None);
    }
    if !brand.is_empty() {
        for m in matches {
            if crate::track_matches_brand(m.as_object()?, brand).ok()? {
                return Some(None);
            }
        }
    }
    Some(matches.iter().position(|m| m.get("path").and_then(Value::as_str) == Some(preferred)))
}

/// `{"op":"find","entries":[..],"artist":..,"title":..}` / `{"op":"choose","matches":[..],"preferred":..,"brand":..}` -> `{"v": index|null}` or `{"err": ..}`.
pub fn answer_json(request: &str) -> String {
    let Ok(req) = serde_json::from_str::<Value>(request) else { return json!({"err": "bad json"}).to_string() };
    let text = |k: &str| req.get(k).and_then(Value::as_str).unwrap_or("");
    let list = |k: &str| req.get(k).and_then(Value::as_array).map(Vec::as_slice).unwrap_or(&[]);
    let out = match text("op") {
        "find" => find(list("entries"), text("artist"), text("title")),
        "choose" => choose(list("matches"), text("preferred"), text("brand")),
        _ => None,
    };
    match out {
        Some(v) => json!({"v": v}).to_string(),
        None => json!({"err": "declined"}).to_string(),
    }
}
