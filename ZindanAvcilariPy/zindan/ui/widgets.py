"""Özel çizilmiş arayüz parçaları: düğme, kart, oyuncu kutusu, zar, ipucu balonu."""

import math
import random
import tkinter as tk

from ..lang import T
from ..models import CardKind, CharClass, DeckType, Race, class_name, kind_name, race_name, signed, slot_name
from . import art
from . import backdrop
from . import theme as th


def wrap(text, font, width):
    """Metni verilen genişliğe sığacak satırlara böler."""
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        line = ""
        for w in words:
            test = w if not line else line + " " + w
            if font.measure(test) <= width or not line:
                line = test
            else:
                lines.append(line)
                line = w
        lines.append(line)
    return lines


def rounded_rect(canvas, x1, y1, x2, y2, r, **kw):
    """Köşeleri yuvarlatılmış dikdörtgen (yumuşatılmış çokgen olarak)."""
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


# =================================================================== DÜĞME

def _gradient(canvas, x1, y1, x2, y2, top, bottom):
    """Yukarıdan aşağı renk geçişi (her piksel satırı için bir çizgi)."""
    h = max(1, int(y2 - y1))
    for i in range(h):
        canvas.create_line(x1, y1 + i, x2, y1 + i, fill=th.mix(top, bottom, i / h))


