using System.Text;
using System.Text.Json.Serialization;

namespace ZindanAvcilari
{
    public enum CardKind { Monster, Curse, Race, Class, Enhancer, WanderingMonster, Item, OneShot, LevelUp }
    public enum DeckType { Door, Treasure }
    public enum RaceType { None, Elf, Cuce, Ork, Goblin }
    public enum ClassType { None, Barbar, Sihirbaz, Rahip, Ozan }
    public enum Slot { None, Head, Armor, Feet, OneHand, TwoHands }
    public enum BadType
    {
        None, LoseLevels, LoseHead, LoseArmor, LoseFeet, LoseSmallItem, LoseBestItem,
        LoseAllItems, LoseClass, LoseRace, DiscardHand, LoseHandCards, Death, NextCombatPenalty
    }

    /// <summary>Enum değerlerinin Türkçe/İngilizce karşılıkları. en verilmezse o anki arayüz dili kullanılır.</summary>
    public static class Names
    {
        public static string RaceName(RaceType r) => RaceName(r, L.En);
        public static string RaceName(RaceType r, bool en) => r switch
        {
            RaceType.Elf => "Elf",
            RaceType.Cuce => en ? "Dwarf" : "Cüce",
            RaceType.Ork => en ? "Orc" : "Ork",
            RaceType.Goblin => "Goblin",
            _ => en ? "Human" : "İnsan"
        };

        public static string ClassName(ClassType c) => ClassName(c, L.En);
        public static string ClassName(ClassType c, bool en) => c switch
        {
            ClassType.Barbar => en ? "Barbarian" : "Barbar",
            ClassType.Sihirbaz => en ? "Wizard" : "Sihirbaz",
            ClassType.Rahip => en ? "Cleric" : "Rahip",
            ClassType.Ozan => en ? "Bard" : "Ozan",
            _ => en ? "No Class" : "Sınıfsız"
        };

        public static string SlotName(Slot s) => SlotName(s, L.En);
        public static string SlotName(Slot s, bool en) => s switch
        {
            Slot.Head => en ? "Headgear" : "Başlık",
            Slot.Armor => en ? "Armor" : "Zırh",
            Slot.Feet => en ? "Footgear" : "Ayakkabı",
            Slot.OneHand => en ? "1 Hand" : "Tek El",
            Slot.TwoHands => en ? "2 Hands" : "Çift El",
            _ => en ? "Accessory" : "Aksesuar"
        };

        public static string KindName(CardKind k) => KindName(k, L.En);
        public static string KindName(CardKind k, bool en) => k switch
        {
            CardKind.Monster => en ? "Monster" : "Canavar",
            CardKind.Curse => en ? "Curse" : "Lanet",
            CardKind.Race => en ? "Race" : "Irk",
            CardKind.Class => en ? "Class" : "Sınıf",
            CardKind.Enhancer => en ? "Monster Enhancer" : "Canavar Geliştirici",
            CardKind.WanderingMonster => en ? "Extra Monster" : "Ek Canavar",
            CardKind.Item => en ? "Item" : "Eşya",
            CardKind.OneShot => en ? "One-Shot" : "Tek Seferlik",
            CardKind.LevelUp => en ? "Go Up a Level" : "Seviye Atla",
            _ => "?"
        };

