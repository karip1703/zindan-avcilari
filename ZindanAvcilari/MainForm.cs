using ZindanAvcilari.Net;

namespace ZindanAvcilari
{
    /// <summary>Oyunun çalışma şekli.</summary>
    public enum Mode
    {
        Local,   // tek bilgisayar: oyun burada çalışır
        Host,    // online, odayı kuran: oyun burada çalışır ve durumu herkese yayınlanır
        Client   // online, katılan: hamleleri kurucuya gönderir, durumu ondan alır
    }

    public class MainForm : ThemedForm
    {
        private Game game;
        private Mode mode;
        private NetSession session;

        private int viewerIndex = -1;       // yerel oyunda kartları gösterilen oyuncu
        private int myIndex = -1;           // online oyunda benim koltuğum
        private int frontIndex = -1;        // önündeki kartları görüntülenen oyuncu
        private int lastCurrentIndex = -1;
        private int targetMonsterIndex = -1;
        private int lastSeq;
        private string answeredHelpKey;
        private DateTime lastBroadcast;
        private readonly HashSet<Card> selected = new();
        private bool busy, gameOverShown, syncingCombo, helpDialogOpen;
        private readonly List<(string name, bool ai)> autoStart;
        private readonly Launch launch;
        private bool leaveConfirmed;

        /// <summary>Pencere kapanırken ana menüye dönülsün mü (yoksa program kapanır).</summary>
        public bool ReturnToMenu { get; private set; }

        /// <summary>Ana menüden gelen oyunu başlatır.</summary>
        public MainForm(Launch launch) : this((List<(string name, bool ai)>)null)
        {
            this.launch = launch;
        }

        // Arayüz elemanları
        private FlowLayoutPanel flowPlayers, flowMonsters, flowHand, flowFront;
        private Label lblInfo, lblPower, lblDeck, lblDice, lblFront, lblStats, lblHandTitle, lblNet;
        private DungeonButton btnKick, btnTrouble, btnLoot, btnEnd, btnPlay, btnSell, btnDonate, btnDiscard, btnAbility, btnHelp, btnResolve;
        private ComboBox cmbViewer;
        private RichTextBox rtbLog;
        private DiceControl dice;
        private ToolStripMenuItem miPause, miTakeover, miCode;
        private readonly System.Windows.Forms.Timer aiTimer = new() { Interval = 900 };


        public MainForm(List<(string name, bool ai)> autoStart = null)
        {
            this.autoStart = autoStart;
            Text = "Zindan Avcıları — Kart Oyunu";
            Size = new Size(1460, 940);
            MinimumSize = new Size(1200, 800);
            StartPosition = FormStartPosition.CenterScreen;
            Font = Theme.Body(9f);
            DoubleBuffered = true;
            BuildUi();
            aiTimer.Tick += AiTick;
            KeyPreview = true;
            KeyDown += (s, e) =>
            {
                // Delete: seçili kartları at (metin kutusu/liste odaktayken değil)
                if (e.KeyCode == Keys.Delete && btnDiscard.Enabled && ActiveControl is not (TextBoxBase or ComboBox))
                {
                    e.Handled = true;
                    DiscardSelected();
                }
            };
            Shown += (s, e) =>
            {
                if (this.autoStart != null) StartLocal(this.autoStart);
                else if (launch != null) StartFromLaunch(launch);
            };
            FormClosing += (s, e) =>
            {
                if (!leaveConfirmed && e.CloseReason == CloseReason.UserClosing && !ConfirmLeave()) { e.Cancel = true; return; }
                LeaveSession();
            };
        }

        // =================================================================== ARAYÜZ KURULUMU

        private DungeonButton MakeButton(string text, Color accent, EventHandler click)
        {
            var b = new DungeonButton(text, accent) { Width = 190, Height = 29, Margin = new Padding(3, 2, 3, 2) };
            b.Click += click;
            return b;
        }

        private static OrnateHeader Header(string text) => new()
        {
            Text = text, Width = 190, Height = 24, Font = Theme.Serif(9.5f), Margin = new Padding(3, 3, 3, 0)
        };

        private void BuildUi()
        {
            // --- Menü
            var menu = new MenuStrip { Renderer = new DungeonMenuRenderer(), ForeColor = Theme.Text, Font = Theme.Body(9f) };
            var mGame = new ToolStripMenuItem("Oyun");
            mGame.DropDownItems.Add("Ana Menüye Dön", null, (s, e) => BackToMenu(false));
            miCode = new ToolStripMenuItem("Oda kodunu kopyala", null, (s, e) => { if (session != null) { Clipboard.SetText(session.Code); Warn($"Oda kodu kopyalandı: {session.Code}"); } });
            mGame.DropDownItems.Add(miCode);
            mGame.DropDownItems.Add("Nasıl Oynanır?", null, (s, e) => Dialogs.ShowRules(this));
            mGame.DropDownItems.Add(new ToolStripSeparator());
            mGame.DropDownItems.Add("Çıkış", null, (s, e) => Close());
            var mSet = new ToolStripMenuItem("Ayarlar");
            miPause = new ToolStripMenuItem("Bilgisayar savaşlarında müdahale için bekle") { CheckOnClick = true, Checked = true };
            miPause.CheckedChanged += (s, e) => { if (game != null && mode != Mode.Client) game.PauseForHumans = miPause.Checked; };
            mSet.DropDownItems.Add(miPause);
            var mSpeed = new ToolStripMenuItem("Bilgisayar hızı");
            foreach (var (name, ms) in new[] { ("Yavaş", 1600), ("Normal", 900), ("Hızlı", 350) })
                mSpeed.DropDownItems.Add(name, null, (s, e) => aiTimer.Interval = ms);
            mSet.DropDownItems.Add(mSpeed);
            miTakeover = new ToolStripMenuItem("Bir oyuncuyu bilgisayara devret...", null, (s, e) => TakeOver());
            mSet.DropDownItems.Add(miTakeover);
            mSet.DropDownItems.Add(new ToolStripSeparator());
            mSet.DropDownItems.Add(BuildSelectionColorMenu());
            mSet.DropDownItems.Add("Kart resimleri klasörünü aç...", null, (s, e) =>
            {
                try
                {
                    Directory.CreateDirectory(CardArt.LooseFolder);
                    System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(CardArt.LooseFolder) { UseShellExecute = true });
                    Warn("Bu klasöre kart adıyla adlandırılmış .png/.jpg resimler koyup oyunu yeniden açarsan kartlarda görünür.\n(Örnek: dev-orumcek.png)");
                }
                catch (Exception ex) { Warn("Klasör açılamadı: " + ex.Message); }
            });
            menu.Items.Add(mGame);
            menu.Items.Add(mSet);
            menu.Items.Add(new ToolStripMenuItem("Kurallar", null, (s, e) => Dialogs.ShowRules(this)));
            lblNet = new Label { AutoSize = true, ForeColor = Theme.GoldBright, Font = Theme.Serif(9.5f), BackColor = Color.Transparent };
            menu.Items.Add(new ToolStripControlHost(lblNet) { Alignment = ToolStripItemAlignment.Right });

