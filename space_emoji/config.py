"""Presets for the shared Emoji Merge pipeline."""
from dataclasses import dataclass, field
from pathlib import Path

from config import Brand, Config, SoundConfig

ROOT = Path(__file__).resolve().parents[1]
EMOJI = (
    Brand('Star', '⭐', (255, 219, 85), 35, '2b50.png'),
    Brand('Moon', '🌙', (255, 221, 131), 43, '1f319.png'),
    Brand('Saturn', '🪐', (219, 168, 239), 53, '1fa90.png'),
    Brand('Earth', '🌍', (100, 210, 244), 65, '1f30d.png'),
    Brand('Sun', '☀️', (255, 190, 72), 77, '2600.png'),
    Brand('Galaxy', '🌌', (183, 140, 255), 90, '1f30c.png'),
    Brand('Rocket', '🚀', (255, 157, 145), 102, '1f680.png'),
)
OCEAN_EMOJI = (
    Brand('Shrimp', '🦐', (248, 120, 103), 38, '1f990.png'),
    Brand('Tropical Fish', '🐠', (255, 198, 84), 46, '1f420.png'),
    Brand('Turtle', '🐢', (132, 208, 127), 55, '1f422.png'),
    Brand('Dolphin', '🐬', (122, 203, 242), 67, '1f42c.png'),
    Brand('Shark', '🦈', (137, 181, 233), 82, '1f988.png'),
    Brand('Whale', '🐳', (103, 213, 248), 102, '1f433.png'),
)


@dataclass(frozen=True)
class SpaceConfig(Config):
    duration: float = 30.0
    seed: int = 42
    title: str = 'Can They Reach the Final Form?'
    output: Path = ROOT / 'outputs/emoji-space-merge.mp4'
    background: Path = ROOT / 'assets/glass-container.png'
    geometry: Path = ROOT / 'assets/glass-container.geometry.json'
    logos_dir: Path = ROOT / 'assets/emoji'
    brands: tuple[Brand, ...] = EMOJI
    theme_name: str = 'Space Emoji Merge'
    visual_style: str = 'space'
    sound_profile: str = 'default'
    physics_hz: int = 240
    gravity: float = 1460.0
    elasticity: float = 0.58
    friction: float = 0.43
    spawn_interval: float = 0.40
    max_feed_level: int = 4  # zero-based
    lower_level_weight: float = .65
    late_pairing_start: float = .45
    late_pairing_bias: float = .52
    stop_feed_on_final: bool = False
    max_balls: int = 48
    # Every actual equal-level contact is eligible, including a newborn upgrade.
    # Per-step ID consumption prevents duplicate merges without ignoring impacts.
    merge_grace: float = 0.0
    sound: SoundConfig = field(default_factory=lambda: SoundConfig(
        # Keep original synthesized effects, with no external sound overrides.
        assets_dir=ROOT / 'assets/space-sounds', max_voices=8,
        wall_gain=.25, ball_gain=.28, merge_gain=.50, final_gain=.61,
        master_gain=1.15, ceiling=.82,
    ))

    def validate(self):
        super().validate()
        if self.max_feed_level < 0:
            raise ValueError('max_feed_level must be a nonnegative level index')


@dataclass(frozen=True)
class OceanConfig(SpaceConfig):
    theme_name: str = 'Ocean Emoji Merge'
    visual_style: str = 'ocean'
    sound_profile: str = 'ocean'
    title: str = 'Can a Tiny Shrimp Become a Giant Whale?'
    output: Path = ROOT / 'outputs/emoji-ocean-merge.mp4'
    logos_dir: Path = ROOT / 'assets/emoji/ocean'
    brands: tuple[Brand, ...] = OCEAN_EMOJI
    spawn_interval: float = .74
    feed_unlock_rate: float = 3.7
    max_feed_level: int = 3  # Dolphins can fit the inlet; Sharks and Whales are earned.
    lower_level_weight: float = .52
    late_pairing_start: float = .42
    late_pairing_bias: float = .76
    max_balls: int = 24
    stop_feed_on_final: bool = True
    sound: SoundConfig = field(default_factory=lambda: SoundConfig(
        assets_dir=ROOT / 'assets/ocean-sounds', max_voices=6,
        wall_gain=.23, ball_gain=.27, merge_gain=.50, final_gain=.62,
        global_cooldown=.055, upgrade_duck_seconds=.32,
        master_gain=1.15, ceiling=.82,
    ))


THEMES = {'space': SpaceConfig, 'ocean': OceanConfig}
