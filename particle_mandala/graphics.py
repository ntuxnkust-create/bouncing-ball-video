"""Antialiased point sprites over a near-black canvas."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont


class MandalaRenderer:
    def __init__(self, cfg):
        self.cfg = cfg
        self.background = Image.new('RGB', (1080, 1920), (6, 8, 15))
        if cfg.title:
            font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 35)
            ImageDraw.Draw(self.background).text((540, 216), cfg.title, anchor='mm',
                                                 font=font, fill=(175, 187, 209))
        # Cache tiny optical sprites at four half-pixel offsets. Keep the
        # luminance close to the center so tight curves still read as dots.
        self.sprites = {}
        y, x = np.mgrid[-6:7, -6:7]
        for size, radius in enumerate((1.38, 1.79, 2.18, 2.55)):
            for sx in range(2):
                for sy in range(2):
                    d = np.hypot(x-sx/2, y-sy/2)
                    core = .87*np.clip(radius+.55-d, 0, 1)
                    halo = .22*np.exp(-d*d/(1.65*radius)**2)
                    light = np.clip(core+halo, 0, 1)
                    self.sprites[size, sx, sy] = Image.fromarray(np.rint(light*255).astype('uint8'))

    def draw(self, sim):
        image = self.background.copy()
        pixels = np.rint(sim.points*2).astype(int)
        for (x,y), tone, size in zip(pixels, sim.tones, sim.sizes):
            left, top = x//2-6, y//2-6
            image.paste(self.cfg.palette[tone], (left,top,left+13,top+13),
                        self.sprites[size,x%2,y%2])
        if image.size != (self.cfg.width, self.cfg.height):
            image = image.resize((self.cfg.width, self.cfg.height), Image.Resampling.LANCZOS)
        return image
