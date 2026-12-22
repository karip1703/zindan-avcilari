"""Karanlık zindan teması: renkler, yazı tipleri ve yazı çizimi.

Renkler (R, G, B) üçlüsüdür. Yazılar Windows'un yazı tipleriyle çizilir; emojiler (🚪 ⚔ 💰 ...)
renkli emoji yazı tipinden alınır, böylece düğmelerdeki işaretler her yerde aynı görünür.
"""

import os

import pygame

from ..models import CardKind


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# --- taş ve paneller
STONE_DARK = rgb("#15130F")
STONE = rgb("#1B1813")
PANEL = rgb("#221E18")
PANEL_DEEP = rgb("#17140F")
MORTAR = rgb("#0B0A08")
GROUP_BG = rgb("#191612")

# --- metal ve ışık
GOLD = rgb("#C9A227")
GOLD_BRIGHT = rgb("#E8C766")
GOLD_DARK = rgb("#7A5F14")
TORCH = rgb("#E07B24")
BLOOD = rgb("#8E1B1B")

# --- metin
TEXT = rgb("#E9DDC0")
TEXT_DIM = rgb("#A89A7E")
TEXT_DISABLED = rgb("#6B6252")

# --- parşömen
PARCHMENT_LIGHT = rgb("#EFE2C4")
PARCHMENT = rgb("#E6D5AE")
PARCHMENT_DARK = rgb("#D9C49A")
INK = rgb("#3B2E1E")
INK_DIM = rgb("#6E5A40")

# --- durumlar
WIN = rgb("#9CCB6B")
LOSE = rgb("#E0705F")
ESCAPE_GLOW = rgb("#7FBF6A")
CAUGHT_GLOW = rgb("#C8483A")
CURSE = rgb("#B98BD6")
DEAD_STONE = rgb("#3A3836")

# --- günlük renkleri (parşömen üstünde)
LOG_TURN = rgb("#2C4A6B")
LOG_COMBAT = rgb("#8E1B1B")
LOG_WIN = rgb("#3E6B2A")
LOG_DEATH = rgb("#6B1010")

# --- düğme vurguları
ACCENT_DOOR = rgb("#B5541E")
ACCENT_DANGER = rgb("#A82424")
ACCENT_GOLD = rgb("#9C7A12")
ACCENT_TURN = rgb("#3C6E9E")
ACCENT_PLAY = rgb("#4F8A3A")
ACCENT_DONATE = rgb("#7E3FA6")
ACCENT_MAGIC = rgb("#1E8A8F")
ACCENT_DISCARD = rgb("#5E5A54")

DICE_IVORY = rgb("#F6EEDC")
DICE_EDGE = rgb("#8A7A58")
DICE_PIP = rgb("#2A1E14")

# --- seçili kart rengi seçenekleri (Ayarlar)
SELECTION_PRESETS = [
    ("Altın", "Gold", "#E8C766"),
    ("Kızıl", "Crimson", "#E0473A"),
    ("Zümrüt", "Emerald", "#4FD08A"),
    ("Buz Mavisi", "Ice Blue", "#5EC8F2"),
    ("Büyü Moru", "Arcane Purple", "#B57BFF"),
    ("Kemik Beyazı", "Bone White", "#F4F1E8"),
]
selection_hex = SELECTION_PRESETS[0][2]


def selection():
    return rgb(selection_hex)


def kind_color(kind):
    return rgb({
        CardKind.MONSTER: "#8E1B1B",
        CardKind.CURSE: "#5A1F7A",
        CardKind.RACE: "#2F6B2A",
        CardKind.CLASS: "#1F4F8A",
        CardKind.ENHANCER: "#A8460F",
        CardKind.WANDERING_MONSTER: "#5E3A22",
        CardKind.ITEM: "#8A6410",
        CardKind.ONE_SHOT: "#0F6468",
        CardKind.LEVEL_UP: "#A07A08",
    }.get(kind, "#A89A7E"))


def card_frame(kind):
    """Kart çerçevesi: canavarlar kan kırmızısı, hazineler altın, diğerleri koyu kahve."""
    if kind in (CardKind.MONSTER, CardKind.CURSE, CardKind.WANDERING_MONSTER):
        return rgb("#6E1A16")
    if kind in (CardKind.ITEM, CardKind.ONE_SHOT, CardKind.LEVEL_UP):
        return rgb("#9C7A1E")
    return rgb("#5C4528")


# --------------------------------------------------------------- renk işlemleri

def mix(a, b, t):
    """a rengiyle b rengi arasında t oranında karışım (0 → a, 1 → b)."""
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def darken(c, t):
    return mix(c, (0, 0, 0), t)


def lighten(c, t):
    return mix(c, (255, 255, 255), t)


# --------------------------------------------------------------- yazı tipleri

_FONT_DIR = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
_FILES = {
    # (tür, kalın): aday dosyalar — ilk bulunan kullanılır
    ("serif", False): ["pala.ttf", "BKANT.TTF", "georgia.ttf", "cambria.ttc"],
    ("serif", True): ["palab.ttf", "ANTQUAB.TTF", "georgiab.ttf", "cambriab.ttf"],
    ("serif-italic", False): ["palai.ttf", "ANTQUAI.TTF", "georgiai.ttf"],
    ("body", False): ["segoeui.ttf", "tahoma.ttf", "arial.ttf"],
    ("body", True): ["segoeuib.ttf", "tahomabd.ttf", "arialbd.ttf"],
    ("body-italic", False): ["segoeuii.ttf", "ariali.ttf"],
    ("mono", True): ["consolab.ttf", "courbd.ttf"],
    ("emoji", False): ["seguiemj.ttf", "seguisym.ttf"],
    ("symbol", False): ["seguisym.ttf", "seguiemj.ttf"],
}
_SYS_NAMES = {"serif": "palatinolinotype,georgia,dejavuserif", "body": "segoeui,arial,dejavusans",
              "mono": "consolas,dejavusansmono", "emoji": "segoeuiemoji,notocoloremoji,segoeuisymbol"}
