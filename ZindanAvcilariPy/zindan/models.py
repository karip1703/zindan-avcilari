"""Oyunun temel veri yapıları: kart türleri, kart, oyuncu ve oyun ayarları."""

import itertools
from enum import Enum, IntEnum

from . import lang
from .lang import T


class CardKind(Enum):
    MONSTER = "monster"
    CURSE = "curse"
    RACE = "race"
    CLASS = "class"
    ENHANCER = "enhancer"
    WANDERING_MONSTER = "wandering"
    ITEM = "item"
    ONE_SHOT = "oneshot"
    LEVEL_UP = "levelup"


class DeckType(Enum):
    DOOR = "door"
    TREASURE = "treasure"


class Race(Enum):
    NONE = 0
    ELF = 1
    CUCE = 2      # Cüce (Dwarf)
    ORK = 3
    GOBLIN = 4


class CharClass(Enum):
    NONE = 0
    BARBAR = 1
    SIHIRBAZ = 2
    RAHIP = 3
    OZAN = 4


class Slot(Enum):
    NONE = 0          # aksesuar
    HEAD = 1
    ARMOR = 2
    FEET = 3
    ONE_HAND = 4
    TWO_HANDS = 5


class Phase(Enum):
    """Bir turun aşamaları."""
    TURN_START = 1    # kapı tekmelenecek
    AFTER_DOOR = 2    # canavar çıkmadı: bela ara ya da odayı yağmala
    COMBAT = 3
    TURN_END = 4      # bağış ve tur sonu
    GAME_OVER = 5


class Bad(Enum):
    """Canavarın 'Kötü Şey'i ya da lanetin etkisi."""
    NONE = 0
    LOSE_LEVELS = 1
    LOSE_HEAD = 2
    LOSE_ARMOR = 3
    LOSE_FEET = 4
    LOSE_SMALL_ITEM = 5
    LOSE_BEST_ITEM = 6
    LOSE_ALL_ITEMS = 7
    LOSE_CLASS = 8
    LOSE_RACE = 9
    DISCARD_HAND = 10
    LOSE_HAND_CARDS = 11
    DEATH = 12
    NEXT_COMBAT_PENALTY = 13


def signed(n):
    """5 → '+5', -3 → '-3', 0 → '+0'"""
    return f"{n:+d}"


def _en(en):
    return lang.is_en() if en is None else en


# --------------------------------------------------------------- adlar

def race_name(r, en=None):
    en = _en(en)
    return {
        Race.ELF: "Elf",
        Race.CUCE: "Dwarf" if en else "Cüce",
        Race.ORK: "Orc" if en else "Ork",
        Race.GOBLIN: "Goblin",
    }.get(r, "Human" if en else "İnsan")


def class_name(c, en=None):
    en = _en(en)
    return {
        CharClass.BARBAR: "Barbarian" if en else "Barbar",
        CharClass.SIHIRBAZ: "Wizard" if en else "Sihirbaz",
        CharClass.RAHIP: "Cleric" if en else "Rahip",
        CharClass.OZAN: "Bard" if en else "Ozan",
    }.get(c, "No Class" if en else "Sınıfsız")


def slot_name(s, en=None):
    en = _en(en)
    return {
        Slot.HEAD: "Headgear" if en else "Başlık",
        Slot.ARMOR: "Armor" if en else "Zırh",
        Slot.FEET: "Footgear" if en else "Ayakkabı",
        Slot.ONE_HAND: "1 Hand" if en else "Tek El",
        Slot.TWO_HANDS: "2 Hands" if en else "Çift El",
    }.get(s, "Accessory" if en else "Aksesuar")


def kind_name(k, en=None):
    en = _en(en)
    names = {
        CardKind.MONSTER: ("Canavar", "Monster"),
        CardKind.CURSE: ("Lanet", "Curse"),
        CardKind.RACE: ("Irk", "Race"),
        CardKind.CLASS: ("Sınıf", "Class"),
        CardKind.ENHANCER: ("Canavar Geliştirici", "Monster Enhancer"),
        CardKind.WANDERING_MONSTER: ("Ek Canavar", "Extra Monster"),
        CardKind.ITEM: ("Eşya", "Item"),
        CardKind.ONE_SHOT: ("Tek Seferlik", "One-Shot"),
        CardKind.LEVEL_UP: ("Seviye Atla", "Go Up a Level"),
    }
    tr_name, en_name = names.get(k, ("?", "?"))
    return en_name if en else tr_name


