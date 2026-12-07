using System.Drawing.Drawing2D;

namespace ZindanAvcilari
{
    /// <summary>
    /// Ana menünün zindan arka planı: taş duvar, köşelerden sarkan sarmaşıklar, örümcek ağları,
    /// zincirler ve titreyen duvar meşaleleri. Hepsi kodla çizilir; sabit kısım bir kez çizilip saklanır.
    /// </summary>
    public static class MenuBackdrop
    {
        /// <summary>Hareket etmeyen katman: duvar, kemer gölgesi, sarmaşıklar, ağlar, zincirler, meşale tutacakları.</summary>
        public static Bitmap BuildStatic(Size size, PointF[] torches)
        {
            var bmp = new Bitmap(Math.Max(1, size.Width), Math.Max(1, size.Height));
            using var g = Graphics.FromImage(bmp);
            var r = new Rectangle(Point.Empty, size);
            Theme.PaintSurface(g, r, Surface.Wall);
            Theme.HighQuality(g);

            // tavan ve zemin karartması
            using (var top = new LinearGradientBrush(new Rectangle(0, 0, r.Width, 70), Theme.Alpha(Theme.Shadow, 170), Theme.Alpha(Theme.Shadow, 0), 90f))
                g.FillRectangle(top, 0, 0, r.Width, 70);
            using (var bottom = new LinearGradientBrush(new Rectangle(0, r.Height - 120, r.Width, 120), Theme.Alpha(Theme.Shadow, 0), Theme.Alpha(Theme.Shadow, 200), 90f))
                g.FillRectangle(bottom, 0, r.Height - 120, r.Width, 120);

            // başlığın arkasında derin bir taş kemer
            var arch = new RectangleF(r.Width / 2f - 300, 14, 600, 230);
            using (var archPath = new GraphicsPath())
            {
                archPath.AddArc(arch.X, arch.Y, arch.Width, arch.Height * 1.1f, 180, 180);
                archPath.AddLine(arch.Right, arch.Y + arch.Height * 0.55f, arch.Right, arch.Bottom);
                archPath.AddLine(arch.Right, arch.Bottom, arch.X, arch.Bottom);
                archPath.CloseFigure();
                using var pg = new PathGradientBrush(archPath)
                {
                    CenterPoint = new PointF(r.Width / 2f, arch.Y + 80),
                    CenterColor = Theme.Alpha(Theme.Shadow, 150),
                    SurroundColors = new[] { Theme.Alpha(Theme.Shadow, 0) }
                };
                g.FillPath(pg, archPath);
            }

            DrawChain(g, new PointF(r.Width * 0.30f, 0), 7);
            DrawChain(g, new PointF(r.Width * 0.70f, 0), 5);

            DrawCobweb(g, new PointF(0, 0), 90, flipX: false);
            DrawCobweb(g, new PointF(r.Width, 0), 75, flipX: true);

            var rnd = new Random(1907);
            // köşelerden aşağı ve yana uzanan ana sarmaşıklar
            DrawVine(g, rnd, new PointF(-6, 4), new PointF(60, 40), new PointF(10, 200), new PointF(22, 470), 3.2f);
            DrawVine(g, rnd, new PointF(-4, 10), new PointF(120, 10), new PointF(170, 30), new PointF(250, 6), 2.4f);
            DrawVine(g, rnd, new PointF(r.Width + 6, 6), new PointF(r.Width - 70, 50), new PointF(r.Width - 8, 220), new PointF(r.Width - 26, 430), 3.2f);
            DrawVine(g, rnd, new PointF(r.Width + 4, 12), new PointF(r.Width - 110, 6), new PointF(r.Width - 160, 34), new PointF(r.Width - 240, 8), 2.4f);
            // tavandan sarkan kısa sarmaşıklar
            foreach (var (x, len) in new[] { (r.Width * 0.18f, 70f), (r.Width * 0.24f, 38f), (r.Width * 0.79f, 60f), (r.Width * 0.85f, 95f) })
                DrawVine(g, rnd, new PointF(x, -2), new PointF(x + 12, len * 0.3f), new PointF(x - 10, len * 0.65f), new PointF(x + 4, len), 1.8f);

            foreach (var t in torches) DrawSconce(g, t);
            Theme.Vignette(g, r, 140);
            return bmp;
        }

