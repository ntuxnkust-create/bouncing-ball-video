"""Production settings on a 1080 × 1920 design canvas."""
from dataclasses import dataclass, field
import math
from pathlib import Path

from config import SoundConfig


@dataclass(frozen=True)
class MandalaConfig:
    output: Path = Path(__file__).resolve().parents[1] / 'outputs/perfect-particle-mandala.mp4'
    theme_name: str = 'Perfect Particle Mandala'
    title: str = 'Can 1,500 Dots Form a Perfect Pattern?'
    count: int = 1500
    symmetry: int = 12
    seed: int = 42
    rotation_speed: float = .072
    drift_turns: int = 1
    palette: tuple = (
        (83, 211, 236), (85, 171, 245), (103, 130, 250),
        (149, 123, 247), (192, 141, 241), (234, 166, 226),
    )
    width: int = 1080
    height: int = 1920
    duration: float = 30
    fps: int = 30
    crf: int = 16
    preset: str = 'fast'
    encoder_threads: int = 4
    audio_rate: int = 48000
    sound: SoundConfig = field(default_factory=lambda: SoundConfig(
        assets_dir=Path(__file__).resolve().parent/'sounds', wall_gain=.18,
        ball_gain=.23, merge_gain=.24, final_gain=.30, ceiling=.76, max_voices=4,
    ))

    @property
    def frames(self):
        return round(self.duration*self.fps)

    def validate(self):
        self.sound.validate()
        if self.symmetry < 3 or self.count < 8*self.symmetry or self.count % self.symmetry:
            raise ValueError('Use at least eight particles per sector and an even division into sectors')
        if (not math.isfinite(self.duration) or self.duration <= 0 or self.fps < 1 or self.frames < 2
                or not math.isfinite(self.rotation_speed)
                or not isinstance(self.drift_turns, int) or self.drift_turns < 1):
            raise ValueError('Invalid animation timing')
        if self.width < 270 or self.width*16 != self.height*9 or self.width % 2 or self.height % 2:
            raise ValueError('Use an even 9:16 canvas of at least 270 × 480')
        if len(self.palette) != 6:
            raise ValueError('Provide six colors for the radial motifs')
