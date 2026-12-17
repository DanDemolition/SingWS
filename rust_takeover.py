"""Calls where Rust does the work itself and Python is only the fallback: the durable JSON store write and the server request sender.

Both return "not handled" whenever Rust cannot do the job, and the app's Python path then runs unchanged.
"""

from __future__ import annotations

import ctypes
import json

_lib_cache: list = []


def _lib():
    if not _lib_cache:
        lib = None
        try:
            from rust_master_dsp import _candidate_paths
            for path in _candidate_paths():
                if path.exists():
                    lib = ctypes.CDLL(str(path))
                    lib.singws_store_write.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_int32]
                    lib.singws_store_write.restype = ctypes.c_int32
                    lib.singws_http_send_json.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
                    lib.singws_http_send_json.restype = ctypes.c_void_p
                    lib.singws_http_free.argtypes = [ctypes.c_void_p]
                    lib.singws_http_free.restype = None
                    break
        except Exception:
            lib = None
        _lib_cache.append(lib)
    return _lib_cache[0]


def available() -> bool:
    return _lib() is not None


def store_write(path: str, payload: str, durable: bool) -> bool:
    """Temp file, flush, rename, flush the directory, all in Rust. False = nothing was replaced; write it in Python."""
    try:
        lib = _lib()
        if lib is None:
            return False
        data = payload.encode("utf-8")
        return lib.singws_store_write(str(path).encode("utf-8"), data, len(data), int(bool(durable))) == 0
    except Exception:
        return False


_PLAIN_KWARGS = {"url", "params", "data", "json", "timeout"}
_ca_bundle: list = []


def http_send(module, name: str, args: tuple, kwargs: dict):
    """A ``requests.Response`` for a plain get/post sent by Rust, or None when Rust did not send anything (the caller uses requests).
    A network failure raises the matching ``requests`` exception; it is never resent from Python."""
    lib = _lib()
    if lib is None or name not in ("get", "post") or len(args) > 1 or not set(kwargs) <= _PLAIN_KWARGS:
        return None
    url = args[0] if args else kwargs.get("url")
    timeout = kwargs.get("timeout")
    if not isinstance(url, str) or not isinstance(timeout, (int, float)):
        return None
    try:
        request = json.dumps({"method": name.upper(), "url": url, "params": kwargs.get("params"), "data": kwargs.get("data"),
                              "json": kwargs.get("json"), "timeout": float(timeout)}, allow_nan=False).encode("utf-8")
        if not _ca_bundle:
            import certifi
            _ca_bundle.append(certifi.where().encode("utf-8"))
    except Exception:
        return None
    pointer = lib.singws_http_send_json(request, _ca_bundle[0])
    if not pointer:
        return None
    try:
        answer = json.loads(ctypes.string_at(pointer).decode("utf-8"))
    finally:
        lib.singws_http_free(pointer)
    error = answer.get("error")
    if error == "timeout":
        raise module.exceptions.ReadTimeout(answer.get("message", "timed out"))
    if error in ("connect", "other"):
        raise module.exceptions.ConnectionError(answer.get("message", error))
    if error:
        return None  # declined or shutting down: nothing was sent
    response = module.models.Response()
    response.status_code = int(answer["status"])
    response.url = answer["url"]
    response.headers = module.structures.CaseInsensitiveDict(answer["headers"])
    response.encoding = module.utils.get_encoding_from_headers(response.headers)
    response._content = bytes.fromhex(answer["body"])
    response._content_consumed = True
    return response