        /// <summary>Titreyen kısım: duvara vuran ışık ve alev. flicker 0..1 arası.</summary>
        public static void DrawTorchFlame(Graphics g, PointF p, float flicker, float sway)
        {
            Theme.HighQuality(g);
            // duvara vuran sıcak ışık
            float glowR = 92 + flicker * 10;
            using (var glow = new GraphicsPath())
            {
                glow.AddEllipse(p.X - glowR, p.Y - glowR - 24, glowR * 2, glowR * 2);
                using var pg = new PathGradientBrush(glow)
                {
                    CenterPoint = new PointF(p.X, p.Y - 14),
                    CenterColor = Theme.Alpha(Theme.Torch, (int)(78 + flicker * 32)),
                    SurroundColors = new[] { Theme.Alpha(Theme.Torch, 0) }
                };
                g.FillPath(pg, glow);
            }

            // alev: dış, orta ve iç katman
            float h = 34 + flicker * 8;
            DrawFlameLayer(g, p, 15f, h, sway, Theme.Alpha(Theme.FlameOuter, 220));
            DrawFlameLayer(g, new PointF(p.X, p.Y + 1), 10.5f, h * 0.74f, sway * 0.8f, Theme.Alpha(Theme.FlameMid, 235));
            DrawFlameLayer(g, new PointF(p.X, p.Y + 2), 5.5f, h * 0.45f, sway * 0.5f, Theme.Alpha(Theme.FlameCore, 245));

            // kıvılcımlar
            var rnd = new Random((int)(flicker * 1000) + (int)p.X);
            using var spark = new SolidBrush(Theme.Alpha(Theme.FlameCore, 200));
            for (int i = 0; i < 3; i++)
            {
                float sx = p.X + (float)(rnd.NextDouble() - 0.5) * 18 + sway;
                float sy = p.Y - h - (float)rnd.NextDouble() * 22;
                g.FillEllipse(spark, sx, sy, 2.2f, 2.2f);
            }
        }

        /// <summary>Bir meşalenin titreşimle yeniden çizilmesi gereken alan.</summary>
        public static Rectangle FlameBounds(PointF p) => Rectangle.Round(new RectangleF(p.X - 106, p.Y - 132, 212, 212));

        private static void DrawFlameLayer(Graphics g, PointF b, float w, float h, float sway, Color color)
        {
            using var path = new GraphicsPath();
            var tip = new PointF(b.X + sway, b.Y - h);
            path.AddBezier(new PointF(b.X - w, b.Y - 4), new PointF(b.X - w * 1.1f, b.Y - h * 0.5f), new PointF(tip.X - w * 0.3f, tip.Y + h * 0.25f), tip);
            path.AddBezier(tip, new PointF(tip.X + w * 0.3f, tip.Y + h * 0.25f), new PointF(b.X + w * 1.1f, b.Y - h * 0.5f), new PointF(b.X + w, b.Y - 4));
            path.AddArc(b.X - w, b.Y - 4 - w * 0.7f, w * 2, w * 1.4f, 0, 180);
            path.CloseFigure();
            using var br = new SolidBrush(color);
            g.FillPath(br, path);
        }

        /// <summary>Duvara çakılı demir tutacak ve tahta meşale sapı (alevin altı).</summary>
        private static void DrawSconce(Graphics g, PointF p)
        {
            // duvar plakası
            var plate = new RectangleF(p.X - 9, p.Y + 34, 18, 38);
            using (var pb = new LinearGradientBrush(plate, Theme.IronLight, Theme.Iron, 0f)) g.FillRectangle(pb, plate);
            using (var pen = new Pen(Theme.Shadow, 1)) g.DrawRectangle(pen, plate.X, plate.Y, plate.Width, plate.Height);
            using (var rivet = new SolidBrush(Theme.IronLight))
            {
                g.FillEllipse(rivet, p.X - 2, plate.Y + 4, 4, 4);
                g.FillEllipse(rivet, p.X - 2, plate.Bottom - 8, 4, 4);
            }
            // tahta sap (aşağı doğru incelir)
            using (var handle = new GraphicsPath())
            {
                handle.AddPolygon(new[] { new PointF(p.X - 7, p.Y + 2), new PointF(p.X + 7, p.Y + 2), new PointF(p.X + 3.5f, p.Y + 58), new PointF(p.X - 3.5f, p.Y + 58) });
                using var wb = new LinearGradientBrush(new RectangleF(p.X - 7, p.Y, 14, 60), Theme.Wood, Theme.WoodDark, 0f);
                g.FillPath(wb, handle);
            }
            // demir halka ve kase
            using (var ring = new Pen(Theme.Iron, 4)) g.DrawLine(ring, p.X - 10, p.Y + 40, p.X + 10, p.Y + 40);
            var cup = new RectangleF(p.X - 12, p.Y - 6, 24, 14);
            using (var cb = new LinearGradientBrush(cup, Theme.IronLight, Theme.Iron, 90f)) g.FillPie(cb, cup.X, cup.Y - 7, cup.Width, cup.Height + 7, 0, 180);
            using (var edge = new Pen(Theme.Shadow, 1)) g.DrawArc(edge, cup.X, cup.Y - 7, cup.Width, cup.Height + 7, 0, 180);
            // isli duvar
            using var soot = new GraphicsPath();
            soot.AddEllipse(p.X - 22, p.Y - 90, 44, 70);
            using var sb = new PathGradientBrush(soot) { CenterColor = Theme.Alpha(Theme.Shadow, 70), SurroundColors = new[] { Theme.Alpha(Theme.Shadow, 0) } };
            g.FillPath(sb, soot);
        }

