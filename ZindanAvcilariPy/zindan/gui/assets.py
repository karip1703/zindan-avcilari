"""Resimler: kart resimleri (kartlar/), arka planlar ve simge (resimler/).

Kart resminin dosya adı kartın Türkçe adından türetilir: "Dev Örümcek" → "dev-orumcek.png".
Büyük/küçük harf, Türkçe karakter ve boşluk/tire farkı önemsenmez. Resmi olmayan kart resimsiz çizilir.
"""

import os

import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CARDS = os.path.join(ROOT, "kartlar")
IMAGES = os.path.join(ROOT, "resimler")
ICON = os.path.join(IMAGES, "simge.ico")

_TR = str.maketrans("ıİşŞğĞüÜöÖçÇâîû", "iissgguuooccaiu")
_index = None
_card_images = {}
_images = {}


def key(name):
    """'Dev Örümcek' → 'devorumcek' (sadece harf ve rakamlar)."""
    s = name.translate(_TR).lower()
    return "".join(ch for ch in s if ch.isascii() and ch.isalnum())


def _load(path):
    img = pygame.image.load(path)
    return img.convert_alpha() if pygame.display.get_surface() is not None else img


def card_art(card_name):
    """Kartın resmi ya da None."""
    global _index
    if _index is None:
        _index = {}
        if os.path.isdir(CARDS):
            for f in os.listdir(CARDS):
                base, ext = os.path.splitext(f)
                if ext.lower() in (".png", ".jpg", ".jpeg"):
                    _index[key(base)] = os.path.join(CARDS, f)
    k = key(card_name)
    if k not in _card_images:
        path = _index.get(k)
        try:
            _card_images[k] = _load(path) if path else None
        except (pygame.error, OSError):
            _card_images[k] = None   # bozuk dosya: resimsiz çiz
    return _card_images[k]


def image(name):
    """resimler/ klasöründen bir PNG (önbellekli). Bulunamazsa None."""
    if name not in _images:
        try:
            _images[name] = _load(os.path.join(IMAGES, name + ".png"))
        except (pygame.error, OSError):
            _images[name] = None
    return _images[name]


def icon():
    """Pencere simgesi: simge.ico içindeki en büyük (PNG biçimli, 256 piksel) resim."""
    import io
    import struct
    try:
        with open(ICON, "rb") as f:
            data = f.read()
        count = struct.unpack_from("<H", data, 4)[0]
        best = None
        for i in range(count):
            w, h, _, _, _, _, size, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
            chunk = data[offset:offset + size]
            if chunk[:8] == b"\x89PNG\r\n\x1a\n":
                best = chunk
        img = pygame.image.load(io.BytesIO(best), "simge.png") if best else pygame.image.load(ICON)
        return pygame.transform.smoothscale(img, (64, 64))
    except (pygame.error, OSError, struct.error):
        return None
