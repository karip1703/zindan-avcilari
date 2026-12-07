namespace ZindanAvcilari.Net
{
    public enum StartMode { Local, Host, Join }

    /// <summary>Ana menüden seçilen oyunun başlatma bilgisi.</summary>
    public class Launch
    {
        public StartMode Mode;
        public List<(string name, bool ai)> LocalSetup;                 // tek bilgisayar
        public GameSettings Settings;                                    // zindan zorluğu ve bitiş seviyesi
        public NetSession Session;                                       // online
        public List<(string name, string clientId, bool ai)> Seating;   // online, odayı kuran
        public Snapshot FirstState;                                      // online, katılan
    }

    /// <summary>
    /// Ana menü: program açıldığında yalnızca bu pencere görünür.
    /// Oda kurulup oyun başlatılınca (veya odaya katılınınca) Launched olayı tetiklenir.
    /// </summary>
    public class StartForm : ThemedForm
    {
        /// <summary>Oyun başlamaya hazır olduğunda tetiklenir.</summary>
        public event Action<Launch> Launched;

        public string PlayerName => txtName.Text.Trim();
        public int Seats => (int)numSeats.Value;
        public string Code => txtCode.Text.Trim().ToUpperInvariant();

        private readonly TextBox txtName, txtCode;
        private readonly NumericUpDown numSeats;
        private bool busy;
        private static readonly string NameFile = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "ZindanAvcilari", "isim.txt");

        public StartForm()
        {
            Text = "Zindan Avcıları — Ana Menü";
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(780, 560);

            // --- Başlık
            // Başlık ve alt yazı meşalelerin arasında kalır (meşale alanları titreşimle yeniden çizilir)
            Controls.Add(new TitleLabel("ZİNDAN AVCILARI") { Bounds = new Rectangle(158, 26, 464, 70), Font = Theme.Serif(29f) });
            Controls.Add(new Label
            {
                Text = "Kapıları tekmele, canavarları yen, bitiş seviyesine ilk sen ulaş!",
                Bounds = new Rectangle(158, 98, 464, 26), ForeColor = Theme.TextDim, Font = Theme.Serif(11f, FontStyle.Italic),
                TextAlign = ContentAlignment.MiddleCenter
            });

            // --- Ad
            Controls.Add(new Label { Text = "Kahramanının adı:", Bounds = new Rectangle(205, 145, 160, 26), Font = Theme.Serif(11f), ForeColor = Theme.Gold, TextAlign = ContentAlignment.MiddleRight });
            txtName = new TextBox { Bounds = new Rectangle(372, 144, 200, 28), MaxLength = 16, Font = Theme.Body(11f) };
            try { if (File.Exists(NameFile)) txtName.Text = File.ReadAllText(NameFile).Trim(); } catch { }
            if (txtName.Text.Length == 0) txtName.Text = Environment.UserName;
            Controls.Add(txtName);

            // --- Oda kur
            var gHost = Group("🌐 Oda Kur", 50);
            gHost.Controls.Add(Note("Yeni bir oda aç, oda kodunu arkadaşlarına gönder.", 34));
            gHost.Controls.Add(new Label { Text = "Oyuncu sayısı:", Bounds = new Rectangle(22, 88, 120, 26), ForeColor = Theme.Text, Font = Theme.Body(10.5f) });
            numSeats = new NumericUpDown { Minimum = 3, Maximum = 6, Value = 4, Bounds = new Rectangle(145, 86, 60, 28), Font = Theme.Body(11f) };
            gHost.Controls.Add(numSeats);
            gHost.Controls.Add(Note("Boş koltuklara bilgisayar oturur.", 120));
            var bHost = Big("⚔ Oda Kur", Theme.AccentHost);
            bHost.Click += (s, e) => StartOnline(host: true);
            gHost.Controls.Add(bHost);

            // --- Odaya katıl
            var gJoin = Group("🔑 Odaya Katıl", 400);
            gJoin.Controls.Add(Note("Arkadaşının verdiği 6 haneli oda kodunu yaz.", 34));
            gJoin.Controls.Add(new Label { Text = "Oda kodu:", Bounds = new Rectangle(22, 88, 90, 26), ForeColor = Theme.Text, Font = Theme.Body(10.5f) });
            txtCode = new TextBox { Bounds = new Rectangle(115, 82, 150, 34), CharacterCasing = CharacterCasing.Upper, MaxLength = 6, Font = Theme.Mono(15f) };
            txtCode.KeyDown += (s, e) => { if (e.KeyCode == Keys.Enter) { e.SuppressKeyPress = true; StartOnline(host: false); } };
            gJoin.Controls.Add(txtCode);
            gJoin.Controls.Add(Note("Kodu odayı kuran arkadaşından al.", 120));
            var bJoin = Big("🚪 Katıl", Theme.AccentPlay);
            bJoin.Click += (s, e) => StartOnline(host: false);
            gJoin.Controls.Add(bJoin);

            // --- Alt sıra: kurallar, tek bilgisayar, güncelleme, çıkış
            var bRules = Small("📜 Nasıl Oynanır?", Theme.AccentTurn, 30);
            bRules.Click += (s, e) => Dialogs.ShowRules(this);
            var bLocal = Small("💻 Tek Bilgisayar", Theme.AccentDoor, 214);
            bLocal.Click += (s, e) => StartLocal();
            btnUpdate = Small("⟳ Güncelle", Theme.AccentMagic, 398);
            btnUpdate.Click += async (s, e) => await UpdateAsync();
            var bExit = Small("✕ Çıkış", Theme.AccentDanger, 582);
            bExit.Click += (s, e) => Close();
            Controls.AddRange(new Control[] { bRules, bLocal, btnUpdate, bExit });

            lblVersion = new Label
            {
                Text = $"Sürüm {Updater.CurrentText} · Online oyun için internet bağlantısı yeterli.",
                Bounds = new Rectangle(0, 525, 780, 22), ForeColor = Theme.TextDim, Font = Theme.Body(8.5f, FontStyle.Italic), TextAlign = ContentAlignment.MiddleCenter
            };
            Controls.Add(lblVersion);
            Shown += async (s, e) => await CheckUpdateQuietlyAsync();
        }

        // =================================================================== GÜNCELLEME

        private readonly DungeonButton btnUpdate;
        private readonly Label lblVersion;
        private Updater.Release latest;
        private bool updating;

        /// <summary>Menü açılınca sessizce kontrol eder; yeni sürüm varsa düğme parlar.</summary>
        private async Task CheckUpdateQuietlyAsync()
        {
            try
            {
                latest = await Updater.GetLatestAsync();
                if (IsDisposed || !Updater.IsNewer(latest)) return;
                btnUpdate.Text = $"⟳ Yeni: {latest.Tag}";
                btnUpdate.Accent = Theme.Torch;
                lblVersion.Text = $"Sürüm {Updater.CurrentText} · Yeni sürüm hazır: {latest.Tag} — 'Güncelle' düğmesine bas.";
                lblVersion.ForeColor = Theme.GoldBright;
            }
            catch { /* internet yoksa sessiz kal */ }
        }

        private async Task UpdateAsync()
        {
            if (updating || busy) return;
            updating = true;
            string oldText = btnUpdate.Text;
            try
            {
                btnUpdate.Enabled = false;
                btnUpdate.Text = "Kontrol ediliyor...";
                latest = await Updater.GetLatestAsync();
                if (!Updater.IsNewer(latest))
                {
                    DungeonMessage.Show(this, $"En güncel sürümü kullanıyorsun ({Updater.CurrentText}).", "Güncelleme", MessageKind.Info);
                    return;
                }
                if (!DungeonMessage.Ask(this, $"Yeni sürüm hazır: {latest.Tag}\nŞu anki sürüm: {Updater.CurrentText}\n\nİndirilip program yeniden başlatılsın mı?",
                        "Güncelleme Var", MessageKind.Question, "Güncelle", "Sonra"))
                    return;
                var progress = new Progress<int>(p => btnUpdate.Text = p >= 0 ? $"İndiriliyor %{p}" : "İndiriliyor...");
                await Updater.DownloadAndRestartAsync(latest, progress);
                Application.Exit();   // yeni sürüm başlatıldı
            }
            catch (UnauthorizedAccessException)
            {
                DungeonMessage.Show(this, "Program bulunduğu klasöre yazamadı.\nExe'yi masaüstü gibi yazılabilir bir klasöre taşıyıp tekrar dene.",
                    "Güncelleme Başarısız", MessageKind.Error);
            }
            catch (Exception ex)
            {
                DungeonMessage.Show(this, "Güncelleme yapılamadı:\n" + ex.Message, "Güncelleme Başarısız", MessageKind.Error);
            }
            finally
            {
                updating = false;
                if (!IsDisposed)
                {
                    btnUpdate.Enabled = true;
                    btnUpdate.Text = oldText;
                }
            }
        }

        // =================================================================== ZİNDAN ARKA PLANI

        private static readonly PointF[] Torches = { new(48, 112), new(732, 112) };
        private Bitmap backdrop;
        private readonly float[] flicker = new float[2], flickerTarget = new float[2], sway = new float[2];
        private readonly Random flameRnd = new();
        private System.Windows.Forms.Timer flameTimer;

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            flameTimer = new System.Windows.Forms.Timer { Interval = 80 };
            flameTimer.Tick += (s, ev) =>
            {
                for (int i = 0; i < Torches.Length; i++)
                {
                    if (flameRnd.NextDouble() < 0.25) flickerTarget[i] = (float)flameRnd.NextDouble();
                    flicker[i] += (flickerTarget[i] - flicker[i]) * 0.45f;
                    sway[i] = sway[i] * 0.6f + (float)(flameRnd.NextDouble() - 0.5) * 4f;
                    Invalidate(MenuBackdrop.FlameBounds(Torches[i]), false);
                }
            };
            flameTimer.Start();
        }

        protected override void OnFormClosed(FormClosedEventArgs e)
        {
            flameTimer?.Stop();
            flameTimer?.Dispose();
            backdrop?.Dispose();
            base.OnFormClosed(e);
        }

        protected override void OnPaintBackground(PaintEventArgs e)
        {
            if (backdrop == null || backdrop.Size != ClientSize)
            {
                backdrop?.Dispose();
                backdrop = MenuBackdrop.BuildStatic(ClientSize, Torches);
            }
            var g = e.Graphics;
            g.DrawImageUnscaled(backdrop, 0, 0);
            Theme.TorchLight(g, new Rectangle(140, -60, ClientSize.Width - 280, 240), 0.8f);
            for (int i = 0; i < Torches.Length; i++)
                if (e.ClipRectangle.IntersectsWith(MenuBackdrop.FlameBounds(Torches[i])))
                    MenuBackdrop.DrawTorchFlame(g, Torches[i], flicker[i], sway[i]);
            Theme.Divider(g, 190, 590, 131);
        }

        private BrassGroupBox Group(string title, int x)
        {
            var g = new BrassGroupBox { Text = title, Bounds = new Rectangle(x, 192, 330, 250), Font = Theme.Serif(12f) };
            Controls.Add(g);
            return g;
        }

        private static Label Note(string text, int y) => new()
        {
            Text = text, Bounds = new Rectangle(22, y, 290, 40), ForeColor = Theme.TextDim, Font = Theme.Body(9.5f)
        };

        private static DungeonButton Big(string text, Color accent) =>
            new(text, accent) { Bounds = new Rectangle(22, 170, 286, 58), Font = Theme.Serif(14f) };

        private DungeonButton Small(string text, Color accent, int x) =>
            new(text, accent) { Bounds = new Rectangle(x, 466, 168, 40), Font = Theme.Serif(10.5f) };

        private bool CheckName()
        {
            if (PlayerName.Length > 0) return true;
            DungeonMessage.Show(this, "Önce kahramanının adını yaz.", "Ad Gerekli", MessageKind.Warning);
            txtName.Focus();
            return false;
        }

        private void SaveName()
        {
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(NameFile));
                File.WriteAllText(NameFile, PlayerName);
            }
            catch { }
        }

        private void StartLocal()
        {
            if (busy || !CheckName()) return;
            using var setup = new SetupForm(PlayerName);
            if (setup.ShowDialog(this) != DialogResult.OK) return;
            SaveName();
            Launched?.Invoke(new Launch { Mode = StartMode.Local, LocalSetup = setup.Result, Settings = setup.Settings });
        }

        /// <summary>Bekleme salonunu açar; oyun başlarsa Launched tetiklenir, vazgeçilirse menüde kalınır.</summary>
        private void StartOnline(bool host)
        {
            if (busy || !CheckName()) return;
            if (!host && Code.Length != 6)
            {
                DungeonMessage.Show(this, "Oda kodu 6 karakter olmalı.", "Geçersiz Kod", MessageKind.Warning);
                txtCode.Focus();
                return;
            }
            SaveName();
            busy = true;
            try
            {
                var s = new NetSession { IsHost = host, MyName = PlayerName };
                s.PresetCode(host ? NetSession.NewCode() : Code);
                using var lobby = new LobbyForm(s, host ? Seats : 0);
                if (lobby.ShowDialog(this) != DialogResult.OK) { s.Dispose(); return; }
                Launched?.Invoke(host
                    ? new Launch { Mode = StartMode.Host, Session = s, Seating = lobby.Seating, Settings = lobby.Settings }
                    : new Launch { Mode = StartMode.Join, Session = s, FirstState = lobby.FirstState });
            }
            finally { busy = false; }
        }
    }

    /// <summary>Online bekleme salonu. Odayı kuran oyunu başlatır; katılanlar bekler.</summary>
    public class LobbyForm : ThemedForm
    {
        private readonly NetSession session;
        private readonly int seats;
        private readonly ListBox list;
        private readonly Label lblStatus;
        private readonly GlowCodeLabel lblCode;
        private readonly DungeonButton btnStart, btnCopy;
        private readonly DungeonPicker picker;
        private readonly List<(string name, string clientId)> joined = new();
        private readonly System.Windows.Forms.Timer helloTimer = new() { Interval = 2500 };

        /// <summary>Odayı kuran için: koltuklar (ad, istemci kimliği, bilgisayar mı).</summary>
        public List<(string name, string clientId, bool ai)> Seating { get; private set; }
        /// <summary>Odayı kuran için: seçilen zindan ve bitiş seviyesi.</summary>
        public GameSettings Settings => picker.Settings;
        /// <summary>Katılan için: oyunun ilk durumu.</summary>
        public Snapshot FirstState { get; private set; }

        public LobbyForm(NetSession session, int seats)
        {
            this.session = session;
            this.seats = seats;
            Text = session.IsHost ? "Oda Kuruldu — Oyuncular Bekleniyor" : "Odaya Katılınıyor";
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = MinimizeBox = false;
            StartPosition = FormStartPosition.CenterParent;
            ClientSize = new Size(420, 590);

            Controls.Add(new OrnateHeader { Text = "ODA KODU", Bounds = new Rectangle(110, 4, 200, 26), TextAlign = ContentAlignment.MiddleCenter });
            lblCode = new GlowCodeLabel { Text = session.Code, Bounds = new Rectangle(70, 32, 280, 58) };
            Controls.Add(lblCode);
            btnCopy = new DungeonButton("Kopyala", Theme.AccentGold) { Bounds = new Rectangle(155, 92, 110, 30) };
            btnCopy.Click += (s, e) => { Clipboard.SetText(session.Code); btnCopy.Text = "Kopyalandı"; };
            Controls.Add(btnCopy);

            lblStatus = new Label { Bounds = new Rectangle(20, 127, 380, 40), ForeColor = Theme.Text, Text = "Sunucuya bağlanılıyor..." };
            Controls.Add(lblStatus);
            list = new ListBox { Bounds = new Rectangle(20, 170, 380, 150), Font = Theme.Body(11f) };
            Controls.Add(list);

            Controls.Add(new OrnateHeader
            {
                Text = session.IsHost ? "ZİNDAN SEÇ" : "ZİNDAN (odayı kuran seçer)", Bounds = new Rectangle(20, 330, 380, 26)
            });
            picker = new DungeonPicker { Bounds = new Rectangle(20, 362, 380, 150), ReadOnly = !session.IsHost };
            picker.SettingsChanged += (s, e) => { if (session.IsHost && btnStart.Enabled) BroadcastLobby(); };
            Controls.Add(picker);

            btnStart = new DungeonButton(session.IsHost ? "⚔ Oyunu Başlat" : "Odayı kuranın başlatması bekleniyor...", Theme.AccentGold)
            {
                Bounds = new Rectangle(20, 524, 380, 46), Enabled = false, Font = Theme.Serif(12f)
            };
            btnStart.Click += (s, e) => StartGame();
            Controls.Add(btnStart);

            session.Received += OnMessage;
            session.Lost += OnLost;
            helloTimer.Tick += (s, e) => SendHello();
            Shown += async (s, e) => await ConnectAsync();
            FormClosed += (s, e) =>
            {
                helloTimer.Stop();
                session.Received -= OnMessage;
                session.Lost -= OnLost;
            };
        }

        private async Task ConnectAsync()
        {
            try
            {
                await session.ConnectAsync(session.Code);
            }
            catch (Exception ex)
            {
                DungeonMessage.Show(this, "Sunucuya bağlanılamadı:\n" + ex.Message, "Bağlantı Hatası", MessageKind.Error);
                DialogResult = DialogResult.Cancel;
                return;
            }
            if (session.IsHost)
            {
                lblStatus.Text = "Arkadaşlarına oda kodunu gönder. Gelenler aşağıda görünecek.\nİstediğin an başlatabilirsin; boş koltuklara bilgisayar oturur.";
                btnStart.Enabled = true;
                UpdateList();
            }
            else
            {
                lblStatus.Text = "Bağlandı. Odayı kuran oyuncu aranıyor...";
                SendHello();
                helloTimer.Start();
            }
        }

        private void SendHello() => session.Send(new NetMessage { T = "hello", Name = session.MyName });

        private void UpdateList()
        {
            list.Items.Clear();
            list.Items.Add($"👑 {session.MyName} (oda kurucu)");
            foreach (var j in joined) list.Items.Add($"🙂 {j.name}");
            for (int i = joined.Count + 1; i < seats; i++) list.Items.Add("🤖 (boş — bilgisayar oynayacak)");
        }

        private void BroadcastLobby() => session.Send(new NetMessage
        {
            T = "lobby", Seats = seats, Names = new[] { session.MyName }.Concat(joined.Select(j => j.name)).ToList(),
            Settings = picker.Settings
        });

        private void OnMessage(NetMessage m)
        {
            if (session.IsHost)
            {
                if (m.T == "hello")
                {
                    if (!joined.Any(j => j.clientId == m.From))
                    {
                        if (joined.Count + 1 >= seats)
                        {
                            session.Send(new NetMessage { T = "notice", To = m.From, Text = "Oda dolu." });
                            return;
                        }
                        string name = string.IsNullOrWhiteSpace(m.Name) ? "Oyuncu" : m.Name.Trim();
                        string unique = name;
                        for (int k = 2; unique == session.MyName || joined.Any(j => j.name == unique); k++) unique = $"{name} {k}";
                        joined.Add((unique, m.From));
                        UpdateList();
                    }
                    BroadcastLobby();
                }
                else if (m.T == "bye")
                {
                    joined.RemoveAll(j => j.clientId == m.From);
                    UpdateList();
                    BroadcastLobby();
                }
            }
            else
            {
                if (m.T == "lobby")
                {
                    helloTimer.Interval = 8000; // kurucu bulundu, daha seyrek haber ver
                    if (m.Settings != null) picker.Settings = m.Settings;
                    lblStatus.Text = $"Odadasın! Oyuncular ({m.Names?.Count}/{m.Seats}):";
                    list.Items.Clear();
                    foreach (var n in m.Names ?? new()) list.Items.Add((list.Items.Count == 0 ? "👑 " : "🙂 ") + n);
                    for (int i = m.Names?.Count ?? 0; i < m.Seats; i++) list.Items.Add("🤖 (boş — bilgisayar oynayacak)");
                }
                else if (m.T == "notice")
                {
                    DungeonMessage.Show(this, m.Text, "Oda", MessageKind.Warning);
                    if (m.Text == "Oda dolu.") DialogResult = DialogResult.Cancel;
                }
                else if (m.T == "state" && m.State?.Players != null)
                {
                    if (m.State.Players.Any(p => p.ClientId == session.ClientId))
                    {
                        FirstState = m.State;
                        DialogResult = DialogResult.OK;
                    }
                }
                else if (m.T == "bye" && m.Text != null)
                {
                    DungeonMessage.Show(this, m.Text, "Oda", MessageKind.Warning);
                    DialogResult = DialogResult.Cancel;
                }
            }
        }

        private void OnLost(string reason)
        {
            DungeonMessage.Show(this, "Bağlantı koptu: " + reason, "Bağlantı", MessageKind.Error);
            DialogResult = DialogResult.Cancel;
        }

        private void StartGame()
        {
            string[] botNames = { "Bilge Bot", "Cesur Bot", "Kurnaz Bot", "Şanslı Bot", "Huysuz Bot" };
            Seating = new() { (session.MyName, session.ClientId, false) };
            foreach (var j in joined) Seating.Add((j.name, j.clientId, false));
            for (int b = 0; Seating.Count < seats; b++) Seating.Add((botNames[b], null, true));
            DialogResult = DialogResult.OK;
        }
    }
}