        /// <summary>Bezier eğrisi boyunca gövde, yapraklar ve kıvrık filizlerden oluşan sarmaşık.</summary>
        private static void DrawVine(Graphics g, Random rnd, PointF a, PointF c1, PointF c2, PointF b, float width)
        {
            using var stem = new GraphicsPath();
            stem.AddBezier(a, c1, c2, b);
            using (var shadow = new Pen(Theme.Alpha(Theme.Shadow, 120), width + 2) { StartCap = LineCap.Round, EndCap = LineCap.Round })
                g.DrawPath(shadow, stem);
            using (var pen = new Pen(Theme.VineStem, width) { StartCap = LineCap.Round, EndCap = LineCap.Round })
                g.DrawPath(pen, stem);

            using var flat = (GraphicsPath)stem.Clone();
            flat.Flatten(null, 0.5f);
            var pts = flat.PathPoints;
            float dist = 0, next = 6;
            int side = 1;
            for (int i = 1; i < pts.Length; i++)
            {
                float dx = pts[i].X - pts[i - 1].X, dy = pts[i].Y - pts[i - 1].Y;
                dist += MathF.Sqrt(dx * dx + dy * dy);
                if (dist < next) continue;
                next = dist + 9 + (float)rnd.NextDouble() * 9;
                float ang = MathF.Atan2(dy, dx) * 180f / MathF.PI;
                float size = 6 + (float)rnd.NextDouble() * 5 * Math.Min(1f, width / 2.4f);
                DrawLeaf(g, pts[i], ang + side * (50 + (float)rnd.NextDouble() * 30), size, rnd);
                if (rnd.NextDouble() < 0.12) DrawTendril(g, pts[i], ang + side * 70, rnd);
                side = -side;
            }
        }

        private static void DrawLeaf(Graphics g, PointF at, float angle, float size, Random rnd)
        {
            var state = g.Save();
            g.TranslateTransform(at.X, at.Y);
            g.RotateTransform(angle);
            using var leaf = new GraphicsPath();
            leaf.AddBezier(0, 0, size * 0.4f, -size * 0.55f, size * 1.1f, -size * 0.35f, size * 1.4f, 0);
            leaf.AddBezier(size * 1.4f, 0, size * 1.1f, size * 0.35f, size * 0.4f, size * 0.55f, 0, 0);
            var light = rnd.NextDouble() < 0.3 ? Theme.VineLeafLight : Theme.VineLeaf;
            using (var br = new LinearGradientBrush(new RectangleF(0, -size, size * 1.4f + 1, size * 2), light, Theme.VineLeafDark, 90f))
                g.FillPath(br, leaf);
            using (var vein = new Pen(Theme.Alpha(Theme.VineStem, 200), 0.8f)) g.DrawLine(vein, 0, 0, size * 1.2f, 0);
            g.Restore(state);
        }

        private static void DrawTendril(Graphics g, PointF at, float angle, Random rnd)
        {
            var state = g.Save();
            g.TranslateTransform(at.X, at.Y);
            g.RotateTransform(angle);
            using var pen = new Pen(Theme.VineStem, 1f);
            g.DrawBezier(pen, 0, 0, 8, -2, 12, 6, 7, 8);
            g.DrawArc(pen, 4, 4, 5, 5, 0, 300);
            g.Restore(state);
        }

        private static void DrawCobweb(Graphics g, PointF corner, float size, bool flipX)
        {
            using var pen = new Pen(Theme.Alpha(Theme.Cobweb, 55), 0.8f);
            float sx = flipX ? -1 : 1;
            const int spokes = 6;
            var ends = new PointF[spokes];
            for (int i = 0; i < spokes; i++)
            {
                double a = Math.PI / 2 * i / (spokes - 1);
                ends[i] = new PointF(corner.X + sx * (float)Math.Cos(a) * size, corner.Y + (float)Math.Sin(a) * size);
                g.DrawLine(pen, corner, ends[i]);
            }
            for (float t = 0.25f; t <= 1f; t += 0.22f)
                for (int i = 0; i < spokes - 1; i++)
                {
                    var p1 = Lerp(corner, ends[i], t);
                    var p2 = Lerp(corner, ends[i + 1], t);
                    var mid = Lerp(corner, Lerp(p1, p2, 0.5f), 0.9f);   // ağ iplikleri hafif içe sarkar
                    g.DrawBezier(pen, p1, mid, mid, p2);
                }
        }

        private static PointF Lerp(PointF a, PointF b, float t) => new(a.X + (b.X - a.X) * t, a.Y + (b.Y - a.Y) * t);

        private static void DrawChain(Graphics g, PointF top, int links)
        {
            using var pen = new Pen(Theme.Iron, 2.6f);
            using var hi = new Pen(Theme.Alpha(Theme.IronLight, 160), 1f);
            for (int i = 0; i < links; i++)
            {
                float y = top.Y + i * 11;
                if (i % 2 == 0)
                {
                    g.DrawEllipse(pen, top.X - 4, y, 8, 14);
                    g.DrawArc(hi, top.X - 3, y + 1, 6, 12, 200, 80);
                }
                else g.DrawLine(pen, top.X, y + 1, top.X, y + 13);
            }
        }
    }
}
