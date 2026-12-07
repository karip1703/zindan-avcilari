using System.Drawing.Drawing2D;
using System.Media;

namespace ZindanAvcilari
{
    /// <summary>Uyarı kutusunun türü: ikon, renk ve ses buna göre seçilir.</summary>
    public enum MessageKind { Info, Question, Warning, Error, Victory }

    /// <summary>
    /// Windows'un düz MessageBox'ı yerine temaya uygun uyarı kutusu.
    /// Çerçevesiz pencere; pirinç kenar, başlık plakası ve kodla çizilen madalyon ikon.
    /// </summary>
    public static class DungeonMessage
    {
        /// <summary>Tek "Tamam" düğmeli bilgi kutusu.</summary>
        public static void Show(IWin32Window owner, string text, string title = null, MessageKind kind = MessageKind.Info)
        {
            using var f = new DungeonMessageForm(text, title ?? L.T("Zindan Avcıları", "Dungeon Hunters"), kind, L.T("Tamam", "OK"), null);
            f.ShowDialog(owner);
        }

        /// <summary>Evet/Hayır sorusu. Evet seçilirse true döner.</summary>
        public static bool Ask(IWin32Window owner, string text, string title, MessageKind kind = MessageKind.Question,
            string yes = null, string no = null)
        {
            using var f = new DungeonMessageForm(text, title, kind, yes ?? L.T("Evet", "Yes"), no ?? L.T("Hayır", "No"));
            return f.ShowDialog(owner) == DialogResult.OK;
        }
    }

    internal class DungeonMessageForm : ThemedForm
    {
        private const int Pad = 22, TitleH = 46, IconSize = 64, ButtonH = 38;
        private readonly MessageKind kind;
        private readonly string message;
        private readonly Rectangle textRect, iconRect;
        private Point dragStart;
        private bool dragging;

        public DungeonMessageForm(string text, string title, MessageKind kind, string okText, string cancelText)
        {
            this.kind = kind;
            message = L.Pick(text) ?? "";   // iki dilli metinse o anki dili göster
            Text = title;
            FormBorderStyle = FormBorderStyle.None;
            ShowInTaskbar = false;
            KeyPreview = true;
            Surface = Surface.Panel;

            // Metin alanının yüksekliği yazıya göre hesaplanır
            const int width = 460;
            int textW = width - Pad * 3 - IconSize;
            var font = Theme.Body(10.5f);
            var measured = TextRenderer.MeasureText(message, font, new Size(textW, int.MaxValue),
                TextFormatFlags.WordBreak | TextFormatFlags.NoPrefix | TextFormatFlags.TextBoxControl);
            int bodyH = Math.Max(IconSize, measured.Height);
            ClientSize = new Size(width, TitleH + Pad + bodyH + Pad + ButtonH + Pad);
            iconRect = new Rectangle(Pad, TitleH + Pad, IconSize, IconSize);
            textRect = new Rectangle(Pad * 2 + IconSize, TitleH + Pad + Math.Max(0, (IconSize - measured.Height) / 2), textW, measured.Height + 4);
            Font = font;

            // Düğmeler sağ altta
            int by = ClientSize.Height - Pad - ButtonH, right = ClientSize.Width - Pad;
            var ok = new DungeonButton(okText, cancelText == null ? Theme.AccentGold : Theme.AccentPlay)
            {
                Size = new Size(110, ButtonH), Font = Theme.Serif(10.5f), DialogResult = DialogResult.OK
            };
            if (cancelText != null)
            {
                var cancel = new DungeonButton(cancelText, Theme.AccentDanger)
                {
                    Size = new Size(110, ButtonH), Font = Theme.Serif(10.5f), DialogResult = DialogResult.Cancel,
                    Location = new Point(right - 110, by)
                };
                ok.Location = new Point(right - 110 - 10 - 110, by);
                Controls.Add(cancel);
                CancelButton = cancel;
            }
            else
            {
                ok.Location = new Point(right - 110, by);
                CancelButton = ok;
            }
            Controls.Add(ok);
            AcceptButton = ok;
        }