        public static string BadText(BadType b, int n) => BadText(b, n, L.En);
        public static string BadText(BadType b, int n, bool en) => en
            ? b switch
            {
                BadType.LoseLevels => n == 1 ? "Lose 1 level." : $"Lose {n} levels.",
                BadType.LoseHead => "Lose your headgear.",
                BadType.LoseArmor => "Lose your armor.",
                BadType.LoseFeet => "Lose your footgear.",
                BadType.LoseSmallItem => "Lose a small item.",
                BadType.LoseBestItem => "Lose your best item.",
                BadType.LoseAllItems => "Lose all equipped items.",
                BadType.LoseClass => "Lose your class.",
                BadType.LoseRace => "Lose your race.",
                BadType.DiscardHand => "Discard your whole hand.",
                BadType.LoseHandCards => $"Discard {n} random cards from your hand.",
                BadType.Death => "YOU DIE!",
                BadType.NextCombatPenalty => $"-{n} strength in your next fight.",
                _ => "Nothing."
            }
            : b switch
            {
                BadType.LoseLevels => $"{n} seviye kaybet.",
                BadType.LoseHead => "Başlığını kaybet.",
                BadType.LoseArmor => "Zırhını kaybet.",
                BadType.LoseFeet => "Ayakkabını kaybet.",
                BadType.LoseSmallItem => "Küçük bir eşyanı kaybet.",
                BadType.LoseBestItem => "En güçlü eşyanı kaybet.",
                BadType.LoseAllItems => "Kuşandığın tüm eşyaları kaybet.",
                BadType.LoseClass => "Sınıfını kaybet.",
                BadType.LoseRace => "Irkını kaybet.",
                BadType.DiscardHand => "Elindeki tüm kartları at.",
                BadType.LoseHandCards => $"Elinden rastgele {n} kart at.",
                BadType.Death => "ÖLÜRSÜN!",
                BadType.NextCombatPenalty => $"Bir sonraki savaşında -{n} güç.",
                _ => "Hiçbir şey."
            };
    }

    public class Card
    {
        private static int _next;
        public int Id = ++_next;   // ağ üzerinden kartları tanımak için

        public string Name = "";      // Türkçe ad: resim ve ağ anahtarı (ekranda Title kullanılır)
        public string Text = "";
        public CardKind Kind;

        /// <summary>Kartın İngilizce adı.</summary>
        [JsonIgnore] public string NameEn => Loc.CardName(Name, true);
        /// <summary>Kartın o anki arayüz dilindeki adı.</summary>
        [JsonIgnore] public string Title => L.En ? NameEn : Name;
        public string NameIn(bool en) => en ? NameEn : Name;

        [JsonIgnore]
        public DeckType Deck =>
            Kind == CardKind.Item || Kind == CardKind.OneShot || Kind == CardKind.LevelUp
                ? DeckType.Treasure : DeckType.Door;

        // Canavar
        public int Level, Treasures, LevelsGained = 1;
        public bool Undead;
        public BadType Bad;           // canavarın Kötü Şey'i veya lanetin etkisi
        public int BadAmount;
        public RaceType VsRace;       // bu ırka karşı ek güç
        public ClassType VsClass;     // bu sınıfa karşı ek güç
        public int VsBonus;
        public int FleeModifier;      // kaçma zarına etkisi
        public int NoPursueLevel;     // bu seviye ve altındakileri kovalamaz

        // Irk / Sınıf
        public RaceType RaceValue;
        public ClassType ClassValue;

        // Geliştirici / Eşya / Tek seferlik
        public int Bonus, TreasureMod;
        public Slot Slot;
        public int Gold;
        public bool Big;
        public RaceType OnlyRace;
        public ClassType OnlyClass;
        public int FleeBonus;
        public bool AutoEscape;

        public string Describe() => Describe(L.En);

