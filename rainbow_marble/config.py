"""Production preset. Physics and artwork share a 1080 × 1920 design canvas."""
from dataclasses import dataclass, field
import math
from pathlib import Path

from config import SoundConfig
from .audio import marble_sound_config


@dataclass(frozen=True)
class MarbleConfig:
    theme_name: str = 'Rainbow Marble Sorting'
    output: Path = Path(__file__).resolve().parents[1] / 'outputs/rainbow-marble-sorting.mp4'
    width: int = 1080
    height: int = 1920
    duration: float = 30.0
    fps: int = 30
    crf: int = 18
    preset: str = 'fast'
    encoder_threads: int = 4
    audio_rate: int = 48000
    sound: SoundConfig = field(default_factory=marble_sound_config)
    names: tuple[str, ...] = ('Red', 'Orange', 'Yellow', 'Green', 'Blue', 'Purple')
    colors: tuple[tuple[int, int, int], ...] = (
        (249, 74, 91), (255, 146, 59), (255, 215, 69),
        (65, 212, 126), (72, 153, 255), (173, 112, 250),
    )
    per_color: int = 10
    seed: int = 42
    marble_radius: float = 20.5
    physics_hz: int = 240
    gravity: float = 1150.0
    elasticity: float = .32
    friction: float = .42
    magnet_frequency: float = 12.0
    last_release: float = 24.75
    merge_equal_levels: bool = field(default=False, init=False)

    @property
    def total(self):
        return len(self.colors)*self.per_color

    @property
    def title(self):
        return f'Can {self.total} Marbles Sort Themselves?'

    @property
    def frames(self):
        return round(self.duration*self.fps)

    def validate(self):
        self.sound.validate()
        if len(self.colors) != 6 or len(self.names) != 6 or self.per_color < 1:
            raise ValueError('Configure six bins with a positive count per color')
        if self.width % 2 or self.height % 2 or self.width < 270 or self.width*16 != self.height*9:
            raise ValueError('The encoder requires an even 9:16 canvas at least 270 pixels wide')
        if self.fps <= 0 or self.physics_hz <= 0 or self.physics_hz % self.fps:
            raise ValueError('Physics frequency must be a positive multiple of the frame rate')
        if not 0 < self.last_release < self.duration:
            raise ValueError('All marbles must be released before the end of the film')
        if not all(math.isfinite(x) and x > 0 for x in
                   (self.gravity, self.marble_radius, self.magnet_frequency)):
            raise ValueError('Gravity, radius and magnet frequency must be positive and finite')
        if not (0 <= self.elasticity <= 1 and self.friction >= 0):
            raise ValueError('Invalid glass material parameters')
