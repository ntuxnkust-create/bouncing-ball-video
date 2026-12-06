"""Production entry point for the Space and Ocean films."""
from functools import partial

from bouncing_ball.audio import synthesize
from bouncing_ball.export import export_video
from .geometry import background_identity
from .graphics import SpaceRenderer
from .simulation import SpaceSimulation


def render(cfg, overwrite=False):
    cfg.validate()
    renderer = SpaceRenderer(cfg)
    return export_video(cfg, SpaceSimulation(cfg), renderer,
                        partial(synthesize, profile=cfg.sound_profile),
                        extra_report={'background': background_identity(cfg.background)},
                        overwrite=overwrite)
