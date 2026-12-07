"""Antialiased point sprites over a near-black canvas."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops


from .motion import LIGHT_SWEEPS


class MandalaRenderer:
    def __init__(self, cfg):
        self.cfg = cfg
        self.background = Image.new('RGB', (1080, 1920), (6, 8, 15))
        if cfg.title:
            font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 35)
            ImageDraw.Draw(self.background).text((540, 216), cfg.title, anchor='mm',
                                                 font=font, fill=(175, 187, 209))
        # Keep a cool white center inside each colored point. Cache the
        # half-pixel phases so rotation does not make small points blink.
        self.sprites = {}
        y, x = np.mgrid[-12:13, -12:13]
        for size, radius in enumerate((2.2, 2.65, 3.05, 3.45)):
            for sx in range(2):
                for sy in range(2):
                    d = np.hypot(x-sx/2, y-sy/2)
                    body = np.clip(radius+.6-d, 0, 1)
                    halo = .43*np.exp(-d*d/(1.95*radius)**2)
                    mask = Image.fromarray(np.uint8(255*np.clip(body+halo, 0, 1)))
                    core = .80*np.exp(-(d/(radius*.86))**2)[:, :, None]
                    for tone, color in enumerate(cfg.palette):
                        rgb = color+(np.array((255,255,255))-color)*core
                        self.sprites[size,sx,sy,tone] = Image.fromarray(rgb.astype('uint8')), mask

    def draw(self, sim):
        image = self.background.copy()
        draw = ImageDraw.Draw(image)
        # Short afterimages follow actual positions, including at the loop seam.
        past = sim.positions(sim.time-.075)
        for start, end, tone in zip(past, sim.points, sim.tones):
            color = self.cfg.palette[tone]
            draw.line((tuple(start),tuple(end)), fill=tuple(int(v*.38) for v in color), width=2)
        s = sim.time/self.cfg.duration*30
        distance = np.linalg.norm(sim.points-sim.center, axis=1)
        sweep = np.zeros(len(distance))
        for onset in LIGHT_SWEEPS:
            age = s-onset
            if 0 < age < 1.8:
                wave = np.exp(-((distance-(age*340-52))/65)**2)
                sweep += wave*min(1, age/.18, (1.8-age)/.18)
        pixels = np.rint(sim.points*2).astype(int)
        for (x,y), tone, size, highlight in zip(pixels, sim.tones, sim.sizes, sweep):
            sprite, mask = self.sprites[size,x%2,y%2,tone]
            image.paste(sprite,(x//2-12,y//2-12),mask)
            if highlight > .09:
                radius = 1.0+3.6*highlight
                cx, cy = x/2, y/2
                draw.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),
                             fill=(211, 246, 255))
        # Scatter a little emitted light into nearby pixels. Add only the
        # light above the background level to keep the negative space dark.
        glow = ImageChops.subtract(image, self.background).resize((270,480), Image.Resampling.BOX)
        glow = glow.filter(ImageFilter.GaussianBlur(1.6)).resize(image.size,Image.Resampling.BILINEAR)
        image = ImageChops.add(image, glow)
        if image.size != (self.cfg.width, self.cfg.height):
            image = image.resize((self.cfg.width, self.cfg.height), Image.Resampling.LANCZOS)
        return image
