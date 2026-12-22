"""Kartlar: parşömen kart yüzünün çizimi ve kartın ekrandaki hareketli hali (CardSprite).

Kart yüzü bir kez çizilip saklanır (dil ya da 'taşınıyor' durumu değişince yeniden çizilir).
CardSprite kartın ekrandaki konumunu tutar ve hedefine yumuşakça kayar: kart elden masaya geçince
sıçramaz, süzülerek gider; yeni çekilen kart desteden uçarak gelir.
"""

import math
import random

import pygame

from .. import lang
from ..lang import T
from ..models import CardKind, DeckType, kind_name, signed, slot_name
from . import assets, core, draw
from . import theme as th
from .widgets import approach

CARD_W, CARD_H = 124, 176
_faces = {}


# =================================================================== KART YÜZÜ

def _header_text(c):
    if c.kind == CardKind.MONSTER:
        return T("CANAVAR · ÖLÜ", "MONSTER · UNDEAD") if c.undead else T("CANAVAR", "MONSTER")
    if c.kind == CardKind.ITEM:
        return slot_name(c.slot).upper() + (T(" · BÜYÜK", " · BIG") if c.big else "")
    return kind_name(c.kind).upper()


def _big_value(c):
    k = c.kind
    if k == CardKind.MONSTER:
        return str(c.level)
    if k == CardKind.ITEM:
        return f"+{c.bonus}" if c.bonus > 0 else ("🏃" if c.flee_bonus > 0 else None)
    if k == CardKind.ONE_SHOT:
        return "🏃" if c.auto_escape else f"+{c.bonus}"
    return {CardKind.ENHANCER: signed(c.bonus), CardKind.LEVEL_UP: "+1", CardKind.CURSE: "☠",
            CardKind.RACE: "⚑", CardKind.CLASS: "⚔", CardKind.WANDERING_MONSTER: "+1"}.get(k)


def _footer_text(c):
    if c.kind == CardKind.MONSTER:
        s = T(f"Hazine: {c.treasures}", f"Treasure: {c.treasures}")
        if c.levels_gained > 1:
            s += T(f" · {c.levels_gained} Sv", f" · {c.levels_gained} Lv")
        return s
    if c.kind in (CardKind.ITEM, CardKind.ONE_SHOT):
        return T(f"{c.gold} Altın", f"{c.gold} Gold") if c.gold > 0 else T("Değersiz", "Worthless")
    if c.kind == CardKind.ENHANCER:
        mod = signed(c.treasure_mod) if c.treasure_mod else "0"
        return T(f"Hazine {mod}", f"Treasure {mod}")
    return ""


def tooltip_text(c):
    return f"{c.title}  [{kind_name(c.kind)}]\n\n{c.describe()}"


def face(c, dimmed=False):
    """Kartın yüzü (CARD_W × CARD_H, saydam köşeli)."""
    key = (c.id, c.name, lang.current(), dimmed)
    surf = _faces.get(key)
    if surf is None:
        if len(_faces) > 800:
            _faces.clear()
        surf = _faces[key] = _draw_face(c, dimmed)
    return surf


