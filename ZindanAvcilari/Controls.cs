using System.Drawing.Drawing2D;

namespace ZindanAvcilari
{
    /// <summary>Bir oyun kartını yıpranmış parşömen olarak çizen özel kontrol.</summary>
    public class CardControl : Control
    {
        public Card Card { get; }
        private bool selected;
        public bool Selected { get => selected; set { selected = value; Invalidate(); } }
        public bool Dimmed { get; set; }      // taşınıyor ama kuşanılmamış

        private const int Inset = 4;          // seçili kartın parıltısı için boşluk
        private static readonly ToolTip Tip = new() { AutoPopDelay = 15000, InitialDelay = 300 };

        public CardControl(Card c, float scale = 1f)
        {
            Card = c;
            Size = new Size((int)(124 * scale), (int)(176 * scale));
            Margin = new Padding(4);
            Cursor = Cursors.Hand;
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint |
                     ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw |
                     ControlStyles.SupportsTransparentBackColor | ControlStyles.StandardDoubleClick, true);
            BackColor = Color.Transparent;
            Tip.SetToolTip(this, $"{c.Title}  [{Names.KindName(c.Kind)}]\n\n{c.Describe()}");
        }

        /// <summary>Kart türünün rengi (Theme'den).</summary>
        public static Color KindColor(CardKind k) => Theme.KindColor(k);

        private bool IsTreasure => Card.Deck == DeckType.Treasure;

        private string HeaderText() => Card.Kind switch
        {
            CardKind.Monster => Card.Undead ? L.T("CANAVAR · ÖLÜ", "MONSTER · UNDEAD") : L.T("CANAVAR", "MONSTER"),
            CardKind.Item => Names.SlotName(Card.Slot).ToUpper() + (Card.Big ? L.T(" · BÜYÜK", " · BIG") : ""),
            _ => Names.KindName(Card.Kind).ToUpper()
        };

        private string BigValue() => Card.Kind switch
        {
            CardKind.Monster => Card.Level.ToString(),
            CardKind.Item => Card.Bonus > 0 ? "+" + Card.Bonus : (Card.FleeBonus > 0 ? "🏃" : null),
            CardKind.OneShot => Card.AutoEscape ? "🏃" : "+" + Card.Bonus,
            CardKind.Enhancer => Card.Bonus.ToString("+0;-0"),
            CardKind.LevelUp => "+1",
            CardKind.Curse => "☠",
            CardKind.Race => "⚑",
            CardKind.Class => "⚔",
            CardKind.WanderingMonster => "+👹",
            _ => null
        };

        private string FooterText() => Card.Kind switch
        {
            CardKind.Monster => L.T($"Hazine: {Card.Treasures}", $"Treasure: {Card.Treasures}") + (Card.LevelsGained > 1 ? L.T($" · {Card.LevelsGained} Sv", $" · {Card.LevelsGained} Lv") : ""),
            CardKind.Item or CardKind.OneShot => Card.Gold > 0 ? L.T($"{Card.Gold} Altın", $"{Card.Gold} Gold") : L.T("Değersiz", "Worthless"),
            CardKind.Enhancer => L.T($"Hazine {Card.TreasureMod:+0;-0;0}", $"Treasure {Card.TreasureMod:+0;-0;0}"),
            _ => ""
        };

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            Theme.HighQuality(g);
            var r = new Rectangle(Inset, Inset, Width - Inset * 2 - 1, Height - Inset * 2 - 1);
            var kc = Theme.KindColor(Card.Kind);
            using var path = Theme.RoundRect(r, 8);

            // seçili: dışa doğru amber parıltı
            if (selected) Theme.Glow(g, path, Theme.SelectionGlow, Inset, 170);

            // gölge
            using (var shadow = Theme.RoundRect(new RectangleF(r.X + 2, r.Y + 2, r.Width, r.Height), 8))
            using (var sb = new SolidBrush(Theme.Alpha(Theme.Shadow, 110)))
                g.FillPath(sb, shadow);

            // parşömen yüzü (önbellekten)
            g.SetClip(path);
            g.DrawImageUnscaled(Theme.Parchment(r.Width + 1, r.Height + 1, Card.Id), r.X, r.Y);

