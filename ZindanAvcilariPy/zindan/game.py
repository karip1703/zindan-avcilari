"""Oyun kurallarını uygulayan motor. Arayüzden bağımsızdır: ekran kütüphanesini hiç bilmez.

Arayüz, oyuncunun yaptığı hamleleri ``Game`` sınıfının metotlarıyla yapar.
Hamle geçersizse metot bir hata metni döndürür, geçerliyse ``None`` döner.
Oyunda olan her şey ``on_log`` dinleyicilerine iki dilli bir günlük satırı olarak bildirilir.
"""

import random
import time

from . import ai
from .cards import create_door_deck, create_treasure_deck
from .lang import B, card_name
from .models import (Bad, CardKind, CharClass, DeckType, GameSettings, Phase, Player, Race, Slot,
                     bad_text, kind_name, signed, slot_name)

AMBUSH_LEVEL = 5      # bu seviyeden sonra kapıdaki canavarın yanında küçük bir canavar daha çıkabilir
AMBUSH_CHANCE = 0.2
SURPRISE_CHANCE = 0.08   # kapıdan seviyenin çok üstünde bir canavar çıkma ihtimali
FINISH_WAIT = 60      # "Bitirebilir miyim?" sorusuna cevap için saniye


class MonsterInPlay:
    """Savaştaki bir canavar ve üzerine oynanan geliştiriciler."""

    def __init__(self, card):
        self.card = card
        self.enhancers = []

    @property
    def enhancer_bonus(self):
        return sum(e.bonus for e in self.enhancers)

    @property
    def treasure_count(self):
        return max(0, self.card.treasures + sum(e.treasure_mod for e in self.enhancers))


class Combat:
    def __init__(self, fighter):
        self.monsters = []
        self.fighter = fighter
        self.helper = None
        self.helper_share = 0
        self.player_bonus = 0          # tek seferlik kartlar, lanet cezaları
        self.rage = {}                 # Barbar öfkesi: oyuncu → atılan kart sayısı
        self.flee_magic = {}           # Sihirbaz kaçış büyüsü
        self.auto_escape = False
        self.used_cards = []
        self.ai_prepared = False
        self.ai_reacted = False
        self.interference_done = False
        self.waiting_humans = False
        self.waiting_since = 0.0
        self.finish_pending = None     # "Bitirebilir miyim?" sorusunun cevabını henüz vermemiş insanlar
        self.finish_since = 0.0
        self.finish_round = 0          # her yeni soruda artar (arayüz aynı soruyu iki kez sormasın)
        self.mirror_finish_left = 0    # katılanda: odayı kurandan gelen kalan süre

    @property
    def fighters(self):
        return [self.fighter] + ([self.helper] if self.helper else [])


class HelpRequest:
    """Cevabı beklenen yardım isteği (insan oyuncuya yapılan)."""

    def __init__(self, fighter, helper, share):
        self.fighter = fighter
        self.helper = helper
        self.share = share
        self.since = time.monotonic()


def _a(word):
    """İngilizce belirsiz tanımlık: 'an Elf', 'a Dwarf'."""
    return ("an " if word[:1].upper() in "AEIOU" else "a ") + word


