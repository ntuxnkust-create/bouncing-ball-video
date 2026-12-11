"""Pillow RGBA sprites above the unmodified supplied glass artwork."""
from functools import lru_cache
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from .geometry import GlassGeometry, load_background


class SpaceRenderer:
    def __init__(self, cfg):
        self.cfg = cfg
        self.ocean = cfg.visual_style == 'ocean'
        self.dessert = cfg.visual_style == 'dessert'
        self.animals = cfg.visual_style == 'animal'
        self.vehicles = cfg.visual_style == 'vehicle'
        self.vivid = cfg.visual_style in {'fruit', 'dessert', 'animal', 'vehicle'}
        self.background = load_background(cfg.background).convert('RGBA')
        self.textures = []
        for emoji in cfg.brands:
            path = cfg.logos_dir/emoji.logo
            if not path.is_file():
                raise FileNotFoundError(f'Missing full-color emoji: {path}; see assets/emoji/README.md')
            with Image.open(path) as original:
                sprite = original.convert('RGBA')
            if self.vivid:
                colors = ImageEnhance.Color(sprite.convert('RGB')).enhance(1.18)
                colors = ImageEnhance.Brightness(colors).enhance(1.12)
                colors.putalpha(sprite.getchannel('A'))
                sprite = colors
            # Square Galaxy and diagonal Rocket/Moon silhouettes can extend
            # beyond a circle even if their width is below its diameter. Fit
            # the actual alpha silhouette, so visible contact matches physics.
            alpha = sprite.getchannel('A')
            cx, cy = (sprite.width-1)/2, (sprite.height-1)/2
            extent = max(math.hypot(x-cx, y-cy)
                         for y in range(sprite.height) for x in range(sprite.width)
                         if alpha.getpixel((x, y)) > 16)
            silhouette_scale = .97 if self.vivid else .94
            diameter = min(round(emoji.radius*silhouette_scale*2),
                           math.floor(sprite.width*emoji.radius*silhouette_scale/extent))
            sprite.thumbnail((diameter, diameter), Image.Resampling.LANCZOS)
            sprite = sprite.resize((diameter, diameter), Image.Resampling.LANCZOS)
            side = diameter+32
            glow = Image.new('RGBA', (side, side))
            draw = ImageDraw.Draw(glow)
            draw.ellipse((18, 18, side-18, side-18), fill=(*emoji.color, 24))
            glow = glow.filter(ImageFilter.GaussianBlur(9))
            shadow = Image.new('RGBA', (side, side))
            shadow.paste((0, 0, 0, 90), (16, 20), sprite.getchannel('A'))
            shadow = shadow.filter(ImageFilter.GaussianBlur(3))
            glow.alpha_composite(shadow)
            glow.alpha_composite(sprite, (16, 16))
            self.textures.append(glow)
        if not self.vivid:
            self.font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 36)
            self.small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20)
        if self.ocean or self.dessert or self.animals or self.vehicles:
            self.glass_mask = Image.new('L', self.background.size)
            points = GlassGeometry(cfg.geometry).points
            ImageDraw.Draw(self.glass_mask).polygon([tuple(point) for point in points], fill=255)
        if self.ocean:
            self._ocean_title()
            self.glow_mask = Image.new('L', (160, 160))
            ImageDraw.Draw(self.glow_mask).ellipse((43, 43, 117, 117), fill=255)
            self.glow_mask = self.glow_mask.filter(ImageFilter.GaussianBlur(14))
        elif not self.vivid:
            self.background = self._footer(self.background)

    def _ocean_title(self):
        # Set type in the black margin beside the open inlet.
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 38)
        lines = ['']
        for word in self.cfg.title.split():
            line = f'{lines[-1]} {word}'.strip()
            if lines[-1] and font.getlength(line) > 340:
                lines.append(word)
            else:
                lines[-1] = line
        draw = ImageDraw.Draw(self.background)
        for index, line in enumerate(lines):
            color = (166, 225, 255) if index == len(lines)-1 else (236, 246, 253)
            draw.text((51, 146+index*51), line, font=font, anchor='lt', fill=color)

    def _footer(self, image):
        draw = ImageDraw.Draw(image)
        # Original image's inlet runs through the top: title lives below the bulb.
        draw.text((540, 1716), self.cfg.title, font=self.font, anchor='mm', fill=(227, 236, 248),
                  stroke_width=1, stroke_fill=(0, 0, 0))
        draw.text((540, 1666), 'S P A C E   E M O J I   M E R G E', font=self.small,
                  anchor='mm', fill=(131, 174, 202))
        for level, texture in enumerate(self.textures):
            icon = texture.resize((60, 60), Image.Resampling.LANCZOS)
            image.alpha_composite(icon, (264+level*80, 1775))
        return image

    @lru_cache(maxsize=512)
    def rotated(self, level, angle):
        return self.textures[level].rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)

    def draw(self, sim):
        image = self.background.copy()
        if self.ocean:
            self._ocean_effects(image, sim)
        elif self.vivid:
            self._space_effects(image, sim)
        for ball in sorted(sim.balls.values(), key=lambda b: (b.level, b.id)):
            # Body angle is clockwise in screen space; PIL rotates counterclockwise.
            angle = round(-math.degrees(ball.body.angle)/3)*3 % 360
            texture = self.rotated(ball.level, angle)
            age = sim.time-ball.born
            if age < .20:
                scale = .83+.17*min(1, age/.14)+.055*math.sin(min(1, age/.20)*math.pi)
                texture = texture.resize((round(texture.width*scale), round(texture.height*scale)),
                                         Image.Resampling.LANCZOS)
            p = ball.body.position
            image.alpha_composite(texture, (round(p.x-texture.width/2), round(p.y-texture.height/2)))
        if not self.ocean and not self.vivid:
            self._space_effects(image, sim)
        image = image.convert('RGB')
        if image.size != (self.cfg.width, self.cfg.height):
            image = image.resize((self.cfg.width, self.cfg.height), Image.Resampling.LANCZOS)
        return image

    @staticmethod
    def _bubble(draw, x, y, radius, opacity):
        draw.ellipse((x-radius, y-radius, x+radius, y+radius),
                     outline=(114, 204, 251, opacity))
        if radius >= 4:
            draw.arc((x-radius+1, y-radius+1, x+radius-1, y+radius-1),
                     208, 270, fill=(195, 238, 255, opacity))

    def _ocean_effects(self, image, sim):
        effects = Image.new('RGBA', image.size)
        draw = ImageDraw.Draw(effects)
        for index in range(6):
            phase = (sim.time*(.105+index*.007)+index/6) % 1
            x = 250+index*113+math.sin(sim.time*.69+index*2)*18
            y = 1430-phase*500
            self._bubble(draw, x, y, 3+index % 3, round(52*math.sin(math.pi*phase)))

        for event in reversed(sim.events):
            age = sim.time-event.time
            if age > 1.55:
                break
            if event.kind not in {'merge', 'final'} or age < 0:
                continue
            level = event.level
            final = event.kind == 'final'
            shark = level == len(self.cfg.brands)-2
            if final:
                duration, count, strength = 1.55, 35, 145
            elif shark:
                duration, count, strength = .90, 21, 109
            else:
                duration, count, strength = .56, 12, 74
            if age >= duration:
                continue
            progress = age/duration
            fade = (1-progress)**1.45
            radius = self.cfg.brands[level].radius
            diameter = round(radius*(2.7+progress*2))
            glow = Image.new('RGBA', (diameter, diameter), (52, 179, 241))
            glow.putalpha(self.glow_mask.resize(glow.size, Image.Resampling.BILINEAR)
                          .point(lambda value: round(value*(strength/255)*fade)))
            effects.alpha_composite(glow, (round(event.x-diameter/2), round(event.y-diameter/2)))

            rng = random.Random(event.pair[0] if event.pair else round(event.time*10000))
            max_speed = 262 if final else 182
            rise_speed = 111 if final else 38
            max_radius = 9 if final else 6
            for index in range(count):
                angle = rng.uniform(0, math.tau)
                speed = rng.uniform(65, max_speed)
                distance = radius*.65+speed*age
                x = event.x+math.cos(angle)*distance
                y = event.y+math.sin(angle)*distance-age*rise_speed
                size = rng.uniform(2, max_radius)*(1-.45*progress)
                if index % 3 == 0:
                    draw.ellipse((x-size*.42, y-size*.42, x+size*.42, y+size*.42),
                                 fill=(172, 226, 255, round(202*fade)))
                else:
                    self._bubble(draw, x, y, size, round(173*fade))

            # The first instant of a shark or whale merge sends out a few
            # brighter highlights among the bubbles without a full-frame flash.
            if (shark or final) and progress < .65:
                length = (25 if final else 15)*(1-progress)
                for angle in (.6, 2.2, 3.5, 4.8, 5.6):
                    dx, dy = math.cos(angle), math.sin(angle)
                    distance = radius*(.95+progress*.80)
                    start = (event.x+dx*distance, event.y+dy*distance)
                    end = (start[0]+dx*length, start[1]+dy*length)
                    draw.line((start, end), fill=(190, 238, 255, round(158*fade)), width=2)

        effects.putalpha(ImageChops.multiply(effects.getchannel('A'), self.glass_mask))
        image.alpha_composite(effects)

    def _space_effects(self, image, sim):
        effects = Image.new('RGBA', image.size)
        draw = ImageDraw.Draw(effects)
        if self.vehicles:
            self._rocket_exhaust(draw, sim)
        long_final = self.animals or self.vehicles
        for event in reversed(sim.events):
            age = sim.time-event.time
            if age > (4.0 if long_final else (2.5 if self.vivid else 1.8)):
                break
            if event.kind not in {'merge', 'final'}:
                continue
            final = event.kind == 'final'
            high_upgrade = ((self.dessert or long_final)
                            and event.level >= len(self.cfg.brands)-2)
            if final:
                duration = 4.0 if long_final else (2.5 if self.vivid else 1.65)
            else:
                duration = .9 if high_upgrade else .56
            if age < 0 or age >= duration:
                continue
            fade = (1-age/duration)**1.5
            color = self.cfg.brands[event.level].color
            radius = self.cfg.brands[event.level].radius
            ring_speed = (80 if long_final else (135 if self.vivid else 210)) if final else 135
            ring = radius+age*ring_speed
            draw.ellipse((event.x-ring, event.y-ring, event.x+ring, event.y+ring),
                         outline=(*color, round(145*fade)), width=2 if final else 1)
            if (self.vivid and final) or high_upgrade:
                inner = radius*.84+age*122
                accent = (255, 231, 143) if final else (255, 205, 231)
                draw.ellipse((event.x-inner, event.y-inner, event.x+inner, event.y+inner),
                             outline=(*accent, round(200*fade)), width=3)
            rng = random.Random(event.pair[0] if event.pair else round(event.time*10000))
            max_speed = (310 if self.vivid else 500) if final else 260
            for index in range(68 if final else 15+event.level*3):
                angle = rng.uniform(0, math.tau)
                velocity = rng.uniform(130, max_speed)
                x = event.x+math.cos(angle)*(radius*.45+velocity*age)
                y = event.y+math.sin(angle)*(radius*.45+velocity*age)+170*age*age
                size = rng.uniform(2, 5)*fade
                spark_color = color
                if self.vehicles and event.level in (3, 6):
                    spark_color = ((255, 87, 59), (255, 151, 64), (255, 222, 100))[index % 3]
                elif high_upgrade:
                    spark_color = (color, (255, 157, 219), (156, 242, 255))[index % 3]
                fill = (*spark_color, round(230*fade))
                if high_upgrade and index % 4 == 0:
                    draw.polygon(((x, y-size*2), (x+size, y),
                                  (x, y+size*2), (x-size, y)), fill=fill)
                else:
                    draw.ellipse((x-size, y-size, x+size, y+size), fill=fill)
            if self.vehicles:
                self._vehicle_wake(draw, event, radius, age, fade)
        if self.dessert or long_final:
            effects.putalpha(ImageChops.multiply(effects.getchannel('A'), self.glass_mask))
        image.alpha_composite(effects)
        if not self.vivid and sim.first_final is not None and 0 <= sim.time-sim.first_final < 2.1:
            draw = ImageDraw.Draw(image)
            draw.text((540, 1605), 'FINAL FORM UNLOCKED', font=self.font,
                      fill=(255, 224, 155), anchor='mm', stroke_width=2, stroke_fill=(8, 15, 24))

    @staticmethod
    def _vehicle_wake(draw, event, radius, age, fade):
        x, y = event.x, event.y
        if event.level == 1:
            for offset in (-24, 0, 24):
                start = x-radius-18-130*age
                draw.line((start-22, y+offset, start, y+offset-3),
                          fill=(255, 213, 162, round(156*fade)), width=2)
        elif event.level == 4:
            span = radius+35+95*age
            bounds = (x-span, y-span*.47, x+span, y+span*.47)
            turn = 480*age
            for angle in (0, 120, 240):
                draw.arc(bounds, angle+turn, angle+turn+62,
                         fill=(157, 226, 255, round(172*fade)), width=3)
        elif event.level == 5:
            for offset in (-34, 34):
                start = x-radius-120*age
                draw.arc((start-130,y+offset-16,start,y+offset+16), 167, 345,
                         fill=(235, 248, 255, round(190*fade)), width=3)

    def _rocket_exhaust(self, draw, sim):
        # The flame follows the real rocket's pose. It has no collider.
        for ball in sim.balls.values():
            age = sim.time-ball.born
            if ball.level != len(self.cfg.brands)-1 or not 0 <= age < 2.8:
                continue
            a = ball.body.angle+3*math.pi/4
            dx, dy = math.cos(a), math.sin(a)
            x = ball.body.position.x+dx*ball.shape.radius*.69
            y = ball.body.position.y+dy*ball.shape.radius*.69
            length = (70+13*math.sin(age*34))*(1-age/3.2)
            alpha = round(220*(1-age/2.8)**.8)
            for width, scale, color in ((23,1,(255,104,31)), (12,.74,(255,214,105)),
                                        (5,.51,(255,248,193))):
                tip = (x+dx*length*scale, y+dy*length*scale)
                draw.polygon(((x-dy*width,y+dx*width), tip, (x+dy*width,y-dx*width)),
                             fill=(*color,alpha))