            // başlık kurdelesi
            var hr = new Rectangle(r.X, r.Y + 3, r.Width, 18);
            using (var hb = new LinearGradientBrush(hr, Theme.Lighten(kc, 0.12f), Theme.Darken(kc, 0.4f), 90f)) g.FillRectangle(hb, hr);
            using (var line = new Pen(Theme.Alpha(Theme.GoldBright, 150), 1f))
            {
                g.DrawLine(line, hr.Left, hr.Top, hr.Right, hr.Top);
                g.DrawLine(line, hr.Left, hr.Bottom, hr.Right, hr.Bottom);
            }
            // kurdele uçlarındaki çentikler
            using (var notch = new SolidBrush(Theme.ParchmentDark))
            {
                int m = hr.Height / 2;
                g.FillPolygon(notch, new[] { new Point(hr.Left - 1, hr.Top), new Point(hr.Left + 6, hr.Top + m), new Point(hr.Left - 1, hr.Bottom + 1) });
                g.FillPolygon(notch, new[] { new Point(hr.Right + 1, hr.Top), new Point(hr.Right - 6, hr.Top + m), new Point(hr.Right + 1, hr.Bottom + 1) });
            }
            TextRenderer.DrawText(g, HeaderText(), Theme.Body(7f, FontStyle.Bold), hr, Theme.ParchmentLight,
                TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis);
            g.ResetClip();

            int h = Height;
            string big = BigValue();
            int descTop;
            var art = CardArt.Has(Card.Name) ? CardArt.Get(Card.Name) : null;
            if (art != null)
            {
                // --- resimli düzen: ad, çerçeveli resim, resmin köşesinde küçük madalyon
                // uzun adlar iki satıra iner: yazı biraz küçülür, resim o kadar kısalır
                const TextFormatFlags nameFlags = TextFormatFlags.WordBreak | TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis;
                int baseNameH = (int)(h * 0.13);
                var nameFont = Theme.Serif(8f);
                var sz = TextRenderer.MeasureText(g, Card.Title, nameFont, new Size(r.Width - 10, int.MaxValue), nameFlags);
                if (sz.Height > baseNameH)
                {
                    nameFont = Theme.Serif(7f);
                    sz = TextRenderer.MeasureText(g, Card.Title, nameFont, new Size(r.Width - 10, int.MaxValue), nameFlags);
                }
                int nameH = Math.Max(baseNameH, Math.Min(sz.Height + 2, baseNameH * 2));
                var nr = new Rectangle(r.X + 5, r.Y + 21, r.Width - 10, nameH);
                TextRenderer.DrawText(g, Card.Title, nameFont, nr, Theme.Ink, nameFlags);
                var ar = new Rectangle(r.X + 7, nr.Bottom + 1, r.Width - 14, (int)(h * 0.32) - (nameH - baseNameH));
                DrawArtFrame(g, ar);
                if (big != null)
                {
                    int bs = (int)(h * 0.16);
                    var cr = new Rectangle(ar.Right - bs + 5, ar.Bottom - bs + 6, bs, bs);
                    DrawBadge(g, cr, kc, big, 10f);
                }
                descTop = ar.Bottom + 7;
            }
            else
            {
                var nr = new Rectangle(r.X + 5, r.Y + 22, r.Width - 10, (int)(h * 0.18));
                TextRenderer.DrawText(g, Card.Title, Theme.Serif(8f), nr, Theme.Ink,
                    TextFormatFlags.WordBreak | TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);

                // mühür / madalyon
                int cs = (int)(h * 0.2);
                int circleY = nr.Bottom + 1;
                if (big != null) DrawBadge(g, new Rectangle(r.X + r.Width / 2 - cs / 2, circleY, cs, cs), kc, big, 12.5f);
                descTop = circleY + cs + 3;
            }
            var dr = new Rectangle(r.X + 6, descTop, r.Width - 12, r.Bottom - 17 - descTop);
            TextRenderer.DrawText(g, Card.Describe(), Theme.Body(7f), dr, Theme.InkDim,
                TextFormatFlags.WordBreak | TextFormatFlags.HorizontalCenter | TextFormatFlags.EndEllipsis);

            var fr = new Rectangle(r.X, r.Bottom - 16, r.Width, 14);
            TextRenderer.DrawText(g, FooterText(), Theme.Body(7.5f, FontStyle.Bold), fr, Theme.Darken(kc, 0.1f),
                TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);

