"""Karanlık zindan teması: renkler ve yazı tipleri."""

import tkinter.font as tkfont

from ..models import CardKind

# --- taş ve paneller
STONE_DARK = "#15130F"
STONE = "#1B1813"
PANEL = "#221E18"
PANEL_DEEP = "#17140F"
MORTAR = "#0B0A08"

# --- metal ve ışık
GOLD = "#C9A227"
GOLD_BRIGHT = "#E8C766"
GOLD_DARK = "#7A5F14"
TORCH = "#E07B24"
BLOOD = "#8E1B1B"

# --- metin
TEXT = "#E9DDC0"
TEXT_DIM = "#A89A7E"
TEXT_DISABLED = "#6B6252"

# --- parşömen
PARCHMENT_LIGHT = "#EFE2C4"
PARCHMENT = "#E6D5AE"
PARCHMENT_DARK = "#D9C49A"
INK = "#3B2E1E"
INK_DIM = "#6E5A40"

# --- durumlar
WIN = "#9CCB6B"
LOSE = "#E0705F"
ESCAPE_GLOW = "#7FBF6A"
CAUGHT_GLOW = "#C8483A"
CURSE = "#B98BD6"
DEAD_STONE = "#3A3836"

# --- günlük renkleri
LOG_TURN = "#2C4A6B"
LOG_COMBAT = "#8E1B1B"
LOG_WIN = "#3E6B2A"
LOG_DEATH = "#6B1010"

# --- düğme vurguları
ACCENT_DOOR = "#B5541E"
ACCENT_DANGER = "#A82424"
ACCENT_GOLD = "#9C7A12"
ACCENT_TURN = "#3C6E9E"
ACCENT_PLAY = "#4F8A3A"
ACCENT_DONATE = "#7E3FA6"
ACCENT_MAGIC = "#1E8A8F"
ACCENT_DISCARD = "#5E5A54"

DICE_IVORY = "#F6EEDC"
DICE_EDGE = "#8A7A58"
DICE_PIP = "#2A1E14"

# --- seçili kart rengi seçenekleri (Ayarlar menüsü)
SELECTION_PRESETS = [
    ("Altın", "Gold", "#E8C766"),
    ("Kızıl", "Crimson", "#E0473A"),
    ("Zümrüt", "Emerald", "#4FD08A"),
    ("Buz Mavisi", "Ice Blue", "#5EC8F2"),
    ("Büyü Moru", "Arcane Purple", "#B57BFF"),
    ("Kemik Beyazı", "Bone White", "#F4F1E8"),
]
selection = SELECTION_PRESETS[0][2]


def kind_color(kind):
    return {
        CardKind.MONSTER: "#8E1B1B",
        CardKind.CURSE: "#5A1F7A",
        CardKind.RACE: "#2F6B2A",
        CardKind.CLASS: "#1F4F8A",
        CardKind.ENHANCER: "#A8460F",
        CardKind.WANDERING_MONSTER: "#5E3A22",
        CardKind.ITEM: "#8A6410",
        CardKind.ONE_SHOT: "#0F6468",
        CardKind.LEVEL_UP: "#A07A08",
    }.get(kind, TEXT_DIM)


def card_frame(kind):
    """Kart çerçevesi: canavarlar kan kırmızısı, hazineler altın, diğerleri koyu kahve."""
    if kind in (CardKind.MONSTER, CardKind.CURSE, CardKind.WANDERING_MONSTER):
        return "#6E1A16"
    if kind in (CardKind.ITEM, CardKind.ONE_SHOT, CardKind.LEVEL_UP):
        return "#9C7A1E"
    return "#5C4528"


# --------------------------------------------------------------- renk işlemleri

def _rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def _hex(r, g, b):
    return "#%02X%02X%02X" % (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))))


def mix(a, b, t):
    """a rengiyle b rengi arasında t oranında karışım (0 → a, 1 → b)."""
    ra, ga, ba = _rgb(a)
    rb, gb, bb = _rgb(b)
    return _hex(ra + (rb - ra) * t, ga + (gb - ga) * t, ba + (bb - ba) * t)


def darken(c, t):
    return mix(c, "#000000", t)


def lighten(c, t):
    return mix(c, "#FFFFFF", t)


# --------------------------------------------------------------- yazı tipleri

_fonts = {}
_families = {}


def _pick_family(*names):
    available = set(tkfont.families())
    for n in names:
        if n in available:
            return n
    return "TkDefaultFont"


def serif(size, weight="normal", slant="roman"):
    return _font("serif", size, weight, slant)


def body(size, weight="normal", slant="roman"):
    return _font("body", size, weight, slant)


def _font(kind, size, weight, slant):
    if not _families:
        _families["serif"] = _pick_family("Palatino Linotype", "Book Antiqua", "Georgia", "Cambria", "DejaVu Serif")
        _families["body"] = _pick_family("Segoe UI", "Tahoma", "Arial", "DejaVu Sans")
    key = (kind, size, weight, slant)
    if key not in _fonts:
        _fonts[key] = tkfont.Font(family=_families[kind], size=size, weight=weight, slant=slant)
    return _fonts[key]
