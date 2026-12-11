"""Validate Fruit and Dessert production presets against actual collision callbacks."""
import hashlib
import json
import unittest

from PIL import Image, ImageChops

from space_emoji.animal_audio import RECORDINGS, VEHICLE_RECORDINGS, load_recordings, schedule_calls
from space_emoji.config import AnimalConfig, DessertConfig, FruitConfig, VehicleConfig
from space_emoji.geometry import load_background
from space_emoji.graphics import SpaceRenderer
from space_emoji.simulation import SpaceSimulation


class AuditedMergeSimulation(SpaceSimulation):
    def __init__(self, cfg):
        super().__init__(cfg)
        self.feed_levels = []
        self.contacts = {}

    def _spawn(self):
        first_id = self.next_id
        super()._spawn()
        if first_id in self.balls:
            self.feed_levels.append(self.balls[first_id].level)

    def _contact(self, arbiter, space, data):
        super()._contact(arbiter, space, data)
        ids = tuple(sorted(getattr(shape, 'ball_id', 0) for shape in arbiter.shapes))
        if ids in self.pending:
            self.contacts[ids] = tuple(self.balls[i].level for i in ids)


class FruitTests(unittest.TestCase):
    def test_animal_recordings_follow_real_collisions_and_preserve_lion_roar(self):
        self._check_recorded_theme(AnimalConfig(), RECORDINGS, (30, 36))

    def test_vehicle_recordings_follow_real_collisions_and_preserve_launch(self):
        self._check_recorded_theme(VehicleConfig(), VEHICLE_RECORDINGS, (35, 37))

    def _check_recorded_theme(self, cfg, recordings, final_window):
        sim = AuditedMergeSimulation(cfg)
        for _ in range(cfg.frames):
            sim.step_frame()
            for ball in sim.balls.values():
                if ball.body.position.y >= 0:
                    self.assertGreaterEqual(sim.geometry.clearance(ball.body.position),
                                            ball.shape.radius-1.1)
        upgrades = [event for event in sim.events if event.kind in {'merge', 'final'}]
        self.assertLess(upgrades[0].time, 3)
        self.assertLessEqual(max(sim.feed_levels), 4)
        consumed = [ident for event in upgrades for ident in event.pair]
        self.assertEqual(len(consumed), len(set(consumed)))
        for event in upgrades:
            self.assertEqual(sim.contacts[event.pair], (event.level-1,)*2)
        final, = [event for event in upgrades if event.kind == 'final']
        self.assertEqual(sim.contacts[final.pair], (5, 5))
        self.assertTrue(final_window[0] <= final.time <= final_window[1])

        clips = load_recordings(cfg)
        offset = 1/cfg.fps
        calls, skipped = schedule_calls(cfg, sim.events, clips, offset)
        self.assertEqual({e.level for _, _, e in calls}, set(range(len(recordings))))
        self.assertEqual(calls[0][2].kind, 'intro')
        self.assertIn(final, [e for _, _, e in calls])
        if isinstance(cfg, VehicleConfig):
            self.assertFalse(skipped)
            self.assertEqual(len(calls), len(upgrades)+1)
        else:
            self.assertTrue(skipped)
        for (_, end, _), (next_start, _, _) in zip(calls, calls[1:]):
            self.assertLessEqual(end, next_start)
        for start, end, event in calls:
            self.assertIn(event.kind, {'intro', 'merge', 'final'})
            self.assertEqual(start, round((event.time-offset)*cfg.audio_rate))
            if event.kind == 'final' or not isinstance(cfg, VehicleConfig):
                self.assertEqual(end-start, len(clips[event.level]))
            else:
                self.assertTrue(0 < end-start <= len(clips[event.level]))
            self.assertLessEqual(end, cfg.frames*cfg.audio_rate//cfg.fps)

    def test_production_watermelon_results_from_pineapple_contact(self):
        self._check_production_merge(FruitConfig(), earliest_final=24)

    def test_production_birthday_cake_results_from_shortcake_contact(self):
        upgrades = self._check_production_merge(DessertConfig(), earliest_final=22)
        self.assertLess(max(b.time-a.time for a, b in zip(upgrades, upgrades[1:])), 3.1)
        midgame_levels = {e.level for e in upgrades if 12 <= e.time < 22}
        self.assertTrue({3, 4} <= midgame_levels)

    def _check_production_merge(self, cfg, earliest_final):
        sim = AuditedMergeSimulation(cfg)
        for index in range(cfg.frames):
            sim.step_frame()
            if index == cfg.fps-1:
                visible = sum(b.position.y >= 0 for b in
                              (ball.body for ball in sim.balls.values()))
                self.assertGreaterEqual(visible, 2)
            for ball in sim.balls.values():
                if ball.body.position.y >= 0:
                    self.assertGreaterEqual(sim.geometry.clearance(ball.body.position),
                                            ball.shape.radius-1.1)
        upgrades = [event for event in sim.events if event.kind in {'merge', 'final'}]
        self.assertLess(upgrades[0].time, 2)
        self.assertGreater(len(upgrades), 20)
        self.assertLessEqual(max(sim.feed_levels), 3)
        consumed = [ball_id for event in upgrades for ball_id in event.pair]
        self.assertEqual(len(consumed), len(set(consumed)))
        for event in upgrades:
            self.assertEqual(sim.contacts[event.pair], (event.level-1,)*2)
        final = [event for event in upgrades if event.kind == 'final']
        self.assertEqual(len(final), 1)
        self.assertEqual(final[0].level, 5)
        self.assertGreaterEqual(final[0].time, earliest_final)
        self.assertLess(final[0].time, 27)
        self.assertLess(sim.max_merge_residual_overlap, .5)
        self.assertEqual(sum(b.level == 5 for b in sim.balls.values()), 1)
        return upgrades

    def test_vivid_emoji_sprites_and_text_free_background(self):
        for cfg in (FruitConfig(), DessertConfig(), AnimalConfig(), VehicleConfig()):
            with self.subTest(theme=cfg.theme_name):
                self._check_sprites_and_background(cfg)

    def _check_sprites_and_background(self, cfg):
        manifest = json.loads((cfg.logos_dir/'manifest.json').read_text())
        self.assertEqual([brand.logo for brand in cfg.brands], [item['file'] for item in manifest])
        for item in manifest:
            path = cfg.logos_dir/item['file']
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item['sha256'])
            with Image.open(path) as image:
                low, high = image.getchannel('A').getextrema()
                self.assertEqual((low, high), (0, 255))
        renderer = SpaceRenderer(cfg)
        frame = renderer.draw(SpaceSimulation(cfg))
        self.assertIsNone(ImageChops.difference(frame, load_background(cfg.background)).getbbox())
