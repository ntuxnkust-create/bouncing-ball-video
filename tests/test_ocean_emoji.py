"""Regression coverage for the Ocean production preset."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from bouncing_ball.audio import SoundBank, schedule, synthesize
from space_emoji.config import OceanConfig, SpaceConfig
from space_emoji.graphics import SpaceRenderer
from space_emoji.simulation import SpaceSimulation


class OceanTests(unittest.TestCase):
    def test_artwork_and_glass_registration(self):
        cfg = OceanConfig()
        self.assertEqual(cfg.background, SpaceConfig.background)
        self.assertEqual(cfg.geometry, SpaceConfig.geometry)
        records = json.loads((cfg.logos_dir/'manifest.json').read_text())
        self.assertEqual([r['file'] for r in records], [b.logo for b in cfg.brands])
        for record in records:
            data = (cfg.logos_dir/record['file']).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), record['sha256'])
        renderer = SpaceRenderer(cfg)
        sim = SpaceSimulation(cfg)
        frame = renderer.draw(sim)
        # The title changes the upper-left margin, and the inlet is untouched.
        base = SpaceRenderer(SpaceConfig()).draw(sim)
        self.assertNotEqual(frame.crop((40, 120, 397, 305)).tobytes(),
                            base.crop((40, 120, 397, 305)).tobytes())
        self.assertEqual(frame.crop((400, 0, 670, 500)).tobytes(),
                         base.crop((400, 0, 670, 500)).tobytes())

    def test_production_whale_is_a_real_shark_contact(self):
        check = self
        cfg = OceanConfig()

        class AuditedSimulation(SpaceSimulation):
            def _spawn(self):
                first_id = self.next_id
                super()._spawn()
                if first_id in self.balls:
                    check.assertLessEqual(self.balls[first_id].level, cfg.max_feed_level)

            def _merge(self):
                contacts = {pair: tuple(self.balls[i].level for i in pair)
                            for pair in self.pending}
                first_event = len(self.events)
                super()._merge()
                for event in self.events[first_event:]:
                    check.assertEqual(contacts[event.pair], (event.level-1,)*2)
                for aid, bid in contacts:
                    check.assertFalse(aid in self.balls and bid in self.balls)

        sim = AuditedSimulation(cfg)
        for _ in range(cfg.frames):
            sim.step_frame()
            for ball in sim.balls.values():
                if ball.body.position.y >= 0:
                    self.assertGreaterEqual(sim.geometry.clearance(ball.body.position),
                                            ball.shape.radius-1.1)
        self.assertEqual(cfg.frames, 900)
        self.assertGreaterEqual(sim.merges, 20)
        self.assertLess(sim.peak_balls, cfg.max_balls)
        self.assertEqual(sim.highest, len(cfg.brands)-1)
        self.assertGreaterEqual(sim.first_final, 22.0)
        self.assertLessEqual(sim.first_final, 28.0)
        final = next(event for event in sim.events if event.kind == 'final')
        offset = 1/cfg.fps
        bank = SoundBank(cfg, profile=cfg.sound_profile)
        voices, _ = schedule(cfg, sim.events, bank, presentation_offset=offset)
        first_final_voice = next(voice for voice in voices if voice.kind == 'final')
        self.assertEqual(first_final_voice.start, round((final.time-offset)*cfg.audio_rate))
        with tempfile.TemporaryDirectory() as directory:
            stats = synthesize(cfg, sim.events, Path(directory)/'effects.wav',
                               presentation_offset=offset, profile=cfg.sound_profile)
        self.assertEqual(set(stats['event_counts']), {'wall', 'ball', 'merge', 'final'})
        self.assertGreater(stats['rms'], .001)
        self.assertLessEqual(stats['peak'], cfg.sound.ceiling)
        self.assertLessEqual(stats['max_scheduled_voices'], cfg.sound.max_voices)
        self.assertFalse(stats['music'])
        self.assertFalse(stats['speech'])