class Game:
    def __init__(self, setup, settings=None, seed=None):
        """setup: [(ad, bilgisayar_mı), ...]"""
        self.settings = settings or GameSettings()
        self.players = [Player(name, is_ai) for name, is_ai in setup]
        self.current_index = 0
        self.phase = Phase.TURN_START
        self.combat = None
        self.winner = None
        self.last_drawn = None
        self.pending_help = None
        self.pause_for_humans = True   # bilgisayar savaşlarında insanların müdahalesini bekle
        self.human_wait_seconds = 0    # bu bekleme kaç saniye sürsün (0 = 'Savaşı Bitir'e basılana kadar)
        self.rng = random.Random(seed)
        self._door_deck, self._treasure_deck = [], []
        self._door_discard, self._treasure_discard = [], []
        self.finish_serial = 0          # "Bitirebilir miyim?" sorularının sayacı (oyun boyunca artar)
        self.on_log = []               # f(satır) — iki dilli günlük satırı
        self.on_dice = []              # f(oyuncu, zar, toplam, kaçtı_mı)

    # ------------------------------------------------------------ yardımcılar

    @property
    def current(self):
        return self.players[self.current_index]

    @property
    def win_level(self):
        return self.settings.win_level

    @property
    def max_bought_level(self):
        """Kartla veya satışla çıkılabilecek en yüksek seviye (son seviye canavarla alınır)."""
        return self.win_level - 1

    # Online oyunda katılan oyuncunun bilgisayarındaki oyun bir "ayna"dır: kuralları çalıştırmaz,
    # durumu odayı kuran bilgisayardan gelir (net/protocol.py → apply_snapshot).
    is_mirror = False
    mirror_door = mirror_treasure = 0
    mirror_wait_seconds = 0

    @property
    def door_count(self):
        return self.mirror_door if self.is_mirror else len(self._door_deck)

    @property
    def treasure_count(self):
        return self.mirror_treasure if self.is_mirror else len(self._treasure_deck)

    def log(self, line):
        for f in self.on_log:
            f(line)

    # ------------------------------------------------------------ hazırlık / desteler

    def start(self):
        self._door_deck = self._shuffle(create_door_deck(self.win_level))
        self._treasure_deck = self._shuffle(create_treasure_deck())
        n = self.settings.start_cards
        for p in self.players:
            self._draw_to(p, DeckType.DOOR, n)
            self._draw_to(p, DeckType.TREASURE, n)
        self.current_index = self.rng.randrange(len(self.players))
        s = self.settings
        icon = GameSettings.icon(s.difficulty)
        self.log(B(f"{icon} {s.name(False)} — kazanmak için {self.win_level}. seviyeye ulaş! ({s.describe(False)})",
                   f"{icon} {s.name(True)} — reach level {self.win_level} to win! ({s.describe(True)})"))
        self.log(B(f"Oyun başladı! Herkese {n} kapı + {n} hazine kartı dağıtıldı. Zar atıldı, ilk oyuncu: {self.current.name}",
                   f"Game started! Everyone got {n} door + {n} treasure cards. The dice picked the first player: {self.current.name}"))
        self._begin_turn()

    def _shuffle(self, cards):
        self.rng.shuffle(cards)
        return cards

    def draw(self, deck_type):
        """Desteden bir kart çeker. Deste bittiyse ıskartalar karıştırılır."""
        deck = self._door_deck if deck_type == DeckType.DOOR else self._treasure_deck
        discard = self._door_discard if deck_type == DeckType.DOOR else self._treasure_discard
        if not deck:
            if not discard:
                return None
            deck.extend(discard)
            discard.clear()
            self._shuffle(deck)
            if deck_type == DeckType.DOOR:
                self.log(B("Kapı destesi bitti, ıskartalar karıştırıldı.", "The door deck ran out; the discards were reshuffled."))
            else:
                self.log(B("Hazine destesi bitti, ıskartalar karıştırıldı.", "The treasure deck ran out; the discards were reshuffled."))
        return deck.pop()

    def _draw_to(self, p, deck_type, n):
        for _ in range(n):
            c = self.draw(deck_type)
            if c:
                p.hand.append(c)

    def discard(self, card):
        (self._door_discard if card.deck == DeckType.DOOR else self._treasure_discard).append(card)

    # ------------------------------------------------------------ tur akışı

    def _begin_turn(self):
        for p in self.players:
            p.dead = False             # ölüler bir sonraki oyuncunun sırasında canlanır
        cur = self.current
        self.phase = Phase.TURN_START
        self.last_drawn = None
        self.log(B(f"──── Sıra: {cur.name} (Seviye {cur.level}) ────", f"──── Turn: {cur.name} (Level {cur.level}) ────"))
        if cur.needs_revive:
            cur.needs_revive = False
            n = self.settings.start_cards
            self._draw_to(cur, DeckType.DOOR, n)
            self._draw_to(cur, DeckType.TREASURE, n)
            self.log(B(f"{cur.name} yeni bir karakterle döndü ve {n} kapı + {n} hazine çekti.",
                       f"{cur.name} returns with a new character and draws {n} door + {n} treasure."))

    def kick_door(self):
        if self.phase != Phase.TURN_START:
            return B("Kapıyı şimdi tekmeleyemezsin.", "You can't kick the door now.")
        c = self.draw(DeckType.DOOR)
        if c is None:
            self.phase = Phase.AFTER_DOOR
            return B("Kapı destesinde kart kalmadı.", "The door deck is empty.")
        cur = self.current
        if c.kind == CardKind.MONSTER:
            c = self._fit_to_depth(c, cur.level)
        self.last_drawn = c
        self.log(B(f"{cur.name} kapıyı tekmeledi: {c.name} ({kind_name(c.kind, False)})",
                   f"{cur.name} kicks open the door: {c.name_en} ({kind_name(c.kind, True)})"))
        if c.kind == CardKind.MONSTER:
            self._start_combat(c)
            self._maybe_ambush(cur)
        elif c.kind == CardKind.CURSE:
            self._apply_curse(c, cur)
            self.phase = Phase.AFTER_DOOR
        else:
            cur.hand.append(c)
            self.log(B(f"{c.name} kartı {cur.name} oyuncusunun eline geçti.", f"{c.name_en} goes to {cur.name}'s hand."))
            self.phase = Phase.AFTER_DOOR
        return None

    # --- zindan derinliği: kapıdan çıkan canavar, kapıyı kıranın seviyesine uygun olur

    @staticmethod
    def depth_range(level):
        """Bu seviyedeki oyuncunun kapısından çıkan canavarların (en düşük, en yüksek) seviyesi."""
        return max(1, int(level * 0.75)), int(level * 1.5 + 5)

    def _take_monster(self, fits):
        """Desteden, yoksa ıskartadan uygun bir canavarın yerini (deste, sıra) döndürür. Yoksa None."""
        for pile in (self._door_deck, self._door_discard):
            found = [i for i, c in enumerate(pile) if c.kind == CardKind.MONSTER and fits(c)]
            if found:
                return pile, self.rng.choice(found)
        return None

    def _fit_to_depth(self, card, level):
        """Çekilen canavar bu derinliğe uygun değilse uygun biriyle yer değiştirir (kart sayısı değişmez)."""
        low, high = self.depth_range(level)
        if card.level > high and self.rng.random() < SURPRISE_CHANCE:
            return card
        if low <= card.level <= high:
            return card
        spot = self._take_monster(lambda c: low <= c.level <= high)
        if spot is None:                       # uygun canavarların hepsi oyuncuların elinde: en yakınını bul
            def gap(c):
                return max(low - c.level, c.level - high, 0)
            rest = [c for c in self._door_deck + self._door_discard if c.kind == CardKind.MONSTER]
            best = min([gap(card)] + [gap(c) for c in rest])
            if best == gap(card):
                return card
            spot = self._take_monster(lambda c: gap(c) == best)
        pile, i = spot
        pile[i], card = card, pile[i]
        return card

    def _maybe_ambush(self, cur):
        """Derinlerde canavarlar yalnız gezmez: bazen yanında küçük bir canavar daha çıkar."""
        if cur.level < AMBUSH_LEVEL or self.rng.random() >= AMBUSH_CHANCE:
            return
        spot = self._take_monster(lambda c: c.level <= cur.level // 2)
        if spot is None:
            return
        pile, i = spot
        extra = pile.pop(i)
        self.combat.monsters.append(MonsterInPlay(extra))
        self.log(B(f"⚔ PUSU! {extra.name} (seviye {extra.level}) de savaşa katıldı.",
                   f"⚔ AMBUSH! {extra.name_en} (level {extra.level}) joins the fight too."))

    @staticmethod
    def is_easy_prey(m, fighter):
        """Savaşanın seviyesinin üçte birinden zayıf canavar hazine verir ama seviye vermez."""
        return (m.card.level + m.enhancer_bonus) * 3 < fighter.level

    def look_for_trouble(self, monster):
        cur = self.current
        if self.phase != Phase.AFTER_DOOR:
            return B("Bela aramak için kapıyı tekmelemiş ve canavar çıkmamış olmalı.",
                     "You can only look for trouble after kicking the door and finding no monster.")
        if monster is None or monster.kind != CardKind.MONSTER or monster not in cur.hand:
            return B("Elinden bir canavar kartı seçmelisin.", "Pick a monster card from your hand.")
        cur.hand.remove(monster)
        self.last_drawn = monster
        self.log(B(f"{cur.name} bela arıyor ve {monster.name} ile kapışıyor!", f"{cur.name} looks for trouble and takes on {monster.name_en}!"))
        self._start_combat(monster)
        return None

    def loot_room(self):
        if self.phase != Phase.AFTER_DOOR:
            return B("Odayı şimdi yağmalayamazsın.", "You can't loot the room now.")
        self._draw_to(self.current, DeckType.DOOR, 1)
        self.log(B(f"{self.current.name} odayı yağmaladı (kapalı bir kapı kartı çekti).",
                   f"{self.current.name} loots the room (draws a face-down door card)."))
        self.phase = Phase.TURN_END
        return None

    def end_turn(self):
        cur = self.current
        if self.phase != Phase.TURN_END:
            return B("Turunu bitirmeden önce aşamaları tamamlamalısın.", "Finish the turn phases before ending your turn.")
        if len(cur.hand) > cur.hand_limit:
            return B(f"Elinde en fazla {cur.hand_limit} kart olabilir. Fazlasını oyna ya da seçip 'Bağışla'.",
                     f"You can hold at most {cur.hand_limit} cards. Play the extras or select them and 'Donate'.")
        self.current_index = (self.current_index + 1) % len(self.players)
        self._begin_turn()
        return None

    # ------------------------------------------------------------ savaş

    def _start_combat(self, monster):
        cur = self.current
        self.combat = Combat(cur)
        self.combat.monsters.append(MonsterInPlay(monster))
        self.phase = Phase.COMBAT
        self.log(B(f"⚔ SAVAŞ! {cur.name} (güç {cur.base_strength}) ⟷ {monster.name} (seviye {monster.level})",
                   f"⚔ COMBAT! {cur.name} (strength {cur.base_strength}) ⟷ {monster.name_en} (level {monster.level})"))
        if cur.next_combat_penalty > 0:
            self.combat.player_bonus -= cur.next_combat_penalty
            self.log(B(f"Talihsizlik laneti işledi: {cur.name} bu savaşta -{cur.next_combat_penalty}.",
                       f"The Bad Luck curse strikes: {cur.name} gets -{cur.next_combat_penalty} in this fight."))
            cur.next_combat_penalty = 0

    def player_power(self):
        c = self.combat
        if c is None:
            return 0
        p = sum(f.base_strength for f in c.fighters) + c.player_bonus + sum(c.rage.values())
        undead = sum(1 for m in c.monsters if m.card.undead)
        if any(f.char_class == CharClass.RAHIP for f in c.fighters):
            p += 3 * undead
        return p

    def monster_power(self, m):
        v = m.enhancer_bonus
        if self.combat is None:
            return v + self.card_power(m.card, [])
        shots = sum(1 for u in self.combat.used_cards if u.bonus > 0)
        return v + self.card_power(m.card, self.combat.fighters, shots)

    def card_power(self, card, fighters, shots=0):
        """Canavar kartının bu savaşçılara karşı gücü (geliştiriciler hariç). fighters: [savaşan, yardımcı]."""
        v = max(1, card.level + self.settings.monster_bonus)
        if not fighters:
            return v
        lead = fighters[0]
        if card.vs_bonus and any(
                (card.vs_race != Race.NONE and f.race == card.vs_race) or
                (card.vs_class != CharClass.NONE and f.char_class == card.vs_class)
                for f in fighters):
            v += card.vs_bonus
        if len(fighters) > 1:
            v += card.helper_bonus
        if card.leader_bonus and lead.level >= max(p.level for p in self.players):
            v += card.leader_bonus
        v += card.one_shot_bonus * shots
        if card.mirror_gear:
            v += max(0, lead.gear_bonus) // 2
        return v

    def monsters_power(self):
        return sum(self.monster_power(m) for m in self.combat.monsters) if self.combat else 0

    def player_winning(self):
        if self.combat is None:
            return False
        a, b = self.player_power(), self.monsters_power()
        return a > b or (a == b and any(f.char_class == CharClass.BARBAR for f in self.combat.fighters))

    def ask_for_help(self, helper, share):
        c = self.combat
        if c is None:
            return B("Şu an savaş yok.", "There is no combat right now.")
        if c.helper is not None:
            return B("Zaten bir yardımcın var.", "You already have a helper.")
        if helper is None or helper is c.fighter or helper.dead:
            return B("Bu oyuncu yardım edemez.", "That player can't help.")
        if self.pending_help is not None:
            return B("Zaten cevabı beklenen bir yardım isteğin var.", "You already have a help request waiting for an answer.")
        if not helper.is_ai:
            self.pending_help = HelpRequest(c.fighter, helper, share)
            self.log(B(f"{c.fighter.name}, {helper.name} oyuncusundan {share} hazine karşılığında yardım istedi. Cevap bekleniyor...",
                       f"{c.fighter.name} asks {helper.name} for help in exchange for {share} treasure. Waiting for an answer..."))
            return None
        if not ai.will_help(self, helper, share):
            msg = B(f"{helper.name} yardım etmeyi reddetti.", f"{helper.name} refuses to help.")
            self.log(msg)
            return msg
        c.helper = helper
        c.helper_share = share
        self.log(B(f"{helper.name}, {share} hazine karşılığında savaşa yardıma geldi! (güç +{helper.base_strength})",
                   f"{helper.name} joins the fight for {share} treasure! (strength +{helper.base_strength})"))
        return None

    def respond_help(self, p, yes):
        h = self.pending_help
        if h is None or h.helper is not p:
            return B("Sana gelen bir yardım isteği yok.", "Nobody has asked you for help.")
        self.pending_help = None
        c = self.combat
        if c is None or c.fighter is not h.fighter or c.helper is not None:
            return None
        if not yes:
            self.log(B(f"{p.name} yardım etmeyi reddetti.", f"{p.name} refuses to help."))
            return None
        c.helper = p
        c.helper_share = h.share
        if c.finish_pending:
            c.finish_pending = [o for o in c.finish_pending if o is not p]
            self._combat_changed(p)
        self.log(B(f"{p.name}, {h.share} hazine karşılığında savaşa yardıma geldi! (güç +{p.base_strength})",
                   f"{p.name} joins the fight for {h.share} treasure! (strength +{p.base_strength})"))
        return None

    def tick(self):
        """Zaman aşımlarını denetler. Bir şey değiştiyse True döner."""
        h = self.pending_help
        if h is not None and time.monotonic() - h.since > 45:
            self.log(B(f"{h.helper.name} yardım isteğine cevap vermedi (reddedilmiş sayıldı).",
                       f"{h.helper.name} didn't answer the help request (counted as a refusal)."))
            self.pending_help = None
            return True
        c = self.combat
        if c is not None and c.finish_pending:
            # bilgisayara dönen ya da ölen oyuncunun cevabı beklenmez
            gone = [o for o in c.finish_pending if o.is_ai or o.dead or o not in self.players]
            late = not c.fighter.is_ai and time.monotonic() - c.finish_since > FINISH_WAIT
            if late:
                self.log(B(f"{', '.join(o.name for o in c.finish_pending)} {FINISH_WAIT} saniyede cevap vermedi; savaş bitiyor.",
                           f"{', '.join(o.name for o in c.finish_pending)} didn't answer in {FINISH_WAIT} seconds; the combat ends."))
                gone = list(c.finish_pending)
            if gone:
                c.finish_pending = [o for o in c.finish_pending if o not in gone]
                if not c.finish_pending:
                    self._finish_now()
                return True
        return False

    # --- "Bitirebilir miyim?": savaş, diğer oyuncular onay vermeden bitmez

    def _humans_to_ask(self, c):
        return [o for o in self.players if not o.is_ai and not o.dead and o not in c.fighters]

    def ask_finish(self, c):
        """Diğer insan oyunculara savaşın bitip bitemeyeceğini sorar. Sorulacak kimse yoksa False döner."""
        others = self._humans_to_ask(c)
        if not others:
            return False
        c.finish_pending = others
        c.finish_since = time.monotonic()
        self.finish_serial += 1
        c.finish_round = self.finish_serial
        self.log(B(f"❓ {c.fighter.name} savaşı bitirmek istiyor. Bekleniyor: {', '.join(o.name for o in others)} "
                   f"(araya kart oynayabilir ya da 'Bitirebilir' diyebilir).",
                   f"❓ {c.fighter.name} wants to resolve the combat. Waiting for: {', '.join(o.name for o in others)} "
                   f"(they may play cards first, or say 'Go ahead')."))
        return True

    def allow_finish(self, p):
        """p oyuncusu 'Bitirebilir' dedi."""
        c = self.combat
        if c is None or not c.finish_pending or p not in c.finish_pending:
            return None                    # soru çoktan kapandı (zaman aşımı, iptal): sessizce geç
        c.finish_pending.remove(p)
        self.log(B(f"✔ {p.name}: bitirebilirsin.", f"✔ {p.name}: go ahead."))
        if not c.finish_pending:
            self._finish_now()
        return None

    def _finish_now(self):
        c = self.combat
        if c is None:
            return
        c.finish_pending = None
        if c.fighter.is_ai:
            ai.react(self)
        self.resolve_combat()

    def _combat_changed(self, p):
        """Soru açıkken biri savaşı değiştirdi: herkesin yeniden düşünebilmesi için soru yenilenir."""
        c = self.combat
        if c is None or not c.finish_pending:
            return
        if c.fighter.is_ai:
            c.finish_pending = self._humans_to_ask(c)       # bilgisayarın savaşı: herkes yeniden onay verir
            self.finish_serial += 1
            c.finish_round = self.finish_serial
            self.log(B(f"{p.name} savaşa müdahale etti; herkesin yeniden 'Bitirebilir' demesi gerekiyor.",
                       f"{p.name} interfered; everyone has to say 'Go ahead' again."))
        else:
            c.finish_pending = None
            self.log(B(f"{p.name} savaşa müdahale etti! {c.fighter.name}, durumu değerlendirip yeniden 'Savaşı Bitir'e basmalı.",
                       f"{p.name} interfered with the fight! {c.fighter.name} should rethink and press 'Resolve Combat' again."))

    def human_resolve(self, p):
        """Bir insan oyuncu 'Savaşı Bitir'e bastı."""
        c = self.combat
        if c is None:
            return B("Şu an savaş yok.", "There is no combat right now.")
        if self.pending_help is not None:
            return B("Önce yardım isteğinin cevabı bekleniyor.", "Waiting for the answer to the help request first.")
        if not c.fighter.is_ai:
            if p is not c.fighter:
                return B("Savaşı sadece savaşan oyuncu bitirebilir.", "Only the fighting player can resolve the combat.")
            if c.finish_pending:
                return B("Diğer oyuncuların cevabı bekleniyor.", "Waiting for the other players to answer.")
            if not c.interference_done and self.interference_round() > 0:
                return B("Rakipler savaşa müdahale etti! Günlüğe bak, durumu değerlendir ve tekrar 'Savaşı Bitir'e bas.",
                         "Your rivals interfered with the fight! Check the log, rethink, and press 'Resolve Combat' again.")
            if self.ask_finish(c):
                return None
        else:
            if not c.waiting_humans:
                return B("Bilgisayar oyuncusu henüz hazırlanıyor.", "The computer player is still getting ready.")
            if p.is_ai or p.dead:
                return B("Bu savaşı bitiremezsin.", "You can't resolve this combat.")
            if c.finish_pending:
                return self.allow_finish(p)
            ai.react(self)
        self.resolve_combat()
        return None

    def use_ability(self, p, card):
        err = self._use_ability(p, card)
        if err is None:
            self._combat_changed(p)
        return err

    def _use_ability(self, p, card):
        c = self.combat
        if c is None:
            return B("Sınıf yetenekleri savaşta kullanılır.", "Class abilities are used in combat.")
        if p not in c.fighters:
            return B("Sadece savaşan oyuncular yetenek kullanabilir.", "Only fighting players can use abilities.")
        if card not in p.hand and card not in p.carried:
            return B("Atılacak kartı elinden veya önünden seçmelisin.", "Pick the card to discard from your hand or your table.")
        if p.char_class == CharClass.BARBAR:
            used = c.rage.get(p, 0)
            if used >= 3:
                return B("Öfke ile en fazla 3 kart atabilirsin.", "You can discard at most 3 cards for Rage.")
            self._remove_from_player(p, card)
            c.rage[p] = used + 1
            self.log(B(f"{p.name} öfkeyle {card.name} kartını attı: +1 güç!", f"{p.name} furiously discards {card.name_en}: +1 strength!"))
            return None
        if p.char_class == CharClass.SIHIRBAZ:
            used = c.flee_magic.get(p, 0)
            if used >= 3:
                return B("Kaçış büyüsü için en fazla 3 kart atabilirsin.", "You can discard at most 3 cards for the Escape Spell.")
            self._remove_from_player(p, card)
            c.flee_magic[p] = used + 1
            self.log(B(f"{p.name} {card.name} kartını yakarak kaçış büyüsü yaptı: kaçmaya +1!",
                       f"{p.name} burns {card.name_en} to cast an escape spell: +1 to escape!"))
            return None
        return B("Sınıfının kart atarak kullanılan bir yeteneği yok.", "Your class has no discard ability.")

    def interference_round(self):
        """Bilgisayar rakiplerinin savaşa müdahale turu (her savaşta bir kez)."""
        c = self.combat
        if c is None or c.interference_done:
            return 0
        c.interference_done = True
        n = 0
        for o in [o for o in self.players if o.is_ai and not o.dead and o not in c.fighters]:
            if ai.interfere(self, o):
                n += 1
        return n

    def resolve_combat(self):
        c = self.combat
        if c is None:
            return
        pp, mp = self.player_power(), self.monsters_power()

        if self.player_winning():
            levels = sum(m.card.levels_gained for m in c.monsters if not self.is_easy_prey(m, c.fighter))
            for m in c.monsters:
                if self.is_easy_prey(m, c.fighter):
                    self.log(B(f"{m.card.name}, {c.fighter.name} için fazla kolay av: hazine var, seviye yok.",
                               f"{m.card.name_en} is too easy for {c.fighter.name}: treasure, but no level."))
            tr = sum(m.treasure_count for m in c.monsters)
            if c.helper is None and c.fighter.char_class == CharClass.OZAN:
                tr += 1
            c.fighter.level += levels
            self.log(B(f"★ ZAFER! {c.fighter.name} tarafı ({pp}) canavarı ({mp}) yendi. +{levels} seviye → Seviye {c.fighter.level}",
                       f"★ VICTORY! {c.fighter.name}'s side ({pp}) beats the monster ({mp}). +{levels} level → Level {c.fighter.level}"))
            if c.helper and c.helper.race == Race.ELF and c.helper.level < self.max_bought_level:
                c.helper.level += 1
                self.log(B(f"{c.helper.name} bir Elf olduğu için yardım ederek seviye atladı.",
                           f"{c.helper.name} is an Elf and goes up a level for helping."))
            loot = [t for t in (self.draw(DeckType.TREASURE) for _ in range(tr)) if t]
            share = min(c.helper_share, len(loot)) if c.helper else 0
            if share > 0:
                c.helper.hand.extend(loot[len(loot) - share:])
            c.fighter.hand.extend(loot[:len(loot) - share])
            got = len(loot) - share
            self.log(B(f"{c.fighter.name} {got} hazine aldı" + (f", {c.helper.name} {share} hazine aldı." if share else "."),
                       f"{c.fighter.name} takes {got} treasure" + (f", {c.helper.name} takes {share}." if share else ".")))
            if c.fighter.level >= self.win_level:
                self.winner = c.fighter
        else:
            self.log(B(f"✖ {c.fighter.name} tarafı ({pp}) canavarı ({mp}) yenemedi. Kaçma zamanı!",
                       f"✖ {c.fighter.name}'s side ({pp}) can't beat the monster ({mp}). Time to run!"))
            for f in list(c.fighters):
                for m in c.monsters:
                    if f.dead:
                        break
                    card = m.card
                    if c.auto_escape:
                        self.log(B(f"{f.name} görünmez olup {card.name} canavarından sıvıştı.",
                                   f"{f.name} turns invisible and slips away from {card.name_en}."))
                        continue
                    if card.no_pursue_level >= f.level:
                        self.log(B(f"{card.name}, {f.name} ile uğraşmaya tenezzül etmedi.",
                                   f"{card.name_en} can't be bothered with {f.name}."))
                        continue
                    roll = self.rng.randint(1, 6)
                    bonus = f.flee_bonus_total + card.flee_modifier + c.flee_magic.get(f, 0)
                    escaped = roll + bonus >= self.settings.escape_target
                    for cb in self.on_dice:
                        cb(f, roll, roll + bonus, escaped)
                    calc = f" {signed(bonus)} = {roll + bonus}" if bonus else ""
                    self.log(B(f"🎲 {f.name} zar attı: {roll}{calc} → {'KAÇTI!' if escaped else 'YAKALANDI!'} ({card.name})",
                               f"🎲 {f.name} rolls: {roll}{calc} → {'ESCAPED!' if escaped else 'CAUGHT!'} ({card.name_en})"))
                    if not escaped:
                        self.log(B(f"Kötü Şey: {bad_text(card.bad, card.bad_amount, False)}",
                                   f"Bad Stuff: {bad_text(card.bad, card.bad_amount, True)}"))
                        self.apply_bad(card.bad, card.bad_amount, f, card.name)

        for m in c.monsters:
            self.discard(m.card)
            for e in m.enhancers:
                self.discard(e)
        for u in c.used_cards:
            self.discard(u)
        self.combat = None
        self.pending_help = None

        if self.winner is not None:
            self.phase = Phase.GAME_OVER
            self.log(B(f"🏆 {self.winner.name} {self.win_level}. seviyeye ulaştı ve OYUNU KAZANDI!",
                       f"🏆 {self.winner.name} reached level {self.win_level} and WON THE GAME!"))
        else:
            self.phase = Phase.TURN_END

    # ------------------------------------------------------------ kart oynama

    def play(self, p, c, target=None, extra=None, on_monster=None):
        in_combat = self.combat is not None
        err = self._play(p, c, target, extra, on_monster)
        if err is None and in_combat:
            self._combat_changed(p)
        return err

    def _play(self, p, c, target=None, extra=None, on_monster=None):
        """p oyuncusu elindeki c kartını oynar.
        target: lanet/seviye kartının hedefi, extra: Kalabalık Zindan ile eklenen canavar,
        on_monster: geliştiricinin oynanacağı canavar."""
        if self.phase == Phase.GAME_OVER:
            return B("Oyun bitti.", "The game is over.")
        if c not in p.hand:
            return B("Bu kart elinde değil.", "That card isn't in your hand.")
        if p.dead:
            return B("Ölüler kart oynayamaz.", "The dead can't play cards.")
        my_turn = p is self.current
        in_combat = self.phase == Phase.COMBAT
        k = c.kind

        if k == CardKind.RACE:
            if not my_turn:
                return B("Irk kartını sadece kendi sıranda oynayabilirsin.", "You can only play a race card on your turn.")
            p.hand.remove(c)
            if p.race_card:
                self.discard(p.race_card)
            p.race_card = c
            self.log(B(f"{p.name} artık bir {c.name}!", f"{p.name} is now {_a(c.name_en)}!"))
            self._fix_big_items(p)
            return None

        if k == CardKind.CLASS:
            if not my_turn:
                return B("Sınıf kartını sadece kendi sıranda oynayabilirsin.", "You can only play a class card on your turn.")
            p.hand.remove(c)
            if p.class_card:
                self.discard(p.class_card)
            p.class_card = c
            self.log(B(f"{p.name} artık bir {c.name}!", f"{p.name} is now {_a(c.name_en)}!"))
            return None

        if k == CardKind.ITEM:
            if not my_turn:
                return B("Eşya kartlarını sadece kendi sıranda oynayabilirsin.", "You can only play items on your turn.")
            if in_combat:
                return B("Savaş sırasında eşya oynayamazsın.", "You can't play items during combat.")
            if c.big and p.big_count >= p.max_big:
                return B("Zaten bir Büyük eşya taşıyorsun (sadece Cüceler fazlasını taşıyabilir).",
                         "You're already carrying a Big item (only Dwarves can carry more).")
            p.hand.remove(c)
            p.carried.append(c)
            if p.can_use(c) and p.slot_free(c):
                p.equipped.append(c)
                self.log(B(f"{p.name} {c.name} kuşandı.", f"{p.name} equips {c.name_en}."))
            else:
                self.log(B(f"{p.name} {c.name} eşyasını taşıyor (kuşanamadı).", f"{p.name} carries {c.name_en} (can't equip it)."))
            return None

        if k == CardKind.ONE_SHOT:
            if not in_combat:
                return B("Tek seferlik kartlar savaşta kullanılır (istersen satabilirsin).",
                         "One-shot cards are used in combat (you can sell them instead).")
            p.hand.remove(c)
            self.combat.used_cards.append(c)
            if c.auto_escape:
                self.combat.auto_escape = True
                self.log(B(f"{p.name} {c.name} kullandı: savaş kaybedilirse otomatik kaçış!",
                           f"{p.name} uses {c.name_en}: automatic escape if the fight is lost!"))
            else:
                self.combat.player_bonus += c.bonus
                self.log(B(f"{p.name} {c.name} kullandı: oyuncu tarafına +{c.bonus}.",
                           f"{p.name} uses {c.name_en}: +{c.bonus} to the players' side."))
            return None

        if k == CardKind.ENHANCER:
            if not in_combat:
                return B("Canavar geliştiriciler sadece savaşta oynanır.", "Monster enhancers can only be played in combat.")
            m = on_monster or self.combat.monsters[-1]
            p.hand.remove(c)
            m.enhancers.append(c)
            self.log(B(f"{p.name}, {m.card.name} üzerine {c.name} oynadı ({signed(c.bonus)} güç, {signed(c.treasure_mod)} hazine).",
                       f"{p.name} plays {c.name_en} on {m.card.name_en} ({signed(c.bonus)} strength, {signed(c.treasure_mod)} treasure)."))
            return None

        if k == CardKind.WANDERING_MONSTER:
            if not in_combat:
                return B("Bu kart sadece bir savaş sırasında oynanır.", "This card can only be played during combat.")
            if extra is None or extra.kind != CardKind.MONSTER or extra not in p.hand:
                return B("Savaşa eklemek için elinde bir canavar olmalı.", "You need a monster in your hand to add to the fight.")
            p.hand.remove(c)
            p.hand.remove(extra)
            self.discard(c)
            self.combat.monsters.append(MonsterInPlay(extra))
            self.log(B(f"{p.name} savaşa bir canavar daha gönderdi: {extra.name} (seviye {extra.level})!",
                       f"{p.name} sends another monster into the fight: {extra.name_en} (level {extra.level})!"))
            return None

        if k == CardKind.MONSTER:
            if self.phase == Phase.AFTER_DOOR and my_turn:
                return self.look_for_trouble(c)
            if in_combat and c.undead and any(x.card.undead for x in self.combat.monsters):
                p.hand.remove(c)
                self.combat.monsters.append(MonsterInPlay(c))
                self.log(B(f"Yaşayan ölüler birbirine yardım eder! {p.name} savaşa {c.name} ekledi.",
                           f"The undead stick together! {p.name} adds {c.name_en} to the fight."))
                return None
            return B("Bu canavarı şimdi oynayamazsın (Bela Ara aşamasında veya 'Kalabalık Zindan' ile oynanır).",
                     "You can't play this monster now (play it when Looking for Trouble or with 'Crowded Dungeon').")

        if k == CardKind.CURSE:
            target = target or p
            p.hand.remove(c)
            self.log(B(f"{p.name}, {target.name} üzerine '{c.name}' lanetini oynadı!", f"{p.name} casts the '{c.name_en}' curse on {target.name}!"))
            self._apply_curse(c, target)
            return None

        if k == CardKind.LEVEL_UP:
            target = target or p
            if target.dead:
                return B("Ölü oyuncular seviye atlayamaz.", "Dead players can't go up a level.")
            if target.level >= self.max_bought_level:
                return B(f"Kartla {self.win_level}. seviyeye çıkılamaz; son seviye canavar öldürerek alınır.",
                         f"You can't reach level {self.win_level} with a card; the winning level must come from killing a monster.")
            p.hand.remove(c)
            self.discard(c)
            target.level += 1
            self.log(B(f"{p.name} '{c.name}' oynadı: {target.name} seviye {target.level} oldu.",
                       f"{p.name} plays '{c.name_en}': {target.name} is now level {target.level}."))
            return None

        return B("Bilinmeyen kart.", "Unknown card.")

    def sell(self, p, cards):
        if p is not self.current:
            return B("Sadece kendi sıranda eşya satabilirsin.", "You can only sell items on your turn.")
        if self.phase == Phase.COMBAT:
            return B("Savaş sırasında eşya satamazsın.", "You can't sell items during combat.")
        if self.phase == Phase.GAME_OVER:
            return B("Oyun bitti.", "The game is over.")
        if not cards:
            return B("Satmak için kart seç.", "Select cards to sell.")
        if any(x not in p.hand and x not in p.carried for x in cards):
            return B("Sadece kendi kartlarını satabilirsin.", "You can only sell your own cards.")
        if any(x.gold <= 0 for x in cards):
            return B("Sadece altın değeri olan hazineleri satabilirsin.", "You can only sell treasures that have a gold value.")
        total = sum(x.gold for x in cards)
        if p.race == Race.GOBLIN:
            total = total * 3 // 2
        for x in cards:
            self._remove_from_player(p, x)
        p.gold += total
        old = p.level
        # Kesedeki her 1000 altın 1 seviye; son seviye satışla alınamaz, artan altın kesede kalır
        while p.gold >= 1000 and p.level < self.max_bought_level:
            p.gold -= 1000
            p.level += 1
        up = p.level - old
        self.log(B(f"{p.name} {len(cards)} eşyayı {total} altına sattı" +
                   (f" ve {up} seviye atladı → Seviye {p.level}." if up else ".") +
                   f" Kesede {p.gold} altın var.",
                   f"{p.name} sells {len(cards)} item(s) for {total} gold" +
                   (f" and goes up {up} level(s) → Level {p.level}." if up else ".") +
                   f" Purse: {p.gold} gold."))
        return None

    def toggle_equip(self, p, c):
        if self.phase == Phase.COMBAT:
            return B("Savaş sırasında eşya değiştiremezsin.", "You can't change equipment during combat.")
        if c not in p.carried:
            return B("Bu eşya önünde değil.", "That item isn't on your table.")
        if c in p.equipped:
            p.equipped.remove(c)
            self.log(B(f"{p.name} {c.name} eşyasını çıkardı.", f"{p.name} unequips {c.name_en}."))
            return None
        if not p.can_use(c):
            return B("Bu eşyayı ırkın/sınıfın yüzünden kullanamazsın.", "Your race or class can't use this item.")
        if not p.slot_free(c):
            return B(f"{slot_name(c.slot, False)} yuvan dolu. Önce diğer eşyayı çıkar.",
                     f"Your {slot_name(c.slot, True)} slot is full. Unequip the other item first.")
        p.equipped.append(c)
        self.log(B(f"{p.name} {c.name} kuşandı.", f"{p.name} equips {c.name_en}."))
        return None

    def donate(self, p, cards):
        if p is not self.current:
            return B("Sadece kendi sıranda bağış yapabilirsin.", "You can only donate on your turn.")
        if self.phase == Phase.COMBAT:
            return B("Savaş sırasında bağış yapılmaz.", "You can't donate during combat.")
        if not cards or any(x not in p.hand for x in cards):
            return B("Elinden bağışlanacak kartları seç.", "Select cards from your hand to donate.")
        others = [o for o in self.players if o is not p and not o.dead]
        low = min((o.level for o in others), default=10 ** 9)
        for x in cards:
            p.hand.remove(x)
        if p.level <= low:
            for x in cards:
                self.discard(x)
            self.log(B(f"{p.name} en düşük seviyeli oyuncu olduğu için {len(cards)} kartı ıskartaya çıkardı.",
                       f"{p.name} is the lowest-level player, so {len(cards)} card(s) go to the discard pile."))
        else:
            lows = [o for o in others if o.level == low]
            for i, x in enumerate(cards):
                lows[i % len(lows)].hand.append(x)
            names = ", ".join(o.name for o in lows)
            self.log(B(f"{p.name} {len(cards)} kartı bağışladı → {names}", f"{p.name} donates {len(cards)} card(s) → {names}"))
        return None

    # ------------------------------------------------------------ lanetler / kötü şeyler

    def _apply_curse(self, c, t):
        self.log(B(f"Lanet '{c.name}' → {t.name}: {bad_text(c.bad, c.bad_amount, False)}",
                   f"Curse '{c.name_en}' → {t.name}: {bad_text(c.bad, c.bad_amount, True)}"))
        self.apply_bad(c.bad, c.bad_amount, t, c.name)
        self.discard(c)

    def apply_bad(self, b, n, t, source):
        hit = True
        if b == Bad.LOSE_LEVELS:
            old = t.level
            t.level = max(1, t.level - n)
            hit = old != t.level
            if hit:
                self.log(B(f"{t.name} {old - t.level} seviye kaybetti → Seviye {t.level}",
                           f"{t.name} loses {old - t.level} level(s) → Level {t.level}"))
        elif b == Bad.LOSE_HEAD:
            hit = self._lose_slot(t, Slot.HEAD)
        elif b == Bad.LOSE_ARMOR:
            hit = self._lose_slot(t, Slot.ARMOR)
        elif b == Bad.LOSE_FEET:
            hit = self._lose_slot(t, Slot.FEET)
        elif b == Bad.LOSE_SMALL_ITEM:
            small = sorted((x for x in t.carried if not x.big), key=lambda x: (x.bonus + x.flee_bonus, x.gold))
            hit = self._lose_item(t, small[0] if small else None)
        elif b == Bad.LOSE_BEST_ITEM:
            best = sorted(t.equipped, key=lambda x: (-x.bonus, -x.gold))
            hit = self._lose_item(t, best[0] if best else None)
        elif b == Bad.LOSE_ALL_ITEMS:
            items = list(t.equipped)
            hit = bool(items)
            for x in items:
                self._lose_item(t, x)
        elif b == Bad.LOSE_CLASS:
            hit = t.class_card is not None
            if hit:
                self.log(B(f"{t.name} artık {t.class_card.name} değil.", f"{t.name} is no longer {_a(t.class_card.name_en)}."))
                self.discard(t.class_card)
                t.class_card = None
        elif b == Bad.LOSE_RACE:
            hit = t.race_card is not None
            if hit:
                self.log(B(f"{t.name} artık {t.race_card.name} değil, sıradan bir İnsan.",
                           f"{t.name} is no longer {_a(t.race_card.name_en)}, just an ordinary Human."))
                self.discard(t.race_card)
                t.race_card = None
                self._fix_big_items(t)
        elif b == Bad.DISCARD_HAND:
            hit = bool(t.hand)
            for x in t.hand:
                self.discard(x)
            if hit:
                self.log(B(f"{t.name} elindeki {len(t.hand)} kartı kaybetti.", f"{t.name} loses all {len(t.hand)} cards in hand."))
            t.hand.clear()
        elif b == Bad.LOSE_HAND_CARDS:
            hit = bool(t.hand)
            for _ in range(n):
                if not t.hand:
                    break
                x = t.hand[self.rng.randrange(len(t.hand))]
                t.hand.remove(x)
                self.discard(x)
                self.log(B(f"{t.name} elinden {x.name} kartını kaybetti.", f"{t.name} loses {x.name_en} from their hand."))
        elif b == Bad.DEATH:
            self._kill_player(t)
        elif b == Bad.NEXT_COMBAT_PENALTY:
            if self.combat and t in self.combat.fighters:
                self.combat.player_bonus -= n
                self.log(B(f"{t.name} bu savaşta -{n} güç cezası aldı.", f"{t.name} gets a -{n} strength penalty in this fight."))
            else:
                t.next_combat_penalty += n
                self.log(B(f"{t.name} bir sonraki savaşında -{n} güç cezası alacak.",
                           f"{t.name} will get a -{n} strength penalty in their next fight."))
        else:
            hit = False
        if not hit:
            self.log(B(f"'{source}' {t.name} üzerinde etkisiz kaldı.", f"'{card_name(source, True)}' has no effect on {t.name}."))

    def _lose_slot(self, t, slot):
        items = sorted((x for x in t.equipped if x.slot == slot), key=lambda x: x.bonus)
        return self._lose_item(t, items[0] if items else None)

    def _lose_item(self, t, item):
        if item is None:
            return False
        if item in t.carried:
            t.carried.remove(item)
        if item in t.equipped:
            t.equipped.remove(item)
        self.discard(item)
        self.log(B(f"{t.name} {item.name} eşyasını kaybetti.", f"{t.name} loses {item.name_en}."))
        return True

    def _remove_from_player(self, p, c):
        if c in p.hand:
            p.hand.remove(c)
        else:
            if c in p.carried:
                p.carried.remove(c)
            if c in p.equipped:
                p.equipped.remove(c)
        self.discard(c)

    def _fix_big_items(self, t):
        """Cüce ırkını kaybeden oyuncunun fazla Büyük eşyaları başkasına geçer."""
        while t.big_count > t.max_big:
            b = sorted((x for x in t.carried if x.big), key=lambda x: x.gold)[0]
            t.carried.remove(b)
            if b in t.equipped:
                t.equipped.remove(b)
            others = sorted((o for o in self.players if o is not t and not o.dead and o.big_count < o.max_big),
                            key=lambda o: o.level)
            if others:
                other = others[0]
                other.carried.append(b)
                if other.can_use(b) and other.slot_free(b):
                    other.equipped.append(b)
                self.log(B(f"{t.name} fazla Büyük eşyası {b.name} kartını {other.name} oyuncusuna vermek zorunda kaldı.",
                           f"{t.name} has to hand the extra Big item {b.name_en} over to {other.name}."))
            else:
                self.discard(b)
                self.log(B(f"{t.name} fazla Büyük eşyası {b.name} kartını ıskartaya çıkardı.",
                           f"{t.name} discards the extra Big item {b.name_en}."))

    def _kill_player(self, t):
        self.log(B(f"☠ {t.name} ÖLDÜ! Irkı, sınıfı ve seviyesi dışında her şeyini kaybediyor.",
                   f"☠ {t.name} DIED! They lose everything except race, class and level."))
        pool = t.hand + t.carried
        t.hand.clear()
        t.carried.clear()
        t.equipped.clear()
        t.dead = True
        t.needs_revive = True
        t.gold = 0
        others = [o for o in self.players if o is not t and not o.dead]
        self.rng.shuffle(others)
        others.sort(key=lambda o: o.level, reverse=True)   # yüksek seviyeli önce, eşitler rastgele
        for o in others:
            if not pool:
                break
            card = pool.pop(self.rng.randrange(len(pool)))
            o.hand.append(card)
            self.log(B(f"{o.name} cesetten bir kart yağmaladı.", f"{o.name} loots a card from the corpse."))
        for r in pool:
            self.discard(r)
