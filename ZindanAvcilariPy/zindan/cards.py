"""Oyundaki tüm (özgün) kartlar: 77 kapı + 46 hazine kartı."""

from .models import Bad, Card, CardKind, CharClass, Race, Slot, class_name, race_name


def create_door_deck(win_level=None):
    """Kapı destesi. win_level verilirse o hedef için fazla güçlü canavarlar desteye konmaz
    (hedef 10 → en çok 20. seviye, hedef 20 → 30. seviyeye kadar)."""
    deck = []

    def monster(name, lv, tr, bad, amount=0, text="", **extra):
        deck.append(Card(CardKind.MONSTER, name, text, level=lv, treasures=tr, bad=bad, bad_amount=amount, **extra))

    def curse(name, bad, amount, copies=1):
        for _ in range(copies):
            deck.append(Card(CardKind.CURSE, name, bad=bad, bad_amount=amount))

    def race(r, text, copies):
        for _ in range(copies):
            deck.append(Card(CardKind.RACE, race_name(r, False), text, race_value=r))

    def char_class(c, text, copies):
        for _ in range(copies):
            deck.append(Card(CardKind.CLASS, class_name(c, False), text, class_value=c))

    def enhancer(name, bonus, tr_mod, copies=1):
        for _ in range(copies):
            deck.append(Card(CardKind.ENHANCER, name, bonus=bonus, treasure_mod=tr_mod))

    # ---- CANAVARLAR (43) ----
    monster("Huysuz Tavuk", 1, 1, Bad.LOSE_LEVELS, 1, text="Gagalar. Çok gagalar.")
    monster("Bodrum Faresi", 1, 1, Bad.LOSE_FEET, text="Ayakkabı kemirmeye bayılır.")
    monster("Hırçın Mantar", 1, 1, Bad.LOSE_HAND_CARDS, 2, text="Sporlarını üstüne püskürtür.")
    monster("Sümüklü Salyangoz", 2, 1, Bad.LOSE_HEAD, flee_modifier=1, text="Çok yavaş.")
    monster("Kemik Torbası", 2, 1, Bad.LOSE_LEVELS, 1, undead=True)
    monster("Kör Yarasa Sürüsü", 2, 1, Bad.LOSE_SMALL_ITEM, vs_race=Race.ELF, vs_bonus=2)
    monster("Zombi Postacı", 3, 1, Bad.LOSE_FEET, undead=True, text="Faturalarını getirdi.")
    monster("Kızgın Kurabiye", 3, 1, Bad.LOSE_SMALL_ITEM)
    monster("Kuduz Kirpi", 4, 2, Bad.LOSE_LEVELS, 1, flee_modifier=-1)
    monster("Paslı Zırh Hayaleti", 4, 2, Bad.LOSE_ARMOR, undead=True)
    monster("Gece Baykuşu", 4, 2, Bad.LOSE_LEVELS, 1, vs_race=Race.ELF, vs_bonus=3)
    monster("Vergi Memuru Goblin", 5, 2, Bad.LOSE_BEST_ITEM, text="Eşyalarına vergi kesiyor.")
    monster("Çamur Golemi", 6, 2, Bad.LOSE_LEVELS, 2, flee_modifier=-1)
    monster("Mumya Teyze", 6, 2, Bad.LOSE_LEVELS, 2, undead=True)
    monster("Bataklık Cadısı", 7, 2, Bad.LOSE_RACE, vs_class=CharClass.SIHIRBAZ, vs_bonus=3)
    monster("Dev Örümcek", 8, 2, Bad.LOSE_LEVELS, 2)
    monster("Uyuyan Ejder Yavrusu", 8, 3, Bad.DISCARD_HAND, no_pursue_level=3)
    monster("Hortlak Korsan", 9, 2, Bad.LOSE_BEST_ITEM, undead=True)
    monster("Lanetli Şövalye", 10, 3, Bad.LOSE_CLASS, undead=True)
    monster("Taş Trol", 10, 3, Bad.LOSE_LEVELS, 3, vs_race=Race.CUCE, vs_bonus=3)
    monster("Ork Savaş Reisi", 11, 3, Bad.LOSE_LEVELS, 2, vs_race=Race.ELF, vs_bonus=4)
    monster("Vampir Kont", 12, 3, Bad.LOSE_LEVELS, 3, undead=True)
    monster("Kristal Örümcek Kraliçe", 12, 3, Bad.LOSE_ALL_ITEMS)
    monster("Kükreyen Minotor", 14, 4, Bad.LOSE_LEVELS, 3, vs_class=CharClass.BARBAR, vs_bonus=3)
    monster("Gölge Lich", 16, 4, Bad.DEATH, undead=True, levels_gained=2)
    monster("Kadim Kızıl Ejder", 18, 5, Bad.DEATH, no_pursue_level=5, levels_gained=2)
    monster("Kaos Lordu", 20, 5, Bad.DEATH, flee_modifier=-2, levels_gained=2)

    # özel yetenekli ve yüksek seviyeli canavarlar
    monster("Aç Sandık", 5, 2, Bad.LOSE_SMALL_ITEM, text="Hazine sandığı sandın, değil mi?")
    monster("Alev İblisi", 7, 2, Bad.LOSE_HAND_CARDS, 2, flee_modifier=-1)
    monster("Buz Kurdu", 9, 2, Bad.LOSE_LEVELS, 2, leader_bonus=3)
    monster("Mezar Bekçisi", 13, 3, Bad.LOSE_BEST_ITEM, undead=True)
    monster("Ayna Şeytanı", 14, 4, Bad.LOSE_CLASS, mirror_gear=True)
    monster("Bataklık Hidrası", 15, 4, Bad.LOSE_LEVELS, 3, one_shot_bonus=2)
    monster("Tepegöz", 17, 4, Bad.LOSE_LEVELS, 3, helper_bonus=4)
    monster("Kraken Yavrusu", 18, 4, Bad.LOSE_ALL_ITEMS, flee_modifier=-1, levels_gained=2)
    monster("Yılan Kraliçe", 19, 4, Bad.LOSE_RACE, vs_class=CharClass.SIHIRBAZ, vs_bonus=4, levels_gained=2)
    monster("Buzul Ejderi", 21, 5, Bad.DISCARD_HAND, no_pursue_level=6, levels_gained=2)
    monster("Lav Devi", 22, 5, Bad.LOSE_ALL_ITEMS, vs_race=Race.CUCE, vs_bonus=4, levels_gained=2)
    monster("Ruh Biçici", 23, 5, Bad.DEATH, undead=True, leader_bonus=3, levels_gained=2)
    monster("Kemik Ejderha", 25, 5, Bad.DEATH, undead=True, no_pursue_level=8, levels_gained=2)
    monster("Boşluk Gözü", 26, 5, Bad.DEATH, mirror_gear=True, levels_gained=2)
    monster("Titan Muhafız", 28, 6, Bad.DEATH, helper_bonus=5, levels_gained=2)
    monster("Zindanın Kalbi", 30, 6, Bad.DEATH, one_shot_bonus=2, levels_gained=2)

    # ---- LANETLER (11) ----
    curse("Kara Kedi", Bad.LOSE_LEVELS, 1, 2)
    curse("Kurbağa Öpücüğü", Bad.LOSE_LEVELS, 2)
    curse("Şapka Uçtu", Bad.LOSE_HEAD, 0)
    curse("Zırh Paslandı", Bad.LOSE_ARMOR, 0)
    curse("Ayakkabı Kurdu", Bad.LOSE_FEET, 0)
    curse("Eşya Hırsızı Cin", Bad.LOSE_SMALL_ITEM, 0)
    curse("Kimlik Bunalımı", Bad.LOSE_CLASS, 0)
    curse("Ayna Laneti", Bad.LOSE_RACE, 0)
    curse("Talihsizlik", Bad.NEXT_COMBAT_PENALTY, 3)
    curse("Cebi Delik", Bad.LOSE_HAND_CARDS, 2)

    # ---- IRKLAR (9) ----
    race(Race.ELF, "Kaçma zarına +1. Yardım ettiğin savaş kazanılırsa sen de 1 seviye atlarsın.", 3)
    race(Race.CUCE, "İstediğin kadar Büyük eşya taşıyabilirsin. Elinde 6 kart tutabilirsin.", 2)
    race(Race.ORK, "Savaş gücüne +1.", 2)
    race(Race.GOBLIN, "Eşya satarken altın değerleri %50 fazla sayılır.", 2)

    # ---- SINIFLAR (9) ----
    char_class(CharClass.BARBAR, "Eşitlikte kazanırsın. Öfke: Savaşta en fazla 3 kart atıp her biri için +1 güç.", 3)
    char_class(CharClass.SIHIRBAZ, "Kaçış Büyüsü: Savaşta en fazla 3 kart atıp her biri için kaçma zarına +1.", 2)
    char_class(CharClass.RAHIP, "Her Yaşayan Ölü canavara karşı +3 güç.", 2)
    char_class(CharClass.OZAN, "Tek başına kazandığın savaşlarda 1 fazla hazine çekersin.", 2)

    # ---- CANAVAR GELİŞTİRİCİLER (8) ----
    enhancer("Kudurmuş", 5, 1, 2)
    enhancer("Dev Boyutlu", 10, 2)
    enhancer("Zırhlı", 3, 1)
    enhancer("Yaşlı ve Yorgun", -5, -1, 2)
    enhancer("Bebek", -5, -1)
    enhancer("Uykulu", -3, 0)

    # ---- EK CANAVAR (2) ----
    for _ in range(2):
        deck.append(Card(CardKind.WANDERING_MONSTER, "Kalabalık Zindan"))

    if win_level is not None:
        deck = [c for c in deck if c.kind != CardKind.MONSTER or c.level <= win_level + 10]
    return deck


