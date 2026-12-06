"""Physical balls, force-guided through shared glass channels into open cups."""
from collections import Counter
from dataclasses import dataclass
import math

import pymunk

from bouncing_ball.simulation import Ball, Event, Simulation
from .geometry import (CENTERS, CUP_HALF_WIDTH, CUP_TOP, CUP_WALLS, INLET_X,
                       INLET_Y, TUBE_WALLS, WALL_RADIUS, lane_x, lane_slope)


@dataclass
class Marble(Ball):
    bin_index: int | None = None
    collected_at: float | None = None
    slot_x: float = 0.0

    @property
    def color(self):
        return self.level

    @property
    def position(self):
        return self.body.position


class MarbleSimulation(Simulation):
    """Reuse the project's Chipmunk contact observer and impact event format."""

    def __init__(self, cfg):
        super().__init__(cfg)
        self.marbles = []
        self.counts = [0]*len(CENTERS)
        self.completed_at = None
        self.wrong_bin_entries = []
        self.step_number = 0
        self.releases = self._release_pattern()

    def _boundaries(self):
        for path in TUBE_WALLS + CUP_WALLS:
            for i, (a, b) in enumerate(zip(path, path[1:])):
                segment = pymunk.Segment(self.space.static_body, a, b, WALL_RADIUS)
                segment.set_neighbors(path[max(0, i-1)], path[min(len(path)-1, i+2)])
                segment.friction = self.cfg.friction
                segment.elasticity = self.cfg.elasticity
                segment.collision_type = 2
                self.space.add(segment)

    def _release_pattern(self):
        # Each round has all six colors. Occasional two-marble phrases accent
        # the rhythm, while the last round visibly finishes each of the six cups.
        colors = []
        rounds_left = self.cfg.per_color
        while rounds_left:
            run = 2 if rounds_left > 2 and rounds_left % 3 == 1 else 1
            order = list(range(len(CENTERS)))
            self.rng.shuffle(order)
            colors.extend(color for color in order for _ in range(run))
            rounds_left -= run
        weights = [self.rng.uniform(.81, 1.17) for _ in colors[1:]]
        span = self.cfg.last_release/sum(weights)
        releases = [(0.0, colors[0])]
        for color, weight in zip(colors[1:], weights):
            releases.append((releases[-1][0]+weight*span, color))
        return releases

    def _spawn(self, color):
        radius = self.cfg.marble_radius
        body = pymunk.Body(1, pymunk.moment_for_circle(1, 0, radius))
        body.position = (INLET_X+self.rng.uniform(-12, 12), INLET_Y+radius)
        side = -1 if body.position.x < INLET_X else 1
        body.velocity = (side*self.rng.uniform(125, 200), 118)
        body.angular_velocity = self.rng.uniform(-2.8, 2.8)
        shape = pymunk.Circle(body, radius)
        shape.collision_type = 1
        shape.ball_id = self.next_id
        shape.elasticity = self.cfg.elasticity
        shape.friction = self.cfg.friction
        marble = Marble(self.next_id, color, body, shape, self.time)
        self.balls[self.next_id] = marble
        self.marbles.append(marble)
        self.space.add(body, shape)
        self.next_id += 1
        self.spawned += 1

    def _guide(self, marble):
        body = marble.body
        x, y = body.position
        vx, vy = body.velocity
        if marble.bin_index is None:
            # Damped magnetic attraction to the center of the intended route.
            # Follow the tangent, preserving inertia around bends. Glass takes
            # contact forces and gravity/drag determine travel time.
            engagement = min(1.0, max(0.0, (y-INLET_Y-50)/110))
            omega = self.cfg.magnet_frequency*(.25+.75*engagement)
            wave = 12*math.sin(y/59 + marble.id*1.7)
            target = lane_x(marble.color, y)+wave
            desired_vx = lane_slope(marble.color, y)*vy
            drag = 2.70
        else:
            # The six magnetic cups collect in a close-packed staggered stack.
            # Only steer horizontally. Height and stacking follow real contacts.
            omega = self.cfg.magnet_frequency*.72
            target, desired_vx = marble.slot_x, 0.0
            drag = 1.65
        ax = omega**2*(target-x)+1.75*omega*(desired_vx-vx)
        body.force = (max(-4600, min(4600, ax))*body.mass, -drag*vy*body.mass)

    def _receipt(self, marble):
        x, y = marble.position
        radius = marble.shape.radius
        if y < CUP_TOP+radius:
            return
        dest = min(range(len(CENTERS)), key=lambda i: abs(CENTERS[i]-x))
        if abs(CENTERS[dest]-x)+radius > CUP_HALF_WIDTH:
            return
        marble.bin_index = dest
        if dest != marble.color:
            self.wrong_bin_entries.append(marble.id)
            return
        n = self.counts[dest]
        slots = (0, -1, 1, -.5, .5)
        marble.slot_x = CENTERS[dest]+slots[n % len(slots)]*(2*radius+.16)
        marble.collected_at = self.time
        self.counts[dest] += 1
        self.events.append(Event(self.time, 'collect', x, y, dest, pair=(marble.id,)))
        if sum(self.counts) == len(self.releases):
            self.completed_at = self.time
            self.events.append(Event(self.time, 'complete', x, y, dest, pair=(marble.id,)))

    def step_frame(self):
        dt = 1/self.cfg.physics_hz
        for _ in range(self.cfg.physics_hz//self.cfg.fps):
            if self.spawned < len(self.releases):
                drop, color = self.releases[self.spawned]
                if self.time >= drop:
                    self._spawn(color)
            for marble in self.marbles:
                self._guide(marble)
            self.space.step(dt)
            self.step_number += 1
            self.time = self.step_number*dt
            for marble in self.marbles:
                if marble.bin_index is None:
                    self._receipt(marble)

    def report(self):
        return {'spawned': self.spawned, 'collected': sum(self.counts),
                'counts': list(self.counts), 'completed_at': self.completed_at,
                'wrong_bin_entries': list(self.wrong_bin_entries),
                'physics_hz': self.cfg.physics_hz,
                'event_counts': dict(Counter(event.kind for event in self.events))}
