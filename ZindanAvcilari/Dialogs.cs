namespace ZindanAvcilari
{
    /// <summary>Yeni oyun kurulum penceresi: oyuncu sayısı, isimler, insan/bilgisayar.</summary>
    public class SetupForm : Form
    {
        private readonly NumericUpDown numPlayers;
        private readonly List<TextBox> names = new();
        private readonly List<CheckBox> ais = new();
        private readonly List<Panel> rows = new();
        public List<(string name, bool ai)> Result { get; private set; }

        public SetupForm(string firstName = "Oyuncu 1")
        {
            Text = "Yeni Oyun - Zindan Avcıları";
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = MinimizeBox = false;
            StartPosition = FormStartPosition.CenterParent;
            ClientSize = new Size(420, 420);
            BackColor = Color.FromArgb(34, 49, 40);
            ForeColor = Color.White;
            Font = new Font("Segoe UI", 10f);

            var title = new Label
            {
                Text = "⚔ ZİNDAN AVCILARI ⚔", Font = new Font("Segoe UI", 18f, FontStyle.Bold),
                ForeColor = Color.Gold, AutoSize = false, TextAlign = ContentAlignment.MiddleCenter,
                Bounds = new Rectangle(0, 10, 420, 40)
            };
            Controls.Add(title);
            Controls.Add(new Label { Text = "Oyuncu sayısı (3-6):", Bounds = new Rectangle(30, 65, 160, 25) });
            numPlayers = new NumericUpDown { Minimum = 3, Maximum = 6, Value = 4, Bounds = new Rectangle(200, 63, 60, 25) };
            numPlayers.ValueChanged += (s, e) => UpdateRows();
            Controls.Add(numPlayers);

            string[] defaults = { firstName, "Bilge Bot", "Cesur Bot", "Kurnaz Bot", "Şanslı Bot", "Huysuz Bot" };
            for (int i = 0; i < 6; i++)
            {
                var row = new Panel { Bounds = new Rectangle(30, 100 + i * 40, 360, 34) };
                var tb = new TextBox { Text = defaults[i], Bounds = new Rectangle(0, 3, 200, 25) };
                var cb = new CheckBox { Text = "Bilgisayar", Checked = i != 0, Bounds = new Rectangle(220, 3, 130, 25) };
                row.Controls.Add(tb);
                row.Controls.Add(cb);
                Controls.Add(row);
                rows.Add(row); names.Add(tb); ais.Add(cb);
            }

            var ok = new Button
            {
                Text = "Oyunu Başlat", Bounds = new Rectangle(120, 355, 180, 40), BackColor = Color.FromArgb(200, 150, 30),
                ForeColor = Color.Black, FlatStyle = FlatStyle.Flat, Font = new Font("Segoe UI", 11f, FontStyle.Bold)
            };
            ok.Click += (s, e) =>
            {
                int n = (int)numPlayers.Value;
                Result = Enumerable.Range(0, n)
                    .Select(i => (string.IsNullOrWhiteSpace(names[i].Text) ? $"Oyuncu {i + 1}" : names[i].Text.Trim(), ais[i].Checked))
                    .ToList();
                DialogResult = DialogResult.OK;
            };
            Controls.Add(ok);
            AcceptButton = ok;
            UpdateRows();
        }

        private void UpdateRows()
        {
            for (int i = 0; i < rows.Count; i++) rows[i].Visible = i < numPlayers.Value;
        }
    }

    public static class Dialogs
    {
        /// <summary>Listeden bir öğe seçtiren basit pencere. İptal edilirse default döner.</summary>
        public static T Pick<T>(IWin32Window owner, string title, IEnumerable<T> items, Func<T, string> label)
        {
            var list = items.ToList();
            if (list.Count == 0) return default;
            using var f = new Form
            {
                Text = title, FormBorderStyle = FormBorderStyle.FixedDialog, StartPosition = FormStartPosition.CenterParent,
                ClientSize = new Size(340, 300), MaximizeBox = false, MinimizeBox = false, Font = new Font("Segoe UI", 10f)
            };
            var lb = new ListBox { Bounds = new Rectangle(10, 10, 320, 230) };
            foreach (var it in list) lb.Items.Add(label(it));
            lb.SelectedIndex = 0;
            var ok = new Button { Text = "Seç", DialogResult = DialogResult.OK, Bounds = new Rectangle(140, 252, 90, 34) };
            var cancel = new Button { Text = "İptal", DialogResult = DialogResult.Cancel, Bounds = new Rectangle(240, 252, 90, 34) };
            lb.DoubleClick += (s, e) => { f.DialogResult = DialogResult.OK; };
            f.Controls.AddRange(new Control[] { lb, ok, cancel });
            f.AcceptButton = ok;
            f.CancelButton = cancel;
            return f.ShowDialog(owner) == DialogResult.OK && lb.SelectedIndex >= 0 ? list[lb.SelectedIndex] : default;
        }

        /// <summary>Yardım isteme penceresi: yardımcı oyuncu ve verilecek hazine sayısı.</summary>
        public static (Player helper, int share)? AskHelp(IWin32Window owner, Game g)
        {
            var c = g.Combat;
            var cands = g.Players.Where(p => p != c.Fighter && !p.Dead).ToList();
            if (cands.Count == 0) return null;
            int treasures = c.Monsters.Sum(m => m.TreasureCount);
            using var f = new Form
            {
                Text = "Yardım İste", FormBorderStyle = FormBorderStyle.FixedDialog, StartPosition = FormStartPosition.CenterParent,
                ClientSize = new Size(380, 300), MaximizeBox = false, MinimizeBox = false, Font = new Font("Segoe UI", 10f)
            };
            f.Controls.Add(new Label { Text = "Kimden yardım istiyorsun?", Bounds = new Rectangle(10, 10, 360, 22) });
            var lb = new ListBox { Bounds = new Rectangle(10, 35, 360, 150) };
            foreach (var p in cands)
                lb.Items.Add($"{p.Name}{(p.IsAI ? " (bilgisayar)" : "")} — Seviye {p.Level}, güç {p.BaseStrength}, {p.RaceCard?.Name ?? "İnsan"} {p.ClassCard?.Name ?? ""}");
            lb.SelectedIndex = 0;
            f.Controls.Add(lb);
            f.Controls.Add(new Label { Text = $"Teklif edilecek hazine kartı (toplam {treasures}):", Bounds = new Rectangle(10, 195, 280, 22) });
            var num = new NumericUpDown { Minimum = 0, Maximum = Math.Max(0, treasures), Value = Math.Min(treasures, Math.Max(1, treasures / 2)), Bounds = new Rectangle(300, 193, 70, 25) };
            f.Controls.Add(num);
            var ok = new Button { Text = "Teklif Et", DialogResult = DialogResult.OK, Bounds = new Rectangle(170, 250, 100, 36) };
            var cancel = new Button { Text = "Vazgeç", DialogResult = DialogResult.Cancel, Bounds = new Rectangle(275, 250, 95, 36) };
            f.Controls.Add(ok);
            f.Controls.Add(cancel);
            f.AcceptButton = ok;
            f.CancelButton = cancel;
            if (f.ShowDialog(owner) != DialogResult.OK) return null;
            return (cands[lb.SelectedIndex], (int)num.Value);
        }

        public static void ShowRules(IWin32Window owner)
        {
            using var f = new Form
            {
                Text = "Nasıl Oynanır?", StartPosition = FormStartPosition.CenterParent, ClientSize = new Size(640, 600),
                Font = new Font("Segoe UI", 10f)
            };
            var rtb = new RichTextBox { Dock = DockStyle.Fill, ReadOnly = true, BackColor = Color.FromArgb(255, 250, 235), Text = RulesText, BorderStyle = BorderStyle.None };
            f.Controls.Add(rtb);
            f.ShowDialog(owner);
        }

        private const string RulesText =
@"ZİNDAN AVCILARI — KURALLAR ÖZETİ

AMAÇ: 10. seviyeye ilk ulaşan oyuncu kazanır. Son seviye mutlaka bir canavar öldürerek alınır.

BAŞLANGIÇ: Herkes 1. seviye İnsan'dır, 4 kapı + 4 hazine kartı alır. Irk, sınıf ve eşya kartlarını hemen oynayabilirsin.

TUR AŞAMALARI
1) Kapıyı Tekmele: Kapı destesinden kart açılır.
   • Canavar → savaşırsın.   • Lanet → hemen sana etki eder.   • Diğer → eline geçer.
2) Canavar çıkmadıysa: 'Bela Ara' (elinden canavar seçip savaş) ya da 'Odayı Yağmala' (kapalı kart çek).
3) Bağış: Elinde 5'ten fazla kart varsa fazlasını seçip 'Bağışla' — en düşük seviyeli oyuncuya gider.
   En düşük seviye sensen kartlar ıskartaya çıkar. Sonra 'Turu Bitir'.

