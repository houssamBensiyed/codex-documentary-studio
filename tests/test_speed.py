import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio import speed


def entry(model, **overrides):
    return {
        "model": model,
        "hidden": False,
        "inputModalities": ["text", "image"],
        "supportedReasoningEfforts": [{"reasoningEffort": "low"}],
        **overrides,
    }


class FakeHost:
    def __init__(self):
        self.calls = []
        self.bad = None

    def run(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "model": self.bad or kwargs["model"],
            "text": "READY",
            "elapsed_s": 2 if kwargs["model"] == "gpt-6-luna" else 1,
        }


class SpeedTests(unittest.TestCase):
    def setUp(self):
        self.catalog = [entry("gpt-6-luna"), entry("gpt-6.1-terra")]
        self.host = FakeHost()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_eligibility(self):
        self.assertEqual(
            speed.eligible(self.catalog + [entry("other")], "low"), ["gpt-6-luna", "gpt-6.1-terra"]
        )
        self.assertEqual(
            speed.eligible(
                [
                    entry("gpt-6-luna", hidden=True),
                    entry("gpt-6.1-terra", inputModalities=["text"]),
                ],
                "low",
            ),
            [],
        )
        self.assertEqual(speed.eligible(self.catalog, "high"), [])

    def test_single_no_probe(self):
        result = speed.select(self.host, self.root, self.catalog[:1], "low")
        self.assertEqual(result["seconds"], {"gpt-6-luna": 0})
        self.assertEqual(self.host.calls, [])

    def test_cache_and_expiry(self):
        result = speed.select(self.host, self.root, self.catalog, "low")
        self.assertEqual(result["model"], "gpt-6.1-terra")
        self.assertTrue(
            all(
                c["read_only"] and c["prompt"] == self.host.calls[0]["prompt"]
                for c in self.host.calls
            )
        )
        self.assertEqual(speed.select(self.host, self.root, self.catalog, "low"), result)
        self.assertEqual(len(self.host.calls), 2)
        with patch("studio.speed.time.time", return_value=10**12):
            speed.select(self.host, self.root, self.catalog, "low")
        self.assertEqual(len(self.host.calls), 4)

    def test_tamper_and_mismatch(self):
        speed.select(self.host, self.root, self.catalog, "low")
        path = next((self.root / "execution" / "speed").glob("*.json"))
        record = json.loads(path.read_text())
        record["payload"]["selection"]["model"] = "gpt-6-luna"
        path.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            speed.select(self.host, self.root, self.catalog, "low")
        path.unlink()
        self.host.bad = "other"
        with self.assertRaises(ValueError):
            speed.select(self.host, self.root, self.catalog, "low")
        self.assertFalse(path.exists())

    def test_validate(self):
        for item in [
            {"model": "other", "effort": "low", "seconds": {"other": 0}},
            {
                "model": "gpt-6-luna",
                "effort": "low",
                "seconds": {"gpt-6-luna": 2, "gpt-6.1-terra": 1},
            },
            {"model": "gpt-6-luna", "effort": "low", "seconds": {"gpt-6-luna": float("nan")}},
        ]:
            with self.assertRaises(ValueError):
                speed.validate(item)
