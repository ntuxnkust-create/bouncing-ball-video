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
    opening_interval: float = .40
    opening_duration: float = 0.0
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
        if not 0 < self.opening_interval or not 0 <= self.opening_duration < self.duration:
            raise ValueError('Invalid opening feed settings')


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


@dataclass(frozen=True)
class FruitConfig(SpaceConfig):
    seed: int = 48
    theme_name: str = 'Fruit Emoji Merge'
    visual_style: str = 'fruit'
    title: str = ''
    output: Path = ROOT / 'outputs/fruit-emoji-merge.mp4'
    logos_dir: Path = ROOT / 'assets/emoji/fruit'
    brands: tuple[Brand, ...] = (
        Brand('Cherries', '🍒', (250, 64, 102), 48, '1f352.png'),
        Brand('Strawberry', '🍓', (255, 84, 109), 56, '1f353.png'),
        Brand('Tangerine', '🍊', (255, 157, 49), 66, '1f34a.png'),
        Brand('Red Apple', '🍎', (255, 73, 83), 80, '1f34e.png'),
        Brand('Pineapple', '🍍', (255, 215, 83), 94, '1f34d.png'),
        Brand('Watermelon', '🍉', (117, 250, 141), 118, '1f349.png'),
    )
    gravity: float = 1770.0
    spawn_interval: float = .71
    opening_interval: float = .28
    opening_duration: float = 1.34
    feed_unlock_rate: float = 3.65
    max_feed_level: int = 3
    lower_level_weight: float = .52
    late_pairing_start: float = .40
    late_pairing_bias: float = .70
    max_balls: int = 24
    stop_feed_on_final: bool = True
    sound: SoundConfig = field(default_factory=lambda: SoundConfig(
        assets_dir=ROOT / 'assets/fruit-sounds', max_voices=6,
        wall_gain=.19, ball_gain=.26, merge_gain=.47, final_gain=.60,
        global_cooldown=.06, upgrade_duck_seconds=.27, master_gain=1.15, ceiling=.82,
    ))


@dataclass(frozen=True)
class DessertConfig(FruitConfig):
    seed: int = 51
    theme_name: str = 'Dessert Emoji Merge'
    visual_style: str = 'dessert'
    output: Path = ROOT / 'outputs/dessert-emoji-merge.mp4'
    logos_dir: Path = ROOT / 'assets/emoji/dessert'
    spawn_interval: float = .80
    brands: tuple[Brand, ...] = (
        Brand('Candy', '🍬', (250, 125, 205), 54, '1f36c.png'),
        Brand('Lollipop', '🍭', (255, 153, 197), 60, '1f36d.png'),
        Brand('Doughnut', '🍩', (255, 170, 107), 70, '1f369.png'),
        Brand('Cupcake', '🧁', (248, 155, 227), 83, '1f9c1.png'),
        Brand('Shortcake', '🍰', (255, 155, 172), 98, '1f370.png'),
        Brand('Birthday Cake', '🎂', (255, 222, 161), 126, '1f382.png'),
    )


@dataclass(frozen=True)
class AnimalConfig(FruitConfig):
    duration: float = 40.0
    seed: int = 53
    theme_name: str = 'Animal Emoji Merge'
    visual_style: str = 'animal'
    sound_profile: str = 'animal'
    output: Path = ROOT / 'outputs/animal-emoji-merge-real-sounds.mp4'
    logos_dir: Path = ROOT / 'assets/emoji/animal'
    spawn_interval: float = .82
    feed_unlock_rate: float = 5.65
    max_feed_level: int = 4  # Cow and lion must both be earned.
    brands: tuple[Brand, ...] = (
        Brand('Chick', '🐥', (255, 211, 73), 54, '1f425.png'),
        Brand('Duck', '🦆', (114, 231, 148), 62, '1f986.png'),
        Brand('Cat', '🐱', (255, 165, 94), 71, '1f431.png'),
        Brand('Dog', '🐶', (235, 178, 131), 83, '1f436.png'),
        Brand('Sheep', '🐑', (227, 214, 255), 94, '1f411.png'),
        Brand('Cow', '🐮', (255, 187, 222), 110, '1f42e.png'),
        Brand('Lion', '🦁', (255, 213, 97), 132, '1f981.png'),
    )
    sound: SoundConfig = field(default_factory=lambda: SoundConfig(
        assets_dir=ROOT / 'assets/animal-sounds', max_voices=6,
        wall_gain=.13, ball_gain=.20, merge_gain=.58, final_gain=.75,
        global_cooldown=.065, collision_duck_gain=.16, ceiling=.83,
    ))


@dataclass(frozen=True)
class VehicleConfig(AnimalConfig):
    seed: int = 57
    theme_name: str = 'Vehicle Emoji Merge'
    visual_style: str = 'vehicle'
    sound_profile: str = 'vehicle'
    output: Path = ROOT / 'outputs/vehicle-emoji-merge-real-sounds.mp4'
    logos_dir: Path = ROOT / 'assets/emoji/vehicle'
    spawn_interval: float = .83
    feed_unlock_rate: float = 5.2
    brands: tuple[Brand, ...] = (
        Brand('Bicycle', '🚲', (254, 117, 103), 54, '1f6b2.png'),
        Brand('Scooter', '🛵', (255, 167, 94), 62, '1f6f5.png'),
        Brand('Car', '🚗', (255, 104, 123), 71, '1f697.png'),
        Brand('Race Car', '🏎️', (255, 120, 67), 83, '1f3ce.png'),
        Brand('Helicopter', '🚁', (140, 226, 252), 94, '1f681.png'),
        Brand('Airplane', '✈️', (207, 239, 255), 110, '2708.png'),
        Brand('Rocket', '🚀', (255, 197, 79), 132, '1f680.png'),
    )
    sound: SoundConfig = field(default_factory=lambda: SoundConfig(
        assets_dir=ROOT / 'assets/vehicle-sounds', max_voices=6,
        wall_gain=.13, ball_gain=.20, merge_gain=.58, final_gain=.75,
        global_cooldown=.065, collision_duck_gain=.16, ceiling=.83,
    ))


THEMES = {'space': SpaceConfig, 'ocean': OceanConfig, 'fruit': FruitConfig,
          'dessert': DessertConfig, 'animal': AnimalConfig, 'vehicle': VehicleConfig}
