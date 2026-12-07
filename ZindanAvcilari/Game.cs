namespace ZindanAvcilari
{
    public enum Phase { TurnStart, AfterDoor, Combat, TurnEnd, GameOver }

    public class MonsterInPlay
    {
        public Card Card;
        public readonly List<Card> Enhancers = new();
        public int EnhancerBonus => Enhancers.Sum(e => e.Bonus);
        public int TreasureCount => Math.Max(0, Card.Treasures + Enhancers.Sum(e => e.TreasureMod));
    }

    public class Combat
    {
        public readonly List<MonsterInPlay> Monsters = new();
        public Player Fighter, Helper;
        public int HelperShare;
        public int PlayerBonus;                                     // tek seferlik kartlar, lanet cezaları
        public readonly Dictionary<Player, int> Rage = new();      // Barbar öfkesi
        public readonly Dictionary<Player, int> FleeMagic = new(); // Sihirbaz kaçış büyüsü
        public bool AutoEscape;
        public readonly List<Card> UsedCards = new();
        public bool AiPrepared, AiReacted, InterferenceDone, WaitingHumans;
        public DateTime WaitingSince;

        public IEnumerable<Player> Fighters
        {
            get { yield return Fighter; if (Helper != null) yield return Helper; }
        }
    }

    /// <summary>Cevabı beklenen yardım isteği (insan oyuncuya yapılan).</summary>
    public class HelpRequest
    {
        public Player Fighter, Helper;
        public int Share;
        public DateTime Since = DateTime.Now;
    }

    /// <summary>Oyun kurallarını uygulayan motor. Arayüzden bağımsızdır.</summary>
    public partial class Game
    {
        public HelpRequest PendingHelp;
        /// <summary>Bilgisayar savaşlarında insanların müdahalesi için beklenen süre (0 = sınırsız).</summary>
        public int HumanWaitSeconds;
        public readonly List<Player> Players = new();
        public int CurrentIndex;
        public Player Current => Players[CurrentIndex];
        public Phase Phase;
        public Combat Combat;
        public Player Winner;
        public Card LastDrawn;
        public bool PauseForHumans = true;
        public readonly Random Rng = new();

        /// <summary>Zindan zorluğu ve bitiş seviyesi.</summary>
        public GameSettings Settings = new();
        public int WinLevel => Settings.WinLevel;
        /// <summary>Kartla veya satışla çıkılabilecek en yüksek seviye (son seviye canavarla alınır).</summary>
        public int MaxBoughtLevel => WinLevel - 1;

        private List<Card> doorDeck = new(), treasureDeck = new();
        private readonly List<Card> doorDiscard = new(), treasureDiscard = new();

        private bool isMirror;
        private int mirrorDoor, mirrorTreasure;
        public int DoorCount => isMirror ? mirrorDoor : doorDeck.Count;
        public int TreasureCount => isMirror ? mirrorTreasure : treasureDeck.Count;
        public bool IsMirror => isMirror;
        public int MirrorWaitSeconds;

        public event Action<string> Logged;
        public event Action<Player, int, int, bool> DiceRolled;   // oyuncu, zar, toplam, kaçtı mı

        public Game(IEnumerable<(string name, bool ai)> setup, GameSettings settings = null)
        {
            Settings = GameSettings.Clamp(settings);
            foreach (var (name, ai) in setup) Players.Add(new Player { Name = name, IsAI = ai });
        }

        /// <summary>Online istemcilerdeki "ayna" oyun için boş kurucu (durum sunucudan gelir).</summary>
        public Game() { }

        public void Log(string s) => Logged?.Invoke(s);

        // ------------------------------------------------------------ Hazırlık / desteler

        public void Start()
        {
            doorDeck = Shuffle(CardDatabase.CreateDoorDeck());
            treasureDeck = Shuffle(CardDatabase.CreateTreasureDeck());
            int n = Settings.StartCards;
            foreach (var p in Players)
            {
                DrawTo(p, DeckType.Door, n);
                DrawTo(p, DeckType.Treasure, n);
            }
            CurrentIndex = Rng.Next(Players.Count);
            Log($"{GameSettings.Icon(Settings.Difficulty)} {Settings.Name()} — kazanmak için {WinLevel}. seviyeye ulaş! ({Settings.Describe()})");
            Log($"Oyun başladı! Herkese {n} kapı + {n} hazine kartı dağıtıldı. Zar atıldı, ilk oyuncu: {Current.Name}");
            BeginTurn();
        }

        private List<Card> Shuffle(List<Card> l)
        {
            for (int i = l.Count - 1; i > 0; i--)
            {
                int j = Rng.Next(i + 1);
                (l[i], l[j]) = (l[j], l[i]);
            }
            return l;
        }

        public Card Draw(DeckType t)
        {
            var deck = t == DeckType.Door ? doorDeck : treasureDeck;
            var disc = t == DeckType.Door ? doorDiscard : treasureDiscard;
            if (deck.Count == 0)
            {
                if (disc.Count == 0) return null;
                deck.AddRange(disc);
                disc.Clear();
                Shuffle(deck);
                Log(t == DeckType.Door ? "Kapı destesi bitti, ıskartalar karıştırıldı." : "Hazine destesi bitti, ıskartalar karıştırıldı.");
            }
            var c = deck[^1];
            deck.RemoveAt(deck.Count - 1);
            return c;
        }

        private void DrawTo(Player p, DeckType t, int n)
        {
            for (int i = 0; i < n; i++)
            {
                var c = Draw(t);
                if (c != null) p.Hand.Add(c);
            }
        }

        public void Discard(Card c) => (c.Deck == DeckType.Door ? doorDiscard : treasureDiscard).Add(c);

        // ------------------------------------------------------------ Tur akışı

        private void BeginTurn()
        {
            foreach (var p in Players) p.Dead = false;   // ölüler bir sonraki oyuncunun sırasında canlanır
            var cur = Current;
            Phase = Phase.TurnStart;
            LastDrawn = null;
            Log($"──── Sıra: {cur.Name} (Seviye {cur.Level}) ────");
            if (cur.NeedsRevive)
            {
                cur.NeedsRevive = false;
                int n = Settings.StartCards;
                DrawTo(cur, DeckType.Door, n);
                DrawTo(cur, DeckType.Treasure, n);
                Log($"{cur.Name} yeni bir karakterle döndü ve {n} kapı + {n} hazine çekti.");
            }
        }

        public string KickDoor()
        {
            if (Phase != Phase.TurnStart) return "Kapıyı şimdi tekmeleyemezsin.";
            var c = Draw(DeckType.Door);
            if (c == null) { Phase = Phase.AfterDoor; return "Kapı destesinde kart kalmadı."; }
            LastDrawn = c;
            Log($"{Current.Name} kapıyı tekmeledi: {c.Name} ({Names.KindName(c.Kind)})");
            if (c.Kind == CardKind.Monster)
                StartCombat(c);
            else if (c.Kind == CardKind.Curse)
            {
                ApplyCurse(c, Current);
                Phase = Phase.AfterDoor;
            }
            else
            {
                Current.Hand.Add(c);
                Log($"{c.Name} kartı {Current.Name} oyuncusunun eline geçti.");
                Phase = Phase.AfterDoor;
            }
            return null;
        }

        public string LookForTrouble(Card monster)
        {
            if (Phase != Phase.AfterDoor) return "Bela aramak için kapıyı tekmelemiş ve canavar çıkmamış olmalı.";
            if (monster == null || monster.Kind != CardKind.Monster || !Current.Hand.Contains(monster))
                return "Elinden bir canavar kartı seçmelisin.";
            Current.Hand.Remove(monster);
            LastDrawn = monster;
            Log($"{Current.Name} bela arıyor ve {monster.Name} ile kapışıyor!");
            StartCombat(monster);
            return null;
        }

        public string LootRoom()
        {
            if (Phase != Phase.AfterDoor) return "Odayı şimdi yağmalayamazsın.";
            DrawTo(Current, DeckType.Door, 1);
            Log($"{Current.Name} odayı yağmaladı (kapalı bir kapı kartı çekti).");
            Phase = Phase.TurnEnd;
            return null;
        }

        public string EndTurn()
        {
            if (Phase != Phase.TurnEnd) return "Turunu bitirmeden önce aşamaları tamamlamalısın.";
            if (Current.Hand.Count > Current.HandLimit)
                return $"Elinde en fazla {Current.HandLimit} kart olabilir. Fazlasını oyna ya da seçip 'Bağışla'.";
            CurrentIndex = (CurrentIndex + 1) % Players.Count;
            BeginTurn();
            return null;
        }

        // ------------------------------------------------------------ Savaş

        private void StartCombat(Card m)
        {
            Combat = new Combat { Fighter = Current };
            Combat.Monsters.Add(new MonsterInPlay { Card = m });
            Phase = Phase.Combat;
            Log($"⚔ SAVAŞ! {Current.Name} (güç {Current.BaseStrength}) ⟷ {m.Name} (seviye {m.Level})");
            if (Current.NextCombatPenalty > 0)
            {
                Combat.PlayerBonus -= Current.NextCombatPenalty;
                Log($"Talihsizlik laneti işledi: {Current.Name} bu savaşta -{Current.NextCombatPenalty}.");
                Current.NextCombatPenalty = 0;
            }
        }

        public int PlayerPower()
        {
            var c = Combat;
            if (c == null) return 0;
            int p = c.Fighters.Sum(f => f.BaseStrength) + c.PlayerBonus + c.Rage.Values.Sum();
            int undead = c.Monsters.Count(m => m.Card.Undead);
            if (c.Fighters.Any(f => f.Class == ClassType.Rahip)) p += 3 * undead;
            return p;
        }

        public int MonsterPower(MonsterInPlay m)
        {
            int v = Math.Max(1, m.Card.Level + Settings.MonsterBonus) + m.EnhancerBonus;
            if (m.Card.VsBonus != 0 && Combat != null && Combat.Fighters.Any(f =>
                    (m.Card.VsRace != RaceType.None && f.Race == m.Card.VsRace) ||
                    (m.Card.VsClass != ClassType.None && f.Class == m.Card.VsClass)))
                v += m.Card.VsBonus;
            return v;
        }

        public int MonstersPower() => Combat?.Monsters.Sum(MonsterPower) ?? 0;

        public bool PlayerWinning()
        {
            if (Combat == null) return false;
            int a = PlayerPower(), b = MonstersPower();
            return a > b || (a == b && Combat.Fighters.Any(f => f.Class == ClassType.Barbar));
        }

        public string AskForHelp(Player helper, int share)
        {
            if (Combat == null) return "Şu an savaş yok.";
            if (Combat.Helper != null) return "Zaten bir yardımcın var.";
            if (helper == null || helper == Combat.Fighter || helper.Dead) return "Bu oyuncu yardım edemez.";
            if (PendingHelp != null) return "Zaten cevabı beklenen bir yardım isteğin var.";
            if (!helper.IsAI)
            {
                PendingHelp = new HelpRequest { Fighter = Combat.Fighter, Helper = helper, Share = share };
                Log($"{Combat.Fighter.Name}, {helper.Name} oyuncusundan {share} hazine karşılığında yardım istedi. Cevap bekleniyor...");
                return null;
            }
            bool ok = Ai.WillHelp(this, helper, share);
            if (!ok)
            {
                Log($"{helper.Name} yardım etmeyi reddetti.");
                return $"{helper.Name} yardım etmeyi reddetti.";
            }
            Combat.Helper = helper;
            Combat.HelperShare = share;
            Log($"{helper.Name}, {share} hazine karşılığında savaşa yardıma geldi! (güç +{helper.BaseStrength})");
            return null;
        }

        public string RespondHelp(Player p, bool yes)
        {
            var h = PendingHelp;
            if (h == null || h.Helper != p) return "Sana gelen bir yardım isteği yok.";
            PendingHelp = null;
            if (Combat == null || Combat.Fighter != h.Fighter || Combat.Helper != null) return null;
            if (!yes) { Log($"{p.Name} yardım etmeyi reddetti."); return null; }
            Combat.Helper = p;
            Combat.HelperShare = h.Share;
            Log($"{p.Name}, {h.Share} hazine karşılığında savaşa yardıma geldi! (güç +{p.BaseStrength})");
            return null;
        }

        /// <summary>Zaman aşımlarını denetler (odayı kuran bilgisayarda düzenli çağrılır).</summary>
        public bool Tick()
        {
            if (PendingHelp != null && (DateTime.Now - PendingHelp.Since).TotalSeconds > 45)
            {
                Log($"{PendingHelp.Helper.Name} yardım isteğine cevap vermedi (reddedilmiş sayıldı).");
                PendingHelp = null;
                return true;
            }
            return false;
        }

        /// <summary>Bir insan oyuncu 'Savaşı Bitir'e bastı.</summary>
        public string HumanResolve(Player p)
        {
            var c = Combat;
            if (c == null) return "Şu an savaş yok.";
            if (PendingHelp != null) return "Önce yardım isteğinin cevabı bekleniyor.";
            if (!c.Fighter.IsAI)
            {
                if (p != c.Fighter) return "Savaşı sadece savaşan oyuncu bitirebilir.";
                if (!c.InterferenceDone && InterferenceRound() > 0)
                    return "Rakipler savaşa müdahale etti! Günlüğe bak, durumu değerlendir ve tekrar 'Savaşı Bitir'e bas.";
            }
            else
            {
                if (!c.WaitingHumans) return "Bilgisayar oyuncusu henüz hazırlanıyor.";
                if (p.IsAI || p.Dead) return "Bu savaşı bitiremezsin.";
                Ai.React(this);
            }
            ResolveCombat();
            return null;
        }

        public string UseAbility(Player p, Card card)
        {
            if (Combat == null) return "Sınıf yetenekleri savaşta kullanılır.";
            if (!Combat.Fighters.Contains(p)) return "Sadece savaşan oyuncular yetenek kullanabilir.";
            if (!p.Hand.Contains(card) && !p.Carried.Contains(card)) return "Atılacak kartı elinden veya önünden seçmelisin.";
            if (p.Class == ClassType.Barbar)
            {
                int u = Combat.Rage.GetValueOrDefault(p);
                if (u >= 3) return "Öfke ile en fazla 3 kart atabilirsin.";
                RemoveFromPlayer(p, card);
                Combat.Rage[p] = u + 1;
                Log($"{p.Name} öfkeyle {card.Name} kartını attı: +1 güç!");
                return null;
            }
            if (p.Class == ClassType.Sihirbaz)
            {
                int u = Combat.FleeMagic.GetValueOrDefault(p);
                if (u >= 3) return "Kaçış büyüsü için en fazla 3 kart atabilirsin.";
                RemoveFromPlayer(p, card);
                Combat.FleeMagic[p] = u + 1;
                Log($"{p.Name} {card.Name} kartını yakarak kaçış büyüsü yaptı: kaçmaya +1!");
                return null;
            }
            return "Sınıfının kart atarak kullanılan bir yeteneği yok.";
        }

        /// <summary>Bilgisayar rakiplerinin savaşa müdahale turu (her savaşta bir kez).</summary>
        public int InterferenceRound()
        {
            if (Combat == null || Combat.InterferenceDone) return 0;
            Combat.InterferenceDone = true;
            int n = 0;
            foreach (var o in Players.Where(o => o.IsAI && !o.Dead && !Combat.Fighters.Contains(o)).ToList())
                if (Ai.Interfere(this, o)) n++;
            return n;
        }

        public void ResolveCombat()
        {
            var c = Combat;
            if (c == null) return;
            int pp = PlayerPower(), mp = MonstersPower();

            if (PlayerWinning())
            {
                int levels = c.Monsters.Sum(m => m.Card.LevelsGained);
                int tr = c.Monsters.Sum(m => m.TreasureCount);
                if (c.Helper == null && c.Fighter.Class == ClassType.Ozan) tr++;
                c.Fighter.Level += levels;
                Log($"★ ZAFER! {c.Fighter.Name} tarafı ({pp}) canavarı ({mp}) yendi. +{levels} seviye → Seviye {c.Fighter.Level}");
                if (c.Helper != null && c.Helper.Race == RaceType.Elf && c.Helper.Level < MaxBoughtLevel)
                {
                    c.Helper.Level++;
                    Log($"{c.Helper.Name} bir Elf olduğu için yardım ederek seviye atladı.");
                }
                var loot = new List<Card>();
                for (int i = 0; i < tr; i++)
                {
                    var t = Draw(DeckType.Treasure);
                    if (t != null) loot.Add(t);
                }
                int share = c.Helper != null ? Math.Min(c.HelperShare, loot.Count) : 0;
                if (share > 0) c.Helper.Hand.AddRange(loot.Skip(loot.Count - share));
                c.Fighter.Hand.AddRange(loot.Take(loot.Count - share));
                Log($"{c.Fighter.Name} {loot.Count - share} hazine aldı" + (share > 0 ? $", {c.Helper.Name} {share} hazine aldı." : "."));
                if (c.Fighter.Level >= WinLevel) Winner = c.Fighter;
            }
            else
            {
                Log($"✖ {c.Fighter.Name} tarafı ({pp}) canavarı ({mp}) yenemedi. Kaçma zamanı!");
                foreach (var f in c.Fighters.ToList())
                {
                    foreach (var m in c.Monsters)
                    {
                        if (f.Dead) break;
                        if (c.AutoEscape) { Log($"{f.Name} görünmez olup {m.Card.Name} canavarından sıvıştı."); continue; }
                        if (m.Card.NoPursueLevel >= f.Level) { Log($"{m.Card.Name}, {f.Name} ile uğraşmaya tenezzül etmedi."); continue; }
                        int roll = Rng.Next(1, 7);
                        int bonus = f.FleeBonusTotal + m.Card.FleeModifier + c.FleeMagic.GetValueOrDefault(f);
                        bool esc = roll + bonus >= Settings.EscapeTarget;
                        DiceRolled?.Invoke(f, roll, roll + bonus, esc);
                        Log($"🎲 {f.Name} zar attı: {roll}{(bonus != 0 ? $" {bonus:+0;-0} = {roll + bonus}" : "")} → {(esc ? "KAÇTI!" : "YAKALANDI!")} ({m.Card.Name})");
                        if (!esc)
                        {
                            Log($"Kötü Şey: {Names.BadText(m.Card.Bad, m.Card.BadAmount)}");
                            ApplyBad(m.Card.Bad, m.Card.BadAmount, f, m.Card.Name);
                        }
                    }
                }
            }

            foreach (var m in c.Monsters)
            {
                Discard(m.Card);
                foreach (var e in m.Enhancers) Discard(e);
            }
            foreach (var u in c.UsedCards) Discard(u);
            Combat = null;
            PendingHelp = null;

            if (Winner != null)
            {
                Phase = Phase.GameOver;
                Log($"🏆 {Winner.Name} {WinLevel}. seviyeye ulaştı ve OYUNU KAZANDI!");
            }
            else Phase = Phase.TurnEnd;
        }

        // ------------------------------------------------------------ Kart oynama

        public string Play(Player p, Card c, Player target = null, Card extra = null, MonsterInPlay onMonster = null)
        {
            if (Phase == Phase.GameOver) return "Oyun bitti.";
            if (!p.Hand.Contains(c)) return "Bu kart elinde değil.";
            if (p.Dead) return "Ölüler kart oynayamaz.";
            bool myTurn = p == Current;
            bool inCombat = Phase == Phase.Combat;

            switch (c.Kind)
            {
                case CardKind.Race:
                    if (!myTurn) return "Irk kartını sadece kendi sıranda oynayabilirsin.";
                    p.Hand.Remove(c);
                    if (p.RaceCard != null) Discard(p.RaceCard);
                    p.RaceCard = c;
                    Log($"{p.Name} artık bir {c.Name}!");
                    FixBigItems(p);
                    return null;

                case CardKind.Class:
                    if (!myTurn) return "Sınıf kartını sadece kendi sıranda oynayabilirsin.";
                    p.Hand.Remove(c);
                    if (p.ClassCard != null) Discard(p.ClassCard);
                    p.ClassCard = c;
                    Log($"{p.Name} artık bir {c.Name}!");
                    return null;

                case CardKind.Item:
                    if (!myTurn) return "Eşya kartlarını sadece kendi sıranda oynayabilirsin.";
                    if (inCombat) return "Savaş sırasında eşya oynayamazsın.";
                    if (c.Big && p.BigCount >= p.MaxBig) return "Zaten bir Büyük eşya taşıyorsun (sadece Cüceler fazlasını taşıyabilir).";
                    p.Hand.Remove(c);
                    p.Carried.Add(c);
                    if (p.CanUse(c) && p.SlotFree(c)) { p.Equipped.Add(c); Log($"{p.Name} {c.Name} kuşandı."); }
                    else Log($"{p.Name} {c.Name} eşyasını taşıyor (kuşanamadı).");
                    return null;

                case CardKind.OneShot:
                    if (!inCombat) return "Tek seferlik kartlar savaşta kullanılır (istersen satabilirsin).";
                    p.Hand.Remove(c);
                    Combat.UsedCards.Add(c);
                    if (c.AutoEscape) { Combat.AutoEscape = true; Log($"{p.Name} {c.Name} kullandı: savaş kaybedilirse otomatik kaçış!"); }
                    else { Combat.PlayerBonus += c.Bonus; Log($"{p.Name} {c.Name} kullandı: oyuncu tarafına +{c.Bonus}."); }
                    return null;

                case CardKind.Enhancer:
                    if (!inCombat) return "Canavar geliştiriciler sadece savaşta oynanır.";
                    var m = onMonster ?? Combat.Monsters[^1];
                    p.Hand.Remove(c);
                    m.Enhancers.Add(c);
                    Log($"{p.Name}, {m.Card.Name} üzerine {c.Name} oynadı ({c.Bonus:+0;-0} güç, {c.TreasureMod:+0;-0} hazine).");
                    return null;

                case CardKind.WanderingMonster:
                    if (!inCombat) return "Bu kart sadece bir savaş sırasında oynanır.";
                    if (extra == null || extra.Kind != CardKind.Monster || !p.Hand.Contains(extra))
                        return "Savaşa eklemek için elinde bir canavar olmalı.";
                    p.Hand.Remove(c);
                    p.Hand.Remove(extra);
                    Discard(c);
                    Combat.Monsters.Add(new MonsterInPlay { Card = extra });
                    Log($"{p.Name} savaşa bir canavar daha gönderdi: {extra.Name} (seviye {extra.Level})!");
                    return null;

                case CardKind.Monster:
                    if (Phase == Phase.AfterDoor && myTurn) return LookForTrouble(c);
                    if (inCombat && c.Undead && Combat.Monsters.Any(x => x.Card.Undead))
                    {
                        p.Hand.Remove(c);
                        Combat.Monsters.Add(new MonsterInPlay { Card = c });
                        Log($"Yaşayan ölüler birbirine yardım eder! {p.Name} savaşa {c.Name} ekledi.");
                        return null;
                    }
                    return "Bu canavarı şimdi oynayamazsın (Bela Ara aşamasında veya 'Kalabalık Zindan' ile oynanır).";

                case CardKind.Curse:
                    target ??= p;
                    p.Hand.Remove(c);
                    Log($"{p.Name}, {target.Name} üzerine '{c.Name}' lanetini oynadı!");
                    ApplyCurse(c, target);
                    return null;

                case CardKind.LevelUp:
                    target ??= p;
                    if (target.Dead) return "Ölü oyuncular seviye atlayamaz.";
                    if (target.Level >= MaxBoughtLevel) return $"Kartla {WinLevel}. seviyeye çıkılamaz; son seviye canavar öldürerek alınır.";
                    p.Hand.Remove(c);
                    Discard(c);
                    target.Level++;
                    Log($"{p.Name} '{c.Name}' oynadı: {target.Name} seviye {target.Level} oldu.");
                    return null;
            }
            return "Bilinmeyen kart.";
        }

        public string Sell(Player p, List<Card> cards)
        {
            if (p != Current) return "Sadece kendi sıranda eşya satabilirsin.";
            if (Phase == Phase.Combat) return "Savaş sırasında eşya satamazsın.";
            if (Phase == Phase.GameOver) return "Oyun bitti.";
            if (cards.Count == 0) return "Satmak için kart seç.";
            if (cards.Any(x => !p.Hand.Contains(x) && !p.Carried.Contains(x))) return "Sadece kendi kartlarını satabilirsin.";
            if (cards.Any(x => x.Gold <= 0)) return "Sadece altın değeri olan hazineleri satabilirsin.";
            int total = cards.Sum(x => x.Gold);
            if (p.Race == RaceType.Goblin) total = total * 3 / 2;
            foreach (var x in cards) RemoveFromPlayer(p, x);
            p.Gold += total;
            int old = p.Level;
            // Kesedeki her 1000 altın 1 seviye; son seviye satışla alınamaz, artan altın kesede kalır
            while (p.Gold >= 1000 && p.Level < MaxBoughtLevel)
            {
                p.Gold -= 1000;
                p.Level++;
            }
            Log($"{p.Name} {cards.Count} eşyayı {total} altına sattı" +
                (p.Level > old ? $" ve {p.Level - old} seviye atladı → Seviye {p.Level}." : ".") +
                $" Kesede {p.Gold} altın var.");
            return null;
        }

        /// <summary>Oyuncu seçtiği kartları atar (ıskartaya çıkarır). Savaşan oyuncu savaş bitene kadar atamaz.</summary>
        public string DiscardCards(Player p, List<Card> cards)
        {
            if (Phase == Phase.GameOver) return "Oyun bitti.";
            if (p.Dead) return "Ölüler kart atamaz.";
            if (Combat != null && Combat.Fighters.Contains(p)) return "Savaşırken kart atamazsın; önce savaşı bitir.";
            if (cards.Count == 0) return "Atmak için kart seç.";
            if (cards.Any(x => !p.Hand.Contains(x) && !p.Carried.Contains(x))) return "Sadece kendi kartlarını atabilirsin.";
            foreach (var x in cards) RemoveFromPlayer(p, x);
            Log($"🗑 {p.Name} {cards.Count} kartı attı: {string.Join(", ", cards.Select(x => x.Name))}");
            return null;
        }

        public string ToggleEquip(Player p, Card c)
        {
            if (Phase == Phase.Combat) return "Savaş sırasında eşya değiştiremezsin.";
            if (!p.Carried.Contains(c)) return "Bu eşya önünde değil.";
            if (p.Equipped.Remove(c)) { Log($"{p.Name} {c.Name} eşyasını çıkardı."); return null; }
            if (!p.CanUse(c)) return "Bu eşyayı ırkın/sınıfın yüzünden kullanamazsın.";
            if (!p.SlotFree(c)) return $"{Names.SlotName(c.Slot)} yuvan dolu. Önce diğer eşyayı çıkar.";
            p.Equipped.Add(c);
            Log($"{p.Name} {c.Name} kuşandı.");
            return null;
        }

        public string Donate(Player p, List<Card> cards)
        {
            if (p != Current) return "Sadece kendi sıranda bağış yapabilirsin.";
            if (Phase == Phase.Combat) return "Savaş sırasında bağış yapılmaz.";
            if (cards.Count == 0 || cards.Any(x => !p.Hand.Contains(x))) return "Elinden bağışlanacak kartları seç.";
            var others = Players.Where(o => o != p && !o.Dead).ToList();
            int min = others.Count == 0 ? int.MaxValue : others.Min(o => o.Level);
            foreach (var x in cards) p.Hand.Remove(x);
            if (p.Level <= min)
            {
                foreach (var x in cards) Discard(x);
                Log($"{p.Name} en düşük seviyeli oyuncu olduğu için {cards.Count} kartı ıskartaya çıkardı.");
            }
            else
            {
                var lows = others.Where(o => o.Level == min).ToList();
                for (int i = 0; i < cards.Count; i++) lows[i % lows.Count].Hand.Add(cards[i]);
                Log($"{p.Name} {cards.Count} kartı bağışladı → {string.Join(", ", lows.Select(o => o.Name))}");
            }
            return null;
        }

        // ------------------------------------------------------------ Lanetler / Kötü Şeyler

        private void ApplyCurse(Card c, Player t)
        {
            Log($"Lanet '{c.Name}' → {t.Name}: {Names.BadText(c.Bad, c.BadAmount)}");
            ApplyBad(c.Bad, c.BadAmount, t, c.Name);
            Discard(c);
        }

        public void ApplyBad(BadType b, int n, Player t, string src)
        {
            bool hit = true;
            switch (b)
            {
                case BadType.LoseLevels:
                    int old = t.Level;
                    t.Level = Math.Max(1, t.Level - n);
                    hit = old != t.Level;
                    if (hit) Log($"{t.Name} {old - t.Level} seviye kaybetti → Seviye {t.Level}");
                    break;
                case BadType.LoseHead: hit = LoseSlot(t, Slot.Head); break;
                case BadType.LoseArmor: hit = LoseSlot(t, Slot.Armor); break;
                case BadType.LoseFeet: hit = LoseSlot(t, Slot.Feet); break;
                case BadType.LoseSmallItem:
                    hit = LoseItem(t, t.Carried.Where(x => !x.Big).OrderBy(x => x.Bonus + x.FleeBonus).ThenBy(x => x.Gold).FirstOrDefault());
                    break;
                case BadType.LoseBestItem:
                    hit = LoseItem(t, t.Equipped.OrderByDescending(x => x.Bonus).ThenByDescending(x => x.Gold).FirstOrDefault());
                    break;
                case BadType.LoseAllItems:
                    var all = t.Equipped.ToList();
                    hit = all.Count > 0;
                    foreach (var x in all) LoseItem(t, x);
                    break;
                case BadType.LoseClass:
                    hit = t.ClassCard != null;
                    if (hit) { Log($"{t.Name} artık {t.ClassCard.Name} değil."); Discard(t.ClassCard); t.ClassCard = null; }
                    break;
                case BadType.LoseRace:
                    hit = t.RaceCard != null;
                    if (hit) { Log($"{t.Name} artık {t.RaceCard.Name} değil, sıradan bir İnsan."); Discard(t.RaceCard); t.RaceCard = null; FixBigItems(t); }
                    break;
                case BadType.DiscardHand:
                    hit = t.Hand.Count > 0;
                    foreach (var x in t.Hand) Discard(x);
                    if (hit) Log($"{t.Name} elindeki {t.Hand.Count} kartı kaybetti.");
                    t.Hand.Clear();
                    break;
                case BadType.LoseHandCards:
                    hit = t.Hand.Count > 0;
                    for (int i = 0; i < n && t.Hand.Count > 0; i++)
                    {
                        var x = t.Hand[Rng.Next(t.Hand.Count)];
                        t.Hand.Remove(x);
                        Discard(x);
                        Log($"{t.Name} elinden {x.Name} kartını kaybetti.");
                    }
                    break;
                case BadType.Death:
                    KillPlayer(t);
                    break;
                case BadType.NextCombatPenalty:
                    if (Combat != null && Combat.Fighters.Contains(t))
                    {
                        Combat.PlayerBonus -= n;
                        Log($"{t.Name} bu savaşta -{n} güç cezası aldı.");
                    }
                    else
                    {
                        t.NextCombatPenalty += n;
                        Log($"{t.Name} bir sonraki savaşında -{n} güç cezası alacak.");
                    }
                    break;
                default: hit = false; break;
            }
            if (!hit) Log($"'{src}' {t.Name} üzerinde etkisiz kaldı.");
        }

        private bool LoseSlot(Player t, Slot s) =>
            LoseItem(t, t.Equipped.Where(x => x.Slot == s).OrderBy(x => x.Bonus).FirstOrDefault());

        private bool LoseItem(Player t, Card item)
        {
            if (item == null) return false;
            t.Carried.Remove(item);
            t.Equipped.Remove(item);
            Discard(item);
            Log($"{t.Name} {item.Name} eşyasını kaybetti.");
            return true;
        }

        private void RemoveFromPlayer(Player p, Card c)
        {
            if (!p.Hand.Remove(c))
            {
                p.Carried.Remove(c);
                p.Equipped.Remove(c);
            }
            Discard(c);
        }

        /// <summary>Cüce ırkını kaybeden oyuncunun fazla Büyük eşyaları başkasına geçer.</summary>
        private void FixBigItems(Player t)
        {
            while (t.BigCount > t.MaxBig)
            {
                var b = t.Carried.Where(x => x.Big).OrderBy(x => x.Gold).First();
                t.Carried.Remove(b);
                t.Equipped.Remove(b);
                var other = Players.Where(o => o != t && !o.Dead && o.BigCount < o.MaxBig).OrderBy(o => o.Level).FirstOrDefault();
                if (other != null)
                {
                    other.Carried.Add(b);
                    if (other.CanUse(b) && other.SlotFree(b)) other.Equipped.Add(b);
                    Log($"{t.Name} fazla Büyük eşyası {b.Name} kartını {other.Name} oyuncusuna vermek zorunda kaldı.");
                }
                else
                {
                    Discard(b);
                    Log($"{t.Name} fazla Büyük eşyası {b.Name} kartını ıskartaya çıkardı.");
                }
            }
        }

        private void KillPlayer(Player t)
        {
            Log($"☠ {t.Name} ÖLDÜ! Irkı, sınıfı ve seviyesi dışında her şeyini kaybediyor.");
            var pool = new List<Card>(t.Hand);
            pool.AddRange(t.Carried);
            t.Hand.Clear();
            t.Carried.Clear();
            t.Equipped.Clear();
            t.Dead = true;
            t.NeedsRevive = true;
            t.Gold = 0;
            foreach (var o in Players.Where(o => o != t && !o.Dead).OrderByDescending(o => o.Level).ThenBy(_ => Rng.Next()).ToList())
            {
                if (pool.Count == 0) break;
                var card = pool[Rng.Next(pool.Count)];
                pool.Remove(card);
                o.Hand.Add(card);
                Log($"{o.Name} cesetten bir kart yağmaladı.");
            }
            foreach (var r in pool) Discard(r);
        }
    }
}
