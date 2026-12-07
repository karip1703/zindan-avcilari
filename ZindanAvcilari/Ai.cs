namespace ZindanAvcilari
{
    /// <summary>Bilgisayar oyuncularının basit kurallara dayalı yapay zekâsı.</summary>
    public static class Ai
    {
        private static readonly Random R = new();

        /// <summary>Sırası gelen bilgisayar oyuncusu için bir adım oynar. İnsanların müdahalesi bekleniyorsa true döner.</summary>
        public static bool Step(Game g)
        {
            var p = g.Current;
            switch (g.Phase)
            {
                case Phase.TurnStart:
                    Manage(g, p);
                    MaybeCurse(g, p);
                    g.KickDoor();
                    return false;

                case Phase.Combat:
                    var c = g.Combat;
                    if (!c.AiPrepared)
                    {
                        c.AiPrepared = true;
                        PrepareFight(g, p);
                        if (g.InterferenceRound() > 0) PrepareFight(g, p);
                        if (g.PauseForHumans && g.Players.Any(h => !h.IsAI && !h.Dead))
                        {
                            c.WaitingHumans = true;
                            c.WaitingSince = DateTime.Now;
                            g.Log(g.HumanWaitSeconds > 0
                                ? L.B($"İnsan oyuncular bu savaşa {g.HumanWaitSeconds} saniye içinde müdahale edebilir ('Savaşı Bitir' ile hemen bitirilebilir).", $"Human players have {g.HumanWaitSeconds} seconds to interfere with this fight ('Resolve Combat' ends it right away).")
                                : L.B("İnsan oyuncular bu savaşa müdahale edebilir. Hazır olunca 'Savaşı Bitir'e basın.", "Human players can interfere with this fight. Press 'Resolve Combat' when ready."));
                            return true;
                        }
                    }
                    if (c.WaitingHumans)
                    {
                        if (g.HumanWaitSeconds <= 0 || (DateTime.Now - c.WaitingSince).TotalSeconds < g.HumanWaitSeconds) return true;
                        React(g);
                    }
                    g.ResolveCombat();
                    return false;

                case Phase.AfterDoor:
                    var m = BestTrouble(g, p);
                    if (m != null) g.LookForTrouble(m); else g.LootRoom();
                    return false;

                case Phase.TurnEnd:
                    Manage(g, p);
                    Charity(g, p);
                    g.EndTurn();
                    return false;
            }
            return false;
        }

        /// <summary>İnsanlar müdahale ettikten sonra bilgisayarın son bir kez karşılık vermesi.</summary>
        public static void React(Game g)
        {
            var c = g.Combat;
            if (c == null || c.AiReacted || !c.Fighter.IsAI) return;
            c.AiReacted = true;
            PrepareFight(g, c.Fighter);
        }

        // ------------------------------------------------------------

        private static void Manage(Game g, Player p)
        {
            if (p.Dead || g.Phase == Phase.Combat || g.Phase == Phase.GameOver) return;

            if (p.RaceCard == null)
            {
                var r = p.Hand.FirstOrDefault(x => x.Kind == CardKind.Race);
                if (r != null) g.Play(p, r);
            }
            if (p.ClassCard == null)
            {
                var k = p.Hand.FirstOrDefault(x => x.Kind == CardKind.Class);
                if (k != null) g.Play(p, k);
            }
            foreach (var it in p.Hand.Where(x => x.Kind == CardKind.Item).ToList())
            {
                if (it.Big && p.BigCount >= p.MaxBig) continue;
                g.Play(p, it);
            }
            p.AutoEquip();

            foreach (var lu in p.Hand.Where(x => x.Kind == CardKind.LevelUp).ToList())
                if (p.Level < g.MaxBoughtLevel) g.Play(p, lu);

            // Kullanılmayan eşyaları satarak seviye atla
            if (p.Level < g.MaxBoughtLevel)
            {
                var sellable = p.Carried.Where(x => !p.Equipped.Contains(x))
                    .Concat(p.Hand.Where(x => x.Kind == CardKind.Item))
                    .Where(x => x.Gold > 0).ToList();
                int total = sellable.Sum(x => x.Gold);
                if (p.Race == RaceType.Goblin) total = total * 3 / 2;
                if (p.Gold + total >= 1000) g.Sell(p, sellable);   // en az bir seviye getirecekse sat
            }
        }

        private static void MaybeCurse(Game g, Player p)
        {
            var curse = p.Hand.FirstOrDefault(x => x.Kind == CardKind.Curse);
            if (curse == null) return;
            var target = g.Players.Where(o => o != p && !o.Dead).OrderByDescending(o => o.Level).ThenByDescending(o => o.BaseStrength).FirstOrDefault();
            if (target != null && target.Level >= p.Level) g.Play(p, curse, target);
        }

        private static int Deficit(Game g)
        {
            var c = g.Combat;
            if (c == null) return 0;
            int d = g.MonstersPower() - g.PlayerPower();
            return c.Fighters.Any(f => f.Class == ClassType.Barbar) ? d : d + 1;
        }

        private static List<Card> Junk(Player p) =>
            p.Hand.Where(x => x.Kind is CardKind.Monster or CardKind.Curse or CardKind.Race or CardKind.Class or CardKind.Item)
                  .OrderBy(x => x.Gold).ToList();

        private static void PrepareFight(Game g, Player p)
        {
            var c = g.Combat;
            if (c == null || Deficit(g) <= 0) return;

            int Available()
            {
                int shots = p.Hand.Where(x => x.Kind == CardKind.OneShot && !x.AutoEscape).Sum(x => x.Bonus);
                int enh = p.Hand.Where(x => x.Kind == CardKind.Enhancer && x.Bonus < 0).Sum(x => -x.Bonus);
                int rage = p.Class == ClassType.Barbar ? Math.Min(3 - c.Rage.GetValueOrDefault(p), Junk(p).Count) : 0;
                return shots + enh + rage;
            }

            if (c.Helper == null && Available() < Deficit(g)) TryHelp(g, p);

            if (Available() >= Deficit(g))
            {
                foreach (var e in p.Hand.Where(x => x.Kind == CardKind.Enhancer && x.Bonus < 0).OrderBy(x => x.Bonus).ToList())
                {
                    if (Deficit(g) <= 0) break;
                    g.Play(p, e, onMonster: c.Monsters.OrderByDescending(g.MonsterPower).First());
                }
                foreach (var s in p.Hand.Where(x => x.Kind == CardKind.OneShot && !x.AutoEscape).OrderByDescending(x => x.Bonus).ToList())
                {
                    if (Deficit(g) <= 0) break;
                    g.Play(p, s);
                }
                while (Deficit(g) > 0 && p.Class == ClassType.Barbar && c.Rage.GetValueOrDefault(p) < 3 && Junk(p).Count > 0)
                    g.UseAbility(p, Junk(p)[0]);
            }

            if (Deficit(g) > 0)
            {
                // Kaybedecek: kaçmaya hazırlan
                if (p.Class == ClassType.Sihirbaz)
                    while (c.FleeMagic.GetValueOrDefault(p) < 3 && Junk(p).Count > 0)
                        g.UseAbility(p, Junk(p)[0]);
                var potion = p.Hand.FirstOrDefault(x => x.Kind == CardKind.OneShot && x.AutoEscape);
                bool dangerous = c.Monsters.Any(m => m.Card.Bad == BadType.Death || m.Card.Bad == BadType.LoseAllItems ||
                                                     (m.Card.Bad == BadType.LoseLevels && m.Card.BadAmount >= 2));
                if (potion != null && dangerous && !c.AutoEscape) g.Play(p, potion);
            }
        }

        private static void TryHelp(Game g, Player p)
        {
            var c = g.Combat;
            int treasures = c.Monsters.Sum(m => m.TreasureCount);
            int share = Math.Max(1, treasures / 2);
            int asked = 0;
            // İnsanların cevabı beklenemeyeceği için bilgisayar sadece diğer bilgisayarlardan yardım ister.
            foreach (var cand in g.Players.Where(o => o != p && !o.Dead && o.IsAI).OrderByDescending(o => o.BaseStrength).ToList())
            {
                if (asked >= 2 || c.Helper != null) break;
                if (cand.BaseStrength < Deficit(g)) continue;
                asked++;
                g.Log(L.B($"{p.Name}, {cand.Name} oyuncusundan {share} hazine karşılığında yardım istiyor...", $"{p.Name} asks {cand.Name} for help in exchange for {share} treasure..."));
                g.AskForHelp(cand, share);
            }
        }

        public static bool WillHelp(Game g, Player helper, int share)
        {
            var c = g.Combat;
            if (c.Fighter.Level >= g.WinLevel - 2) return false;               // kazanmaya yakın birine yardım etmez
            if (g.PlayerPower() + helper.BaseStrength + 3 < g.MonstersPower()) return false; // umutsuz savaş
            bool worth = share >= 1 || helper.Race == RaceType.Elf;
            return R.NextDouble() < (worth ? 0.85 : 0.2);
        }

        public static bool Interfere(Game g, Player o)
        {
            var c = g.Combat;
            if (c == null || !g.PlayerWinning()) return false;
            var f = c.Fighter;
            bool threat = f.Level >= g.WinLevel - 3 || f.Level > o.Level + 1 || R.NextDouble() < 0.3;
            if (!threat) return false;

            var enh = o.Hand.Where(x => x.Kind == CardKind.Enhancer && x.Bonus > 0).OrderByDescending(x => x.Bonus).FirstOrDefault();
            if (enh != null) return g.Play(o, enh) == null;

            var wm = o.Hand.FirstOrDefault(x => x.Kind == CardKind.WanderingMonster);
            var mon = o.Hand.Where(x => x.Kind == CardKind.Monster).OrderByDescending(x => x.Level).FirstOrDefault();
            if (wm != null && mon != null) return g.Play(o, wm, extra: mon) == null;

            if (c.Monsters.Any(m => m.Card.Undead))
            {
                var und = o.Hand.FirstOrDefault(x => x.Kind == CardKind.Monster && x.Undead);
                if (und != null) return g.Play(o, und) == null;
            }

            var curse = o.Hand.FirstOrDefault(x => x.Kind == CardKind.Curse && x.Bad == BadType.NextCombatPenalty);
            if (curse != null) return g.Play(o, curse, f) == null;
            return false;
        }

        private static Card BestTrouble(Game g, Player p)
        {
            int power = p.BaseStrength;
            return p.Hand.Where(x => x.Kind == CardKind.Monster)
                .Where(m =>
                {
                    int mp = m.Level;
                    if (m.VsBonus != 0 && ((m.VsRace != RaceType.None && m.VsRace == p.Race) || (m.VsClass != ClassType.None && m.VsClass == p.Class)))
                        mp += m.VsBonus;
                    int pp = power + (m.Undead && p.Class == ClassType.Rahip ? 3 : 0);
                    return pp >= mp + 2;   // biraz güvenlik payı bırak
                })
                .OrderByDescending(m => m.Level).FirstOrDefault();
        }

        private static void Charity(Game g, Player p)
        {
            int extra = p.Hand.Count - p.HandLimit;
            if (extra <= 0) return;
            int Keep(Card x) => x.Kind switch
            {
                CardKind.LevelUp => 9,
                CardKind.OneShot => 6,
                CardKind.Enhancer => 5,
                CardKind.WanderingMonster => 4,
                CardKind.Curse => 3,
                CardKind.Monster => 2,
                CardKind.Item => x.Gold / 200,
                _ => 1
            };
            var give = p.Hand.OrderBy(Keep).Take(extra).ToList();
            g.Donate(p, give);
        }
    }
}
