"""Zindan Avcıları — başlatma dosyası.

Çalıştırmak için bu klasörde:  python main.py
"""

import sys

from zindan.ui.app import App, set_icon


def selftest():
    """Paketlenmiş exe'nin bütün resimleri bulduğunu denetler (pencere açmaz). Çıkış kodu 0 = sorun yok."""
    import tkinter as tk

    from zindan.cards import create_door_deck, create_treasure_deck
    from zindan.ui import art, backdrop
    root = tk.Tk()
    root.withdraw()
    missing = [c.name for c in create_door_deck() + create_treasure_deck() if art.get(c.name) is None]
    missing += [n for n in ("menu-arka-plan", "masa-duvar", "masa-zemin", "masa-panel", "masa-sol-ust", "masa-sag-ust")
                if backdrop.image(n) is None]
    if not set_icon(root):
        missing.append("simge.ico")
    root.destroy()
    return 1 if missing else 0


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    App().run()


if __name__ == "__main__":
    main()
