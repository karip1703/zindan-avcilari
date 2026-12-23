"""Temalı iletişim pencereleri: mesaj, soru, listeden seçim, yardım isteği, kurallar, yeni oyun,
ilerleme çubuğu, açılır menü ve ayarlar. Hepsi ``core.app.modal()`` ile açılır ve kapanana kadar beklenir."""

import math
import queue
import threading

import pygame

from .. import lang, prefs
from ..lang import T, is_en, pick as pick_lang
from ..models import Difficulty, GameSettings
from . import core, draw
from . import theme as th
from .rules import RULES_EN, RULES_TR
from .widgets import Button, CheckBox, ListBox, NumberBox, TextInput, TextView, dispatch

INFO, QUESTION, WARNING, ERROR, VICTORY = "info", "question", "warning", "error", "victory"
_ICONS = {INFO: "📜", QUESTION: "❓", WARNING: "⚠", ERROR: "✖", VICTORY: "🏆"}


def _ease(t):
    return 1 - (1 - min(1.0, t)) ** 3


class Dialog(core.Modal):
    """Ekranın ortasında taş panel. Parçalar panelin sol üst köşesine göre konumlanır (add)."""

    def __init__(self, title, w, h):
        super().__init__()
        self.title = title
        self.w, self.h = w, h
        self.items = []           # [(parça, dx, dy)]
        self.rect = pygame.Rect(0, 0, w, h)
        self.t = 0.0
        self.default = None       # Enter tuşunun basacağı düğme

    def add(self, widget, dx, dy):
        self.items.append((widget, dx, dy))
        return widget

    @property
    def widgets(self):
        return [w for w, _, _ in self.items]

    def layout(self):
        sw, sh = core.app.size
        lift = int(18 * (1 - _ease(self.t / 0.18)))
        self.rect = pygame.Rect((sw - self.w) // 2, (sh - self.h) // 2 + lift, self.w, self.h)
        for w, dx, dy in self.items:
            w.rect.topleft = (self.rect.x + dx, self.rect.y + dy)

    def handle(self, e):
        self.layout()
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.cancel()
                return True
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.default and self.default.enabled and \
                    not isinstance(core.app.focus, TextInput):
                self.default.command()
                return True
        return dispatch(self.widgets, e)

    def update(self, dt):
        self.t += dt
        self.layout()
        for w in self.widgets:
            if w.visible:
                w.update(dt)

    def draw_panel(self, surf):
        r = self.rect
        surf.blit(draw.soft_shadow(r.w, r.h, 10, 14, 170), (r.x - 14, r.y - 8))
        surf.blit(draw.gradient(r.w, r.h, th.rgb("#2A251E"), th.rgb("#16130F"), 10), r.topleft)
        draw.rrect(surf, th.GOLD_DARK, r, 10, 2)
        draw.rrect(surf, th.darken(th.GOLD_DARK, 0.45), r.inflate(-10, -10), 7, 1)
        for cx, cy in ((r.x + 10, r.y + 10), (r.right - 11, r.y + 10), (r.x + 10, r.bottom - 11), (r.right - 11, r.bottom - 11)):
            pygame.draw.circle(surf, th.GOLD, (cx, cy), 3)
            pygame.draw.circle(surf, th.rgb("#3A2A08"), (cx, cy), 3, 1)
        if self.title:
            f = th.serif(19, True)
            draw.blit_text(surf, self.title, f, th.GOLD_BRIGHT, (r.centerx, r.y + 14), "midtop", shadow=(0, 0, 0))
            draw.divider(surf, r.x + 40, r.right - 40, r.y + 16 + f.height, diamond_at=(r.w - 80) / 2)

    def draw(self, surf):
        self.layout()
        self.draw_panel(surf)
        self.draw_content(surf)
        for w in self.widgets:
            if w.visible:
                w.draw(surf)

    def draw_content(self, surf):
        pass


def _buttons(d, specs, y, right=True, w=120, h=38):
    """Düğmeleri panelin sağ altına dizer. specs: [(yazı, renk, komut)] — ilki varsayılan (Enter)."""
    x = d.w - 24 - w if right else 24
    made = []
    for text, accent, cmd in specs:
        b = d.add(Button(text, accent, cmd, (0, 0, w, h)), x, y)
        made.append(b)
        x -= w + 10
    d.default = made[0]
    return made


# =================================================================== MESAJ / SORU

class MessageDialog(Dialog):
    def __init__(self, text, title, kind, yes, no):
        self.text = pick_lang(text)
        self.kind = kind
        f = th.body(15)
        self.lines = th.wrap(self.text, f, 430)
        h = max(70, len(self.lines) * f.height) + 150
        super().__init__(title or T("Zindan Avcıları", "Dungeon Hunters"), 560, h)
        specs = [(yes or T("Tamam", "OK"), th.ACCENT_PLAY, lambda: self.finish(True))]
        if no is not None:
            specs.append((no, th.ACCENT_DANGER, lambda: self.finish(False)))
        _buttons(self, specs, h - 58)

    def draw_content(self, surf):
        r = self.rect
        icon = _ICONS.get(self.kind, _ICONS[INFO])
        draw.blit_text(surf, icon, th.body(34), th.GOLD_BRIGHT, (r.x + 30, r.y + 64))
        draw.text_lines(surf, self.lines, th.body(15), th.TEXT, r.x + 96, r.y + 68)


def message(text, title=None, kind=INFO, yes=None, no=None):
    """Mesaj kutusu. no verilirse iki düğmeli soru olur ve True/False döner."""
    return bool(core.app.modal(MessageDialog(text, title, kind, yes, no)))


def ask(text, title, kind=QUESTION, yes=None, no=None):
    return message(text, title, kind, yes or T("Evet", "Yes"), no or T("Hayır", "No"))


# =================================================================== LİSTEDEN SEÇİM

def pick(title, items, label):
    """Listeden bir öğe seçtirir. İptal edilirse None döner."""
    items = list(items)
    if not items:
        return None
    rows = min(10, max(4, len(items)))
    d = Dialog(title, 520, 160 + rows * 27)
    lb = d.add(ListBox([label(it) for it in items], (0, 0, 472, rows * 27 + 8),
                       on_activate=lambda: d.finish(items[lb.selected])), 24, 62)
    _buttons(d, [(T("Seç", "Select"), th.ACCENT_PLAY, lambda: d.finish(items[lb.selected] if lb.selected >= 0 else None)),
                 (T("İptal", "Cancel"), th.ACCENT_DANGER, d.cancel)], d.h - 58)
    return core.app.modal(d)


def ask_help(game):
    """Yardım isteme penceresi. (yardımcının sırası, hazine_sayısı) ya da None döner."""
    c = game.combat
    cands = [p for p in game.players if p is not c.fighter and not p.dead]
    if not cands:
        return None
    game_index = [game.players.index(p) for p in cands]     # pencere açıkken oyuncu nesneleri yenilenebilir
    treasures = sum(m.treasure_count for m in c.monsters)
    d = Dialog(T("🤝 Kimden yardım istiyorsun?", "🤝 Who do you want help from?"), 640, 330)
    items = []
    for p in cands:
        race = p.race_card.title if p.race_card else T("İnsan", "Human")
        cls = p.class_card.title if p.class_card else ""
        items.append(T(f"{p.name}{' (bilgisayar)' if p.is_ai else ''} — Seviye {p.level}, güç {p.base_strength}, {race} {cls}",
                       f"{p.name}{' (computer)' if p.is_ai else ''} — Level {p.level}, strength {p.base_strength}, {race} {cls}"))
    lb = d.add(ListBox(items, (0, 0, 592, 6 * 27 + 8)), 24, 62)
    share = d.add(NumberBox(min(treasures, max(1, treasures // 2)), 0, max(0, treasures), (0, 0, 110, 32)), 400, 236)

    def draw_content(surf):
        draw.blit_text(surf, T(f"Teklif edilecek hazine kartı (toplam {treasures}):", f"Treasure cards to offer (total {treasures}):"),
                       th.body(14), th.TEXT, (d.rect.x + 24, d.rect.y + 252), "midleft")
    d.draw_content = draw_content
    _buttons(d, [(T("Teklif Et", "Offer"), th.ACCENT_PLAY, lambda: d.finish((game_index[lb.selected], share.value)) if lb.selected >= 0 else None),
                 (T("Vazgeç", "Cancel"), th.ACCENT_DANGER, d.cancel)], d.h - 54, h=36)
    return core.app.modal(d)


# =================================================================== KURALLAR

def show_rules():
    sw, sh = core.app.size
    w, h = min(860, sw - 60), min(720, sh - 60)
    d = Dialog(T("📜 Zindanın Kuralları", "📜 Rules of the Dungeon"), w, h)
    tv = d.add(TextView((0, 0, w - 48, h - 140), th.body(15), pad=14), 24, 62)
    lines = []
    for line in (RULES_EN if is_en() else RULES_TR).split("\n"):
        heading = line and line == line.upper() and not line.startswith(("•", " "))
        lines.append((line or " ", th.LOG_COMBAT if heading else th.INK, th.body(15, True) if heading else None))
    tv.set_lines(lines)
    _buttons(d, [(T("Kapat", "Close"), th.ACCENT_TURN, d.cancel)], h - 60)
    d.items[-1] = (d.items[-1][0], (w - 120) // 2, h - 60)
    core.app.modal(d)


# =================================================================== ZİNDAN SEÇİCİ

class DungeonPicker:
    """Zindan zorluğu ve bitiş seviyesi seçimi (bir iletişim penceresinin içine yerleşir)."""

    TILE_H = 74

    def __init__(self, dialog, x, y, width=340, read_only=False, on_change=None):
        self.d = dialog
        self.x, self.y, self.width = x, y, width
        self.TILE_W = (width - 20) // 3
        self.read_only = read_only
        self.on_change = on_change
        self.difficulty = Difficulty.ORTA
        self.hover = None
        self.level = dialog.add(NumberBox(GameSettings.default_win_level(Difficulty.ORTA), GameSettings.MIN_WIN_LEVEL,
                                          GameSettings.MAX_WIN_LEVEL, (0, 0, 110, 30), on_change=self._changed,
                                          read_only=read_only), x + 140, y + self.TILE_H + 12)

    def tiles(self):
        r = self.d.rect
        gap = (self.width - 3 * self.TILE_W) // 2
        return {d: pygame.Rect(r.x + self.x + i * (self.TILE_W + gap), r.y + self.y, self.TILE_W, self.TILE_H)
                for i, d in enumerate(Difficulty)}

    def handle(self, e):
        if e.type == pygame.MOUSEMOTION:
            self.hover = next((d for d, t in self.tiles().items() if t.collidepoint(e.pos)), None)
        if self.read_only:
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for d, t in self.tiles().items():
                if t.collidepoint(e.pos):
                    self.select(d, True)
                    return True
        return False

    def select(self, d, reset_level):
        self.difficulty = d
        if reset_level:
            self.level.set(GameSettings.default_win_level(d), notify=False)
        self._changed()

    def set_settings(self, s):
        self.level.set(s.win_level, notify=False)
        self.difficulty = s.difficulty

    def _changed(self):
        if self.on_change and not self.read_only:
            self.on_change()

    @property
    def settings(self):
        return GameSettings(self.difficulty, self.level.value)

    def draw(self, surf):
        for d, t in self.tiles().items():
            on = d == self.difficulty
            hot = self.hover == d and not self.read_only
            if hot:
                core.app.hand_cursor = True
            if on:
                surf.blit(draw.glow_rect(t.w, t.h, 8, th.GOLD_BRIGHT, 8, 150), (t.x - 8, t.y - 8))
            surf.blit(draw.gradient(t.w, t.h, th.darken(th.GOLD_DARK, 0.1) if on else th.rgb("#2C2720") if hot else th.PANEL,
                                    th.darken(th.GOLD_DARK, 0.55) if on else th.PANEL_DEEP, 8), t.topleft)
            draw.rrect(surf, th.GOLD_BRIGHT if on else th.GOLD if hot else th.GOLD_DARK, t, 8, 2 if on else 1)
            color = th.GOLD_BRIGHT if on else th.TEXT
            draw.blit_text(surf, GameSettings.icon(d), th.body(18), color, (t.centerx, t.y + 6), "midtop")
            draw.blit_text(surf, GameSettings.short_name(d), th.serif(15, True), color, (t.centerx, t.y + 31), "midtop", shadow=(0, 0, 0))
            draw.blit_text(surf, T(f"Hedef: {GameSettings.default_win_level(d)}. sv", f"Goal: level {GameSettings.default_win_level(d)}"),
                           th.body(12), th.TEXT_DIM if not on else th.TEXT, (t.centerx, t.y + 52), "midtop")
        r = self.d.rect
        ly = r.y + self.y + self.TILE_H + 27
        draw.blit_text(surf, T("Bitiş seviyesi:", "Winning level:"), th.serif(15, True), th.GOLD, (r.x + self.x, ly), "midleft")
        s = self.settings
        info = s.describe() + T(f"\nKazanmak için {s.win_level}. seviyeye ilk ulaşan olmalısın.",
                                f"\nBe the first to reach level {s.win_level} to win.")
        draw.text_lines(surf, th.wrap(info, th.body(13), self.width), th.body(13), th.TEXT_DIM, r.x + self.x, ly + 22)


# =================================================================== YENİ OYUN

class SetupDialog(Dialog):
    """Yeni oyun: oyuncu sayısı, adlar, insan/bilgisayar ve zindan seçimi.
    Sonuç: ([(ad, bilgisayar_mı), ...], GameSettings) ya da None."""

    def __init__(self, first_name):
        super().__init__(T("⚔ Yeni Oyun", "⚔ New Game"), 760, 530)
        self.count = self.add(NumberBox(4, 3, 6, (0, 0, 110, 30), on_change=self._rows), 240, 70)
        defaults = [first_name, T("Bilge Bot", "Wise Bot"), T("Cesur Bot", "Brave Bot"), T("Kurnaz Bot", "Sly Bot"),
                    T("Şanslı Bot", "Lucky Bot"), T("Huysuz Bot", "Grumpy Bot")]
        self.names, self.ais = [], []
        for i in range(6):
            self.names.append(self.add(TextInput(defaults[i], (0, 0, 220, 30), max_len=20), 36, 118 + i * 40))
            self.ais.append(self.add(CheckBox(T("Bilgisayar", "Computer"), i != 0, (0, 0, 120, 30)), 266, 118 + i * 40))
        self.picker = DungeonPicker(self, 396, 110)
        start = self.add(Button(T("⚔ Oyunu Başlat", "⚔ Start Game"), th.ACCENT_GOLD, self._ok, (0, 0, 300, 50),
                                th.serif(18, True)), 230, 452)
        self.default = start
        self._rows()

    def _rows(self):
        n = self.count.value
        for i in range(6):
            self.names[i].visible = self.ais[i].visible = i < n

    def handle(self, e):
        self.layout()
        if self.picker.handle(e):
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_TAB:
            visible = [w for w in self.names if w.visible]
            if core.app.focus in visible:
                visible[(visible.index(core.app.focus) + 1) % len(visible)].focus()
            elif visible:
                visible[0].focus()
            return True
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self._ok()
            return True
        return super().handle(e)

    def draw_content(self, surf):
        r = self.rect
        draw.blit_text(surf, T("Oyuncu sayısı (3-6):", "Players (3-6):"), th.serif(16, True), th.GOLD, (r.x + 36, r.y + 85), "midleft")
        pygame.draw.line(surf, th.darken(th.GOLD_DARK, 0.3), (r.x + 376, r.y + 70), (r.x + 376, r.y + 420))
        f = th.serif(15, True)
        draw.blit_text(surf, T("ZİNDAN SEÇ", "CHOOSE A DUNGEON"), f, th.GOLD, (r.x + 396, r.y + 72), shadow=(0, 0, 0))
        draw.divider(surf, r.x + 396, r.right - 24, r.y + 74 + f.height)
        self.picker.draw(surf)

    def _ok(self):
        n = self.count.value
        players = [(self.names[i].text.strip() or T(f"Oyuncu {i + 1}", f"Player {i + 1}"), self.ais[i].value) for i in range(n)]
        self.finish((players, self.picker.settings))


# =================================================================== İLERLEME

class ProgressDialog(Dialog):
    """İşi arka planda yapar, bu sırada ilerleme çubuğu gösterir.
    Sonuç: (True, değer) ya da (False, hata) / vazgeçilirse None."""

    def __init__(self, title, text, work, cancellable=True):
        super().__init__(title, 460, 190)
        self.text = text
        self.cancellable = cancellable
        self.q = queue.Queue()
        self.progress = -1

        def run():
            try:
                self.q.put((True, work(lambda p: setattr(self, "progress", p))))
            except Exception as ex:   # noqa: BLE001 — hata kullanıcıya gösterilir
                self.q.put((False, ex))
        threading.Thread(target=run, daemon=True).start()

    def cancel(self):
        if self.cancellable:
            self.finish(None)

    def update(self, dt):
        super().update(dt)
        try:
            self.finish(self.q.get_nowait())
        except queue.Empty:
            pass

    def draw_content(self, surf):
        r = self.rect
        draw.blit_text(surf, self.text, th.body(15), th.TEXT, (r.centerx, r.y + 72), "midtop")
        bar = pygame.Rect(r.x + 40, r.y + 112, r.w - 80, 16)
        draw.rrect(surf, th.rgb("#0E0C09"), bar, 6)
        draw.rrect(surf, th.GOLD_DARK, bar, 6, 1)
        if self.progress >= 0:
            w = max(10, int((bar.w - 4) * self.progress / 100))
            surf.blit(draw.gradient(w, bar.h - 4, th.GOLD_BRIGHT, th.GOLD_DARK, 4), (bar.x + 2, bar.y + 2))
            draw.blit_text(surf, f"%{self.progress}" if not lang.is_en() else f"{self.progress}%", th.body(13), th.TEXT_DIM,
                           (r.centerx, bar.bottom + 8), "midtop")
        else:          # ne kadar süreceği bilinmiyor: gidip gelen parıltı
            x = bar.x + 2 + int((bar.w - 64) * (0.5 + 0.5 * math.sin(core.app.now * 3)))
            surf.blit(draw.gradient(60, bar.h - 4, th.GOLD_BRIGHT, th.GOLD_DARK, 4), (x, bar.y + 2))

    def run(self):
        return core.app.modal(self)


# =================================================================== AÇILIR MENÜ

class PopupMenu(core.Modal):
    """Bir düğmenin altında açılan seçenek listesi. Seçilen seçeneğin fonksiyonu menü kapandıktan sonra çalışır."""

    dim = False

    def __init__(self, anchor, entries):
        super().__init__()
        self.entries = [e for e in entries if e]      # [(yazı, fonksiyon)] — None = ayraç değil, atlanır
        self.f = th.body(14)
        w = max(self.f.measure(t) for t, _ in self.entries) + 40
        self.rect = pygame.Rect(anchor.x, anchor.bottom + 4, max(w, 220), len(self.entries) * 32 + 10)
        self.hover = -1
        self.t = 0.0

    def handle(self, e):
        if e.type == pygame.MOUSEMOTION:
            self.hover = self._at(e.pos)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            i = self._at(e.pos)
            self.finish(self.entries[i][1] if i >= 0 else None)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.cancel()

    def _at(self, pos):
        if not self.rect.collidepoint(pos):
            return -1
        i = (pos[1] - self.rect.y - 5) // 32
        return i if 0 <= i < len(self.entries) else -1

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        r = self.rect
        h = int(r.h * _ease(self.t / 0.12))
        if h < 6:
            return
        rr = pygame.Rect(r.x, r.y, r.w, h)
        surf.blit(draw.soft_shadow(rr.w, rr.h, 6, 10, 160), (rr.x - 10, rr.y - 4))
        surf.blit(draw.gradient(rr.w, rr.h, th.rgb("#2A251E"), th.rgb("#17140F"), 6), rr.topleft)
        draw.rrect(surf, th.GOLD_DARK, rr, 6, 1)
        clip = surf.get_clip()
        surf.set_clip(rr)
        for i, (text, _) in enumerate(self.entries):
            row = pygame.Rect(r.x + 4, r.y + 5 + i * 32, r.w - 8, 30)
            if i == self.hover:
                surf.blit(draw.gradient(row.w, row.h, th.mix(th.PANEL, th.TORCH, 0.35), th.PANEL, 4), row.topleft)
                core.app.hand_cursor = True
            draw.blit_text(surf, text, self.f, th.GOLD_BRIGHT if i == self.hover else th.TEXT, (row.x + 12, row.centery), "midleft",
                           shadow=(0, 0, 0))
        surf.set_clip(clip)


def popup(anchor, entries):
    fn = core.app.modal(PopupMenu(anchor, entries))
    if fn:
        fn()


# =================================================================== AYARLAR

class SettingsDialog(Dialog):
    """Oyun içi ayarlar: müdahale beklemesi, bilgisayar hızı, seçili kart rengi ve dil. Değişiklikler hemen uygulanır."""

    SPEEDS = ((("Yavaş", "Slow"), 1600), (("Normal", "Normal"), 900), (("Hızlı", "Fast"), 350))
    DOOR_ANIM = ((("Herkes", "Everyone"), "all"), (("Sadece ben", "Only me"), "mine"), (("Kapalı", "Off"), "off"))

    def __init__(self, view):
        self.view = view
        show_pause = view.mode == "local"
        show_speed = view.mode != "client"
        h = 374 + (44 if show_pause else 0) + (74 if show_speed else 0)
        super().__init__(T("⚙ Ayarlar", "⚙ Settings"), 560, h)
        y = 70
        self.pause = None
        if show_pause:
            self.pause = self.add(CheckBox(T("Bilgisayar savaşlarında müdahale için bekle", "Wait for interference in computer fights"),
                                           view.game.pause_for_humans, (0, 0, 480, 30), on_change=self._pause), 36, y)
            y += 44
        self.speed_buttons = []
        if show_speed:
            self.speed_y = y
            for i, ((tr, en), ms) in enumerate(self.SPEEDS):
                b = self.add(Button(T(tr, en), th.ACCENT_TURN, lambda ms=ms: self._speed(ms), (0, 0, 140, 34)), 36 + i * 152, y + 28)
                self.speed_buttons.append((b, ms))
            y += 74
        self.anim_y = y
        self.anim_buttons = []
        for i, ((tr, en), val) in enumerate(self.DOOR_ANIM):
            b = self.add(Button(T(tr, en), th.ACCENT_TURN, lambda val=val: self._anim(val), (0, 0, 140, 34)), 36 + i * 152, y + 28)
            self.anim_buttons.append((b, val))
        y += 74
        self.color_y = y
        self.swatches = []
        for i, (tr, en, hexc) in enumerate(th.SELECTION_PRESETS):
            self.swatches.append((pygame.Rect(0, 0, 70, 46), hexc, T(tr, en), 36 + i * 82, y + 30))
        y += 100
        self.lang_y = y
        self.lang_buttons = [
            self.add(Button("Türkçe", th.ACCENT_MAGIC, lambda: self._lang(lang.TURKISH), (0, 0, 140, 34)), 36, y + 28),
            self.add(Button("English", th.ACCENT_MAGIC, lambda: self._lang(lang.ENGLISH), (0, 0, 140, 34)), 188, y + 28)]
        self.close = self.add(Button(T("Kapat", "Close"), th.ACCENT_PLAY, self.cancel, (0, 0, 120, 36)), 560 - 144, h - 54)
        self.default = self.close
        self.hover_swatch = None

    def _pause(self):
        self.view.game.pause_for_humans = self.pause.value

    def _speed(self, ms):
        self.view.ai_speed = ms
        prefs.data["ai_speed"] = ms
        prefs.save()

    def _anim(self, val):
        prefs.data["door_anim"] = val
        prefs.save()

    def _lang(self, code):
        lang.set_language(code)
        prefs.save()
        self.title = T("⚙ Ayarlar", "⚙ Settings")
        self.close.text = T("Kapat", "Close")
        if self.pause:
            self.pause.label = T("Bilgisayar savaşlarında müdahale için bekle", "Wait for interference in computer fights")
        for (b, _), ((tr, en), _) in zip(self.speed_buttons, self.SPEEDS):
            b.text = T(tr, en)
        for (b, _), ((tr, en), _) in zip(self.anim_buttons, self.DOOR_ANIM):
            b.text = T(tr, en)
        self.swatches = [(r, hexc, T(tr, en), x, y) for (r, hexc, _, x, y), (tr, en, _) in zip(self.swatches, th.SELECTION_PRESETS)]

    def handle(self, e):
        self.layout()
        rects = [(pygame.Rect(self.rect.x + x, self.rect.y + y, 70, 46), hexc) for _, hexc, _, x, y in self.swatches]
        if e.type == pygame.MOUSEMOTION:
            self.hover_swatch = next((hexc for r, hexc in rects if r.collidepoint(e.pos)), None)
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for r, hexc in rects:
                if r.collidepoint(e.pos):
                    th.selection_hex = hexc
                    prefs.data["selection"] = hexc
                    prefs.save()
                    return True
        return super().handle(e)

    def draw_content(self, surf):
        r = self.rect
        f = th.serif(15, True)
        if self.speed_buttons:
            draw.blit_text(surf, T("Bilgisayar hızı", "Computer speed"), f, th.GOLD, (r.x + 36, r.y + self.speed_y))
            for b, ms in self.speed_buttons:
                b.accent = th.ACCENT_GOLD if ms == self.view.ai_speed else th.ACCENT_TURN
                if ms == self.view.ai_speed:
                    pygame.draw.line(surf, th.GOLD_BRIGHT, (b.rect.x + 10, b.rect.bottom + 4), (b.rect.right - 10, b.rect.bottom + 4), 2)
        draw.blit_text(surf, T("🚪 Kapı sahnesi (kapı açılınca oynayan animasyon)", "🚪 Door scene (animation when a door opens)"), f, th.GOLD, (r.x + 36, r.y + self.anim_y))
        cur_anim = prefs.data.get("door_anim", "all")
        for b, val in self.anim_buttons:
            b.accent = th.ACCENT_GOLD if val == cur_anim else th.ACCENT_TURN
            if val == cur_anim:
                pygame.draw.line(surf, th.GOLD_BRIGHT, (b.rect.x + 10, b.rect.bottom + 4), (b.rect.right - 10, b.rect.bottom + 4), 2)
        draw.blit_text(surf, T("Seçili kart rengi", "Selected card color"), f, th.GOLD, (r.x + 36, r.y + self.color_y))
        for _, hexc, name, x, y in self.swatches:
            sr = pygame.Rect(r.x + x, r.y + y, 70, 46)
            on = hexc == th.selection_hex
            if on:
                surf.blit(draw.glow_rect(sr.w, sr.h, 6, th.rgb(hexc), 8, 200), (sr.x - 8, sr.y - 8))
            if self.hover_swatch == hexc:
                core.app.hand_cursor = True
            draw.rrect(surf, th.rgb(hexc), sr.inflate(-14, -18).move(0, -6), 4)
            draw.rrect(surf, th.GOLD_BRIGHT if on else th.GOLD_DARK, sr, 6, 2 if on else 1)
            draw.blit_text(surf, name, th.body(11), th.TEXT if on else th.TEXT_DIM, (sr.centerx, sr.bottom - 4), "midbottom")
        draw.blit_text(surf, "🌐 Dil / Language", f, th.GOLD, (r.x + 36, r.y + self.lang_y))
        cur = lang.current()
        for b, code in zip(self.lang_buttons, (lang.TURKISH, lang.ENGLISH)):
            b.accent = th.ACCENT_GOLD if code == cur else th.ACCENT_MAGIC
            if code == cur:
                pygame.draw.line(surf, th.GOLD_BRIGHT, (b.rect.x + 10, b.rect.bottom + 4), (b.rect.right - 10, b.rect.bottom + 4), 2)