        public string Describe(bool en)
        {
            string T(string tr, string e) => en ? e : tr;
            var sb = new StringBuilder();
            string text = Loc.CardText(Text, en);
            if (text.Length > 0) sb.AppendLine(text);
            switch (Kind)
            {
                case CardKind.Monster:
                    if (Undead) sb.AppendLine(T("Yaşayan Ölü.", "Undead."));
                    if (VsBonus != 0 && VsRace != RaceType.None) sb.AppendLine(T($"{Names.RaceName(VsRace, en)} karşısında +{VsBonus}.", $"+{VsBonus} against {Names.RaceName(VsRace, en)}."));
                    if (VsBonus != 0 && VsClass != ClassType.None) sb.AppendLine(T($"{Names.ClassName(VsClass, en)} karşısında +{VsBonus}.", $"+{VsBonus} against {Names.ClassName(VsClass, en)}."));
                    if (FleeModifier != 0) sb.AppendLine(T($"Kaçma zarına {FleeModifier:+0;-0}.", $"{FleeModifier:+0;-0} to escape rolls."));
                    if (NoPursueLevel > 0) sb.AppendLine(T($"Seviye {NoPursueLevel} ve altını kovalamaz.", $"Won't pursue level {NoPursueLevel} or below."));
                    if (LevelsGained > 1) sb.AppendLine(T($"Yenene {LevelsGained} seviye.", $"Defeat it for {LevelsGained} levels."));
                    sb.Append(T("Kötü Şey: ", "Bad Stuff: ") + Names.BadText(Bad, BadAmount, en));
                    break;
                case CardKind.Curse:
                    sb.Append(Names.BadText(Bad, BadAmount, en));
                    break;
                case CardKind.Enhancer:
                    sb.Append(T($"Canavara {Bonus:+0;-0} güç, {TreasureMod:+0;-0} hazine. Savaşta herkes oynayabilir.",
                                $"{Bonus:+0;-0} to a monster, {TreasureMod:+0;-0} treasure. Anyone can play it in combat."));
                    break;
                case CardKind.WanderingMonster:
                    sb.Append(T("Bu kartla birlikte elinden bir canavarı herhangi bir savaşa ekle.",
                                "Play with a monster from your hand to add it to any fight."));
                    break;
                case CardKind.Item:
                    if (OnlyRace != RaceType.None) sb.AppendLine(T($"Sadece {Names.RaceName(OnlyRace, en)}.", $"{Names.RaceName(OnlyRace, en)} only."));
                    if (OnlyClass != ClassType.None) sb.AppendLine(T($"Sadece {Names.ClassName(OnlyClass, en)}.", $"{Names.ClassName(OnlyClass, en)} only."));
                    if (Bonus != 0) sb.AppendLine(T($"Savaş gücü +{Bonus}.", $"+{Bonus} combat strength."));
                    if (FleeBonus != 0) sb.AppendLine(T($"Kaçma zarına +{FleeBonus}.", $"+{FleeBonus} to escape rolls."));
                    break;
                case CardKind.OneShot:
                    if (AutoEscape) sb.Append(T("Savaşı kaybedersen zar atmadan kaçarsın.", "If you lose the fight, you escape without rolling."));
                    else sb.Append(T($"Savaşta oyuncu tarafına +{Bonus}. Tek kullanımlık.", $"+{Bonus} to the players' side in combat. Single use."));
                    break;
                case CardKind.LevelUp:
                    sb.Append(T("İstediğin oyuncuya 1 seviye kazandır (son seviye bununla alınamaz).",
                                "Give any player 1 level (cannot be used for the winning level)."));
                    break;
            }
            return sb.ToString().Trim();
        }

        public override bool Equals(object obj) => obj is Card c && c.Id == Id;
        public override int GetHashCode() => Id;
        public override string ToString() => Name;
    }

    public class Player
    {
        public string Name;
        public string ClientId;   // online oyunda bu koltuğun sahibi
        public bool IsAI;
        public int Level = 1;
        public Card RaceCard, ClassCard;
        public readonly List<Card> Hand = new();
        public readonly List<Card> Carried = new();
        public readonly HashSet<Card> Equipped = new();
        public bool Dead, NeedsRevive;
        public int NextCombatPenalty;
        public int Gold;          // kesedeki altın: her 1000 altın 1 seviye

        public RaceType Race => RaceCard?.RaceValue ?? RaceType.None;
        public ClassType Class => ClassCard?.ClassValue ?? ClassType.None;
        public int HandLimit => Race == RaceType.Cuce ? 6 : 5;
        public int MaxBig => Race == RaceType.Cuce ? 99 : 1;
        public int BigCount => Carried.Count(c => c.Big);

        public bool CanUse(Card item) =>
            (item.OnlyRace == RaceType.None || item.OnlyRace == Race) &&
            (item.OnlyClass == ClassType.None || item.OnlyClass == Class);

        public int GearBonus => Equipped.Where(CanUse).Sum(c => c.Bonus);
        public int FleeBonusTotal => Equipped.Where(CanUse).Sum(c => c.FleeBonus) + (Race == RaceType.Elf ? 1 : 0);
        public int BaseStrength => Level + GearBonus + (Race == RaceType.Ork ? 1 : 0);

        private int HandsUsed => Equipped.Sum(c => c.Slot == Slot.OneHand ? 1 : c.Slot == Slot.TwoHands ? 2 : 0);

