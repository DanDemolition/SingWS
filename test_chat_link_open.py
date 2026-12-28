"""Opening a chat GIF must not wait on macOS (a 6.8 s freeze at the 2026-12-24 show)."""
import _test_profile  # noqa: F401
import unittest
from unittest import mock

from PyQt6.QtCore import QUrl

from test_recent_regressions import load_main_module, make_app


class ChatLinkOpenTest(unittest.TestCase):
    def test_a_gif_opens_in_a_separate_process(self):
        module = load_main_module()
        app = make_app(module)
        app._room_gif_full = {"g1": "https://media.giphy.com/media/g1/giphy.gif"}
        with mock.patch.object(module.sys, "platform", "darwin"), mock.patch.object(module.subprocess, "Popen") as popen, \
                mock.patch.object(module.QDesktopServices, "openUrl") as open_url:
            app._on_room_anchor(QUrl("room://gif/g1"))
        self.assertEqual(popen.call_args.args[0], ["/usr/bin/open", "https://media.giphy.com/media/g1/giphy.gif"])
        open_url.assert_not_called()


if __name__ == "__main__":
    unittest.main()
