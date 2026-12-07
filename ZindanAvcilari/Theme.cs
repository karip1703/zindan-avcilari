using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;

namespace ZindanAvcilari
{
    /// <summary>Yüzey türleri: hangi dokunun çizileceğini belirler.</summary>
    public enum Surface
    {
        Wall,    // taş duvar: blok derzleri + vinyet (ana zemin, pencereler)
        Panel,   // is tutmuş taş panel: düz, kenarlarda iç gölge
        Floor,   // zindan zemini: büyük kaldırım taşları + ortada meşale ışığı
        Plate    // metal/taş plaka (oyuncu kutusu)
    }

    /// <summary>
    /// "Karanlık zindan" teması: bütün renkler, fontlar ve kodla üretilen dokular burada.
    /// Paleti değiştirmek için sadece aşağıdaki PALET bölümünü düzenlemek yeterli.
    /// </summary>
    public static class Theme
    {
        // =================================================================== PALET
        // --- Taş zemin
        public static readonly Color StoneDark = Hex("#15130F");     // en koyu taş (gradient alt)
        public static readonly Color StoneLight = Hex("#2A251E");    // açık taş (gradient üst)
        public static readonly Color PanelBase = Hex("#221E18");     // panel yüzeyi
        public static readonly Color PanelDeep = Hex("#17140F");     // panel iç gölgesi
        public static readonly Color FloorBase = Hex("#1B1813");     // savaş alanı zemini
        public static readonly Color Mortar = Hex("#0B0A08");        // taş derzleri

        // --- Vurgular
        public static readonly Color Gold = Hex("#C9A227");          // eski altın / pirinç
        public static readonly Color GoldBright = Hex("#E8C766");    // parlak altın
        public static readonly Color GoldDark = Hex("#7A5F14");      // koyu pirinç (gölge)
        public static readonly Color Torch = Hex("#E07B24");         // meşale ışığı (hover, glow)
        public static readonly Color Blood = Hex("#8E1B1B");         // tehlike / savaş
        public static readonly Color BloodBright = Hex("#C23A2E");

        // --- Metin
        public static readonly Color Text = Hex("#E9DDC0");          // parşömen beji
        public static readonly Color TextDim = Hex("#A89A7E");       // ikincil metin
        public static readonly Color TextDisabled = Hex("#6B6252");

        // --- Parşömen (kart, günlük, liste kutuları)
        public static readonly Color ParchmentLight = Hex("#EFE2C4");
        public static readonly Color ParchmentDark = Hex("#D9C49A");
        public static readonly Color ParchmentEdge = Hex("#A8875A");
        public static readonly Color Ink = Hex("#3B2E1E");           // parşömen üstündeki metin
        public static readonly Color InkDim = Hex("#6E5A40");

        // --- Durum renkleri
        public static readonly Color Win = Hex("#9CCB6B");           // kazanıyor
        public static readonly Color Lose = Hex("#E0705F");          // kaybediyor
        public static readonly Color EscapeGlow = Hex("#7FBF6A");    // zar: kaçtı
        public static readonly Color CaughtGlow = Hex("#C8483A");    // zar: yakalandı
        public static readonly Color Curse = Hex("#B98BD6");         // lanet cezası yazısı
        public static readonly Color DeadStone = Hex("#3A3836");

        // --- Günlük (parşömen üstünde mürekkep tonları)
        public static readonly Color LogTurn = Hex("#2C4A6B");
        public static readonly Color LogCombat = Hex("#8E1B1B");
        public static readonly Color LogWin = Hex("#3E6B2A");
        public static readonly Color LogDeath = Hex("#6B1010");

        // --- Işık ve gölge (saydamlıkla kullanılır)
        public static readonly Color Shadow = Color.Black;
        public static readonly Color Highlight = Color.White;

