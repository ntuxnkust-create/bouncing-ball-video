"""Validate production Fruit footage against the actual collision callbacks."""
import hashlib
import json
import unittest

from PIL import Image, ImageChops

from space_emoji.config import FruitConfig
from space_emoji.geometry import load_background
from space_emoji.graphics import SpaceRenderer
from space_emoji.simulation import SpaceSimulation


class AuditedFruitSimulation(SpaceSimulation):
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
    def test_production_watermelon_results_from_pineapple_contact(self):
        cfg = FruitConfig()
        sim = AuditedFruitSimulation(cfg)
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
        watermelon = [event for event in upgrades if event.kind == 'final']
        self.assertEqual(len(watermelon), 1)
        self.assertEqual(watermelon[0].level, 5)
        self.assertGreaterEqual(watermelon[0].time, 24)
        self.assertLess(watermelon[0].time, 27)
        self.assertLess(sim.max_merge_residual_overlap, .5)
        self.assertEqual(sum(b.level == 5 for b in sim.balls.values()), 1)

    def test_fruit_sprites_and_text_free_background(self):
        cfg = FruitConfig()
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
