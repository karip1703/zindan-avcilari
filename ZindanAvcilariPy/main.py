"""Zindan Avcıları — başlatma dosyası.

Çalıştırmak için bu klasörde:  python main.py
(Gerekli paket: pygame-ce →  python -m pip install -r requirements.txt)
"""

import os
import sys


def selftest():
    """Paketlenmiş exe'nin bütün resimleri ve yazı tiplerini bulduğunu denetler (pencere açmaz). Çıkış kodu 0 = sorun yok."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame

    from zindan.cards import create_door_deck, create_treasure_deck
    from zindan.gui import assets
    from zindan.gui import theme as th
    pygame.init()
    pygame.display.set_mode((64, 64))
    missing = [c.name for c in create_door_deck() + create_treasure_deck() if assets.card_art(c.name) is None]
    missing += [n for n in ("menu-arka-plan", "masa-duvar", "masa-zemin", "masa-panel", "masa-sol-ust", "masa-sag-ust")
                if assets.image(n) is None]
    if assets.icon() is None:
        missing.append("simge.ico")
    if th.text("Zindan ⚔ 🚪", th.body(14), th.TEXT).get_width() < 40:
        missing.append("yazı tipi")
    pygame.quit()
    if missing:
        print("Eksik:", ", ".join(missing))
    return 1 if missing else 0


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    from zindan.gui.app import run
    run()


if __name__ == "__main__":
    main()
