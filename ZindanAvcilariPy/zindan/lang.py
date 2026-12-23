"""Dil desteği (Türkçe / İngilizce).

* Arayüz metinleri: ``T("Türkçe", "English")`` o anki dile göre seçer.
* Oyun günlüğü ve hata mesajları: ``B("Türkçe", "English")`` iki dili birlikte taşır;
  ekrana yazarken ``pick(...)`` o anki dile ait parçayı alır. Böylece oyun sırasında
  dil değişirse günlük yeni dille baştan yazılabilir.
* Kart adları oyunun içinde Türkçe tutulur (resim dosyasının anahtarı); ekranda
  ``card_name`` ile çevrilir.
"""

import locale

TURKISH = "tr"
ENGLISH = "en"

_SEP = "\u001f"           # iki dilli metindeki ayırıcı karakter
_current = TURKISH
_listeners = []           # dil değişince çağrılacak fonksiyonlar


def current():
    return _current


def is_en():
    return _current == ENGLISH


def T(tr, en):
    """Arayüz metni: o anki dildeki hali."""
    return en if _current == ENGLISH else tr


def B(tr, en):
    """İki dilli metin (günlük satırları ve hata mesajları için)."""
    return tr + _SEP + en


def pick(s, en=None):
    """İki dilli metinden istenen (verilmezse o anki) dile ait parçayı alır."""
    if not s:
        return s
    i = s.find(_SEP)
    if i < 0:
        return s
    if en is None:
        en = is_en()
    return s[i + 1:] if en else s[:i]


def system_default():
    """Kayıtlı ayar yoksa işletim sisteminin diline göre başla."""
    try:
        name = (locale.getlocale()[0] or "").lower()
    except Exception:
        name = ""
    return TURKISH if name.startswith("tr") or "turkish" in name else ENGLISH


def init(lang):
    """Açılışta ayarlardan yüklenir (olay tetiklemez)."""
    global _current
    _current = lang if lang in (TURKISH, ENGLISH) else system_default()


def set_language(lang):
    """Dili değiştirir ve dinleyicilere haber verir."""
    global _current
    if lang == _current or lang not in (TURKISH, ENGLISH):
        return
    _current = lang
    for f in list(_listeners):
        f()


def on_change(f):
    _listeners.append(f)


def remove_listener(f):
    if f in _listeners:
        _listeners.remove(f)


# --------------------------------------------------------------- kart çevirileri

