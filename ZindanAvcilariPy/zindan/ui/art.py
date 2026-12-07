"""Kart resimleri: proje klasöründeki 'kartlar' klasöründen okunur.

Dosya adı kartın Türkçe adından türetilir: "Dev Örümcek" → "dev-orumcek.png".
Büyük/küçük harf, Türkçe karakter ve boşluk/tire farkı önemsenmez.
Resmi olmayan kart resimsiz olarak çizilir.
"""

import os
import tkinter as tk

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "kartlar")

_TR = str.maketrans("ıİşŞğĞüÜöÖçÇâîû", "iissgguuooccaiu")
_index = None      # anahtar → dosya yolu
_images = {}       # anahtar → PhotoImage (Tk, resmi silmesin diye referansı burada tutar)


def key(name):
    """'Dev Örümcek' → 'devorumcek' (sadece harf ve rakamlar)."""
    s = name.translate(_TR).lower()
    return "".join(ch for ch in s if ch.isascii() and ch.isalnum())


def file_key(name):
    """'Dev Örümcek' → 'dev-orumcek' (dosya adı)."""
    s = name.translate(_TR).lower()
    out = []
    for ch in s:
        if ch.isascii() and ch.isalnum():
            out.append(ch)
        elif ch in " -_" and out and out[-1] != "-":
            out.append("-")
    return "".join(out).strip("-")


def _ensure_index():
    global _index
    if _index is not None:
        return
    _index = {}
    if os.path.isdir(FOLDER):
        for f in os.listdir(FOLDER):
            base, ext = os.path.splitext(f)
            if ext.lower() in (".png", ".gif"):
                _index[key(base)] = os.path.join(FOLDER, f)


def get(card_name):
    """Kartın resmi (PhotoImage) ya da None. Tk penceresi açıldıktan sonra çağrılmalı."""
    _ensure_index()
    k = key(card_name)
    if k not in _images:
        path = _index.get(k)
        img = None
        if path:
            try:
                img = tk.PhotoImage(file=path)
            except tk.TclError:
                img = None   # bozuk dosya: resimsiz çiz
        _images[k] = img
    return _images[k]