_cache = {}


def _load(kind, bold, size):
    for name in _FILES.get((kind, bold), []):
        path = os.path.join(_FONT_DIR, name)
        if os.path.exists(path):
            f = pygame.font.Font(path, size)
            return f
    base = kind.split("-")[0]
    f = pygame.font.SysFont(_SYS_NAMES.get(base, ""), size, bold=bold, italic=kind.endswith("italic"))
    return f


class Font:
    """Bir yazı tipi ve aynı boyda emoji yazı tipi. size: piksel."""

    def __init__(self, kind, size, bold=False, italic=False):
        k = kind + ("-italic" if italic else "")
        self.main = _load(k, bold, size)
        self.emoji = _load("emoji", False, size)
        self.symbol = _load("symbol", False, size)
        self.size = size
        self.height = self.main.get_linesize()

    def measure(self, text):
        w = 0
        for run, kind in _runs(text):
            w += self.pick(kind).size(run)[0]
        return w

    def pick(self, kind):
        return self.emoji if kind == "e" else self.symbol if kind == "s" else self.main


def font(kind, size, bold=False, italic=False):
    key = (kind, size, bold, italic)
    if key not in _cache:
        _cache[key] = Font(kind, size, bold, italic)
    return _cache[key]


def serif(size, bold=False, italic=False):
    return font("serif", size, bold, italic)


def body(size, bold=False, italic=False):
    return font("body", size, bold, italic)


def mono(size):
    return font("mono", size, True)


_glyphs = {}
_probe = {}


def _has_glyph(kind, ch):
    """Yazı tipinde bu karakter var mı? (Olmayan karakter 'boş kutu' olarak çizilir; onunla karşılaştırılır.)"""
    key = (kind, ch)
    if key not in _glyphs:
        if kind not in _probe:
            f = _load(kind, False, 20)
            missing = f.render("\U000F0000", True, (255, 255, 255))
            _probe[kind] = (f, pygame.image.tobytes(missing, "RGBA"), missing.get_size())
        f, tofu, size = _probe[kind]
        try:
            img = f.render(ch, True, (255, 255, 255))
            _glyphs[key] = not (img.get_size() == size and pygame.image.tobytes(img, "RGBA") == tofu)
        except pygame.error:
            _glyphs[key] = False
    return _glyphs[key]


def _is_emoji(ch):
    """Karakterin hangi yazı tipiyle çizileceği: "" normal, "e" renkli emoji, "s" sembol."""
    o = ord(ch)
    if o < 0x2190:
        return ""
    plain = 0x2190 <= o <= 0x22FF or 0x2500 <= o <= 0x25FF or 0x27F0 <= o <= 0x27FF   # oklar, kutu çizgileri, şekiller
    if not plain and _has_glyph("emoji", ch):
        return "e"
    if _has_glyph("body", ch):
        return ""
    if _has_glyph("symbol", ch):
        return "s"
    return "e" if _has_glyph("emoji", ch) else ""


def _runs(text):
    """Metni normal ve emoji parçalarına böler."""
    out = []
    cur, cur_e = "", None
    for ch in text:
        e = _is_emoji(ch) if ch not in "\ufe0f\u200d" else (cur_e if cur_e is not None else "e")
        if cur and e != cur_e:
            out.append((cur, cur_e))
            cur = ""
        cur += ch
        cur_e = e
    if cur:
        out.append((cur, cur_e))
    return out


_text_cache = {}


def text(s, f, color):
    """Tek satırlık yazının resmi (önbellekli). Emojiler renkli çizilir."""
    key = (s, id(f), color)
    surf = _text_cache.get(key)
    if surf is not None:
        return surf
    if len(_text_cache) > 4000:
        _text_cache.clear()
    runs = _runs(s) if s else []
    if not runs:
        surf = pygame.Surface((1, f.height), pygame.SRCALPHA)
    elif len(runs) == 1 and not runs[0][1]:
        surf = f.main.render(s, True, color)
    else:
        parts = []
        for run, kind in runs:
            src = f.pick(kind)
            img = src.render(run, True, color)
            parts.append((img, src.get_ascent()))
        asc = max(a for _, a in parts)
        h = max(f.height, max(img.get_height() - a + asc for img, a in parts))
        surf = pygame.Surface((sum(img.get_width() for img, _ in parts), h), pygame.SRCALPHA)
        x = 0
        for img, a in parts:
            surf.blit(img, (x, asc - a))
            x += img.get_width()
    _text_cache[key] = surf
    return surf


def wrap(s, f, width):
    """Metni verilen genişliğe sığacak satırlara böler."""
    lines = []
    for para in (s or "").split("\n"):
        line = ""
        for w in para.split(" "):
            test = w if not line else line + " " + w
            if f.measure(test) <= width or not line:
                line = test
            else:
                lines.append(line)
                line = w
        lines.append(line)
    return lines