def _draw_face(c, dimmed):
    s = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
    kc = th.kind_color(c.kind)
    x1, y1, x2, y2 = 0, 0, CARD_W - 1, CARD_H - 1
    w = CARD_W
    treasure = c.deck == DeckType.TREASURE

    draw.rrect(s, th.PARCHMENT, (0, 0, CARD_W, CARD_H), 10)
    s.blit(draw.gradient(CARD_W - 6, CARD_H - 6, th.PARCHMENT_LIGHT, th.mix(th.PARCHMENT_LIGHT, th.PARCHMENT, 0.7), 8), (3, 3))

    # başlık kurdelesi
    hy = 5
    pygame.draw.rect(s, kc, (1, hy, w - 2, 18))
    pygame.draw.line(s, th.GOLD_BRIGHT, (1, hy), (w - 2, hy))
    pygame.draw.line(s, th.GOLD_BRIGHT, (1, hy + 18), (w - 2, hy + 18))
    pygame.draw.polygon(s, th.PARCHMENT_DARK, [(0, hy), (6, hy + 9), (0, hy + 18)])
    pygame.draw.polygon(s, th.PARCHMENT_DARK, [(w - 1, hy), (w - 7, hy + 9), (w - 1, hy + 18)])
    draw.blit_text(s, _header_text(c), th.body(10, True), th.PARCHMENT_LIGHT, (w // 2, hy + 9), "center")

    # kartın adı (gerekirse iki satır)
    nf = th.serif(13, True)
    lines = th.wrap(c.title, nf, w - 12)
    if len(lines) > 2:
        nf = th.serif(12, True)
        lines = th.wrap(c.title, nf, w - 12)[:2]
    lh = nf.height - 2
    ny = hy + 21
    for i, line in enumerate(lines):
        draw.blit_text(s, line, nf, th.INK, (w // 2, ny + i * lh), "midtop")
    y = ny + len(lines) * lh + 3

    big = _big_value(c)
    img = assets.card_art(c.name)
    if img is not None:
        iw, ih = img.get_size()
        ax = (w - iw) // 2
        pygame.draw.rect(s, th.GOLD_DARK, (ax - 2, y - 2, iw + 4, ih + 4), 2)
        s.blit(img, (ax, y))
        if big:
            _badge(s, c, ax + iw - 6, y + ih - 4, 14, kc, big, treasure, 13)
        y += ih + 6
    else:
        if big:
            _badge(s, c, w // 2, y + 18, 17, kc, big, treasure, 17)
        y += 40

    # açıklama (sığmayan kısmı '…' ile kısaltılır; tamamı ipucu balonunda)
    df = th.body(10)
    dlh = df.height - 1
    max_lines = max(0, (y2 - 18 - y) // dlh)
    dl = th.wrap(c.describe(), df, w - 14)
    if len(dl) > max_lines:
        dl = dl[:max_lines]
        if dl:
            dl[-1] = dl[-1].rstrip(" .") + "…"
    for i, line in enumerate(dl):
        draw.blit_text(s, line, df, th.INK_DIM, (w // 2, y + i * dlh), "midtop")

    footer = _footer_text(c)
    if footer:
        draw.blit_text(s, footer, th.body(10, True), th.darken(kc, 0.1), (w // 2, y2 - 9), "center")

    if dimmed:   # taşınıyor ama kuşanılmamış
        shade = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
        pygame.draw.rect(shade, (*th.STONE_DARK, 120), shade.get_rect(), border_radius=10)
        s.blit(shade, (0, 0))
        my = CARD_H // 2
        pygame.draw.rect(s, th.STONE_DARK, (0, my - 12, CARD_W, 24))
        pygame.draw.line(s, th.GOLD_DARK, (0, my - 12), (CARD_W, my - 12))
        pygame.draw.line(s, th.GOLD_DARK, (0, my + 11), (CARD_W, my + 11))
        draw.blit_text(s, T("TAŞINIYOR", "CARRIED"), th.serif(12, True), th.TEXT, (CARD_W // 2, my), "center")

    # çerçeve
    pygame.draw.rect(s, th.card_frame(c.kind), (0, 0, CARD_W, CARD_H), 2, border_radius=10)
    return s


def _badge(s, card, cx, cy, r, kc, text, treasure, size):
    """Kapı kartında balmumu mühür, hazine kartında altın halkalı madalyon."""
    if treasure:
        pygame.draw.circle(s, th.GOLD, (cx, cy), r + 2)
        pygame.draw.circle(s, th.GOLD_DARK, (cx, cy), r + 2, 1)
        pygame.draw.circle(s, kc, (cx, cy), r - 2)
        pygame.draw.circle(s, th.darken(th.GOLD_DARK, 0.3), (cx, cy), r - 2, 1)
    else:
        rnd = random.Random(card.id * 7919)   # her kartın mührü kendine özgü ama sabit
        pts = []
        for i in range(24):
            a = math.pi * 2 * i / 24
            rr = (r + 1) * (0.92 + rnd.random() * 0.12)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        pygame.draw.polygon(s, kc, pts)
        pygame.draw.polygon(s, th.darken(kc, 0.4), pts, 1)
        pygame.draw.circle(s, th.darken(kc, 0.35), (cx, cy), r - 4, 1)
    f = th.body(size, True)
    draw.blit_text(s, text, f, th.darken(kc, 0.7), (cx + 1, cy + 1), "center")
    draw.blit_text(s, text, f, th.PARCHMENT_LIGHT, (cx, cy), "center")


# =================================================================== EKRANDAKİ KART

class CardSprite:
    """Ekrandaki bir kart: konumu hedefine kayar, fare üstündeyken yükselir, seçiliyken parlar."""

    def __init__(self, card, pos):
        self.card = card
        self.x, self.y = pos
        self.tx, self.ty = pos
        self.lift = 0.0          # yukarı kalkma (fare üstünde / seçili)
        self.scale = 1.0
        self.selected = False
        self.dimmed = False
        self.interactive = False
        self.hover = False
        self.target_mark = False  # geliştiricinin oynanacağı canavar
        self.appear = 1.0         # 0 → 1: yeni gelen kart (hafif büyüyerek belirir)
        self.alive = True

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y - self.lift), CARD_W, CARD_H)

    @property
    def home_rect(self):
        return pygame.Rect(int(self.tx), int(self.ty), CARD_W, CARD_H)

    def update(self, dt):
        self.x = approach(self.x, self.tx, dt, 6)
        self.y = approach(self.y, self.ty, dt, 6)
        want = 14 if self.selected else 8 if (self.hover and self.interactive) else 4 if self.hover else 0
        self.lift = approach(self.lift, want, dt, 16)
        self.appear = approach(self.appear, 1.0, dt, 7)

    def draw(self, surf):
        r = self.rect
        surf.blit(draw.soft_shadow(CARD_W, CARD_H, 10, 7 + int(self.lift / 3), 130), (r.x - 7, r.y - 3 + int(self.lift / 2)))
        if self.selected:
            sel = th.selection()
            pulse = 0.75 + 0.25 * math.sin(core.app.now * 4)
            surf.blit(draw.glow_rect(CARD_W, CARD_H, 10, sel, 12, int(230 * pulse)), (r.x - 12, r.y - 12))
        elif self.target_mark:
            surf.blit(draw.glow_rect(CARD_W, CARD_H, 10, th.TORCH, 12, 220), (r.x - 12, r.y - 12))
        img = face(self.card, self.dimmed)
        if self.appear < 0.98:
            k = 0.85 + 0.15 * self.appear
            img = pygame.transform.smoothscale(img, (int(CARD_W * k), int(CARD_H * k)))
            img.set_alpha(int(255 * min(1.0, self.appear * 1.6)))
            surf.blit(img, img.get_rect(center=r.center))
        else:
            surf.blit(img, r.topleft)
        if self.selected:
            pygame.draw.rect(surf, th.selection(), r, 3, border_radius=10)
        elif self.target_mark:
            pygame.draw.rect(surf, th.TORCH, r, 3, border_radius=10)
        if self.hover:
            if self.interactive:
                core.app.hand_cursor = True
            core.app.show_tooltip(("card", self.card.id), lambda: tooltip_text(self.card), r)


class CardRow:
    """Kartları (ve aralarındaki yazıları) yan yana dizen alan. Sığmazsa kartlar üst üste biner.

    entries: [("card", CardSprite) | ("label", metin, renk, yazı_tipi)]."""

    GAP = 8

    def __init__(self, texture=None):
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.entries = []
        self.texture = texture
        self.on_click = None        # f(sprite, çift_tık_mı)
        self._last_click = (None, 0.0)
        self.hovered = None
        self._label_pos = {}

    @property
    def sprites(self):
        return [e[1] for e in self.entries if e[0] == "card"]

    def layout(self):
        """Kartların hedef konumlarını hesaplar (alan genişliğine göre sıkıştırarak)."""
        r = self.rect
        labels_w = sum(_label_w(e) for e in self.entries if e[0] == "label")
        n = len(self.sprites)
        avail = r.w - 16 - labels_w - self.GAP * len([e for e in self.entries if e[0] == "label"])
        step = CARD_W + self.GAP
        if n > 1 and n * step - self.GAP > avail:
            step = max(34, (avail - CARD_W) / (n - 1))
        x = r.x + 8
        y = r.y + (r.h - CARD_H) // 2 + 6
        last_card = None
        for e in self.entries:
            if e[0] == "card":
                e[1].tx, e[1].ty = x, y
                last_card = e[1]
                x += step
            else:
                if last_card is not None:
                    x = last_card.tx + CARD_W + self.GAP
                    last_card = None
                lines = e[1].split("\n")
                self._label_pos[id(e)] = (x + 4, r.y + (r.h - len(lines) * e[3].height) // 2 + 6)
                x += _label_w(e) + self.GAP

    def handle(self, e):
        if e.type == pygame.MOUSEMOTION:
            self._hover(e.pos)
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            s = self._at(e.pos)
            if s is not None and self.on_click:
                last, t = self._last_click
                double = last == s.card.id and core.app.now - t < 0.4
                self._last_click = (None if double else s.card.id, core.app.now)
                self.on_click(s, double)
                return True
        return False

    def _at(self, pos):
        for s in reversed(self._draw_order()):
            if s.rect.collidepoint(pos) or s.home_rect.collidepoint(pos):
                return s
        return None

    def _hover(self, pos):
        h = self._at(pos) if self.rect.collidepoint(pos) else None
        for s in self.sprites:
            s.hover = s is h
        self.hovered = h

    def _draw_order(self):
        sp = self.sprites
        return [s for s in sp if not s.hover] + [s for s in sp if s.hover]

    def update(self, dt):
        self.layout()
        if not self.rect.collidepoint(core.app.mouse) and self.hovered is not None:
            self._hover(core.app.mouse)
        for s in self.sprites:
            s.update(dt)

    def draw_cards(self, surf):
        for e in self.entries:
            if e[0] == "label":
                x, y = self._label_pos.get(id(e), (self.rect.x + 8, self.rect.y + 12))
                draw.text_lines(surf, e[1].split("\n"), e[3], e[2], x, y, shadow=(0, 0, 0))
        for s in self._draw_order():
            s.draw(surf)


def _label_w(e):
    return max(e[3].measure(line) for line in e[1].split("\n"))
