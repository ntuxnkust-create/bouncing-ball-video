"""Periodic particle trajectories and their shared picture/sound cues."""
import math
import numpy as np

from bouncing_ball.simulation import Event


def ease(x):
    x = np.clip(x, 0, 1)
    return x**3*(10+x*(-15+6*x))


def mandala_sector(count, symmetry):
    """Sample one sector, then repeat it exactly around the center."""
    # Each curve receives its own population and color. Allocate the remainder
    # by fractional quota so every configured particle is present exactly once.
    weights = np.array([9, 12, 25, 29, 18, 12, 12, 8])
    quota = weights/weights.sum()*count
    sizes = quota.astype(int)
    sizes[np.argsort(-(quota-sizes), kind='stable')[:count-sizes.sum()]] += 1
    w = np.pi/symmetry
    curves = (
        lambda t: (43+0*t, w*(2*t-1)),
        lambda t: (84+19*np.cos(2*np.pi*t), w*(2*t-1)),
        lambda t: (112+123*np.sin(np.pi*t), .91*w*np.cos(np.pi*t)),
        lambda t: (216+171*np.sin(np.pi*t), .93*w*np.cos(np.pi*t)),
        lambda t: (246+81*np.sin(np.pi*t), .49*w*np.cos(np.pi*t)),
        lambda t: (399+15*np.cos(2*np.pi*t), w*(2*t-1)),
        lambda t: (447+0*t, w*(2*t-1)),
        lambda t: (348+47*t, .94*w+0*t),
    )
    r, theta, tone = [], [], []
    for i, (curve, n) in enumerate(zip(curves, sizes)):
        radius, angle = curve((np.arange(n)+.5)/n)
        r.extend(radius)
        theta.extend(angle)
        tone.extend([(0, 1, 1, 3, 0, 4, 2, 5)[i]]*n)
    return np.array(r), np.array(theta), np.array(tone)


class MandalaMotion:
    def __init__(self, cfg, sector=mandala_sector):
        self.cfg = cfg
        rng = np.random.default_rng(cfg.seed)
        n = cfg.count//cfg.symmetry
        radius, angle, tone = sector(n, cfg.symmetry)
        self.radius = np.tile(radius, cfg.symmetry)
        self.angle = (angle + np.arange(cfg.symmetry)[:, None]*math.tau/cfg.symmetry).ravel()
        self.tones = np.tile(tone, cfg.symmetry)
        self.sizes = np.tile(rng.choice(4, n, p=(.20, .40, .31, .09)), cfg.symmetry)
        self.cloud_angle = rng.uniform(0, math.tau, cfg.count)
        self.cloud_radial = np.sqrt(rng.uniform(.045, 1, cfg.count))
        self.phase = rng.uniform(0, math.tau, cfg.count)
        self.ring = 51+36*np.rint((self.radius-51)/36)
        self.release_delay = .085*(1-self.radius/self.radius.max())
        self.center = np.array([540., 988.])
        self.frame = 0
        self.time = 0.
        self.points = self.positions(0)
        self.events = []

    def positions(self, t):
        u = (t/self.cfg.duration) % 1
        s = u*30
        phase = self.phase+math.tau*u*self.cfg.drift_turns
        cloud_theta = self.cloud_angle + math.tau*u + .27*np.sin(phase) + .13*np.sin(math.tau*u)
        cloud_r = self.cloud_radial*(.94+.055*np.cos(phase*2))
        # The ellipsoidal cloud opens into a circular figure. Interpolate
        # radius and unwrapped angle so particles arc outward on release.
        spin = self.cfg.rotation_speed*self.cfg.duration/30
        twist = (1-ease((s-5)/11))*(.9+1.8*self.radius/447)
        rotation = spin*(s-15)
        gather = ease(s/9.8)
        morph = ease((s-9.5)/8.5)
        release = ease((u-.80-self.release_delay*.45)/(.195-self.release_delay*.45))
        ring_angle = self.angle+rotation+twist*(1-morph)
        ring_radius = self.ring*(.72+.28*ease((s-3)/7))
        design_radius = ring_radius+(self.radius-ring_radius)*morph
        # Choose windings at fixed reference angles, never from instantaneous
        # angles, to avoid a direction flip as a particle crosses a branch cut.
        gather_turns = np.rint((self.cloud_angle+1-self.angle+10*spin
                                -(.9+1.8*self.radius/447))/math.tau)
        release_turns = np.rint((self.angle+12*spin-self.cloud_angle-5.65)/math.tau)
        gathered_theta = cloud_theta+(ring_angle+math.tau*gather_turns-cloud_theta)*gather
        spread_theta = ring_angle+(cloud_theta+math.tau*release_turns-ring_angle)*release
        theta = gathered_theta if s < 24 else spread_theta
        shape_weight = gather*(1-release)
        x_radius = 469*cloud_r+(design_radius-469*cloud_r)*shape_weight
        y_radius = 697*cloud_r+(design_radius-697*cloud_r)*shape_weight
        return self.center+np.column_stack((x_radius*np.cos(theta), y_radius*np.sin(theta)))

    def step_frame(self):
        # The first image samples t=0. Shared exporter expects a one-frame
        # offset, so offset these cue times when handing them to the mixer.
        self.time = self.frame/self.cfg.fps
        self.points = self.positions(self.time)
        self.frame += 1
        if self.frame == 1:
            rhythm = ((2.2,'wall'), (4.8,'wall'), (7.4,'ball'), (10,'ball'),
                      (14.1,'merge'), (18,'final'), (24.35,'wall'))
            self.events = [Event(s/30*self.cfg.duration+1/self.cfg.fps, kind, 540, 988, i)
                           for i,(s,kind) in enumerate(rhythm)]

    def report(self):
        return {'particles': self.cfg.count, 'symmetry': self.cfg.symmetry,
                'duration': self.cfg.duration, 'seed': self.cfg.seed}