            if (Dimmed)
            {
                using (var ov = new SolidBrush(Theme.Alpha(Theme.StoneDark, 140))) g.FillPath(ov, path);
                var tr = new Rectangle(r.X, r.Y + r.Height / 2 - 12, r.Width, 24);
                using (var tb = new SolidBrush(Theme.Alpha(Theme.StoneDark, 220))) g.FillRectangle(tb, tr);
                using (var tl = new Pen(Theme.GoldDark)) { g.DrawLine(tl, tr.Left, tr.Top, tr.Right, tr.Top); g.DrawLine(tl, tr.Left, tr.Bottom, tr.Right, tr.Bottom); }
                TextRenderer.DrawText(g, L.T("TAŞINIYOR", "CARRIED"), Theme.Serif(8f), tr, Theme.Text,
                    TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
            }

            // çerçeve: canavar kırmızı, hazine altın; seçiliyse parlak altın
            using (var pen = new Pen(selected ? Theme.Selection : Theme.CardFrame(Card.Kind), selected ? 3f : 2f)) g.DrawPath(pen, path);
            if (!selected && IsTreasure)
                using (var inner = new Pen(Theme.Alpha(Theme.GoldBright, 90), 1f))
                using (var ip = Theme.RoundRect(RectangleF.Inflate(r, -3, -3), 6))
                    g.DrawPath(inner, ip);
        }

        /// <summary>Kapı kartında balmumu mühür, hazine kartında madalyon; ortasında kartın değeri.</summary>
        private void DrawBadge(Graphics g, Rectangle cr, Color kc, string text, float fontSize)
        {
            if (IsTreasure) DrawMedallion(g, cr, kc); else DrawWaxSeal(g, cr, kc, Card.Id);
            var shadowRect = cr; shadowRect.Offset(1, 1);
            var fnt = Theme.Body(fontSize, FontStyle.Bold);
            var flags = TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPadding;
            TextRenderer.DrawText(g, text, fnt, shadowRect, Theme.Darken(kc, 0.7f), flags);
            TextRenderer.DrawText(g, text, fnt, cr, Theme.ParchmentLight, flags);
        }

        /// <summary>Kart resmini yaldızlı, köşeleri yuvarlak bir çerçeve içinde çizer.</summary>
        private void DrawArtFrame(Graphics g, Rectangle ar)
        {
            var bmp = CardArt.GetScaled(Card.Name, ar.Width, ar.Height);
            using var frame = Theme.RoundRect(ar, 4);
            using (var sh = Theme.RoundRect(new RectangleF(ar.X + 1.5f, ar.Y + 2, ar.Width, ar.Height), 4))
            using (var sb = new SolidBrush(Theme.Alpha(Theme.Shadow, 90)))
                g.FillPath(sb, sh);
            var state = g.Save();
            g.SetClip(frame);
            if (bmp != null) g.DrawImageUnscaled(bmp, ar.X, ar.Y);
            // kenarlara doğru hafif karartma: resim parşömene gömülmüş gibi dursun
            using (var vp = new GraphicsPath())
            {
                vp.AddRectangle(RectangleF.Inflate(ar, ar.Width * 0.25f, ar.Height * 0.25f));
                using var pg = new PathGradientBrush(vp) { CenterColor = Color.Transparent, SurroundColors = new[] { Theme.Alpha(Theme.Shadow, 150) }, FocusScales = new PointF(0.62f, 0.55f) };
                g.FillRectangle(pg, ar);
            }
            g.Restore(state);
            using (var outer = new Pen(Theme.GoldDark, 2f)) g.DrawPath(outer, frame);
            using (var inner = Theme.RoundRect(RectangleF.Inflate(ar, -2, -2), 3))
            using (var hl = new Pen(Theme.Alpha(Theme.GoldBright, 110), 1f))
                g.DrawPath(hl, inner);
        }

        /// <summary>Kapı kartları için düzensiz kenarlı balmumu mühür.</summary>
        private static void DrawWaxSeal(Graphics g, Rectangle cr, Color kc, int seed)
        {
            var rnd = new Random(seed * 7919);
            var pts = new PointF[18];
            float cx = cr.X + cr.Width / 2f, cy = cr.Y + cr.Height / 2f, rad = cr.Width / 2f + 2;
            for (int i = 0; i < pts.Length; i++)
            {
                double a = Math.PI * 2 * i / pts.Length;
                float rr = rad * (0.9f + (float)rnd.NextDouble() * 0.16f);
                pts[i] = new PointF(cx + (float)Math.Cos(a) * rr, cy + (float)Math.Sin(a) * rr);
            }
            using var blob = new GraphicsPath();
            blob.AddClosedCurve(pts, 0.4f);
            using (var pg = new PathGradientBrush(blob) { CenterColor = Theme.Lighten(kc, 0.28f), SurroundColors = new[] { Theme.Darken(kc, 0.35f) }, CenterPoint = new PointF(cx - 3, cy - 3) })
                g.FillPath(pg, blob);
            using (var ring = new Pen(Theme.Alpha(Theme.Darken(kc, 0.55f), 170), 1.5f))
                g.DrawEllipse(ring, RectangleF.Inflate(cr, -3, -3));
            using (var hl = new SolidBrush(Theme.Alpha(Theme.Highlight, 55)))
                g.FillEllipse(hl, cr.X + cr.Width * 0.2f, cr.Y + cr.Height * 0.12f, cr.Width * 0.35f, cr.Height * 0.22f);
        }

