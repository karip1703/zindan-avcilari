namespace ZindanAvcilari
{
    /// <summary>Oyundaki tüm (özgün) kartlar burada tanımlanır.</summary>
    public static class CardDatabase
    {
        public static List<Card> CreateDoorDeck()
        {
            var l = new List<Card>();

            void M(string name, int lv, int tr, BadType bad, int amount = 0, bool undead = false,
                   RaceType vsRace = RaceType.None, ClassType vsClass = ClassType.None, int vsBonus = 0,
                   int flee = 0, int noPursue = 0, int gain = 1, string text = "")
            {
                l.Add(new Card
                {
                    Kind = CardKind.Monster, Name = name, Level = lv, Treasures = tr, Bad = bad, BadAmount = amount,
                    Undead = undead, VsRace = vsRace, VsClass = vsClass, VsBonus = vsBonus, FleeModifier = flee,
                    NoPursueLevel = noPursue, LevelsGained = gain, Text = text
                });
            }

            void C(string name, BadType bad, int amount, int copies = 1)
            {
                for (int i = 0; i < copies; i++)
                    l.Add(new Card { Kind = CardKind.Curse, Name = name, Bad = bad, BadAmount = amount });
            }

            void R(RaceType r, string text, int copies)
            {
                for (int i = 0; i < copies; i++)
                    l.Add(new Card { Kind = CardKind.Race, Name = Names.RaceName(r, false), RaceValue = r, Text = text });
            }

            void K(ClassType c, string text, int copies)
            {
                for (int i = 0; i < copies; i++)
                    l.Add(new Card { Kind = CardKind.Class, Name = Names.ClassName(c, false), ClassValue = c, Text = text });
            }

            void E(string name, int bonus, int trMod, int copies = 1)
            {
                for (int i = 0; i < copies; i++)
                    l.Add(new Card { Kind = CardKind.Enhancer, Name = name, Bonus = bonus, TreasureMod = trMod });
            }

            // ---- CANAVARLAR (27) ----
            M("Huysuz Tavuk", 1, 1, BadType.LoseLevels, 1, text: "Gagalar. Çok gagalar.");
            M("Bodrum Faresi", 1, 1, BadType.LoseFeet, text: "Ayakkabı kemirmeye bayılır.");
            M("Hırçın Mantar", 1, 1, BadType.LoseHandCards, 2, text: "Sporlarını üstüne püskürtür.");
            M("Sümüklü Salyangoz", 2, 1, BadType.LoseHead, flee: 1, text: "Çok yavaş.");
            M("Kemik Torbası", 2, 1, BadType.LoseLevels, 1, undead: true);
            M("Kör Yarasa Sürüsü", 2, 1, BadType.LoseSmallItem, vsRace: RaceType.Elf, vsBonus: 2);
            M("Zombi Postacı", 3, 1, BadType.LoseFeet, undead: true, text: "Faturalarını getirdi.");
            M("Kızgın Kurabiye", 3, 1, BadType.LoseSmallItem);
            M("Kuduz Kirpi", 4, 2, BadType.LoseLevels, 1, flee: -1);
            M("Paslı Zırh Hayaleti", 4, 2, BadType.LoseArmor, undead: true);
            M("Gece Baykuşu", 4, 2, BadType.LoseLevels, 1, vsRace: RaceType.Elf, vsBonus: 3);
            M("Vergi Memuru Goblin", 5, 2, BadType.LoseBestItem, text: "Eşyalarına vergi kesiyor.");
            M("Çamur Golemi", 6, 2, BadType.LoseLevels, 2, flee: -1);
            M("Mumya Teyze", 6, 2, BadType.LoseLevels, 2, undead: true);
            M("Bataklık Cadısı", 7, 2, BadType.LoseRace, vsClass: ClassType.Sihirbaz, vsBonus: 3);
            M("Dev Örümcek", 8, 2, BadType.LoseLevels, 2);
            M("Uyuyan Ejder Yavrusu", 8, 3, BadType.DiscardHand, noPursue: 3);
            M("Hortlak Korsan", 9, 2, BadType.LoseBestItem, undead: true);
            M("Lanetli Şövalye", 10, 3, BadType.LoseClass, undead: true);
            M("Taş Trol", 10, 3, BadType.LoseLevels, 3, vsRace: RaceType.Cuce, vsBonus: 3);
            M("Ork Savaş Reisi", 11, 3, BadType.LoseLevels, 2, vsRace: RaceType.Elf, vsBonus: 4);
            M("Vampir Kont", 12, 3, BadType.LoseLevels, 3, undead: true);
            M("Kristal Örümcek Kraliçe", 12, 3, BadType.LoseAllItems);
            M("Kükreyen Minotor", 14, 4, BadType.LoseLevels, 3, vsClass: ClassType.Barbar, vsBonus: 3);
            M("Gölge Lich", 16, 4, BadType.Death, undead: true, gain: 2);
            M("Kadim Kızıl Ejder", 18, 5, BadType.Death, noPursue: 5, gain: 2);
            M("Kaos Lordu", 20, 5, BadType.Death, flee: -2, gain: 2);

            // ---- LANETLER (11) ----
            C("Kara Kedi", BadType.LoseLevels, 1, 2);
            C("Kurbağa Öpücüğü", BadType.LoseLevels, 2);
            C("Şapka Uçtu", BadType.LoseHead, 0);
            C("Zırh Paslandı", BadType.LoseArmor, 0);
            C("Ayakkabı Kurdu", BadType.LoseFeet, 0);
            C("Eşya Hırsızı Cin", BadType.LoseSmallItem, 0);
            C("Kimlik Bunalımı", BadType.LoseClass, 0);
            C("Ayna Laneti", BadType.LoseRace, 0);
            C("Talihsizlik", BadType.NextCombatPenalty, 3);
            C("Cebi Delik", BadType.LoseHandCards, 2);

            // ---- IRKLAR (9) ----
            R(RaceType.Elf, "Kaçma zarına +1. Yardım ettiğin savaş kazanılırsa sen de 1 seviye atlarsın.", 3);
            R(RaceType.Cuce, "İstediğin kadar Büyük eşya taşıyabilirsin. Elinde 6 kart tutabilirsin.", 2);
            R(RaceType.Ork, "Savaş gücüne +1.", 2);
            R(RaceType.Goblin, "Eşya satarken altın değerleri %50 fazla sayılır.", 2);

            // ---- SINIFLAR (9) ----
            K(ClassType.Barbar, "Eşitlikte kazanırsın. Öfke: Savaşta en fazla 3 kart atıp her biri için +1 güç.", 3);
            K(ClassType.Sihirbaz, "Kaçış Büyüsü: Savaşta en fazla 3 kart atıp her biri için kaçma zarına +1.", 2);
            K(ClassType.Rahip, "Her Yaşayan Ölü canavara karşı +3 güç.", 2);
            K(ClassType.Ozan, "Tek başına kazandığın savaşlarda 1 fazla hazine çekersin.", 2);

            // ---- CANAVAR GELİŞTİRİCİLER (8) ----
            E("Kudurmuş", 5, 1, 2);
            E("Dev Boyutlu", 10, 2);
            E("Zırhlı", 3, 1);
            E("Yaşlı ve Yorgun", -5, -1, 2);
            E("Bebek", -5, -1);
            E("Uykulu", -3, 0);

            // ---- EK CANAVAR (2) ----
            for (int i = 0; i < 2; i++)
                l.Add(new Card { Kind = CardKind.WanderingMonster, Name = "Kalabalık Zindan" });

            return l;
        }

        public static List<Card> CreateTreasureDeck()
        {
            var l = new List<Card>();

            void I(string name, Slot slot, int bonus, int gold, bool big = false,
                   RaceType onlyRace = RaceType.None, ClassType onlyClass = ClassType.None, int flee = 0)
            {
                l.Add(new Card
                {
                    Kind = CardKind.Item, Name = name, Slot = slot, Bonus = bonus, Gold = gold, Big = big,
                    OnlyRace = onlyRace, OnlyClass = onlyClass, FleeBonus = flee
                });
            }

            void O(string name, int bonus, int gold, bool autoEscape = false, int copies = 1)
            {
                for (int i = 0; i < copies; i++)
                    l.Add(new Card { Kind = CardKind.OneShot, Name = name, Bonus = bonus, Gold = gold, AutoEscape = autoEscape });
            }

            // ---- EŞYALAR (25) ----
            I("Tencere Miğfer", Slot.Head, 1, 200);
            I("Boynuzlu Kask", Slot.Head, 2, 400);
            I("Düşünür Şapkası", Slot.Head, 3, 600, onlyClass: ClassType.Sihirbaz);

            I("Deri Yelek", Slot.Armor, 1, 200);
            I("Alevli Zırh", Slot.Armor, 2, 400);
            I("Mithril Gömlek", Slot.Armor, 3, 600, big: true);
            I("Kutsal Cübbe", Slot.Armor, 3, 600, onlyClass: ClassType.Rahip);

            I("Hızlı Çizmeler", Slot.Feet, 0, 400, flee: 2);
            I("Demir Postal", Slot.Feet, 2, 400);
            I("Tavşan Terlikleri", Slot.Feet, 1, 300, flee: 1);

            I("Paslı Hançer", Slot.OneHand, 1, 100);
            I("Kısa Kılıç", Slot.OneHand, 2, 400);
            I("Çivili Topuz", Slot.OneHand, 2, 300);
            I("Büyülü Asa", Slot.OneHand, 4, 600, onlyClass: ClassType.Sihirbaz);
            I("Elf Hançeri", Slot.OneHand, 3, 500, onlyRace: RaceType.Elf);
            I("Ahşap Kalkan", Slot.OneHand, 2, 300);
            I("Kale Kapısı Kalkanı", Slot.OneHand, 4, 600, big: true);

            I("Dev Balta", Slot.TwoHands, 4, 600, big: true);
            I("Savaş Çekici", Slot.TwoHands, 5, 700, big: true, onlyRace: RaceType.Cuce);
            I("Uzun Yay", Slot.TwoHands, 3, 500);
            I("Ozan Lavtası", Slot.TwoHands, 3, 400, onlyClass: ClassType.Ozan, flee: 1);
            I("Ateş Mızrağı", Slot.TwoHands, 4, 600);

            I("Şans Tılsımı", Slot.None, 1, 300);
            I("Kuyruklu Yüzük", Slot.None, 2, 500);
            I("Gölge Pelerini", Slot.None, 0, 600, flee: 2);
            I("Seyyar Top", Slot.None, 5, 800, big: true);

            // ---- TEK SEFERLİK (9) ----
            O("Patlayan İksir", 3, 200, copies: 2);
            O("Ateş Topu Parşömeni", 5, 300);
            O("Dev Gücü İksiri", 4, 300);
            O("Yağlı Kürdan", 2, 100, copies: 2);
            O("Buz Bombası", 3, 200);
            O("Görünmezlik İksiri", 0, 200, autoEscape: true, copies: 2);

            // ---- SEVİYE ATLA (6) ----
            foreach (var n in new[] { "Altın Kupa", "Kayıp Harita", "Ustanın Dersi", "Şanslı Gün", "Dedenin Mirası", "Torpil" })
                l.Add(new Card { Kind = CardKind.LevelUp, Name = n });

            return l;
        }
    }
}
