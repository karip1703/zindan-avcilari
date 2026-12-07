using System.Net.Http.Headers;
using System.Reflection;
using System.Text.Json;

namespace ZindanAvcilari
{
    /// <summary>
    /// GitHub Releases üzerinden güncelleme: en son sürümü kontrol eder, yeni exe'yi indirir,
    /// çalışan exe'nin yerine koyar ve programı yeniden başlatır.
    /// </summary>
    public static class Updater
    {
        // Deponun GitHub numarası (depo adı değişse de çalışır).
        private const long RepoId = 1483501579;
        private const string AssetName = "ZindanAvcilari.exe";
        private static readonly string LatestApi = $"https://api.github.com/repositories/{RepoId}/releases/latest";

        public record Release(Version Version, string Tag, string DownloadUrl);

        /// <summary>Çalışan programın sürümü (yayınlanan exe'de etiketten gelir, ör. v1.3.0 → 1.3.0).</summary>
        public static Version Current
        {
            get
            {
                var v = Assembly.GetEntryAssembly()?.GetName().Version ?? new Version(1, 0, 0);
                return new Version(v.Major, v.Minor, Math.Max(0, v.Build));
            }
        }

        public static string CurrentText => $"v{Current.ToString(3)}";

        private static HttpClient NewClient(TimeSpan timeout)
        {
            var http = new HttpClient { Timeout = timeout };
            http.DefaultRequestHeaders.UserAgent.Add(new ProductInfoHeaderValue("ZindanAvcilari-Guncelleyici", Current.ToString(3)));
            return http;
        }

        /// <summary>En son yayınlanan sürümü getirir. Bağlantı yoksa hata fırlatır.</summary>
        public static async Task<Release> GetLatestAsync()
        {
            using var http = NewClient(TimeSpan.FromSeconds(15));
            http.DefaultRequestHeaders.Accept.Add(new MediaTypeWithQualityHeaderValue("application/vnd.github+json"));
            using var doc = JsonDocument.Parse(await http.GetStringAsync(LatestApi));
            var root = doc.RootElement;
            string tag = root.GetProperty("tag_name").GetString() ?? "";
            if (!Version.TryParse(tag.TrimStart('v', 'V'), out var ver)) throw new InvalidOperationException(L.B("Sürüm numarası okunamadı: " + tag, "Couldn't read the version number: " + tag));
            string url = null;
            foreach (var a in root.GetProperty("assets").EnumerateArray())
                if (string.Equals(a.GetProperty("name").GetString(), AssetName, StringComparison.OrdinalIgnoreCase))
                    url = a.GetProperty("browser_download_url").GetString();
            if (url == null) throw new InvalidOperationException(L.B("Sürümde indirilecek exe bulunamadı.", "The release has no exe to download."));
            return new Release(new Version(ver.Major, ver.Minor, Math.Max(0, ver.Build)), tag, url);
        }

        public static bool IsNewer(Release r) => r != null && r.Version > Current;

        /// <summary>
        /// Yeni exe'yi indirir ve çalışan exe ile yer değiştirir. Windows çalışan bir exe'nin
        /// silinmesine izin vermez ama yeniden adlandırılmasına izin verir: eski exe ".old" olur,
        /// yenisi asıl adı alır ve başlatılır. Eski dosya bir sonraki açılışta silinir.
        /// </summary>
        public static async Task DownloadAndRestartAsync(Release r, IProgress<int> progress)
        {
            string exe = Environment.ProcessPath ?? throw new InvalidOperationException(L.B("Programın konumu bulunamadı.", "Couldn't find the game's location."));
            string dir = Path.GetDirectoryName(exe)!;
            string newPath = Path.Combine(dir, Path.GetFileNameWithoutExtension(exe) + ".new");
            string oldPath = exe + ".old";

            using (var http = NewClient(TimeSpan.FromMinutes(10)))
            using (var resp = await http.GetAsync(r.DownloadUrl, HttpCompletionOption.ResponseHeadersRead))
            {
                resp.EnsureSuccessStatusCode();
                long total = resp.Content.Headers.ContentLength ?? -1;
                await using var src = await resp.Content.ReadAsStreamAsync();
                await using var dst = File.Create(newPath);
                var buf = new byte[81920];
                long done = 0;
                int read, last = -1;
                while ((read = await src.ReadAsync(buf)) > 0)
                {
                    await dst.WriteAsync(buf.AsMemory(0, read));
                    done += read;
                    int pct = total > 0 ? (int)(done * 100 / total) : -1;
                    if (pct != last) { last = pct; progress?.Report(pct); }
                }
            }
            if (new FileInfo(newPath).Length < 1_000_000)
            {
                File.Delete(newPath);
                throw new InvalidOperationException(L.B("İndirilen dosya eksik görünüyor, güncelleme iptal edildi.", "The downloaded file looks incomplete; the update was cancelled."));
            }

            if (File.Exists(oldPath)) File.Delete(oldPath);
            File.Move(exe, oldPath);
            try { File.Move(newPath, exe); }
            catch { File.Move(oldPath, exe); throw; }   // olmazsa eski exe'yi geri koy

            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(exe) { UseShellExecute = true });
        }

        /// <summary>Önceki güncellemeden kalan eski exe'yi temizler (program açılışında çağrılır).</summary>
        public static void CleanupOld()
        {
            try
            {
                var exe = Environment.ProcessPath;
                if (exe != null && File.Exists(exe + ".old")) File.Delete(exe + ".old");
            }
            catch { /* eski süreç hâlâ kapanıyor olabilir; bir sonraki açılışta silinir */ }
        }
    }
}