def bad_text(b, n, en=None):
    if _en(en):
        return {
            Bad.LOSE_LEVELS: "Lose 1 level." if n == 1 else f"Lose {n} levels.",
            Bad.LOSE_HEAD: "Lose your headgear.",
            Bad.LOSE_ARMOR: "Lose your armor.",
            Bad.LOSE_FEET: "Lose your footgear.",
            Bad.LOSE_SMALL_ITEM: "Lose a small item.",
            Bad.LOSE_BEST_ITEM: "Lose your best item.",
            Bad.LOSE_ALL_ITEMS: "Lose all equipped items.",
            Bad.LOSE_CLASS: "Lose your class.",
            Bad.LOSE_RACE: "Lose your race.",
            Bad.DISCARD_HAND: "Discard your whole hand.",
            Bad.LOSE_HAND_CARDS: f"Discard {n} random cards from your hand.",
            Bad.DEATH: "YOU DIE!",
            Bad.NEXT_COMBAT_PENALTY: f"-{n} strength in your next fight.",
        }.get(b, "Nothing.")
    return {
        Bad.LOSE_LEVELS: f"{n} seviye kaybet.",
        Bad.LOSE_HEAD: "Başlığını kaybet.",
        Bad.LOSE_ARMOR: "Zırhını kaybet.",
        Bad.LOSE_FEET: "Ayakkabını kaybet.",
        Bad.LOSE_SMALL_ITEM: "Küçük bir eşyanı kaybet.",
        Bad.LOSE_BEST_ITEM: "En güçlü eşyanı kaybet.",
        Bad.LOSE_ALL_ITEMS: "Kuşandığın tüm eşyaları kaybet.",
        Bad.LOSE_CLASS: "Sınıfını kaybet.",
        Bad.LOSE_RACE: "Irkını kaybet.",
        Bad.DISCARD_HAND: "Elindeki tüm kartları at.",
        Bad.LOSE_HAND_CARDS: f"Elinden rastgele {n} kart at.",
        Bad.DEATH: "ÖLÜRSÜN!",
        Bad.NEXT_COMBAT_PENALTY: f"Bir sonraki savaşında -{n} güç.",
    }.get(b, "Hiçbir şey.")


# --------------------------------------------------------------- kart

_ids = itertools.count(1)


