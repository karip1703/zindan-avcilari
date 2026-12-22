"""Kapı sinematiği: kapı tekmelenir, kırılır, zindan koridorunda ilerlenir ve çıkan kart karşılanır.

Sahne tamamen kodla çizilir:
    - kapı: tahtalar, demir kuşaklar, perçinler; iki tekmede çatlar, üçüncüde parçalanır
    - koridor: sahte 3B (perspektifle küçülen taş halkalar, duvarlarda meşaleler, sis)
    - canavar: karanlıktan dönerek yaklaşan çerçeveli bir portre; kükreyince ekran sarsılır
    - lanet: mor sis; diğer kartlar: altın ışık içinde ele geçer

Oyunun kurallarına dokunmaz: masa, kartın çıktığını gördüğünde bir Cinematic kurar, her karede
update()/draw() çağırır, bitince (done) bırakır. Tıklama ya da bir tuş sahneyi hızla bitirir.
"""

import math
import random

import pygame

from ..lang import T
from ..models import CardKind, kind_name
from . import assets, draw, model3d
from . import theme as th
from .cards import face

FADE_IN = 0.22
FADE_OUT = 0.35


def clamp01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def ease_out(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def rotate_y(img, angle):
    """Resmi dikey eksen etrafında döndürülmüş gibi gösterir (şeritlere bölüp perspektifle ölçekler)."""
    if abs(angle) < 0.01:
        return img
    w, h = img.get_size()
    c, s = math.cos(angle), math.sin(angle)
    n = max(8, min(40, w // 6))
    k_of = lambda u: 1.0 / (1.0 + u * s * 0.55)      # yakın kenar büyür, uzak kenar küçülür
    xs = [((i / n) - 0.5) * w * c * k_of((i / n) - 0.5) for i in range(n + 1)]
    left, right = min(xs), max(xs)
    ow = max(2, int(right - left) + 2)
    oh = int(h * max(k_of(-0.5), k_of(0.5))) + 2
    out = pygame.Surface((ow, oh), pygame.SRCALPHA)
    for i in range(n):
        x0, x1 = i * w // n, (i + 1) * w // n
        a, b = xs[i], xs[i + 1]
        if b < a:
            a, b = b, a
        sw = max(1, int(math.ceil(b - a)) + 1)
        sh = max(1, int(h * k_of((i + 0.5) / n - 0.5)))
        strip = img.subsurface((x0, 0, max(1, x1 - x0), h))
        out.blit(pygame.transform.scale(strip, (sw, sh)), (int(a - left), (oh - sh) // 2))
    if c < 0:
        out = pygame.transform.flip(out, True, False)
    return out


def addglow(radius, color, strength):
    """Toplamalı (ADD) çizim için parıltı: saydamlık yerine renk koyulaşır, kenarlar yumuşak söner."""
    radius = max(8, (int(radius) + 7) // 8 * 8)
    strength = round(max(0.0, min(1.0, strength)) * 20) / 20

    def make():
        s = pygame.Surface((radius * 2, radius * 2))
        s.fill((0, 0, 0))
        if strength > 0:
            s.blit(draw.glow(radius, color, strength), (0, 0))
        return s
    return draw._cached(("cine-light", radius, color, strength), make), radius


def _stone_wall(w, h):
    """Kapının bulunduğu taş duvar (masanın duvar dokusundan, karartılmış)."""
    key = ("cine-wall", w, h)

    def make():
        s = pygame.Surface((w, h))
        bg = assets.image("masa-duvar")
        if bg is not None:
            s.blit(draw.cover(bg, w, h), (0, 0))
        else:
            s.fill((46, 40, 36))
        s.fill((150, 140, 135), special_flags=pygame.BLEND_RGB_MULT)
        return s
    return draw._cached(key, make)


def _door_shape(w, h):
    """Üstü kemerli kapı biçimi (beyaz = kapı)."""
    m = pygame.Surface((w, h), pygame.SRCALPHA)
    r = w // 2
    pygame.draw.rect(m, (255, 255, 255, 255), (0, r, w, h - r))
    pygame.draw.ellipse(m, (255, 255, 255, 255), (0, 0, w, r * 2))
    return m


def _make_door(w, h, seed):
    """Tahta kapı: dikey tahtalar, damarlar, iki demir kuşak, perçinler ve halka kulp."""
    rng = random.Random(seed)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    planks = 5
    pw = w / planks
    for i in range(planks):
        base = (92 + rng.randint(-10, 10), 58 + rng.randint(-8, 8), 32 + rng.randint(-6, 6))
        x0 = int(i * pw)
        x1 = int((i + 1) * pw)
        s.blit(draw.gradient(x1 - x0, h, th.lighten(base, 0.08), th.darken(base, 0.35), 0, True), (x0, 0))
        for _ in range(9):                                     # damarlar
            gx = rng.uniform(x0 + 3, x1 - 3)
            pts = [(gx + math.sin(y / 23 + gx) * 2.2, y) for y in range(0, h, 12)]
            pygame.draw.lines(s, th.darken(base, 0.45), False, pts, 1)
        if rng.random() < 0.8:                                 # budak
            kx, ky = rng.uniform(x0 + 8, x1 - 8), rng.uniform(h * 0.3, h * 0.9)
            pygame.draw.ellipse(s, th.darken(base, 0.55), (kx - 5, ky - 3, 10, 6))
        pygame.draw.line(s, (26, 16, 9), (x0, 0), (x0, h), 3)  # tahta aralığı
    for fy in (0.27, 0.74):                                    # demir kuşaklar
        y = int(h * fy)
        bh = max(10, h // 22)
        s.blit(draw.gradient(w, bh, (88, 86, 84), (38, 36, 36), 2), (0, y))
        pygame.draw.line(s, (130, 126, 120), (0, y), (w, y), 1)
        for i in range(planks):
            cx = int((i + 0.5) * pw)
            pygame.draw.circle(s, (24, 22, 22), (cx, y + bh // 2), 4)
            pygame.draw.circle(s, (150, 146, 140), (cx - 1, y + bh // 2 - 1), 2)
    hx, hy = int(w * 0.76), int(h * 0.54)                      # halka kulp
    pygame.draw.circle(s, (30, 28, 28), (hx, hy), 8)
    pygame.draw.circle(s, (120, 116, 110), (hx, hy + 14), 13, 4)
    pygame.draw.circle(s, (60, 58, 56), (hx, hy), 5)
    s.blit(_door_shape(w, h), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    # kemerin içindeki gölge
    edge = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(10):
        a = int(90 * (1 - i / 10) ** 2)
        rr = pygame.Rect(i, i, w - i * 2, h - i)
        pygame.draw.rect(edge, (0, 0, 0, a), (rr.x, rr.y + w // 2, rr.w, rr.h - w // 2), 1)
        pygame.draw.arc(edge, (0, 0, 0, a), (rr.x, rr.y, rr.w, w - i * 2), 0, math.pi, 1)
    s.blit(edge, (0, 0))
    return s


def _cracks(w, h, rng, n):
    """Kapının ortasından dışa doğru kırık çizgiler."""
    out = []
    for _ in range(n):
        x, y = w * rng.uniform(0.35, 0.65), h * rng.uniform(0.45, 0.7)
        ang = rng.uniform(0, math.tau)
        pts = [(x, y)]
        for _ in range(rng.randint(4, 7)):
            ang += rng.uniform(-0.6, 0.6)
            step = rng.uniform(10, 26)
            x += math.cos(ang) * step
            y += math.sin(ang) * step
            pts.append((x, y))
        out.append(pts)
    return out


class Piece:
    """Uçan kapı parçası, kıymık ya da toz bulutu."""

    def __init__(self, kind, x, y, vx, vy, life, img=None, spin=0.0, grow=0.0, size=4, color=(200, 200, 200)):
        self.kind, self.x, self.y, self.vx, self.vy = kind, x, y, vx, vy
        self.life = self.max_life = life
        self.img, self.spin, self.grow, self.size, self.color = img, spin, grow, size, color
        self.angle = 0.0
        self.scale = 1.0

    def update(self, dt):
        self.life -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.kind in ("plank", "splinter"):
            self.vy += 900 * dt
        elif self.kind == "dust":
            self.vx *= 1 - 2.5 * dt
            self.vy *= 1 - 2.5 * dt
        elif self.kind in ("mist", "smoke", "spark"):
            self.vy -= 10 * dt
        self.angle += self.spin * dt
        self.scale *= 1 + self.grow * dt

    def draw(self, surf):
        k = clamp01(self.life / self.max_life)
        if self.kind == "plank":
            img = pygame.transform.rotozoom(self.img, self.angle, self.scale)
            img.set_alpha(int(255 * min(1.0, k * 2.2)))
            surf.blit(img, img.get_rect(center=(int(self.x), int(self.y))))
        elif self.kind == "splinter":
            dx, dy = math.cos(self.angle / 30) * self.size, math.sin(self.angle / 30) * self.size
            pygame.draw.line(surf, self.color, (self.x - dx, self.y - dy), (self.x + dx, self.y + dy), 2)
        else:
            r = max(2, int(self.size * self.scale))
            if self.kind == "spark":
                g, r = addglow(r, self.color, 0.9 * k)
                surf.blit(g, (int(self.x) - r, int(self.y) - r), special_flags=pygame.BLEND_RGB_ADD)
                return
            r = (r + 3) // 4 * 4
            g = draw.glow(r, self.color, 0.55).copy()
            g.set_alpha(int(255 * k * 0.7))
            surf.blit(g, (int(self.x) - r, int(self.y) - r))


class Cinematic:
    """Bir kapı açılışının sahnesi. trouble=True: 'bela ara' (kapı yok, canavar doğrudan gelir)."""

    def __init__(self, card, actor, trouble=False, speed=1.0):
        self.card = card
        self.actor = actor
        self.trouble = trouble
        self.speed = speed
        self.monster = card.kind == CardKind.MONSTER
        self.curse = card.kind == CardKind.CURSE
        self.rng = random.Random(card.id * 7919 + 13)
        self.t = 0.0
        self.real = 0.0
        self.done = False
        self.pieces = []
        self.shake = 0.0
        self.flash = 0.0
        self.flash_color = (255, 255, 255)
        self.fired = set()
        if trouble:
            self.t_kick = ()
            self.t_burst = -1.0
            self.t_walk = (0.0, 0.55)
        else:
            self.t_kick = (0.38, 0.86)
            self.t_burst = 1.32
            self.t_walk = (1.32, 2.45)
        self.t_reveal = self.t_walk[1]
        self.reveal_len = 2.5 if self.monster else 2.0 if self.curse else 1.6
        self.end = self.t_reveal + self.reveal_len + FADE_OUT
        self.size = None
        self.cracks1 = self.cracks2 = None
        self.portrait = None
        self.model = None
        try:                             # model kurulamazsa kartın resmi gösterilir
            self.model = model3d.build(card.name, fallback=self.monster)
        except Exception:
            self.model = None
        if self.model is not None and not self.monster:
            self.reveal_len = 2.3
            self.end = self.t_reveal + self.reveal_len + FADE_OUT
        self.skipping = False

    # ------------------------------------------------------------------ akış

    def skip(self):
        """Sahneyi hızla bitirir (tıklama / tuş)."""
        if self.t < self.end - FADE_OUT:
            self.t = self.end - FADE_OUT
            self.skipping = True

    def _once(self, name, at):
        if self.t >= at and name not in self.fired:
            self.fired.add(name)
            return True
        return False

    def update(self, dt):
        self.real += dt
        self.t += dt * self.speed
        if self.t >= self.end:
            self.done = True
            return
        if self.size is None:
            return
        sw, sh = self.size
        dr = self.door_rect
        for i, at in enumerate(self.t_kick):
            if self._once(f"kick{i}", at) and not self.skipping:
                self.shake = 10 + i * 6
                self.flash, self.flash_color = 0.35, (255, 236, 200)
                for _ in range(14):
                    side = self.rng.choice((-1, 1))
                    self.pieces.append(Piece("dust", dr.centerx + side * dr.w * 0.45, dr.bottom - 6,
                                             side * self.rng.uniform(60, 220), self.rng.uniform(-90, -20),
                                             self.rng.uniform(0.6, 1.1), size=self.rng.uniform(10, 22), color=(120, 104, 88), grow=1.2))
                for _ in range(8 + i * 6):
                    self.pieces.append(Piece("splinter", dr.centerx + self.rng.uniform(-30, 30), dr.y + dr.h * 0.6,
                                             self.rng.uniform(-260, 260), self.rng.uniform(-420, -120),
                                             self.rng.uniform(0.5, 0.9), spin=self.rng.uniform(-900, 900),
                                             size=self.rng.uniform(4, 9), color=(150, 102, 58)))
        if self.t_burst >= 0 and self._once("burst", self.t_burst) and not self.skipping:
            self._burst()
        if self.curse and self._once("hex", self.t_reveal + 1.0) and not self.skipping:
            self.shake = 8
            self.flash, self.flash_color = 0.35, (110, 30, 170)
        if self.monster and self._once("roar", self.t_reveal + 1.05) and not self.skipping:
            self.shake = 22
            self.flash, self.flash_color = 0.45, (170, 20, 10)
            cx, cy = sw // 2, int(sh * 0.5)
            for _ in range(26):
                a = self.rng.uniform(0, math.tau)
                v = self.rng.uniform(120, 380)
                self.pieces.append(Piece("dust", cx + math.cos(a) * 60, cy + math.sin(a) * 40, math.cos(a) * v, math.sin(a) * v * 0.6,
                                         self.rng.uniform(0.6, 1.2), size=self.rng.uniform(12, 26), color=(90, 30, 20), grow=1.5))
        if self.t > self.t_reveal and self.t < self.end - FADE_OUT:
            if self.monster and self.rng.random() < dt * 30:
                self.pieces.append(Piece("smoke", sw / 2 + self.rng.uniform(-sw * 0.25, sw * 0.25), sh * 0.82,
                                         self.rng.uniform(-15, 15), self.rng.uniform(-70, -30), self.rng.uniform(1.2, 2.2),
                                         size=self.rng.uniform(14, 28), color=(110, 22, 12), grow=0.5))
            elif self.curse and self.rng.random() < dt * 40:
                a = self.rng.uniform(0, math.tau)
                rad = self.rng.uniform(sw * 0.15, sw * 0.32)
                self.pieces.append(Piece("mist", sw / 2 + math.cos(a) * rad, sh * 0.5 + math.sin(a) * rad * 0.5,
                                         -math.sin(a) * 60, math.cos(a) * 30, self.rng.uniform(1.0, 1.8),
                                         size=self.rng.uniform(16, 32), color=(120, 50, 170), grow=0.4))
            elif not self.monster and not self.curse and self.rng.random() < dt * 25:
                self.pieces.append(Piece("spark", sw / 2 + self.rng.uniform(-110, 110), sh * 0.5 + self.rng.uniform(-120, 120),
                                         self.rng.uniform(-20, 20), self.rng.uniform(-60, -20), self.rng.uniform(0.6, 1.2),
                                         size=self.rng.uniform(4, 9), color=(255, 200, 90)))
        for p in self.pieces:
            p.update(dt * self.speed)
        self.pieces = [p for p in self.pieces if p.life > 0]
        self.shake = max(0.0, self.shake - dt * 60)
        self.flash = max(0.0, self.flash - dt * 1.6)

    def _burst(self):
        dr = self.door_rect
        door = self.door
        self.shake = 26
        self.flash, self.flash_color = 0.5, (255, 220, 170)
        cols, rows = 5, 2
        pw, ph = door.get_width() // cols, door.get_height() // rows
        for i in range(cols):
            for j in range(rows):
                piece = door.subsurface((i * pw, j * ph, pw, ph)).copy()
                cx = dr.x + i * pw + pw / 2
                cy = dr.y + j * ph + ph / 2
                dx = (cx - dr.centerx) / (dr.w / 2)
                self.pieces.append(Piece("plank", cx, cy, dx * self.rng.uniform(260, 520) + self.rng.uniform(-60, 60),
                                         self.rng.uniform(-420, -140) + j * 120, self.rng.uniform(0.7, 1.0), img=piece,
                                         spin=self.rng.uniform(-260, 260), grow=self.rng.uniform(0.8, 1.4)))
        for _ in range(40):
            self.pieces.append(Piece("splinter", dr.centerx + self.rng.uniform(-dr.w / 2, dr.w / 2), dr.y + self.rng.uniform(0, dr.h),
                                     self.rng.uniform(-600, 600), self.rng.uniform(-600, -100), self.rng.uniform(0.5, 1.0),
                                     spin=self.rng.uniform(-1200, 1200), size=self.rng.uniform(5, 12), color=(160, 110, 62)))
        for _ in range(30):
            a = self.rng.uniform(0, math.tau)
            v = self.rng.uniform(80, 320)
            self.pieces.append(Piece("dust", dr.centerx + math.cos(a) * 20, dr.centery + math.sin(a) * 40, math.cos(a) * v, math.sin(a) * v,
                                     self.rng.uniform(0.7, 1.3), size=self.rng.uniform(14, 30), color=(130, 112, 92), grow=1.4))

    # ------------------------------------------------------------------ çizim

    def _setup(self, sw, sh):
        self.size = (sw, sh)
        dw = int(sw * 0.22)
        dh = int(dw * 1.55)
        self.door = _make_door(dw, dh, self.card.id)
        self.door_rect = pygame.Rect(0, 0, dw, dh)
        self.door_rect.midbottom = (sw // 2, int(sh * 0.86))
        self.cracks1 = _cracks(dw, dh, self.rng, 3)
        self.cracks2 = _cracks(dw, dh, self.rng, 5)
        # duvar: kapının yeri kemer biçiminde oyulur
        wall = _stone_wall(sw, sh).copy().convert_alpha()
        wall.blit(_door_shape(dw + 8, dh + 4), (self.door_rect.x - 4, self.door_rect.y - 4), special_flags=pygame.BLEND_RGBA_SUB)
        # kemer taşları
        cx, top, r = self.door_rect.centerx, self.door_rect.y, dw // 2 + 4
        for k in range(9):
            a0 = math.pi + k * math.pi / 9
            a1 = a0 + math.pi / 9
            pts = [(cx + math.cos(a) * rr, top + r + math.sin(a) * rr) for a, rr in ((a0, r), (a0, r + 24), (a1, r + 24), (a1, r))]
            shade = 120 + (k % 2) * 16
            pygame.draw.polygon(wall, (shade, shade - 8, shade - 18), pts)
            pygame.draw.polygon(wall, (40, 34, 30), pts, 2)
        for side in (-1, 1):
            x = cx + side * (r + 12) - 12
            for k in range(int((self.door_rect.h - r) / 34) + 1):
                y = top + r + k * 34
                rect = pygame.Rect(x, y, 24, min(32, self.door_rect.bottom - y))
                if rect.h > 4:
                    shade = 112 + ((k + side) % 2) * 14
                    pygame.draw.rect(wall, (shade, shade - 8, shade - 18), rect)
                    pygame.draw.rect(wall, (40, 34, 30), rect, 2)
        # yerdeki eşik ve ışık
        pygame.draw.rect(wall, (70, 62, 56), (cx - r - 20, self.door_rect.bottom, (r + 20) * 2, 10))
        self.wall = wall
        # portre (canavar / lanet / kart)
        if self.monster or self.curse:
            art = assets.card_art(self.card.name)
            pw = int(min(sw * 0.46, sh * 0.9))
            ph = int(pw * 60 / 104)
            frame = 12
            p = pygame.Surface((pw + frame * 2, ph + frame * 2), pygame.SRCALPHA)
            kc = th.kind_color(self.card.kind)
            p.blit(draw.gradient(p.get_width(), p.get_height(), (58, 50, 44), (18, 14, 12), 10), (0, 0))
            if art is not None:
                img = pygame.transform.smoothscale(art, (pw, ph))
                if self.curse:
                    img.fill((200, 160, 235), special_flags=pygame.BLEND_RGB_MULT)
                p.blit(img, (frame, frame))
                vg = draw.vignette(pw, ph, 120)
                p.blit(vg, (frame, frame))
            else:
                p.blit(draw.gradient(pw, ph, th.lighten(kc, 0.2), th.darken(kc, 0.5)), (frame, frame))
            pygame.draw.rect(p, kc, p.get_rect(), 4, border_radius=10)
            pygame.draw.rect(p, th.GOLD, p.get_rect().inflate(-8, -8), 2, border_radius=8)
            for cx_, cy_ in ((10, 10), (p.get_width() - 10, 10), (10, p.get_height() - 10), (p.get_width() - 10, p.get_height() - 10)):
                pygame.draw.circle(p, th.GOLD_BRIGHT, (cx_, cy_), 5)
                pygame.draw.circle(p, (40, 30, 20), (cx_, cy_), 2)
            self.portrait = p
        else:
            f = face(self.card)
            self.portrait = pygame.transform.smoothscale(f, (int(f.get_width() * 1.6), int(f.get_height() * 1.6)))

    def _project(self, x, y, z, sw, sh):
        f = sh * 0.9
        return (sw / 2 + x * f / z, sh * 0.46 + y * f / z)

    def _corridor(self, surf, offset, light):
        """Sahte 3B koridor: uzaktan yakına taş halkalar, duvarlarda meşaleler."""
        sw, sh = self.size
        surf.fill((4, 3, 3))
        L, CW, CH = 1.0, 1.0, 0.78
        n = 14
        base_i = int(offset // L)
        frac = offset - base_i * L
        flick = 0.9 + 0.1 * math.sin(self.real * 17) * math.sin(self.real * 7.3)
        torches = []
        for i in range(n, -1, -1):
            z0 = i * L - frac + 0.25
            z1 = z0 + L
            if z0 <= 0.05:
                continue
            idx = base_i + i
            fog = clamp01(1.25 - (z0 + 0.5) / (n * L * 0.62)) ** 1.4 * light * flick
            p = lambda x, y, z: self._project(x, y, z, sw, sh)
            alt = 1.0 if idx % 2 == 0 else 0.86
            wall_c = tuple(int(c * fog * alt) for c in (128, 112, 98))
            floor_c = tuple(int(c * fog * alt) for c in (96, 84, 72))
            ceil_c = tuple(int(c * fog * alt) for c in (58, 50, 44))
            line_c = tuple(int(c * fog) for c in (36, 30, 26))
            quads = (
                (floor_c, [p(-CW, CH, z0), p(CW, CH, z0), p(CW, CH, z1), p(-CW, CH, z1)]),
                (ceil_c, [p(-CW, -CH, z0), p(CW, -CH, z0), p(CW, -CH, z1), p(-CW, -CH, z1)]),
                (wall_c, [p(-CW, -CH, z0), p(-CW, CH, z0), p(-CW, CH, z1), p(-CW, -CH, z1)]),
                (wall_c, [p(CW, -CH, z0), p(CW, CH, z0), p(CW, CH, z1), p(CW, -CH, z1)]),
            )
            for color, pts in quads:
                pygame.draw.polygon(surf, color, pts)
            # taş sıraları ve derz çizgileri
            for yy in (-0.5, -0.2, 0.1, 0.4):
                for xx in (-CW, CW):
                    pygame.draw.line(surf, line_c, p(xx, yy, z0), p(xx, yy, z1), 1)
            mid = z0 + L / 2
            for xx in (-CW, CW):
                for k, (ya, yb) in enumerate(((-CH, -0.5), (-0.5, -0.2), (-0.2, 0.1), (0.1, 0.4), (0.4, CH))):
                    zz = mid if (k + idx) % 2 else z0
                    pygame.draw.line(surf, line_c, p(xx, ya, zz), p(xx, yb, zz), 1)
            for xx in (-0.5, 0.0, 0.5):
                pygame.draw.line(surf, line_c, p(xx, CH, z0), p(xx, CH, z1), 1)
            pygame.draw.polygon(surf, line_c, [p(-CW, -CH, z0), p(CW, -CH, z0), p(CW, CH, z0), p(-CW, CH, z0)], 2)
            if idx % 2 == 0:
                side = -1 if (idx // 2) % 2 == 0 else 1
                torches.append((side * (CW - 0.04), -0.12, mid, fog))
        # meşaleler (en uzaktan en yakına)
        for x, y, z, fog in torches:
            if z < 0.35:
                continue
            sx, sy = self._project(x, y, z, sw, sh)
            k = sh * 0.9 / z
            g, r = addglow(min(260, k * 0.6), (255, 130, 40), 0.45 * clamp01(fog * 1.6))
            surf.blit(g, (int(sx) - r, int(sy - k * 0.05) - r), special_flags=pygame.BLEND_RGB_ADD)
            bw, bh = max(2, int(k * 0.035)), max(4, int(k * 0.16))
            pygame.draw.rect(surf, (34, 24, 16), (sx - bw / 2, sy, bw, bh))
            pygame.draw.rect(surf, (70, 66, 62), (sx - bw, sy, bw * 2, max(2, bw)))
            fh = k * 0.16 * (0.85 + 0.15 * math.sin(self.real * 19 + z * 3))
            fw = k * 0.05
            pts = [(sx - fw, sy), (sx - fw * 0.4, sy - fh * 0.6), (sx, sy - fh), (sx + fw * 0.5, sy - fh * 0.55), (sx + fw, sy)]
            pygame.draw.polygon(surf, (255, 150, 40), pts)
            inner = [(sx - fw * 0.5, sy), (sx, sy - fh * 0.6), (sx + fw * 0.5, sy)]
            pygame.draw.polygon(surf, (255, 236, 150), inner)

    def draw(self, surf, W, H):
        sw = min(W - 60, 1100)
        sh = min(H - 80, 640)
        if self.size != (sw, sh):
            self._setup(sw, sh)
        t = self.t
        alpha = clamp01(self.real / FADE_IN) * clamp01((self.end - t) / FADE_OUT)
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, int(200 * alpha)))
        surf.blit(dim, (0, 0))

        stage = pygame.Surface((sw, sh))
        walk0, walk1 = self.t_walk
        walk = ease_in_out((t - walk0) / (walk1 - walk0)) if t > walk0 else 0.0
        light = 0.55 + 0.45 * clamp01((t - (self.t_burst if self.t_burst >= 0 else 0)) / 0.4) if not self.trouble else 1.0
        self._corridor(stage, walk * 3.0, light)

        # kapı ve duvar (kırılana kadar; kırıldıktan sonra duvar kameraya doğru büyüyüp kaybolur)
        if not self.trouble:
            if t < self.t_burst:
                lunge = 0.0
                for at in self.t_kick:
                    d = t - at
                    if 0 <= d < 0.25:
                        lunge = max(lunge, math.sin(d / 0.25 * math.pi) * 0.04)
                approach = 0.04 * ease_out(t / self.t_burst)
                k = 1 + approach + lunge
                self._blit_scaled(stage, self.wall, k, self.door_rect.center, 255)
                door = self.door.copy()
                cracks = []
                if t >= self.t_kick[0]:
                    cracks += self.cracks1
                if t >= self.t_kick[1]:
                    cracks += self.cracks2
                for pts in cracks:
                    pygame.draw.lines(door, (14, 8, 4), False, pts, 3)
                    pygame.draw.lines(door, (150, 104, 60), False, [(x + 1, y + 1) for x, y in pts], 1)
                bump = 0.0
                for at in self.t_kick:
                    d = t - at
                    if 0 <= d < 0.18:
                        bump = max(bump, math.sin(d / 0.18 * math.pi))
                door_k = k * (1 - 0.035 * bump)
                self._blit_scaled(stage, door, door_k, self.door_rect.center, 255, anchor=self.door_rect.center)
                # kapı aralığından sızan ışık
                if t >= self.t_kick[0]:
                    g, gr = addglow(70, (255, 150, 60), 0.3)
                    stage.blit(g, (self.door_rect.centerx - gr, self.door_rect.bottom - gr - 10), special_flags=pygame.BLEND_RGB_ADD)
            else:
                p = clamp01((t - self.t_burst) / 0.55)
                if p < 1:
                    k = 1.04 + ease_out(p) ** 1.5 * 3.2
                    self._blit_scaled(stage, self.wall, k, self.door_rect.center, int(255 * (1 - p) ** 1.2))

        if t >= self.t_reveal:
            self._draw_reveal(stage, t - self.t_reveal)

        for p in self.pieces:
            p.draw(stage)

        if self.flash > 0:
            k = min(0.5, self.flash)
            if self.flash_color[0] > 200:          # beyaz/sarı parlama: ekleyerek aydınlat
                stage.fill(tuple(int(c * k * 0.6) for c in self.flash_color), special_flags=pygame.BLEND_RGB_ADD)
            else:                                   # kırmızı kükreme: renge boya
                fl = pygame.Surface((sw, sh))
                fl.fill(self.flash_color)
                fl.set_alpha(int(255 * k))
                stage.blit(fl, (0, 0))
        stage.blit(draw.vignette(sw, sh, 200), (0, 0))
        self._captions(stage, t)

        ox = oy = 0
        if self.shake > 0:
            ox = int(self.rng.uniform(-1, 1) * self.shake)
            oy = int(self.rng.uniform(-1, 1) * self.shake * 0.7)
        rect = pygame.Rect(0, 0, sw, sh)
        rect.center = (W // 2 + ox, H // 2 + oy)
        frame = pygame.Surface((sw + 8, sh + 8), pygame.SRCALPHA)
        pygame.draw.rect(frame, th.GOLD_DARK, frame.get_rect(), 4, border_radius=6)
        stage.set_alpha(int(255 * alpha))
        frame.set_alpha(int(255 * alpha))
        shadow = draw.soft_shadow(sw, sh, 6, 16, 160)
        if alpha < 1:
            shadow = shadow.copy()
            shadow.set_alpha(int(255 * alpha))
        surf.blit(shadow, (rect.x - 16, rect.y - 16 + 8))
        surf.blit(stage, rect.topleft)
        surf.blit(frame, (rect.x - 4, rect.y - 4))
        draw.blit_text(surf, T("(geçmek için tıkla)", "(click to skip)"), th.body(12), th.TEXT_DIM,
                       (rect.right - 8, rect.bottom + 14), "midright", alpha=int(200 * alpha))

    def _blit_scaled(self, stage, img, k, center, alpha, anchor=None):
        """img'yi center etrafında k kat büyütüp çizer (kamera yaklaşması)."""
        w, h = img.get_size()
        sw, sh = self.size
        cx, cy = center
        if abs(k - 1) < 0.002:
            out, pos = img, (0, 0) if anchor is None else (cx - w // 2, cy - h // 2)
        elif anchor is None:
            # sadece sahnede görünecek parça büyütülür (tam resmi büyütmek pahalı)
            src = pygame.Rect(int(cx - cx / k), int(cy - cy / k), int(math.ceil(sw / k)) + 1, int(math.ceil(sh / k)) + 1).clip(img.get_rect())
            if src.w < 2 or src.h < 2:
                return
            out = pygame.transform.smoothscale(img.subsurface(src), (int(src.w * k) + 1, int(src.h * k) + 1))
            pos = (int(cx + (src.x - cx) * k), int(cy + (src.y - cy) * k))
        else:
            nw, nh = int(w * k), int(h * k)
            out = pygame.transform.smoothscale(img, (nw, nh))
            pos = (int(cx - nw / 2), int(cy - nh / 2))
        if alpha < 255:
            out = out.copy() if out is img else out
            out.set_alpha(alpha)
        stage.blit(out, pos)

    def _style(self):
        """Kartın türüne göre ışık renkleri ve mühür yazısı: (arka ışık, kenar ışığı, mühür, mühür rengi)."""
        k = self.card.kind
        if self.monster:
            return (170, 28, 18), (255, 70, 40), T("⚔ SAVAŞ!", "⚔ FIGHT!"), (190, 30, 20)
        if self.curse:
            return (110, 40, 170), (190, 100, 255), T("☠ LANET!", "☠ CURSED!"), (150, 70, 210)
        if k == CardKind.RACE:
            return (150, 120, 40), (255, 210, 120), T("✦ IRK", "✦ RACE"), (60, 140, 80)
        if k == CardKind.CLASS:
            return (150, 120, 40), (255, 210, 120), T("✦ SINIF", "✦ CLASS"), (50, 90, 170)
        if k == CardKind.ENHANCER:
            if self.card.bonus >= 0:
                return (150, 70, 30), (255, 170, 80), T("✦ GÜÇLENDİRİCİ", "✦ ENHANCER"), (190, 90, 30)
            return (40, 110, 140), (120, 210, 255), T("✦ ZAYIFLATICI", "✦ WEAKENER"), (40, 120, 160)
        return (140, 60, 40), (255, 150, 90), T("+ EK CANAVAR", "+ EXTRA MONSTER"), (120, 70, 40)

    def _draw_monster(self, stage, r):
        """Kartın 3B modeli: karanlıktan dönerek yaklaşır, yerine gelince nefes alır. Canavar kükrer,
        nesneler kendi etrafında döner."""
        sw, sh = self.size
        m = self.model
        back, rim, stamp, stamp_color = self._style()
        arrive = 0.95
        p = ease_out(r / arrive)
        z = 7.0 - 5.6 * p
        k = 1.4 / z
        base_ppu = min(sh * m.size / m.height, sw * 0.6 / m.width)
        ppu = base_ppu * k
        side = 1 if self.card.id % 2 else -1
        yaw = (1 - p) * 2.4 * side
        if m.turntable:
            yaw += r * 1.1
        elif r > arrive:
            yaw += 0.38 * math.sin((r - arrive) * 0.9) * min(1.0, (r - arrive) * 1.5)
        q = r - 1.05                              # kükreme: hızla yükselir, biraz tutar, yavaşça iner
        roar = 0.0 if q < 0 else min(1.0, q / 0.15) if q < 0.15 else 1.0 if q < 0.65 else max(0.0, 1 - (q - 0.65) / 0.45)
        if m.sleeping:
            roar *= 0.3
        floor_y = sh * 0.46 + 0.78 * sh * 0.9 / z
        cx = sw / 2
        bright = clamp01(1.25 - z / 6.0)
        # yerdeki gölge ve arkadaki ışık
        shw = int(max(m.width, m.depth * 0.8) * ppu * 0.85)
        sh_s = pygame.Surface((max(8, shw), max(6, shw // 5)), pygame.SRCALPHA)
        pygame.draw.ellipse(sh_s, (0, 0, 0, int((90 if m.float_h > 0.3 else 160) * p)), sh_s.get_rect())
        stage.blit(sh_s, (cx - sh_s.get_width() / 2, floor_y - sh_s.get_height() / 2))
        glow, gr = addglow(m.height * ppu * 0.75, back, 0.4 * p * (0.8 + 0.2 * math.sin(r * 5)) * (1 + 0.5 * roar))
        stage.blit(glow, (cx - gr, floor_y - m.height * ppu * 0.55 - gr), special_flags=pygame.BLEND_RGB_ADD)
        glows = model3d.render(stage, m, cx, floor_y, ppu, yaw, r + 0.7, roar, bright, rim=rim)
        for gx, gy, color, rad in glows:
            g, grr = addglow(rad, color, 0.85 * bright)
            stage.blit(g, (gx - grr, gy - grr), special_flags=pygame.BLEND_RGB_ADD)
        if r > 1.05:
            self._stamp(stage, stamp, r - 1.05, stamp_color,
                        (int(cx + min(sw * 0.32, max(sw * 0.2, m.width * ppu * 0.5 + 110))), int(floor_y - m.height * ppu * 0.3)))

    def _draw_reveal(self, stage, r):
        sw, sh = self.size
        base = self.portrait
        if self.model is not None:
            self._draw_monster(stage, r)
        elif self.monster or self.curse:
            arrive = 0.95
            p = ease_out(r / arrive)
            z = 7.0 - 5.6 * p                    # uzaktan yakına
            scale = 1.4 / z
            angle = (1 - p) * 1.25 * (1 if self.card.id % 2 else -1)
            if r > arrive:                       # yerine gelince hafifçe sağa sola döner (3B duygusu)
                angle += 0.16 * math.sin((r - arrive) * 1.6) * min(1.0, (r - arrive) * 2)
            breathe = 1 + 0.018 * math.sin(r * 3.2) if r > arrive else 1.0
            roar = r - 1.05
            if 0 <= roar < 0.3:
                breathe *= 1 + 0.06 * math.sin(roar / 0.3 * math.pi)
            w = max(4, int(base.get_width() * scale * breathe))
            h = max(4, int(base.get_height() * scale * breathe))
            img = pygame.transform.smoothscale(base, (w, h))
            img = rotate_y(img, angle)
            floor_y = sh * 0.46 + 0.78 * sh * 0.9 / z
            cx = sw / 2
            bottom = floor_y - 28 * scale - 10 * math.sin(r * 2.1) * (r > arrive)
            # yerdeki gölge
            shw = int(img.get_width() * 0.9)
            sh_s = pygame.Surface((shw, max(6, shw // 7)), pygame.SRCALPHA)
            pygame.draw.ellipse(sh_s, (0, 0, 0, int(150 * p)), sh_s.get_rect())
            stage.blit(sh_s, (cx - shw / 2, floor_y - sh_s.get_height() / 2))
            # arkadaki ışık
            kc = (190, 30, 20) if self.monster else (140, 60, 200)
            glow, gr = addglow(img.get_width() * 0.75, kc, 0.45 * p * (0.8 + 0.2 * math.sin(r * 5)))
            stage.blit(glow, (cx - gr, bottom - img.get_height() / 2 - gr), special_flags=pygame.BLEND_RGB_ADD)
            # karanlıktan çıkış: uzaktayken karartılır
            dark = clamp01(1.25 - z / 6.0)
            if dark < 1:
                img = img.copy()
                v = int(255 * dark)
                img.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
            stage.blit(img, (cx - img.get_width() / 2, bottom - img.get_height()))
            if self.monster and r > 1.05:
                self._stamp(stage, T("⚔ SAVAŞ!", "⚔ FIGHT!"), r - 1.05, (190, 30, 20), (int(cx + img.get_width() * 0.32), int(bottom - img.get_height() * 0.1)))
            if self.curse and r > 0.95:
                self._stamp(stage, T("☠ LANET!", "☠ CURSED!"), r - 0.95, (150, 70, 210), (int(cx + img.get_width() * 0.3), int(bottom - img.get_height() * 0.1)))
        else:
            p = ease_out(r / 0.8)
            scale = 0.35 + 0.65 * p
            w, h = int(base.get_width() * scale), int(base.get_height() * scale)
            img = pygame.transform.smoothscale(base, (max(4, w), max(4, h)))
            img = rotate_y(img, (1 - p) * math.pi * 1.0)
            cx, cy = sw / 2, sh * 0.52 - 18 * math.sin(r * 2.4) * p
            g, gr = addglow(170, (255, 190, 80), 0.4 * p)
            stage.blit(g, (cx - gr, cy - gr), special_flags=pygame.BLEND_RGB_ADD)
            stage.blit(img, (cx - img.get_width() / 2, cy - img.get_height() / 2))

    def _stamp(self, stage, text, r, color, pos):
        """Yere çarpan mühür yazısı (büyükten küçüğe iner)."""
        k = 2.4 - 1.4 * ease_out(r / 0.2)
        f = th.serif(40, True)
        tw = f.measure(text) + 34
        s = pygame.Surface((tw, 62), pygame.SRCALPHA)
        pygame.draw.rect(s, (*th.darken(color, 0.55), 235), s.get_rect(), border_radius=8)
        pygame.draw.rect(s, (*th.lighten(color, 0.3), 255), s.get_rect(), 3, border_radius=8)
        draw.blit_text(s, text, f, (255, 236, 200), (tw // 2, 31), "center", shadow=(0, 0, 0))
        img = pygame.transform.rotozoom(s, -8, k)
        img.set_alpha(int(255 * clamp01(r / 0.12)))
        stage.blit(img, img.get_rect(center=pos))

    def _captions(self, stage, t):
        sw, sh = self.size
        if t < self.t_reveal:
            text = T(f"{self.actor} bela arıyor!", f"{self.actor} looks for trouble!") if self.trouble else \
                T(f"{self.actor} kapıyı tekmeliyor!", f"{self.actor} kicks the door!")
            a = clamp01(t / 0.3)
            draw.blit_text(stage, text, th.serif(30, True), th.GOLD_BRIGHT, (sw // 2, 44), "center", shadow=(0, 0, 0), alpha=int(255 * a))
            return
        r = t - self.t_reveal
        a = clamp01((r - 0.35) / 0.35)
        if a <= 0:
            return
        c = self.card
        band = pygame.Surface((sw, 104), pygame.SRCALPHA)
        for y in range(104):
            band.fill((0, 0, 0, int(190 * (1 - y / 104) ** 1.2)), (0, y, sw, 1))
        stage.blit(band, (0, 0))
        name_color = (255, 120, 100) if self.monster else th.CURSE if self.curse else th.GOLD_BRIGHT
        draw.blit_text(stage, c.title, th.serif(36, True), name_color, (sw // 2, 40), "center", shadow=(0, 0, 0), alpha=int(255 * a))
        if self.monster:
            sub = T(f"Canavar · Seviye {c.level} · {c.treasures} hazine", f"Monster · Level {c.level} · {c.treasures} treasure")
            if c.levels_gained > 1:
                sub += T(f" · yenene {c.levels_gained} seviye", f" · worth {c.levels_gained} levels")
        elif self.curse:
            sub = T(f"{self.actor} lanetlendi: ", f"{self.actor} is cursed: ") + c.describe().split("\n")[0]
        else:
            sub = f"{kind_name(c.kind)} · " + T(f"{self.actor} oyuncusunun eline geçti", f"goes to {self.actor}'s hand")
        draw.blit_text(stage, sub, th.body(16), th.TEXT, (sw // 2, 76), "center", shadow=(0, 0, 0), alpha=int(255 * a))
