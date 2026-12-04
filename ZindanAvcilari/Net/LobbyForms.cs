namespace ZindanAvcilari.Net
{
    public enum StartMode { Local, Host, Join }

    /// <summary>Açılış ekranı: tek bilgisayar, online oda kur veya odaya katıl.</summary>
    public class StartForm : ThemedForm
    {
        public StartMode Mode { get; private set; }
        public string PlayerName => txtName.Text.Trim();
        public int Seats => (int)numSeats.Value;
        public string Code => txtCode.Text.Trim().ToUpperInvariant();
        public List<(string name, bool ai)> LocalSetup { get; private set; }

        private readonly TextBox txtName, txtCode;
        private readonly NumericUpDown numSeats;
        private static readonly string NameFile = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "ZindanAvcilari", "isim.txt");

        public StartForm()
        {
            Text = "Zindan Avcıları";
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = MinimizeBox = false;
            StartPosition = FormStartPosition.CenterParent;
            ClientSize = new Size(460, 470);

            // Başlık: kılıç simgeleri TitleLabel tarafından iki yana çiziliyor
            Controls.Add(new TitleLabel("ZİNDAN AVCILARI") { Bounds = new Rectangle(0, 6, 460, 56) });
            Controls.Add(new Label { Text = "Adın:", Bounds = new Rectangle(40, 75, 60, 25), Font = Theme.Serif(10.5f), ForeColor = Theme.Gold });
            txtName = new TextBox { Bounds = new Rectangle(110, 72, 300, 25), MaxLength = 16 };
            try { if (File.Exists(NameFile)) txtName.Text = File.ReadAllText(NameFile).Trim(); } catch { }
            if (txtName.Text.Length == 0) txtName.Text = Environment.UserName;
            Controls.Add(txtName);

            // --- Online oda kur
            var gHost = Group("🌐 Online Oda Kur", 115, 95);
            gHost.Controls.Add(new Label { Text = "Oyuncu sayısı:", Bounds = new Rectangle(15, 30, 110, 25), ForeColor = Theme.Text });
            numSeats = new NumericUpDown { Minimum = 3, Maximum = 6, Value = 4, Bounds = new Rectangle(130, 28, 55, 25) };
            gHost.Controls.Add(numSeats);
            gHost.Controls.Add(new Label { Text = "Boş koltuklara bilgisayar oturur.", Bounds = new Rectangle(15, 60, 230, 22), ForeColor = Theme.TextDim, Font = Theme.Body(8.5f) });
            var bHost = Big("Oda Kur", Theme.AccentHost, new Rectangle(250, 28, 140, 50));
            bHost.Click += (s, e) => Finish(StartMode.Host);
            gHost.Controls.Add(bHost);

            // --- Odaya katıl
            var gJoin = Group("🔑 Online Odaya Katıl", 222, 95);
            gJoin.Controls.Add(new Label { Text = "Oda kodu:", Bounds = new Rectangle(15, 30, 80, 25), ForeColor = Theme.Text });
            txtCode = new TextBox { Bounds = new Rectangle(100, 27, 120, 30), CharacterCasing = CharacterCasing.Upper, MaxLength = 6, Font = Theme.Mono(13f) };
            gJoin.Controls.Add(txtCode);
            gJoin.Controls.Add(new Label { Text = "Kodu odayı kuran arkadaşından al.", Bounds = new Rectangle(15, 62, 230, 22), ForeColor = Theme.TextDim, Font = Theme.Body(8.5f) });
            var bJoin = Big("Katıl", Theme.AccentPlay, new Rectangle(250, 28, 140, 50));
            bJoin.Click += (s, e) => Finish(StartMode.Join);
            gJoin.Controls.Add(bJoin);

            // --- Tek bilgisayar
            var gLocal = Group("💻 Tek Bilgisayar", 329, 95);
            gLocal.Controls.Add(new Label { Text = "Bilgisayara karşı ya da\naynı bilgisayarda sırayla oyna.", Bounds = new Rectangle(15, 28, 230, 45), ForeColor = Theme.TextDim, Font = Theme.Body(9f) });
            var bLocal = Big("Başla", Theme.AccentDoor, new Rectangle(250, 28, 140, 50));
            bLocal.Click += (s, e) => Finish(StartMode.Local);
            gLocal.Controls.Add(bLocal);

            Controls.Add(new Label
            {
                Text = "Online oyun KaripTV sunucusu üzerinden çalışır; internet bağlantısı yeterli.",
                Bounds = new Rectangle(20, 435, 420, 22), ForeColor = Theme.TextDim, Font = Theme.Body(8.5f, FontStyle.Italic), TextAlign = ContentAlignment.MiddleCenter
            });
        }

        private BrassGroupBox Group(string title, int y, int h)
        {
            var g = new BrassGroupBox { Text = title, Bounds = new Rectangle(25, y, 410, h) };
            Controls.Add(g);
            return g;
        }

        private static DungeonButton Big(string text, Color accent, Rectangle r) =>
            new(text, accent) { Bounds = r, Font = Theme.Serif(11.5f) };

        private void Finish(StartMode mode)
        {
            if (PlayerName.Length == 0) { MessageBox.Show(this, "Önce adını yaz."); return; }
            if (mode == StartMode.Join && Code.Length != 6) { MessageBox.Show(this, "Oda kodu 6 karakter olmalı."); return; }
            if (mode == StartMode.Local)
            {
                using var setup = new SetupForm(PlayerName);
                if (setup.ShowDialog(this) != DialogResult.OK) return;
                LocalSetup = setup.Result;
            }
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(NameFile));
                File.WriteAllText(NameFile, PlayerName);
            }
            catch { }
            Mode = mode;
            DialogResult = DialogResult.OK;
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
        private readonly List<(string name, string clientId)> joined = new();
        private readonly System.Windows.Forms.Timer helloTimer = new() { Interval = 2500 };

        /// <summary>Odayı kuran için: koltuklar (ad, istemci kimliği, bilgisayar mı).</summary>
        public List<(string name, string clientId, bool ai)> Seating { get; private set; }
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
            ClientSize = new Size(420, 420);

            Controls.Add(new OrnateHeader { Text = "ODA KODU", Bounds = new Rectangle(110, 4, 200, 26), TextAlign = ContentAlignment.MiddleCenter });
            lblCode = new GlowCodeLabel { Text = session.Code, Bounds = new Rectangle(70, 32, 280, 58) };
            Controls.Add(lblCode);
            btnCopy = new DungeonButton("Kopyala", Theme.AccentGold) { Bounds = new Rectangle(155, 92, 110, 30) };
            btnCopy.Click += (s, e) => { Clipboard.SetText(session.Code); btnCopy.Text = "Kopyalandı"; };
            Controls.Add(btnCopy);

            lblStatus = new Label { Bounds = new Rectangle(20, 127, 380, 40), ForeColor = Theme.Text, Text = "Sunucuya bağlanılıyor..." };
            Controls.Add(lblStatus);
            list = new ListBox { Bounds = new Rectangle(20, 170, 380, 170), Font = Theme.Body(11f) };
            Controls.Add(list);

            btnStart = new DungeonButton(session.IsHost ? "⚔ Oyunu Başlat" : "Odayı kuranın başlatması bekleniyor...", Theme.AccentGold)
            {
                Bounds = new Rectangle(20, 355, 380, 46), Enabled = false, Font = Theme.Serif(12f)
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
                MessageBox.Show(this, "Sunucuya bağlanılamadı:\n" + ex.Message, "Bağlantı Hatası", MessageBoxButtons.OK, MessageBoxIcon.Error);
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
            T = "lobby", Seats = seats, Names = new[] { session.MyName }.Concat(joined.Select(j => j.name)).ToList()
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
                    lblStatus.Text = $"Odadasın! Oyuncular ({m.Names?.Count}/{m.Seats}):";
                    list.Items.Clear();
                    foreach (var n in m.Names ?? new()) list.Items.Add((list.Items.Count == 0 ? "👑 " : "🙂 ") + n);
                    for (int i = m.Names?.Count ?? 0; i < m.Seats; i++) list.Items.Add("🤖 (boş — bilgisayar oynayacak)");
                }
                else if (m.T == "notice")
                {
                    MessageBox.Show(this, m.Text, "Oda");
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
                    MessageBox.Show(this, m.Text, "Oda");
                    DialogResult = DialogResult.Cancel;
                }
            }
        }

        private void OnLost(string reason)
        {
            MessageBox.Show(this, "Bağlantı koptu: " + reason, "Bağlantı", MessageBoxButtons.OK, MessageBoxIcon.Warning);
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