class Card:
    """Bir oyun kartı. Hangi alanların kullanıldığı kartın türüne (kind) bağlıdır."""

    def __init__(self, kind, name, text="", **fields):
        self.id = next(_ids)          # kartları birbirinden ayırmak için
        self.kind = kind
        self.name = name              # Türkçe ad: resim dosyasının anahtarı
        self.text = text
        # Canavar
        self.level = 0
        self.treasures = 0
        self.levels_gained = 1
        self.undead = False
        self.bad = Bad.NONE           # canavarın Kötü Şey'i veya lanetin etkisi
        self.bad_amount = 0
        self.vs_race = Race.NONE      # bu ırka karşı ek güç
        self.vs_class = CharClass.NONE
        self.vs_bonus = 0
        self.flee_modifier = 0        # kaçma zarına etkisi
        self.no_pursue_level = 0      # bu seviye ve altındakileri kovalamaz
        self.helper_bonus = 0         # oyuncunun yardımcısı varsa ek güç
        self.leader_bonus = 0         # savaşan, masadaki en yüksek seviyeliyse ek güç
        self.one_shot_bonus = 0       # savaşta kullanılan her güç iksiri/parşömeni için ek güç
        self.mirror_gear = False      # savaşanın eşya bonusunun yarısını kendi gücüne ekler
        # Irk / sınıf
        self.race_value = Race.NONE
        self.class_value = CharClass.NONE
        # Geliştirici / eşya / tek seferlik
        self.bonus = 0
        self.treasure_mod = 0
        self.slot = Slot.NONE
        self.gold = 0
        self.big = False
        self.only_race = Race.NONE
        self.only_class = CharClass.NONE
        self.flee_bonus = 0
        self.auto_escape = False
        for key, value in fields.items():
            if not hasattr(self, key):
                raise AttributeError(f"Kartta '{key}' diye bir alan yok")
            setattr(self, key, value)

    @property
    def name_en(self):
        return lang.card_name(self.name, True)

    @property
    def title(self):
        """Kartın o anki arayüz dilindeki adı."""
        return self.name_en if lang.is_en() else self.name

    @property
    def deck(self):
        if self.kind in (CardKind.ITEM, CardKind.ONE_SHOT, CardKind.LEVEL_UP):
            return DeckType.TREASURE
        return DeckType.DOOR

    def describe(self, en=None):
        """Kartın kurallardaki etkisinin açıklaması."""
        en = _en(en)

        def t(tr, e):
            return e if en else tr

        lines = []
        text = lang.card_text(self.text, en)
        if text:
            lines.append(text)
        k = self.kind
        if k == CardKind.MONSTER:
            if self.undead:
                lines.append(t("Yaşayan Ölü.", "Undead."))
            if self.vs_bonus and self.vs_race != Race.NONE:
                r = race_name(self.vs_race, en)
                lines.append(t(f"{r} karşısında +{self.vs_bonus}.", f"+{self.vs_bonus} against {r}."))
            if self.vs_bonus and self.vs_class != CharClass.NONE:
                c = class_name(self.vs_class, en)
                lines.append(t(f"{c} karşısında +{self.vs_bonus}.", f"+{self.vs_bonus} against {c}."))
            if self.helper_bonus:
                lines.append(t(f"Yardımcın varsa +{self.helper_bonus}.", f"+{self.helper_bonus} if you have a helper."))
            if self.leader_bonus:
                lines.append(t(f"En yüksek seviyeli oyuncuya karşı +{self.leader_bonus}.", f"+{self.leader_bonus} against the highest-level player."))
            if self.one_shot_bonus:
                lines.append(t(f"Oyuncuların her tek seferlik güç kartında +{self.one_shot_bonus}.",
                               f"+{self.one_shot_bonus} for each one-shot strength card the players use."))
            if self.mirror_gear:
                lines.append(t("Eşya bonusunun yarısını kendi gücüne ekler.", "Adds half of your gear bonus to its own strength."))
            if self.flee_modifier:
                lines.append(t(f"Kaçma zarına {signed(self.flee_modifier)}.", f"{signed(self.flee_modifier)} to escape rolls."))
            if self.no_pursue_level > 0:
                lines.append(t(f"Seviye {self.no_pursue_level} ve altını kovalamaz.", f"Won't pursue level {self.no_pursue_level} or below."))
            if self.levels_gained > 1:
                lines.append(t(f"Yenene {self.levels_gained} seviye.", f"Defeat it for {self.levels_gained} levels."))
            lines.append(t("Kötü Şey: ", "Bad Stuff: ") + bad_text(self.bad, self.bad_amount, en))
        elif k == CardKind.CURSE:
            lines.append(bad_text(self.bad, self.bad_amount, en))
        elif k == CardKind.ENHANCER:
            lines.append(t(f"Canavara {signed(self.bonus)} güç, {signed(self.treasure_mod)} hazine. Savaşta herkes oynayabilir.",
                           f"{signed(self.bonus)} to a monster, {signed(self.treasure_mod)} treasure. Anyone can play it in combat."))
        elif k == CardKind.WANDERING_MONSTER:
            lines.append(t("Bu kartla birlikte elinden bir canavarı herhangi bir savaşa ekle.",
                           "Play with a monster from your hand to add it to any fight."))
        elif k == CardKind.ITEM:
            if self.only_race != Race.NONE:
                r = race_name(self.only_race, en)
                lines.append(t(f"Sadece {r}.", f"{r} only."))
            if self.only_class != CharClass.NONE:
                c = class_name(self.only_class, en)
                lines.append(t(f"Sadece {c}.", f"{c} only."))
            if self.bonus:
                lines.append(t(f"Savaş gücü +{self.bonus}.", f"+{self.bonus} combat strength."))
            if self.flee_bonus:
                lines.append(t(f"Kaçma zarına +{self.flee_bonus}.", f"+{self.flee_bonus} to escape rolls."))
        elif k == CardKind.ONE_SHOT:
            if self.auto_escape:
                lines.append(t("Savaşı kaybedersen zar atmadan kaçarsın.", "If you lose the fight, you escape without rolling."))
            else:
                lines.append(t(f"Savaşta oyuncu tarafına +{self.bonus}. Tek kullanımlık.",
                               f"+{self.bonus} to the players' side in combat. Single use."))
        elif k == CardKind.LEVEL_UP:
            lines.append(t("İstediğin oyuncuya 1 seviye kazandır (son seviye bununla alınamaz).",
                           "Give any player 1 level (cannot be used for the winning level)."))
        return "\n".join(lines).strip()

    # Kartlar kimlikleriyle karşılaştırılır: online oyunda her durum güncellemesinde
    # kartlar yeniden oluşturulsa da aynı kimlikli kart "aynı kart" sayılır.
    def __eq__(self, other):
        return isinstance(other, Card) and other.id == self.id

    def __hash__(self):
        return self.id

    def __repr__(self):
        return f"<Card {self.id} {self.name}>"


# --------------------------------------------------------------- oyuncu

