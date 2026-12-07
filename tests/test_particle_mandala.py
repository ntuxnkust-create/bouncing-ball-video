from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
import wave

import numpy as np

from particle_mandala.audio import synthesize_mandala
from particle_mandala.config import MandalaConfig
from particle_mandala.motion import MandalaMotion


class MandalaTests(unittest.TestCase):
    def test_all_positions_and_loop_velocity(self):
        cfg = MandalaConfig()
        model = MandalaMotion(cfg)
        positions = np.array([model.positions(i/cfg.fps) for i in range(cfg.frames+1)])
        self.assertEqual(positions.shape, (901, 1500, 2))
        self.assertTrue(np.isfinite(positions).all())
        self.assertTrue((positions.min(axis=(0, 1)) > (12, 275)).all())
        self.assertTrue((positions.max(axis=(0, 1)) < (1068, 1750)).all())
        np.testing.assert_array_equal(positions[0], positions[-1])
        steps = np.linalg.norm(np.diff(positions, axis=0), axis=-1)
        self.assertLess(steps.max(), 30)
        self.assertGreater(np.median(steps[:60]), 1)
        self.assertGreater(np.median(steps[-1]), 1)
        h = .0001
        left = (model.positions(cfg.duration)-model.positions(cfg.duration-h))/h
        right = (model.positions(h)-model.positions(0))/h
        np.testing.assert_allclose(left, right, atol=.012, rtol=0)
        np.testing.assert_array_equal(positions[0], MandalaMotion(cfg).positions(0))

    def test_final_artwork_has_configured_rotational_symmetry(self):
        for sides, count in [(12, 1500), (8, 800)]:
            cfg = replace(MandalaConfig(), count=count, symmetry=sides)
            cfg.validate()
            model = MandalaMotion(cfg)
            sectors = (model.positions(20)-model.center).reshape((sides, -1, 2))
            angle = 2*np.pi/sides
            matrix = np.array([[np.cos(angle), np.sin(angle)],
                               [-np.sin(angle), np.cos(angle)]])
            np.testing.assert_allclose(sectors@matrix, np.roll(sectors, -1, axis=0), atol=1e-10)
            self.assertEqual(len(np.unique(sectors.reshape(-1, 2).round(5), axis=0)), count)

    def test_audio_leaves_the_join_silent_and_follows_frame_cues(self):
        cfg = MandalaConfig()
        model = MandalaMotion(cfg)
        model.step_frame()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'effects.wav'
            stats = synthesize_mandala(cfg, model.events, path, 1/cfg.fps)
            with wave.open(str(path)) as wav:
                samples = np.frombuffer(wav.readframes(wav.getnframes()), '<i2').reshape(-1, 2)
        self.assertEqual(len(samples), 30*cfg.audio_rate)
        self.assertEqual(stats['audible_events'], 12)
        self.assertGreater(stats['peak'], .02)
        self.assertLess(stats['peak'], cfg.sound.ceiling)
        self.assertFalse(samples[:cfg.audio_rate].any() or samples[-cfg.audio_rate:].any())
        onset = np.flatnonzero(samples.any(axis=1))[0]
        self.assertLess(abs(onset/cfg.audio_rate-1.4), .002)
