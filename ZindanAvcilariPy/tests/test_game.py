"""Oyun motorunun testleri. Çalıştırmak için proje klasöründe:

    python -m unittest discover tests
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from zindan import ai, lang                                    # noqa: E402
from zindan.cards import create_door_deck, create_treasure_deck  # noqa: E402
from zindan.game import Game                                   # noqa: E402
from zindan.models import CardKind, Difficulty, GameSettings, Phase  # noqa: E402

TURKISH_LETTERS = set("çğıöşüÇĞİÖŞÜ")
KARTLAR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kartlar")


def has_turkish(s):
    return any(ch in TURKISH_LETTERS for ch in s)


class CardTests(unittest.TestCase):
    def setUp(self):
        self.cards = create_door_deck() + create_treasure_deck()

    def test_deck_sizes(self):
        self.assertEqual(len(self.cards), 107)
        self.assertEqual(len({c.name for c in self.cards}), 90)

    def test_every_card_translated(self):
        self.assertEqual(lang.missing(self.cards), [])
        for c in self.cards:
            self.assertFalse(has_turkish(c.name_en), c.name_en)
            self.assertFalse(has_turkish(c.describe(True)), c.name)

    def test_every_card_has_picture(self):
        from zindan.ui.art import file_key
        files = {os.path.splitext(f)[0] for f in os.listdir(KARTLAR)}
        for c in self.cards:
            self.assertIn(file_key(c.name), files, c.name)


class GameTests(unittest.TestCase):
    def play_many(self, difficulty, games):
        bad = []
        lines = 0
        for k in range(games):
            n = 3 + k % 4
            g = Game([(f"Bot {i + 1}", True) for i in range(n)], GameSettings(difficulty), seed=k)
            g.pause_for_humans = False

            def check(s):
                nonlocal lines
                lines += 1
                if "\u001f" not in s:
                    bad.append("tek dilli: " + s)
                elif has_turkish(lang.pick(s, True)):
                    bad.append("İngilizcede Türkçe: " + lang.pick(s, True))

            g.on_log.append(check)
            g.start()
            for _ in range(6000):
                if g.phase == Phase.GAME_OVER:
                    break
                ai.step(g)
            self.assertEqual(g.phase, Phase.GAME_OVER, f"oyun bitmedi ({difficulty}, {k})")
            self.assertGreaterEqual(g.winner.level, g.win_level)
            # hiçbir kart kaybolmamalı ya da çoğalmamalı
            total = (g.door_count + g.treasure_count + len(g._door_discard) + len(g._treasure_discard) +
                     sum(len(p.hand) + len(p.carried) + (p.race_card is not None) + (p.class_card is not None)
                         for p in g.players))
            self.assertEqual(total, 107, "kart sayısı değişti")
        self.assertEqual(bad[:5], [])
        return lines

    def test_ai_games_finish(self):
        for d in Difficulty:
            self.assertGreater(self.play_many(d, 40), 0)

    def test_errors_are_bilingual(self):
        g = Game([("A", False), ("B", False), ("C", False)], seed=1)
        g.start()
        err = g.end_turn()
        self.assertEqual(lang.pick(err, False), "Turunu bitirmeden önce aşamaları tamamlamalısın.")
        self.assertEqual(lang.pick(err, True), "Finish the turn phases before ending your turn.")

    def test_winning_level_cannot_be_bought(self):
        g = Game([("A", False), ("B", True), ("C", True)], GameSettings(Difficulty.ORTA, 5), seed=3)
        g.start()
        p = g.current
        p.level = 4
        card = next(c for c in create_treasure_deck() if c.kind == CardKind.LEVEL_UP)
        p.hand.append(card)
        self.assertIsNotNone(g.play(p, card))
        self.assertEqual(p.level, 4)


if __name__ == "__main__":
    unittest.main()
