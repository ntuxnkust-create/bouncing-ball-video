# Color Emoji assets

These official Twemoji 14.0.2 assets are 72 × 72 color PNGs with transparency. Artwork by Twitter, Inc. and other contributors, licensed **CC BY 4.0**. The full license is in `LICENSE-GRAPHICS`. [Source](https://github.com/twitter/twemoji/tree/v14.0.2/assets/72x72) · [License](https://creativecommons.org/licenses/by/4.0/)

The renderer scales, softly shadows, rotates and animates these images. Please retain the artwork attribution when distributing the source or rendered video, such as in the video description.

## Space Emoji Merge

| Level | Asset | Emoji |
|---|---|---|
| 1 | 2b50.png | ⭐ |
| 2 | 1f319.png | 🌙 |
| 3 | 1fa90.png | 🪐 |
| 4 | 1f30d.png | 🌍 |
| 5 | 2600.png | ☀️ |
| 6 | 1f30c.png | 🌌 |
| 7 | 1f680.png | 🚀 |

The files are committed for offline rendering. `manifest.json` records the pinned source URLs and SHA-256 hashes. `python scripts/fetch_space_emoji.py` refreshes the Space assets over verified HTTPS.

## Ocean Emoji Merge

| Level | Asset | Emoji |
|---|---|---|
| 1 | ocean/1f990.png | 🦐 Shrimp |
| 2 | ocean/1f420.png | 🐠 Tropical Fish |
| 3 | ocean/1f422.png | 🐢 Turtle |
| 4 | ocean/1f42c.png | 🐬 Dolphin |
| 5 | ocean/1f988.png | 🦈 Shark |
| 6 | ocean/1f433.png | 🐳 Whale |

The Ocean files are committed for offline rendering. Use the pinned source URLs and SHA-256 hashes in `ocean/manifest.json` to restore the exact originals.

## Fruit Emoji Merge

The `fruit/` directory contains transparent 256 × 256 PNGs rasterized from the Twemoji 14.0.2 SVGs. Each upstream SVG URL and delivered PNG hash is listed in `fruit/manifest.json`. The Fruit renderer boosts the saturation and brightness of these images.

## Dessert Emoji Merge

The six transparent 256 × 256 PNGs in `dessert/` use the same Twemoji 14.0.2 artwork and CC BY 4.0 terms. The renderer increases saturation and brightness. [Pinned source URLs and delivered PNG hashes](dessert/manifest.json)

## Animal Emoji Merge

The seven transparent 256 × 256 PNGs in `animal/` use Twemoji 14.0.2 artwork under CC BY 4.0. The renderer increases saturation and brightness. [Pinned source URLs and delivered PNG hashes](animal/manifest.json)

## Vehicle Emoji Merge

The seven transparent 256 × 256 PNGs in `vehicle/` use Twemoji 14.0.2 artwork under CC BY 4.0. The renderer increases saturation and brightness. [Pinned source URLs and delivered PNG hashes](vehicle/manifest.json)
