using System.Text.Json;
using System.Text.Json.Serialization;

namespace ZindanAvcilari.Net
{
    public static class Protocol
    {
        public static readonly JsonSerializerOptions Json = new()
        {
            IncludeFields = true,
            DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingDefault
        };
    }

    /// <summary>Oyuncular arasında gidip gelen tek mesaj türü.</summary>
    public class NetMessage
    {
        /// <summary>hello · lobby · state · intent · notice · bye</summary>
        public string T;
        public string From;          // gönderenin istemci kimliği
        public string To;            // hedef istemci (boşsa herkes)
        public string Name;          // hello: oyuncu adı
        public List<string> Names;   // lobby: odadaki oyuncular
        public int Seats;            // lobby: toplam koltuk
        public Snapshot State;       // state: oyunun tam durumu
        public Intent Intent;        // intent: oyuncunun hamlesi
        public string Text;          // notice/bye: açıklama
        public GameSettings Settings; // lobby: zindan zorluğu ve bitiş seviyesi
    }

    /// <summary>Bir oyuncunun yapmak istediği hamle. Odayı kuran bilgisayar uygular.</summary>
    public class Intent
    {
        /// <summary>kick · trouble · loot · end · play · sell · donate · discard · equip · ability · help · helpReply · resolve</summary>
        public string A;
        public int Card;             // kart kimliği
        public int Extra;            // ek canavar kartı kimliği
        public int? Target;          // hedef oyuncu sırası
        public int? Monster;         // savaştaki canavar sırası
        public List<int> Cards;      // satış/bağış için kart kimlikleri
        public int Share;            // yardım için hazine payı
        public bool Yes;             // yardım cevabı
    }

    // ------------------------------------------------------------ Oyun durumu (anlık görüntü)

    public class Snapshot
    {
        public int Seq;
        public List<PlayerState> Players;
        public int CurrentIndex;
        public Phase Phase;
        public CombatState Combat;
        public int? Winner;
        public Card LastDrawn;
        public int DoorCount, TreasureCount;
        public List<string> Logs;
        public List<DiceEvent> Dice;
        public HelpState Help;
        public int WaitSeconds;      // bilgisayar savaşında kalan müdahale süresi
        public GameSettings Settings; // zindan zorluğu ve bitiş seviyesi
    }

    public class PlayerState
    {
        public string Name, ClientId;
        public bool IsAI, Dead, NeedsRevive;
        public int Level, NextCombatPenalty, Gold;
        public Card RaceCard, ClassCard;
        public List<Card> Hand, Carried;
        public List<int> Equipped;
    }

    public class CombatState
    {
        public List<MonsterState> Monsters;
        public int Fighter;
        public int? Helper;
        public int HelperShare, PlayerBonus;
        public Dictionary<int, int> Rage, FleeMagic;
        public bool AutoEscape, AiPrepared, AiReacted, InterferenceDone, WaitingHumans;
        public List<Card> UsedCards;
    }

    public class MonsterState
    {
        public Card Card;
        public List<Card> Enhancers;
    }

    public class DiceEvent
    {
        public int Player, Roll, Total;
        public bool Escaped;
    }

    public class HelpState
    {
        public int Fighter, Helper, Share;
    }
}
