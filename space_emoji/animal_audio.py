"""Layer licensed animal recordings over the shared contact-event soundtrack."""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import tempfile
import wave

import numpy as np

from bouncing_ball.audio import synthesize

RECORDINGS = ('chick.wav', 'duck.wav', 'cat.wav', 'dog.wav', 'sheep.wav', 'cow.wav', 'lion.wav')
CALL_GAINS = (1.30, .92, .96, .95, 1.0, 1.08, 1.28)
CALL_MARGIN = .10
LOW_LEVEL_COOLDOWN = 1.65


def load_recordings(cfg):
    clips = []
    for name in RECORDINGS:
        path = cfg.sound.assets_dir/name
        try:
            with wave.open(str(path), 'rb') as stream:
                if (stream.getnchannels(), stream.getsampwidth(), stream.getframerate()) != (1, 2, cfg.audio_rate):
                    raise ValueError(f'Expected mono 16-bit PCM at {cfg.audio_rate} Hz: {path}')
                data = np.frombuffer(stream.readframes(stream.getnframes()), '<i2').astype(float)/32768
        except (wave.Error, EOFError) as exc:
            raise ValueError(f'Invalid animal recording: {path}') from exc
        if not .1*cfg.audio_rate <= len(data) <= 6*cfg.audio_rate or np.max(np.abs(data)) < .035:
            raise ValueError(f'Animal recording is silent or outside the supported cue length: {path}')
        clips.append(data)
    return tuple(clips)


def schedule_calls(cfg, events, clips, presentation_offset):
    """Reserve exact event windows, giving the higher animal levels first choice."""
    candidates = sorted((e for e in events if e.kind in {'intro', 'merge', 'final'}),
                        key=lambda e: (-e.level, e.time))
    scheduled = []
    skipped = Counter()
    duration = cfg.frames / cfg.fps
    for event in candidates:
        start = max(0, round((event.time-presentation_offset)*cfg.audio_rate))
        end = start+len(clips[event.level])
        if end > round(duration*cfg.audio_rate):
            if event.kind == 'final':
                raise ValueError('The final lion roar would extend past the end of the video')
            skipped['outside_duration'] += 1
            continue
        if any(other.level == event.level and event.level <= 2
               and abs(event.time-other.time) < LOW_LEVEL_COOLDOWN
               for _, _, other in scheduled):
            skipped['same_animal_cooldown'] += 1
            continue
        margin = round(CALL_MARGIN*cfg.audio_rate)
        if any(start < other_end+margin and other_start < end+margin
               for other_start, other_end, _ in scheduled):
            skipped['overlap_priority'] += 1
            continue
        scheduled.append((start, end, event))
    return sorted(scheduled, key=lambda item: item[0]), dict(skipped)


def animal_writer(cfg):
    """Validate each recording before the exporter starts producing frames."""
    clips = load_recordings(cfg)

    def write_audio(cfg, events, path, presentation_offset=0.0):
        calls, skipped = schedule_calls(cfg, events, clips, presentation_offset)
        base_cfg = replace(cfg, sound=replace(cfg.sound, merge_gain=.21, final_gain=.19))
        with tempfile.TemporaryDirectory() as directory:
            baseline = Path(directory)/'contacts.wav'
            stats = synthesize(base_cfg, [e for e in events if e.kind != 'intro'], baseline,
                               presentation_offset=presentation_offset)
            with wave.open(str(baseline), 'rb') as source:
                params = source.getparams()
                mix = np.frombuffer(source.readframes(params.nframes), '<i2').astype(float)
                mix = mix.reshape(-1, 2)/32768

        for start, end, event in calls:
            # Preserve the recording's original pitch/time. Pan only lightly
            # and duck the existing contact/Ding layer during the call.
            length = end-start
            samples = np.arange(length)
            ramp = max(1, round(.022*cfg.audio_rate))
            envelope = np.minimum(1, np.minimum(samples, length-1-samples)/ramp)
            duck = .93 if event.kind == 'final' else .53
            mix[start:end] *= 1-duck*envelope[:, None]
            pan = (np.clip(event.x/540-1, -1, 1))*.24
            stereo = np.sqrt((.5-pan/2, .5+pan/2))
            mix[start:end] += clips[event.level][:, None]*stereo*CALL_GAINS[event.level]

        # Linear gain reduction preserves transients and avoids clipping.
        peak = float(np.max(np.abs(mix)))
        if peak > cfg.sound.ceiling:
            mix *= cfg.sound.ceiling/peak
        with wave.open(str(path),'wb') as output:
            output.setparams(params)
            output.writeframes(np.rint(mix*32767).astype('<i2').tobytes())
        stats.update(peak=float(np.max(np.abs(mix))), rms=float(np.sqrt(np.mean(mix**2))),
                     animal_calls=[{'level': event.level, 'file': RECORDINGS[event.level],
                                    'start_sample': start, 'end_sample': end, 'time': event.time,
                                    'pair': event.pair} for start,end,event in calls],
                     animal_calls_skipped=skipped,
                     source='licensed animal recordings and event-triggered effects')
        return stats

    return write_audio