class DButton(tk.Canvas):
    """Özel çizilen zindan düğmesi: koyu metal gövde, solda renkli şerit, pirinç çerçeve,
    üzerine gelince meşale ışığı, basılınca içe gömülür. accent: düğmenin vurgu rengi."""

    def __init__(self, master, text, accent, command=None, width=190, height=31, font=None, bg=None):
        super().__init__(master, width=width, height=height, highlightthickness=0, cursor="hand2",
                         bg=bg or master.cget("bg"))
        self.text = text
        self.accent = accent
        self.command = command
        self.font = font or th.body(9, "bold")
        self.enabled = True
        self.hover = self.down = False
        self.bind("<Enter>", lambda e: self._set(hover=True))
        self.bind("<Leave>", lambda e: self._set(hover=False, down=False))
        self.bind("<ButtonPress-1>", lambda e: self._set(down=True))
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Configure>", lambda e: self.draw())
        self.draw()

    def _set(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)
        self.draw()

    def _release(self, e):
        was_down = self.down
        self._set(down=False)
        inside = 0 <= e.x < self.winfo_width() and 0 <= e.y < self.winfo_height()
        if was_down and inside and self.enabled and self.command:
            self.command()

    def set_enabled(self, on):
        if on != self.enabled:
            self.enabled = on
            self.configure(cursor="hand2" if on else "arrow")
            self.draw()

    def set_accent(self, accent):
        if accent != self.accent:
            self.accent = accent
            self.draw()

    def set_text(self, text):
        if text != self.text:
            self.text = text
            self.draw()

    def draw(self):
        self.delete("all")
        backdrop.paint_under(self)   # arkadaki dokunun bu parçaya düşen kısmı (doku yoksa bir şey yapmaz)
        w = self.winfo_width() if self.winfo_width() > 1 else int(self["width"])
        h = self.winfo_height() if self.winfo_height() > 1 else int(self["height"])
        on, hover, down = self.enabled, self.hover and self.enabled, self.down and self.enabled
        x1, y1, x2, y2 = 2, 2, w - 3, h - 3
        if hover:   # meşale ışığı
            self.create_rectangle(x1 - 2, y1 - 2, x2 + 2, y2 + 2, outline=th.darken(th.TORCH, 0.25 if not down else 0.5), width=2)
        top = th.mix("#4A4237", self.accent, 0.22) if on else "#2B2721"
        bottom = "#1C1813" if on else "#1A1814"
        if down:
            top, bottom = bottom, th.darken(top, 0.2)
        _gradient(self, x1, y1, x2 + 1, y2, top, bottom)
        if on:
            # üst iç parıltı ve soldaki renkli şerit
            shine = th.mix(top, self.accent, 0.35 if hover else 0.2)
            _gradient(self, x1, y1, x2 + 1, y1 + (y2 - y1) // 2, shine, th.mix(top, bottom, 0.5))
            _gradient(self, x1, y1, x1 + 5, y2, th.lighten(self.accent, 0.15), th.darken(self.accent, 0.35))
        border = (th.GOLD_BRIGHT if hover else th.GOLD) if on else th.mix(th.TEXT_DISABLED, "#1A1814", 0.35)
        self.create_rectangle(x1, y1, x2, y2, outline=border, width=1)
        if on:
            self.create_line(x1, y2, x2, y2, fill=th.GOLD_DARK)
        color = th.TEXT_DISABLED if not on else th.GOLD_BRIGHT if hover else th.TEXT
        off = 1 if down else 0
        cx, cy = (x1 + x2) / 2 + 2 + off, (y1 + y2) / 2 + off
        self.create_text(cx + 1, cy + 1, text=self.text, font=self.font, fill="#0B0A08")
        self.create_text(cx, cy, text=self.text, font=self.font, fill=color)


class OrnateHeader(tk.Canvas):
    """Bölüm başlığı: gölgeli altın serif yazı ve altında ortası elmaslı süslü çizgi."""

    def __init__(self, master, text, bg=None, font=None, center=False, height=26, width=None):
        self.font = font or th.serif(10, "bold")
        self.text = text
        self.center = center
        self.auto_width = width is None
        super().__init__(master, height=height, width=width or self._text_width(), highlightthickness=0,
                         bg=bg or master.cget("bg"))
        self.bind("<Configure>", lambda e: self.draw())
        self.draw()

    def _text_width(self):
        return self.font.measure(self.text) + 24

    def set_text(self, text):
        if text != self.text:
            self.text = text
            if self.auto_width:
                self.configure(width=self._text_width())
            self.draw()

    def draw(self):
        self.delete("all")
        backdrop.paint_under(self)   # arkadaki dokunun bu parçaya düşen kısmı (doku yoksa bir şey yapmaz)
        w = self.winfo_width() if self.winfo_width() > 1 else int(self["width"])
        h = self.winfo_height() if self.winfo_height() > 1 else int(self["height"])
        x = w / 2 if self.center else 4
        anchor = "center" if self.center else "w"
        ty = (h - 5) / 2
        self.create_text(x + 1, ty + 1, text=self.text, font=self.font, fill="#000000", anchor=anchor)
        self.create_text(x, ty, text=self.text, font=self.font, fill=th.GOLD, anchor=anchor)
        divider(self, 4, w - 4, h - 3)


def divider(canvas, x1, x2, y):
    """Altın renkli süslü ayraç: kenarlara doğru sönen çizgi ve ortasında küçük bir elmas."""
    if x2 - x1 < 10:
        return
    bg = canvas.cget("bg")
    steps = 24
    seg = (x2 - x1) / steps
    for i in range(steps):
        t = (i + 0.5) / steps
        strength = min(1.0, (1 - abs(t - 0.5) * 2) / 0.6)    # ortada parlak, uçlarda söner
        color = th.mix(bg, th.GOLD_BRIGHT if 0.35 < t < 0.65 else th.GOLD, 0.85 * strength)
        canvas.create_line(x1 + i * seg, y, x1 + (i + 1) * seg + 1, y, fill=color)
    cx = x1 + min(60, (x2 - x1) / 2)
    canvas.create_polygon(cx, y - 3, cx + 3, y, cx, y + 3, cx - 3, y, fill=th.GOLD_BRIGHT, outline="")


def header(master, text, bg=None, **kw):
    """Süslü bölüm başlığı (OrnateHeader)."""
    return OrnateHeader(master, text, bg=bg, **kw)


def crossed_swords(canvas, cx, cy, size):
    """Başlığın iki yanındaki çapraz kılıçlar."""
    for angle in (-45, 45):
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)

        def p(x, y):
            return cx + x * ca - y * sa, cy + x * sa + y * ca

        blade = [p(-2, size * 0.55), p(-2, -size * 0.8), p(0, -size), p(2, -size * 0.8), p(2, size * 0.55)]
        canvas.create_polygon([v for xy in blade for v in xy], fill=th.lighten(th.TEXT, 0.2), outline=th.TEXT_DIM)
        guard = [p(-size * 0.35, size * 0.5), p(size * 0.35, size * 0.5), p(size * 0.35, size * 0.5 + 3), p(-size * 0.35, size * 0.5 + 3)]
        canvas.create_polygon([v for xy in guard for v in xy], fill=th.GOLD, outline="")
        grip = [p(-1.5, size * 0.5 + 3), p(1.5, size * 0.5 + 3), p(1.5, size * 0.85 + 3), p(-1.5, size * 0.85 + 3)]
        canvas.create_polygon([v for xy in grip for v in xy], fill=th.GOLD, outline="")


