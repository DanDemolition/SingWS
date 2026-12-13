import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))


class SamplerGuard(unittest.TestCase):
    def test_guard_kills_only_the_sampler_script_and_never_raises(self):
        import queue_event_replay as qr
        m = qr.load_app_module()
        calls = []
        m._stop_memory_samplers(lambda args, **kw: calls.append(args))
        if sys.platform == "darwin":
            self.assertEqual(calls, [["/usr/bin/pkill", "-f", "native_memory_sample.sh"]])
        m._stop_memory_samplers(lambda *a, **kw: (_ for _ in ()).throw(OSError()))


if __name__ == "__main__":
    unittest.main()
