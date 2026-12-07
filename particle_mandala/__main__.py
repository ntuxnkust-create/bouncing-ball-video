"""Render the complete film using the shared H.264/AAC exporter."""
import argparse
from dataclasses import replace
from pathlib import Path

from bouncing_ball.export import export_video
from .audio import synthesize_mandala
from .config import MandalaConfig
from .graphics import MandalaRenderer
from .motion import MandalaMotion


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=MandalaConfig.output)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    cfg = replace(MandalaConfig(), output=args.output)
    cfg.validate()
    export_video(cfg, MandalaMotion(cfg), MandalaRenderer(cfg),
                 synthesize_mandala, overwrite=args.overwrite)


if __name__ == '__main__':
    main()
