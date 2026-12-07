using System.Text.Json;

namespace ZindanAvcilari
{
    /// <summary>Kullanıcının kişisel ayarları (bu bilgisayarda saklanır, oyunu etkilemez).</summary>
    public static class Prefs
    {
        private static readonly string FilePath = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "ZindanAvcilari", "ayarlar.json");

        private class Data
        {
            public string SelectionColor { get; set; }
            public string Language { get; set; }   // "tr" / "en" (yoksa Windows diline göre)
        }

        /// <summary>Kayıtlı ayarları okuyup temaya ve dile uygular (program açılışında).</summary>
        public static void Load()
        {
            Language lang = 0;
            try
            {
                if (File.Exists(FilePath))
                {
                    var d = JsonSerializer.Deserialize<Data>(File.ReadAllText(FilePath));
                    if (!string.IsNullOrWhiteSpace(d?.SelectionColor)) Theme.Selection = Theme.Hex(d.SelectionColor);
                    lang = d?.Language switch { "tr" => Language.Turkish, "en" => Language.English, _ => 0 };
                }
            }
            catch { /* bozuk dosya: varsayılanlarla devam */ }
            L.Init(lang);   // 0 ise Windows diline göre seçilir
        }

        public static void Save()
        {
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(FilePath));
                var c = Theme.Selection;
                File.WriteAllText(FilePath, JsonSerializer.Serialize(new Data
                {
                    SelectionColor = $"#{c.R:X2}{c.G:X2}{c.B:X2}",
                    Language = L.En ? "en" : "tr"
                }));
            }
            catch { }
        }
    }
}
