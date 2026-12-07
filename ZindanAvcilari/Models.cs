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

    /// <summary>Enum değerlerinin Türkçe karşılıkları.</summary>
    public static class Names
    {
        public static string RaceName(RaceType r) => r switch
        {
            RaceType.Elf => "Elf",
            RaceType.Cuce => "Cüce",
            RaceType.Ork => "Ork",
            RaceType.Goblin => "Goblin",
            _ => "İnsan"
        };

        public static string ClassName(ClassType c) => c switch
        {
            ClassType.Barbar => "Barbar",
            ClassType.Sihirbaz => "Sihirbaz",
            ClassType.Rahip => "Rahip",
            ClassType.Ozan => "Ozan",
            _ => "Sınıfsız"
        };

        public static string SlotName(Slot s) => s switch
        {
            Slot.Head => "Başlık",
            Slot.Armor => "Zırh",
            Slot.Feet => "Ayakkabı",
            Slot.OneHand => "Tek El",
            Slot.TwoHands => "Çift El",
            _ => "Aksesuar"
        };

        public static string KindName(CardKind k) => k switch
        {
            CardKind.Monster => "Canavar",
            CardKind.Curse => "Lanet",
            CardKind.Race => "Irk",
            CardKind.Class => "Sınıf",
            CardKind.Enhancer => "Canavar Geliştirici",
            CardKind.WanderingMonster => "Ek Canavar",
            CardKind.Item => "Eşya",
            CardKind.OneShot => "Tek Seferlik",
            CardKind.LevelUp => "Seviye Atla",
            _ => "?"
        };

        public static string BadText(BadType b, int n) => b switch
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

        public string Name = "";
        public string Text = "";
        public CardKind Kind;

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

        public string Describe()
        {
            var sb = new StringBuilder();
            if (Text.Length > 0) sb.AppendLine(Text);
            switch (Kind)
            {
                case CardKind.Monster:
                    if (Undead) sb.AppendLine("Yaşayan Ölü.");
                    if (VsBonus != 0 && VsRace != RaceType.None) sb.AppendLine($"{Names.RaceName(VsRace)} karşısında +{VsBonus}.");
                    if (VsBonus != 0 && VsClass != ClassType.None) sb.AppendLine($"{Names.ClassName(VsClass)} karşısında +{VsBonus}.");
                    if (FleeModifier != 0) sb.AppendLine($"Kaçma zarına {FleeModifier:+0;-0}.");
                    if (NoPursueLevel > 0) sb.AppendLine($"Seviye {NoPursueLevel} ve altını kovalamaz.");
                    if (LevelsGained > 1) sb.AppendLine($"Yenene {LevelsGained} seviye.");
                    sb.Append("Kötü Şey: " + Names.BadText(Bad, BadAmount));
                    break;
                case CardKind.Curse:
                    sb.Append(Names.BadText(Bad, BadAmount));
                    break;
                case CardKind.Enhancer:
                    sb.Append($"Canavara {Bonus:+0;-0} güç, {TreasureMod:+0;-0} hazine. Savaşta herkes oynayabilir.");
                    break;
                case CardKind.WanderingMonster:
                    sb.Append("Bu kartla birlikte elinden bir canavarı herhangi bir savaşa ekle.");
                    break;
                case CardKind.Item:
                    if (OnlyRace != RaceType.None) sb.AppendLine($"Sadece {Names.RaceName(OnlyRace)}.");
                    if (OnlyClass != ClassType.None) sb.AppendLine($"Sadece {Names.ClassName(OnlyClass)}.");
                    if (Bonus != 0) sb.AppendLine($"Savaş gücü +{Bonus}.");
                    if (FleeBonus != 0) sb.AppendLine($"Kaçma zarına +{FleeBonus}.");
                    break;
                case CardKind.OneShot:
                    if (AutoEscape) sb.Append("Savaşı kaybedersen zar atmadan kaçarsın.");
                    else sb.Append($"Savaşta oyuncu tarafına +{Bonus}. Tek kullanımlık.");
                    break;
                case CardKind.LevelUp:
                    sb.Append("İstediğin oyuncuya 1 seviye kazandır (son seviye bununla alınamaz).");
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

        public static string Name(Difficulty d) => d switch
        {
            Difficulty.Kolay => "Kolay Zindan", Difficulty.Zor => "Zor Zindan", _ => "Orta Zindan"
        };

        public static string Icon(Difficulty d) => d switch { Difficulty.Kolay => "🕯", Difficulty.Zor => "💀", _ => "⚔" };

        public string Name() => Name(Difficulty);

        /// <summary>Modun kurallara etkisinin kısa açıklaması.</summary>
        public string Describe() =>
            $"Canavar gücü {(MonsterBonus == 0 ? "normal" : MonsterBonus.ToString("+0;-0"))} · Kaçış {EscapeTarget}+ · " +
            $"Başlangıç {StartCards} kapı + {StartCards} hazine";

        public static GameSettings Clamp(GameSettings s) => new()
        {
            Difficulty = s != null && Enum.IsDefined(s.Difficulty) ? s.Difficulty : Difficulty.Orta,
            WinLevel = s == null || s.WinLevel == 0 ? 10 : Math.Clamp(s.WinLevel, MinWinLevel, MaxWinLevel)
        };
    }
}
