"""Kullanıcı ayarları: dil, oyuncu adı, seçili kart rengi. JSON dosyasında saklanır."""

import json
import os

from . import lang

_folder = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "ZindanAvcilari")
FILE = os.path.join(_folder, "ayarlar_python.json")

data = {
    "language": "",
    "name": "",
    "selection": "",
    "ai_speed": 900,
}


def _import_from_csharp():
    """İlk açılışta C# sürümünün ayarlarını (dil, seçili kart rengi, oyuncu adı) devral."""
    try:
        with open(os.path.join(_folder, "ayarlar.json"), encoding="utf-8-sig") as f:
            old = json.load(f)
        if old.get("Language") in ("tr", "en"):
            data["language"] = old["Language"]
        if isinstance(old.get("SelectionColor"), str) and old["SelectionColor"].startswith("#"):
            data["selection"] = old["SelectionColor"]
    except (OSError, ValueError, AttributeError):
        pass
    try:
        with open(os.path.join(_folder, "isim.txt"), encoding="utf-8-sig") as f:
            data["name"] = f.read().strip()[:20]
    except OSError:
        pass


def load():
    try:
        with open(FILE, encoding="utf-8") as f:
            data.update(json.load(f))
    except FileNotFoundError:
        _import_from_csharp()
    except (OSError, ValueError):
        pass
    lang.init(data.get("language"))


def save():
    data["language"] = lang.current()
    try:
        os.makedirs(_folder, exist_ok=True)
        with open(FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass   # ayar kaydedilemezse oyun yine de çalışsın
