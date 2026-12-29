import _test_profile  # noqa: F401  (isolate SINGWS_HOME)
import importlib.util
import unittest
from pathlib import Path


def load():
    spec = importlib.util.spec_from_file_location("singws_main_defaults", Path(__file__).with_name("0.2.18.1.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class RustEvidenceDefaultsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load()

    def test_fresh_profiles_get_everything_on_and_the_shell_applying(self):
        d = self.mod.DEFAULTS
        for key in self.mod._RUST_EVIDENCE_FLAGS:
            self.assertIs(d[key], True, key)
        self.assertEqual(d["shell_commands"], "apply")
        self.assertIs(d["transport_shadow"], True)
        self.assertIs(d["transport_drive"], True)
        self.assertIs(d["rust_evidence_defaults_migrated"], False)

    def test_a_saved_profile_with_the_old_values_is_switched_on_once(self):
        saved = {k: False for k in self.mod._RUST_EVIDENCE_FLAGS}
        saved["shell_commands"] = "off"
        self.assertTrue(self.mod._migrate_rust_evidence_defaults(saved))
        for key in self.mod._RUST_EVIDENCE_FLAGS:
            self.assertIs(saved[key], True, key)
        self.assertEqual(saved["shell_commands"], "apply", "off became dry_run and then apply in the same pass")
        self.assertIs(saved["rust_evidence_defaults_migrated"], True)

    def test_the_rust_karafun_engine_is_the_default_and_a_saved_shadow_moves_once(self):
        self.assertEqual(self.mod.DEFAULTS["karafun_web_engine"], "rust")
        self.assertIs(self.mod.DEFAULTS["karafun_web_engine_rust_default_migrated"], False)
        saved = {"karafun_web_engine": "shadow"}
        self.mod._migrate_rust_evidence_defaults(saved)
        self.assertEqual(saved["karafun_web_engine"], "rust")
        self.assertIs(saved["karafun_web_engine_rust_default_migrated"], True)
        saved["karafun_web_engine"] = "shadow"  # chosen again afterwards: kept
        self.mod._migrate_rust_evidence_defaults(saved)
        self.assertEqual(saved["karafun_web_engine"], "shadow")

    def test_a_python_choice_and_a_missing_value_through_the_engine_migration(self):
        off = {"karafun_web_engine": "python"}
        self.mod._migrate_rust_evidence_defaults(off)
        self.assertEqual(off["karafun_web_engine"], "python")
        fresh = {}
        self.mod._migrate_rust_evidence_defaults(fresh)
        self.assertEqual(fresh.get("karafun_web_engine"), "rust")

    def test_the_rust_scan_is_the_default_and_a_saved_shadow_moves_once(self):
        self.assertEqual(self.mod.DEFAULTS["scan_engine"], "rust")
        saved = {"scan_engine": "shadow"}
        self.mod._migrate_rust_evidence_defaults(saved)
        self.assertEqual(saved["scan_engine"], "rust")
        saved["scan_engine"] = "shadow"  # chosen again afterwards: kept
        self.mod._migrate_rust_evidence_defaults(saved)
        self.assertEqual(saved["scan_engine"], "shadow")
        off = {"scan_engine": "python"}
        self.mod._migrate_rust_evidence_defaults(off)
        self.assertEqual(off["scan_engine"], "python")

    def test_a_profile_without_shell_commands_gets_apply(self):
        saved = {}
        self.assertTrue(self.mod._migrate_rust_evidence_defaults(saved))
        self.assertEqual(saved["shell_commands"], "apply")

    def test_after_the_marker_the_operator_choices_are_respected(self):
        saved = {k: False for k in self.mod._RUST_EVIDENCE_FLAGS}
        saved.update({"shell_commands": "off", "rust_evidence_defaults_migrated": True, "waitlist_snapshot_default_on_migrated": True,
                      "karafun_web_engine_rust_default_migrated": True, "scan_engine_rust_default_migrated": True,
                      "shell_commands_apply_default_migrated": True, "songend_gates_default_on_migrated": True,
                      "queue_state_all_on_migrated": True, "rust_testing_defaults_migrated": True})
        before = dict(saved)
        self.assertFalse(self.mod._migrate_rust_evidence_defaults(saved))
        self.assertEqual(saved, before)

    def test_the_waitlist_snapshot_migration_leaves_the_evidence_choices_alone(self):
        saved = {k: False for k in self.mod._RUST_EVIDENCE_FLAGS}
        saved.update({"shell_commands": "off", "rust_evidence_defaults_migrated": True, "waitlist_snapshot": False,
                      "karafun_web_engine_rust_default_migrated": True, "shell_commands_apply_default_migrated": True, "scan_engine_rust_default_migrated": True})
        self.assertTrue(self.mod._migrate_rust_evidence_defaults(saved))      # only the one new one-time step runs
        self.assertIs(saved["waitlist_snapshot"], True)
        self.assertTrue(all(saved[k] is False for k in self.mod._RUST_EVIDENCE_FLAGS), "the operator's evidence choices stay as they were")
        self.assertEqual(saved["shell_commands"], "off")

    def test_apply_is_never_downgraded_and_dry_run_moves_to_apply_once(self):
        for mode in ("apply", " Apply "):
            saved = {"shell_commands": mode}
            self.mod._migrate_rust_evidence_defaults(saved)
            self.assertEqual(saved["shell_commands"], mode)
        saved = {"shell_commands": "dry_run"}
        self.mod._migrate_rust_evidence_defaults(saved)
        self.assertEqual(saved["shell_commands"], "apply")
        self.assertIs(saved["shell_commands_apply_default_migrated"], True)
        saved["shell_commands"] = "dry_run"        # chosen again afterwards: kept
        self.mod._migrate_rust_evidence_defaults(saved)
        self.assertEqual(saved["shell_commands"], "dry_run")
        # a profile that turned the commands off after the first migration keeps them off
        off = {"rust_evidence_defaults_migrated": True, "shell_commands": "off"}
        self.mod._migrate_rust_evidence_defaults(off)
        self.assertEqual(off["shell_commands"], "off")

    def test_the_first_launch_after_the_upgrade_already_has_the_launch_time_flags_on(self):
        import json
        import tempfile

        old = {"store_shadow": False, "wire_shadow": False, "shell_commands": "off", "api_key": "keep-me"}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps(old))
            saved = self.mod.SETTINGS_PATH
            self.mod.SETTINGS_PATH = path
            try:
                app = self.mod.KaraokeApp.__new__(self.mod.KaraokeApp)
                loaded = app.load_settings()
            finally:
                self.mod.SETTINGS_PATH = saved
        self.assertIs(loaded["store_shadow"], True)
        self.assertIs(loaded["wire_shadow"], True)  # read once at launch by _install_wire_shadow(self.settings)
        self.assertEqual(loaded["shell_commands"], "apply")
        self.assertEqual(loaded["api_key"], "keep-me")
        self.assertIs(self.mod._STORE_SHADOW_ON, True)  # read once at launch by the store shadow
        self.assertIs(app._rust_defaults_just_migrated, True)  # so __init__ persists the file and logs the migration

    def test_the_load_path_uses_the_migration(self):
        src = Path(__file__).with_name("0.2.18.1.py").read_text()
        self.assertIn('if _migrate_rust_evidence_defaults(self.settings) or getattr(self, "_rust_defaults_just_migrated", False):', src)
        self.assertIn("_migrate_rust_evidence_defaults(loaded)", src)


    def test_the_queue_state_migration_turns_on_the_waitlist_shadow_and_the_driver_once(self):
        saved = {"queue_state_driver": "dry_run"}
        self.mod._migrate_rust_evidence_defaults(saved)
        self.assertIs(saved["queue_state_shadow_waitlist"], True)
        self.assertEqual(saved["queue_state_driver"], "apply")
        saved.update({"queue_state_driver": "dry_run", "queue_state_shadow_waitlist": False})   # chosen again afterwards: kept
        self.mod._migrate_rust_evidence_defaults(saved)
        self.assertEqual(saved["queue_state_driver"], "dry_run")
        self.assertIs(saved["queue_state_shadow_waitlist"], False)
        off = {"queue_state_driver": "off"}
        self.mod._migrate_rust_evidence_defaults(off)
        self.assertEqual(off["queue_state_driver"], "off")      # an explicit off is never changed


if __name__ == "__main__":
    unittest.main()



class RustTestingDefaultsMigration(unittest.TestCase):
    """2026-12-19: a profile that kept the old analysis_engine "libmpv" or the old 25 s keepalive is moved to today's defaults, once."""

    @classmethod
    def setUpClass(cls):
        cls.mod = load()

    def _done_except_new(self):
        return {"rust_evidence_defaults_migrated": True, "waitlist_snapshot_default_on_migrated": True, "karafun_web_engine_rust_default_migrated": True,
                "shell_commands_apply_default_migrated": True, "songend_gates_default_on_migrated": True, "queue_state_all_on_migrated": True}

    def test_libmpv_and_the_old_keepalive_move_once(self):
        saved = self._done_except_new()
        saved.update({"analysis_engine": "libmpv", "drive_keepalive_seconds": 25})
        self.assertTrue(self.mod._migrate_rust_evidence_defaults(saved))
        self.assertEqual(saved["analysis_engine"], "rust")
        self.assertEqual(saved["drive_keepalive_seconds"], 8)
        saved["analysis_engine"] = "libmpv"          # the operator chooses libmpv again afterwards
        saved["drive_keepalive_seconds"] = 30
        self.assertFalse(self.mod._migrate_rust_evidence_defaults(saved))
        self.assertEqual((saved["analysis_engine"], saved["drive_keepalive_seconds"]), ("libmpv", 30))

    def test_shadow_and_a_short_keepalive_are_left_alone(self):
        saved = self._done_except_new()
        saved.update({"analysis_engine": "shadow", "drive_keepalive_seconds": 5})
        self.assertTrue(self.mod._migrate_rust_evidence_defaults(saved))
        self.assertEqual((saved["analysis_engine"], saved["drive_keepalive_seconds"]), ("shadow", 5))
