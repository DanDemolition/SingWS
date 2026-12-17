import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import song_version_prefs as svp


class VersionPrefs(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.store = svp.VersionPreferences(os.path.join(self.dir.name, "p.json"))
        self.store.set([("Todd Rundgren", "Hello Its Me")], "/lib/KV - Todd Rundgren - Hello Its Me.mp4")

    def tearDown(self):
        self.dir.cleanup()

    def test_typos_and_similar_spellings_find_it_and_variants_do_not(self):
        p = "/lib/KV - Todd Rundgren - Hello Its Me.mp4"
        self.assertEqual(self.store.preferred_path("Todd Rundgren", "Hello It's Me"), p)
        self.assertEqual(self.store.preferred_path("Todd Rundgrin", "Hello Its Me"), p)
        self.assertEqual(self.store.preferred_path("Todd Rundgren", "Hello Its Me (Live)"), "")
        self.assertEqual(self.store.preferred_path("Someone Else", "Another Song"), "")

    def test_persists_rename_follows_and_clear(self):
        self.store.rename_paths({"/lib/KV - Todd Rundgren - Hello Its Me.mp4": "/lib/new.mp4"}, "Todd Rundgren", "Hello It Is Me")
        again = svp.VersionPreferences(self.store.path)
        self.assertEqual(again.preferred_path("Todd Rundgren", "Hello It Is Me"), "/lib/new.mp4")
        self.assertTrue(again.clear("Todd Rundgren", "Hello Its Me"))
        self.assertEqual(again.preferred_path("Todd Rundgren", "Hello Its Me"), "")

    def test_singer_priority_beats_the_song_choice(self):
        matches = [{"path": "/a.mp4", "disc_id": "SC1234"}, {"path": "/b.mp4", "disc_id": "KV5678"}]
        match = lambda m, brand: m["disc_id"].startswith(brand)
        self.assertEqual(svp.choose(matches, "/b.mp4")["path"], "/b.mp4")
        self.assertIsNone(svp.choose(matches, "/b.mp4", "SC", match))
        self.assertEqual(svp.choose(matches, "/b.mp4", "ZZ", match)["path"], "/b.mp4")

    def test_rust_and_python_find_the_same_entry(self):
        if svp._rust() is None:
            self.skipTest("the Rust library is not built")
        entries = [{"path": f"/{i}", "names": [list(n)]} for i, n in enumerate([("Todd Rundgren", "Hello Its Me"), ("The Righteous Brothers", "Unchained Melody"),
                   ("Amy Winehouse", "Valerie"), ("Amy Winehouse", "Valerie (Acoustic)"), ("Smith, John Michael", "3 AM"), ("Abba", "Fire"), ("Matchbox Twenty", "Cryin")])]
        store = svp.VersionPreferences("/nonexistent")
        store._entries = entries
        asked = [("Todd Rundgrin", "Hello It's Me"), ("Rightous Brothers", "Unchained Melody"), ("Amy Winehouse", "Velerie"), ("Winehouse Amy", "Valerie - Acoustic"),
                 ("John Michael Smith", "three am"), ("Ebba", "Fire"), ("Abba", "Fine"), ("matchbox20", "Crying"), ("Nobody", "Nothing"), ("", ""), ("Beyoncé", "Halo")]
        for artist, title in asked:
            rust = store._find(artist, title)
            saved, svp._RUST[:] = list(svp._RUST), [None]
            try:
                python = store._find(artist, title)
            finally:
                svp._RUST[:] = saved
            self.assertIs(rust, python, (artist, title))


class ReplaceTrackOrderTests(unittest.TestCase):
    def test_preferred_versions_are_listed_first(self):
        import tempfile, types
        from tools.queue_event_replay import load_app_module
        app = load_app_module()
        cls = next(c for c in vars(app).values() if isinstance(c, type) and "_order_preferred_first" in vars(c))
        with tempfile.TemporaryDirectory() as d:
            prefs = svp.VersionPreferences(os.path.join(d, "p.json"))
            prefs.set([("Abba", "Fernando")], "/b.zip")
            prefs.set([("Cher", "Believe")], "/d.zip")
            host = types.SimpleNamespace(_version_prefs=lambda: prefs)
            rows = [{"artist": "Abba", "title": "Fernando", "path": "/a.zip"}, {"artist": "Cher", "title": "Believe", "path": "/d.zip"}, {"artist": "Abba", "title": "Fernando", "path": "/b.zip"}]
            ordered, marked = cls._order_preferred_first(host, rows, "Abba", "Fernando")
            self.assertEqual([t["path"] for t in ordered], ["/b.zip", "/d.zip", "/a.zip"])
            self.assertEqual(marked, {"/b.zip", "/d.zip"})


if __name__ == "__main__":
    unittest.main()
