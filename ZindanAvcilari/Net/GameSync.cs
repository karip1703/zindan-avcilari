using System.Text.Json;
using ZindanAvcilari.Net;

namespace ZindanAvcilari
{
    /// <summary>Oyunun ağ üzerinden gönderilebilen anlık görüntüsü.</summary>
    public partial class Game
    {
        private int seq;
        private readonly List<string> pendingLogs = new();
        private readonly List<DiceEvent> pendingDice = new();
        private bool recording;

        /// <summary>Odayı kuran bilgisayarda: günlük ve zar olaylarını istemcilere gönderilmek üzere biriktir.</summary>
        public void StartRecording()
        {
            if (recording) return;
            recording = true;
            Logged += s => pendingLogs.Add(s);
            DiceRolled += (p, roll, total, esc) => pendingDice.Add(new DiceEvent { Player = Players.IndexOf(p), Roll = roll, Total = total, Escaped = esc });
        }

        private int Idx(Player p) => p == null ? -1 : Players.IndexOf(p);

        public Snapshot ToSnapshot()
        {
            var s = new Snapshot
            {
                Seq = ++seq,
                CurrentIndex = CurrentIndex,
                Phase = Phase,
                Winner = Winner == null ? null : Idx(Winner),
                LastDrawn = LastDrawn,
                DoorCount = DoorCount,
                TreasureCount = TreasureCount,
                Logs = pendingLogs.ToList(),
                Settings = Settings,
                Dice = pendingDice.ToList(),
                Players = Players.Select(p => new PlayerState
                {
                    Name = p.Name, ClientId = p.ClientId, IsAI = p.IsAI, Dead = p.Dead, NeedsRevive = p.NeedsRevive,
                    Level = p.Level, NextCombatPenalty = p.NextCombatPenalty, Gold = p.Gold, RaceCard = p.RaceCard, ClassCard = p.ClassCard,
                    Hand = p.Hand.ToList(), Carried = p.Carried.ToList(), Equipped = p.Equipped.Select(c => c.Id).ToList()
                }).ToList()
            };
            pendingLogs.Clear();
            pendingDice.Clear();

            var c = Combat;
            if (c != null)
            {
                s.Combat = new CombatState
                {
                    Monsters = c.Monsters.Select(m => new MonsterState { Card = m.Card, Enhancers = m.Enhancers.ToList() }).ToList(),
                    Fighter = Idx(c.Fighter),
                    Helper = c.Helper == null ? null : Idx(c.Helper),
                    HelperShare = c.HelperShare, PlayerBonus = c.PlayerBonus,
                    Rage = c.Rage.ToDictionary(k => Idx(k.Key), k => k.Value),
                    FleeMagic = c.FleeMagic.ToDictionary(k => Idx(k.Key), k => k.Value),
                    AutoEscape = c.AutoEscape, AiPrepared = c.AiPrepared, AiReacted = c.AiReacted,
                    InterferenceDone = c.InterferenceDone, WaitingHumans = c.WaitingHumans,
                    UsedCards = c.UsedCards.ToList()
                };
                if (c.WaitingHumans && HumanWaitSeconds > 0)
                    s.WaitSeconds = Math.Max(1, HumanWaitSeconds - (int)(DateTime.Now - c.WaitingSince).TotalSeconds);
            }
            if (PendingHelp != null)
                s.Help = new HelpState { Fighter = Idx(PendingHelp.Fighter), Helper = Idx(PendingHelp.Helper), Share = PendingHelp.Share };
            return s;
        }

        /// <summary>İstemcide: sunucudan gelen görüntüyü bu "ayna" oyuna uygula.</summary>
        public void ApplySnapshot(Snapshot s)
        {
            isMirror = true;
            Settings = GameSettings.Clamp(s.Settings);
            Players.Clear();
            foreach (var ps in s.Players ?? new())
            {
                var p = new Player
                {
                    Name = ps.Name, ClientId = ps.ClientId, IsAI = ps.IsAI, Dead = ps.Dead, NeedsRevive = ps.NeedsRevive,
                    Level = ps.Level, NextCombatPenalty = ps.NextCombatPenalty, Gold = ps.Gold, RaceCard = ps.RaceCard, ClassCard = ps.ClassCard
                };
                p.Hand.AddRange(ps.Hand ?? new());
                p.Carried.AddRange(ps.Carried ?? new());
                foreach (var id in ps.Equipped ?? new())
                {
                    var item = p.Carried.FirstOrDefault(x => x.Id == id);
                    if (item != null) p.Equipped.Add(item);
                }
                Players.Add(p);
            }
            Player At(int i) => i >= 0 && i < Players.Count ? Players[i] : null;

            CurrentIndex = Math.Clamp(s.CurrentIndex, 0, Math.Max(0, Players.Count - 1));
            Phase = s.Phase;
            Winner = s.Winner is int w ? At(w) : null;
            LastDrawn = s.LastDrawn;
            mirrorDoor = s.DoorCount;
            mirrorTreasure = s.TreasureCount;
            MirrorWaitSeconds = s.WaitSeconds;

            Combat = null;
            if (s.Combat is CombatState cs)
            {
                var c = new Combat
                {
                    Fighter = At(cs.Fighter), Helper = cs.Helper is int h ? At(h) : null,
                    HelperShare = cs.HelperShare, PlayerBonus = cs.PlayerBonus, AutoEscape = cs.AutoEscape,
                    AiPrepared = cs.AiPrepared, AiReacted = cs.AiReacted, InterferenceDone = cs.InterferenceDone,
                    WaitingHumans = cs.WaitingHumans
                };
                foreach (var ms in cs.Monsters ?? new())
                {
                    var m = new MonsterInPlay { Card = ms.Card };
                    m.Enhancers.AddRange(ms.Enhancers ?? new());
                    c.Monsters.Add(m);
                }
                foreach (var kv in cs.Rage ?? new()) if (At(kv.Key) != null) c.Rage[At(kv.Key)] = kv.Value;
                foreach (var kv in cs.FleeMagic ?? new()) if (At(kv.Key) != null) c.FleeMagic[At(kv.Key)] = kv.Value;
                c.UsedCards.AddRange(cs.UsedCards ?? new());
                Combat = c;
            }
            PendingHelp = s.Help is HelpState hs
                ? new HelpRequest { Fighter = At(hs.Fighter), Helper = At(hs.Helper), Share = hs.Share }
                : null;
        }
    }