def title_text(canvas, x, y, text, font):
    """Büyük oyun başlığı: gölge, sıcak parıltı, koyu dış çizgi ve altın yazı."""
    canvas.create_text(x + 3, y + 3, text=text, font=font, fill="#000000")
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        canvas.create_text(x + dx, y + dy, text=text, font=font, fill=th.darken(th.TORCH, 0.55))
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        canvas.create_text(x + dx, y + dy, text=text, font=font, fill="#3A2A08")
    canvas.create_text(x, y + 1, text=text, font=font, fill=th.GOLD)
    canvas.create_text(x, y, text=text, font=font, fill=th.GOLD_BRIGHT)
    half = font.measure(text) / 2
    crossed_swords(canvas, x - half - 26, y, 18)
    crossed_swords(canvas, x + half + 26, y, 18)


# =================================================================== İPUCU BALONU

class Tooltip:
    """Fare bir parçanın üzerinde biraz bekleyince açıklama gösterir."""

    def __init__(self, widget, text_func):
        self.widget = widget
        self.text_func = text_func
        self.tip = None
        self.job = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _):
        self._hide()
        self.job = self.widget.after(450, self._show)

    def _show(self):
        self.job = None
        if not self.widget.winfo_exists():
            return
        x = self.widget.winfo_rootx() + self.widget.winfo_width() + 4
        y = self.widget.winfo_rooty()
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.configure(bg=th.GOLD_DARK)
        tk.Label(self.tip, text=self.text_func(), justify="left", bg=th.PARCHMENT_LIGHT, fg=th.INK,
                 font=th.body(9), padx=8, pady=6, wraplength=320).pack(padx=1, pady=1)
        self.tip.update_idletasks()
        # ekranın sağına taşarsa kartın soluna aç
        if x + self.tip.winfo_width() > self.widget.winfo_screenwidth():
            x = self.widget.winfo_rootx() - self.tip.winfo_width() - 4
        self.tip.wm_geometry(f"+{x}+{y}")

    def _hide(self, _=None):
        if self.job:
            self.widget.after_cancel(self.job)
            self.job = None
        if self.tip:
            self.tip.destroy()
            self.tip = None


# =================================================================== KART

CARD_W, CARD_H = 124, 176


