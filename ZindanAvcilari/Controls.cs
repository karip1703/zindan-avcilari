using System.Drawing.Drawing2D;
using System.Drawing.Text;

namespace ZindanAvcilari
{
    internal static class Gfx
    {
        public static GraphicsPath RoundRect(Rectangle r, int rad)
        {
            var p = new GraphicsPath();
            int d = rad * 2;
            p.AddArc(r.X, r.Y, d, d, 180, 90);
            p.AddArc(r.Right - d, r.Y, d, d, 270, 90);
            p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90);
            p.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
            p.CloseFigure();
            return p;
        }

        public static GraphicsPath RoundTop(Rectangle r, int rad)
        {
            var p = new GraphicsPath();
            int d = rad * 2;
            p.AddArc(r.X, r.Y, d, d, 180, 90);
            p.AddArc(r.Right - d, r.Y, d, d, 270, 90);
            p.AddLine(r.Right, r.Bottom, r.X, r.Bottom);
            p.CloseFigure();
            return p;
        }
    }

    /// <summary>Bir oyun kartını çizen özel kontrol.</summary>
    public class CardControl : Control
    {
        public Card Card { get; }
        private bool selected;
        public bool Selected { get => selected; set { selected = value; Invalidate(); } }
        public bool Dimmed { get; set; }      // taşınıyor ama kuşanılmamış

        private static readonly ToolTip Tip = new() { AutoPopDelay = 15000, InitialDelay = 300 };
        private static readonly Font FHeader = new("Segoe UI", 7f, FontStyle.Bold);
        private static readonly Font FName = new("Segoe UI", 8.5f, FontStyle.Bold);
        private static readonly Font FBig = new("Segoe UI", 13f, FontStyle.Bold);
        private static readonly Font FDesc = new("Segoe UI", 7f);
        private static readonly Font FFoot = new("Segoe UI", 7.5f, FontStyle.Bold);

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
            Tip.SetToolTip(this, $"{c.Name}  [{Names.KindName(c.Kind)}]\n\n{c.Describe()}");
        }

        public static Color KindColor(CardKind k) => k switch
        {
            CardKind.Monster => Color.FromArgb(178, 34, 34),
            CardKind.Curse => Color.FromArgb(106, 27, 154),
            CardKind.Race => Color.FromArgb(46, 125, 50),
            CardKind.Class => Color.FromArgb(21, 101, 192),
            CardKind.Enhancer => Color.FromArgb(230, 81, 0),
            CardKind.WanderingMonster => Color.FromArgb(121, 85, 72),
            CardKind.Item => Color.FromArgb(160, 115, 10),
            CardKind.OneShot => Color.FromArgb(0, 131, 143),
            CardKind.LevelUp => Color.FromArgb(200, 150, 0),
            _ => Color.Gray
        };

        private string HeaderText() => Card.Kind switch
        {
            CardKind.Monster => Card.Undead ? "CANAVAR · ÖLÜ" : "CANAVAR",
            CardKind.Item => Names.SlotName(Card.Slot).ToUpper() + (Card.Big ? " · BÜYÜK" : ""),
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
            CardKind.Monster => $"Hazine: {Card.Treasures}" + (Card.LevelsGained > 1 ? $" · {Card.LevelsGained} Sv" : ""),
            CardKind.Item or CardKind.OneShot => Card.Gold > 0 ? $"{Card.Gold} Altın" : "Değersiz",
            CardKind.Enhancer => $"Hazine {Card.TreasureMod:+0;-0;0}",
            _ => ""
        };

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.TextRenderingHint = TextRenderingHint.ClearTypeGridFit;
            var r = new Rectangle(2, 2, Width - 5, Height - 5);
            var kc = KindColor(Card.Kind);

            using var path = Gfx.RoundRect(r, 9);
            using (var shadow = Gfx.RoundRect(new Rectangle(r.X + 2, r.Y + 2, r.Width, r.Height), 9))
            using (var sb = new SolidBrush(Color.FromArgb(70, 0, 0, 0)))
                g.FillPath(sb, shadow);
            using (var bg = new LinearGradientBrush(r, Color.FromArgb(255, 251, 238), Color.FromArgb(236, 220, 186), 90f))
                g.FillPath(bg, path);

            var hr = new Rectangle(r.X, r.Y, r.Width, 20);
            using (var hp = Gfx.RoundTop(hr, 9))
            using (var hb = new SolidBrush(kc))
                g.FillPath(hb, hp);
            TextRenderer.DrawText(g, HeaderText(), FHeader, hr, Color.White,
                TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis);

            int h = Height;
            var nr = new Rectangle(r.X + 4, r.Y + 22, r.Width - 8, (int)(h * 0.19));
            TextRenderer.DrawText(g, Card.Name, FName, nr, Color.FromArgb(45, 30, 15),
                TextFormatFlags.WordBreak | TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);

            string big = BigValue();
            int circleY = nr.Bottom + 1;
            int cs = (int)(h * 0.2);
            if (big != null)
            {
                var cr = new Rectangle(r.X + r.Width / 2 - cs / 2, circleY, cs, cs);
                using (var cb = new SolidBrush(kc)) g.FillEllipse(cb, cr);
                using (var cp = new Pen(Color.FromArgb(255, 235, 180), 2)) g.DrawEllipse(cp, cr);
                TextRenderer.DrawText(g, big, FBig, cr, Color.White,
                    TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPadding);
            }

            int descTop = circleY + cs + 2;
            var dr = new Rectangle(r.X + 5, descTop, r.Width - 10, r.Bottom - 18 - descTop);
            TextRenderer.DrawText(g, Card.Describe(), FDesc, dr, Color.FromArgb(70, 55, 40),
                TextFormatFlags.WordBreak | TextFormatFlags.HorizontalCenter | TextFormatFlags.EndEllipsis);

            var fr = new Rectangle(r.X, r.Bottom - 17, r.Width, 15);
            TextRenderer.DrawText(g, FooterText(), FFoot, fr, kc, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);

            if (Dimmed)
            {
                using (var ov = new SolidBrush(Color.FromArgb(120, 60, 60, 60))) g.FillPath(ov, path);
                var tr = new Rectangle(r.X, r.Y + r.Height / 2 - 12, r.Width, 24);
                using (var tb = new SolidBrush(Color.FromArgb(200, 30, 30, 30))) g.FillRectangle(tb, tr);
                TextRenderer.DrawText(g, "TAŞINIYOR", FFoot, tr, Color.White,
                    TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
            }

            using var pen = new Pen(selected ? Color.Gold : Color.FromArgb(120, 90, 50), selected ? 4f : 1.5f);
            g.DrawPath(pen, path);
        }
    }

    /// <summary>Üst şeritteki oyuncu bilgi kutusu.</summary>
    public class PlayerBox : Control
    {
        public Player Player { get; set; }
        public bool IsCurrent, IsViewed;
        public int Power;
        private static readonly Font FName = new("Segoe UI", 10f, FontStyle.Bold);
        private static readonly Font FLevel = new("Segoe UI", 20f, FontStyle.Bold);
        private static readonly Font FSmall = new("Segoe UI", 8f);

        public PlayerBox(Player p)
        {
            Player = p;
            Size = new Size(215, 96);
            Margin = new Padding(5);
            Cursor = Cursors.Hand;
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.OptimizedDoubleBuffer, true);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.Clear(Parent?.BackColor ?? Color.Black);
            var r = new Rectangle(2, 2, Width - 5, Height - 5);
            using var path = Gfx.RoundRect(r, 10);
            var top = Player.Dead ? Color.FromArgb(70, 70, 70) : IsCurrent ? Color.FromArgb(120, 80, 20) : Color.FromArgb(55, 72, 60);
            var bottom = Player.Dead ? Color.FromArgb(40, 40, 40) : IsCurrent ? Color.FromArgb(70, 45, 10) : Color.FromArgb(35, 48, 40);
            using (var b = new LinearGradientBrush(r, top, bottom, 90f)) g.FillPath(b, path);
            using (var pen = new Pen(IsCurrent ? Color.Gold : IsViewed ? Color.LightSkyBlue : Color.FromArgb(90, 110, 95), IsCurrent || IsViewed ? 3f : 1.5f))
                g.DrawPath(pen, path);

            var lv = new Rectangle(r.Right - 58, r.Y + 8, 50, 50);
            using (var lb = new SolidBrush(Color.FromArgb(200, 150, 30))) g.FillEllipse(lb, lv);
            TextRenderer.DrawText(g, Player.Level.ToString(), FLevel, lv, Color.White,
                TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPadding);
            TextRenderer.DrawText(g, "Seviye", FSmall, new Rectangle(lv.X - 5, lv.Bottom, 60, 16), Color.Wheat, TextFormatFlags.HorizontalCenter);

            string name = (Player.Dead ? "☠ " : "") + Player.Name + (Player.IsAI ? "  🤖" : "");
            TextRenderer.DrawText(g, name, FName, new Rectangle(r.X + 8, r.Y + 6, r.Width - 70, 20), Color.White, TextFormatFlags.EndEllipsis);
            string rc = $"{(Player.RaceCard?.Name ?? "İnsan")} · {(Player.ClassCard?.Name ?? "Sınıfsız")}";
            TextRenderer.DrawText(g, rc, FSmall, new Rectangle(r.X + 8, r.Y + 28, r.Width - 70, 16), Color.FromArgb(200, 230, 200));
            TextRenderer.DrawText(g, $"⚔ Güç: {Power}   🏃 +{Player.FleeBonusTotal}", FSmall, new Rectangle(r.X + 8, r.Y + 46, r.Width - 70, 16), Color.Wheat);
            TextRenderer.DrawText(g, $"🂠 El: {Player.Hand.Count}   🛡 Eşya: {Player.Carried.Count}", FSmall, new Rectangle(r.X + 8, r.Y + 64, r.Width - 70, 16), Color.Wheat);
            if (Player.NextCombatPenalty > 0)
                TextRenderer.DrawText(g, $"Lanet -{Player.NextCombatPenalty}", FSmall, new Rectangle(r.X + 8, r.Y + 78, 100, 14), Color.Plum);
        }
    }

    /// <summary>Animasyonlu zar.</summary>
    public class DiceControl : Control
    {
        public int Value { get; private set; } = 6;
        public Color Face = Color.White;
        private readonly System.Windows.Forms.Timer timer = new() { Interval = 60 };
        private int frames, final;
        private readonly Random rnd = new();

        public DiceControl()
        {
            Size = new Size(64, 64);
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.OptimizedDoubleBuffer, true);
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
            Face = escaped ? Color.FromArgb(200, 255, 200) : Color.FromArgb(255, 205, 205);
            timer.Start();
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.Clear(Parent?.BackColor ?? Color.Black);
            var r = new Rectangle(3, 3, Width - 7, Height - 7);
            using var path = Gfx.RoundRect(r, 10);
            using (var b = new SolidBrush(timer.Enabled ? Color.White : Face)) g.FillPath(b, path);
            using (var p = new Pen(Color.FromArgb(60, 40, 20), 2)) g.DrawPath(p, path);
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
            using var pip = new SolidBrush(Color.FromArgb(40, 25, 10));
            foreach (var (x, y) in pts) g.FillEllipse(pip, x, y, d, d);
        }
    }
}
