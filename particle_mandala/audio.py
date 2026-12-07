"""Radial light sweeps and discrete cues, synthesized with the project's existing SFX mixer."""
import numpy as np

from bouncing_ball.audio import synthesize


def _resonance(t, pitch, fall):
    t = np.maximum(t, 0)
    return np.sin(2*np.pi*pitch*t)*(-np.expm1(-t*680))*np.exp(-t*fall)


def cue(kind, level, rate):
    air = kind == 'wall' and level >= 6
    length = 1.35 if air else {'wall': .10, 'ball': .14, 'merge': .23, 'final': .65}[kind]
    t = np.arange(round(length*rate))/rate
    if air:
        noise = np.random.default_rng(51+level).normal(size=t.size)
        spectrum = np.fft.rfft(noise)
        hz = np.fft.rfftfreq(t.size, 1/rate)
        mask = np.exp(-((hz-645)/440)**2)*np.clip(hz/210, 0, 1)
        filtered = np.fft.irfft(spectrum*mask, n=t.size)
        sound = 2.8*filtered*np.sin(np.pi*t/length)**3
    elif kind == 'wall':
        sound = .45*_resonance(t, 1260+level*95, 52)
    elif kind == 'ball':
        sound = .57*_resonance(t, 630+level*62, 38) + .14*_resonance(t, 1310, 50)
    elif kind == 'merge':
        sound = .57*_resonance(t, 920+level*72, 22)+.14*_resonance(t, 1530+level*34, 28)
    else:
        sound = (.54*_resonance(t, 783.99, 12)+.17*_resonance(t-.07, 1174.66, 11)
                 +.16*_resonance(t-.115, 1567.98, 18))
    return sound*np.clip((length-t)/.016, 0, 1)


def synthesize_mandala(cfg, events, path, presentation_offset=0.0):
    return synthesize(cfg, events, path, presentation_offset, profile=cue)