        // --- Düğme / plaka / zar yüzeyleri
        public static readonly Color ButtonTop = Hex("#4A4237");
        public static readonly Color ButtonBottom = Hex("#1C1813");
        public static readonly Color ButtonOffTop = Hex("#2B2721");
        public static readonly Color ButtonOffBottom = Hex("#1A1814");
        public static readonly Color PlateTop = Hex("#2E2820");      // küçük başlık plakaları
        public static readonly Color PlateBottom = Hex("#1A1612");
        public static readonly Color MetalTop = Hex("#3A332A");      // oyuncu kutusu metali
        public static readonly Color MetalBottom = Hex("#1E1A15");
        public static readonly Color InsetTop = Hex("#0E0C09");      // oda kodu paneli
        public static readonly Color InsetBottom = Hex("#1F1A14");
        public static readonly Color MenuTop = Hex("#2A241C");
        public static readonly Color MenuBottom = Hex("#14110D");
        public static readonly Color GoldOutline = Hex("#3A2A08");   // başlık yazısının dış çizgisi
        public static readonly Color DiceIvory = Hex("#F6EEDC");
        public static readonly Color DiceIvoryDark = Hex("#C9B994");
        public static readonly Color DiceEdge = Hex("#8A7A58");
        public static readonly Color DicePip = Hex("#2A1E14");
        public static readonly Color Scorch = Hex("#6B4A22");        // parşömen kenar kararması
        public static readonly Color Steel = Hex("#9AA4AD");         // ikon kılıcı

        // --- Düğme anlam renkleri (eski renk ayrımı korunuyor)
        public static readonly Color AccentDoor = Hex("#B5541E");    // kapıyı tekmele
        public static readonly Color AccentDanger = Hex("#A82424");  // bela ara, savaşı bitir
        public static readonly Color AccentGold = Hex("#C9A227");    // yağmala, sat
        public static readonly Color AccentTurn = Hex("#3C6E9E");    // turu bitir, yardım
        public static readonly Color AccentPlay = Hex("#4F8A3A");    // kart oyna, katıl
        public static readonly Color AccentDonate = Hex("#7E3FA6");  // bağış
        public static readonly Color AccentMagic = Hex("#1E8A8F");   // yetenek
        public static readonly Color AccentHost = Hex("#3C6E9E");    // oda kur
        public static readonly Color AccentDiscard = Hex("#5E5A54"); // kart at

        // --- Ana menü: sarmaşık ve meşale
        public static readonly Color VineStem = Hex("#2C3F1E");
        public static readonly Color VineLeafDark = Hex("#33552A");
        public static readonly Color VineLeaf = Hex("#5B8A3C");
        public static readonly Color VineLeafLight = Hex("#86B35A");
        public static readonly Color Iron = Hex("#3B3733");
        public static readonly Color IronLight = Hex("#6E665C");
        public static readonly Color Wood = Hex("#5A3B1E");
        public static readonly Color WoodDark = Hex("#2E1E0F");
        public static readonly Color FlameOuter = Hex("#C2410C");
        public static readonly Color FlameMid = Hex("#F28C28");
        public static readonly Color FlameCore = Hex("#FFF0B8");
        public static readonly Color Cobweb = Hex("#CFC8B8");

        // --- Seçili kart rengi seçenekleri (Ayarlar → Seçili kart rengi)
        public static readonly (string name, Color color)[] SelectionPresets =
        {
            ("Altın", Hex("#E8C766")),
            ("Kızıl", Hex("#E0473A")),
            ("Zümrüt", Hex("#4FD08A")),
            ("Buz Mavisi", Hex("#5EC8F2")),
            ("Büyü Moru", Hex("#B57BFF")),
            ("Kemik Beyazı", Hex("#F4F1E8")),
        };

        /// <summary>Renk seçeneğinin o anki dildeki adı.</summary>
        public static string PresetName(string name) => !L.En ? name : name switch
        {
            "Altın" => "Gold",
            "Kızıl" => "Crimson",
            "Zümrüt" => "Emerald",
            "Buz Mavisi" => "Ice Blue",
            "Büyü Moru" => "Arcane Purple",
            "Kemik Beyazı" => "Bone White",
            _ => name
        };

