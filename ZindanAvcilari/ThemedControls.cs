using System.Drawing.Drawing2D;

namespace ZindanAvcilari
{
    /// <summary>Taş duvar zeminli, temalı pencere. Bütün formlar bundan türer.</summary>
    public class ThemedForm : Form
    {
        public Surface Surface { get; set; } = Surface.Wall;

        public ThemedForm()
        {
            DoubleBuffered = true;
            ResizeRedraw = true;
            BackColor = Theme.StoneDark;
            ForeColor = Theme.Text;
            Font = Theme.Body(10f);
            Icon = Theme.AppIcon;
        }

        protected override void OnLoad(EventArgs e)
        {
            Theme.Apply(this);
            base.OnLoad(e);
        }

        protected override void OnPaintBackground(PaintEventArgs e) => Theme.PaintSurface(e.Graphics, ClientRectangle, Surface);
    }

    /// <summary>Kodla üretilmiş taş dokulu panel.</summary>
    public class StonePanel : Panel
    {
        public Surface Surface { get; set; }

        public StonePanel(Surface surface = Surface.Wall)
        {
            Surface = surface;
            DoubleBuffered = true;
            ResizeRedraw = true;
            BackColor = Theme.PanelBase;
        }

        protected override void OnPaintBackground(PaintEventArgs e) => Theme.PaintSurface(e.Graphics, ClientRectangle, Surface);
    }

    /// <summary>Taş dokulu FlowLayoutPanel (kart dizileri için).</summary>
    public class StoneFlowPanel : FlowLayoutPanel
    {
        public Surface Surface { get; set; }

        public StoneFlowPanel(Surface surface = Surface.Panel)
        {
            Surface = surface;
            DoubleBuffered = true;
            ResizeRedraw = true;
            BackColor = Theme.PanelBase;
        }

        protected override void OnPaintBackground(PaintEventArgs e) => Theme.PaintSurface(e.Graphics, ClientRectangle, Surface);

        protected override void OnScroll(ScrollEventArgs se)
        {
            base.OnScroll(se);
            Invalidate();
        }
    }

    /// <summary>Taş dokulu TableLayoutPanel (ana yerleşim için).</summary>
    public class StoneTable : TableLayoutPanel
    {
        public Surface Surface { get; set; }

        public StoneTable(Surface surface = Surface.Wall)
        {
            Surface = surface;
            DoubleBuffered = true;
            ResizeRedraw = true;
            BackColor = Theme.StoneDark;
        }

        protected override void OnPaintBackground(PaintEventArgs e) => Theme.PaintSurface(e.Graphics, ClientRectangle, Surface);
    }

    /// <summary>
    /// Özel çizilen zindan düğmesi: koyu metal zemin, pirinç çerçeve, hover'da meşale ışığı,
    /// basılınca içe gömülür. Accent rengi solda ince bir şerit ve üstte iç parıltı olarak görünür.
    /// </summary>
    public class DungeonButton : Button
    {
        private Color accent = Theme.Gold;
        private bool hover, down;

        public Color Accent { get => accent; set { accent = value; Invalidate(); } }

        public DungeonButton() : this("", Theme.Gold) { }

        public DungeonButton(string text, Color accent)
        {
            Text = text;
            this.accent = accent;
            SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer |
                     ControlStyles.SupportsTransparentBackColor | ControlStyles.ResizeRedraw, true);
            BackColor = Color.Transparent;
            ForeColor = Theme.Text;
            Font = Theme.Body(9.5f, FontStyle.Bold);
            FlatStyle = FlatStyle.Flat;
            FlatAppearance.BorderSize = 0;
            Cursor = Cursors.Hand;
            Size = new Size(190, 31);
        }

        protected override bool ShowFocusCues => false;
        protected override void OnMouseEnter(EventArgs e) { hover = true; Invalidate(); base.OnMouseEnter(e); }
        protected override void OnMouseLeave(EventArgs e) { hover = down = false; Invalidate(); base.OnMouseLeave(e); }
        protected override void OnMouseDown(MouseEventArgs e) { if (e.Button == MouseButtons.Left) { down = true; Invalidate(); } base.OnMouseDown(e); }
        protected override void OnMouseUp(MouseEventArgs e) { down = false; Invalidate(); base.OnMouseUp(e); }
        protected override void OnEnabledChanged(EventArgs e) { Invalidate(); base.OnEnabledChanged(e); }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            ButtonRenderer.DrawParentBackground(g, ClientRectangle, this);
            Theme.HighQuality(g);
            bool on = Enabled;
            var r = new RectangleF(2.5f, 2.5f, Width - 6f, Height - 6f);
            using var path = Theme.RoundRect(r, 5);

