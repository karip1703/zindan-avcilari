"""Arayüz parçaları: düğme, yazı kutusu, sayı seçici, onay kutusu, liste, kaydırılabilir metin, günlük.

Her parçanın bir alanı (rect) vardır ve üç işi yapar:
    handle(olay) → fare/klavye olayını işler,  update(dt) → animasyonu ilerletir,  draw(yüzey) → kendini çizer.
"""

import math

import pygame

from . import core, draw
from . import theme as th


def approach(value, target, dt, speed=12.0):
    """value'yu target'a yumuşakça yaklaştırır (animasyonlar için)."""
    k = min(1.0, dt * speed)
    return value + (target - value) * k


class Widget:
    def __init__(self, rect=(0, 0, 0, 0)):
        self.rect = pygame.Rect(rect)
        self.visible = True
        self.enabled = True

    def handle(self, e):
        return False

    def update(self, dt):
        pass

    def draw(self, surf):
        pass


def dispatch(widgets, e):
    """Olayı görünür parçalara iletir; biri olayı kullanırsa True döner."""
    used = False
    for w in reversed(widgets):
        if w.visible and not used:
            if w.handle(e):
                used = True
                if e.type != pygame.MOUSEMOTION:
                    break
        elif w.visible and e.type == pygame.MOUSEMOTION:
            w.handle(e)
    return used


# =================================================================== DÜĞME

