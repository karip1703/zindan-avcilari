using System.Drawing.Drawing2D;

namespace ZindanAvcilari
{
    /// <summary>
    /// Oyun modu seçici: üç zindan kartı (Kolay / Orta / Zor) ve bitiş seviyesi.
    /// Kurulum penceresinde ve online bekleme salonunda kullanılır.
    /// </summary>
    public class DungeonPicker : Control
    {
        private readonly DungeonTile[] tiles;
        private readonly NumericUpDown numWin;
        private readonly Label lblInfo, lblWin;
        private bool readOnly, syncing;

        /// <summary>Ayar değişince tetiklenir (sadece kullanıcı değiştirince).</summary>
        public event EventHandler SettingsChanged;

        public DungeonPicker()
        {
            SetStyle(ControlStyles.SupportsTransparentBackColor | ControlStyles.OptimizedDoubleBuffer, true);
            BackColor = Color.Transparent;
            Size = new Size(380, 150);

            tiles = new[] { Difficulty.Kolay, Difficulty.Orta, Difficulty.Zor }
                .Select(d => new DungeonTile(d)).ToArray();
            foreach (var t in tiles)
            {
                t.Click += (s, e) => { if (!readOnly) Select(t.Difficulty, fromUser: true); };
                Controls.Add(t);
            }

            lblWin = new Label { Text = L.T("Bitiş seviyesi:", "Winning level:"), AutoSize = false, ForeColor = Theme.Gold, Font = Theme.Serif(10.5f), TextAlign = ContentAlignment.MiddleLeft, BackColor = Color.Transparent };
            numWin = new NumericUpDown { Minimum = GameSettings.MinWinLevel, Maximum = GameSettings.MaxWinLevel, Value = 10, Width = 60, Font = Theme.Body(10.5f) };
            numWin.ValueChanged += (s, e) => { UpdateInfo(); if (!syncing) SettingsChanged?.Invoke(this, EventArgs.Empty); };
            lblInfo = new Label { AutoSize = false, ForeColor = Theme.TextDim, Font = Theme.Body(8.5f), BackColor = Color.Transparent };
            Controls.Add(lblWin);
            Controls.Add(numWin);
            Controls.Add(lblInfo);
            Select(Difficulty.Orta, fromUser: false);
        }

        public GameSettings Settings
        {
            get => new() { Difficulty = tiles.First(t => t.Selected).Difficulty, WinLevel = (int)numWin.Value };
            set
            {
                var s = GameSettings.Clamp(value);
                syncing = true;
                foreach (var t in tiles) t.Selected = t.Difficulty == s.Difficulty;
                numWin.Value = s.WinLevel;
                syncing = false;
                UpdateInfo();
            }
        }

        /// <summary>Salona katılan oyuncular ayarları sadece görür, değiştiremez.</summary>
        public bool ReadOnly
        {
            get => readOnly;
            set
            {
                readOnly = value;
                numWin.Enabled = !value;
                foreach (var t in tiles) t.Cursor = value ? Cursors.Default : Cursors.Hand;
            }
        }

        private void Select(Difficulty d, bool fromUser)
        {
            syncing = true;
            foreach (var t in tiles) t.Selected = t.Difficulty == d;
            numWin.Value = GameSettings.DefaultWinLevel(d);   // her mod kendi önerilen bitiş seviyesiyle gelir
            syncing = false;
            UpdateInfo();
            if (fromUser) SettingsChanged?.Invoke(this, EventArgs.Empty);
        }

        private void UpdateInfo()
        {
            var s = Settings;
            lblInfo.Text = s.Describe() + L.T($"\nKazanmak için {s.WinLevel}. seviyeye ilk ulaşan olmalısın.", $"\nBe the first to reach level {s.WinLevel} to win.");
        }

        protected override void OnLayout(LayoutEventArgs e)
        {
            base.OnLayout(e);
            if (tiles == null || lblWin == null || numWin == null || lblInfo == null) return;
            const int gap = 10, tileH = 64;
            int w = (Width - gap * 2) / 3;
            for (int i = 0; i < tiles.Length; i++) tiles[i].Bounds = new Rectangle(i * (w + gap), 0, w, tileH);
            lblWin.Bounds = new Rectangle(0, tileH + 10, 120, 28);
            numWin.Location = new Point(122, tileH + 11);
            lblInfo.Bounds = new Rectangle(0, tileH + 44, Width, Height - tileH - 44);
        }
    }

    /// <summary>Tek bir zindan kartı: seçiliyse meşale ışığıyla parlar.</summary>
    internal class DungeonTile : Control
    {
        private bool selected, hover;
        public Difficulty Difficulty { get; }
        public bool Selected { get => selected; set { selected = value; Invalidate(); } }

        public DungeonTile(Difficulty d)
        {
            Difficulty = d;
            SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer |
                     ControlStyles.SupportsTransparentBackColor | ControlStyles.ResizeRedraw, true);
            BackColor = Color.Transparent;
            Cursor = Cursors.Hand;
        }

        private Color Accent => Difficulty switch
        {
            Difficulty.Kolay => Theme.AccentPlay,
            Difficulty.Zor => Theme.AccentDanger,
            _ => Theme.AccentGold
        };

        protected override void OnMouseEnter(EventArgs e) { hover = true; Invalidate(); base.OnMouseEnter(e); }
        protected override void OnMouseLeave(EventArgs e) { hover = false; Invalidate(); base.OnMouseLeave(e); }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            Theme.HighQuality(g);
            var r = new RectangleF(4, 4, Width - 9, Height - 9);
            using var path = Theme.RoundRect(r, 6);
            if (selected) Theme.Glow(g, path, Theme.Torch, 4, 90);

            var top = Theme.Mix(Theme.PlateTop, Accent, selected ? 0.38f : hover ? 0.22f : 0.12f);
            using (var lg = new LinearGradientBrush(Rectangle.Round(r), top, Theme.PlateBottom, 90f))
                g.FillPath(lg, path);
            using (var strip = new SolidBrush(Theme.Alpha(Accent, selected ? 255 : 150)))
                g.FillRectangle(strip, r.X + 6, r.Bottom - 4, r.Width - 12, 3);
            using (var pen = new Pen(selected ? Theme.GoldBright : Theme.GoldDark, selected ? 2f : 1.2f))
                g.DrawPath(pen, path);

            var title = $"{GameSettings.Icon(Difficulty)} {GameSettings.ShortName(Difficulty)}";
            TextRenderer.DrawText(g, title, Theme.Serif(11.5f), new Rectangle(0, 8, Width, 26),
                selected ? Theme.GoldBright : Theme.Text, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
            var sub = L.T($"Hedef: {GameSettings.DefaultWinLevel(Difficulty)}. seviye", $"Goal: level {GameSettings.DefaultWinLevel(Difficulty)}");
            TextRenderer.DrawText(g, sub, Theme.Body(8f), new Rectangle(0, 33, Width, 18),
                Theme.TextDim, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
        }
    }
}