        /// <summary>Hazine kartları için pirinç halkalı metal madalyon.</summary>
        private static void DrawMedallion(Graphics g, Rectangle cr, Color kc)
        {
            var outer = RectangleF.Inflate(cr, 2, 2);
            using (var ring = new LinearGradientBrush(Rectangle.Round(outer), Theme.GoldBright, Theme.GoldDark, 45f)) g.FillEllipse(ring, outer);
            var inner = RectangleF.Inflate(cr, -3, -3);
            using (var path = new GraphicsPath())
            {
                path.AddEllipse(inner);
                using var pg = new PathGradientBrush(path) { CenterColor = Theme.Lighten(kc, 0.25f), SurroundColors = new[] { Theme.Darken(kc, 0.35f) } };
                g.FillEllipse(pg, inner);
            }
            using (var edge = new Pen(Theme.Darken(Theme.GoldDark, 0.3f), 1f)) { g.DrawEllipse(edge, outer); g.DrawEllipse(edge, inner); }
            using (var hl = new SolidBrush(Theme.Alpha(Theme.Highlight, 50)))
                g.FillEllipse(hl, inner.X + inner.Width * 0.2f, inner.Y + inner.Height * 0.1f, inner.Width * 0.4f, inner.Height * 0.25f);
        }
    }

    /// <summary>Üst şeritteki oyuncu bilgi kutusu: taş/metal plaka.</summary>
    public class PlayerBox : Control
    {
        public Player Player { get; set; }
        public bool IsCurrent, IsViewed;
        public int Power;

        // Sırası gelen oyuncu için yavaş nabız gibi atan meşale ışığı (tek ortak zamanlayıcı)
        private static readonly List<PlayerBox> live = new();
        private static System.Windows.Forms.Timer pulseTimer;
        private static float phase;
        private static float Pulse => 0.5f + 0.5f * (float)Math.Sin(phase);

        public PlayerBox(Player p)
        {
            Player = p;
            Size = new Size(215, 96);
            Margin = new Padding(5);
            Cursor = Cursors.Hand;
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.OptimizedDoubleBuffer |
                     ControlStyles.SupportsTransparentBackColor, true);
            BackColor = Color.Transparent;
            live.Add(this);
            if (pulseTimer == null)
            {
                pulseTimer = new System.Windows.Forms.Timer { Interval = 90 };
                pulseTimer.Tick += (s, e) =>
                {
                    phase += 0.12f;
                    foreach (var b in live)
                        if (b.IsCurrent && !b.Player.Dead && b.IsHandleCreated && b.Visible) b.Invalidate();
                };
                pulseTimer.Start();
            }
        }

        protected override void Dispose(bool disposing)
        {
            live.Remove(this);
            base.Dispose(disposing);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            Theme.HighQuality(g);
            bool dead = Player.Dead;
            var r = new Rectangle(4, 4, Width - 9, Height - 9);
            using var path = Theme.RoundRect(r, 9);

            if (IsCurrent && !dead) Theme.Glow(g, path, Theme.Torch, 4, (int)(70 + 90 * Pulse));

            g.SetClip(path);
            Theme.PaintSurface(g, r, Surface.Plate);
            if (IsCurrent && !dead)
                using (var warm = new LinearGradientBrush(r, Theme.Alpha(Theme.Torch, 45), Theme.Alpha(Theme.Torch, 0), 90f)) g.FillRectangle(warm, r);
            if (dead)
            {
                using (var grey = new SolidBrush(Theme.Alpha(Theme.DeadStone, 210))) g.FillRectangle(grey, r);
                using var crack = new Pen(Theme.Alpha(Theme.Shadow, 200), 1.4f);
                g.DrawLines(crack, new[] { new Point(r.X + 30, r.Y), new Point(r.X + 48, r.Y + 22), new Point(r.X + 40, r.Y + 40), new Point(r.X + 62, r.Y + 64), new Point(r.X + 58, r.Bottom) });
                g.DrawLines(crack, new[] { new Point(r.X + 40, r.Y + 40), new Point(r.X + 22, r.Y + 54), new Point(r.X + 14, r.Y + 75) });
                g.DrawLines(crack, new[] { new Point(r.Right - 70, r.Y + 8), new Point(r.Right - 82, r.Y + 30), new Point(r.Right - 74, r.Y + 46) });
            }
            g.ResetClip();

            // perçinler
            foreach (var (x, y) in new[] { (r.X + 6, r.Y + 6), (r.Right - 11, r.Y + 6), (r.X + 6, r.Bottom - 11), (r.Right - 11, r.Bottom - 11) })
            {
                using var rv = new LinearGradientBrush(new Rectangle(x, y, 5, 5), dead ? Theme.TextDim : Theme.GoldBright, dead ? Theme.DeadStone : Theme.GoldDark, 45f);
                g.FillEllipse(rv, x, y, 5, 5);
            }

            var borderColor = dead ? Theme.TextDisabled : IsCurrent ? Theme.GoldBright : IsViewed ? Theme.Gold : Theme.GoldDark;
            using (var pen = new Pen(borderColor, IsCurrent ? 2.6f : IsViewed ? 2f : 1.4f)) g.DrawPath(pen, path);
            if (IsViewed && !IsCurrent)
                using (var inner = new Pen(Theme.Alpha(Theme.Gold, 90), 1f))
                using (var ip = Theme.RoundRect(RectangleF.Inflate(r, -3, -3), 7))
                    g.DrawPath(inner, ip);

            // seviye madalyonu
            var lv = new Rectangle(r.Right - 60, r.Y + 7, 48, 48);
            using (var ring = new LinearGradientBrush(lv, dead ? Theme.TextDim : Theme.GoldBright, dead ? Theme.DeadStone : Theme.GoldDark, 45f)) g.FillEllipse(ring, lv);
            var lvIn = Rectangle.Inflate(lv, -4, -4);
            using (var lp = new GraphicsPath())
            {
                lp.AddEllipse(lvIn);
                using var pg = new PathGradientBrush(lp)
                {
                    CenterColor = dead ? Theme.TextDim : Theme.GoldBright,
                    SurroundColors = new[] { dead ? Theme.DeadStone : Theme.Darken(Theme.Gold, 0.2f) },
                    CenterPoint = new PointF(lvIn.X + lvIn.Width * 0.4f, lvIn.Y + lvIn.Height * 0.35f)
                };
                g.FillEllipse(pg, lvIn);
            }
            using (var edge = new Pen(Theme.Darken(Theme.GoldDark, 0.4f), 1f)) { g.DrawEllipse(edge, lv); g.DrawEllipse(edge, lvIn); }
            var lvText = lvIn; lvText.Offset(1, 1);
            TextRenderer.DrawText(g, Player.Level.ToString(), Theme.Serif(18f), lvText, Theme.Alpha(Theme.ParchmentLight, 255),
                TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPadding);
            TextRenderer.DrawText(g, Player.Level.ToString(), Theme.Serif(18f), lvIn, Theme.Ink,
                TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPadding);
            TextRenderer.DrawText(g, L.T("Seviye", "Level"), Theme.Body(7.5f), new Rectangle(lv.X - 6, lv.Bottom + 1, 60, 14), Theme.TextDim, TextFormatFlags.HorizontalCenter);

            var textColor = dead ? Theme.TextDim : Theme.Text;
            string name = (dead ? "☠ " : "") + Player.Name + (Player.IsAI ? "  🤖" : "");
            TextRenderer.DrawText(g, name, Theme.Serif(10.5f), new Rectangle(r.X + 10, r.Y + 6, r.Width - 74, 20), dead ? Theme.TextDim : IsCurrent ? Theme.GoldBright : Theme.Text, TextFormatFlags.EndEllipsis);
            string rc = $"{(Player.RaceCard?.Title ?? Names.RaceName(RaceType.None))} · {(Player.ClassCard?.Title ?? Names.ClassName(ClassType.None))}";
            TextRenderer.DrawText(g, rc, Theme.Body(8f), new Rectangle(r.X + 10, r.Y + 27, r.Width - 74, 16), Theme.TextDim);
            TextRenderer.DrawText(g, L.T($"⚔ Güç: {Power}   🏃 +{Player.FleeBonusTotal}", $"⚔ Str: {Power}   🏃 +{Player.FleeBonusTotal}"), Theme.Body(8f), new Rectangle(r.X + 10, r.Y + 44, r.Width - 74, 16), textColor);
            TextRenderer.DrawText(g, L.T($"🂠 El: {Player.Hand.Count}   🛡 Eşya: {Player.Carried.Count}", $"🂠 Hand: {Player.Hand.Count}   🛡 Items: {Player.Carried.Count}"), Theme.Body(8f), new Rectangle(r.X + 10, r.Y + 61, r.Width - 74, 16), textColor);
            if (Player.NextCombatPenalty > 0)
                TextRenderer.DrawText(g, L.T($"Lanet -{Player.NextCombatPenalty}", $"Curse -{Player.NextCombatPenalty}"), Theme.Body(7.5f, FontStyle.Bold), new Rectangle(r.Right - 70, r.Bottom - 16, 64, 14), Theme.Curse, TextFormatFlags.HorizontalCenter);
        }
    }

    /// <summary>Animasyonlu kemik/fildişi zar.</summary>
    public class DiceControl : Control
    {
        public int Value { get; private set; } = 6;
        /// <summary>Son atışın sonucu: kaçış yeşil, yakalanma kırmızı parıltı (boşsa parıltı yok).</summary>
        public Color Face = Color.Empty;
        private readonly System.Windows.Forms.Timer timer = new() { Interval = 60 };
        private int frames, final;
        private readonly Random rnd = new();

        public DiceControl()
        {
            Size = new Size(64, 64);
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.OptimizedDoubleBuffer |
                     ControlStyles.SupportsTransparentBackColor, true);
            BackColor = Color.Transparent;
            timer.Tick += (s, e) =>
            {
                if (--frames <= 0) { Value = final; timer.Stop(); }
                else Value = rnd.Next(1, 7);
                Invalidate();
            };
        }

        public void Roll(int result, bool escaped)
        {
            final = result;
            frames = 12;
            Face = escaped ? Theme.EscapeGlow : Theme.CaughtGlow;
            timer.Start();
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            Theme.HighQuality(g);
            var r = new Rectangle(7, 7, Width - 15, Height - 15);
            using var path = Theme.RoundRect(r, 9);
            if (!timer.Enabled && !Face.IsEmpty) Theme.Glow(g, path, Face, 6, 150);

            using (var shadow = Theme.RoundRect(new RectangleF(r.X + 2, r.Y + 3, r.Width, r.Height), 9))
            using (var sb = new SolidBrush(Theme.Alpha(Theme.Shadow, 120)))
                g.FillPath(sb, shadow);
            using (var b = new LinearGradientBrush(r, Theme.DiceIvory, Theme.DiceIvoryDark, 60f)) g.FillPath(b, path);
            using (var hl = new LinearGradientBrush(new Rectangle(r.X, r.Y, r.Width, r.Height / 2), Theme.Alpha(Theme.Highlight, 90), Theme.Alpha(Theme.Highlight, 0), 90f))
            {
                g.SetClip(path);
                g.FillRectangle(hl, r.X, r.Y, r.Width, r.Height / 2);
                g.ResetClip();
            }
            using (var p = new Pen(Theme.DiceEdge, 1.6f)) g.DrawPath(p, path);

            int s = r.Width / 4, d = r.Width / 6;
            int x1 = r.X + s - d / 2, x2 = r.X + r.Width / 2 - d / 2, x3 = r.Right - s - d / 2;
            int y1 = r.Y + s - d / 2, y2 = r.Y + r.Height / 2 - d / 2, y3 = r.Bottom - s - d / 2;
            var pts = Value switch
            {
                1 => new[] { (x2, y2) },
                2 => new[] { (x1, y1), (x3, y3) },
                3 => new[] { (x1, y1), (x2, y2), (x3, y3) },
                4 => new[] { (x1, y1), (x3, y1), (x1, y3), (x3, y3) },
                5 => new[] { (x1, y1), (x3, y1), (x2, y2), (x1, y3), (x3, y3) },
                _ => new[] { (x1, y1), (x3, y1), (x1, y2), (x3, y2), (x1, y3), (x3, y3) }
            };
            using var pip = new SolidBrush(Theme.DicePip);
            using var pipHl = new SolidBrush(Theme.Alpha(Theme.Highlight, 70));
            foreach (var (x, y) in pts)
            {
                g.FillEllipse(pip, x, y, d, d);
                g.FillEllipse(pipHl, x + d * 0.55f, y + d * 0.55f, d * 0.3f, d * 0.3f);
            }
        }
    }
}
