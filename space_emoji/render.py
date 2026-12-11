"""Production entry point for the Emoji Merge films."""
from functools import partial

from bouncing_ball.audio import synthesize
from bouncing_ball.export import export_video
from .animal_audio import recorded_writer
from .geometry import background_identity
from .graphics import SpaceRenderer
from .simulation import SpaceSimulation


def audio_writer(cfg):
    if cfg.sound_profile in {'animal', 'vehicle'}:
        return recorded_writer(cfg)
    return partial(synthesize, profile=cfg.sound_profile)


def render(cfg, overwrite=False):
    cfg.validate()
    write_audio = audio_writer(cfg)
    renderer = SpaceRenderer(cfg)
    return export_video(cfg, SpaceSimulation(cfg), renderer,
                        write_audio,
                        extra_report={'background': background_identity(cfg.background)},
                        overwrite=overwrite)
