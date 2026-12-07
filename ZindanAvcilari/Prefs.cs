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
        }

        /// <summary>Kayıtlı ayarları okuyup temaya uygular (program açılışında).</summary>
        public static void Load()
        {
            try
            {
                if (!File.Exists(FilePath)) return;
                var d = JsonSerializer.Deserialize<Data>(File.ReadAllText(FilePath));
                if (!string.IsNullOrWhiteSpace(d?.SelectionColor)) Theme.Selection = Theme.Hex(d.SelectionColor);
            }
            catch { /* bozuk dosya: varsayılanlarla devam */ }
        }

        public static void Save()
        {
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(FilePath));
                var c = Theme.Selection;
                File.WriteAllText(FilePath, JsonSerializer.Serialize(new Data { SelectionColor = $"#{c.R:X2}{c.G:X2}{c.B:X2}" }));
            }
            catch { }
        }
    }
}