            if (on && hover) Theme.Glow(g, path, Theme.Torch, 3, down ? 70 : 130);

            // metal/taş gövde
            var top = on ? Theme.Mix(Theme.ButtonTop, accent, 0.22f) : Theme.ButtonOffTop;
            var bottom = on ? Theme.ButtonBottom : Theme.ButtonOffBottom;
            if (down) (top, bottom) = (bottom, Theme.Darken(top, 0.2f));
            using (var b = new LinearGradientBrush(Rectangle.Round(r), top, bottom, 90f)) g.FillPath(b, path);

            g.SetClip(path);
            if (on)
            {
                // accent şeridi (sol) + üst iç parıltı
                using (var strip = new LinearGradientBrush(new RectangleF(r.X, r.Y, 6, r.Height), Theme.Lighten(accent, 0.15f), Theme.Darken(accent, 0.35f), 90f))
                    g.FillRectangle(strip, r.X, r.Y, 5, r.Height);
                using (var shine = new LinearGradientBrush(new RectangleF(r.X, r.Y, r.Width, r.Height / 2 + 1), Theme.Alpha(accent, hover ? 110 : 70), Theme.Alpha(accent, 0), 90f))
                    g.FillRectangle(shine, r.X, r.Y, r.Width, r.Height / 2);
                if (down)
                    using (var inner = new Pen(Theme.Alpha(Theme.Shadow, 150), 3f)) g.DrawPath(inner, path);
            }
            g.ResetClip();

            // pirinç çerçeve
            if (on)
            {
                using var lg = new LinearGradientBrush(Rectangle.Round(r), hover ? Theme.GoldBright : Theme.Gold, Theme.GoldDark, 90f);
                using var pen = new Pen(lg, 1.6f);
                g.DrawPath(pen, path);
            }
            else
            {
                using var pen = new Pen(Theme.Alpha(Theme.TextDisabled, 160), 1.2f);
                g.DrawPath(pen, path);
            }

