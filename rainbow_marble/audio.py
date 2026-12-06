"""Damped glass resonances for pipe, sphere, cup and completion events."""
from dataclasses import replace
from pathlib import Path

import numpy as np

from bouncing_ball.audio import synthesize
from config import SoundConfig


# Each receiver has an identifiable pitch. Repeated arrivals in one cup
# therefore sound like the same piece of glass being struck again.
CUP_PITCH_HZ = (523.25, 587.33, 659.25, 783.99, 880.00, 1046.50)
MIXER_KINDS = {"wall": "wall", "ball": "ball", "collect": "merge", "complete": "final"}
EVENT_KINDS = {mixer: event for event, mixer in MIXER_KINDS.items()}


def marble_sound_config():
    return SoundConfig(
        assets_dir=Path(__file__).resolve().parents[1] / "assets/marble-sounds",
        wall_gain=.31, ball_gain=.38, merge_gain=.57, final_gain=.64,
        master_gain=1.25, ceiling=.82, pair_cooldown=.13,
        global_cooldown=.041, max_voices=6, upgrade_duck_seconds=.14,
        collision_duck_gain=.38,
    )


def _resonance(t, frequency, decay):
    """A struck resonant mode with a finite attack and exponential ring-out."""
    t = np.maximum(t, 0)
    return (-np.expm1(-t*1050) * np.exp(-t*decay)
            * np.sin(2*np.pi*frequency*t))


def marble_effect(kind, color, rate):
    duration = {"wall": .095, "ball": .12, "merge": .32, "final": .88}[kind]
    t = np.arange(round(duration*rate))/rate
    pitch = CUP_PITCH_HZ[color % len(CUP_PITCH_HZ)]
    if kind == "wall":
        # A thin, lightly damped pipe tick with little low-frequency content.
        body = 1260 + .18*pitch
        signal = .58*_resonance(t, body, 59) + .16*_resonance(t, 1.76*body, 112)
    elif kind == "ball":
        # The two short inharmonic modes give a hard, rounded glass click.
        body = 820 + .24*pitch
        signal = (.63*_resonance(t, body, 48) + .19*_resonance(t, 2.13*body, 105)
                  + .11*_resonance(t, .53*body, 85))
    elif kind == "merge":
        signal = (.68*_resonance(t, pitch, 15) + .19*_resonance(t, 2.01*pitch, 28)
                  + .09*_resonance(t, 2.72*pitch, 43))
    else:
        # Brief resolving shimmer. A soft second strike follows the last
        # marble's own plink, leaving the collection onset audible.
        signal = (.34*_resonance(t, 659.25, 11) + .16*_resonance(t, 987.77, 14)
                  + .44*_resonance(t-.105, 1046.50, 7)
                  + .12*_resonance(t-.109, 1568.00, 11))
    tail = np.minimum(1, np.arange(len(t)-1, -1, -1)/(rate*.012))
    return signal*tail


def synthesize_sorting(cfg, events, path, presentation_offset=0.0):
    """Preserve event times and IDs when adapting to the shared priority mixer."""
    cues = [replace(event, kind=MIXER_KINDS[event.kind]) for event in events]
    stats = synthesize(cfg, cues, path, presentation_offset, profile=marble_effect)
    stats["event_counts"] = {EVENT_KINDS[kind]: count
                             for kind, count in stats["event_counts"].items()}
    return stats
