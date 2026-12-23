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
        self.assertEqual(len(self.cards), 123)
        self.assertEqual(len({c.name for c in self.cards}), 106)

    def test_every_card_translated(self):
        self.assertEqual(lang.missing(self.cards), [])
        for c in self.cards:
            self.assertFalse(has_turkish(c.name_en), c.name_en)
            self.assertFalse(has_turkish(c.describe(True)), c.name)

    def test_every_card_has_picture(self):
        from zindan.gui.assets import key
        files = {key(os.path.splitext(f)[0]) for f in os.listdir(KARTLAR)}
        for c in self.cards:
            self.assertIn(key(c.name), files, c.name)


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
            expected = len(create_door_deck(g.win_level)) + len(create_treasure_deck())
            self.assertEqual(total, expected, "kart sayısı değişti")
        self.assertEqual(bad[:5], [])
        return lines

    def test_ai_games_finish(self):
        for d in Difficulty:
            self.assertGreater(self.play_many(d, 40), 0)

    def test_long_game_finishes(self):
        for k in range(15):
            g = Game([(f"Bot {i}", True) for i in range(4)], GameSettings(Difficulty.ORTA, 20), seed=k)
            g.start()
            for _ in range(12000):
                if g.phase == Phase.GAME_OVER:
                    break
                ai.step(g)
            self.assertEqual(g.phase, Phase.GAME_OVER)

    def test_door_monsters_match_level(self):
        """17. seviyede kapıdan 1-2 seviyelik canavar çıkmaz; 1. seviyede de çoğunlukla yenilebilir olanlar çıkar."""
        for level in (1, 5, 10, 17, 19):
            g = Game([("A", False), ("B", False)], GameSettings(Difficulty.ORTA, 20), seed=level)
            g.start()

            def count():
                return (g.door_count + g.treasure_count + len(g._door_discard) + len(g._treasure_discard) +
                        sum(len(p.hand) + len(p.carried) for p in g.players))
            total = count()
            low, high = g.depth_range(level)
            above = seen = 0
            for _ in range(300):
                g.current.level = level
                g.phase = Phase.TURN_START
                g.kick_door()
                if g.combat:
                    seen += 1
                    c = g.combat.monsters[0].card
                    self.assertGreaterEqual(c.level, low)
                    above += c.level > high
                    for m in g.combat.monsters[1:]:
                        self.assertLessEqual(m.card.level, level // 2)
                    for m in g.combat.monsters:
                        g.discard(m.card)
                    g.combat = None
                for p in g.players:                      # ele geçen kapı kartlarını geri koy
                    for c in [c for c in p.hand if c is g.last_drawn]:
                        p.hand.remove(c)
                        g.discard(c)
            self.assertGreater(seen, 60)
            self.assertLess(above / seen, 0.15)
            self.assertEqual(count(), total)

    def fight(self, name, level=10):
        g = Game([("A", False), ("B", False)], GameSettings(Difficulty.ORTA, 20), seed=1)
        g.start()
        g.current_index = 0
        g.players[0].level = level
        g.players[1].level = level + 1
        g._start_combat(next(c for c in create_door_deck() if c.name == name))
        return g, g.players[0], g.combat

    def test_easy_prey_gives_no_level(self):
        for level, gained in ((3, 1), (4, 0), (17, 0)):
            g, p, c = self.fight("Huysuz Tavuk", level)
            hand = len(p.hand)
            g.resolve_combat()
            self.assertEqual(p.level, level + gained)
            self.assertEqual(len(p.hand), hand + 1)       # hazine yine alınır

    def test_monster_abilities(self):
        g, p, c = self.fight("Tepegöz")
        self.assertEqual(g.monsters_power(), 17)
        c.helper = g.players[1]
        self.assertEqual(g.monsters_power(), 21)
        g, p, c = self.fight("Buz Kurdu")
        self.assertEqual(g.monsters_power(), 9)
        p.level = 12
        self.assertEqual(g.monsters_power(), 12)
        g, p, c = self.fight("Bataklık Hidrası")
        potion = next(x for x in create_treasure_deck() if x.name == "Dev Gücü İksiri")
        p.hand.append(potion)
        before = g.player_power()
        self.assertIsNone(g.play(p, potion))
        self.assertEqual((g.player_power(), g.monsters_power()), (before + 4, 17))
        g, p, c = self.fight("Ayna Şeytanı")
        gear = next(x for x in create_treasure_deck() if x.name == "Seyyar Top")
        p.carried.append(gear)
        p.equipped.append(gear)
        self.assertEqual(g.monsters_power(), 16)
        # online: katılan oyuncunun ekranında da aynı güç görünmeli
        from zindan.net import protocol
        mirror = Game([], None)
        protocol.apply_snapshot(mirror, protocol.Recorder(g).snapshot())
        self.assertEqual(mirror.monsters_power(), 16)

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

    def test_combat_needs_everyones_ok(self):
        """'Savaşı Bitir' diğer insanlara sorulur; biri kart oynarsa soru iptal olur, herkes onaylayınca savaş biter."""
        g = Game([("A", False), ("B", False), ("C", False)], seed=5)
        g.start()
        a, b, c = g.players
        g.current_index = 0
        door = create_door_deck()
        monster = next(x for x in door if x.kind == CardKind.MONSTER and x.level == 1)
        boost = next(x for x in door if x.kind == CardKind.ENHANCER and x.bonus > 0)
        b.hand.append(boost)
        g._start_combat(monster)
        self.assertIsNone(g.human_resolve(a))
        self.assertIsNotNone(g.combat)                                  # savaş hemen bitmez
        self.assertEqual(g.combat.finish_pending, [b, c])
        self.assertIsNotNone(g.human_resolve(a))                        # cevap beklenirken yeniden basılamaz
        self.assertIsNone(g.play(b, boost, on_monster=g.combat.monsters[0]))
        self.assertIsNone(g.combat.finish_pending)                      # müdahale soruyu iptal etti
        self.assertIsNone(g.human_resolve(a))
        r = g.combat.finish_round
        g.allow_finish(c)
        self.assertEqual(g.combat.finish_pending, [b])
        self.assertEqual(g.combat.finish_round, r)
        g.allow_finish(b)
        self.assertIsNone(g.combat)                                     # herkes onayladı: savaş bitti

    def test_computer_fight_waits_for_humans(self):
        g = Game([("Bot", True), ("A", False), ("B", False)], seed=2)
        g.pause_for_humans = True
        g.human_wait_seconds = 0
        g.start()
        g.current_index = 0
        monster = next(x for x in create_door_deck() if x.kind == CardKind.MONSTER and x.level == 1)
        g._start_combat(monster)
        self.assertTrue(ai.step(g))
        self.assertEqual(g.combat.finish_pending, g.players[1:])
        g.allow_finish(g.players[1])
        self.assertTrue(ai.step(g))                                     # B henüz cevap vermedi
        g.allow_finish(g.players[2])
        self.assertIsNone(g.combat)


if __name__ == "__main__":
    unittest.main()
