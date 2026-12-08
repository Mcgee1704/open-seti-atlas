import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from atlas import advisor, pipeline
from atlas.compute import queue_operation
from atlas.profile import Profile


class FieldStationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_profile_resolves_models_relative_to_the_file(self):
        profile_path = self.root / "profile.json"
        pipeline.write_json(profile_path, {"rfi": "models/rfi.pt", "duty": 45})
        profile = Profile.load(profile_path)
        command = profile.command("score", self.root)
        self.assertIn(str(self.root / "models/rfi.pt"), command)
        self.assertIn("45", command)
        self.assertEqual(profile.device, "cpu")
        for duty in (True, 0, 101):
            with self.assertRaises(ValueError):
                Profile.parse({"duty": duty}, self.root)

    def test_review_uses_pilot_controls_only_for_pinned_scans(self):
        sources = {key: {"sha256": checksum} for key, checksum in zip(("on", "off"), pipeline.PILOT_SHA256)}
        pipeline.write_json(self.root / "manifest.json", {"units": [{"sources": sources}]})
        self.assertIn("--pilot-controls", Profile().command("review", self.root))
        sources["off"]["sha256"] = "different"
        pipeline.write_json(self.root / "manifest.json", {"units": [{"sources": sources}]})
        self.assertNotIn("--pilot-controls", Profile().command("review", self.root))

    def test_advisor_receives_only_aggregate_data(self):
        pipeline.write_json(self.root / "manifest.json", {"schema": pipeline.SCHEMA, "units": []})
        with patch("atlas.advisor.external", return_value='{"action":"status","reason":"No work is queued."}') as send:
            result = advisor.suggest(self.root, Profile(), "gemini")
        self.assertEqual(result["action"], "status")
        _, prompt, _ = send.call_args.args
        self.assertNotIn(str(self.root), prompt)
        self.assertIn('"complete": 0', prompt)
        with self.assertRaises(ValueError):
            advisor.proposal({"action": "run", "reason": "Queue pending", "args": ["--jobs", "8"]})

    def test_concurrent_queue_action_leaves_independent_stage_available(self):
        pipeline.write_json(self.root / "manifest.json", {})
        with queue_operation(self.root, "run"):
            with self.assertRaisesRegex(ValueError, "already active"):
                with queue_operation(self.root, "run"):
                    self.fail("Duplicate run lock was granted")
            with queue_operation(self.root, "score"):
                pass
        with queue_operation(self.root, "run"):
            pass

    def test_idle_service_handles_an_unavailable_first_interface(self):
        from atlas import idle

        with patch("atlas.idle.read_active", side_effect=[RuntimeError("unavailable"), True]):
            service, path, active = idle.locate()
        self.assertEqual((service, path), idle.SCREENSAVERS[1])
        self.assertIs(active, True)

    def test_idle_worker_pauses_resumes_and_stops_its_process_group(self):
        import signal
        from unittest.mock import Mock, call

        from atlas import idle

        worker = Mock(pid=123)
        worker.poll.return_value = None
        with (patch("atlas.idle.locate", return_value=("example", "/example", False)),
              patch("atlas.idle.read_active", side_effect=[True, False, True]),
              patch("atlas.idle.subprocess.Popen", return_value=worker),
              patch("atlas.idle.time.sleep", side_effect=[None, None, KeyboardInterrupt]),
              patch("atlas.idle.os.killpg") as sent):
            with self.assertRaises(KeyboardInterrupt):
                idle.run(["run", "queue"], 2, 1)
        self.assertEqual(sent.call_args_list, [
            call(123, signal.SIGSTOP), call(123, signal.SIGCONT), call(123, signal.SIGTERM)
        ])
