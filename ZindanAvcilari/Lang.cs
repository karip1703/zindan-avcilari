using System.Globalization;

namespace ZindanAvcilari
{
    /// <summary>Arayüz dili (her oyuncu kendi bilgisayarında seçer).</summary>
    public enum Language { Turkish = 1, English = 2 }

    /// <summary>
    /// Dil desteği.
    ///  • Arayüz metinleri: L.T("Türkçe", "English") o anki dile göre seçer.
    ///  • Oyun günlüğü ve hamle cevapları: L.B("Türkçe", "English") iki dili birlikte taşır;
    ///    böylece odayı kuranın dili ne olursa olsun her oyuncu kendi dilinde okur.
    ///    Gösterirken L.Pick(...) ile o anki dile ait parça alınır.
    /// Kart adları oyunun içinde Türkçe tutulur (resim ve ağ anahtarı); ekranda Loc ile çevrilir.
    /// </summary>
    public static class L
    {
        public static Language Current { get; private set; } = Language.Turkish;
        public static bool En => Current == Language.English;

        /// <summary>Dil değişince (arayüzü yeniden kurmak için).</summary>
        public static event Action Changed;

        public static string T(string tr, string en) => En ? en : tr;

        private const char Sep = '\u001F';

        /// <summary>İki dilli metin (ağ üzerinden olduğu gibi gider).</summary>
        public static string B(string tr, string en) => tr + Sep + en;

        /// <summary>İki dilli metinden o anki dile ait parçayı alır; tek dilli metni aynen döndürür.</summary>
        public static string Pick(string s)
        {
            if (string.IsNullOrEmpty(s)) return s;
            int i = s.IndexOf(Sep);
            if (i < 0) return s;
            return En ? s[(i + 1)..] : s[..i];
        }

        /// <summary>Kayıtlı ayar yoksa Windows diline göre başla (Türkçe değilse İngilizce).</summary>
        public static Language SystemDefault =>
            CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "tr" ? Language.Turkish : Language.English;

        /// <summary>Açılışta ayarlardan yüklenir (kaydetmez, olay tetiklemez).</summary>
        public static void Init(Language l) => Current = Enum.IsDefined(l) ? l : SystemDefault;

        public static void Set(Language l)
        {
            if (l == Current || !Enum.IsDefined(l)) return;
            Current = l;
            Prefs.Save();
            Changed?.Invoke();
        }
    }

    /// <summary>Kart adları ve kart metinlerinin İngilizce karşılıkları.</summary>
    public static class Loc
    {
        private static readonly Dictionary<string, string> CardNames = new()
        {
            // Canavarlar
            ["Huysuz Tavuk"] = "Grumpy Chicken",
            ["Bodrum Faresi"] = "Cellar Rat",
            ["Hırçın Mantar"] = "Cranky Mushroom",
            ["Sümüklü Salyangoz"] = "Slimy Snail",
            ["Kemik Torbası"] = "Bag of Bones",
            ["Kör Yarasa Sürüsü"] = "Blind Bat Swarm",
            ["Zombi Postacı"] = "Zombie Mailman",
            ["Kızgın Kurabiye"] = "Angry Cookie",
            ["Kuduz Kirpi"] = "Rabid Hedgehog",
            ["Paslı Zırh Hayaleti"] = "Rusty Armor Ghost",
            ["Gece Baykuşu"] = "Night Owl",
            ["Vergi Memuru Goblin"] = "Tax Collector Goblin",
            ["Çamur Golemi"] = "Mud Golem",
            ["Mumya Teyze"] = "Auntie Mummy",
            ["Bataklık Cadısı"] = "Swamp Witch",
            ["Dev Örümcek"] = "Giant Spider",
            ["Uyuyan Ejder Yavrusu"] = "Sleeping Dragonling",
            ["Hortlak Korsan"] = "Ghoul Pirate",
            ["Lanetli Şövalye"] = "Cursed Knight",
            ["Taş Trol"] = "Stone Troll",
            ["Ork Savaş Reisi"] = "Orc Warlord",
            ["Vampir Kont"] = "Vampire Count",
            ["Kristal Örümcek Kraliçe"] = "Crystal Spider Queen",
            ["Kükreyen Minotor"] = "Roaring Minotaur",
            ["Gölge Lich"] = "Shadow Lich",
            ["Kadim Kızıl Ejder"] = "Ancient Red Dragon",
            ["Kaos Lordu"] = "Chaos Lord",
            // Lanetler
            ["Kara Kedi"] = "Black Cat",
            ["Kurbağa Öpücüğü"] = "Frog's Kiss",
            ["Şapka Uçtu"] = "Hat Blown Away",
            ["Zırh Paslandı"] = "Rusted Armor",
            ["Ayakkabı Kurdu"] = "Boot Worm",
            ["Eşya Hırsızı Cin"] = "Thieving Genie",
            ["Kimlik Bunalımı"] = "Identity Crisis",
            ["Ayna Laneti"] = "Mirror Curse",
            ["Talihsizlik"] = "Bad Luck",
            ["Cebi Delik"] = "Hole in the Pocket",
            // Irklar ve sınıflar
            ["Elf"] = "Elf",
            ["Cüce"] = "Dwarf",
            ["Ork"] = "Orc",
            ["Goblin"] = "Goblin",
            ["İnsan"] = "Human",
            ["Barbar"] = "Barbarian",
            ["Sihirbaz"] = "Wizard",
            ["Rahip"] = "Cleric",
            ["Ozan"] = "Bard",
            ["Sınıfsız"] = "No Class",
            // Canavar geliştiriciler ve ek canavar
            ["Kudurmuş"] = "Enraged",
            ["Dev Boyutlu"] = "Gigantic",
            ["Zırhlı"] = "Armored",
            ["Yaşlı ve Yorgun"] = "Old and Tired",
            ["Bebek"] = "Baby",
            ["Uykulu"] = "Sleepy",
            ["Kalabalık Zindan"] = "Crowded Dungeon",
            // Eşyalar
            ["Tencere Miğfer"] = "Cooking Pot Helmet",
            ["Boynuzlu Kask"] = "Horned Helmet",
            ["Düşünür Şapkası"] = "Thinking Cap",
            ["Deri Yelek"] = "Leather Vest",
            ["Alevli Zırh"] = "Flaming Armor",
            ["Mithril Gömlek"] = "Mithril Shirt",
            ["Kutsal Cübbe"] = "Holy Robe",
            ["Hızlı Çizmeler"] = "Swift Boots",
            ["Demir Postal"] = "Iron Boots",
            ["Tavşan Terlikleri"] = "Bunny Slippers",
            ["Paslı Hançer"] = "Rusty Dagger",
            ["Kısa Kılıç"] = "Short Sword",
            ["Çivili Topuz"] = "Spiked Mace",
            ["Büyülü Asa"] = "Magic Staff",
            ["Elf Hançeri"] = "Elven Dagger",
            ["Ahşap Kalkan"] = "Wooden Shield",
            ["Kale Kapısı Kalkanı"] = "Castle Gate Shield",
            ["Dev Balta"] = "Giant Axe",
            ["Savaş Çekici"] = "War Hammer",
            ["Uzun Yay"] = "Longbow",
            ["Ozan Lavtası"] = "Bard's Lute",
            ["Ateş Mızrağı"] = "Fire Spear",
            ["Şans Tılsımı"] = "Lucky Charm",
            ["Kuyruklu Yüzük"] = "Serpent Ring",
            ["Gölge Pelerini"] = "Shadow Cloak",
            ["Seyyar Top"] = "Portable Cannon",
            // Tek seferlik
            ["Patlayan İksir"] = "Explosive Potion",
            ["Ateş Topu Parşömeni"] = "Fireball Scroll",
            ["Dev Gücü İksiri"] = "Giant Strength Potion",
            ["Yağlı Kürdan"] = "Greasy Toothpick",
            ["Buz Bombası"] = "Ice Bomb",
            ["Görünmezlik İksiri"] = "Invisibility Potion",
            // Seviye atla
            ["Altın Kupa"] = "Golden Goblet",
            ["Kayıp Harita"] = "Lost Map",
            ["Ustanın Dersi"] = "Master's Lesson",
            ["Şanslı Gün"] = "Lucky Day",
            ["Dedenin Mirası"] = "Grandpa's Legacy",
            ["Torpil"] = "Friends in High Places",
        };