class Button(Widget):
    """Zindan düğmesi: koyu metal gövde, solda renkli şerit, pirinç çerçeve,
    üzerine gelince meşale ışığı, basılınca içe gömülür. accent: düğmenin vurgu rengi."""

    def __init__(self, text, accent, command=None, rect=(0, 0, 190, 33), font=None):
        super().__init__(rect)
        self.text = text
        self.accent = accent
        self.command = command
        self.font = font or th.body(13, True)
        self.hover = False
        self.down = False
        self.glow = 0.0       # üzerine gelme parıltısı (0..1)
        self.pulse = False    # dikkat çeken yavaş parıltı (ör. yeni sürüm var)

    def handle(self, e):
        if e.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(e.pos)
            if not self.hover:
                self.down = False
            return False
        if not self.enabled:
            return e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP) and self.rect.collidepoint(e.pos)
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            self.down = True
            return True
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            was = self.down
            self.down = False
            if was and self.rect.collidepoint(e.pos):
                if self.command:
                    self.command()
                return True
        return False

    def update(self, dt):
        self.hover = self.hover and self.rect.collidepoint(core.app.mouse)
        self.glow = approach(self.glow, 1.0 if (self.hover and self.enabled) else 0.0, dt, 14)

    def draw(self, surf):
        r = self.rect
        on = self.enabled
        hover = self.hover and on
        down = self.down and on
        if hover:
            core.app.hand_cursor = True
        if self.glow > 0.02 or (self.pulse and on):
            g = self.glow
            if self.pulse and on:
                g = max(g, 0.45 + 0.35 * math.sin(core.app.now * 3))
            gl = draw.glow_rect(r.w, r.h, 6, th.TORCH, 9, int(180 * g))
            surf.blit(gl, (r.x - 9, r.y - 9))
        if on:
            top = th.mix(th.rgb("#4A4237"), self.accent, 0.22 + 0.12 * self.glow)
            bottom = th.rgb("#1C1813")
        else:
            top, bottom = th.rgb("#2B2721"), th.rgb("#1A1814")
        if down:
            top, bottom = bottom, th.darken(top, 0.2)
        surf.blit(draw.gradient(r.w, r.h, top, bottom, 5), r.topleft)
        if on:
            shine = draw.gradient(r.w - 4, r.h // 2, th.mix(top, self.accent, 0.25 + 0.15 * self.glow), th.mix(top, bottom, 0.5), 4)
            shine = shine.copy()
            shine.set_alpha(150)
            surf.blit(shine, (r.x + 2, r.y + 2))
            surf.blit(draw.gradient(5, r.h - 6, th.lighten(self.accent, 0.15), th.darken(self.accent, 0.35), 2), (r.x + 3, r.y + 3))
        border = (th.mix(th.GOLD, th.GOLD_BRIGHT, self.glow)) if on else th.mix(th.TEXT_DISABLED, th.rgb("#1A1814"), 0.35)
        draw.rrect(surf, border, r, 5, 1)
        color = th.TEXT_DISABLED if not on else th.mix(th.TEXT, th.GOLD_BRIGHT, self.glow)
        off = 1 if down else 0
        draw.blit_text(surf, self.text, self.font, color, (r.centerx + 3 + off, r.centery + off), "center",
                       shadow=th.MORTAR if on else None)


# =================================================================== YAZI KUTUSU

class TextInput(Widget):
    """Tek satırlık yazı kutusu. filter: yazılan metni düzelten fonksiyon (ör. büyük harfe çevirme)."""

    def __init__(self, text="", rect=(0, 0, 200, 30), font=None, max_len=20, filter=None, on_enter=None,
                 style="parchment", align="left"):
        super().__init__(rect)
        self.text = text
        self.font = font or th.body(15)
        self.max_len = max_len
        self.filter = filter
        self.on_enter = on_enter
        self.style = style
        self.align = align
        self.caret = len(text)
        self.hover = False

    @property
    def focused(self):
        return core.app.focus is self

    def set_text(self, s):
        self.text = s[:self.max_len]
        self.caret = len(self.text)

    def focus(self):
        core.app.focus = self
        pygame.key.start_text_input()

    def _insert(self, s):
        s = s.replace("\n", " ").replace("\r", "")
        new = self.text[:self.caret] + s + self.text[self.caret:]
        if self.filter:
            new = self.filter(new)
        new = new[:self.max_len]
        self.caret = min(len(new), self.caret + len(s))
        self.text = new

    def handle(self, e):
        if e.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(e.pos)
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.rect.collidepoint(e.pos):
                self.focus()
                # tıklanan yere imleç koy
                x = e.pos[0] - self._text_x()
                self.caret = len(self.text)
                for i in range(len(self.text) + 1):
                    if self.font.measure(self.text[:i]) >= x:
                        self.caret = i
                        break
                return True
            if self.focused:
                core.app.focus = None
            return False
        if not self.focused:
            return False
        if e.type == pygame.TEXTINPUT:
            self._insert(e.text)
            return True
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_BACKSPACE:
                if self.caret > 0:
                    self.text = self.text[:self.caret - 1] + self.text[self.caret:]
                    self.caret -= 1
            elif e.key == pygame.K_DELETE:
                self.text = self.text[:self.caret] + self.text[self.caret + 1:]
            elif e.key == pygame.K_LEFT:
                self.caret = max(0, self.caret - 1)
            elif e.key == pygame.K_RIGHT:
                self.caret = min(len(self.text), self.caret + 1)
            elif e.key == pygame.K_HOME:
                self.caret = 0
            elif e.key == pygame.K_END:
                self.caret = len(self.text)
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.on_enter:
                    self.on_enter()
            elif e.key == pygame.K_v and e.mod & pygame.KMOD_CTRL:
                self._insert(core.clipboard_get())
            elif e.key == pygame.K_TAB or e.key == pygame.K_ESCAPE:
                return False
            return True
        return False

    def _text_x(self):
        r = self.rect
        if self.align == "center":
            return r.centerx - self.font.measure(self.text) // 2
        return r.x + 8

    def draw(self, surf):
        r = self.rect
        if self.hover:
            core.app.hand_cursor = False
        if self.style == "parchment":
            bg, fg, edge = th.PARCHMENT_LIGHT, th.INK, th.GOLD if self.focused else th.GOLD_DARK
        else:
            bg, fg, edge = th.rgb("#0E0C09"), th.GOLD_BRIGHT, th.GOLD if self.focused else th.GOLD_DARK
        if self.focused:
            surf.blit(draw.glow_rect(r.w, r.h, 4, th.TORCH, 6, 120), (r.x - 6, r.y - 6))
        draw.rrect(surf, bg, r, 4)
        draw.rrect(surf, edge, r, 4, 1)
        clip = surf.get_clip()
        surf.set_clip(r.inflate(-4, -2))
        x = self._text_x()
        y = r.centery - self.font.height // 2
        if self.style == "glow" and self.text:
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                surf.blit(th.text(self.text, self.font, th.darken(th.TORCH, 0.4)), (x + dx, y + dy))
        surf.blit(th.text(self.text, self.font, fg), (x, y))
        if self.focused and int(core.app.now * 2) % 2 == 0:
            cx = x + self.font.measure(self.text[:self.caret])
            pygame.draw.line(surf, fg, (cx, y + 3), (cx, y + self.font.height - 3), 2)
        surf.set_clip(clip)


# =================================================================== SAYI SEÇİCİ

class NumberBox(Widget):
    """[−] sayı [+] seçici."""

    def __init__(self, value, lo, hi, rect=(0, 0, 110, 30), on_change=None, read_only=False):
        super().__init__(rect)
        self.value, self.lo, self.hi = value, lo, hi
        self.on_change = on_change
        self.read_only = read_only
        self.hover = None

    def _parts(self):
        r = self.rect
        b = r.h
        return pygame.Rect(r.x, r.y, b, r.h), pygame.Rect(r.right - b, r.y, b, r.h)

    def set(self, v, notify=True):
        v = max(self.lo, min(self.hi, v))
        if v != self.value:
            self.value = v
            if notify and self.on_change:
                self.on_change()

    def handle(self, e):
        minus, plus = self._parts()
        if e.type == pygame.MOUSEMOTION:
            self.hover = "-" if minus.collidepoint(e.pos) else "+" if plus.collidepoint(e.pos) else None
            return False
        if self.read_only:
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if minus.collidepoint(e.pos):
                self.set(self.value - 1)
                return True
            if plus.collidepoint(e.pos):
                self.set(self.value + 1)
                return True
        if e.type == pygame.MOUSEWHEEL and self.rect.collidepoint(core.app.mouse):
            self.set(self.value + (1 if e.y > 0 else -1))
            return True
        return False

    def draw(self, surf):
        r = self.rect
        minus, plus = self._parts()
        draw.rrect(surf, th.PARCHMENT_LIGHT if not self.read_only else th.PARCHMENT_DARK, r, 4)
        draw.rrect(surf, th.GOLD_DARK, r, 4, 1)
        f = th.body(15, True)
        draw.blit_text(surf, str(self.value), f, th.INK, r.center, "center")
        if self.read_only:
            return
        for part, sign in ((minus, "−"), (plus, "+")):
            on = (sign == "−" and self.value > self.lo) or (sign == "+" and self.value < self.hi)
            hot = on and self.hover == ("-" if sign == "−" else "+")
            if hot:
                core.app.hand_cursor = True
            draw.rrect(surf, th.GOLD_BRIGHT if hot else th.GOLD if on else th.TEXT_DISABLED, part.inflate(-4, -4), 3)
            draw.blit_text(surf, sign, th.body(16, True), th.INK if on else th.PARCHMENT_DARK, part.center, "center")


# =================================================================== ONAY KUTUSU

class CheckBox(Widget):
    def __init__(self, label, value=False, rect=(0, 0, 140, 26), on_change=None, font=None, color=th.TEXT):
        super().__init__(rect)
        self.label = label
        self.value = value
        self.on_change = on_change
        self.font = font or th.body(14)
        self.color = color
        self.hover = False

    def handle(self, e):
        if e.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(e.pos)
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos) and self.enabled:
            self.value = not self.value
            if self.on_change:
                self.on_change()
            return True
        return False

    def draw(self, surf):
        r = self.rect
        if self.hover and self.enabled:
            core.app.hand_cursor = True
        box = pygame.Rect(r.x, r.centery - 9, 18, 18)
        draw.rrect(surf, th.rgb("#0E0C09"), box, 3)
        draw.rrect(surf, th.GOLD_BRIGHT if self.hover else th.GOLD, box, 3, 1)
        if self.value:
            pygame.draw.lines(surf, th.GOLD_BRIGHT, False, [(box.x + 4, box.y + 9), (box.x + 8, box.y + 13), (box.x + 14, box.y + 4)], 3)
        draw.blit_text(surf, self.label, self.font, self.color, (box.right + 8, r.centery), "midleft")


