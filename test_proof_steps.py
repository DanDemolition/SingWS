import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import proof_steps as ps

def L(*items):
    return [(t, m) for t, m in items]

SE = lambda op, dis=0: ("SONGEND-DRIVE", f"decision={op} python=1 rust=1 selected=1 owner=python disagreement={dis}")

class ProofSteps(unittest.TestCase):
    def test_songend_waits_then_passes_then_fails(self):
        r = ps.evaluate((L(SE("prestart")), {}, []))
        self.assertEqual(r["songend_timing"][0], "WAITING")
        r = ps.evaluate((L(SE("prestart"), SE("effective_duration"), SE("audio_end")), {}, []))
        self.assertEqual(r["songend_timing"][0], "PASSED")
        r = ps.evaluate((L(SE("prestart"), SE("effective_duration"), SE("audio_end", 1)), {}, []))
        self.assertEqual(r["songend_timing"][0], "FAILED")

    def test_queue_steps(self):
        ok = L(("QUEUE-STATE-SHADOW", "enabled available=1 driver=apply"), ("QUEUE-STATE-SHADOW", "first check clean (3 singers)"))
        self.assertEqual(ps.check_queue_shadow(ok, {}, [])[0], "PASSED")
        self.assertEqual(ps.check_queue_driver(ok, {"queue_state_driver": "apply"}, [])[0], "WAITING")
        self.assertEqual(ps.check_queue_driver(ok + L(("QUEUE-STATE-SHADOW", "driver removed 1 stale request(s) the host had removed")), {"queue_state_driver": "apply"}, [])[0], "PASSED")
        bad = ok + L(("QUEUE-STATE-SHADOW", "MISMATCH waitlist: app=1 rust=2"))
        self.assertEqual(ps.check_queue_shadow(bad, {}, [])[0], "FAILED")

    def test_memory_needs_three_samples(self):
        rows = [["t", "1", "1.2G"], ["t", "2", "1.3G"]]
        self.assertEqual(ps.check_memory([], {}, rows)[0], "WAITING")
        self.assertEqual(ps.check_memory([], {}, rows + [["t", "3", "1.5G"]])[0], "PASSED")

    def test_ledger_flow_and_next(self):
        data = {"steps": {}}
        good = L(SE("prestart"), SE("effective_duration"), SE("audio_end"))
        ps.record(data, ps.evaluate((good, {}, [])), "show 1", "2026-12-10")
        rows, nxt = ps.status_rows(data)
        self.assertEqual(rows[0]["state"], "PASSED"); self.assertEqual(nxt, "songend_rules")
        ps.record(data, ps.evaluate((L(SE("prestart"), SE("effective_duration"), SE("audio_end", 1)), {}, [])), "show 2", "2026-12-11")
        self.assertEqual(ps.status_rows(data)[0][0]["state"], "FAILED")

    def test_parse_and_cli(self):
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "singws_2026-12-10.log")
            open(log, "w").write("[21:00:00] [INFO] [SONGEND-DRIVE] decision=prestart python=1 rust=1 selected=1 owner=python disagreement=0\n")
            led = os.path.join(d, "l.json")
            self.assertEqual(ps.main(["add", log, "--label", "t", "--ledger", led]), 0)
            self.assertEqual(ps.main(["status", "--ledger", led]), 0)

if __name__ == "__main__":
    unittest.main()