        /// <summary>Seçili kartın kenar ve parıltı rengi (kullanıcı ayarlar menüsünden değiştirir).</summary>
        public static Color Selection { get; set; } = Hex("#E8C766");

        /// <summary>Seçili kartın dış parıltısı: varsayılan altında meşale turuncusu, diğerlerinde seçilen renk.</summary>
        public static Color SelectionGlow => Selection.ToArgb() == SelectionPresets[0].color.ToArgb() ? Torch : Selection;

        // --- Kart türleri (daha doygun, karanlık tonlar)
        public static Color KindColor(CardKind k) => k switch
        {
            CardKind.Monster => Hex("#8E1B1B"),
            CardKind.Curse => Hex("#5A1F7A"),
            CardKind.Race => Hex("#2F6B2A"),
            CardKind.Class => Hex("#1F4F8A"),
            CardKind.Enhancer => Hex("#A8460F"),
            CardKind.WanderingMonster => Hex("#5E3A22"),
            CardKind.Item => Hex("#8A6410"),
            CardKind.OneShot => Hex("#0F6468"),
            CardKind.LevelUp => Hex("#A07A08"),
            _ => TextDim
        };

        /// <summary>Kart çerçevesi: canavarlar kan kırmızısı, hazineler altın, diğerleri koyu kahve.</summary>
        public static Color CardFrame(CardKind k) => k switch
        {
            CardKind.Monster or CardKind.Curse or CardKind.WanderingMonster => Hex("#6E1A16"),
            CardKind.Item or CardKind.OneShot or CardKind.LevelUp => Hex("#9C7A1E"),
            _ => Hex("#5C4528")
        };

        // =================================================================== FONTLAR

        private static readonly string SerifFamily = PickFamily("Palatino Linotype", "Book Antiqua", "Georgia", "Cambria");
        private static readonly string BodyFamily = PickFamily("Segoe UI", "Tahoma", "Arial");
        private static readonly string MonoFamily = PickFamily("Consolas", "Courier New");
        private static readonly Dictionary<string, Font> fontCache = new();

        private static string PickFamily(params string[] names)
        {
            try
            {
                using var installed = new InstalledFontCollection();
                var have = installed.Families.Select(f => f.Name).ToHashSet(StringComparer.OrdinalIgnoreCase);
                foreach (var n in names) if (have.Contains(n)) return n;
            }
            catch { /* yoksay */ }
            return FontFamily.GenericSansSerif.Name;
        }

        private static Font Cached(string family, float size, FontStyle style)
        {
            string key = $"{family}|{size}|{style}";
            if (!fontCache.TryGetValue(key, out var f))
            {
                try { f = new Font(family, size, style); }
                catch { f = new Font(FontFamily.GenericSansSerif, size, style); }
                fontCache[key] = f;
            }
            return f;
        }

        /// <summary>Başlıklar için "ortaçağ" hissi veren serif font.</summary>
        public static Font Serif(float size, FontStyle style = FontStyle.Bold) => Cached(SerifFamily, size, style);
        /// <summary>Gövde metni: okunaklı sans-serif.</summary>
        public static Font Body(float size, FontStyle style = FontStyle.Regular) => Cached(BodyFamily, size, style);
        public static Font Mono(float size, FontStyle style = FontStyle.Bold) => Cached(MonoFamily, size, style);

        // =================================================================== YARDIMCILAR

        public static Color Hex(string hex)
        {
            hex = hex.TrimStart('#');
            return Color.FromArgb(Convert.ToInt32(hex.Substring(0, 2), 16), Convert.ToInt32(hex.Substring(2, 2), 16), Convert.ToInt32(hex.Substring(4, 2), 16));
        }