def create_treasure_deck():
    deck = []

    def item(name, slot, bonus, gold, **extra):
        deck.append(Card(CardKind.ITEM, name, slot=slot, bonus=bonus, gold=gold, **extra))

    def one_shot(name, bonus, gold, auto_escape=False, copies=1):
        for _ in range(copies):
            deck.append(Card(CardKind.ONE_SHOT, name, bonus=bonus, gold=gold, auto_escape=auto_escape))

    # ---- EŞYALAR (25) ----
    item("Tencere Miğfer", Slot.HEAD, 1, 200)
    item("Boynuzlu Kask", Slot.HEAD, 2, 400)
    item("Düşünür Şapkası", Slot.HEAD, 3, 600, only_class=CharClass.SIHIRBAZ)

    item("Deri Yelek", Slot.ARMOR, 1, 200)
    item("Alevli Zırh", Slot.ARMOR, 2, 400)
    item("Mithril Gömlek", Slot.ARMOR, 3, 600, big=True)
    item("Kutsal Cübbe", Slot.ARMOR, 3, 600, only_class=CharClass.RAHIP)

    item("Hızlı Çizmeler", Slot.FEET, 0, 400, flee_bonus=2)
    item("Demir Postal", Slot.FEET, 2, 400)
    item("Tavşan Terlikleri", Slot.FEET, 1, 300, flee_bonus=1)

    item("Paslı Hançer", Slot.ONE_HAND, 1, 100)
    item("Kısa Kılıç", Slot.ONE_HAND, 2, 400)
    item("Çivili Topuz", Slot.ONE_HAND, 2, 300)
    item("Büyülü Asa", Slot.ONE_HAND, 4, 600, only_class=CharClass.SIHIRBAZ)
    item("Elf Hançeri", Slot.ONE_HAND, 3, 500, only_race=Race.ELF)
    item("Ahşap Kalkan", Slot.ONE_HAND, 2, 300)
    item("Kale Kapısı Kalkanı", Slot.ONE_HAND, 4, 600, big=True)

    item("Dev Balta", Slot.TWO_HANDS, 4, 600, big=True)
    item("Savaş Çekici", Slot.TWO_HANDS, 5, 700, big=True, only_race=Race.CUCE)
    item("Uzun Yay", Slot.TWO_HANDS, 3, 500)
    item("Ozan Lavtası", Slot.TWO_HANDS, 3, 400, only_class=CharClass.OZAN, flee_bonus=1)
    item("Ateş Mızrağı", Slot.TWO_HANDS, 4, 600)

    item("Şans Tılsımı", Slot.NONE, 1, 300)
    item("Kuyruklu Yüzük", Slot.NONE, 2, 500)
    item("Gölge Pelerini", Slot.NONE, 0, 600, flee_bonus=2)
    item("Seyyar Top", Slot.NONE, 5, 800, big=True)

    # ---- TEK SEFERLİK (9) ----
    one_shot("Patlayan İksir", 3, 200, copies=2)
    one_shot("Ateş Topu Parşömeni", 5, 300)
    one_shot("Dev Gücü İksiri", 4, 300)
    one_shot("Yağlı Kürdan", 2, 100, copies=2)
    one_shot("Buz Bombası", 3, 200)
    one_shot("Görünmezlik İksiri", 0, 200, auto_escape=True, copies=2)

    # ---- SEVİYE ATLA (6) ----
    for name in ("Altın Kupa", "Kayıp Harita", "Ustanın Dersi", "Şanslı Gün", "Dedenin Mirası", "Torpil"):
        deck.append(Card(CardKind.LEVEL_UP, name))

    return deck