        // Çerçevesiz pencereye gölge
        protected override CreateParams CreateParams
        {
            get
            {
                var cp = base.CreateParams;
                cp.ClassStyle |= 0x20000; // CS_DROPSHADOW
                return cp;
            }
        }

        protected override void OnLoad(EventArgs e)
        {
            StartPosition = Owner != null ? FormStartPosition.CenterParent : FormStartPosition.CenterScreen;
            base.OnLoad(e);
        }

        protected override void OnShown(EventArgs e)
        {
            base.OnShown(e);
            switch (kind)
            {
                case MessageKind.Warning: SystemSounds.Exclamation.Play(); break;
                case MessageKind.Error: SystemSounds.Hand.Play(); break;
                case MessageKind.Victory: SystemSounds.Asterisk.Play(); break;
            }
        }

        // Başlık plakasından tutup sürükleme
        protected override void OnMouseDown(MouseEventArgs e)
        {
            base.OnMouseDown(e);
            if (e.Button == MouseButtons.Left && e.Y < TitleH) { dragging = true; dragStart = e.Location; }
        }

        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            if (dragging) Location = new Point(Location.X + e.X - dragStart.X, Location.Y + e.Y - dragStart.Y);
        }

        protected override void OnMouseUp(MouseEventArgs e) { base.OnMouseUp(e); dragging = false; }

        private Color KindAccent => kind switch
        {
            MessageKind.Question => Theme.AccentTurn,
            MessageKind.Warning => Theme.Torch,
            MessageKind.Error => Theme.BloodBright,
            MessageKind.Victory => Theme.GoldBright,
            _ => Theme.Gold
        };

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            Theme.HighQuality(g);
            var r = ClientRectangle;
            if (kind == MessageKind.Victory) Theme.TorchLight(g, r, 1.2f);

            // Başlık plakası
            var titleRect = new Rectangle(0, 0, r.Width, TitleH);
            using (var lg = new LinearGradientBrush(titleRect, Theme.PlateTop, Theme.PlateBottom, 90f))
                g.FillRectangle(lg, titleRect);
            using (var accentPen = new Pen(Theme.Alpha(KindAccent, 200), 2))
                g.DrawLine(accentPen, 0, TitleH - 1, r.Width, TitleH - 1);
            TextRenderer.DrawText(g, Text, Theme.Serif(12.5f), new Rectangle(0, 0, r.Width, TitleH - 4), Theme.GoldBright,
                TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPrefix | TextFormatFlags.EndEllipsis);
            Theme.Divider(g, r.Width / 2 - 90, r.Width / 2 + 90, TitleH - 7);

            // Madalyon ikon
            DrawMedallion(g, iconRect);

            // Mesaj
            TextRenderer.DrawText(g, message, Font, textRect, Theme.Text,
                TextFormatFlags.WordBreak | TextFormatFlags.NoPrefix | TextFormatFlags.TextBoxControl);