class Player:
    def __init__(self, name, is_ai=False):
        self.name = name
        self.is_ai = is_ai
        self.client_id = None    # online oyunda bu koltuğun sahibi
        self.level = 1
        self.race_card = None
        self.class_card = None
        self.hand = []           # eldeki kartlar
        self.carried = []        # önündeki (taşıdığı) eşyalar
        self.equipped = []       # taşıdıklarından kuşandıkları
        self.dead = False
        self.needs_revive = False
        self.next_combat_penalty = 0
        self.gold = 0            # kesedeki altın: her 1000 altın 1 seviye

    @property
    def race(self):
        return self.race_card.race_value if self.race_card else Race.NONE

    @property
    def char_class(self):
        return self.class_card.class_value if self.class_card else CharClass.NONE

    @property
    def hand_limit(self):
        return 6 if self.race == Race.CUCE else 5

    @property
    def max_big(self):
        return 99 if self.race == Race.CUCE else 1

    @property
    def big_count(self):
        return sum(1 for c in self.carried if c.big)

    def can_use(self, item):
        return ((item.only_race == Race.NONE or item.only_race == self.race) and
                (item.only_class == CharClass.NONE or item.only_class == self.char_class))

    @property
    def gear_bonus(self):
        return sum(c.bonus for c in self.equipped if self.can_use(c))

    @property
    def flee_bonus_total(self):
        return sum(c.flee_bonus for c in self.equipped if self.can_use(c)) + (1 if self.race == Race.ELF else 0)

    @property
    def base_strength(self):
        return self.level + self.gear_bonus + (1 if self.race == Race.ORK else 0)

    def _hands_used(self):
        return sum(1 if c.slot == Slot.ONE_HAND else 2 if c.slot == Slot.TWO_HANDS else 0 for c in self.equipped)

    def slot_free(self, item):
        if item.slot in (Slot.HEAD, Slot.ARMOR, Slot.FEET):
            return not any(c.slot == item.slot for c in self.equipped)
        if item.slot == Slot.ONE_HAND:
            return self._hands_used() + 1 <= 2
        if item.slot == Slot.TWO_HANDS:
            return self._hands_used() == 0
        return True

    def auto_equip(self):
        """Taşınan eşyaları en iyi şekilde yeniden kuşanır (bilgisayar oyuncuları için)."""
        self.equipped.clear()
        for c in sorted(self.carried, key=lambda c: c.bonus * 2 + c.flee_bonus, reverse=True):
            if self.can_use(c) and self.slot_free(c):
                self.equipped.append(c)

    def __repr__(self):
        return self.name


# --------------------------------------------------------------- ayarlar

class Difficulty(IntEnum):
    KOLAY = 1
    ORTA = 2
    ZOR = 3


class GameSettings:
    """Oyun başlamadan önce seçilen ayarlar: zindan zorluğu ve bitiş seviyesi."""

    MIN_WIN_LEVEL = 4
    MAX_WIN_LEVEL = 20

    def __init__(self, difficulty=Difficulty.ORTA, win_level=None):
        self.difficulty = Difficulty(difficulty) if difficulty in (1, 2, 3) else Difficulty.ORTA
        if win_level is None:
            win_level = self.default_win_level(self.difficulty)
        self.win_level = max(self.MIN_WIN_LEVEL, min(self.MAX_WIN_LEVEL, int(win_level)))

    @staticmethod
    def default_win_level(d):
        return {Difficulty.KOLAY: 8, Difficulty.ZOR: 12}.get(d, 10)

    @property
    def monster_bonus(self):
        """Canavar gücüne eklenen değer."""
        return {Difficulty.KOLAY: -2, Difficulty.ZOR: 2}.get(self.difficulty, 0)

    @property
    def escape_target(self):
        """Kaçmak için zar + bonusların ulaşması gereken değer."""
        return {Difficulty.KOLAY: 4, Difficulty.ZOR: 6}.get(self.difficulty, 5)

    @property
    def start_cards(self):
        """Başlangıçta (ve ölünce) çekilen kapı ve hazine kartı sayısı."""
        return {Difficulty.KOLAY: 5, Difficulty.ZOR: 3}.get(self.difficulty, 4)

    @staticmethod
    def icon(d):
        return {Difficulty.KOLAY: "🕯", Difficulty.ZOR: "💀"}.get(d, "⚔")

    @staticmethod
    def short_name(d):
        return {Difficulty.KOLAY: T("Kolay", "Easy"), Difficulty.ZOR: T("Zor", "Hard")}.get(d, T("Orta", "Normal"))

    @staticmethod
    def dungeon_name(d, en=None):
        en = _en(en)
        if d == Difficulty.KOLAY:
            return "Easy Dungeon" if en else "Kolay Zindan"
        if d == Difficulty.ZOR:
            return "Hard Dungeon" if en else "Zor Zindan"
        return "Normal Dungeon" if en else "Orta Zindan"

    def name(self, en=None):
        return self.dungeon_name(self.difficulty, en)

    def describe(self, en=None):
        mb = "normal" if self.monster_bonus == 0 else signed(self.monster_bonus)
        if _en(en):
            return (f"Monster strength {mb} · Escape {self.escape_target}+ · "
                    f"Start with {self.start_cards} door + {self.start_cards} treasure")
        return (f"Canavar gücü {mb} · Kaçış {self.escape_target}+ · "
                f"Başlangıç {self.start_cards} kapı + {self.start_cards} hazine")