        public static Color Alpha(Color c, int a) => Color.FromArgb(Math.Clamp(a, 0, 255), c);

        public static Color Mix(Color a, Color b, float t)
        {
            t = Math.Clamp(t, 0f, 1f);
            return Color.FromArgb((int)(a.R + (b.R - a.R) * t), (int)(a.G + (b.G - a.G) * t), (int)(a.B + (b.B - a.B) * t));
        }

        public static Color Darken(Color c, float t) => Mix(c, Color.Black, t);
        public static Color Lighten(Color c, float t) => Mix(c, Color.White, t);

        public static GraphicsPath RoundRect(RectangleF r, float rad)
        {
            var p = new GraphicsPath();
            float d = Math.Max(1f, rad * 2);
            p.AddArc(r.X, r.Y, d, d, 180, 90);
            p.AddArc(r.Right - d, r.Y, d, d, 270, 90);
            p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90);
            p.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
            p.CloseFigure();
            return p;
        }

        public static void HighQuality(Graphics g)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.TextRenderingHint = TextRenderingHint.ClearTypeGridFit;
            g.PixelOffsetMode = PixelOffsetMode.HighQuality;
        }

        /// <summary>Bir yolun etrafına dışa doğru yumuşak ışık (glow) çizer.</summary>
        public static void Glow(Graphics g, GraphicsPath path, Color color, int size, int maxAlpha = 110)
        {
            for (int i = size; i >= 1; i--)
            {
                int a = (int)(maxAlpha * Math.Pow(1.0 - (double)i / (size + 1), 2));
                using var pen = new Pen(Alpha(color, a), i * 2) { LineJoin = LineJoin.Round };
                g.DrawPath(pen, path);
            }
        }

        /// <summary>Eliptik vinyet: kenarları karartır.</summary>
        public static void Vignette(Graphics g, Rectangle r, int strength)
        {
            if (r.Width < 4 || r.Height < 4) return;
            using var path = new GraphicsPath();
            var e = RectangleF.Inflate(r, r.Width * 0.22f, r.Height * 0.32f);
            path.AddEllipse(e);
            using var pg = new PathGradientBrush(path)
            {
                CenterColor = Color.Transparent,
                SurroundColors = new[] { Alpha(Color.Black, strength) },
                FocusScales = new PointF(0.55f, 0.45f)
            };
            g.FillRectangle(pg, r);
        }

        /// <summary>Merkezde sıcak meşale ışığı (radyal gradient).</summary>
        public static void TorchLight(Graphics g, Rectangle r, float intensity = 1f)
        {
            if (r.Width < 4 || r.Height < 4) return;
            using var path = new GraphicsPath();
            var e = new RectangleF(r.X + r.Width * 0.1f, r.Y - r.Height * 0.15f, r.Width * 0.8f, r.Height * 1.2f);
            path.AddEllipse(e);
            using var pg = new PathGradientBrush(path)
            {
                CenterColor = Alpha(Torch, (int)(70 * intensity)),
                SurroundColors = new[] { Alpha(Torch, 0) },
                FocusScales = new PointF(0.15f, 0.15f)
            };
            g.FillEllipse(pg, e);
        }

        /// <summary>Altın renkli, süslü ayraç çizgisi (ortada küçük elmas).</summary>
        public static void Divider(Graphics g, int x1, int x2, int y)
        {
            if (x2 - x1 < 10) return;
            using (var lg = new LinearGradientBrush(new Point(x1, y), new Point(x2, y), Alpha(Gold, 0), Alpha(Gold, 0)))
            {
                var blend = new ColorBlend
                {
                    Colors = new[] { Alpha(Gold, 0), Alpha(Gold, 200), Alpha(GoldBright, 230), Alpha(Gold, 200), Alpha(Gold, 0) },
                    Positions = new[] { 0f, 0.2f, 0.5f, 0.8f, 1f }
                };
                lg.InterpolationColors = blend;
                using var pen = new Pen(lg, 1f);
                g.DrawLine(pen, x1, y, x2, y);
            }
            int cx = x1 + Math.Min(60, (x2 - x1) / 2);
            var diamond = new[] { new PointF(cx, y - 3), new PointF(cx + 3, y), new PointF(cx, y + 3), new PointF(cx - 3, y) };
            using var b = new SolidBrush(GoldBright);
            g.FillPolygon(b, diamond);
        }

        // =================================================================== DOKULAR (kodla üretilir, önbelleğe alınır)

        private static readonly Dictionary<(Surface, int, int), Bitmap> surfaceCache = new();
        private static readonly Dictionary<(int, int, int), Bitmap> parchmentCache = new();

        /// <summary>Bir yüzeyi dokusuyla çizer. Doku boyuta göre bir kez üretilip saklanır.</summary>
        public static void PaintSurface(Graphics g, Rectangle r, Surface kind)
        {
            if (r.Width <= 0 || r.Height <= 0) return;
            var bmp = GetSurface(kind, r.Width, r.Height);
            var old = g.InterpolationMode;
            g.InterpolationMode = InterpolationMode.NearestNeighbor;
            g.DrawImageUnscaled(bmp, r.X, r.Y);
            g.InterpolationMode = old;
        }

        private static Bitmap GetSurface(Surface kind, int w, int h)
        {
            var key = (kind, w, h);
            if (surfaceCache.TryGetValue(key, out var bmp)) return bmp;
            if (surfaceCache.Count > 40)
            {
                foreach (var b in surfaceCache.Values) b.Dispose();
                surfaceCache.Clear();
            }
            bmp = BuildSurface(kind, w, h);
            surfaceCache[key] = bmp;
            return bmp;
        }

        private static Bitmap BuildSurface(Surface kind, int w, int h)
        {
            var bmp = new Bitmap(w, h, PixelFormat.Format32bppPArgb);
            using var g = Graphics.FromImage(bmp);
            g.SmoothingMode = SmoothingMode.AntiAlias;
            var r = new Rectangle(0, 0, w, h);
            var rnd = new Random(1234 + (int)kind * 97);

            switch (kind)
            {
                case Surface.Wall:
                    using (var bg = new LinearGradientBrush(r, StoneLight, StoneDark, 90f)) g.FillRectangle(bg, r);
                    DrawBlocks(g, r, rnd, 34, 70, 120, 34);
                    Noise(g, r, rnd, w * h / 45, 22);
                    Vignette(g, r, 190);
                    break;

                case Surface.Panel:
                    using (var bg = new LinearGradientBrush(r, Lighten(PanelBase, 0.04f), Darken(PanelBase, 0.15f), 90f)) g.FillRectangle(bg, r);
                    Noise(g, r, rnd, w * h / 40, 18);
                    InnerShadow(g, r, 14, 150);
                    break;

                case Surface.Floor:
                    using (var bg = new SolidBrush(FloorBase)) g.FillRectangle(bg, r);
                    DrawBlocks(g, r, rnd, 64, 90, 160, 24);
                    Noise(g, r, rnd, w * h / 35, 20);
                    TorchLight(g, r, 1.1f);
                    InnerShadow(g, r, 18, 170);
                    break;

                case Surface.Plate:
                    using (var bg = new LinearGradientBrush(r, MetalTop, MetalBottom, 90f)) g.FillRectangle(bg, r);
                    // fırçalanmış metal çizgileri
                    for (int y = 0; y < h; y += 2)
                    {
                        using var pen = new Pen(Alpha(Color.White, rnd.Next(3, 12)));
                        g.DrawLine(pen, 0, y, w, y);
                    }
                    Noise(g, r, rnd, w * h / 30, 16);
                    break;
            }
            return bmp;
        }

        /// <summary>Taş blokları: her sıra kaydırılmış, rastgele genişlik ve parlaklık.</summary>
        private static void DrawBlocks(Graphics g, Rectangle r, Random rnd, int rowH, int minW, int maxW, int mortarAlpha)
        {
            using var mortar = new Pen(Alpha(Mortar, mortarAlpha * 4), 1.6f);
            using var hi = new Pen(Alpha(Color.White, mortarAlpha / 3), 1f);
            int row = 0;
            for (int y = r.Top; y < r.Bottom; y += rowH, row++)
            {
                int x = r.Left - (row % 2 == 0 ? 0 : minW / 2) - rnd.Next(0, 20);
                while (x < r.Right)
                {
                    int bw = rnd.Next(minW, maxW);
                    var block = new Rectangle(x, y, bw, rowH);
                    int shade = rnd.Next(-14, 14);
                    using (var b = new SolidBrush(shade >= 0 ? Alpha(Color.White, shade) : Alpha(Color.Black, -shade * 2)))
                        g.FillRectangle(b, block);
                    g.DrawLine(hi, block.Left + 1, block.Top + 1, block.Right - 2, block.Top + 1);
                    g.DrawLine(mortar, block.Right, block.Top, block.Right, block.Bottom);
                    x += bw;
                }
                g.DrawLine(mortar, r.Left, y, r.Right, y);
            }
        }

        private static void Noise(Graphics g, Rectangle r, Random rnd, int count, int alpha)
        {
            using var light = new SolidBrush(Alpha(Color.White, alpha / 2));
            using var dark = new SolidBrush(Alpha(Color.Black, alpha * 2));
            for (int i = 0; i < count; i++)
                g.FillRectangle(rnd.Next(2) == 0 ? light : dark, rnd.Next(r.Left, r.Right), rnd.Next(r.Top, r.Bottom), 1 + rnd.Next(2), 1);
        }

        private static void InnerShadow(Graphics g, Rectangle r, int depth, int alpha)
        {
            for (int i = 0; i < depth; i++)
            {
                int a = (int)(alpha * Math.Pow(1 - (double)i / depth, 2.2));
                using var pen = new Pen(Alpha(Color.Black, a));
                g.DrawRectangle(pen, r.X + i, r.Y + i, r.Width - 1 - i * 2, r.Height - 1 - i * 2);
            }
        }

        /// <summary>Yıpranmış parşömen dokusu (sabit tohumlu; kartlar için birkaç çeşit önbellekte tutulur).</summary>
        public static Bitmap Parchment(int w, int h, int variant)
        {
            var key = (w, h, variant % 4);
            if (parchmentCache.TryGetValue(key, out var bmp)) return bmp;
            bmp = new Bitmap(w, h, PixelFormat.Format32bppPArgb);
            using (var g = Graphics.FromImage(bmp))
            {
                g.SmoothingMode = SmoothingMode.AntiAlias;
                var r = new Rectangle(0, 0, w, h);
                var rnd = new Random(777 + key.Item3 * 31);
                using (var bg = new LinearGradientBrush(r, ParchmentLight, ParchmentDark, 75f)) g.FillRectangle(bg, r);
                // lekeler
                for (int i = 0; i < 7; i++)
                {
                    int sw = rnd.Next(w / 6, w / 2), sh = rnd.Next(h / 10, h / 4);
                    var e = new Rectangle(rnd.Next(-sw / 2, w), rnd.Next(-sh / 2, h), sw, sh);
                    using var path = new GraphicsPath();
                    path.AddEllipse(e);
                    using var pg = new PathGradientBrush(path) { CenterColor = Alpha(ParchmentEdge, rnd.Next(18, 40)), SurroundColors = new[] { Alpha(ParchmentEdge, 0) } };
                    g.FillEllipse(pg, e);
                }
                // lif/benek dokusu
                using (var fleck = new SolidBrush(Alpha(InkDim, 28)))
                using (var light = new SolidBrush(Alpha(Color.White, 40)))
                    for (int i = 0; i < w * h / 18; i++)
                        g.FillRectangle(rnd.Next(3) == 0 ? light : fleck, rnd.Next(w), rnd.Next(h), 1, 1);
                // kenar kararması
                using (var path = new GraphicsPath())
                {
                    path.AddRectangle(r);
                    using var pg = new PathGradientBrush(path)
                    {
                        CenterColor = Color.Transparent,
                        SurroundColors = new[] { Alpha(Scorch, 120) },
                        FocusScales = new PointF(0.78f, 0.84f)
                    };
                    g.FillRectangle(pg, r);
                }
            }
            parchmentCache[key] = bmp;
            return bmp;
        }

        // =================================================================== KONTROL STİLLERİ

        /// <summary>Bir kontrol ağacındaki standart Windows kontrollerini temaya uydurur.</summary>
        public static void Apply(Control root)
        {
            foreach (Control c in root.Controls)
            {
                switch (c)
                {
                    case TextBoxBase or ListBox or ComboBox or NumericUpDown:
                        StyleInput(c);
                        break;
                    case CheckBox cb:
                        cb.BackColor = Color.Transparent;
                        cb.ForeColor = Text;
                        break;
                    case Label lbl when lbl is not OrnateHeader:
                        lbl.BackColor = Color.Transparent;
                        break;
                }
                if (c is not (TextBoxBase or ListBox or ComboBox or NumericUpDown)) Apply(c);
            }
        }

        /// <summary>Metin kutusu/liste: parşömen zemin, koyu metin.</summary>
        public static void StyleInput(Control c)
        {
            c.BackColor = ParchmentLight;
            c.ForeColor = Ink;
            switch (c)
            {
                case TextBox tb: tb.BorderStyle = BorderStyle.FixedSingle; break;
                case ListBox lb: lb.BorderStyle = BorderStyle.FixedSingle; break;
                case ComboBox cb: cb.FlatStyle = FlatStyle.Flat; break;
                case NumericUpDown nu: nu.BorderStyle = BorderStyle.FixedSingle; break;
            }
        }

        // =================================================================== UYGULAMA İKONU

        private static Icon appIcon;

        /// <summary>Kodla çizilen kılıç + kalkan ikonu.</summary>
        public static Icon AppIcon => appIcon ??= BuildIcon();

        private static Icon BuildIcon()
        {
            using var bmp = new Bitmap(64, 64, PixelFormat.Format32bppArgb);
            using (var g = Graphics.FromImage(bmp))
            {
                HighQuality(g);
                // kalkan
                using var shield = new GraphicsPath();
                shield.AddBezier(10, 10, 22, 6, 42, 6, 54, 10);
                shield.AddBezier(54, 10, 56, 34, 46, 50, 32, 60);
                shield.AddBezier(32, 60, 18, 50, 8, 34, 10, 10);
                shield.CloseFigure();
                using (var b = new LinearGradientBrush(new Rectangle(8, 6, 48, 56), BloodBright, Darken(Blood, 0.3f), 90f)) g.FillPath(b, shield);
                using (var p = new Pen(GoldBright, 3.5f)) g.DrawPath(p, shield);
                // kılıç (çapraz)
                g.TranslateTransform(32, 32);
                g.RotateTransform(-35);
                using (var blade = new LinearGradientBrush(new Rectangle(-3, -30, 6, 46), Color.White, Steel, 0f))
                    g.FillPolygon(blade, new[] { new PointF(-3.5f, 14), new PointF(-3.5f, -22), new PointF(0, -30), new PointF(3.5f, -22), new PointF(3.5f, 14) });
                using (var gold = new SolidBrush(Gold))
                {
                    g.FillRectangle(gold, -11, 13, 22, 5);
                    g.FillRectangle(gold, -2.5f, 18, 5, 9);
                    g.FillEllipse(gold, -4, 26, 8, 8);
                }
            }
            return Icon.FromHandle(bmp.GetHicon());
        }
    }
}