        private static readonly Dictionary<string, string> CardTexts = new()
        {
            ["Gagalar. Çok gagalar."] = "Pecks. Pecks a lot.",
            ["Ayakkabı kemirmeye bayılır."] = "Loves chewing on shoes.",
            ["Sporlarını üstüne püskürtür."] = "Sprays its spores all over you.",
            ["Çok yavaş."] = "Very slow.",
            ["Faturalarını getirdi."] = "Brought your bills.",
            ["Eşyalarına vergi kesiyor."] = "Taxes your belongings.",
            ["Kaçma zarına +1. Yardım ettiğin savaş kazanılırsa sen de 1 seviye atlarsın."] =
                "+1 to escape rolls. If a fight you help with is won, you also go up 1 level.",
            ["İstediğin kadar Büyük eşya taşıyabilirsin. Elinde 6 kart tutabilirsin."] =
                "You can carry any number of Big items. You can hold 6 cards in your hand.",
            ["Savaş gücüne +1."] = "+1 to combat strength.",
            ["Eşya satarken altın değerleri %50 fazla sayılır."] = "Items you sell are worth 50% more gold.",
            ["Eşitlikte kazanırsın. Öfke: Savaşta en fazla 3 kart atıp her biri için +1 güç."] =
                "You win ties. Rage: in combat, discard up to 3 cards for +1 strength each.",
            ["Kaçış Büyüsü: Savaşta en fazla 3 kart atıp her biri için kaçma zarına +1."] =
                "Escape Spell: in combat, discard up to 3 cards for +1 to escape rolls each.",
            ["Her Yaşayan Ölü canavara karşı +3 güç."] = "+3 strength against each Undead monster.",
            ["Tek başına kazandığın savaşlarda 1 fazla hazine çekersin."] = "Draw 1 extra treasure when you win a fight alone.",
        };

        /// <summary>Kartın (Türkçe) adının istenen dildeki karşılığı.</summary>
        public static string CardName(string name, bool en) =>
            en && name != null && CardNames.TryGetValue(name, out var e) ? e : name;

        public static string CardText(string text, bool en) =>
            en && text != null && CardTexts.TryGetValue(text, out var e) ? e : text;

        /// <summary>Çevirisi eksik kart adları (denetim için).</summary>
        public static IEnumerable<string> Missing(IEnumerable<Card> cards) =>
            cards.SelectMany(c => new[] { c.Name, c.Text }).Where(s => !string.IsNullOrEmpty(s))
                 .Where(s => !CardNames.ContainsKey(s) && !CardTexts.ContainsKey(s)).Distinct();
    }
}