            // --- Ana tablo (taş duvar zemin)
            var root = new StoneTable(Surface.Wall) { Dock = DockStyle.Fill, RowCount = 3, ColumnCount = 1 };
            root.RowStyles.Add(new RowStyle(SizeType.Absolute, 112));
            root.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
            root.RowStyles.Add(new RowStyle(SizeType.Absolute, 384));

            flowPlayers = new StoneFlowPanel(Surface.Panel) { Dock = DockStyle.Fill, Padding = new Padding(6), WrapContents = false, AutoScroll = true, Margin = new Padding(4, 4, 4, 2) };
            root.Controls.Add(flowPlayers, 0, 0);

            // --- Orta bölüm: sol butonlar | savaş alanı | günlük
            var mid = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 3, RowCount = 1, Margin = new Padding(0), BackColor = Color.Transparent };
            mid.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 210));
            mid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            mid.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 380));

            var left = new FlowLayoutPanel { Dock = DockStyle.Fill, FlowDirection = FlowDirection.TopDown, WrapContents = false, AutoScroll = true, Padding = new Padding(6, 0, 0, 0), BackColor = Color.Transparent };
            btnKick = MakeButton("🚪 Kapıyı Tekmele", Theme.AccentDoor, (s, e) => Act(new Intent { A = "kick" }));
            btnTrouble = MakeButton("👹 Bela Ara", Theme.AccentDanger, (s, e) => LookForTrouble());
            btnLoot = MakeButton("💰 Odayı Yağmala", Theme.AccentGold, (s, e) => Act(new Intent { A = "loot" }));
            btnEnd = MakeButton("⏭ Turu Bitir", Theme.AccentTurn, (s, e) => Act(new Intent { A = "end" }));
            btnPlay = MakeButton("▶ Seçili Kartı Oyna", Theme.AccentPlay, (s, e) => PlaySelected());
            btnSell = MakeButton("🪙 Seçilenleri Sat", Theme.AccentGold, (s, e) => SellSelected());
            btnDonate = MakeButton("🎁 Seçilenleri Bağışla", Theme.AccentDonate, (s, e) => DonateSelected());
            btnDiscard = MakeButton("🗑 Seçilenleri At", Theme.AccentDiscard, (s, e) => DiscardSelected());
            btnAbility = MakeButton("✨ Yetenek Kullan", Theme.AccentMagic, (s, e) => UseAbility());
            dice = new DiceControl { Margin = new Padding(20, 0, 3, 0) };
            lblDice = new Label { AutoSize = false, Width = 150, Height = 60, ForeColor = Theme.Text, BackColor = Color.Transparent, TextAlign = ContentAlignment.MiddleLeft, Font = Theme.Serif(9.5f) };
            lblDeck = new Label { AutoSize = false, Width = 140, Height = 60, ForeColor = Theme.TextDim, BackColor = Color.Transparent, TextAlign = ContentAlignment.MiddleLeft, Font = Theme.Body(9f) };
            left.Controls.AddRange(new Control[]
            {
                Header("SIRA HAMLELERİ"), btnKick, btnTrouble, btnLoot, btnEnd,
                Header("KART HAMLELERİ"), btnPlay, btnSell, btnDonate, btnDiscard, btnAbility
            });
            mid.Controls.Add(left, 0, 0);

            var center = new Panel { Dock = DockStyle.Fill, Padding = new Padding(6), BackColor = Color.Transparent };
            lblInfo = new Label { Dock = DockStyle.Top, Height = 44, ForeColor = Theme.Text, BackColor = Color.Transparent, Font = Theme.Serif(13f), TextAlign = ContentAlignment.MiddleLeft };
            lblPower = new Label { Dock = DockStyle.Top, Height = 34, ForeColor = Theme.Gold, BackColor = Color.Transparent, Font = Theme.Serif(13.5f), TextAlign = ContentAlignment.MiddleLeft };
            flowMonsters = new StoneFlowPanel(Surface.Floor) { Dock = DockStyle.Fill, AutoScroll = true };
            var combatButtons = new FlowLayoutPanel { Dock = DockStyle.Bottom, Height = 68, Padding = new Padding(0, 2, 0, 0), WrapContents = false, BackColor = Color.Transparent };
            btnHelp = MakeButton("🤝 Yardım İste", Theme.AccentTurn, (s, e) => AskHelp());
            btnResolve = MakeButton("⚔ Savaşı Bitir", Theme.AccentDanger, (s, e) => ResolveCombat());
            btnHelp.Margin = btnResolve.Margin = new Padding(3, 16, 3, 3);
            combatButtons.Controls.AddRange(new Control[] { btnHelp, btnResolve, dice, lblDice, lblDeck });
            center.Controls.Add(flowMonsters);
            center.Controls.Add(combatButtons);
            center.Controls.Add(lblPower);
            center.Controls.Add(lblInfo);
            mid.Controls.Add(center, 1, 0);

            var right = new Panel { Dock = DockStyle.Fill, Padding = new Padding(4), BackColor = Color.Transparent };
            rtbLog = new RichTextBox
            {
                Dock = DockStyle.Fill, ReadOnly = true, BackColor = Theme.ParchmentLight, ForeColor = Theme.Ink, BorderStyle = BorderStyle.None,
                Font = Theme.Body(9f)
            };
            var logFrame = new Panel { Dock = DockStyle.Fill, Padding = new Padding(2), BackColor = Theme.GoldDark };
            logFrame.Controls.Add(rtbLog);
            right.Controls.Add(logFrame);
            right.Controls.Add(new OrnateHeader { Text = "📜 Oyun Günlüğü", Dock = DockStyle.Top, Height = 28 });
            mid.Controls.Add(right, 2, 0);
            root.Controls.Add(mid, 0, 1);

            // --- Alt bölüm: el | önündeki kartlar
            var bottom = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 2, RowCount = 1, BackColor = Color.Transparent, Margin = new Padding(0) };
            bottom.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 57));
            bottom.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 43));

            var handPanel = new Panel { Dock = DockStyle.Fill, BackColor = Color.Transparent, Margin = new Padding(4, 0, 2, 4) };
            var handTop = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 34, Padding = new Padding(4, 2, 0, 0), BackColor = Color.Transparent, WrapContents = false };
            lblHandTitle = new OrnateHeader { Text = "🂠 Kartları gösterilen oyuncu:", AutoSize = true, MinimumSize = new Size(10, 28), Padding = new Padding(0, 0, 8, 0), Margin = new Padding(0, 0, 4, 0) };
            handTop.Controls.Add(lblHandTitle);
            cmbViewer = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Width = 170, Margin = new Padding(3, 3, 3, 0) };
            cmbViewer.SelectedIndexChanged += (s, e) =>
            {
                if (syncingCombo || game == null || cmbViewer.SelectedItem is not Player p) return;
                viewerIndex = game.Players.IndexOf(p);
                frontIndex = viewerIndex;
                selected.Clear();
                RefreshAll();
            };
            handTop.Controls.Add(cmbViewer);
            handTop.Controls.Add(new Label { Text = "(tek tık: seç · çift tık: oyna)", AutoSize = true, ForeColor = Theme.TextDim, BackColor = Color.Transparent, Margin = new Padding(8, 7, 0, 0) });
            flowHand = new StoneFlowPanel(Surface.Panel) { Dock = DockStyle.Fill, AutoScroll = true };
            handPanel.Controls.Add(flowHand);
            handPanel.Controls.Add(handTop);
            bottom.Controls.Add(handPanel, 0, 0);

            var frontPanel = new Panel { Dock = DockStyle.Fill, BackColor = Color.Transparent, Margin = new Padding(2, 0, 4, 4) };
            lblFront = new OrnateHeader { Dock = DockStyle.Top, Height = 28, Padding = new Padding(4, 0, 0, 0) };
            lblStats = new Label { Dock = DockStyle.Top, Height = 20, ForeColor = Theme.TextDim, BackColor = Color.Transparent, Padding = new Padding(4, 2, 0, 0), Font = Theme.Body(9f) };
            flowFront = new StoneFlowPanel(Surface.Panel) { Dock = DockStyle.Fill, AutoScroll = true };
            frontPanel.Controls.Add(flowFront);
            frontPanel.Controls.Add(lblStats);
            frontPanel.Controls.Add(lblFront);
            bottom.Controls.Add(frontPanel, 1, 0);
            root.Controls.Add(bottom, 0, 2);

            Controls.Add(root);
            Controls.Add(menu);
            MainMenuStrip = menu;
        }

        // =================================================================== OYUN BAŞLATMA

        private void StartFromLaunch(Launch l)
        {
            switch (l.Mode)
            {
                case StartMode.Local: StartLocal(l.LocalSetup, l.Settings); break;
                case StartMode.Host: StartHost(l.Session, l.Seating, l.Settings); break;
                case StartMode.Join: StartClient(l.Session, l.FirstState); break;
            }
        }

        /// <summary>Oyunu bırakıp ana menüye döner. force: onay sormadan (bağlantı koptuğunda, oyun bittiğinde).</summary>
        private void BackToMenu(bool force)
        {
            if (!force && !ConfirmLeave()) return;
            leaveConfirmed = true;
            ReturnToMenu = true;
            Close();
        }

        private void ResetView()
        {
            aiTimer.Stop();
            rtbLog.Clear();
            viewerIndex = myIndex = frontIndex = lastCurrentIndex = targetMonsterIndex = -1;
            lastSeq = 0;
            answeredHelpKey = null;
            selected.Clear();
            gameOverShown = false;
            lblDice.Text = "";
        }

        private void HookLocalEvents()
        {
            game.Logged += AppendLog;
            game.DiceRolled += (p, roll, total, esc) => ShowDice(p.Name, roll, total, esc);
        }

        public void StartLocal(List<(string name, bool ai)> players, GameSettings settings = null)
        {
            ResetView();
            mode = Mode.Local;
            session = null;
            game = new Game(players, settings) { PauseForHumans = miPause.Checked, HumanWaitSeconds = 0 };
            HookLocalEvents();
            BuildPlayerBoxes();
            game.Start();
            AfterChange();
            aiTimer.Start();
        }

        private void StartHost(NetSession s, List<(string name, string clientId, bool ai)> seating, GameSettings settings)
        {
            ResetView();
            mode = Mode.Host;
            session = s;
            session.Received += OnNetMessage;
            session.Lost += OnNetLost;
            game = new Game(seating.Select(x => (x.name, x.ai)), settings) { PauseForHumans = miPause.Checked, HumanWaitSeconds = 20 };
            for (int i = 0; i < seating.Count; i++) game.Players[i].ClientId = seating[i].clientId;
            myIndex = 0;
            HookLocalEvents();
            game.StartRecording();
            BuildPlayerBoxes();
            game.Start();
            AfterChange();
            aiTimer.Start();
        }

        private void StartClient(NetSession s, Snapshot first)
        {
            ResetView();
            mode = Mode.Client;
            session = s;
            session.Received += OnNetMessage;
            session.Lost += OnNetLost;
            game = new Game();
            game.ApplySnapshot(first);
            BuildPlayerBoxes();
            ApplyState(first, true);
        }

        private void BuildPlayerBoxes()
        {
            flowPlayers.Controls.Clear();
            for (int i = 0; i < game.Players.Count; i++)
            {
                var box = new PlayerBox(game.Players[i]);
                int idx = i;
                box.Click += (s, e) => { frontIndex = idx; RefreshAll(); };
                flowPlayers.Controls.Add(box);
            }
            syncingCombo = true;
            cmbViewer.Items.Clear();
            foreach (var p in game.Players.Where(p => !p.IsAI)) cmbViewer.Items.Add(p);
            syncingCombo = false;
            cmbViewer.Visible = mode == Mode.Local;
            miCode.Visible = mode != Mode.Local;
            miTakeover.Visible = mode == Mode.Host;
            miPause.Enabled = mode != Mode.Client;
            Text = "Zindan Avcıları — " + (mode == Mode.Local ? "Tek Bilgisayar" : $"Online Oda {session.Code}" + (mode == Mode.Host ? " (kurucu)" : ""));
            lblNet.Text = NetLabel();
        }

        /// <summary>Menü çubuğunun sağındaki yazı: zindan, hedef seviye ve oda kodu.</summary>
        private string NetLabel() =>
            $"{GameSettings.Icon(game.Settings.Difficulty)} {game.Settings.Name()} · Hedef {game.WinLevel}. seviye   " +
            (mode == Mode.Local ? "" : $"🌐 Oda: {session.Code}   ");

        private bool ConfirmLeave() =>
            game == null || game.Phase == Phase.GameOver || mode == Mode.Local ||
            DungeonMessage.Ask(this, mode == Mode.Host ? "Odayı kapatırsan oyun herkes için biter. Emin misin?" : "Oyundan ayrılırsan yerine bilgisayar oynar. Emin misin?",
                "Oyundan Çık", MessageKind.Warning, "Ayrıl", "Kal");

        private void LeaveSession()
        {
            aiTimer.Stop();
            if (session == null) return;
            try
            {
                session.Received -= OnNetMessage;
                session.Lost -= OnNetLost;
                if (game?.Phase != Phase.GameOver)
                    session.Send(new NetMessage { T = "bye", Text = mode == Mode.Host ? "Odayı kuran oyuncu oyunu kapattı." : null });
                Thread.Sleep(150); // son mesajın gitmesi için kısa bekleme
            }
            catch { }
            session.Dispose();
            session = null;
        }

        // =================================================================== AĞ

        private void BroadcastState()
        {
            if (mode != Mode.Host || session == null) return;
            session.Send(new NetMessage { T = "state", State = game.ToSnapshot() });
            lastBroadcast = DateTime.Now;
        }

        private void OnNetMessage(NetMessage m)
        {
            if (game == null) return;
            if (mode == Mode.Host)
            {
                var seat = m.From == null ? null : game.Players.FirstOrDefault(p => p.ClientId == m.From);
                switch (m.T)
                {
                    case "intent":
                        if (seat == null) return;
                        var err = IntentExecutor.Execute(game, seat, m.Intent);
                        if (err != null) session.Send(new NetMessage { T = "notice", To = m.From, Text = err });
                        AfterChange();
                        break;
                    case "hello":
                        // Oyun başladıktan sonra gelen: yeniden bağlanan oyuncu
                        seat ??= game.Players.FirstOrDefault(p => p.Name == m.Name && p.ClientId != session.ClientId && (!p.IsAI || p.ClientId != null));
                        if (seat == null)
                        {
                            session.Send(new NetMessage { T = "notice", To = m.From, Text = "Oyun başladı; bu odada senin için koltuk yok." });
                            return;
                        }
                        seat.ClientId = m.From;
                        if (seat.IsAI) { seat.IsAI = false; game.Log($"{seat.Name} geri döndü ve koltuğunu aldı."); }
                        else game.Log($"{seat.Name} bağlandı.");
                        AfterChange();
                        break;
                    case "bye":
                        if (seat == null || seat.IsAI) return;
                        seat.IsAI = true;
                        game.Log($"{seat.Name} oyundan ayrıldı; yerine bilgisayar oynayacak. (Aynı adla tekrar katılırsa koltuğunu geri alır.)");
                        AfterChange();
                        break;
                }
            }
            else
            {
                switch (m.T)
                {
                    case "state":
                        if (m.State != null) ApplyState(m.State, false);
                        break;
                    case "notice":
                        Warn(m.Text);
                        break;
                    case "bye":
                        if (m.Text != null && game.Players.FirstOrDefault()?.ClientId == m.From)
                        {
                            aiTimer.Stop();
                            Warn(m.Text);
                            session.Received -= OnNetMessage;
                            game.Phase = Phase.GameOver;
                            gameOverShown = true;
                            RefreshAll();
                        }
                        break;
                }
            }
        }

        private void ApplyState(Snapshot s, bool first)
        {
            if (!first && s.Seq <= lastSeq && s.Seq > 1) return; // eski/yinelenen mesaj
            lastSeq = s.Seq;
            game.ApplySnapshot(s);
            myIndex = game.Players.FindIndex(p => p.ClientId == session.ClientId);
            foreach (var line in s.Logs ?? new()) AppendLog(line);
            if (s.Dice?.Count > 0)
            {
                var d = s.Dice[^1];
                ShowDice(d.Player >= 0 && d.Player < game.Players.Count ? game.Players[d.Player].Name : "?", d.Roll, d.Total, d.Escaped);
            }
            RefreshAll();
            CheckGameOver();
        }

        private async void OnNetLost(string reason)
        {
            if (session == null) return;
            lblNet.Text = "⚠ Bağlantı koptu, yeniden bağlanılıyor...";
            var old = session;
            old.Received -= OnNetMessage;
            old.Lost -= OnNetLost;
            for (int attempt = 1; attempt <= 5 && session == old; attempt++)
            {
                try
                {
                    var fresh = new NetSession(old.ClientId) { IsHost = old.IsHost, MyName = old.MyName };
                    await fresh.ConnectAsync(old.Code);
                    old.Dispose();
                    session = fresh;
                    session.Received += OnNetMessage;
                    session.Lost += OnNetLost;
                    lblNet.Text = NetLabel();
                    if (mode == Mode.Host) BroadcastState();
                    else session.Send(new NetMessage { T = "hello", Name = session.MyName });
                    return;
                }
                catch { await Task.Delay(2000 * attempt); }
            }
            if (session == old)
            {
                lblNet.Text = "⚠ Bağlantı yok";
                if (DungeonMessage.Ask(this, "Sunucu bağlantısı koptu ve yeniden kurulamadı.\n" + reason + "\n\nAna menüye dönülsün mü?",
                        "Bağlantı Koptu", MessageKind.Error, "Ana Menü", "Burada Kal"))
                    BackToMenu(true);
            }
        }

        // =================================================================== OYUN DÖNGÜSÜ

        private void AiTick(object sender, EventArgs e)
        {
            if (busy || game == null || mode == Mode.Client || game.Phase == Phase.GameOver) return;
            busy = true;
            try
            {
                bool changed = game.Tick();
                if (game.Current.IsAI)
                {
                    bool waiting = game.Combat?.WaitingHumans == true;
                    Ai.Step(game);
                    changed = true;
                    if (waiting && game.Combat?.WaitingHumans == true && (DateTime.Now - lastBroadcast).TotalSeconds < 3)
                    {
                        RefreshCenter(); // geri sayımı yerelde güncelle, ağa daha seyrek gönder
                        changed = false;
                    }
                }
                if (changed || (mode == Mode.Host && (DateTime.Now - lastBroadcast).TotalSeconds > 10)) AfterChange();
            }
            finally { busy = false; }
        }

        /// <summary>Hamle yap: yerelde/kurucuda hemen uygulanır, katılanda kurucuya gönderilir.</summary>
        private void Act(Intent intent, Player actor = null)
        {
            if (game == null) return;
            actor ??= Viewer;
            if (actor == null) return;
            if (mode == Mode.Client)
            {
                session?.Send(new NetMessage { T = "intent", Intent = intent });
                return;
            }
            var err = IntentExecutor.Execute(game, actor, intent);
            AfterChange();
            if (err != null) Warn(err);
        }

        private void AfterChange()
        {
            BroadcastState();
            RefreshAll();
            CheckGameOver();
        }

        private void AppendLog(string s)
        {
            rtbLog.SelectionStart = rtbLog.TextLength;
            rtbLog.SelectionColor = s.StartsWith("────") ? Theme.LogTurn
                : s.StartsWith("⚔") ? Theme.LogCombat
                : s.StartsWith("★") || s.StartsWith("🏆") ? Theme.LogWin
                : s.StartsWith("☠") || s.StartsWith("✖") || s.StartsWith("Kötü") ? Theme.LogDeath
                : Theme.Ink;
            rtbLog.SelectionFont = s.StartsWith("────") || s.StartsWith("🏆") ? Theme.Body(9f, FontStyle.Bold) : Theme.Body(9f);
            rtbLog.AppendText(s + Environment.NewLine);
            rtbLog.ScrollToCaret();
        }

        private void ShowDice(string name, int roll, int total, bool esc)
        {
            dice.Roll(roll, esc);
            lblDice.Text = $"{name}: {roll} → {total}\n{(esc ? "KAÇTI!" : "YAKALANDI!")}";
        }

        private void Warn(string msg) => DungeonMessage.Show(this, msg, "Zindan Avcıları", MessageKind.Info);

        private void CheckGameOver()
        {
            if (game?.Phase != Phase.GameOver || gameOverShown || game.Winner == null) return;
            gameOverShown = true;
            aiTimer.Stop();
            if (DungeonMessage.Ask(this, $"{game.Winner.Name} {game.WinLevel}. seviyeye ulaştı ve oyunu kazandı!\n\nAna menüye dönüp yeni bir oyun başlatabilirsin.",
                    "Oyun Bitti", MessageKind.Victory, "Ana Menü", "Masada Kal"))
                BeginInvoke(() => BackToMenu(true));
        }

        private void TakeOver()
        {
            if (mode != Mode.Host || game == null) return;
            var p = Dialogs.Pick(this, "Hangi oyuncunun yerine bilgisayar oynasın?", game.Players.Where(x => !x.IsAI && x.ClientId != session.ClientId), x => x.Name);
            if (p == null) return;
            p.IsAI = true;
            game.Log($"{p.Name} bilgisayara devredildi. (Aynı adla tekrar katılırsa koltuğunu geri alır.)");
            AfterChange();
        }

        // =================================================================== KULLANICI HAMLELERİ

        private Player PlayerAt(int i) => game != null && i >= 0 && i < game.Players.Count ? game.Players[i] : null;
        private Player Viewer => mode == Mode.Local ? PlayerAt(viewerIndex) : PlayerAt(myIndex);
        private Player Front => PlayerAt(frontIndex) ?? Viewer ?? game?.Current;
        private bool ViewerIsCurrent => Viewer != null && Viewer == game.Current;

        private List<Card> SelectedHand() => Viewer == null ? new() : Viewer.Hand.Where(selected.Contains).ToList();
        private List<Card> SelectedAll() => Viewer == null ? new() : Viewer.Hand.Concat(Viewer.Carried).Where(selected.Contains).ToList();

        private void LookForTrouble()
        {
            var v = Viewer;
            var sel = SelectedHand().Where(c => c.Kind == CardKind.Monster).ToList();
            Card m = sel.Count == 1 ? sel[0]
                : Dialogs.Pick(this, "Hangi canavarla savaşacaksın?", v.Hand.Where(c => c.Kind == CardKind.Monster), c => $"{c.Name} (seviye {c.Level})");
            if (m == null) return;
            selected.Clear();
            Act(new Intent { A = "trouble", Card = m.Id });
        }

        private void PlaySelected()
        {
            var sel = SelectedHand();
            if (sel.Count != 1) { Warn("Oynamak için elinden tek bir kart seç."); return; }
            PlayCard(sel[0]);
        }

        private void PlayCard(Card c)
        {
            var v = Viewer;
            if (game == null || v == null) return;
            var intent = new Intent { A = "play", Card = c.Id };
            switch (c.Kind)
            {
                case CardKind.Curse:
                {
                    var t = Dialogs.Pick(this, $"'{c.Name}' lanetini kime oynuyorsun?", game.Players.Where(p => !p.Dead), p => $"{p.Name} (seviye {p.Level})");
                    if (t == null) return;
                    intent.Target = game.Players.IndexOf(t);
                    break;
                }
                case CardKind.LevelUp:
                {
                    var t = Dialogs.Pick(this, "Kim seviye atlasın?", game.Players.Where(p => !p.Dead), p => $"{p.Name} (seviye {p.Level})");
                    if (t == null) return;
                    intent.Target = game.Players.IndexOf(t);
                    break;
                }
                case CardKind.WanderingMonster:
                {
                    if (game.Phase != Phase.Combat) { Warn("Bu kart sadece bir savaş sırasında oynanır."); return; }
                    var extra = Dialogs.Pick(this, "Savaşa hangi canavarı ekliyorsun?", v.Hand.Where(x => x.Kind == CardKind.Monster), x => $"{x.Name} (seviye {x.Level})");
                    if (extra == null) { Warn("Elinde eklenecek canavar yok."); return; }
                    intent.Extra = extra.Id;
                    break;
                }
                case CardKind.Enhancer:
                    if (game.Combat != null && game.Combat.Monsters.Count > 1)
                    {
                        var monsters = game.Combat.Monsters;
                        var mon = targetMonsterIndex >= 0 && targetMonsterIndex < monsters.Count ? monsters[targetMonsterIndex]
                            : Dialogs.Pick(this, "Hangi canavara?", monsters, m => $"{m.Card.Name} (güç {game.MonsterPower(m)})");
                        if (mon == null) return;
                        intent.Monster = monsters.IndexOf(mon);
                    }
                    break;
            }
            selected.Remove(c);
            Act(intent);
        }

        private void SellSelected()
        {
            var sel = SelectedAll();
            if (sel.Count == 0) { Warn("Satmak için elinden veya önünden eşya seç (birden fazla seçebilirsin)."); return; }
            int total = sel.Sum(c => c.Gold);
            var seller = Viewer;
            int gain = seller?.Race == RaceType.Goblin ? total * 3 / 2 : total;
            int purse = (seller?.Gold ?? 0) + gain;
            if (!DungeonMessage.Ask(this, $"{sel.Count} kart, toplam {gain} altın.\nKesendeki altınla birlikte {purse} altın olacak (her 1000 altın = 1 seviye).\n\nSatılsın mı?", "Eşya Sat",
                    MessageKind.Question, "Sat", "Vazgeç")) return;
            selected.Clear();
            Act(new Intent { A = "sell", Cards = sel.Select(c => c.Id).ToList() });
        }

        private void DiscardSelected()
        {
            var sel = SelectedAll();
            if (sel.Count == 0) { Warn("Atmak için elinden veya önünden kart seç (birden fazla seçebilirsin)."); return; }
            string names = string.Join(", ", sel.Take(5).Select(c => c.Name)) + (sel.Count > 5 ? $" ve {sel.Count - 5} kart daha" : "");
            if (!DungeonMessage.Ask(this, $"{sel.Count} kart atılacak:\n{names}\n\nAtılan kartlar ıskartaya gider, geri alınamaz. Emin misin?",
                    "Kartları At", MessageKind.Warning, "At", "Vazgeç")) return;
            selected.Clear();
            Act(new Intent { A = "discard", Cards = sel.Select(c => c.Id).ToList() });
        }

        // =================================================================== SEÇİLİ KART RENGİ

        private ToolStripMenuItem BuildSelectionColorMenu()
        {
            var root = new ToolStripMenuItem("Seçili kart rengi");
            foreach (var (name, color) in Theme.SelectionPresets)
            {
                var c = color;
                root.DropDownItems.Add(new ToolStripMenuItem(name, Swatch(c), (s, e) => SetSelectionColor(c)) { Tag = c });
            }
            root.DropDownItems.Add(new ToolStripSeparator());
            root.DropDownItems.Add("Özel renk seç...", null, (s, e) =>
            {
                using var dlg = new ColorDialog { Color = Theme.Selection, FullOpen = true };
                if (dlg.ShowDialog(this) == DialogResult.OK) SetSelectionColor(dlg.Color);
            });
            // Menü açılınca o anki rengin yanına tik koy
            root.DropDownOpening += (s, e) =>
            {
                foreach (var item in root.DropDownItems.OfType<ToolStripMenuItem>())
                    item.Checked = item.Tag is Color tc && tc.ToArgb() == Theme.Selection.ToArgb();
            };
            return root;
        }

        private static Bitmap Swatch(Color c)
        {
            var bmp = new Bitmap(16, 16);
            using var g = Graphics.FromImage(bmp);
            using (var b = new SolidBrush(c)) g.FillRectangle(b, 1, 1, 14, 14);
            using (var p = new Pen(Theme.GoldDark)) g.DrawRectangle(p, 1, 1, 13, 13);
            return bmp;
        }

        private void SetSelectionColor(Color c)
        {
            Theme.Selection = Color.FromArgb(255, c);
            Prefs.Save();
            foreach (var panel in new Control[] { flowHand, flowFront, flowMonsters })
                foreach (Control card in panel.Controls) card.Invalidate();
        }

        private void DonateSelected()
        {
            var sel = SelectedHand();
            if (sel.Count == 0) { Warn("Bağışlamak için elinden kart seç."); return; }
            selected.Clear();
            Act(new Intent { A = "donate", Cards = sel.Select(c => c.Id).ToList() });
        }

        private void UseAbility()
        {
            var sel = SelectedAll();
            if (sel.Count != 1) { Warn("Yetenek için atılacak tek bir kart seç."); return; }
            selected.Clear();
            Act(new Intent { A = "ability", Card = sel[0].Id });
        }

        private void AskHelp()
        {
            var r = Dialogs.AskHelp(this, game);
            if (r == null) return;
            Act(new Intent { A = "help", Target = game.Players.IndexOf(r.Value.helper), Share = r.Value.share });
        }

        private void ResolveCombat()
        {
            var c = game.Combat;
            if (c == null) return;
            if (c.Fighter == Viewer && !game.PlayerWinning() && (c.InterferenceDone || mode == Mode.Client) &&
                !DungeonMessage.Ask(this, $"Şu an kaybediyorsun ({game.PlayerPower()} - {game.MonstersPower()}).\nKaçmak için zar atılacak (5+ gerekli). Devam edilsin mi?",
                    "Kaç!", MessageKind.Warning, "Zar At", "Vazgeç"))
                return;
            targetMonsterIndex = -1;
            Act(new Intent { A = "resolve" });
        }

        /// <summary>Bana gelen yardım isteği varsa sor.</summary>
        private void CheckHelpRequest()
        {
            var h = game.PendingHelp;
            if (h == null) { answeredHelpKey = null; return; }
            if (helpDialogOpen || h.Helper == null || h.Fighter == null) return;
            int helperIdx = game.Players.IndexOf(h.Helper);
            bool mine = mode == Mode.Local ? !h.Helper.IsAI : helperIdx == myIndex;
            string key = $"{game.Players.IndexOf(h.Fighter)}-{helperIdx}-{h.Share}";
            if (!mine || key == answeredHelpKey) return;
            answeredHelpKey = key;
            helpDialogOpen = true;
            BeginInvoke(() =>
            {
                var yes = DungeonMessage.Ask(this, $"{h.Helper.Name}!\n\n{h.Fighter.Name} savaşta senden yardım istiyor.\nKarşılığında {h.Share} hazine kartı verecek.\n\nYardım ediyor musun?",
                    "Yardım İsteği", MessageKind.Question, "Yardım Et", "Reddet");
                helpDialogOpen = false;
                Act(new Intent { A = "helpReply", Yes = yes }, PlayerAt(helperIdx));
            });
        }

        // =================================================================== EKRANI GÜNCELLE

        private void RefreshAll()
        {
            if (game == null || game.Players.Count == 0) return;
            var cur = game.Current;
            if (game.CurrentIndex != lastCurrentIndex)
            {
                lastCurrentIndex = game.CurrentIndex;
                if (mode == Mode.Local && !cur.IsAI) { viewerIndex = game.CurrentIndex; frontIndex = viewerIndex; }
                else if (mode != Mode.Local) frontIndex = myIndex;
                selected.Clear();
            }
            if (mode == Mode.Local && viewerIndex < 0) viewerIndex = game.Players.FindIndex(p => !p.IsAI);
            var v = Viewer;
            if (v != null) selected.RemoveWhere(c => !v.Hand.Contains(c) && !v.Carried.Contains(c));

            if (mode == Mode.Local)
            {
                lblHandTitle.Text = "🂠 Kartları gösterilen oyuncu:";
                syncingCombo = true;
                cmbViewer.SelectedItem = cmbViewer.Items.Cast<Player>().FirstOrDefault(p => p == v);
                syncingCombo = false;
            }
            else
            {
                lblHandTitle.Text = v != null ? $"🂠 Elindeki kartlar — {v.Name}" + (v.IsAI ? " (şu an bilgisayar oynuyor)" : "") : "🂠 İzleyici";
            }

            RefreshPlayers();
            RefreshCenter();
            RefreshHand();
            RefreshFront();
            RefreshButtons();
            CheckHelpRequest();
        }

        private void RefreshPlayers()
        {
            var boxes = flowPlayers.Controls.OfType<PlayerBox>().ToList();
            for (int i = 0; i < boxes.Count && i < game.Players.Count; i++)
            {
                var b = boxes[i];
                b.Player = game.Players[i];
                b.IsCurrent = i == game.CurrentIndex;
                b.IsViewed = b.Player == Front;
                b.Power = b.Player.BaseStrength;
                b.Invalidate();
            }
        }

        private int WaitSecondsLeft()
        {
            var c = game.Combat;
            if (c == null || !c.WaitingHumans) return 0;
            if (mode == Mode.Client) return game.MirrorWaitSeconds;
            return game.HumanWaitSeconds <= 0 ? 0 : Math.Max(0, game.HumanWaitSeconds - (int)(DateTime.Now - c.WaitingSince).TotalSeconds);
        }

        private void RefreshCenter()
        {
            var cur = game.Current;
            lblDeck.Text = $"Kapı destesi: {game.DoorCount}\nHazine destesi: {game.TreasureCount}";

            flowMonsters.SuspendLayout();
            foreach (Control ctl in flowMonsters.Controls.Cast<Control>().ToList()) ctl.Dispose();
            flowMonsters.Controls.Clear();

            var c = game.Combat;
            if (c != null)
            {
                int pp = game.PlayerPower(), mp = game.MonstersPower();
                bool win = game.PlayerWinning();
                int wait = WaitSecondsLeft();
                lblInfo.Text = $"⚔ SAVAŞ: {c.Fighter?.Name}" + (c.Helper != null ? $" + {c.Helper.Name} (yardımcı, {c.HelperShare} hazine)" : "")
                               + (game.PendingHelp != null ? $"   — {game.PendingHelp.Helper?.Name} cevabı bekleniyor" : "")
                               + (c.WaitingHumans ? (wait > 0 ? $"   — müdahale için {wait} sn" : "   — müdahale bekleniyor") : "");
                lblPower.Text = $"Oyuncu Gücü: {pp}    vs    Canavar Gücü: {mp}    →  {(win ? "KAZANIYOR" : "KAYBEDİYOR")}"
                                + (c.AutoEscape ? "  (otomatik kaçış)" : "");
                lblPower.ForeColor = win ? Theme.Win : Theme.Lose;
                for (int i = 0; i < c.Monsters.Count; i++)
                {
                    var m = c.Monsters[i];
                    var cc = new CardControl(m.Card, 1.1f) { Selected = i == targetMonsterIndex };
                    int mi = i;
                    cc.Click += (s, e) => { targetMonsterIndex = mi; RefreshCenter(); };
                    flowMonsters.Controls.Add(cc);
                    foreach (var en in m.Enhancers) flowMonsters.Controls.Add(new CardControl(en, 0.8f));
                    flowMonsters.Controls.Add(new Label
                    {
                        Text = $"= {game.MonsterPower(m)}\nhazine {m.TreasureCount}", AutoSize = true, ForeColor = Theme.GoldBright, BackColor = Color.Transparent,
                        Font = Theme.Serif(12.5f), Margin = new Padding(4, 70, 18, 0)
                    });
                }
                foreach (var u in c.UsedCards) flowMonsters.Controls.Add(new CardControl(u, 0.8f));
            }
            else
            {
                lblPower.Text = "";
                bool mine = Viewer != null && Viewer == cur;
                lblInfo.Text = game.Phase switch
                {
                    Phase.TurnStart => mine ? "Senin sıran! Kapıyı tekmeleyerek başla." : $"{cur.Name} sırası: kapıyı tekmeleyecek.",
                    Phase.AfterDoor => mine ? "Canavar çıkmadı. 'Bela Ara' (elinden canavar) ya da 'Odayı Yağmala'." : $"{cur.Name} bela arayacak ya da odayı yağmalayacak.",
                    Phase.TurnEnd => mine ? $"Elinde en fazla {cur.HandLimit} kart kalınca turu bitir." : $"{cur.Name} turunu bitiriyor.",
                    Phase.GameOver => game.Winner != null ? $"🏆 Kazanan: {game.Winner.Name}" : "Oyun sona erdi.",
                    _ => ""
                };
                if (game.LastDrawn != null)
                {
                    flowMonsters.Controls.Add(new Label { Text = "Son açılan kart:", AutoSize = true, ForeColor = Theme.TextDim, BackColor = Color.Transparent, Font = Theme.Serif(10f, FontStyle.Italic), Margin = new Padding(6, 8, 6, 0) });
                    flowMonsters.Controls.Add(new CardControl(game.LastDrawn, 1.1f));
                }
            }
            flowMonsters.ResumeLayout();
        }

        private CardControl MakeSelectable(Card card, bool interactive)
        {
            var cc = new CardControl(card, 0.93f) { Selected = selected.Contains(card) };
            if (!interactive) return cc;
            cc.Click += (s, e) =>
            {
                if (!selected.Remove(card)) selected.Add(card);
                cc.Selected = selected.Contains(card);
                RefreshButtons();
            };
            return cc;
        }

        private void RefreshHand()
        {
            flowHand.SuspendLayout();
            foreach (Control ctl in flowHand.Controls.Cast<Control>().ToList()) ctl.Dispose();
            flowHand.Controls.Clear();
            var v = Viewer;
            if (v == null)
            {
                flowHand.Controls.Add(new Label { Text = "Bu oyunda insan oyuncu yok — bilgisayarları izliyorsun.", AutoSize = true, ForeColor = Theme.Text, BackColor = Color.Transparent, Margin = new Padding(8) });
            }
            else
            {
                foreach (var card in v.Hand)
                {
                    var cc = MakeSelectable(card, true);
                    cc.DoubleClick += (s, e) => PlayCard(card);
                    flowHand.Controls.Add(cc);
                }
                if (v.Hand.Count == 0)
                    flowHand.Controls.Add(new Label { Text = "Elinde kart yok.", AutoSize = true, ForeColor = Theme.TextDim, BackColor = Color.Transparent, Margin = new Padding(8) });
            }
            flowHand.ResumeLayout();
        }

        private void RefreshFront()
        {
            var p = Front;
            flowFront.SuspendLayout();
            foreach (Control ctl in flowFront.Controls.Cast<Control>().ToList()) ctl.Dispose();
            flowFront.Controls.Clear();
            if (p == null) { flowFront.ResumeLayout(); return; }
            bool mine = p == Viewer;
            lblFront.Text = $"🛡 {p.Name} — önündeki kartlar" + (mine ? "  (çift tık: kuşan/çıkar)" : "  (sadece görüntüleme)");
            lblStats.Text = $"Seviye {p.Level}/{game.WinLevel} · 💰 Kese {p.Gold} altın · Güç {p.BaseStrength} (eşya +{p.GearBonus}) · Kaçma +{p.FleeBonusTotal} · Büyük eşya {p.BigCount}/{(p.MaxBig > 9 ? "∞" : p.MaxBig.ToString())}"
                            + (p.NextCombatPenalty > 0 ? $" · Lanet -{p.NextCombatPenalty}" : "");
            if (p.RaceCard != null) flowFront.Controls.Add(new CardControl(p.RaceCard, 0.85f));
            if (p.ClassCard != null) flowFront.Controls.Add(new CardControl(p.ClassCard, 0.85f));
            foreach (var item in p.Carried)
            {
                var cc = MakeSelectable(item, mine);
                cc.Dimmed = !p.Equipped.Contains(item);
                if (mine)
                {
                    int id = item.Id;
                    cc.DoubleClick += (s, e) => Act(new Intent { A = "equip", Card = id });
                }
                flowFront.Controls.Add(cc);
            }
            if (flowFront.Controls.Count == 0)
                flowFront.Controls.Add(new Label { Text = "Önünde kart yok (İnsan, sınıfsız, eşyasız).", AutoSize = true, ForeColor = Theme.TextDim, BackColor = Color.Transparent, Margin = new Padding(8) });
            flowFront.ResumeLayout();
        }

        private void RefreshButtons()
        {
            var v = Viewer;
            bool over = game.Phase == Phase.GameOver;
            bool canAct = !over && v != null && !v.IsAI;
            bool humanTurn = canAct && ViewerIsCurrent;
            var c = game.Combat;
            int selHand = SelectedHand().Count, selAll = SelectedAll().Count;

            btnKick.Enabled = humanTurn && game.Phase == Phase.TurnStart;
            btnTrouble.Enabled = humanTurn && game.Phase == Phase.AfterDoor && v.Hand.Any(x => x.Kind == CardKind.Monster);
            btnLoot.Enabled = humanTurn && game.Phase == Phase.AfterDoor;
            btnEnd.Enabled = humanTurn && game.Phase == Phase.TurnEnd;
            btnPlay.Enabled = canAct && selHand == 1;
            btnSell.Enabled = humanTurn && c == null && selAll > 0;
            btnDonate.Enabled = humanTurn && c == null && selHand > 0;
            btnDiscard.Enabled = canAct && selAll > 0 && !v.Dead && (c == null || !c.Fighters.Contains(v));
            btnAbility.Enabled = canAct && c != null && c.Fighters.Contains(v)
                                 && (v.Class == ClassType.Barbar || v.Class == ClassType.Sihirbaz) && selAll == 1;
            btnHelp.Enabled = canAct && c != null && c.Fighter == v && c.Helper == null && game.PendingHelp == null;
            btnResolve.Enabled = canAct && c != null && game.PendingHelp == null &&
                                 ((!c.Fighter.IsAI && c.Fighter == v) || (c.Fighter.IsAI && c.WaitingHumans));
            btnHelp.Visible = btnResolve.Visible = c != null;
            btnEnd.Accent = btnEnd.Enabled && game.Current.Hand.Count > game.Current.HandLimit ? Theme.Blood : Theme.AccentTurn;
        }
    }
}