SAVAŞ
• Senin gücün = seviye + kuşandığın eşyalar + bonuslar. Canavar gücü = seviyesi + geliştiriciler.
• Gücün canavardan BÜYÜKSE kazanırsın (Barbar eşitlikte de kazanır): seviye atlar ve hazine çekersin.
• Kazanamıyorsan: tek seferlik kart oyna, 'Yardım İste' (hazine teklif et) ya da kaç.
• Kaçış: zar at, 5 veya üstü gelirse kaçarsın. Kaçamazsan canavarın 'Kötü Şey'i başına gelir.
• Diğer oyuncular savaşa müdahale edebilir: canavar geliştirici, Kalabalık Zindan (+ canavar) ya da lanet oynayarak.
  Hot-seat oyunda alttaki 'Kartlar' listesinden kendi adını seçip kartlarını oynayabilirsin.
• Yaşayan Ölü bir canavarla savaşılıyorsa elindeki başka bir Yaşayan Ölü'yü doğrudan savaşa ekleyebilirsin.

EŞYALAR
• 1 başlık, 1 zırh, 1 ayakkabı, 2 tek el (ya da 1 çift el) silah kuşanabilirsin. Aksesuarlar sınırsızdır.
• Sadece 1 Büyük eşya taşıyabilirsin (Cüceler hariç).
• Önündeki eşyaya çift tıklayarak kuşan/çıkar. Savaşta eşya değiştirilemez.
• Satış: Eşyaları seçip 'Sat' — her 1000 altın = 1 seviye. Satışla 10. seviye olunmaz.

IRKLAR: Elf (kaçmaya +1, yardım edince seviye), Cüce (sınırsız Büyük eşya, 6 kart), Ork (+1 güç), Goblin (satışta %50 fazla).
SINIFLAR: Barbar (eşitlikte kazanır, 3 karta kadar at → her biri +1 güç), Sihirbaz (3 karta kadar at → kaçmaya +1),
Rahip (Yaşayan Ölülere karşı +3), Ozan (tek başına kazanınca +1 hazine).
Sınıf yeteneği için savaşta bir kart seçip 'Yetenek Kullan' düğmesine bas.

ÖLÜM: Irk, sınıf ve seviye dışında her şeyini kaybedersin; diğer oyuncular cesedini yağmalar.
Sıran gelince 4 kapı + 4 hazine ile yeniden başlarsın.

İPUÇLARI
• Kartın üzerine fareyle gelince tam açıklaması görünür.
• Tek tık: kart seç.  Çift tık: kartı oyna (önündeki eşyada: kuşan/çıkar).
• Üstteki oyuncu kutusuna tıklayarak o oyuncunun önündeki kartları görebilirsin.";
    }
}
