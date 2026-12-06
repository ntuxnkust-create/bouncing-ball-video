"""Render the production film, or audit a full physics run without encoding."""
import argparse
from dataclasses import replace
import json
from pathlib import Path

from bouncing_ball.export import export_video
from .audio import synthesize_sorting
from .config import MarbleConfig
from .simulation import MarbleSimulation


def verify_sort(sim):
    expected = [sim.cfg.per_color]*len(sim.cfg.colors)
    if list(sim.counts) != expected or sim.completed_at is None:
        raise RuntimeError(f'Incomplete sort at end of film: {sim.counts}')
    if sim.report()['wrong_bin_entries']:
        raise RuntimeError('A marble entered a different color’s bin')


def main():
    parser = argparse.ArgumentParser(description='Render Rainbow Marble Sorting with synchronized glass sounds')
    parser.add_argument('--output', type=Path, default=MarbleConfig.output)
    parser.add_argument('--simulate-only', action='store_true')
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    cfg = replace(MarbleConfig(), output=args.output)
    cfg.validate()
    sim = MarbleSimulation(cfg)
    if args.simulate_only:
        for _ in range(cfg.frames):
            sim.step_frame()
        verify_sort(sim)
        print(json.dumps(sim.report(), indent=2))
        return
    from .graphics import MarbleRenderer
    export_video(cfg, sim, MarbleRenderer(cfg), synthesize_sorting,
                 validate_scene=verify_sort, overwrite=args.overwrite)


if __name__ == '__main__':
    main()
