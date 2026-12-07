using System.Drawing.Drawing2D;
using System.Reflection;
using System.Text;

namespace ZindanAvcilari
{
    /// <summary>
    /// Kart resimleri. Resimler iki yerden okunur:
    ///  1) exe'nin içine gömülü "Kartlar" klasörü (projedeki ZindanAvcilari/Kartlar),
    ///  2) exe'nin yanındaki "Kartlar" klasörü (yeniden derlemeden denemek için; gömülü olanı ezer).
    /// Dosya adı kartın adıdır; büyük/küçük harf, Türkçe karakter, boşluk/tire farkı önemsenmez:
    /// "Dev Örümcek.png", "dev-orumcek.png" ve "DEV_ORUMCEK.jpg" aynı karta gider.
    /// Resmi olmayan kart eski (resimsiz) görünümüyle çizilir.
    /// </summary>
    public static class CardArt
    {
        private const string ResourcePrefix = "Kartlar/";
        private static readonly string[] Extensions = { ".png", ".jpg", ".jpeg" };
        private static Dictionary<string, Func<Image>> sources;
        private static readonly Dictionary<string, Image> originals = new();
        private static readonly Dictionary<(string, int, int), Bitmap> scaled = new();

        /// <summary>Exe'nin yanındaki resim klasörü.</summary>
        public static string LooseFolder => Path.Combine(AppContext.BaseDirectory, "Kartlar");

        /// <summary>"Dev Örümcek" → "devorumcek"</summary>
        public static string Key(string name)
        {
            var sb = new StringBuilder();
            foreach (char ch in name.ToLowerInvariant())
            {
                char c = ch switch { 'ı' or 'İ' => 'i', 'ş' => 's', 'ğ' => 'g', 'ü' => 'u', 'ö' => 'o', 'ç' => 'c', 'â' => 'a', 'î' => 'i', 'û' => 'u', _ => ch };
                if (char.IsLetterOrDigit(c) && c < 128) sb.Append(c);
            }
            return sb.ToString();
        }

        private static void EnsureIndex()
        {
            if (sources != null) return;
            sources = new();
            var asm = Assembly.GetExecutingAssembly();
            foreach (var res in asm.GetManifestResourceNames())
            {
                if (!res.StartsWith(ResourcePrefix, StringComparison.OrdinalIgnoreCase)) continue;
                string file = res[ResourcePrefix.Length..];
                if (!Extensions.Contains(Path.GetExtension(file).ToLowerInvariant())) continue;
                string r = res;
                sources[Key(Path.GetFileNameWithoutExtension(file))] = () =>
                {
                    using var s = asm.GetManifestResourceStream(r);
                    return LoadDetached(s);
                };
            }
            try
            {
                if (Directory.Exists(LooseFolder))
                    foreach (var f in Directory.EnumerateFiles(LooseFolder))
                    {
                        if (!Extensions.Contains(Path.GetExtension(f).ToLowerInvariant())) continue;
                        string path = f;
                        sources[Key(Path.GetFileNameWithoutExtension(f))] = () =>
                        {
                            using var s = File.OpenRead(path);
                            return LoadDetached(s);
                        };
                    }
            }
            catch { /* klasör okunamazsa gömülü resimlerle devam */ }
        }

        /// <summary>Akıştan bağımsız bir kopya üretir (akış kapatılınca resim bozulmasın).</summary>
        private static Image LoadDetached(Stream s)
        {
            using var img = Image.FromStream(s);
            return new Bitmap(img);
        }

        public static bool Has(string cardName)
        {
            EnsureIndex();
            return sources.ContainsKey(Key(cardName));
        }

        /// <summary>Kart adına ait resim (yoksa null).</summary>
        public static Image Get(string cardName)
        {
            EnsureIndex();
            string k = Key(cardName);
            if (originals.TryGetValue(k, out var img)) return img;
            img = null;
            if (sources.TryGetValue(k, out var load))
                try { img = load(); } catch { img = null; }   // bozuk dosya: resimsiz çiz
            originals[k] = img;
            return img;
        }

        /// <summary>
        /// Resmi verilen alanı tamamen dolduracak şekilde ölçekler ve ortadan kırpar.
        /// Sonuç önbellekte tutulur.
        /// </summary>
        public static Bitmap GetScaled(string cardName, int w, int h)
        {
            if (w <= 0 || h <= 0) return null;
            var key = (Key(cardName), w, h);
            if (scaled.TryGetValue(key, out var bmp)) return bmp;
            var src = Get(cardName);
            if (src == null) return null;

            float scale = Math.Max((float)w / src.Width, (float)h / src.Height);
            float sw = w / scale, sh = h / scale;
            var srcRect = new RectangleF((src.Width - sw) / 2f, (src.Height - sh) / 2f, sw, sh);
            bmp = new Bitmap(w, h);
            using (var g = Graphics.FromImage(bmp))
            {
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.PixelOffsetMode = PixelOffsetMode.HighQuality;
                g.SmoothingMode = SmoothingMode.HighQuality;
                g.DrawImage(src, new Rectangle(0, 0, w, h), srcRect, GraphicsUnit.Pixel);
            }
            if (scaled.Count > 300) scaled.Clear();
            scaled[key] = bmp;
            return bmp;
        }
    }
}
