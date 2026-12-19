"""karafun_web.py: choosing / downloading the browser (no network: a fake server and a tiny zip), and the helper's command lines."""
import _test_profile  # noqa: F401  (isolate SINGWS_HOME)
import io
import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import karafun_web


def fake_zip(root: Path, name_ok=True) -> bytes:  # name_ok: True = a program that names itself right, "wrong" = one that does not, False = none
    """A zip shaped like Chrome for Testing's (the app's program file inside chrome-<platform>/)."""
    src = root / "src"
    binary = src / f"chrome-{karafun_web._platform_key()}" / "Google Chrome for Testing.app" / "Contents" / "MacOS" / "Google Chrome for Testing"
    if name_ok:  # True or "wrong"
        binary.parent.mkdir(parents=True)
        binary.write_text("#!/bin/sh\necho Google Chrome for Testing 999.0.1\n" if name_ok is True else "#!/bin/sh\necho Something Else 1.0\n")
        binary.chmod(0o755)
    else:
        (src / "elsewhere").mkdir(parents=True)
        (src / "elsewhere" / "x").write_text("x")
    out = root / "fake.zip"
    subprocess.run(["/usr/bin/ditto", "-c", "-k", "--sequesterRsrc", str(src), str(out)], check=True)
    return out.read_bytes()


class Response(io.BytesIO):
    def __init__(self, data, length=None):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data) if length is None else length)}
    def __enter__(self): return self
    def __exit__(self, *a): self.close()


FAKE_HELPER = """#!/bin/sh
# a stand-in for singws-karafun-display: `installed` looks for a flag file, `get` makes it (and says how it is going)
case "$1" in
  installed) [ -f "$FAKE_FLAG" ] && exit 0 || exit 3 ;;
  get) echo x >> "$FAKE_GETS"
       if [ -n "$FAKE_FAIL" ]; then echo '{"type":"failed","error":"the download did not match its checksum"}'; exit 1; fi
       echo '{"type":"progress","text":"Getting KaraFun player (Chromium, once): 25 of 100 MB"}'
       echo '{"type":"progress","text":"Getting KaraFun player: unpacking"}'
       touch "$FAKE_FLAG"; echo '{"type":"got"}'; exit 0 ;;
esac
exit 1
"""


class BrowserTests(unittest.TestCase):
    """The player runs in singws-karafun-display; Chromium's framework is fetched by it only after the user agreed. Never Chrome."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.helper = self.root / "singws-karafun-display"
        self.helper.write_text(FAKE_HELPER)
        self.helper.chmod(0o755)
        self.flag, self.gets = self.root / "installed.flag", self.root / "gets.log"
        env = mock.patch.dict(os.environ, {"FAKE_FLAG": str(self.flag), "FAKE_GETS": str(self.gets), "SINGWS_KARAFUN_DISPLAY": str(self.helper)})
        env.start(); self.addCleanup(env.stop)

    def gets_run(self):
        return len(self.gets.read_text().split()) if self.gets.exists() else 0

    def test_without_chromium_nothing_downloads_until_the_user_agrees(self):
        with self.assertRaises(karafun_web.BrowserMissing):
            karafun_web.ensure_browser()
        self.assertEqual(self.gets_run(), 0)
        self.assertIsNone(karafun_web.find_browser())

    def test_it_downloads_once_after_consent_says_how_it_goes_and_reuses_it(self):
        seen = []
        got = karafun_web.ensure_browser(seen.append, allow_download=True)
        self.assertEqual(got, self.helper)
        self.assertEqual(seen, ["Getting KaraFun player (Chromium, once): 25 of 100 MB", "Getting KaraFun player: unpacking"])
        self.assertEqual(karafun_web.ensure_browser(), self.helper)
        self.assertEqual(karafun_web.find_browser(), self.helper)
        self.assertEqual(self.gets_run(), 1)

    def test_a_failed_download_says_why_and_installs_nothing(self):
        with mock.patch.dict(os.environ, {"FAKE_FAIL": "1"}):
            with self.assertRaisesRegex(RuntimeError, "did not match its checksum"):
                karafun_web.ensure_browser(allow_download=True)
        self.assertIsNone(karafun_web.find_browser())

    def test_a_missing_display_program_is_said_plainly(self):
        with mock.patch.dict(os.environ, {"SINGWS_KARAFUN_DISPLAY": str(self.root / "nope")}), mock.patch.object(karafun_web, "find_display_helper", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "not found"):
                karafun_web.ensure_browser(allow_download=True)

    def test_no_chrome_or_old_helper_code_is_left(self):
        for gone in ("find_chrome", "downloaded_chrome", "_download_browser", "_cft_binary", "bundled_browser", "find_helper", "browser_root"):
            self.assertFalse(hasattr(karafun_web, gone), gone)


class OutputCommandTests(unittest.TestCase):
    """`output(...)` once failed (a field named `name` collided with command()'s own argument, and the host swallowed the error)."""

    def test_output_sends_the_device_name_as_a_json_line(self):
        web = karafun_web.KaraFunWeb.__new__(karafun_web.KaraFunWeb)
        sent = []
        web.command = lambda name, **fields: sent.append((name, fields))
        web.output("MacBook Pro Speakers (Built-in)")
        web.output("")
        self.assertEqual(sent, [("output", {"device": "MacBook Pro Speakers (Built-in)"}), ("output", {"device": ""})])

    def test_it_really_goes_through_the_command_writer(self):
        import io, json as _json
        web = karafun_web.KaraFunWeb.__new__(karafun_web.KaraFunWeb)
        web._write_lock = karafun_web.threading.Lock()
        buf = io.BytesIO()
        class P:
            stdin = type("S", (), {"write": lambda self, b: buf.write(b), "flush": lambda self: None})()
        web._proc = P()
        web.output("Scarlett 2i2")
        self.assertEqual(_json.loads(buf.getvalue()), {"cmd": "output", "device": "Scarlett 2i2"})


class CommandTests(unittest.TestCase):
    def test_commands_are_json_lines_with_safe_quoting(self):
        written = []
        proc = mock.Mock()
        proc.stdin.write.side_effect = written.append
        k = karafun_web.KaraFunWeb(helper_path="/x/helper")
        k._proc = proc
        k.play(3241559, 'NOFX "Linoleum"\n')
        k.set_key(-2); k.set_tempo(90); k.seek(12.5); k.set_volume(55)
        lines = [json.loads(w.decode()) for w in written]
        self.assertEqual(lines[0], {"cmd": "play", "id": 3241559, "query": 'NOFX "Linoleum"\n'})
        self.assertEqual(lines[1:], [{"cmd": "key", "semitones": -2}, {"cmd": "tempo", "percent": 90}, {"cmd": "seek", "seconds": 12.5}, {"cmd": "volume", "volume": 55.0}])


if __name__ == "__main__":
    unittest.main()


