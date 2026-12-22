import base64
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from engine import voice
from engine.animation import walk
from engine.camera import Shot, metrics
from engine.characters import pose
from engine.characters.presets import dew, pip, ren
from engine.checks import _contacts
from engine.core import V
from engine.scene import Scene


class TestEngine(unittest.TestCase):
    def test_alignment(self):
        alignment = dict(
            characters=list("Hi!  A"),
            character_start_times_seconds=[0, 0.1, 0.2, 0.3, 0.4, 0.5],
            character_end_times_seconds=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
        )
        with TemporaryDirectory() as tmp, patch.object(voice, "_api") as api:
            path = Path(tmp)
            api.return_value = {"audio_base64": base64.b64encode(b"sample"), "alignment": alignment}
            voice.synthesize(path, "Hi!  A", "demo", "model", 1.0)
            self.assertEqual(api.call_args.args[0], "text-to-speech/demo/with-timestamps")
            self.assertEqual(
                json.loads((path / "words.json").read_text()),
                [dict(w="Hi!", s=0, e=0.3), dict(w="A", s=0.5, e=0.6)],
            )
            api.return_value = {"words": [dict(text="Hi", type="word", start=0, end=0.2)]}
            voice.transcribe(path, path / "voice.mp3", "Hi!")
            self.assertEqual(json.loads((path / "words.json").read_text())[0]["w"], "Hi!")
            self.assertEqual((path / "voice.mp3").read_bytes(), b"sample")
            alignment["characters"].pop()
            with self.assertRaises(ValueError):
                voice._words(alignment)

    def test_overlapping_words(self):
        with self.assertRaises(ValueError):
            voice._validate([dict(w="One", s=0, e=0.5), dict(w="two", s=0.4, e=0.9)])

    def test_plant_and_slip(self):
        shot = Shot("follow", 0, [(0, (0, 1.5, 6), (0, 1.5, 0), 55), (1, (1, 1.5, 6), (1, 1.5, 0), 55)])

        def drift(animate):
            scene = Scene(1, [shot], lambda m: None, animate)
            rows = _contacts(scene, shot, scene.frames())
            self.assertTrue(any(row["held"] for row in rows))
            return max(max(r["toe_px"], r["heel_px"]) for r in rows)

        for hero in (dew, pip, ren):
            for run in (True, False):
                self.assertLess(drift(lambda m, t: walk(m, t, hero, V(0, 0, 0), 1.4, running=run)), 2)
        self.assertGreater(drift(lambda m, t: pose(m, t, dew, V(t, 0, 0))), 2)

    def test_cut_and_static_camera(self):
        keys = [(0, (1, 2, 6), (0, 1, 0), 55), (2, (1, 2, 6), (0, 1, 0), 55)]
        scene = Scene(2, [Shot("one", 0, keys), Shot("two", 1, keys)], lambda m: None, lambda m, t: None)
        self.assertEqual(scene.frames("two"), range(30, 60))
        self.assertAlmostEqual(metrics(scene.shot(30), np.arange(30, 60) / 30)["isolated_jerk_pct"], 0)

    def test_frame_range_and_chunk_splitting(self):
        from engine.__main__ import _slice_frames
        from scripts.render_ctl import frame_weights, load_config, split_chunks

        self.assertEqual(_slice_frames(range(0, 60), 10, 30), range(10, 30))
        with self.assertRaises(ValueError):
            _slice_frames(range(0, 60), 30, 30)
        with self.assertRaises(ValueError):
            _slice_frames(range(0, 60), -1, 10)
        with self.assertRaises(ValueError):
            _slice_frames(range(0, 60), 0, 61)

        chunks = split_chunks(0, 10, 4)
        self.assertEqual([(c["start"], c["end"]) for c in chunks], [(0, 3), (3, 6), (6, 8), (8, 10)])
        subset = split_chunks(0, 10, 4, only_chunks={1, 3})
        self.assertEqual([c["index"] for c in subset], [1, 3])

        shot = Shot("mix", 0, [(0, (0, 2, 6), (0, 1, 0), 55), (2, (0, 2, 6), (0, 1, 0), 55)], rush=((1.0, 2.0),))
        scene = Scene(2, [shot], lambda m: None, lambda m, t: None)
        w = frame_weights(scene, 0, 60, 1080)
        balanced = split_chunks(0, 60, 4, weights=w)
        self.assertEqual([c["start"] for c in balanced][0], 0)
        self.assertEqual([c["end"] for c in balanced][-1], 60)
        self.assertGreater(balanced[0]["frames"], balanced[-1]["frames"])

        cfg = load_config()
        self.assertIn(cfg["runner"], cfg["allowed_free_runners"])
        self.assertEqual(cfg["default_quality"], "preview")
        self.assertEqual(cfg["qualities"]["preview"]["width"], 1080)
        self.assertEqual(cfg["qualities"]["preview"]["chunks"], 18)