CARD_NAMES = {
    # Canavarlar
    "Huysuz Tavuk": "Grumpy Chicken",
    "Bodrum Faresi": "Cellar Rat",
    "Hırçın Mantar": "Cranky Mushroom",
    "Sümüklü Salyangoz": "Slimy Snail",
    "Kemik Torbası": "Bag of Bones",
    "Kör Yarasa Sürüsü": "Blind Bat Swarm",
    "Zombi Postacı": "Zombie Mailman",
    "Kızgın Kurabiye": "Angry Cookie",
    "Kuduz Kirpi": "Rabid Hedgehog",
    "Paslı Zırh Hayaleti": "Rusty Armor Ghost",
    "Gece Baykuşu": "Night Owl",
    "Vergi Memuru Goblin": "Tax Collector Goblin",
    "Çamur Golemi": "Mud Golem",
    "Mumya Teyze": "Auntie Mummy",
    "Bataklık Cadısı": "Swamp Witch",
    "Dev Örümcek": "Giant Spider",
    "Uyuyan Ejder Yavrusu": "Sleeping Dragonling",
    "Hortlak Korsan": "Ghoul Pirate",
    "Lanetli Şövalye": "Cursed Knight",
    "Taş Trol": "Stone Troll",
    "Ork Savaş Reisi": "Orc Warlord",
    "Vampir Kont": "Vampire Count",
    "Kristal Örümcek Kraliçe": "Crystal Spider Queen",
    "Kükreyen Minotor": "Roaring Minotaur",
    "Gölge Lich": "Shadow Lich",
    "Kadim Kızıl Ejder": "Ancient Red Dragon",
    "Kaos Lordu": "Chaos Lord",
    "Aç Sandık": "Hungry Chest",
    "Alev İblisi": "Flame Imp",
    "Buz Kurdu": "Frost Wolf",
    "Mezar Bekçisi": "Grave Keeper",
    "Ayna Şeytanı": "Mirror Demon",
    "Bataklık Hidrası": "Swamp Hydra",
    "Tepegöz": "Cyclops",
    "Kraken Yavrusu": "Kraken Spawn",
    "Yılan Kraliçe": "Serpent Queen",
    "Buzul Ejderi": "Glacier Dragon",
    "Lav Devi": "Lava Colossus",
    "Ruh Biçici": "Soul Reaper",
    "Kemik Ejderha": "Bone Dragon",
    "Boşluk Gözü": "Void Eye",
    "Titan Muhafız": "Titan Guardian",
    "Zindanın Kalbi": "Heart of the Dungeon",
    # Lanetler
    "Kara Kedi": "Black Cat",
    "Kurbağa Öpücüğü": "Frog's Kiss",
    "Şapka Uçtu": "Hat Blown Away",
    "Zırh Paslandı": "Rusted Armor",
    "Ayakkabı Kurdu": "Boot Worm",
    "Eşya Hırsızı Cin": "Thieving Genie",
    "Kimlik Bunalımı": "Identity Crisis",
    "Ayna Laneti": "Mirror Curse",
    "Talihsizlik": "Bad Luck",
    "Cebi Delik": "Hole in the Pocket",
    # Irklar ve sınıflar
    "Elf": "Elf",
    "Cüce": "Dwarf",
    "Ork": "Orc",
    "Goblin": "Goblin",
    "İnsan": "Human",
    "Barbar": "Barbarian",
    "Sihirbaz": "Wizard",
    "Rahip": "Cleric",
    "Ozan": "Bard",
    "Sınıfsız": "No Class",
    # Canavar geliştiriciler ve ek canavar
    "Kudurmuş": "Enraged",
    "Dev Boyutlu": "Gigantic",
    "Zırhlı": "Armored",
    "Yaşlı ve Yorgun": "Old and Tired",
    "Bebek": "Baby",
    "Uykulu": "Sleepy",
    "Kalabalık Zindan": "Crowded Dungeon",
    # Eşyalar
    "Tencere Miğfer": "Cooking Pot Helmet",
    "Boynuzlu Kask": "Horned Helmet",
    "Düşünür Şapkası": "Thinking Cap",
    "Deri Yelek": "Leather Vest",
    "Alevli Zırh": "Flaming Armor",
    "Mithril Gömlek": "Mithril Shirt",
    "Kutsal Cübbe": "Holy Robe",
    "Hızlı Çizmeler": "Swift Boots",
    "Demir Postal": "Iron Boots",
    "Tavşan Terlikleri": "Bunny Slippers",
    "Paslı Hançer": "Rusty Dagger",
    "Kısa Kılıç": "Short Sword",
    "Çivili Topuz": "Spiked Mace",
    "Büyülü Asa": "Magic Staff",
    "Elf Hançeri": "Elven Dagger",
    "Ahşap Kalkan": "Wooden Shield",
    "Kale Kapısı Kalkanı": "Castle Gate Shield",
    "Dev Balta": "Giant Axe",
    "Savaş Çekici": "War Hammer",
    "Uzun Yay": "Longbow",
    "Ozan Lavtası": "Bard's Lute",
    "Ateş Mızrağı": "Fire Spear",
    "Şans Tılsımı": "Lucky Charm",
    "Kuyruklu Yüzük": "Serpent Ring",
    "Gölge Pelerini": "Shadow Cloak",
    "Seyyar Top": "Portable Cannon",
    # Tek seferlik
    "Patlayan İksir": "Explosive Potion",
    "Ateş Topu Parşömeni": "Fireball Scroll",
    "Dev Gücü İksiri": "Giant Strength Potion",
    "Yağlı Kürdan": "Greasy Toothpick",
    "Buz Bombası": "Ice Bomb",
    "Görünmezlik İksiri": "Invisibility Potion",
    # Seviye atla
    "Altın Kupa": "Golden Goblet",
    "Kayıp Harita": "Lost Map",
    "Ustanın Dersi": "Master's Lesson",
    "Şanslı Gün": "Lucky Day",
    "Dedenin Mirası": "Grandpa's Legacy",
    "Torpil": "Friends in High Places",
}

CARD_TEXTS = {
    "Gagalar. Çok gagalar.": "Pecks. Pecks a lot.",
    "Ayakkabı kemirmeye bayılır.": "Loves chewing on shoes.",
    "Sporlarını üstüne püskürtür.": "Sprays its spores all over you.",
    "Çok yavaş.": "Very slow.",
    "Faturalarını getirdi.": "Brought your bills.",
    "Eşyalarına vergi kesiyor.": "Taxes your belongings.",
    "Hazine sandığı sandın, değil mi?": "You thought it was a treasure chest, didn't you?",
    "Kaçma zarına +1. Yardım ettiğin savaş kazanılırsa sen de 1 seviye atlarsın.":
        "+1 to escape rolls. If a fight you help with is won, you also go up 1 level.",
    "İstediğin kadar Büyük eşya taşıyabilirsin. Elinde 6 kart tutabilirsin.":
        "You can carry any number of Big items. You can hold 6 cards in your hand.",
    "Savaş gücüne +1.": "+1 to combat strength.",
    "Eşya satarken altın değerleri %50 fazla sayılır.": "Items you sell are worth 50% more gold.",
    "Eşitlikte kazanırsın. Öfke: Savaşta en fazla 3 kart atıp her biri için +1 güç.":
        "You win ties. Rage: in combat, discard up to 3 cards for +1 strength each.",
    "Kaçış Büyüsü: Savaşta en fazla 3 kart atıp her biri için kaçma zarına +1.":
        "Escape Spell: in combat, discard up to 3 cards for +1 to escape rolls each.",
    "Her Yaşayan Ölü canavara karşı +3 güç.": "+3 strength against each Undead monster.",
    "Tek başına kazandığın savaşlarda 1 fazla hazine çekersin.": "Draw 1 extra treasure when you win a fight alone.",
}


def card_name(name, en):
    """Kartın (Türkçe) adının istenen dildeki karşılığı."""
    return CARD_NAMES.get(name, name) if en and name else name


def card_text(text, en):
    return CARD_TEXTS.get(text, text) if en and text else text


def missing(cards):
    """Çevirisi eksik kart adları ve metinleri (test için)."""
    out = set()
    for c in cards:
        for s in (c.name, c.text):
            if s and s not in CARD_NAMES and s not in CARD_TEXTS:
                out.add(s)
    return sorted(out)
