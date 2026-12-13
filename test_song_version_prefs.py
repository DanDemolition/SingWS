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
        matches = [{"path": "/a.mp4", "brand": "SC"}, {"path": "/b.mp4", "brand": "KV"}]
        self.assertEqual(svp.choose(matches, "/b.mp4", None)["path"], "/b.mp4")
        self.assertIsNone(svp.choose(matches, "/b.mp4", lambda m: m["brand"] == "SC"))
        self.assertEqual(svp.choose(matches, "/b.mp4", lambda m: m["brand"] == "ZZ")["path"], "/b.mp4")


if __name__ == "__main__":
    unittest.main()
