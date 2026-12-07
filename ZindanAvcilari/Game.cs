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

        /// <summary>İngilizce belirsiz tanımlık: "an Elf", "a Dwarf".</summary>
        private static string A(string w) => (w.Length > 0 && "AEIOU".Contains(char.ToUpperInvariant(w[0])) ? "an " : "a ") + w;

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
            Log(L.B($"{GameSettings.Icon(Settings.Difficulty)} {Settings.Name(false)} — kazanmak için {WinLevel}. seviyeye ulaş! ({Settings.Describe(false)})", $"{GameSettings.Icon(Settings.Difficulty)} {Settings.Name(true)} — reach level {WinLevel} to win! ({Settings.Describe(true)})"));
            Log(L.B($"Oyun başladı! Herkese {n} kapı + {n} hazine kartı dağıtıldı. Zar atıldı, ilk oyuncu: {Current.Name}", $"Game started! Everyone got {n} door + {n} treasure cards. The dice picked the first player: {Current.Name}"));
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
                Log(t == DeckType.Door ? L.B("Kapı destesi bitti, ıskartalar karıştırıldı.", "The door deck ran out; the discards were reshuffled.") : L.B("Hazine destesi bitti, ıskartalar karıştırıldı.", "The treasure deck ran out; the discards were reshuffled."));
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
            Log(L.B($"──── Sıra: {cur.Name} (Seviye {cur.Level}) ────", $"──── Turn: {cur.Name} (Level {cur.Level}) ────"));
            if (cur.NeedsRevive)
            {
                cur.NeedsRevive = false;
                int n = Settings.StartCards;
                DrawTo(cur, DeckType.Door, n);
                DrawTo(cur, DeckType.Treasure, n);
                Log(L.B($"{cur.Name} yeni bir karakterle döndü ve {n} kapı + {n} hazine çekti.", $"{cur.Name} returns with a new character and draws {n} door + {n} treasure."));
            }
        }

        public string KickDoor()
        {
            if (Phase != Phase.TurnStart) return L.B("Kapıyı şimdi tekmeleyemezsin.", "You can't kick the door now.");
            var c = Draw(DeckType.Door);
            if (c == null) { Phase = Phase.AfterDoor; return L.B("Kapı destesinde kart kalmadı.", "The door deck is empty."); }
            LastDrawn = c;
            Log(L.B($"{Current.Name} kapıyı tekmeledi: {c.Name} ({Names.KindName(c.Kind, false)})", $"{Current.Name} kicks open the door: {c.NameEn} ({Names.KindName(c.Kind, true)})"));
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
                Log(L.B($"{c.Name} kartı {Current.Name} oyuncusunun eline geçti.", $"{c.NameEn} goes to {Current.Name}'s hand."));
                Phase = Phase.AfterDoor;
            }
            return null;
        }

        public string LookForTrouble(Card monster)
        {
            if (Phase != Phase.AfterDoor) return L.B("Bela aramak için kapıyı tekmelemiş ve canavar çıkmamış olmalı.", "You can only look for trouble after kicking the door and finding no monster.");
            if (monster == null || monster.Kind != CardKind.Monster || !Current.Hand.Contains(monster))
                return L.B("Elinden bir canavar kartı seçmelisin.", "Pick a monster card from your hand.");
            Current.Hand.Remove(monster);
            LastDrawn = monster;
            Log(L.B($"{Current.Name} bela arıyor ve {monster.Name} ile kapışıyor!", $"{Current.Name} looks for trouble and takes on {monster.NameEn}!"));
            StartCombat(monster);
            return null;
        }

        public string LootRoom()
        {
            if (Phase != Phase.AfterDoor) return L.B("Odayı şimdi yağmalayamazsın.", "You can't loot the room now.");
            DrawTo(Current, DeckType.Door, 1);
            Log(L.B($"{Current.Name} odayı yağmaladı (kapalı bir kapı kartı çekti).", $"{Current.Name} loots the room (draws a face-down door card)."));
            Phase = Phase.TurnEnd;
            return null;
        }

        public string EndTurn()
        {
            if (Phase != Phase.TurnEnd) return L.B("Turunu bitirmeden önce aşamaları tamamlamalısın.", "Finish the turn phases before ending your turn.");
            if (Current.Hand.Count > Current.HandLimit)
                return L.B($"Elinde en fazla {Current.HandLimit} kart olabilir. Fazlasını oyna ya da seçip 'Bağışla'.", $"You can hold at most {Current.HandLimit} cards. Play the extras or select them and 'Donate'.");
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
            Log(L.B($"⚔ SAVAŞ! {Current.Name} (güç {Current.BaseStrength}) ⟷ {m.Name} (seviye {m.Level})", $"⚔ COMBAT! {Current.Name} (strength {Current.BaseStrength}) ⟷ {m.NameEn} (level {m.Level})"));
            if (Current.NextCombatPenalty > 0)
            {
                Combat.PlayerBonus -= Current.NextCombatPenalty;
                Log(L.B($"Talihsizlik laneti işledi: {Current.Name} bu savaşta -{Current.NextCombatPenalty}.", $"The Bad Luck curse strikes: {Current.Name} gets -{Current.NextCombatPenalty} in this fight."));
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
            if (Combat == null) return L.B("Şu an savaş yok.", "There is no combat right now.");
            if (Combat.Helper != null) return L.B("Zaten bir yardımcın var.", "You already have a helper.");
            if (helper == null || helper == Combat.Fighter || helper.Dead) return L.B("Bu oyuncu yardım edemez.", "That player can't help.");
            if (PendingHelp != null) return L.B("Zaten cevabı beklenen bir yardım isteğin var.", "You already have a help request waiting for an answer.");
            if (!helper.IsAI)
            {
                PendingHelp = new HelpRequest { Fighter = Combat.Fighter, Helper = helper, Share = share };
                Log(L.B($"{Combat.Fighter.Name}, {helper.Name} oyuncusundan {share} hazine karşılığında yardım istedi. Cevap bekleniyor...", $"{Combat.Fighter.Name} asks {helper.Name} for help in exchange for {share} treasure. Waiting for an answer..."));
                return null;
            }
            bool ok = Ai.WillHelp(this, helper, share);
            if (!ok)
            {
                Log(L.B($"{helper.Name} yardım etmeyi reddetti.", $"{helper.Name} refuses to help."));
                return L.B($"{helper.Name} yardım etmeyi reddetti.", $"{helper.Name} refuses to help.");
            }
            Combat.Helper = helper;
            Combat.HelperShare = share;
            Log(L.B($"{helper.Name}, {share} hazine karşılığında savaşa yardıma geldi! (güç +{helper.BaseStrength})", $"{helper.Name} joins the fight for {share} treasure! (strength +{helper.BaseStrength})"));
            return null;
        }

        public string RespondHelp(Player p, bool yes)
        {
            var h = PendingHelp;
            if (h == null || h.Helper != p) return L.B("Sana gelen bir yardım isteği yok.", "Nobody has asked you for help.");
            PendingHelp = null;
            if (Combat == null || Combat.Fighter != h.Fighter || Combat.Helper != null) return null;
            if (!yes) { Log(L.B($"{p.Name} yardım etmeyi reddetti.", $"{p.Name} refuses to help.")); return null; }
            Combat.Helper = p;
            Combat.HelperShare = h.Share;
            Log(L.B($"{p.Name}, {h.Share} hazine karşılığında savaşa yardıma geldi! (güç +{p.BaseStrength})", $"{p.Name} joins the fight for {h.Share} treasure! (strength +{p.BaseStrength})"));
            return null;
        }

        /// <summary>Zaman aşımlarını denetler (odayı kuran bilgisayarda düzenli çağrılır).</summary>
        public bool Tick()
        {
            if (PendingHelp != null && (DateTime.Now - PendingHelp.Since).TotalSeconds > 45)
            {
                Log(L.B($"{PendingHelp.Helper.Name} yardım isteğine cevap vermedi (reddedilmiş sayıldı).", $"{PendingHelp.Helper.Name} didn't answer the help request (counted as a refusal)."));
                PendingHelp = null;
                return true;
            }
            return false;
        }

        /// <summary>Bir insan oyuncu 'Savaşı Bitir'e bastı.</summary>
        public string HumanResolve(Player p)
        {
            var c = Combat;
            if (c == null) return L.B("Şu an savaş yok.", "There is no combat right now.");
            if (PendingHelp != null) return L.B("Önce yardım isteğinin cevabı bekleniyor.", "Waiting for the answer to the help request first.");
            if (!c.Fighter.IsAI)
            {
                if (p != c.Fighter) return L.B("Savaşı sadece savaşan oyuncu bitirebilir.", "Only the fighting player can resolve the combat.");
                if (!c.InterferenceDone && InterferenceRound() > 0)
                    return L.B("Rakipler savaşa müdahale etti! Günlüğe bak, durumu değerlendir ve tekrar 'Savaşı Bitir'e bas.", "Your rivals interfered with the fight! Check the log, rethink, and press 'Resolve Combat' again.");
            }
            else
            {
                if (!c.WaitingHumans) return L.B("Bilgisayar oyuncusu henüz hazırlanıyor.", "The computer player is still getting ready.");
                if (p.IsAI || p.Dead) return L.B("Bu savaşı bitiremezsin.", "You can't resolve this combat.");
                Ai.React(this);
            }
            ResolveCombat();
            return null;
        }

        public string UseAbility(Player p, Card card)
        {
            if (Combat == null) return L.B("Sınıf yetenekleri savaşta kullanılır.", "Class abilities are used in combat.");
            if (!Combat.Fighters.Contains(p)) return L.B("Sadece savaşan oyuncular yetenek kullanabilir.", "Only fighting players can use abilities.");
            if (!p.Hand.Contains(card) && !p.Carried.Contains(card)) return L.B("Atılacak kartı elinden veya önünden seçmelisin.", "Pick the card to discard from your hand or your table.");
            if (p.Class == ClassType.Barbar)
            {
                int u = Combat.Rage.GetValueOrDefault(p);
                if (u >= 3) return L.B("Öfke ile en fazla 3 kart atabilirsin.", "You can discard at most 3 cards for Rage.");
                RemoveFromPlayer(p, card);
                Combat.Rage[p] = u + 1;
                Log(L.B($"{p.Name} öfkeyle {card.Name} kartını attı: +1 güç!", $"{p.Name} furiously discards {card.NameEn}: +1 strength!"));
                return null;
            }
            if (p.Class == ClassType.Sihirbaz)
            {
                int u = Combat.FleeMagic.GetValueOrDefault(p);
                if (u >= 3) return L.B("Kaçış büyüsü için en fazla 3 kart atabilirsin.", "You can discard at most 3 cards for the Escape Spell.");
                RemoveFromPlayer(p, card);
                Combat.FleeMagic[p] = u + 1;
                Log(L.B($"{p.Name} {card.Name} kartını yakarak kaçış büyüsü yaptı: kaçmaya +1!", $"{p.Name} burns {card.NameEn} to cast an escape spell: +1 to escape!"));
                return null;
            }
            return L.B("Sınıfının kart atarak kullanılan bir yeteneği yok.", "Your class has no discard ability.");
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
                Log(L.B($"★ ZAFER! {c.Fighter.Name} tarafı ({pp}) canavarı ({mp}) yendi. +{levels} seviye → Seviye {c.Fighter.Level}", $"★ VICTORY! {c.Fighter.Name}'s side ({pp}) beats the monster ({mp}). +{levels} level → Level {c.Fighter.Level}"));
                if (c.Helper != null && c.Helper.Race == RaceType.Elf && c.Helper.Level < MaxBoughtLevel)
                {
                    c.Helper.Level++;
                    Log(L.B($"{c.Helper.Name} bir Elf olduğu için yardım ederek seviye atladı.", $"{c.Helper.Name} is an Elf and goes up a level for helping."));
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
                Log(L.B($"{c.Fighter.Name} {loot.Count - share} hazine aldı" + (share > 0 ? $", {c.Helper.Name} {share} hazine aldı." : "."),
                        $"{c.Fighter.Name} takes {loot.Count - share} treasure" + (share > 0 ? $", {c.Helper.Name} takes {share}." : ".")));
                if (c.Fighter.Level >= WinLevel) Winner = c.Fighter;
            }
            else
            {
                Log(L.B($"✖ {c.Fighter.Name} tarafı ({pp}) canavarı ({mp}) yenemedi. Kaçma zamanı!", $"✖ {c.Fighter.Name}'s side ({pp}) can't beat the monster ({mp}). Time to run!"));
                foreach (var f in c.Fighters.ToList())
                {
                    foreach (var m in c.Monsters)
                    {
                        if (f.Dead) break;
                        if (c.AutoEscape) { Log(L.B($"{f.Name} görünmez olup {m.Card.Name} canavarından sıvıştı.", $"{f.Name} turns invisible and slips away from {m.Card.NameEn}.")); continue; }
                        if (m.Card.NoPursueLevel >= f.Level) { Log(L.B($"{m.Card.Name}, {f.Name} ile uğraşmaya tenezzül etmedi.", $"{m.Card.NameEn} can't be bothered with {f.Name}.")); continue; }
                        int roll = Rng.Next(1, 7);
                        int bonus = f.FleeBonusTotal + m.Card.FleeModifier + c.FleeMagic.GetValueOrDefault(f);
                        bool esc = roll + bonus >= Settings.EscapeTarget;
                        DiceRolled?.Invoke(f, roll, roll + bonus, esc);
                        Log(L.B($"🎲 {f.Name} zar attı: {roll}{(bonus != 0 ? $" {bonus:+0;-0} = {roll + bonus}" : "")} → {(esc ? "KAÇTI!" : "YAKALANDI!")} ({m.Card.Name})", $"🎲 {f.Name} rolls: {roll}{(bonus != 0 ? $" {bonus:+0;-0} = {roll + bonus}" : "")} → {(esc ? "ESCAPED!" : "CAUGHT!")} ({m.Card.NameEn})"));
                        if (!esc)
                        {
                            Log(L.B($"Kötü Şey: {Names.BadText(m.Card.Bad, m.Card.BadAmount, false)}", $"Bad Stuff: {Names.BadText(m.Card.Bad, m.Card.BadAmount, true)}"));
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
                Log(L.B($"🏆 {Winner.Name} {WinLevel}. seviyeye ulaştı ve OYUNU KAZANDI!", $"🏆 {Winner.Name} reached level {WinLevel} and WON THE GAME!"));
            }
            else Phase = Phase.TurnEnd;
        }

        // ------------------------------------------------------------ Kart oynama

        public string Play(Player p, Card c, Player target = null, Card extra = null, MonsterInPlay onMonster = null)
        {
            if (Phase == Phase.GameOver) return L.B("Oyun bitti.", "The game is over.");
            if (!p.Hand.Contains(c)) return L.B("Bu kart elinde değil.", "That card isn't in your hand.");
            if (p.Dead) return L.B("Ölüler kart oynayamaz.", "The dead can't play cards.");
            bool myTurn = p == Current;
            bool inCombat = Phase == Phase.Combat;

            switch (c.Kind)
            {
                case CardKind.Race:
                    if (!myTurn) return L.B("Irk kartını sadece kendi sıranda oynayabilirsin.", "You can only play a race card on your turn.");
                    p.Hand.Remove(c);
                    if (p.RaceCard != null) Discard(p.RaceCard);
                    p.RaceCard = c;
                    Log(L.B($"{p.Name} artık bir {c.Name}!", $"{p.Name} is now {A(c.NameEn)}!"));
                    FixBigItems(p);
                    return null;

                case CardKind.Class:
                    if (!myTurn) return L.B("Sınıf kartını sadece kendi sıranda oynayabilirsin.", "You can only play a class card on your turn.");
                    p.Hand.Remove(c);
                    if (p.ClassCard != null) Discard(p.ClassCard);
                    p.ClassCard = c;
                    Log(L.B($"{p.Name} artık bir {c.Name}!", $"{p.Name} is now {A(c.NameEn)}!"));
                    return null;

                case CardKind.Item:
                    if (!myTurn) return L.B("Eşya kartlarını sadece kendi sıranda oynayabilirsin.", "You can only play items on your turn.");
                    if (inCombat) return L.B("Savaş sırasında eşya oynayamazsın.", "You can't play items during combat.");
                    if (c.Big && p.BigCount >= p.MaxBig) return L.B("Zaten bir Büyük eşya taşıyorsun (sadece Cüceler fazlasını taşıyabilir).", "You're already carrying a Big item (only Dwarves can carry more).");
                    p.Hand.Remove(c);
                    p.Carried.Add(c);
                    if (p.CanUse(c) && p.SlotFree(c)) { p.Equipped.Add(c); Log(L.B($"{p.Name} {c.Name} kuşandı.", $"{p.Name} equips {c.NameEn}.")); }
                    else Log(L.B($"{p.Name} {c.Name} eşyasını taşıyor (kuşanamadı).", $"{p.Name} carries {c.NameEn} (can't equip it)."));
                    return null;

                case CardKind.OneShot:
                    if (!inCombat) return L.B("Tek seferlik kartlar savaşta kullanılır (istersen satabilirsin).", "One-shot cards are used in combat (you can sell them instead).");
                    p.Hand.Remove(c);
                    Combat.UsedCards.Add(c);
                    if (c.AutoEscape) { Combat.AutoEscape = true; Log(L.B($"{p.Name} {c.Name} kullandı: savaş kaybedilirse otomatik kaçış!", $"{p.Name} uses {c.NameEn}: automatic escape if the fight is lost!")); }
                    else { Combat.PlayerBonus += c.Bonus; Log(L.B($"{p.Name} {c.Name} kullandı: oyuncu tarafına +{c.Bonus}.", $"{p.Name} uses {c.NameEn}: +{c.Bonus} to the players' side.")); }
                    return null;

                case CardKind.Enhancer:
                    if (!inCombat) return L.B("Canavar geliştiriciler sadece savaşta oynanır.", "Monster enhancers can only be played in combat.");
                    var m = onMonster ?? Combat.Monsters[^1];
                    p.Hand.Remove(c);
                    m.Enhancers.Add(c);
                    Log(L.B($"{p.Name}, {m.Card.Name} üzerine {c.Name} oynadı ({c.Bonus:+0;-0} güç, {c.TreasureMod:+0;-0} hazine).", $"{p.Name} plays {c.NameEn} on {m.Card.NameEn} ({c.Bonus:+0;-0} strength, {c.TreasureMod:+0;-0} treasure)."));
                    return null;

                case CardKind.WanderingMonster:
                    if (!inCombat) return L.B("Bu kart sadece bir savaş sırasında oynanır.", "This card can only be played during combat.");
                    if (extra == null || extra.Kind != CardKind.Monster || !p.Hand.Contains(extra))
                        return L.B("Savaşa eklemek için elinde bir canavar olmalı.", "You need a monster in your hand to add to the fight.");
                    p.Hand.Remove(c);
                    p.Hand.Remove(extra);
                    Discard(c);
                    Combat.Monsters.Add(new MonsterInPlay { Card = extra });
                    Log(L.B($"{p.Name} savaşa bir canavar daha gönderdi: {extra.Name} (seviye {extra.Level})!", $"{p.Name} sends another monster into the fight: {extra.NameEn} (level {extra.Level})!"));
                    return null;

                case CardKind.Monster:
                    if (Phase == Phase.AfterDoor && myTurn) return LookForTrouble(c);
                    if (inCombat && c.Undead && Combat.Monsters.Any(x => x.Card.Undead))
                    {
                        p.Hand.Remove(c);
                        Combat.Monsters.Add(new MonsterInPlay { Card = c });
                        Log(L.B($"Yaşayan ölüler birbirine yardım eder! {p.Name} savaşa {c.Name} ekledi.", $"The undead stick together! {p.Name} adds {c.NameEn} to the fight."));
                        return null;
                    }
                    return L.B("Bu canavarı şimdi oynayamazsın (Bela Ara aşamasında veya 'Kalabalık Zindan' ile oynanır).", "You can't play this monster now (play it when Looking for Trouble or with 'Crowded Dungeon').");

                case CardKind.Curse:
                    target ??= p;
                    p.Hand.Remove(c);
                    Log(L.B($"{p.Name}, {target.Name} üzerine '{c.Name}' lanetini oynadı!", $"{p.Name} casts the '{c.NameEn}' curse on {target.Name}!"));
                    ApplyCurse(c, target);
                    return null;

                case CardKind.LevelUp:
                    target ??= p;
                    if (target.Dead) return L.B("Ölü oyuncular seviye atlayamaz.", "Dead players can't go up a level.");
                    if (target.Level >= MaxBoughtLevel) return L.B($"Kartla {WinLevel}. seviyeye çıkılamaz; son seviye canavar öldürerek alınır.", $"You can't reach level {WinLevel} with a card; the winning level must come from killing a monster.");
                    p.Hand.Remove(c);
                    Discard(c);
                    target.Level++;
                    Log(L.B($"{p.Name} '{c.Name}' oynadı: {target.Name} seviye {target.Level} oldu.", $"{p.Name} plays '{c.NameEn}': {target.Name} is now level {target.Level}."));
                    return null;
            }
            return L.B("Bilinmeyen kart.", "Unknown card.");
        }

        public string Sell(Player p, List<Card> cards)
        {
            if (p != Current) return L.B("Sadece kendi sıranda eşya satabilirsin.", "You can only sell items on your turn.");
            if (Phase == Phase.Combat) return L.B("Savaş sırasında eşya satamazsın.", "You can't sell items during combat.");
            if (Phase == Phase.GameOver) return L.B("Oyun bitti.", "The game is over.");
            if (cards.Count == 0) return L.B("Satmak için kart seç.", "Select cards to sell.");
            if (cards.Any(x => !p.Hand.Contains(x) && !p.Carried.Contains(x))) return L.B("Sadece kendi kartlarını satabilirsin.", "You can only sell your own cards.");
            if (cards.Any(x => x.Gold <= 0)) return L.B("Sadece altın değeri olan hazineleri satabilirsin.", "You can only sell treasures that have a gold value.");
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
            Log(L.B($"{p.Name} {cards.Count} eşyayı {total} altına sattı" +
                    (p.Level > old ? $" ve {p.Level - old} seviye atladı → Seviye {p.Level}." : ".") +
                    $" Kesede {p.Gold} altın var.",
                    $"{p.Name} sells {cards.Count} item(s) for {total} gold" +
                    (p.Level > old ? $" and goes up {p.Level - old} level(s) → Level {p.Level}." : ".") +
                    $" Purse: {p.Gold} gold."));
            return null;
        }

        /// <summary>Oyuncu seçtiği kartları atar (ıskartaya çıkarır). Savaşan oyuncu savaş bitene kadar atamaz.</summary>
        public string DiscardCards(Player p, List<Card> cards)
        {
            if (Phase == Phase.GameOver) return L.B("Oyun bitti.", "The game is over.");
            if (p.Dead) return L.B("Ölüler kart atamaz.", "The dead can't discard cards.");
            if (Combat != null && Combat.Fighters.Contains(p)) return L.B("Savaşırken kart atamazsın; önce savaşı bitir.", "You can't discard while fighting; resolve the combat first.");
            if (cards.Count == 0) return L.B("Atmak için kart seç.", "Select cards to discard.");
            if (cards.Any(x => !p.Hand.Contains(x) && !p.Carried.Contains(x))) return L.B("Sadece kendi kartlarını atabilirsin.", "You can only discard your own cards.");
            foreach (var x in cards) RemoveFromPlayer(p, x);
            Log(L.B($"🗑 {p.Name} {cards.Count} kartı attı: {string.Join(", ", cards.Select(x => x.Name))}", $"🗑 {p.Name} discards {cards.Count} card(s): {string.Join(", ", cards.Select(x => x.NameEn))}"));
            return null;
        }

        public string ToggleEquip(Player p, Card c)
        {
            if (Phase == Phase.Combat) return L.B("Savaş sırasında eşya değiştiremezsin.", "You can't change equipment during combat.");
            if (!p.Carried.Contains(c)) return L.B("Bu eşya önünde değil.", "That item isn't on your table.");
            if (p.Equipped.Remove(c)) { Log(L.B($"{p.Name} {c.Name} eşyasını çıkardı.", $"{p.Name} unequips {c.NameEn}.")); return null; }
            if (!p.CanUse(c)) return L.B("Bu eşyayı ırkın/sınıfın yüzünden kullanamazsın.", "Your race or class can't use this item.");
            if (!p.SlotFree(c)) return L.B($"{Names.SlotName(c.Slot, false)} yuvan dolu. Önce diğer eşyayı çıkar.", $"Your {Names.SlotName(c.Slot, true)} slot is full. Unequip the other item first.");
            p.Equipped.Add(c);
            Log(L.B($"{p.Name} {c.Name} kuşandı.", $"{p.Name} equips {c.NameEn}."));
            return null;
        }

        public string Donate(Player p, List<Card> cards)
        {
            if (p != Current) return L.B("Sadece kendi sıranda bağış yapabilirsin.", "You can only donate on your turn.");
            if (Phase == Phase.Combat) return L.B("Savaş sırasında bağış yapılmaz.", "You can't donate during combat.");
            if (cards.Count == 0 || cards.Any(x => !p.Hand.Contains(x))) return L.B("Elinden bağışlanacak kartları seç.", "Select cards from your hand to donate.");
            var others = Players.Where(o => o != p && !o.Dead).ToList();
            int min = others.Count == 0 ? int.MaxValue : others.Min(o => o.Level);
            foreach (var x in cards) p.Hand.Remove(x);
            if (p.Level <= min)
            {
                foreach (var x in cards) Discard(x);
                Log(L.B($"{p.Name} en düşük seviyeli oyuncu olduğu için {cards.Count} kartı ıskartaya çıkardı.", $"{p.Name} is the lowest-level player, so {cards.Count} card(s) go to the discard pile."));
            }
            else
            {
                var lows = others.Where(o => o.Level == min).ToList();
                for (int i = 0; i < cards.Count; i++) lows[i % lows.Count].Hand.Add(cards[i]);
                Log(L.B($"{p.Name} {cards.Count} kartı bağışladı → {string.Join(", ", lows.Select(o => o.Name))}", $"{p.Name} donates {cards.Count} card(s) → {string.Join(", ", lows.Select(o => o.Name))}"));
            }
            return null;
        }

        // ------------------------------------------------------------ Lanetler / Kötü Şeyler

        private void ApplyCurse(Card c, Player t)
        {
            Log(L.B($"Lanet '{c.Name}' → {t.Name}: {Names.BadText(c.Bad, c.BadAmount, false)}", $"Curse '{c.NameEn}' → {t.Name}: {Names.BadText(c.Bad, c.BadAmount, true)}"));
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
                    if (hit) Log(L.B($"{t.Name} {old - t.Level} seviye kaybetti → Seviye {t.Level}", $"{t.Name} loses {old - t.Level} level(s) → Level {t.Level}"));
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
                    if (hit) { Log(L.B($"{t.Name} artık {t.ClassCard.Name} değil.", $"{t.Name} is no longer {A(t.ClassCard.NameEn)}.")); Discard(t.ClassCard); t.ClassCard = null; }
                    break;
                case BadType.LoseRace:
                    hit = t.RaceCard != null;
                    if (hit) { Log(L.B($"{t.Name} artık {t.RaceCard.Name} değil, sıradan bir İnsan.", $"{t.Name} is no longer {A(t.RaceCard.NameEn)}, just an ordinary Human.")); Discard(t.RaceCard); t.RaceCard = null; FixBigItems(t); }
                    break;
                case BadType.DiscardHand:
                    hit = t.Hand.Count > 0;
                    foreach (var x in t.Hand) Discard(x);
                    if (hit) Log(L.B($"{t.Name} elindeki {t.Hand.Count} kartı kaybetti.", $"{t.Name} loses all {t.Hand.Count} cards in hand."));
                    t.Hand.Clear();
                    break;
                case BadType.LoseHandCards:
                    hit = t.Hand.Count > 0;
                    for (int i = 0; i < n && t.Hand.Count > 0; i++)
                    {
                        var x = t.Hand[Rng.Next(t.Hand.Count)];
                        t.Hand.Remove(x);
                        Discard(x);
                        Log(L.B($"{t.Name} elinden {x.Name} kartını kaybetti.", $"{t.Name} loses {x.NameEn} from their hand."));
                    }
                    break;
                case BadType.Death:
                    KillPlayer(t);
                    break;
                case BadType.NextCombatPenalty:
                    if (Combat != null && Combat.Fighters.Contains(t))
                    {
                        Combat.PlayerBonus -= n;
                        Log(L.B($"{t.Name} bu savaşta -{n} güç cezası aldı.", $"{t.Name} gets a -{n} strength penalty in this fight."));
                    }
                    else
                    {
                        t.NextCombatPenalty += n;
                        Log(L.B($"{t.Name} bir sonraki savaşında -{n} güç cezası alacak.", $"{t.Name} will get a -{n} strength penalty in their next fight."));
                    }
                    break;
                default: hit = false; break;
            }
            if (!hit) Log(L.B($"'{src}' {t.Name} üzerinde etkisiz kaldı.", $"'{Loc.CardName(src, true)}' has no effect on {t.Name}."));
        }

        private bool LoseSlot(Player t, Slot s) =>
            LoseItem(t, t.Equipped.Where(x => x.Slot == s).OrderBy(x => x.Bonus).FirstOrDefault());

        private bool LoseItem(Player t, Card item)
        {
            if (item == null) return false;
            t.Carried.Remove(item);
            t.Equipped.Remove(item);
            Discard(item);
            Log(L.B($"{t.Name} {item.Name} eşyasını kaybetti.", $"{t.Name} loses {item.NameEn}."));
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
                    Log(L.B($"{t.Name} fazla Büyük eşyası {b.Name} kartını {other.Name} oyuncusuna vermek zorunda kaldı.", $"{t.Name} has to hand the extra Big item {b.NameEn} over to {other.Name}."));
                }
                else
                {
                    Discard(b);
                    Log(L.B($"{t.Name} fazla Büyük eşyası {b.Name} kartını ıskartaya çıkardı.", $"{t.Name} discards the extra Big item {b.NameEn}."));
                }
            }
        }

        private void KillPlayer(Player t)
        {
            Log(L.B($"☠ {t.Name} ÖLDÜ! Irkı, sınıfı ve seviyesi dışında her şeyini kaybediyor.", $"☠ {t.Name} DIED! They lose everything except race, class and level."));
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
                Log(L.B($"{o.Name} cesetten bir kart yağmaladı.", $"{o.Name} loots a card from the corpse."));
            }
            foreach (var r in pool) Discard(r);
        }
    }
}