    /// <summary>Bir oyuncunun hamlesini oyuna uygular. Hem yerel hem de odayı kuran bilgisayarda kullanılır.</summary>
    public static class IntentExecutor
    {
        public static string Execute(Game g, Player p, Intent i)
        {
            if (p == null || i == null) return L.B("Geçersiz hamle.", "Invalid move.");
            if (g.Phase == Phase.GameOver) return L.B("Oyun bitti.", "The game is over.");
            Card Find(int id) => p.Hand.FirstOrDefault(x => x.Id == id) ?? p.Carried.FirstOrDefault(x => x.Id == id);
            Player PlayerAt(int? idx) => idx is int t && t >= 0 && t < g.Players.Count ? g.Players[t] : null;
            List<Card> FindAll() => (i.Cards ?? new()).Select(Find).ToList();
            bool myTurn = p == g.Current;
            string notYourTurn = L.B("Sıra sende değil.", "It's not your turn.");

            switch (i.A)
            {
                case "kick": return myTurn ? g.KickDoor() : notYourTurn;
                case "trouble": return myTurn ? g.LookForTrouble(Find(i.Card)) : notYourTurn;
                case "loot": return myTurn ? g.LootRoom() : notYourTurn;
                case "end": return myTurn ? g.EndTurn() : notYourTurn;
                case "play":
                {
                    var c = Find(i.Card);
                    if (c == null) return L.B("Kart bulunamadı.", "Card not found.");
                    MonsterInPlay mon = g.Combat != null && i.Monster is int m && m >= 0 && m < g.Combat.Monsters.Count ? g.Combat.Monsters[m] : null;
                    return g.Play(p, c, PlayerAt(i.Target), i.Extra != 0 ? Find(i.Extra) : null, mon);
                }
                case "sell":
                {
                    var cards = FindAll();
                    return cards.Any(x => x == null) ? L.B("Kart bulunamadı.", "Card not found.") : g.Sell(p, cards);
                }
                case "donate":
                {
                    var cards = FindAll();
                    return cards.Any(x => x == null) ? L.B("Kart bulunamadı.", "Card not found.") : g.Donate(p, cards);
                }
                case "discard":
                {
                    var cards = FindAll();
                    return cards.Any(x => x == null) ? L.B("Kart bulunamadı.", "Card not found.") : g.DiscardCards(p, cards);
                }
                case "equip": return g.ToggleEquip(p, Find(i.Card));
                case "ability": return g.UseAbility(p, Find(i.Card));
                case "help":
                    if (g.Combat == null || g.Combat.Fighter != p) return L.B("Sadece savaşan oyuncu yardım isteyebilir.", "Only the fighting player can ask for help.");
                    return g.AskForHelp(PlayerAt(i.Target), Math.Max(0, i.Share));
                case "helpReply": return g.RespondHelp(p, i.Yes);
                case "resolve": return g.HumanResolve(p);
            }
            return L.B("Bilinmeyen hamle.", "Unknown move.");
        }
    }
}

namespace ZindanAvcilari.Net
{
    /// <summary>Bir online oda oturumu: bağlantı + mesajları arayüz iş parçacığına taşıma.</summary>
    public sealed class NetSession : IDisposable
    {
        public readonly RealtimeRoom Room = new();
        public readonly string ClientId;
        public string Code { get; private set; }

        /// <param name="clientId">Yeniden bağlanırken aynı kimliği korumak için verilir.</param>
        public NetSession(string clientId = null) => ClientId = clientId ?? Guid.NewGuid().ToString("N")[..12];

        public void PresetCode(string code) => Code = code.Trim().ToUpperInvariant();
        public string MyName;
        public bool IsHost;
        private SynchronizationContext ui;

        public event Action<NetMessage> Received;
        public event Action<string> Lost;

        public static string NewCode()
        {
            const string chars = "ABCDEFGHJKLMNPRSTUVYZ23456789";
            return new string(Enumerable.Range(0, 6).Select(_ => chars[Random.Shared.Next(chars.Length)]).ToArray());
        }

        public async Task ConnectAsync(string code)
        {
            ui = SynchronizationContext.Current ?? new SynchronizationContext();
            Code = code.Trim().ToUpperInvariant();
            Room.MessageReceived += e =>
            {
                NetMessage m;
                try { m = e.Deserialize<NetMessage>(Protocol.Json); }
                catch { return; }
                if (m == null || (m.To != null && m.To != ClientId)) return;
                ui.Post(_ => Received?.Invoke(m), null);
            };
            Room.Disconnected += r => ui.Post(_ => Lost?.Invoke(r), null);
            await Room.ConnectAsync(Code);
        }

        public void Send(NetMessage m)
        {
            m.From = ClientId;
            _ = Room.SendAsync(m).ContinueWith(t => { _ = t.Exception; }, TaskContinuationOptions.OnlyOnFaulted);
        }

        public void Dispose() => Room.Dispose();
    }
}