            var tr = Rectangle.Round(r);
            tr.X += 4; tr.Width -= 4;
            if (down) tr.Offset(1, 1);
            var color = !on ? Theme.TextDisabled : hover ? Theme.GoldBright : Theme.Text;
            TextRenderer.DrawText(g, Text, Font, tr, color,
                TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis | TextFormatFlags.SingleLine);
        }
    }

    /// <summary>Bölüm başlığı: serif altın yazı ve altında süslü ayraç çizgisi.</summary>
    public class OrnateHeader : Label
    {
        public OrnateHeader()
        {
            SetStyle(ControlStyles.SupportsTransparentBackColor | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
            BackColor = Color.Transparent;
            ForeColor = Theme.Gold;
            Font = Theme.Serif(10f);
            AutoSize = false;
            TextAlign = ContentAlignment.MiddleLeft;
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            Theme.HighQuality(g);
            var tr = new Rectangle(Padding.Left, Padding.Top, Width - Padding.Horizontal, Height - Padding.Vertical - 5);
            var flags = TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis | TextFormatFlags.SingleLine |
                        (TextAlign == ContentAlignment.MiddleCenter ? TextFormatFlags.HorizontalCenter : TextFormatFlags.Left);
            TextRenderer.DrawText(g, Text, Font, new Rectangle(tr.X + 1, tr.Y + 1, tr.Width, tr.Height), Theme.Alpha(Theme.Shadow, 255), flags);
            TextRenderer.DrawText(g, Text, Font, tr, ForeColor, flags);
            Theme.Divider(g, Padding.Left, Width - 4, Height - 3);
        }
    }

    /// <summary>Pirinç çerçeveli GroupBox.</summary>
    public class BrassGroupBox : GroupBox
    {
        public BrassGroupBox()
        {
            SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer |
                     ControlStyles.SupportsTransparentBackColor | ControlStyles.ResizeRedraw, true);
            BackColor = Color.Transparent;
            ForeColor = Theme.Gold;
            Font = Theme.Serif(10.5f);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            Theme.HighQuality(g);
            var ts = TextRenderer.MeasureText(g, Text, Font);
            int top = ts.Height / 2;
            var r = new RectangleF(1, top, Width - 3, Height - top - 2);
            using var path = Theme.RoundRect(r, 7);
            using (var fill = new SolidBrush(Theme.Alpha(Theme.Shadow, 90))) g.FillPath(fill, path);
            using (var lg = new LinearGradientBrush(Rectangle.Round(r), Theme.Gold, Theme.GoldDark, 90f))
            using (var pen = new Pen(lg, 1.6f))
                g.DrawPath(pen, path);
            using (var inner = new Pen(Theme.Alpha(Theme.GoldBright, 40), 1f))
            using (var innerPath = Theme.RoundRect(RectangleF.Inflate(r, -3, -3), 5))
                g.DrawPath(inner, innerPath);

            // başlık plakası
            var plate = new Rectangle(12, 0, ts.Width + 8, ts.Height);
            using (var pb = new LinearGradientBrush(plate, Theme.PlateTop, Theme.PlateBottom, 90f))
            using (var pp = Theme.RoundRect(plate, 4))
            {
                g.FillPath(pb, pp);
                using var pen = new Pen(Theme.GoldDark, 1f);
                g.DrawPath(pen, pp);
            }
            TextRenderer.DrawText(g, Text, Font, plate, ForeColor, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine);
        }
    }

    /// <summary>Büyük oyun başlığı: altın serif yazı, gölge ve kabartma; iki yanında çapraz kılıçlar.</summary>
    public class TitleLabel : Control
    {
        public TitleLabel(string text)
        {
            Text = text;
            SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer |
                     ControlStyles.SupportsTransparentBackColor | ControlStyles.ResizeRedraw, true);
            BackColor = Color.Transparent;
            Font = Theme.Serif(24f);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            Theme.HighQuality(g);
            using var path = new GraphicsPath();
            float emSize = g.DpiY * Font.SizeInPoints / 72f;
            path.AddString(Text, Font.FontFamily, (int)Font.Style, emSize, Point.Empty, StringFormat.GenericTypographic);
            var b = path.GetBounds();
            using (var m = new Matrix())
            {
                m.Translate(Width / 2f - b.Width / 2f - b.X, Height / 2f - b.Height / 2f - b.Y);
                path.Transform(m);
            }
            b = path.GetBounds();

            using (var shadow = (GraphicsPath)path.Clone())
            using (var m = new Matrix())
            {
                m.Translate(2.5f, 3f);
                shadow.Transform(m);
                using var sb = new SolidBrush(Theme.Alpha(Theme.Shadow, 170));
                g.FillPath(sb, shadow);
            }
            Theme.Glow(g, path, Theme.Torch, 4, 50);
            using (var fill = new LinearGradientBrush(Rectangle.Round(RectangleF.Inflate(b, 0, 2)), Theme.GoldBright, Theme.GoldDark, 90f))
            {
                fill.InterpolationColors = new ColorBlend
                {
                    Colors = new[] { Theme.Lighten(Theme.GoldBright, 0.3f), Theme.GoldBright, Theme.Gold, Theme.GoldDark },
                    Positions = new[] { 0f, 0.35f, 0.6f, 1f }
                };
                g.FillPath(fill, path);
            }
            using (var outline = new Pen(Theme.GoldOutline, 1.2f)) g.DrawPath(outline, path);

            float cy = b.Y + b.Height / 2;
            DrawCrossedSwords(g, new PointF(b.Left - 26, cy), 18);
            DrawCrossedSwords(g, new PointF(b.Right + 26, cy), 18);
        }

        public static void DrawCrossedSwords(Graphics g, PointF c, float size)
        {
            var state = g.Save();
            foreach (float angle in new[] { -45f, 45f })
            {
                g.Restore(state);
                state = g.Save();
                g.TranslateTransform(c.X, c.Y);
                g.RotateTransform(angle);
                using var blade = new LinearGradientBrush(new RectangleF(-2, -size, 4, size * 1.6f), Theme.Lighten(Theme.Text, 0.4f), Theme.TextDim, 0f);
                g.FillPolygon(blade, new[] { new PointF(-2, size * 0.55f), new PointF(-2, -size * 0.8f), new PointF(0, -size), new PointF(2, -size * 0.8f), new PointF(2, size * 0.55f) });
                using var gold = new SolidBrush(Theme.Gold);
                g.FillRectangle(gold, -size * 0.35f, size * 0.5f, size * 0.7f, 3);
                g.FillRectangle(gold, -1.5f, size * 0.5f + 3, 3, size * 0.35f);
            }
            g.Restore(state);
        }
    }

    /// <summary>Oda kodu: koyu panel üstünde parlayan altın harfler.</summary>
    public class GlowCodeLabel : Control
    {
        public GlowCodeLabel()
        {
            SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer |
                     ControlStyles.SupportsTransparentBackColor | ControlStyles.ResizeRedraw, true);
            BackColor = Color.Transparent;
            Font = Theme.Mono(32f);
        }

        protected override void OnTextChanged(EventArgs e) { Invalidate(); base.OnTextChanged(e); }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            Theme.HighQuality(g);
            var r = new RectangleF(1, 1, Width - 3, Height - 3);
            using (var panel = Theme.RoundRect(r, 8))
            {
                using (var b = new LinearGradientBrush(Rectangle.Round(r), Theme.InsetTop, Theme.InsetBottom, 90f)) g.FillPath(b, panel);
                using (var inner = new Pen(Theme.Alpha(Theme.Shadow, 200), 3f)) g.DrawPath(inner, panel);
                using (var pen = new Pen(Theme.GoldDark, 1.4f)) g.DrawPath(pen, panel);
            }
            if (string.IsNullOrEmpty(Text)) return;
            using var path = new GraphicsPath();
            float emSize = g.DpiY * Font.SizeInPoints / 72f;
            path.AddString(Text, Font.FontFamily, (int)Font.Style, emSize, Point.Empty, StringFormat.GenericTypographic);
            var bb = path.GetBounds();
            using (var m = new Matrix())
            {
                m.Translate(Width / 2f - bb.Width / 2f - bb.X, Height / 2f - bb.Height / 2f - bb.Y);
                path.Transform(m);
            }
            Theme.Glow(g, path, Theme.Torch, 7, 90);
            bb = path.GetBounds();
            using (var fill = new LinearGradientBrush(Rectangle.Round(RectangleF.Inflate(bb, 0, 2)), Theme.Lighten(Theme.GoldBright, 0.35f), Theme.Gold, 90f))
                g.FillPath(fill, path);
        }
    }

    /// <summary>Menü çubuğu renkleri: koyu taş, altın yazı.</summary>
    public class DungeonMenuRenderer : ToolStripProfessionalRenderer
    {
        public DungeonMenuRenderer() : base(new Colors()) { RoundedEdges = false; }

        protected override void OnRenderItemText(ToolStripItemTextRenderEventArgs e)
        {
            e.TextColor = !e.Item.Enabled ? Theme.TextDisabled : e.Item.Selected || e.Item.Pressed ? Theme.GoldBright : Theme.Text;
            base.OnRenderItemText(e);
        }

        protected override void OnRenderArrow(ToolStripArrowRenderEventArgs e)
        {
            e.ArrowColor = Theme.Gold;
            base.OnRenderArrow(e);
        }

        protected override void OnRenderToolStripBackground(ToolStripRenderEventArgs e)
        {
            if (e.ToolStrip is MenuStrip)
            {
                using var b = new LinearGradientBrush(e.AffectedBounds, Theme.MenuTop, Theme.MenuBottom, 90f);
                e.Graphics.FillRectangle(b, e.AffectedBounds);
                Theme.Divider(e.Graphics, 0, e.AffectedBounds.Width, e.AffectedBounds.Bottom - 1);
            }
            else base.OnRenderToolStripBackground(e);
        }

        private class Colors : ProfessionalColorTable
        {
            public override Color MenuStripGradientBegin => Theme.StoneLight;
            public override Color MenuStripGradientEnd => Theme.StoneDark;
            public override Color ToolStripDropDownBackground => Theme.PanelBase;
            public override Color ImageMarginGradientBegin => Theme.PanelDeep;
            public override Color ImageMarginGradientMiddle => Theme.PanelDeep;
            public override Color ImageMarginGradientEnd => Theme.PanelDeep;
            public override Color MenuBorder => Theme.GoldDark;
            public override Color MenuItemBorder => Theme.Gold;
            public override Color MenuItemSelected => Theme.Darken(Theme.Torch, 0.55f);
            public override Color MenuItemSelectedGradientBegin => Theme.Darken(Theme.Torch, 0.5f);
            public override Color MenuItemSelectedGradientEnd => Theme.Darken(Theme.Torch, 0.65f);
            public override Color MenuItemPressedGradientBegin => Theme.PanelDeep;
            public override Color MenuItemPressedGradientMiddle => Theme.PanelDeep;
            public override Color MenuItemPressedGradientEnd => Theme.PanelDeep;
            public override Color SeparatorDark => Theme.GoldDark;
            public override Color SeparatorLight => Theme.PanelDeep;
            public override Color CheckBackground => Theme.Darken(Theme.Gold, 0.3f);
            public override Color CheckSelectedBackground => Theme.Gold;
            public override Color CheckPressedBackground => Theme.Gold;
        }
    }
}