# =================================================================== LİSTE

class ListBox(Widget):
    """Parşömen üstünde seçilebilir satırlar. Çift tık on_activate'i çağırır."""

    def __init__(self, items, rect=(0, 0, 400, 200), font=None, on_activate=None, selectable=True):
        super().__init__(rect)
        self.items = list(items)
        self.font = font or th.body(15)
        self.row_h = self.font.height + 8
        self.selected = 0 if items and selectable else -1
        self.selectable = selectable
        self.on_activate = on_activate
        self.scroll = 0
        self.hover = -1
        self._last_click = (-1, 0.0)

    def _row_at(self, pos):
        if not self.rect.collidepoint(pos):
            return -1
        i = (pos[1] - self.rect.y - 4) // self.row_h + self.scroll
        return i if 0 <= i < len(self.items) else -1

    @property
    def visible_rows(self):
        return max(1, (self.rect.h - 8) // self.row_h)

    def handle(self, e):
        if e.type == pygame.MOUSEMOTION:
            self.hover = self._row_at(e.pos) if self.selectable else -1
            return False
        if e.type == pygame.MOUSEWHEEL and self.rect.collidepoint(core.app.mouse):
            self.scroll = max(0, min(max(0, len(self.items) - self.visible_rows), self.scroll - e.y))
            return True
        if not self.selectable:
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            i = self._row_at(e.pos)
            if i >= 0:
                double = self._last_click[0] == i and core.app.now - self._last_click[1] < 0.4
                self.selected = i
                self._last_click = (i, core.app.now)
                if double and self.on_activate:
                    self.on_activate()
                return True
        if e.type == pygame.KEYDOWN and self.items:
            if e.key == pygame.K_DOWN:
                self.selected = min(len(self.items) - 1, self.selected + 1)
            elif e.key == pygame.K_UP:
                self.selected = max(0, self.selected - 1)
            else:
                return False
            if self.selected < self.scroll:
                self.scroll = self.selected
            elif self.selected >= self.scroll + self.visible_rows:
                self.scroll = self.selected - self.visible_rows + 1
            return True
        return False

    def draw(self, surf):
        r = self.rect
        draw.rrect(surf, th.PARCHMENT_LIGHT, r, 4)
        draw.rrect(surf, th.GOLD_DARK, r, 4, 2)
        clip = surf.get_clip()
        surf.set_clip(r.inflate(-4, -4))
        for vi in range(self.visible_rows + 1):
            i = vi + self.scroll
            if i >= len(self.items):
                break
            row = pygame.Rect(r.x + 4, r.y + 4 + vi * self.row_h, r.w - 8, self.row_h)
            if i == self.selected:
                draw.rrect(surf, th.GOLD_DARK, row, 3)
                color = th.PARCHMENT_LIGHT
            elif i == self.hover:
                draw.rrect(surf, th.PARCHMENT_DARK, row, 3)
                color = th.INK
                core.app.hand_cursor = True
            else:
                color = th.INK
            draw.blit_text(surf, self.items[i], self.font, color, (row.x + 8, row.centery), "midleft")
        surf.set_clip(clip)
        if len(self.items) > self.visible_rows:
            _scrollbar(surf, r, self.scroll, self.visible_rows, len(self.items))


def _scrollbar(surf, r, first, visible, total):
    track = pygame.Rect(r.right - 9, r.y + 4, 5, r.h - 8)
    draw.rrect(surf, (0, 0, 0, 50), track, 2)
    h = max(18, int(track.h * visible / total))
    y = track.y + int((track.h - h) * first / max(1, total - visible))
    draw.rrect(surf, th.GOLD_DARK, (track.x, y, track.w, h), 2)


# =================================================================== KAYDIRILABİLİR METİN

class TextView(Widget):
    """Parşömen üstünde renkli satırlar; fare tekerleğiyle kaydırılır.
    lines: [(metin, renk, yazı_tipi_ya_da_None)]. follow=True ise yeni satır gelince en alta iner (günlük)."""

    def __init__(self, rect=(0, 0, 300, 200), font=None, follow=False, pad=10):
        super().__init__(rect)
        self.font = font or th.body(13)
        self.follow = follow
        self.pad = pad
        self.lines = []
        self._wrapped = []
        self._wrap_w = None
        self.scroll = 0.0        # kaç piksel aşağı kaydırıldı
        self.target = 0.0
        self.at_bottom = True

    def set_lines(self, lines):
        self.lines = list(lines)
        self._wrap_w = None
        self.scroll = self.target = 0

    def add(self, text, color=th.INK, font=None):
        self.lines.append((text, color, font))
        if self._wrap_w is not None:
            self._wrap_one(text, color, font)
        if self.follow and self.at_bottom:
            self.target = self._max_scroll()

    def clear(self):
        self.lines = []
        self._wrapped = []
        self.scroll = self.target = 0

    def _wrap_one(self, text, color, font):
        f = font or self.font
        for line in th.wrap(text, f, self._wrap_w):
            self._wrapped.append((line, color, f))

    def _ensure_wrap(self):
        w = self.rect.w - self.pad * 2 - 10
        if w != self._wrap_w:
            self._wrap_w = w
            self._wrapped = []
            for text, color, font in self.lines:
                self._wrap_one(text, color, font)
            if self.follow and self.at_bottom:
                self.scroll = self.target = self._max_scroll()

    def _content_h(self):
        return sum(f.height for _, _, f in self._wrapped)

    def _max_scroll(self):
        return max(0, self._content_h() - (self.rect.h - self.pad * 2))

    def handle(self, e):
        if e.type == pygame.MOUSEWHEEL and self.rect.collidepoint(core.app.mouse):
            self.target = max(0, min(self._max_scroll(), self.target - e.y * 48))
            self.at_bottom = self.target >= self._max_scroll() - 2
            return True
        return False

    def update(self, dt):
        self._ensure_wrap()
        self.scroll = approach(self.scroll, self.target, dt, 16)

    def draw(self, surf):
        self._ensure_wrap()
        r = self.rect
        draw.rrect(surf, th.PARCHMENT_LIGHT, r, 4)
        draw.rrect(surf, th.GOLD_DARK, r, 4, 2)
        clip = surf.get_clip()
        inner = r.inflate(-6, -6)
        surf.set_clip(inner)
        y = r.y + self.pad - int(self.scroll)
        for line, color, f in self._wrapped:
            if y + f.height >= r.y and y <= r.bottom:
                surf.blit(th.text(line, f, color), (r.x + self.pad, y))
            y += f.height
        surf.set_clip(clip)
        total = self._content_h()
        view = r.h - self.pad * 2
        if total > view:
            track = pygame.Rect(r.right - 9, r.y + 4, 5, r.h - 8)
            draw.rrect(surf, (0, 0, 0, 40), track, 2)
            h = max(18, int(track.h * view / total))
            yy = track.y + int((track.h - h) * self.scroll / max(1, total - view))
            draw.rrect(surf, th.GOLD_DARK, (track.x, yy, track.w, h), 2)
