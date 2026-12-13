"""The host's preferred version of a song (right-click in the library search: "Choose Preferred Version…").

Order when the app picks a version on its own: the singer's own priority (their request's brand or their saved list) first, then this per-song choice, then the
host's disc priority. A preference is remembered under every spelling it was chosen for, and is also found through the app's typo-tolerant "same song" rule, so
a mistyped request still lands on it. An (Acoustic)/(Live)/... title never borrows the plain song's choice, or the other way round.
"""

from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path

import song_index

_RUST: list = []
_OUT_CAP = 4096


def _rust():
    """The DSP library's preferred-version function, or None (then the Python rule below decides)."""
    if not _RUST:
        fn = None
        try:
            import ctypes
            import songend_drive
            lib = songend_drive._library()
            if lib is not None:
                fn = lib.singws_version_pref_json
                fn.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
                fn.restype = ctypes.c_int64
        except Exception:
            fn = None
        _RUST.append(fn)
    return _RUST[0]


def _ask(request: dict):
    """(index-or-None, True) from Rust, or (None, False) when Rust cannot answer."""
    fn = _rust()
    if fn is None:
        return None, False
    try:
        import ctypes
        out = ctypes.create_string_buffer(_OUT_CAP)
        n = fn(json.dumps(request).encode("utf-8"), out, _OUT_CAP)
        answer = json.loads(out.raw[:n].decode("utf-8")) if n >= 0 else {}
        return (answer["v"], True) if "v" in answer else (None, False)
    except Exception:
        return None, False

_VARIANTS = ("acoustic", "live", "remix", "demo", "unplugged", "instrumental", "radio edit", "extended", "reprise", "cover", "a cappella", "acapella", "stripped",
             "piano version", "duet", "medley", "orchestral", "slowed", "sped up")


def _variant_tags(title: str) -> frozenset:
    text = str(title or "").lower()
    blob = " ".join(re.findall(r"[(\[]([^)\]]*)[)\]]", text) + re.findall(r"\s[-–]\s(.*)$", text))
    return frozenset(w for w in _VARIANTS if re.search(r"\b" + re.escape(w) + r"\b", blob))


def _same_path(a: str, b: str) -> bool:
    return os.path.normcase(os.path.normpath(str(a or ""))) == os.path.normcase(os.path.normpath(str(b or "")))


class VersionPreferences:
    def __init__(self, path, save=None):
        self.path = Path(path)
        self._save = save
        self._lock = threading.RLock()
        self._entries: list | None = None

    def _load(self) -> list:
        if self._entries is None:
            entries = []
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                for e in data.get("songs", []):
                    if isinstance(e, dict) and e.get("path") and e.get("names"):
                        entries.append({"path": str(e["path"]), "names": [[str(a), str(t)] for a, t in e["names"]]})
            except (OSError, ValueError, TypeError, AttributeError):
                pass
            self._entries = entries
        return self._entries

    def _write(self) -> None:
        value = {"songs": self._entries or []}
        if self._save:
            self._save(self.path, value)
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, self.path)

    def _find(self, artist: str, title: str):
        if not str(title or "").strip():
            return None
        answer, ok = _ask({"op": "find", "entries": self._load(), "artist": str(artist or ""), "title": str(title or "")})
        if ok:
            return None if answer is None else self._load()[answer]
        tags = _variant_tags(title)
        key = (song_index.fuzzy_match_key(artist), song_index.fuzzy_match_key(title))
        entries = self._load()
        for e in entries:      # an exact spelling wins over a typo-tolerant one
            for a, t in e["names"]:
                if (song_index.fuzzy_match_key(a), song_index.fuzzy_match_key(t)) == key and _variant_tags(t) == tags:
                    return e
        for e in entries:
            for a, t in e["names"]:
                if _variant_tags(t) == tags and song_index.same_song(artist, title, a, t):
                    return e
        return None

    def preferred_path(self, artist: str, title: str) -> str:
        with self._lock:
            e = self._find(artist, title)
            return e["path"] if e else ""

    def set(self, names, path: str) -> None:
        """Remember `path` for every (artist, title) spelling in `names`."""
        clean = []
        for a, t in names:
            pair = [str(a or "").strip(), str(t or "").strip()]
            if pair[1] and pair not in clean:
                clean.append(pair)
        if not clean or not path:
            return
        with self._lock:
            merged = list(clean)
            for a, t in clean:
                old = self._find(a, t)
                if old:
                    merged += [n for n in old["names"] if n not in merged]
                    self._entries.remove(old)
            self._load().append({"path": str(path), "names": merged})
            self._write()

    def clear(self, artist: str, title: str) -> bool:
        with self._lock:
            removed = False
            while True:
                e = self._find(artist, title)
                if not e:
                    break
                self._entries.remove(e)
                removed = True
            if removed:
                self._write()
            return removed

    def rename_paths(self, rename_map: dict, artist: str = "", title: str = "") -> None:
        """A song file was renamed or its title fixed: keep the choice pointing at it, and remember the corrected spelling too."""
        with self._lock:
            changed = False
            for e in self._load():
                for old, new in (rename_map or {}).items():
                    if _same_path(e["path"], old):
                        e["path"] = str(new)
                        if title and [artist, title] not in e["names"]:
                            e["names"].append([artist, title])
                        changed = True
                        break
            if changed:
                self._write()


def choose(matches: list, preferred_path: str, singer_brand: str = "", brand_matches=None) -> dict | None:
    """The preferred track from `matches`, unless one of them satisfies the singer's own brand; None = let priority decide. Rust decides; the Python
    lines below run only when the library is missing."""
    if not preferred_path:
        return None
    norm = lambda p: os.path.normcase(os.path.normpath(str(p or "")))
    rows = [dict({k: str(v) for k, v in m.items() if isinstance(v, (str, int, float))}, path=norm(m.get("path"))) for m in matches]
    answer, ok = _ask({"op": "choose", "matches": rows, "preferred": norm(preferred_path), "brand": str(singer_brand or "")})
    if ok:
        return None if answer is None else matches[answer]
    if singer_brand and brand_matches is not None and any(brand_matches(m, singer_brand) for m in matches):
        return None
    for m in matches:
        if _same_path(m.get("path"), preferred_path):
            return m
    return None
