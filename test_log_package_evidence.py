import importlib.util, os, sys, unittest, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class EvidenceInPackage(unittest.TestCase):
    def test_crash_reports_and_stall_stacks_are_bundled(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import queue_event_replay as qr
        m = qr.load_app_module()
        logs = m.LOGS_DIR
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "singws_2099-01-01.log").write_text("[21:00:00] [INFO] hello\n")
        (logs / "crash_report_2099-01-01_21-00-00.log").write_text("Empty-traceback probe\n")
        (logs / "singws_stall_stacks.log").write_text("stall dump\n")
        result = m._build_last_show_package()
        names = zipfile.ZipFile(result["package"]).namelist()
        self.assertIn("crash_report_2099-01-01_21-00-00.log", names)
        self.assertIn("singws_stall_stacks.log", names)


if __name__ == "__main__":
    unittest.main()
