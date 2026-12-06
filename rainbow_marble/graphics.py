"""Procedural glass, optical highlights and counters on the simulation geometry."""
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .geometry import CENTERS, CUP_TOP, CUP_WALLS, FLOOR_Y, TUBE_WALLS

CANVAS = (1080, 1920)
FONTS = Path('/usr/share/fonts/truetype/dejavu')


def _mix(a, b, t):
    return tuple(round(x+(y-x)*t) for x, y in zip(a, b))


def _backdrop(colors):
    w, h = CANVAS
    y, x = np.ogrid[:h, :w]
    glow = np.exp(-((x-510)/610)**2-((y-1000)/1000)**2)
    pixels = np.array([6, 10, 17]) + glow[:, :, None]*np.array([6, 12, 17])
    for cx, color in zip(CENTERS, colors):
        halo = np.exp(-((x-cx)/85)**2-((y-FLOOR_Y)/107)**2)
        pixels += halo[:, :, None]*np.asarray(color)*.067
    return Image.fromarray(pixels.astype('uint8'))


def _glass_wall(draw, path, base_color, scale, thickness):
    """Dark edge, lit bevel and discontinuous reflections on one real wall."""
    def stroke(points, color, width, dx=0):
        draw.line([(round((x+dx)*scale), round(y*scale)) for x, y in points],
                  fill=color, width=max(1, round(width*scale)), joint='curve')
    stroke(path, (8, 18, 26), thickness+3, 1.5)
    stroke(path, _mix((21, 39, 53), base_color, .15), thickness)
    stroke(path, _mix((37, 56, 72), base_color, .24), thickness*.54, -.7)
    stroke(path, _mix((51, 68, 83), base_color, .5), 1.4, -thickness*.30)
    for a, b in zip(path, path[1:]):
        mid_y = (a[1]+b[1])*.5
        light = .12 + .88*math.cos(mid_y/134+(a[0]+b[0])/680)**6
        stroke((a, b), _mix((50, 79, 94), base_color, light), 1.1, -thickness*.30)


@lru_cache(maxsize=144)
def _marble_sprite(color, radius, phase):
    """The colored interior rotates with the body; the studio catchlight stays put."""
    r = float(radius)
    margin = math.ceil(r)+5
    size = 2*margin+1
    supersample = 3
    coord = ((np.arange(size*supersample)+.5)/supersample - size/2)/r
    y, x = np.meshgrid(coord, coord, indexing='ij')
    rr = x*x+y*y
    z = np.sqrt(np.maximum(0, 1-rr))
    light = np.maximum(0, -.47*x-.65*y+.60*z)
    angle = phase*math.tau/16
    u, v = x*np.cos(angle)+y*np.sin(angle), -x*np.sin(angle)+y*np.cos(angle)
    vein = np.exp(-((v-.34*np.sin(3.4*u+.4))/.14)**2)
    body = np.asarray(color)*( .46+.52*light+.16*z+.14*vein)[:, :, None]
    caustic = .33*np.exp(-((np.sqrt(rr)-.83)/.105)**2)*np.clip((y+.17)*1.5, 0, 1)
    edge = .24*np.exp(-((np.sqrt(rr)-.96)/.045)**2)
    large_reflection = .80*np.exp(-(((x+.30)/.245)**2+((y+.48)/.115)**2)**2)
    side_reflection = .48*np.exp(-((x+.57)/.065)**2-((y+.32)/.09)**2)
    shine = np.clip(caustic+edge+large_reflection+side_reflection, 0, .96)[:, :, None]
    surface = np.clip(body+(255-body)*shine, 0, 255)
    alpha = 255*(rr <= 1)
    rgba = np.dstack((surface, alpha)).astype('uint8')
    return Image.fromarray(rgba).resize((size, size), Image.Resampling.LANCZOS)