class CardView(tk.Canvas):
    """Bir oyun kartını parşömen olarak çizer."""

    def __init__(self, master, card, selected=False, dimmed=False, bg=th.PANEL):
        super().__init__(master, width=CARD_W, height=CARD_H, bg=bg, highlightthickness=0, cursor="hand2")
        self.card = card
        self.selected = selected
        self.dimmed = dimmed
        Tooltip(self, lambda: f"{card.title}  [{kind_name(card.kind)}]\n\n{card.describe()}")
        self.draw()

    def set_selected(self, on):
        self.selected = on
        self.draw()

    # --- kartın yazıları

    def _header_text(self):
        c = self.card
        if c.kind == CardKind.MONSTER:
            return T("CANAVAR · ÖLÜ", "MONSTER · UNDEAD") if c.undead else T("CANAVAR", "MONSTER")
        if c.kind == CardKind.ITEM:
            return slot_name(c.slot).upper() + (T(" · BÜYÜK", " · BIG") if c.big else "")
        return kind_name(c.kind).upper()

    def _big_value(self):
        c = self.card
        k = c.kind
        if k == CardKind.MONSTER:
            return str(c.level)
        if k == CardKind.ITEM:
            return f"+{c.bonus}" if c.bonus > 0 else ("🏃" if c.flee_bonus > 0 else None)
        if k == CardKind.ONE_SHOT:
            return "🏃" if c.auto_escape else f"+{c.bonus}"
        return {CardKind.ENHANCER: signed(c.bonus), CardKind.LEVEL_UP: "+1", CardKind.CURSE: "☠",
                CardKind.RACE: "⚑", CardKind.CLASS: "⚔", CardKind.WANDERING_MONSTER: "+1"}.get(k)

    def _footer_text(self):
        c = self.card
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

    # --- çizim

    def draw(self):
        self.delete("all")
        backdrop.paint_under(self)   # arkadaki dokunun bu parçaya düşen kısmı (doku yoksa bir şey yapmaz)
        c = self.card
        kc = th.kind_color(c.kind)
        x1, y1, x2, y2 = 4, 4, CARD_W - 5, CARD_H - 5
        w = x2 - x1
        treasure = c.deck == DeckType.TREASURE

        if self.selected:   # seçili kartın çevresinde parıltı
            rounded_rect(self, x1 - 3, y1 - 3, x2 + 3, y2 + 3, 12, fill=th.selection, outline="")
        rounded_rect(self, x1 + 2, y1 + 3, x2 + 2, y2 + 3, 10, fill=th.MORTAR, outline="")          # gölge
        rounded_rect(self, x1, y1, x2, y2, 10, fill=th.PARCHMENT, outline="")                      # parşömen
        rounded_rect(self, x1 + 3, y1 + 3, x2 - 3, y2 - 3, 8, fill=th.PARCHMENT_LIGHT, outline="")

        # başlık kurdelesi
        hy = y1 + 4
        self.create_rectangle(x1 + 1, hy, x2 - 1, hy + 17, fill=kc, outline="")
        self.create_line(x1 + 1, hy, x2 - 1, hy, fill=th.GOLD_BRIGHT)
        self.create_line(x1 + 1, hy + 17, x2 - 1, hy + 17, fill=th.GOLD_BRIGHT)
        self.create_polygon(x1, hy, x1 + 6, hy + 9, x1, hy + 18, fill=th.PARCHMENT_DARK, outline="")
        self.create_polygon(x2, hy, x2 - 6, hy + 9, x2, hy + 18, fill=th.PARCHMENT_DARK, outline="")
        self.create_text((x1 + x2) / 2, hy + 9, text=self._header_text(), fill=th.PARCHMENT_LIGHT,
                         font=th.body(7, "bold"))

        # kartın adı (gerekirse iki satır)
        name_font = th.serif(9, "bold")
        lines = wrap(c.title, name_font, w - 10)
        if len(lines) > 2:
            name_font = th.serif(8, "bold")
            lines = wrap(c.title, name_font, w - 10)[:2]
        line_h = name_font.metrics("linespace")
        ny = hy + 21
        for i, line in enumerate(lines):
            self.create_text((x1 + x2) / 2, ny + i * line_h, text=line, fill=th.INK, font=name_font, anchor="n")
        y = ny + len(lines) * line_h + 2

        big = self._big_value()
        img = art.get(c.name)
        if img is not None:
            # resimli düzen: çerçeveli resim, köşesinde değer madalyonu
            ax = x1 + (w - img.width()) / 2
            self.create_rectangle(ax - 2, y - 2, ax + img.width() + 1, y + img.height() + 1, outline=th.GOLD_DARK, width=2)
            self.create_image(ax, y, image=img, anchor="nw")
            if big:
                self._badge(ax + img.width() - 6, y + img.height() - 4, 14, kc, big, treasure, 10)
            y += img.height() + 6
        else:
            if big:
                self._badge((x1 + x2) / 2, y + 18, 17, kc, big, treasure, 13)
            y += 40

        # açıklama (sığmayan kısmı '…' ile kısaltılır; tamamı ipucu balonunda)
        desc_font = th.body(7)
        lh = desc_font.metrics("linespace")
        max_lines = max(0, int((y2 - 16 - y) // lh))
        dl = wrap(c.describe(), desc_font, w - 12)
        if len(dl) > max_lines:
            dl = dl[:max_lines]
            if dl:
                dl[-1] = dl[-1].rstrip(" .") + "…"
        for i, line in enumerate(dl):
            self.create_text((x1 + x2) / 2, y + i * lh, text=line, fill=th.INK_DIM, font=desc_font, anchor="n")

        footer = self._footer_text()
        if footer:
            self.create_text((x1 + x2) / 2, y2 - 9, text=footer, fill=th.darken(kc, 0.1), font=th.body(7, "bold"))

        if self.dimmed:   # taşınıyor ama kuşanılmamış
            my = (y1 + y2) / 2
            self.create_rectangle(x1, y1, x2, y2, fill=th.STONE_DARK, stipple="gray50", outline="")
            self.create_rectangle(x1, my - 11, x2, my + 11, fill=th.STONE_DARK, outline=th.GOLD_DARK)
            self.create_text((x1 + x2) / 2, my, text=T("TAŞINIYOR", "CARRIED"), fill=th.TEXT, font=th.serif(8, "bold"))

        # çerçeve
        rounded_rect(self, x1, y1, x2, y2, 10, fill="",
                     outline=th.selection if self.selected else th.card_frame(c.kind), width=3 if self.selected else 2)

    def _badge(self, cx, cy, r, kc, text, treasure, size):
        """Kapı kartında balmumu mühür, hazine kartında altın halkalı madalyon."""
        if treasure:
            self.create_oval(cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2, fill=th.GOLD, outline=th.GOLD_DARK)
            self.create_oval(cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2, fill=kc, outline=th.darken(th.GOLD_DARK, 0.3))
        else:
            rnd = random.Random(self.card.id * 7919)   # her kartın mührü kendine özgü ama sabit
            pts = []
            for i in range(16):
                a = math.pi * 2 * i / 16
                rr = (r + 1) * (0.9 + rnd.random() * 0.16)
                pts += [cx + math.cos(a) * rr, cy + math.sin(a) * rr]
            self.create_polygon(pts, smooth=True, fill=kc, outline=th.darken(kc, 0.4))
            self.create_oval(cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4, outline=th.darken(kc, 0.35))
        self.create_text(cx + 1, cy + 1, text=text, fill=th.darken(kc, 0.7), font=th.body(size, "bold"))
        self.create_text(cx, cy, text=text, fill=th.PARCHMENT_LIGHT, font=th.body(size, "bold"))


class CardRow(tk.Frame):
    """Kartları yan yana dizen, yatay kaydırılabilen alan. texture verilirse arkasında o doku görünür."""

    def __init__(self, master, bg=th.PANEL, height=CARD_H + 8, texture=None):
        super().__init__(master, bg=bg)
        self.bg = bg
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, height=height)
        self.bar = tk.Scrollbar(self, orient="horizontal", command=self._xview)
        self.canvas.configure(xscrollcommand=self.bar.set)
        self.inner = self.canvas          # kartlar doğrudan tuvalin üstüne yerleşir (araya düz renkli çerçeve girmez)
        self.x = 6
        self.textured = bool(texture) and backdrop.make_holder(self.canvas, [(texture, "center")])
        self.canvas.bind("<Configure>", self._resized, add="+")
        self.canvas.pack(side="top", fill="both", expand=True)

    def _xview(self, *args):
        self.canvas.xview(*args)
        self._decorate()

    def _scroll(self, e):
        self.canvas.xview_scroll(-1 if e.delta > 0 else 1, "units")
        self._decorate()

    def _decorate(self):
        if self.textured:
            backdrop.paint_under(self.canvas)
            backdrop.schedule(self.canvas)

    def _resized(self, _=None):
        h = max(self.canvas.winfo_height(), int(self.canvas["height"]))
        self.canvas.configure(scrollregion=(0, 0, self.x, h))
        if self.x > self.canvas.winfo_width() > 1:
            if not self.bar.winfo_ismapped():
                self.bar.pack(side="bottom", fill="x")
        elif self.bar.winfo_ismapped():
            self.bar.pack_forget()
            self.canvas.xview_moveto(0)
        self._decorate()

    def clear(self):
        for w in self.canvas.winfo_children():
            w.destroy()
        self.canvas.delete("item")
        self.x = 6
        self._resized()

    def add(self, widget, padx=3):
        self.canvas.create_window(self.x + padx, 4, window=widget, anchor="nw", tags="item")
        self.x += widget.winfo_reqwidth() + 2 * padx
        # fare tekerleği alanı yatay kaydırsın
        widget.bind("<MouseWheel>", self._scroll)
        self._resized()
        return widget

    def label(self, text, fg=th.TEXT_DIM, font=None):
        font = font or th.body(9)
        x = self.x + 8
        self.canvas.create_text(x + 1, 11, text=text, font=font, fill="#000000", anchor="nw", tags="item")
        item = self.canvas.create_text(x, 10, text=text, font=font, fill=fg, anchor="nw", tags="item")
        x1, _, x2, _ = self.canvas.bbox(item)
        self.x = x2 + 10
        self._resized()
        return item


# =================================================================== OYUNCU KUTUSU

class PlayerBox(tk.Canvas):
    """Üst şeritteki oyuncu bilgi kutusu: metal plaka. Sırası gelen oyuncunun kutusu nabız gibi parlar."""

    W, H = 215, 96

    def __init__(self, master, player, on_click):
        super().__init__(master, width=self.W, height=self.H, bg=th.PANEL, highlightthickness=0, cursor="hand2")
        self.player = player
        self.is_current = False
        self.is_viewed = False
        self._phase = 0.0
        self.bind("<Button-1>", lambda e: on_click())
        self.draw()
        self._pulse()

    def _pulse(self):
        if not self.winfo_exists():
            return
        if self.is_current and not self.player.dead:
            self._phase += 0.35
            self.draw()
        self.after(120, self._pulse)

    def draw(self):
        self.delete("all")
        backdrop.paint_under(self)   # arkadaki dokunun bu parçaya düşen kısmı (doku yoksa bir şey yapmaz)
        p = self.player
        dead = p.dead
        x1, y1, x2, y2 = 5, 5, self.W - 6, self.H - 6
        if self.is_current and not dead:
            glow = th.mix(th.PANEL, th.TORCH, 0.35 + 0.3 * (0.5 + 0.5 * math.sin(self._phase)))
            rounded_rect(self, x1 - 4, y1 - 4, x2 + 4, y2 + 4, 13, fill=glow, outline="")
        face = th.DEAD_STONE if dead else ("#3A3024" if self.is_current else "#2E2820")
        border = th.TEXT_DISABLED if dead else th.GOLD_BRIGHT if self.is_current else th.GOLD if self.is_viewed else th.GOLD_DARK
        rounded_rect(self, x1, y1, x2, y2, 9, fill=face, outline=border, width=3 if self.is_current else 2 if self.is_viewed else 1)
        for rx, ry in ((x1 + 6, y1 + 6), (x2 - 11, y1 + 6), (x1 + 6, y2 - 11), (x2 - 11, y2 - 11)):   # perçinler
            self.create_oval(rx, ry, rx + 5, ry + 5, fill=th.TEXT_DIM if dead else th.GOLD, outline="")

        # seviye madalyonu
        lx, ly = x2 - 58, y1 + 6
        self.create_oval(lx, ly, lx + 46, ly + 46, fill=th.TEXT_DIM if dead else th.GOLD, outline=th.darken(th.GOLD_DARK, 0.4))
        self.create_oval(lx + 4, ly + 4, lx + 42, ly + 42, fill=th.DEAD_STONE if dead else th.GOLD_BRIGHT, outline=th.GOLD_DARK)
        self.create_text(lx + 23, ly + 23, text=str(p.level), fill=th.INK, font=th.serif(17, "bold"))
        self.create_text(lx + 23, ly + 55, text=T("Seviye", "Level"), fill=th.TEXT_DIM, font=th.body(7))

        name = ("☠ " if dead else "") + p.name + ("  🤖" if p.is_ai else "")
        color = th.TEXT_DIM if dead else th.GOLD_BRIGHT if self.is_current else th.TEXT
        self.create_text(x1 + 10, y1 + 6, text=name, anchor="nw", fill=color, font=th.serif(10, "bold"))
        race = p.race_card.title if p.race_card else race_name(Race.NONE)
        cls = p.class_card.title if p.class_card else class_name(CharClass.NONE)
        self.create_text(x1 + 10, y1 + 28, text=f"{race} · {cls}", anchor="nw", fill=th.TEXT_DIM, font=th.body(8))
        tc = th.TEXT_DIM if dead else th.TEXT
        self.create_text(x1 + 10, y1 + 45, anchor="nw", fill=tc, font=th.body(8),
                         text=T(f"⚔ Güç: {p.base_strength}   🏃 +{p.flee_bonus_total}", f"⚔ Str: {p.base_strength}   🏃 +{p.flee_bonus_total}"))
        self.create_text(x1 + 10, y1 + 62, anchor="nw", fill=tc, font=th.body(8),
                         text=T(f"🂠 El: {len(p.hand)}   🛡 Eşya: {len(p.carried)}", f"🂠 Hand: {len(p.hand)}   🛡 Items: {len(p.carried)}"))
        if p.next_combat_penalty > 0:
            self.create_text(x2 - 35, y2 - 9, fill=th.CURSE, font=th.body(7, "bold"),
                             text=T(f"Lanet -{p.next_combat_penalty}", f"Curse -{p.next_combat_penalty}"))


# =================================================================== ZAR

class Dice(tk.Canvas):
    """Fildişi zar; atılınca kısa bir süre döner. Kaçış yeşil, yakalanma kırmızı parlar."""

    def __init__(self, master, bg=th.STONE):
        super().__init__(master, width=60, height=60, bg=bg, highlightthickness=0)
        self.value = 6
        self.glow = None
        self._frames = 0
        self._final = 6
        self.draw()

    def roll(self, result, escaped):
        self._final = result
        self._frames = 12
        self.glow = th.ESCAPE_GLOW if escaped else th.CAUGHT_GLOW
        self._spin()

    def _spin(self):
        if not self.winfo_exists():
            return
        self._frames -= 1
        self.value = self._final if self._frames <= 0 else random.randint(1, 6)
        self.draw()
        if self._frames > 0:
            self.after(60, self._spin)

    def draw(self):
        self.delete("all")
        backdrop.paint_under(self)   # arkadaki dokunun bu parçaya düşen kısmı (doku yoksa bir şey yapmaz)
        x1, y1, x2, y2 = 8, 8, 52, 52
        if self.glow and self._frames <= 0:
            rounded_rect(self, x1 - 5, y1 - 5, x2 + 5, y2 + 5, 12, fill=self.glow, outline="")
        rounded_rect(self, x1 + 2, y1 + 3, x2 + 2, y2 + 3, 9, fill=th.MORTAR, outline="")
        rounded_rect(self, x1, y1, x2, y2, 9, fill=th.DICE_IVORY, outline=th.DICE_EDGE, width=2)
        s, d = 11, 8
        a, b, c = x1 + s - d / 2, (x1 + x2) / 2 - d / 2, x2 - s - d / 2
        pips = {
            1: [(b, b)],
            2: [(a, a), (c, c)],
            3: [(a, a), (b, b), (c, c)],
            4: [(a, a), (c, a), (a, c), (c, c)],
            5: [(a, a), (c, a), (b, b), (a, c), (c, c)],
            6: [(a, a), (c, a), (a, b), (c, b), (a, c), (c, c)],
        }[self.value]
        for px, py in pips:
            self.create_oval(px, py, px + d, py + d, fill=th.DICE_PIP, outline="")
