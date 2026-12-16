import unittest
from studio.compare import timing


class CompareTiming(unittest.TestCase):
    def test_reference_leads_and_shot_tail_is_preserved(self):
        item = {"frames": 120}
        study = {"from_s": 4, "to_s": 6, "anchor_s": 5, "anchor_frame": 12}
        a, b, ref, shot, duration = timing(item, study)
        self.assertEqual((a, b), (3, 7))
        self.assertAlmostEqual(ref + 5 - a, shot + 0.5)
        self.assertAlmostEqual(duration, shot + 5)

    def test_reference_tail_and_zero_boundary(self):
        a, b, ref, shot, duration = timing({"frames": 24}, {"from_s": 0.2, "to_s": 2, "anchor_s": 0.5, "anchor_frame": 12})
        self.assertEqual(a, 0)
        self.assertAlmostEqual(ref + 0.5, shot + 0.5)
        self.assertAlmostEqual(duration, 3)

    def test_invalid_anchor(self):
        with self.assertRaises(ValueError):
            timing({"frames": 24}, {"from_s": 1, "to_s": 2, "anchor_s": 2, "anchor_frame": 0})

class ComparePacket(unittest.TestCase):
    def test_stale_packet_never_renders_or_edits_review(self):
        from pathlib import Path
        from unittest import mock
        from studio.compare import compare
        packet = {"inputs": {"items": {"V02": {}}}}
        with mock.patch("studio.visual_review.current", return_value=(Path('/tmp'), packet)), \
             mock.patch("studio.visual_review.snapshot", return_value={"items": {}}), \
             mock.patch("studio.compare.subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "stale"):
                compare(Path('/tmp'), "V02", 1)
            run.assert_not_called()

    def test_named_shot_and_nonzero_trim_generate_only_a_comparison(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest import mock
        from studio.compare import compare

        study = {"choice": 1, "media": "abc", "from_s": 0.5, "to_s": 2,
                 "anchor_s": 1, "anchor_frame": 12}
        item = {"scene": {"look": {"studies": [study]}}, "frames": 48,
                "sources": {"abc": {"clip": "references/samples/abc.ts"}},
                "shot": {"file": "shots/scene-1_a.mp4", "offset": 3.5},
                "voice": {"file": "voice/part.wav", "from_s": 2}}
        inputs = {"items": {"scene-1_a": item}}
        with TemporaryDirectory() as directory:
            root = Path(directory)
            with mock.patch("studio.visual_review.current", return_value=(root, {"inputs": inputs})), \
                 mock.patch("studio.visual_review.snapshot", return_value=inputs), \
                 mock.patch("studio.compare.subprocess.run") as run:
                path = compare(root, "scene-1_a", 1)
                self.assertEqual(path, root / "comparisons/scene-1_a-choice-1.mp4")
                args = run.call_args.args[0]
                graph = args[args.index("-filter_complex") + 1]
                self.assertIn("trim=start=3.500000000", graph)
                self.assertIn("atrim=start=2.000000000", graph)
                self.assertIn("adelay=500:all=1", graph)
                self.assertNotIn("[0:a]", graph)
                with self.assertRaisesRegex(ValueError, "Unknown"):
                    compare(root, "scene-1_a", 0)
                run.assert_called_once()