        public bool SlotFree(Card item) => item.Slot switch
        {
            Slot.Head or Slot.Armor or Slot.Feet => !Equipped.Any(c => c.Slot == item.Slot),
            Slot.OneHand => HandsUsed + 1 <= 2,
            Slot.TwoHands => HandsUsed == 0,
            _ => true
        };

        /// <summary>Taşınan eşyaları en iyi şekilde yeniden kuşanır (bilgisayar oyuncuları için).</summary>
        public void AutoEquip()
        {
            Equipped.Clear();
            foreach (var c in Carried.OrderByDescending(c => c.Bonus * 2 + c.FleeBonus))
                if (CanUse(c) && SlotFree(c)) Equipped.Add(c);
        }

        public override string ToString() => Name;
    }

    /// <summary>Zindan zorluğu (oyun modu).</summary>
    public enum Difficulty { Kolay = 1, Orta = 2, Zor = 3 }   // 0 kullanılmaz: ağ biçimi varsayılan değerleri yazmaz

    /// <summary>Oyun başlamadan önce seçilen ayarlar: zindan zorluğu ve bitiş seviyesi.</summary>
    public class GameSettings
    {
        public const int MinWinLevel = 4, MaxWinLevel = 20;
        public Difficulty Difficulty = Difficulty.Orta;
        public int WinLevel = 10;

        public static GameSettings For(Difficulty d) => new() { Difficulty = d, WinLevel = DefaultWinLevel(d) };

        public static int DefaultWinLevel(Difficulty d) => d switch { Difficulty.Kolay => 8, Difficulty.Zor => 12, _ => 10 };

        /// <summary>Canavar gücüne eklenen değer.</summary>
        public int MonsterBonus => Difficulty switch { Difficulty.Kolay => -2, Difficulty.Zor => 2, _ => 0 };

        /// <summary>Kaçmak için zar + bonusların ulaşması gereken değer.</summary>
        public int EscapeTarget => Difficulty switch { Difficulty.Kolay => 4, Difficulty.Zor => 6, _ => 5 };

        /// <summary>Başlangıçta (ve ölünce) çekilen kapı ve hazine kartı sayısı.</summary>
        public int StartCards => Difficulty switch { Difficulty.Kolay => 5, Difficulty.Zor => 3, _ => 4 };

        public static string Name(Difficulty d) => Name(d, L.En);
        public static string Name(Difficulty d, bool en) => d switch
        {
            Difficulty.Kolay => en ? "Easy Dungeon" : "Kolay Zindan",
            Difficulty.Zor => en ? "Hard Dungeon" : "Zor Zindan",
            _ => en ? "Normal Dungeon" : "Orta Zindan"
        };

        /// <summary>Kısa ad (zindan seçme kutucuğu için).</summary>
        public static string ShortName(Difficulty d) => d switch
        {
            Difficulty.Kolay => L.T("Kolay", "Easy"),
            Difficulty.Zor => L.T("Zor", "Hard"),
            _ => L.T("Orta", "Normal")
        };

        public static string Icon(Difficulty d) => d switch { Difficulty.Kolay => "🕯", Difficulty.Zor => "💀", _ => "⚔" };

        public string Name() => Name(Difficulty, L.En);
        public string Name(bool en) => Name(Difficulty, en);

        /// <summary>Modun kurallara etkisinin kısa açıklaması.</summary>
        public string Describe() => Describe(L.En);
        public string Describe(bool en) => en
            ? $"Monster strength {(MonsterBonus == 0 ? "normal" : MonsterBonus.ToString("+0;-0"))} · Escape {EscapeTarget}+ · " +
              $"Start with {StartCards} door + {StartCards} treasure"
            : $"Canavar gücü {(MonsterBonus == 0 ? "normal" : MonsterBonus.ToString("+0;-0"))} · Kaçış {EscapeTarget}+ · " +
              $"Başlangıç {StartCards} kapı + {StartCards} hazine";

        public static GameSettings Clamp(GameSettings s) => new()
        {
            Difficulty = s != null && Enum.IsDefined(s.Difficulty) ? s.Difficulty : Difficulty.Orta,
            WinLevel = s == null || s.WinLevel == 0 ? 10 : Math.Clamp(s.WinLevel, MinWinLevel, MaxWinLevel)
        };
    }
}
