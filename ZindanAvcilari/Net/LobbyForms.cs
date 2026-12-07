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

        /// <summary>Dil değiştirildi: menü kapanır ve yeni dille yeniden açılmalı.</summary>
        public bool Relaunch { get; private set; }

        public string PlayerName => txtName.Text.Trim();
        public int Seats => (int)numSeats.Value;
        public string Code => txtCode.Text.Trim().ToUpperInvariant();

        private readonly TextBox txtName, txtCode;
        private readonly NumericUpDown numSeats;
        private bool busy;
        private static readonly string NameFile = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "ZindanAvcilari", "isim.txt");

        public StartForm()
        {
            Text = L.T("Zindan Avcıları — Ana Menü", "Dungeon Hunters — Main Menu");
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(780, 560);

            // --- Başlık
            // Başlık ve alt yazı meşalelerin arasında kalır (meşale alanları titreşimle yeniden çizilir)
            Controls.Add(new TitleLabel(L.T("ZİNDAN AVCILARI", "DUNGEON HUNTERS")) { Bounds = new Rectangle(158, 26, 464, 70), Font = Theme.Serif(29f) });
            Controls.Add(new Label
            {
                Text = L.T("Kapıları tekmele, canavarları yen, bitiş seviyesine ilk sen ulaş!", "Kick doors, slay monsters, reach the winning level first!"),
                Bounds = new Rectangle(158, 98, 464, 26), ForeColor = Theme.TextDim, Font = Theme.Serif(11f, FontStyle.Italic),
                TextAlign = ContentAlignment.MiddleCenter
            });

            // --- Ad
            Controls.Add(new Label { Text = L.T("Kahramanının adı:", "Your hero's name:"), Bounds = new Rectangle(205, 145, 160, 26), Font = Theme.Serif(11f), ForeColor = Theme.Gold, TextAlign = ContentAlignment.MiddleRight });
            txtName = new TextBox { Bounds = new Rectangle(372, 144, 200, 28), MaxLength = 16, Font = Theme.Body(11f) };
            try { if (File.Exists(NameFile)) txtName.Text = File.ReadAllText(NameFile).Trim(); } catch { }
            if (txtName.Text.Length == 0) txtName.Text = Environment.UserName;
            Controls.Add(txtName);

            // --- Oda kur
            var gHost = Group(L.T("🌐 Oda Kur", "🌐 Host a Room"), 50);
            gHost.Controls.Add(Note(L.T("Yeni bir oda aç, oda kodunu arkadaşlarına gönder.", "Open a new room and send the room code to your friends."), 34));
            gHost.Controls.Add(new Label { Text = L.T("Oyuncu sayısı:", "Players:"), Bounds = new Rectangle(22, 88, 120, 26), ForeColor = Theme.Text, Font = Theme.Body(10.5f) });
            numSeats = new NumericUpDown { Minimum = 3, Maximum = 6, Value = 4, Bounds = new Rectangle(145, 86, 60, 28), Font = Theme.Body(11f) };
            gHost.Controls.Add(numSeats);
            gHost.Controls.Add(Note(L.T("Boş koltuklara bilgisayar oturur.", "The computer takes any empty seats."), 120));
            var bHost = Big(L.T("⚔ Oda Kur", "⚔ Host Room"), Theme.AccentHost);
            bHost.Click += (s, e) => StartOnline(host: true);
            gHost.Controls.Add(bHost);

            // --- Odaya katıl
            var gJoin = Group(L.T("🔑 Odaya Katıl", "🔑 Join a Room"), 400);
            gJoin.Controls.Add(Note(L.T("Arkadaşının verdiği 6 haneli oda kodunu yaz.", "Enter the 6-character room code from your friend."), 34));
            gJoin.Controls.Add(new Label { Text = L.T("Oda kodu:", "Room code:"), Bounds = new Rectangle(22, 88, 90, 26), ForeColor = Theme.Text, Font = Theme.Body(10.5f) });
            txtCode = new TextBox { Bounds = new Rectangle(115, 82, 150, 34), CharacterCasing = CharacterCasing.Upper, MaxLength = 6, Font = Theme.Mono(15f) };
            txtCode.KeyDown += (s, e) => { if (e.KeyCode == Keys.Enter) { e.SuppressKeyPress = true; StartOnline(host: false); } };
            gJoin.Controls.Add(txtCode);
            gJoin.Controls.Add(Note(L.T("Kodu odayı kuran arkadaşından al.", "Get the code from the friend hosting the room."), 120));
            var bJoin = Big(L.T("🚪 Katıl", "🚪 Join"), Theme.AccentPlay);
            bJoin.Click += (s, e) => StartOnline(host: false);
            gJoin.Controls.Add(bJoin);

            // --- Alt sıra: kurallar, tek bilgisayar, güncelleme, çıkış
            var bRules = Small(L.T("📜 Nasıl Oynanır?", "📜 How to Play"), Theme.AccentTurn, 30);
            bRules.Click += (s, e) => Dialogs.ShowRules(this);
            var bLocal = Small(L.T("💻 Tek Bilgisayar", "💻 Single PC"), Theme.AccentDoor, 214);
            bLocal.Click += (s, e) => StartLocal();
            btnUpdate = Small(L.T("⟳ Güncelle", "⟳ Update"), Theme.AccentMagic, 398);
            btnUpdate.Click += async (s, e) => await UpdateAsync();
            var bExit = Small(L.T("✕ Çıkış", "✕ Exit"), Theme.AccentDanger, 582);
            bExit.Click += (s, e) => Close();
            Controls.AddRange(new Control[] { bRules, bLocal, btnUpdate, bExit });

            // --- Dil düğmesi: diğer dili gösterir, basınca menü o dille yeniden açılır
            var bLang = new DungeonButton(L.En ? "🌐 Türkçe" : "🌐 English", Theme.AccentTurn)
            {
                Bounds = new Rectangle(676, 522, 94, 28), Font = Theme.Body(9f)
            };
            bLang.Click += (s, e) =>
            {
                if (busy || updating) return;
                if (PlayerName.Length > 0) SaveName();
                Relaunch = true;
                L.Set(L.En ? Language.Turkish : Language.English);
                Close();
            };
            Controls.Add(bLang);

            lblVersion = new Label
            {
                Text = L.T($"Sürüm {Updater.CurrentText} · Online oyun için internet bağlantısı yeterli.", $"Version {Updater.CurrentText} · An internet connection is all you need to play online."),
                Bounds = new Rectangle(100, 525, 570, 22), ForeColor = Theme.TextDim, Font = Theme.Body(8.5f, FontStyle.Italic), TextAlign = ContentAlignment.MiddleCenter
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
                btnUpdate.Text = L.T($"⟳ Yeni: {latest.Tag}", $"⟳ New: {latest.Tag}");
                btnUpdate.Accent = Theme.Torch;
                lblVersion.Text = L.T($"Sürüm {Updater.CurrentText} · Yeni sürüm hazır: {latest.Tag} — 'Güncelle' düğmesine bas.", $"Version {Updater.CurrentText} · New version available: {latest.Tag} — press 'Update'.");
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
                btnUpdate.Text = L.T("Kontrol ediliyor...", "Checking...");
                latest = await Updater.GetLatestAsync();
                if (!Updater.IsNewer(latest))
                {
                    DungeonMessage.Show(this, L.T($"En güncel sürümü kullanıyorsun ({Updater.CurrentText}).", $"You're using the latest version ({Updater.CurrentText})."), L.T("Güncelleme", "Update"), MessageKind.Info);
                    return;
                }
                if (!DungeonMessage.Ask(this, L.T($"Yeni sürüm hazır: {latest.Tag}\nŞu anki sürüm: {Updater.CurrentText}\n\nİndirilip program yeniden başlatılsın mı?", $"New version available: {latest.Tag}\nCurrent version: {Updater.CurrentText}\n\nDownload it and restart the game?"),
                        L.T("Güncelleme Var", "Update Available"), MessageKind.Question, L.T("Güncelle", "Update"), L.T("Sonra", "Later")))
                    return;
                var progress = new Progress<int>(p => btnUpdate.Text = p >= 0 ? L.T($"İndiriliyor %{p}", $"Downloading {p}%") : L.T("İndiriliyor...", "Downloading..."));
                await Updater.DownloadAndRestartAsync(latest, progress);
                Application.Exit();   // yeni sürüm başlatıldı
            }
            catch (UnauthorizedAccessException)
            {
                DungeonMessage.Show(this, L.T("Program bulunduğu klasöre yazamadı.\nExe'yi masaüstü gibi yazılabilir bir klasöre taşıyıp tekrar dene.", "The game couldn't write to its folder.\nMove the exe to a writable folder (such as the desktop) and try again."),
                    L.T("Güncelleme Başarısız", "Update Failed"), MessageKind.Error);
            }
            catch (Exception ex)
            {
                DungeonMessage.Show(this, L.T("Güncelleme yapılamadı:\n", "Update failed:\n") + L.Pick(ex.Message), L.T("Güncelleme Başarısız", "Update Failed"), MessageKind.Error);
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
            DungeonMessage.Show(this, L.T("Önce kahramanının adını yaz.", "Enter your hero's name first."), L.T("Ad Gerekli", "Name Required"), MessageKind.Warning);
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
                DungeonMessage.Show(this, L.T("Oda kodu 6 karakter olmalı.", "The room code must be 6 characters."), L.T("Geçersiz Kod", "Invalid Code"), MessageKind.Warning);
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
            Text = session.IsHost ? L.T("Oda Kuruldu — Oyuncular Bekleniyor", "Room Created — Waiting for Players") : L.T("Odaya Katılınıyor", "Joining the Room");
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = MinimizeBox = false;
            StartPosition = FormStartPosition.CenterParent;
            ClientSize = new Size(420, 590);

            Controls.Add(new OrnateHeader { Text = L.T("ODA KODU", "ROOM CODE"), Bounds = new Rectangle(110, 4, 200, 26), TextAlign = ContentAlignment.MiddleCenter });
            lblCode = new GlowCodeLabel { Text = session.Code, Bounds = new Rectangle(70, 32, 280, 58) };
            Controls.Add(lblCode);
            btnCopy = new DungeonButton(L.T("Kopyala", "Copy"), Theme.AccentGold) { Bounds = new Rectangle(155, 92, 110, 30) };
            btnCopy.Click += (s, e) => { Clipboard.SetText(session.Code); btnCopy.Text = L.T("Kopyalandı", "Copied"); };
            Controls.Add(btnCopy);

            lblStatus = new Label { Bounds = new Rectangle(20, 127, 380, 40), ForeColor = Theme.Text, Text = L.T("Sunucuya bağlanılıyor...", "Connecting to the server...") };
            Controls.Add(lblStatus);
            list = new ListBox { Bounds = new Rectangle(20, 170, 380, 150), Font = Theme.Body(11f) };
            Controls.Add(list);

            Controls.Add(new OrnateHeader
            {
                Text = session.IsHost ? L.T("ZİNDAN SEÇ", "CHOOSE A DUNGEON") : L.T("ZİNDAN (odayı kuran seçer)", "DUNGEON (chosen by the host)"), Bounds = new Rectangle(20, 330, 380, 26)
            });
            picker = new DungeonPicker { Bounds = new Rectangle(20, 362, 380, 150), ReadOnly = !session.IsHost };
            picker.SettingsChanged += (s, e) => { if (session.IsHost && btnStart.Enabled) BroadcastLobby(); };
            Controls.Add(picker);

            btnStart = new DungeonButton(session.IsHost ? L.T("⚔ Oyunu Başlat", "⚔ Start Game") : L.T("Odayı kuranın başlatması bekleniyor...", "Waiting for the host to start..."), Theme.AccentGold)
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
                DungeonMessage.Show(this, L.T("Sunucuya bağlanılamadı:\n", "Couldn't connect to the server:\n") + L.Pick(ex.Message), L.T("Bağlantı Hatası", "Connection Error"), MessageKind.Error);
                DialogResult = DialogResult.Cancel;
                return;
            }
            if (session.IsHost)
            {
                lblStatus.Text = L.T("Arkadaşlarına oda kodunu gönder. Gelenler aşağıda görünecek.\nİstediğin an başlatabilirsin; boş koltuklara bilgisayar oturur.", "Send the room code to your friends; they'll appear below as they join.\nStart whenever you like; the computer takes any empty seats.");
                btnStart.Enabled = true;
                UpdateList();
            }
            else
            {
                lblStatus.Text = L.T("Bağlandı. Odayı kuran oyuncu aranıyor...", "Connected. Looking for the host...");
                SendHello();
                helloTimer.Start();
            }
        }

        private void SendHello() => session.Send(new NetMessage { T = "hello", Name = session.MyName });

        private void UpdateList()
        {
            list.Items.Clear();
            list.Items.Add(L.T($"👑 {session.MyName} (oda kurucu)", $"👑 {session.MyName} (host)"));
            foreach (var j in joined) list.Items.Add($"🙂 {j.name}");
            for (int i = joined.Count + 1; i < seats; i++) list.Items.Add(L.T("🤖 (boş — bilgisayar oynayacak)", "🤖 (empty — the computer will play)"));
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
                            session.Send(new NetMessage { T = "notice", To = m.From, Text = L.B("Oda dolu.", "Room is full.") });
                            return;
                        }
                        string name = string.IsNullOrWhiteSpace(m.Name) ? L.T("Oyuncu", "Player") : m.Name.Trim();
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
                    lblStatus.Text = L.T($"Odadasın! Oyuncular ({m.Names?.Count}/{m.Seats}):", $"You're in the room! Players ({m.Names?.Count}/{m.Seats}):");
                    list.Items.Clear();
                    foreach (var n in m.Names ?? new()) list.Items.Add((list.Items.Count == 0 ? "👑 " : "🙂 ") + n);
                    for (int i = m.Names?.Count ?? 0; i < m.Seats; i++) list.Items.Add(L.T("🤖 (boş — bilgisayar oynayacak)", "🤖 (empty — the computer will play)"));
                }
                else if (m.T == "notice")
                {
                    DungeonMessage.Show(this, m.Text, L.T("Oda", "Room"), MessageKind.Warning);
                    if (m.Text != null && m.Text.StartsWith("Oda dolu.")) DialogResult = DialogResult.Cancel;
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
                    DungeonMessage.Show(this, m.Text, L.T("Oda", "Room"), MessageKind.Warning);
                    DialogResult = DialogResult.Cancel;
                }
            }
        }

        private void OnLost(string reason)
        {
            DungeonMessage.Show(this, L.T("Bağlantı koptu: ", "Connection lost: ") + L.Pick(reason), L.T("Bağlantı", "Connection"), MessageKind.Error);
            DialogResult = DialogResult.Cancel;
        }

        private void StartGame()
        {
            string[] botNames = { L.T("Bilge Bot", "Wise Bot"), L.T("Cesur Bot", "Brave Bot"), L.T("Kurnaz Bot", "Sly Bot"), L.T("Şanslı Bot", "Lucky Bot"), L.T("Huysuz Bot", "Grumpy Bot") };
            Seating = new() { (session.MyName, session.ClientId, false) };
            foreach (var j in joined) Seating.Add((j.name, j.clientId, false));
            for (int b = 0; Seating.Count < seats; b++) Seating.Add((botNames[b], null, true));
            DialogResult = DialogResult.OK;
        }
    }
}
