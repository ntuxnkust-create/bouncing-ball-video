"""Audit the production preset using the marble positions presented on screen."""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
import wave

import numpy as np
import pymunk

from rainbow_marble.audio import synthesize_sorting
from rainbow_marble.config import MarbleConfig
from rainbow_marble.geometry import CENTERS, CUP_HALF_WIDTH, CUP_TOP, FLOOR_Y, WALL_RADIUS
from rainbow_marble.geometry import CUP_WALLS, TUBE_WALLS
from rainbow_marble.simulation import MarbleSimulation


class RainbowMarbleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = MarbleConfig()
        cls.sim = MarbleSimulation(cls.cfg)
        cls.frames = []
        for _ in range(cls.cfg.frames):
            cls.sim.step_frame()
            positions = {m.id: tuple(m.position) for m in cls.sim.marbles}
            cls.frames.append((positions, tuple(cls.sim.counts)))

    def test_full_sort_is_visible_and_counted_at_the_right_receiver(self):
        cfg, sim = self.cfg, self.sim
        colors = {m.id: m.color for m in sim.marbles}
        self.assertEqual(Counter(colors.values()), {color: 10 for color in range(6)})
        self.assertEqual(len(self.frames), 900)
        receipts = [e for e in sim.events if e.kind == 'collect']
        self.assertCountEqual([event.pair for event in receipts], [(i,) for i in colors])
        events_by_id = {e.pair[0]: e for e in receipts}

        entered = set()
        expected_counts = [0]*6
        for frame, (positions, counters) in enumerate(self.frames):
            for ident, (x, y) in positions.items():
                if ident in entered or y < CUP_TOP + cfg.marble_radius:
                    continue
                receiver = min(range(len(CENTERS)), key=lambda i: abs(CENTERS[i]-x))
                self.assertEqual(receiver, colors[ident])
                self.assertLessEqual(abs(x-CENTERS[receiver]), CUP_HALF_WIDTH-cfg.marble_radius+2)
                event = events_by_id[ident]
                self.assertEqual(event.level, receiver)
                self.assertGreaterEqual(event.time, frame/cfg.fps-1e-6)
                self.assertLessEqual(event.time, (frame+1)/cfg.fps+1e-6)
                entered.add(ident)
                expected_counts[receiver] += 1
            self.assertEqual(counters, tuple(expected_counts))
        self.assertEqual(entered, set(colors))
        for marble in sim.marbles:
            x, y = marble.position
            self.assertEqual(marble.bin_index, marble.color)
            self.assertLessEqual(abs(x-CENTERS[marble.color]), CUP_HALF_WIDTH-cfg.marble_radius+2)
            self.assertGreaterEqual(y, CUP_TOP+cfg.marble_radius)
            self.assertLessEqual(y, FLOOR_Y-cfg.marble_radius+2)
        self.assertEqual(self.frames[-1][1], (10,)*6)
        self.assertEqual([e.time for e in sim.events if e.kind == 'complete'], [sim.completed_at])
        self.assertAlmostEqual(sim.completed_at, max(e.time for e in receipts))
        self.assertTrue(self.frames[int(.5*cfg.fps)][0])
        self.assertLess(sum(self.frames[3*cfg.fps-1][1]), sum(self.frames[15*cfg.fps-1][1]))
        self.assertLess(sum(self.frames[15*cfg.fps-1][1]), sum(self.frames[25*cfg.fps-1][1]))
        self.assertLess(sum(self.frames[25*cfg.fps-1][1]), 60)
        self.assertGreaterEqual(sim.completed_at, 25)
        self.assertLess(sim.completed_at, 29.5)

    def test_visible_balls_stay_clear_of_the_glass_and_each_other(self):
        # A separate static copy checks the drawn walls regardless of the
        # dynamic simulation's collision handlers, category masks or counters.
        glass = pymunk.Space()
        for line in (*TUBE_WALLS, *CUP_WALLS):
            for a, b in zip(line, line[1:]):
                glass.add(pymunk.Segment(glass.static_body, a, b, WALL_RADIUS))
        query = pymunk.ShapeFilter()
        r = self.cfg.marble_radius
        previous = {}
        for positions, _ in self.frames:
            self.assertTrue(previous.keys() <= positions.keys(), 'Marble disappeared')
            for ident, point in positions.items():
                x, y = point
                self.assertTrue(r <= x <= 1080-r and 0 <= y <= 1920-r)
                if ident not in previous:
                    self.assertLess(y, CUP_TOP/2, 'Marble spawned below inlet')
                else:
                    distance = pymunk.Vec2d(*point).get_distance(previous[ident])
                    self.assertLess(distance, 4*r, 'Frame-to-frame discontinuity')
                    if distance > .1:
                        self.assertIsNone(glass.segment_query_first(previous[ident], point, 0, query),
                                          'A marble crossed a glass wall')
                self.assertIsNone(glass.point_query_nearest(point, r-2, query),
                                  'A marble penetrated the drawn glass')
            if len(positions) > 1:
                xy = np.array(list(positions.values()))
                distances = np.linalg.norm(xy[:, None, :]-xy[None, :, :], axis=2)
                np.fill_diagonal(distances, np.inf)
                self.assertGreaterEqual(distances.min(), 2*r-2, 'Overlapping marbles')
            previous = positions

    def test_release_and_first_arrivals_repeat_with_same_seed(self):
        replay = MarbleSimulation(self.cfg)
        for positions, counts in self.frames[:5*self.cfg.fps]:
            replay.step_frame()
            self.assertEqual(tuple(replay.counts), counts)
            self.assertEqual({m.id: tuple(m.position) for m in replay.marbles}, positions)
        self.assertGreater(sum(replay.counts), 0)

    def test_sound_follows_collection_and_finishes_with_headroom(self):
        cfg = self.cfg
        offset = 1/cfg.fps
        receipt = next(e for e in self.sim.events if e.kind == 'collect')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'effects.wav'
            stats = synthesize_sorting(cfg, self.sim.events, path, presentation_offset=offset)
            self.assertEqual(stats['event_counts']['collect'], 60)
            self.assertEqual(stats['event_counts']['complete'], 1)
            for kind in ('ball', 'wall'):
                self.assertGreater(stats['event_counts'][kind], 0)
            self.assertLessEqual(stats['max_scheduled_voices'], cfg.sound.max_voices)
            self.assertLessEqual(stats['peak'], cfg.sound.ceiling)
            self.assertGreater(stats['rms'], .001)
            self.assertFalse(stats['music'] or stats['speech'])
            # Isolate one real arrival and inspect its PCM attack, including
            # the exact presentation offset used by the movie exporter.
            short_cfg = replace(cfg, duration=receipt.time+1, last_release=receipt.time)
            synthesize_sorting(short_cfg, [receipt], path, presentation_offset=offset)
            with wave.open(str(path)) as wav:
                self.assertEqual((wav.getframerate(), wav.getnchannels()), (cfg.audio_rate, 2))
                pcm = np.frombuffer(wav.readframes(wav.getnframes()), dtype='<i2').reshape(-1, 2)
            onset = int(np.flatnonzero(np.any(pcm, axis=1))[0])
            scheduled = round((receipt.time-offset)*cfg.audio_rate)
            self.assertTrue(scheduled <= onset <= scheduled+round(.002*cfg.audio_rate))


if __name__ == '__main__':
    unittest.main()
