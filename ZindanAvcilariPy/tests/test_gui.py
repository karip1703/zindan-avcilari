"""Arayüzün görünmez ekranda (pencere açmadan) çalıştığını denetler.

Ana menü, kurallar ve yeni oyun pencereleri çizilir; sonra sadece bilgisayarlardan oluşan bir oyun
arayüzle birlikte sonuna kadar oynatılır. pygame-ce kurulu değilse testler atlanır.
"""

import os
import sys
import tempfile
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import pygame  # noqa: F401
except ImportError:      # pragma: no cover
    pygame = None


@unittest.skipIf(pygame is None, "pygame-ce kurulu değil")
class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from zindan import prefs
        cls.tmp = tempfile.TemporaryDirectory()
        prefs._folder = cls.tmp.name                       # gerçek ayar dosyasına dokunma
        prefs.FILE = os.path.join(cls.tmp.name, "ayarlar_python.json")
        prefs.load()
        from zindan.gui import core
        from zindan.gui.menu import show_menu
        core.FPS = 0
        cls.core = core
        cls.app = core.App()
        show_menu()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()
        cls.tmp.cleanup()

    def frames(self, n):
        for _ in range(n):
            self.app._frame()

    def close_dialogs_soon(self, answer=None):
        """Açılan iletişim pencerelerini kısa süre sonra kapatır (varsayılan düğmeye basar ya da vazgeçer)."""
        def close():
            for m in list(self.app.modals):
                if answer == "cancel" or getattr(m, "default", None) is None:
                    m.cancel()
                else:
                    m.default.command()
            self._closer = self.app.after(20, close)
        self._closer = self.app.after(20, close)

    def tearDown(self):
        self.app.cancel(getattr(self, "_closer", None))

    def test_menu_and_dialogs(self):
        from zindan.gui import dialogs
        from zindan.gui.menu import show_menu
        show_menu()
        self.frames(5)
        self.assertEqual(self.app.screen.get_size(), (780, 560))
        self.close_dialogs_soon("cancel")
        dialogs.show_rules()
        self.app.view.local_game()                               # kurulum penceresi açılır, vazgeçilir
        self.assertFalse(dialogs.ask("Emin misin?", "Soru"))     # vazgeçilen soru 'hayır' sayılır
        self.assertEqual(self.app.modals, [])

    def test_every_door_card_has_model(self):
        """Kapıdan çıkabilen her kartın kendi 3B modeli var ve çizilebiliyor."""
        from zindan.cards import create_door_deck
        from zindan.gui import model3d
        surf = pygame.Surface((300, 300))
        for name in sorted({c.name for c in create_door_deck()}):
            m = model3d.build(name, fallback=False)
            self.assertIsNotNone(m, name)
            model3d.render(surf, m, 150, 280, 100, 0.5, 1.0, 0.5)

    def test_character_window(self):
        """Karakter penceresi her eşya ve ırk/sınıf birleşimiyle çizilebiliyor; çift tıklayınca eşya çıkarılıyor."""
        from zindan.cards import create_door_deck, create_treasure_deck
        from zindan.gui.character import CharacterDialog
        from zindan.gui.hero3d import hero
        from zindan.gui.menu import show_game
        from zindan.models import CardKind, Difficulty, GameSettings, Phase
        door = create_door_deck()
        items = [c for c in create_treasure_deck() if c.kind == CardKind.ITEM]
        surf = pygame.Surface((300, 300))
        from zindan.gui import model3d
        for race in [None] + sorted({c.name for c in door if c.kind == CardKind.RACE}):
            for cls in [None] + sorted({c.name for c in door if c.kind == CardKind.CLASS}):
                model3d.render(surf, hero(race, cls, items), 150, 280, 60, 0.4, 1.0)
        show_game({"mode": "local", "players": [("Ali", False), ("Bot 1", True), ("Bot 2", True)],
                   "settings": GameSettings(Difficulty.ORTA, 10)})
        v = self.app.view
        g = v.game
        v.ai_speed = 10 ** 6
        g.current_index = 0
        g.phase = Phase.TURN_START
        me = g.players[0]
        helmet = next(c for c in items if c.name == "Boynuzlu Kask")
        axe = next(c for c in items if c.name == "Dev Balta")
        me.carried = [helmet, axe]
        me.equipped = [helmet, axe]
        v.refresh_all()
        d = CharacterDialog(v, 0)
        self.app.modals.append(d)
        try:
            for _ in range(5):
                self.app._frame()
            self.assertEqual(sum(1 for _, c, ghost in d.slots if ghost), 1)      # çift el: öteki el yarı saydam
            rect = next(r for r, c, ghost in d.slots if c is helmet)
            for _ in range(2):
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=rect.center, button=1))
                self.app._frame()
            self.assertNotIn(helmet, me.equipped)
        finally:
            self.app.modals.remove(d)

    def test_door_scene(self):
        """Kapı tekmelenince sahne oynar, bu sırada bilgisayar bekler, tıklayınca geçilir."""
        from zindan import prefs
        from zindan.gui.menu import show_game
        from zindan.models import Difficulty, GameSettings, Phase
        prefs.data["door_anim"] = "all"
        show_game({"mode": "local", "players": [("Ali", False), ("Bot 1", True), ("Bot 2", True)],
                   "settings": GameSettings(Difficulty.ORTA, 10)})
        v = self.app.view
        g = v.game
        v.ai_speed = 1
        g.current_index = 0
        g.phase = Phase.TURN_START
        g.combat = None
        v.refresh_all()
        self.close_dialogs_soon()
        v.b_kick.command()
        self.assertIsNotNone(v.cinema)
        state = (g.current_index, g.phase)
        self.frames(30)
        self.assertIsNotNone(v.cinema)
        self.assertEqual((g.current_index, g.phase), state)        # sahne sürerken bilgisayar oynamaz
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(400, 400), button=1))
        for _ in range(400):
            self.app._frame()
            if v.cinema is None:
                break
        self.assertIsNone(v.cinema)

    def test_full_computer_game(self):
        from zindan import prefs
        from zindan.gui.menu import show_game
        from zindan.models import Difficulty, GameSettings, Phase
        prefs.data["door_anim"] = "off"                            # hızlı bitsin
        show_game({"mode": "local", "players": [(f"Bot {i}", True) for i in range(4)],
                   "settings": GameSettings(Difficulty.ORTA, 5)})
        v = self.app.view
        v.ai_speed = 1
        self.close_dialogs_soon()
        steps = 0
        while v.game.phase != Phase.GAME_OVER and steps < 20000:
            self.app._frame()
            steps += 1
        self.assertEqual(v.game.phase, Phase.GAME_OVER)
        self.frames(10)
        self.assertGreater(len(v.log_lines), 10)


if __name__ == "__main__":
    unittest.main()