            // Pirinç çerçeve (dışta koyu, içte parlak)
            using (var outer = new Pen(Theme.GoldDark, 3))
                g.DrawRectangle(outer, 1, 1, r.Width - 3, r.Height - 3);
            using (var inner = new Pen(Theme.Alpha(Theme.Gold, 170), 1))
                g.DrawRectangle(inner, 4, 4, r.Width - 9, r.Height - 9);
            // Köşe perçinleri
            foreach (var p in new[] { new Point(9, 9), new Point(r.Width - 10, 9), new Point(9, r.Height - 10), new Point(r.Width - 10, r.Height - 10) })
            {
                using var rb = new LinearGradientBrush(new Rectangle(p.X - 3, p.Y - 3, 6, 6), Theme.GoldBright, Theme.GoldDark, 45f);
                g.FillEllipse(rb, p.X - 3, p.Y - 3, 6, 6);
            }
            base.OnPaint(e);
        }

        private void DrawMedallion(Graphics g, Rectangle rc)
        {
            var accent = KindAccent;
            using var circle = new GraphicsPath();
            circle.AddEllipse(rc);
            Theme.Glow(g, circle, accent, 6, 70);

            using (var pg = new PathGradientBrush(circle)
            {
                CenterPoint = new PointF(rc.X + rc.Width * 0.38f, rc.Y + rc.Height * 0.35f),
                CenterColor = Theme.Lighten(accent, 0.25f),
                SurroundColors = new[] { Theme.Darken(accent, 0.55f) }
            })
                g.FillPath(pg, circle);

            using (var ring = new Pen(Theme.GoldBright, 2.5f)) g.DrawEllipse(ring, Rectangle.Inflate(rc, -1, -1));
            using (var ring2 = new Pen(Theme.Alpha(Theme.GoldDark, 220), 1.5f)) g.DrawEllipse(ring2, Rectangle.Inflate(rc, -6, -6));

            if (kind == MessageKind.Victory)
            {
                DrawCrown(g, rc);
                return;
            }

            string glyph = kind switch
            {
                MessageKind.Question => "?",
                MessageKind.Warning => "!",
                MessageKind.Error => "✕",
                _ => "i"
            };
            var font = kind is MessageKind.Error or MessageKind.Victory ? Theme.Body(24f, FontStyle.Bold) : Theme.Serif(26f);
            var shadowRect = rc; shadowRect.Offset(1, 2);
            const TextFormatFlags flags = TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPadding;
            TextRenderer.DrawText(g, glyph, font, shadowRect, Theme.Alpha(Theme.Shadow, 255), flags);
            TextRenderer.DrawText(g, glyph, font, rc, Theme.ParchmentLight, flags);
        }

        /// <summary>Zafer kutusu için kodla çizilen taç.</summary>
        private static void DrawCrown(Graphics g, Rectangle rc)
        {
            float cx = rc.X + rc.Width / 2f, cy = rc.Y + rc.Height / 2f, w = rc.Width * 0.56f, h = rc.Height * 0.42f;
            float l = cx - w / 2, r = cx + w / 2, top = cy - h / 2 + 1, bottom = cy + h / 2 + 1;
            using var crown = new GraphicsPath();
            crown.AddPolygon(new[]
            {
                new PointF(l, bottom), new PointF(l - 2, top + h * 0.15f), new PointF(l + w * 0.27f, top + h * 0.55f),
                new PointF(cx, top - 2), new PointF(r - w * 0.27f, top + h * 0.55f), new PointF(r + 2, top + h * 0.15f),
                new PointF(r, bottom)
            });
            using (var m = new Matrix()) { m.Translate(1, 2); using var shadow = (GraphicsPath)crown.Clone(); shadow.Transform(m); using var sb = new SolidBrush(Theme.Alpha(Theme.Shadow, 150)); g.FillPath(sb, shadow); }
            using (var fill = new LinearGradientBrush(new RectangleF(l, top - 2, w, h + 4), Theme.Lighten(Theme.GoldBright, 0.35f), Theme.GoldDark, 90f))
                g.FillPath(fill, crown);
            using (var pen = new Pen(Theme.GoldOutline, 1.4f)) g.DrawPath(pen, crown);
            // taç bandı ve mücevherler
            using (var band = new SolidBrush(Theme.GoldDark)) g.FillRectangle(band, l, bottom - h * 0.22f, w, h * 0.22f);
            using var jewel = new SolidBrush(Theme.BloodBright);
            foreach (var x in new[] { l + w * 0.2f, cx, r - w * 0.2f })
                g.FillEllipse(jewel, x - 2.5f, bottom - h * 0.11f - 2.5f, 5, 5);
            using var tip = new SolidBrush(Theme.ParchmentLight);
            foreach (var p in new[] { new PointF(l - 2, top + h * 0.15f), new PointF(cx, top - 2), new PointF(r + 2, top + h * 0.15f) })
                g.FillEllipse(tip, p.X - 2.5f, p.Y - 2.5f, 5, 5);
        }
    }
}
