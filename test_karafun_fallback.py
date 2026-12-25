"""2026-12-24: a request for an online-songbook song this Mac has no file for plays KaraFun's version instead of waiting for the host."""
import _test_profile  # noqa: F401
import unittest
from unittest import mock

from test_recent_regressions import load_main_module, make_app

REQUEST = {"request_id": 7, "singer": "Bob", "artist": "10CC", "title": "The Things We Do For Love",
           "selected_version": "3484904", "selected_disc_id": "3484904", "provider_track_id": "3484904"}
ROW = {"artist": "10cc", "title": "The Things We Do for Love", "provider_track_id": "kf_55"}


class KaraFunFallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_main_module()

    def resolve(self, rows, **settings):
        app = make_app(self.m)
        app.settings.update(settings)
        app._find_song_for_request = lambda artist, title: []
        app._unmatched_request_sigs = set()
        app._network_circuit_allows = app._network_circuit_failure = app._network_circuit_success = None
        with mock.patch.object(self.m.SongSearchThread, "_karafun_rows", lambda _self, _local: rows):
            return app._prepare_remote_request_add_payload(dict(REQUEST))

    def test_a_missing_song_uses_the_karafun_entry_and_its_id(self):
        payload = self.resolve([ROW])
        self.assertTrue(payload["_ok"])
        self.assertEqual(payload["song_data"][0], "karafun_streaming:kf_55")
        self.assertEqual(payload["track"]["provider_track_id"], "kf_55", "never the songbook number")

    def test_a_near_miss_or_no_entry_stays_with_the_host(self):
        for rows in ([], [dict(ROW, title="The Things We Do for Love (Live)")], [dict(ROW, artist="Someone Else")]):
            self.assertFalse(self.resolve(rows)["_ok"])

    def test_either_switch_off_keeps_the_old_behaviour(self):
        self.assertFalse(self.resolve([ROW], karafun_fallback_for_missing=False)["_ok"])
        self.assertFalse(self.resolve([ROW], karafun_provider_enabled=False)["_ok"])


if __name__ == "__main__":
    unittest.main()
