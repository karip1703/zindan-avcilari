"""Karakter penceresi: ortada oyuncunun 3B karakteri, çevresinde kuşandığı eşyaların yuvaları.

Karakter ırkına, sınıfına ve kuşandığı eşyalara göre kurulur (hero3d.py) ve her değişiklikte yenilenir.
Fareyle sürükleyince döner, bırakınca kendi kendine yavaşça dönmeye devam eder.
Kendi karakterinde bir yuvaya çift tıklayınca o eşya çıkarılır; başkalarınınkine sadece bakılır.
Çift el eşyası kuşanılınca öteki el yuvasında aynı eşya yarı saydam görünür (iki eli de tutuyor).
"""

import math

import pygame

from ..lang import T
from ..models import Slot
from . import assets, core, draw, model3d
from . import theme as th
from .cinema import addglow
from .dialogs import Dialog
from .hero3d import hero
from .widgets import Button

W, H = 860, 610
SLOT_W, SLOT_H = 214, 84


class CharacterDialog(Dialog):
    def __init__(self, view, index):
        super().__init__("", W, H)
        self.view = view
        self.index = index
        self.close = self.add(Button(T("Kapat", "Close"), th.ACCENT_PLAY, self.cancel, (0, 0, 120, 36)), W - 144, H - 52)
        self.default = self.close
        self.sig = None
        self.model = None
        self.yaw = 0.5
        self.spin = 0.0           # sürükleme sonrası kalan dönme hızı
        self.dragging = False
        self.idle = 9.0           # son sürüklemeden beri geçen süre
        self.anim_t = 0.0
        self.slots = []           # [(rect, kart, saydam)]
        self.hover = None
        self.last_click = (None, 0.0)

    # ------------------------------------------------------------------ veri

    @property
    def player(self):
        return self.view._player_at(self.index)

    @property
    def editable(self):
        p = self.player
        return p is not None and p is self.view.viewer and not p.is_ai and self.view.game.phase.name != "GAME_OVER"

    def _refresh_model(self):
        p = self.player
        if p is None:
            return
        race = p.race_card.name if p.race_card else None
        cls = p.class_card.name if p.class_card else None
        sig = (race, cls, tuple(sorted(c.name for c in p.equipped)))
        if sig != self.sig:
            self.sig = sig
            self.model = hero(race, cls, p.equipped)

    # ------------------------------------------------------------------ olaylar

    def stage_rect(self):
        r = self.rect
        return pygame.Rect(r.x + 258, r.y + 96, W - 516, 412)

    def handle(self, e):
        self.layout()
        st = self.stage_rect()
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for rect, card, ghost in self.slots:
                if rect.collidepoint(e.pos):
                    last, t0 = self.last_click
                    if last is card and core.app.now - t0 < 0.4 and self.editable and not ghost:
                        self.view.do({"A": "equip", "Card": card.id})
                        self.last_click = (None, 0.0)
                    else:
                        self.last_click = (card, core.app.now)
                    return True
            if st.collidepoint(e.pos):
                self.dragging = True
                self.spin = 0.0
                return True
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.dragging:
            self.dragging = False
            self.idle = 0.0
            return True
        if e.type == pygame.MOUSEMOTION:
            if self.dragging:
                self.yaw += e.rel[0] * 0.012
                self.spin = e.rel[0] * 0.6
                return True
            self.hover = next((c for rect, c, g in self.slots if rect.collidepoint(e.pos)), None)
        return super().handle(e)

    def update(self, dt):
        super().update(dt)
        self.anim_t += dt
        if self.player is None:
            self.cancel()
            return
        if not self.dragging:
            self.idle += dt
            self.yaw += self.spin * dt
            self.spin *= max(0.0, 1 - dt * 2.5)
            if self.idle > 1.5:
                self.yaw += dt * 0.35 * min(1.0, (self.idle - 1.5))

    # ------------------------------------------------------------------ çizim

    def draw_content(self, surf):
        p = self.player
        if p is None:
            return
        self._refresh_model()
        r = self.rect
        g = self.view.game
        title = T(f"🧍 {p.name} — Karakter", f"🧍 {p.name} — Character")
        draw.blit_text(surf, title, th.serif(21, True), th.GOLD_BRIGHT, (r.centerx, r.y + 14), "midtop", shadow=(0, 0, 0))
        race = p.race_card.title if p.race_card else T("İnsan", "Human")
        cls = p.class_card.title if p.class_card else T("Sınıfsız", "No class")
        draw.blit_text(surf, f"{race} · {cls} · " + T(f"Seviye {p.level}", f"Level {p.level}"), th.body(14), th.TEXT,
                       (r.centerx, r.y + 60), "center")
        draw.divider(surf, r.x + 40, r.right - 40, r.y + 76, diamond_at=(W - 80) / 2)
        self._draw_stage(surf)
        self._draw_slots(surf, p)
        self._draw_stats(surf, p, g)

    def _draw_stage(self, surf):
        st = self.stage_rect()
        s = pygame.Surface(st.size)
        s.blit(draw.gradient(st.w, st.h, (36, 30, 27), (10, 8, 8), 10), (0, 0))
        glow, gr = addglow(210, (120, 90, 50), 0.5)
        s.blit(glow, (st.w // 2 - gr, st.h - 130 - gr), special_flags=pygame.BLEND_RGB_ADD)
        floor = pygame.Rect(40, st.h - 72, st.w - 80, 46)
        pygame.draw.ellipse(s, (52, 44, 38), floor)
        pygame.draw.ellipse(s, th.GOLD_DARK, floor, 2)
        m = self.model
        if m is not None:
            ppu = min((st.h - 96) / m.height, st.w * 0.78 / m.width)
            for gx, gy, c, rad in model3d.render(s, m, st.w / 2, st.h - 49, ppu, self.yaw, self.anim_t, 0.0, rim=(255, 200, 120)):
                gg, grr = addglow(rad, c, 0.8)
                s.blit(gg, (gx - grr, gy - grr), special_flags=pygame.BLEND_RGB_ADD)
        s.blit(draw.vignette(st.w, st.h, 120), (0, 0))
        surf.blit(s, st.topleft)
        pygame.draw.rect(surf, th.GOLD_DARK, st, 2, border_radius=10)
        if st.collidepoint(pygame.mouse.get_pos()) or self.dragging:
            core.app.hand_cursor = True
        draw.blit_text(surf, T("◀  sürükleyerek çevir  ▶", "◀  drag to rotate  ▶"), th.body(12), th.TEXT_DIM,
                       (st.centerx, st.bottom - 14), "center")

    def _slot(self, surf, rect, label, card, ghost=False, usable=True):
        draw.rrect(surf, (24, 18, 14), rect, 8)
        on = card is not None
        hover = on and self.hover is card and not ghost
        pygame.draw.rect(surf, th.GOLD_BRIGHT if hover else th.GOLD if on and not ghost else th.GOLD_DARK, rect,
                         2 if on and not ghost else 1, border_radius=8)
        draw.blit_text(surf, label, th.body(11, True), th.GOLD, (rect.x + 10, rect.y + 6))
        if not on:
            cy = rect.y + 48 if rect.h >= 70 else rect.centery
            draw.blit_text(surf, T("— boş —", "— empty —"), th.body(13 if rect.h >= 70 else 12), th.TEXT_DIM, (rect.centerx, cy), "center")
            return
        self.slots.append((rect, card, ghost))
        big = rect.h >= 70
        aw, ah = (78, 45) if big else (52, 30)
        art = assets.card_art(card.name)
        layer = pygame.Surface(rect.size, pygame.SRCALPHA)
        ay = 26 if big else (rect.h - ah) // 2
        if art is not None:
            layer.blit(pygame.transform.smoothscale(art, (aw, ah)), (10 if big else 6, ay))
            pygame.draw.rect(layer, th.GOLD_DARK, (10 if big else 6, ay, aw, ah), 1)
        tx = (10 if big else 6) + aw + 8
        name_font = th.serif(14, True) if big else th.body(13, True)
        name = card.title
        while name_font.measure(name) > rect.w - tx - 8 and len(name) > 4:
            name = name[:-2] + "…" if not name.endswith("…") else name[:-2] + "…"
        draw.blit_text(layer, name, name_font, th.GOLD_BRIGHT, (tx, 30 if big else rect.h // 2), "topleft" if big else "midleft")
        if big:
            parts = []
            if card.bonus:
                parts.append(T(f"+{card.bonus} güç", f"+{card.bonus} power"))
            if card.flee_bonus:
                parts.append(T(f"+{card.flee_bonus} kaçma", f"+{card.flee_bonus} escape"))
            if card.big:
                parts.append(T("Büyük", "Big"))
            if ghost:
                parts = [T("(iki elle tutuluyor)", "(held in both hands)")]
            elif not usable:
                parts = [T("kullanılamıyor!", "can't use!")]
            draw.blit_text(layer, " · ".join(parts), th.body(12), th.LOSE if not usable and not ghost else th.WIN if not ghost else th.TEXT_DIM,
                           (tx, 52))
        if ghost:
            layer.set_alpha(95)
        surf.blit(layer, rect.topleft)
        if hover:
            core.app.hand_cursor = self.editable
            core.app.show_tooltip(("char", card.id), lambda c=card: f"{c.title}\n{c.describe()}", rect)

    def _draw_slots(self, surf, p):
        self.slots = []
        r = self.rect
        eq = p.equipped
        by_slot = lambda s: [c for c in eq if c.slot == s]
        L, R = r.x + 24, r.right - 24 - SLOT_W
        top = r.y + 96
        for i, (slot, label) in enumerate(((Slot.HEAD, T("BAŞLIK", "HEADGEAR")), (Slot.ARMOR, T("ZIRH", "ARMOR")),
                                           (Slot.FEET, T("AYAKKABI", "FOOTGEAR")))):
            cs = by_slot(slot)
            self._slot(surf, pygame.Rect(L, top + i * 98, SLOT_W, SLOT_H), label, cs[0] if cs else None,
                       usable=not cs or p.can_use(cs[0]))
        two = by_slot(Slot.TWO_HANDS)
        one = by_slot(Slot.ONE_HAND)
        if two:
            self._slot(surf, pygame.Rect(R, top, SLOT_W, SLOT_H), T("SAĞ EL · ÇİFT EL", "RIGHT HAND · TWO HANDS"), two[0],
                       usable=p.can_use(two[0]))
            self._slot(surf, pygame.Rect(R, top + 98, SLOT_W, SLOT_H), T("SOL EL · ÇİFT EL", "LEFT HAND · TWO HANDS"), two[0], ghost=True)
        else:
            shields = [c for c in one if "Kalkan" in c.name]
            others = [c for c in one if c not in shields]
            order = others + shields
            right = order[0] if order and (others or len(shields) > 1) else None
            left = order[1] if len(order) > 1 else (order[0] if order and right is None else None)
            self._slot(surf, pygame.Rect(R, top, SLOT_W, SLOT_H), T("SAĞ EL", "RIGHT HAND"), right, usable=right is None or p.can_use(right))
            self._slot(surf, pygame.Rect(R, top + 98, SLOT_W, SLOT_H), T("SOL EL", "LEFT HAND"), left, usable=left is None or p.can_use(left))
        acc = by_slot(Slot.NONE)
        draw.blit_text(surf, T("AKSESUARLAR", "ACCESSORIES"), th.body(11, True), th.GOLD, (R + 10, top + 200))
        rows = max(2, min(4, len(acc)))
        h = 40 if rows <= 2 else 30
        for i in range(rows):
            self._slot(surf, pygame.Rect(R, top + 218 + i * (h + 6), SLOT_W, h), "", acc[i] if i < len(acc) else None,
                       usable=i >= len(acc) or p.can_use(acc[i]))
        draw.blit_text(surf, T("IRK / SINIF", "RACE / CLASS"), th.body(11, True), th.GOLD, (L + 10, top + 296))
        for i, (card, empty) in enumerate(((p.race_card, T("İnsan (ırk kartı yok)", "Human (no race card)")),
                                           (p.class_card, T("— sınıf yok —", "— no class —")))):
            rect = pygame.Rect(L, top + 314 + i * 46, SLOT_W, 40)
            if card is None:
                draw.rrect(surf, (24, 18, 14), rect, 6)
                pygame.draw.rect(surf, th.GOLD_DARK, rect, 1, border_radius=6)
                draw.blit_text(surf, empty, th.body(12), th.TEXT_DIM, rect.center, "center")
            else:
                self._slot(surf, rect, "", card)
        if self.editable and eq:
            draw.blit_text(surf, T("(çift tık: eşyayı çıkar)", "(double-click: unequip)"), th.body(11), th.TEXT_DIM,
                           (R + SLOT_W, top + 200), "topright")

    def _draw_stats(self, surf, p, g):
        r = self.rect
        bar = pygame.Rect(r.x + 24, r.bottom - 92, W - 48, 32)
        value = sum(c.gold for c in p.equipped)
        text = T(f"⚔ Savaş gücü {p.base_strength}  (seviye {p.level} + eşya +{p.gear_bonus}"
                 + (" + Ork +1" if p.race.name == "ORK" else "") + f")     🏃 Kaçma +{p.flee_bonus_total}     💰 Eşya değeri {value} altın",
                 f"⚔ Combat strength {p.base_strength}  (level {p.level} + gear +{p.gear_bonus}"
                 + (" + Orc +1" if p.race.name == "ORK" else "") + f")     🏃 Escape +{p.flee_bonus_total}     💰 Gear value {value} gold")
        draw.blit_text(surf, text, th.body(14, True), th.TEXT, (bar.x + 4, bar.centery), "midleft")
        carried = [c for c in p.carried if c not in p.equipped]
        if carried:
            names = ", ".join(c.title for c in carried[:4]) + ("…" if len(carried) > 4 else "")
            draw.blit_text(surf, T(f"Takılı değil: {names}", f"Not equipped: {names}"), th.body(12), th.TEXT_DIM,
                           (bar.x + 4, bar.bottom + 18), "midleft")