class MarbleRenderer:
    def __init__(self, cfg):
        self.cfg = cfg
        self.background = self._machine()
        self.counter_font = ImageFont.truetype(str(FONTS/'DejaVuSans-Bold.ttf'), 31)
        self.maximum_font = ImageFont.truetype(str(FONTS/'DejaVuSans.ttf'), 21)
        self.total_font = ImageFont.truetype(str(FONTS/'DejaVuSans-Bold.ttf'), 49)
        self.total_max_font = ImageFont.truetype(str(FONTS/'DejaVuSans.ttf'), 34)

    def _machine(self):
        scale = 2
        image = _backdrop(self.cfg.colors).resize(tuple(v*scale for v in CANVAS),
                                                   Image.Resampling.BILINEAR)
        draw = ImageDraw.Draw(image)
        def points(path):
            return [(round(x*scale), round(y*scale)) for x, y in path]
        def box(bounds):
            return tuple(round(coordinate*scale) for coordinate in bounds)
        def text_at(x, y, value, font_file, size, fill):
            font = ImageFont.truetype(str(FONTS/font_file), round(size*scale))
            draw.text((x*scale, y*scale), value, anchor='mm', font=font, fill=fill)

        left, right = TUBE_WALLS[:2]
        channels = Image.new('L', image.size)
        mask = ImageDraw.Draw(channels)
        mask.polygon(points([*left, *reversed(right)]), fill=255)
        for divider in TUBE_WALLS[2:]:
            mask.polygon(points(divider), fill=0)
        image.paste((18, 34, 46), (0, 0, *image.size), channels)
        for path in TUBE_WALLS:
            outside = path is left or path is right
            _glass_wall(draw, path, (184, 222, 232) if outside else (138, 177, 191),
                        scale, 8.5 if outside else 6.2)

        # An open, shallow ellipse marks the mouth of the common feeder.
        lx, neck_y = left[0]
        rx = right[0][0]
        draw.ellipse(box((lx-3, neck_y-5, rx+3, neck_y+5)), outline=(135, 167, 181), width=2*scale)
        draw.arc(box((lx-3, neck_y-5, rx+3, neck_y+5)), 0, 175,
                 fill=(207, 231, 238), width=2*scale)

        # A pair of short metallic winding packs sits outside the feeder.
        for edge, side in ((lx, -1), (rx, 1)):
            for strip in range(4):
                center = edge+8*side
                y = neck_y+53+strip*9
                draw.rounded_rectangle(box((center-7, y, center+7, y+5)), radius=2*scale,
                                       fill=(43, 67, 86))
                draw.line(points(((center-4, y), (center+4, y))),
                          fill=(128, 172, 188), width=scale)

        for cx, color, cup in zip(CENTERS, self.cfg.colors, CUP_WALLS):
            # Color reflected from the foot grows stronger towards the floor.
            cup_mask = Image.new('L', image.size)
            ImageDraw.Draw(cup_mask).polygon(points(cup), fill=255)
            cup_bounds = cup_mask.getbbox()
            if cup_bounds:
                x0, y0, x1, y1 = cup_bounds
                cup_mask = cup_mask.crop(cup_bounds)
                rows = np.linspace(0, 1, y1-y0)[:, None]
                tint = np.array((17, 32, 43))+rows**3*np.array(color)*.13
                insert = Image.fromarray(np.uint8(tint[:, None, :])).resize(
                    (x1-x0, y1-y0), Image.Resampling.BILINEAR)
                image.paste(insert, (x0, y0), cup_mask)
            _glass_wall(draw, cup, _mix((176, 209, 220), color, .32), scale, 8.5)
            for tip in (cup[0], cup[-1]):
                x, y = tip
                draw.rounded_rectangle(box((x-6.5,y-2.5,x+6.5,y+2.5)), radius=2*scale,
                                       fill=(157, 186, 196))
            # Each glass has its own colored ID even before the first arrival.
            draw.rounded_rectangle(box((cx-28, FLOOR_Y+12, cx+28, FLOOR_Y+16)),
                                   radius=2*scale, fill=_mix(color, (225, 239, 248), .12))
        # Break the question across two lines; keep the feed clear below it.
        first, pivot, last = self.cfg.title.partition(' Sort ')
        if pivot:
            text_at(540, 104, first, 'DejaVuSans.ttf', 43, (168, 189, 204))
            text_at(540, 180, 'Sort '+last, 'DejaVuSans-Bold.ttf', 78, (236, 245, 246))
        else:
            text_at(540, 148, self.cfg.title, 'DejaVuSans-Bold.ttf', 51, (236, 245, 246))
        return image.resize(CANVAS, Image.Resampling.LANCZOS)

    def draw(self, sim):
        frame = self.background.copy()
        draw = ImageDraw.Draw(frame)
        for marble in sim.marbles:
            phase = round(marble.body.angle*16/math.tau) % 16
            sprite = _marble_sprite(self.cfg.colors[marble.color], self.cfg.marble_radius, phase)
            x, y = marble.position
            origin = (round(x-sprite.width/2), round(y-sprite.height/2))
            frame.paste(sprite, origin, sprite)
        total = sum(sim.counts)
        latest = {}
        for event in reversed(sim.events):
            if sim.time-event.time > .45:
                break
            if event.kind == 'collect':
                latest.setdefault(event.level, event.time)
        for i, (cx, count, color) in enumerate(zip(CENTERS, sim.counts, self.cfg.colors)):
            pulse = max(0, 1-(sim.time-latest.get(i, -10))/.45)
            text_color = _mix((224, 235, 242), color, pulse*.68)
            y = FLOOR_Y+48
            draw.text((cx-2, y), str(count), font=self.counter_font, anchor='rm', fill=text_color)
            draw.text((cx+3, y+1), f'/ {self.cfg.per_color}', font=self.maximum_font,
                      anchor='lm', fill=(152, 175, 191))
            if pulse > 0:
                # A soft glint at the actual collecting cup, clear of the ball.
                for tip in (CUP_WALLS[i][0], CUP_WALLS[i][-1]):
                    x, top = tip
                    length = 5+18*pulse
                    draw.line((x, top+3, x, top+length), fill=_mix((83, 106, 118), color, pulse),
                              width=3)
        self._total(draw, sim, total)
        if frame.size != (self.cfg.width, self.cfg.height):
            frame = frame.resize((self.cfg.width, self.cfg.height), Image.Resampling.LANCZOS)
        return frame

    def _total(self, draw, sim, total):
        y = FLOOR_Y+152
        finished = sim.completed_at is not None
        number = str(total)
        maximum = f' / {self.cfg.total}'
        width = self.total_font.getlength(number)+self.total_max_font.getlength(maximum)
        start = round((1080-width)/2)
        draw.text((start, y), number, font=self.total_font, fill=(230, 243, 246), anchor='lm')
        draw.text((start+self.total_font.getlength(number), y+3), maximum,
                  font=self.total_max_font, fill=(153, 176, 191), anchor='lm')

        for i, (color, count) in enumerate(zip(self.cfg.colors, sim.counts)):
            x = 360+i*61
            draw.rounded_rectangle((x,y+42,x+53,y+47), radius=2, fill=(34, 47, 59))
            if count:
                end = x+round(53*count/self.cfg.per_color)
                draw.rounded_rectangle((x,y+42,end,y+47), radius=2, fill=color)
        if finished:
            age = sim.time-sim.completed_at
            if 0 <= age < 1.55:
                # Six small upward bursts originate at the six physical cups.
                for cx, color in zip(CENTERS, self.cfg.colors):
                    for j, direction in enumerate((-1.0, -.43, .43, 1.0)):
                        t = age-(j%2)*.09
                        if not 0 <= t < 1.4:
                            continue
                        x = cx+direction*(10+48*t)
                        y = CUP_TOP-7-98*t+32*t*t
                        r = 2 if j%2 else 3
                        brightness = (1-t/1.4)*min(1,t/.08)
                        tint = _mix((14, 25, 35), color, brightness*.85)
                        draw.ellipse((x-r,y-r,x+r,y+r), fill=tint)
