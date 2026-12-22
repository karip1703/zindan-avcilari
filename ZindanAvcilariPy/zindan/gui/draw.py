"""Çizim yardımcıları: yuvarlak köşeli kutular, renk geçişleri, parıltı, gölgeli yazı, süslemeler."""

import math

import pygame

from . import theme as th

_cache = {}


def _cached(key, make):
    surf = _cache.get(key)
    if surf is None:
        if len(_cache) > 600:
            _cache.clear()
        surf = _cache[key] = make()
    return surf


def rrect(surf, color, rect, r=0, width=0):
    """Yuvarlak köşeli dikdörtgen. color dört elemanlıysa (saydamlık) yarı saydam çizilir."""
    rect = pygame.Rect(rect)
    if len(color) == 4 and color[3] < 255:
        tmp = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(tmp, color, tmp.get_rect(), width, border_radius=r)
        surf.blit(tmp, rect.topleft)
    else:
        pygame.draw.rect(surf, color[:3], rect, width, border_radius=r)


def _mask(w, h, r):
    def make():
        m = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(m, (255, 255, 255, 255), (0, 0, w, h), border_radius=r)
        return m
    return _cached(("mask", w, h, r), make)


def gradient(w, h, top, bottom, r=0, horizontal=False):
    """Yukarıdan aşağı (ya da soldan sağa) renk geçişi; r verilirse köşeler yuvarlatılır."""
    def make():
        n = w if horizontal else h
        strip = pygame.Surface((n, 1) if horizontal else (1, n))
        for i in range(n):
            c = th.mix(top, bottom, i / max(1, n - 1))
            strip.set_at((i, 0) if horizontal else (0, i), c)
        s = pygame.transform.scale(strip, (w, h)).convert_alpha()
        if r:
            s.blit(_mask(w, h, r), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        return s
    return _cached(("grad", w, h, top, bottom, r, horizontal), make)


def glow(radius, color, strength=1.0):
    """Yuvarlak, kenarlara doğru sönen ışık."""
    def make():
        d = radius * 2
        s = pygame.Surface((d, d), pygame.SRCALPHA)
        for i in range(radius, 0, -1):
            t = i / radius
            a = int(255 * strength * (1 - t) ** 1.8)
            pygame.draw.circle(s, (*color, a), (radius, radius), i)
        return s
    return _cached(("glow", radius, color, round(strength, 2)), make)


def soft_shadow(w, h, r, spread=8, alpha=110):
    """Kutunun altına düşen yumuşak gölge (kutudan spread kadar büyük)."""
    def make():
        s = pygame.Surface((w + spread * 2, h + spread * 2), pygame.SRCALPHA)
        for i in range(spread, 0, -1):
            a = int(alpha * (1 - i / spread) ** 2 / 2) + 2
            pygame.draw.rect(s, (0, 0, 0, a), (spread - i, spread - i, w + i * 2, h + i * 2), border_radius=r + i)
        pygame.draw.rect(s, (0, 0, 0, alpha), (spread, spread, w, h), border_radius=r)
        return s
    return _cached(("shadow", w, h, r, spread, alpha), make)


def glow_rect(w, h, r, color, spread=10, alpha=200):
    """Dikdörtgen çevresinde parıltı (seçili kart, sırası gelen oyuncu)."""
    def make():
        s = pygame.Surface((w + spread * 2, h + spread * 2), pygame.SRCALPHA)
        for i in range(spread, 0, -1):
            a = int(alpha * (1 - i / spread) ** 1.6)
            pygame.draw.rect(s, (*color, a), (spread - i, spread - i, w + i * 2, h + i * 2), 2, border_radius=r + i)
        return s
    return _cached(("glowrect", w, h, r, color, spread, alpha), make)


def blit_text(surf, s, f, color, pos, anchor="topleft", shadow=None, alpha=255):
    """Yazı çizer ve kapladığı alanı döndürür. shadow: gölge rengi (1 piksel sağ-aşağı)."""
    img = th.text(s, f, color)
    rect = img.get_rect(**{anchor: pos})
    if shadow is not None:
        sh = th.text(s, f, shadow)
        if alpha < 255:
            sh = sh.copy()
            sh.set_alpha(alpha)
        surf.blit(sh, rect.move(1, 1))
    if alpha < 255:
        img = img.copy()
        img.set_alpha(alpha)
    surf.blit(img, rect)
    return rect


def text_lines(surf, lines, f, color, x, y, anchor="left", shadow=None, line_h=None):
    """Birden çok satır; anchor: left / center / right (x'e göre)."""
    lh = line_h or f.height
    for i, line in enumerate(lines):
        pos = {"left": "topleft", "center": "midtop", "right": "topright"}[anchor]
        blit_text(surf, line, f, color, (x, y + i * lh), pos, shadow)
    return y + len(lines) * lh


def divider(surf, x1, x2, y, diamond_at=None):
    """Altın renkli süslü ayraç: kenarlara doğru sönen çizgi ve küçük bir elmas."""
    w = int(x2 - x1)
    if w < 10:
        return

    def make():
        s = pygame.Surface((w, 1), pygame.SRCALPHA)
        for i in range(w):
            t = i / max(1, w - 1)
            strength = min(1.0, (1 - abs(t - 0.5) * 2) / 0.6)
            c = th.GOLD_BRIGHT if 0.35 < t < 0.65 else th.GOLD
            s.set_at((i, 0), (*c, int(220 * strength)))
        return s
    surf.blit(_cached(("divider", w), make), (x1, y))
    cx = x1 + (diamond_at if diamond_at is not None else min(60, w / 2))
    pygame.draw.polygon(surf, th.GOLD_BRIGHT, [(cx, y - 3), (cx + 3, y), (cx, y + 3), (cx - 3, y)])


def ornate_header(surf, s, f, x, y, w, center=False):
    """Bölüm başlığı: gölgeli altın serif yazı ve altında süslü çizgi. Yüksekliği döndürür."""
    if center:
        blit_text(surf, s, f, th.GOLD, (x + w // 2, y), "midtop", shadow=(0, 0, 0))
    else:
        blit_text(surf, s, f, th.GOLD, (x + 4, y), "topleft", shadow=(0, 0, 0))
    ly = y + f.height + 1
    divider(surf, x + 4, x + w - 4, ly)
    return f.height + 5


def crossed_swords(surf, cx, cy, size):
    """Başlığın iki yanındaki çapraz kılıçlar."""
    for angle in (-45, 45):
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)

        def p(x, y):
            return cx + x * ca - y * sa, cy + x * sa + y * ca

        blade = [p(-2, size * 0.55), p(-2, -size * 0.8), p(0, -size), p(2, -size * 0.8), p(2, size * 0.55)]
        pygame.draw.polygon(surf, th.lighten(th.TEXT, 0.2), blade)
        pygame.draw.polygon(surf, th.TEXT_DIM, blade, 1)
        guard = [p(-size * 0.35, size * 0.5), p(size * 0.35, size * 0.5), p(size * 0.35, size * 0.5 + 3), p(-size * 0.35, size * 0.5 + 3)]
        pygame.draw.polygon(surf, th.GOLD, guard)
        grip = [p(-1.5, size * 0.5 + 3), p(1.5, size * 0.5 + 3), p(1.5, size * 0.85 + 3), p(-1.5, size * 0.85 + 3)]
        pygame.draw.polygon(surf, th.GOLD, grip)


def title_text(surf, cx, cy, s, f):
    """Büyük oyun başlığı: sıcak parıltı, koyu dış çizgi, altın yazı ve iki yanda çapraz kılıçlar."""
    img = th.text(s, f, th.GOLD_BRIGHT)
    rect = img.get_rect(center=(cx, cy))
    g = glow(max(rect.w // 2 + 40, 60), th.TORCH, 0.22)
    surf.blit(pygame.transform.smoothscale(g, (rect.w + 120, rect.h + 60)), (rect.x - 60, rect.y - 30))
    surf.blit(th.text(s, f, (0, 0, 0)), rect.move(3, 3))
    edge = th.text(s, f, (58, 42, 8))
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1), (-2, 0), (2, 0), (0, -2), (0, 2)):
        surf.blit(edge, rect.move(dx, dy))
    surf.blit(th.text(s, f, th.GOLD), rect.move(0, 1))
    surf.blit(img, rect)
    crossed_swords(surf, rect.left - 26, cy, 18)
    crossed_swords(surf, rect.right + 26, cy, 18)


def scaled(img, w, h):
    """Resmin w×h boyutuna yumuşak ölçeklenmiş hali (önbellekli)."""
    return _cached(("scaled", id(img), w, h), lambda: pygame.transform.smoothscale(img, (w, h)))


def cover(img, w, h):
    """Resmi alanı tamamen kaplayacak şekilde ölçekler ve ortadan kırpar."""
    def make():
        iw, ih = img.get_size()
        k = max(w / iw, h / ih)
        s = pygame.transform.smoothscale(img, (max(w, math.ceil(iw * k)), max(h, math.ceil(ih * k))))
        r = pygame.Rect(0, 0, w, h)
        r.center = s.get_rect().center
        return s.subsurface(r).copy()
    return _cached(("cover", id(img), w, h), make)


def vignette(w, h, strength=150):
    """Kenarlara doğru kararan çerçeve (ekranın köşeleri loş görünsün)."""
    def make():
        small = pygame.Surface((64, 40), pygame.SRCALPHA)
        for y in range(40):
            for x in range(64):
                dx, dy = (x - 31.5) / 32, (y - 19.5) / 20
                d = min(1.0, math.sqrt(dx * dx + dy * dy))
                small.set_at((x, y), (0, 0, 0, int(strength * max(0.0, d - 0.55) / 0.45)))
        return pygame.transform.smoothscale(small, (w, h))
    return _cached(("vignette", w, h, strength), make)
