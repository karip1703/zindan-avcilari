"""Programı başlatır: ayarları yükler, pencereyi açar ve ana menüyü gösterir."""

from .. import prefs, updater
from . import core
from . import theme as th


def run():
    prefs.load()
    if prefs.data.get("selection"):
        th.selection_hex = prefs.data["selection"]
    updater.cleanup_old()
    app = core.App()
    from .menu import show_menu
    show_menu()
    app.run()
