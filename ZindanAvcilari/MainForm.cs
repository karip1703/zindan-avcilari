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
        private readonly List<string> logLines = new();   // dil değişince günlüğü yeniden yazmak için (iki dilli ham satırlar)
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
            Text = L.T("Zindan Avcıları — Kart Oyunu", "Dungeon Hunters — Card Game");
            Size = new Size(1460, 940);
            MinimumSize = new Size(1200, 800);
            StartPosition = FormStartPosition.CenterScreen;
            Font = Theme.Body(9f);
            DoubleBuffered = true;
            BuildUi();
            L.Changed += OnLanguageChanged;
            FormClosed += (s, e) => L.Changed -= OnLanguageChanged;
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
            var mGame = new ToolStripMenuItem(L.T("Oyun", "Game"));
            mGame.DropDownItems.Add(L.T("Ana Menüye Dön", "Back to Main Menu"), null, (s, e) => BackToMenu(false));
            miCode = new ToolStripMenuItem(L.T("Oda kodunu kopyala", "Copy room code"), null, (s, e) => { if (session != null) { Clipboard.SetText(session.Code); Warn(L.T($"Oda kodu kopyalandı: {session.Code}", $"Room code copied: {session.Code}")); } });
            mGame.DropDownItems.Add(miCode);
            mGame.DropDownItems.Add(L.T("Nasıl Oynanır?", "How to Play"), null, (s, e) => Dialogs.ShowRules(this));
            mGame.DropDownItems.Add(new ToolStripSeparator());
            mGame.DropDownItems.Add(L.T("Çıkış", "Exit"), null, (s, e) => Close());
            var mSet = new ToolStripMenuItem(L.T("Ayarlar", "Settings"));
            miPause = new ToolStripMenuItem(L.T("Bilgisayar savaşlarında müdahale için bekle", "Wait for interference in computer fights")) { CheckOnClick = true, Checked = true };
            miPause.CheckedChanged += (s, e) => { if (game != null && mode != Mode.Client) game.PauseForHumans = miPause.Checked; };
            mSet.DropDownItems.Add(miPause);
            var mSpeed = new ToolStripMenuItem(L.T("Bilgisayar hızı", "Computer speed"));
            foreach (var (name, ms) in new[] { (L.T("Yavaş", "Slow"), 1600), ("Normal", 900), (L.T("Hızlı", "Fast"), 350) })
                mSpeed.DropDownItems.Add(name, null, (s, e) => aiTimer.Interval = ms);
            mSet.DropDownItems.Add(mSpeed);
            miTakeover = new ToolStripMenuItem(L.T("Bir oyuncuyu bilgisayara devret...", "Hand a player over to the computer..."), null, (s, e) => TakeOver());
            mSet.DropDownItems.Add(miTakeover);
            mSet.DropDownItems.Add(new ToolStripSeparator());
            mSet.DropDownItems.Add(BuildSelectionColorMenu());
            mSet.DropDownItems.Add(BuildLanguageMenu());
            mSet.DropDownItems.Add(L.T("Kart resimleri klasörünü aç...", "Open card images folder..."), null, (s, e) =>
            {
                try
                {
                    Directory.CreateDirectory(CardArt.LooseFolder);
                    System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(CardArt.LooseFolder) { UseShellExecute = true });
                    Warn(L.T("Bu klasöre kart adıyla adlandırılmış .png/.jpg resimler koyup oyunu yeniden açarsan kartlarda görünür.\n(Örnek: dev-orumcek.png)", "Put .png/.jpg images named after the cards (Turkish names) in this folder and restart the game to see them on the cards.\n(Example: dev-orumcek.png)"));
                }
                catch (Exception ex) { Warn(L.T("Klasör açılamadı: ", "Couldn't open the folder: ") + ex.Message); }
            });
            menu.Items.Add(mGame);
            menu.Items.Add(mSet);
            menu.Items.Add(new ToolStripMenuItem(L.T("Kurallar", "Rules"), null, (s, e) => Dialogs.ShowRules(this)));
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
            btnKick = MakeButton(L.T("🚪 Kapıyı Tekmele", "🚪 Kick Open Door"), Theme.AccentDoor, (s, e) => Act(new Intent { A = "kick" }));
            btnTrouble = MakeButton(L.T("👹 Bela Ara", "👹 Look for Trouble"), Theme.AccentDanger, (s, e) => LookForTrouble());
            btnLoot = MakeButton(L.T("💰 Odayı Yağmala", "💰 Loot the Room"), Theme.AccentGold, (s, e) => Act(new Intent { A = "loot" }));
            btnEnd = MakeButton(L.T("⏭ Turu Bitir", "⏭ End Turn"), Theme.AccentTurn, (s, e) => Act(new Intent { A = "end" }));
            btnPlay = MakeButton(L.T("▶ Seçili Kartı Oyna", "▶ Play Selected Card"), Theme.AccentPlay, (s, e) => PlaySelected());
            btnSell = MakeButton(L.T("🪙 Seçilenleri Sat", "🪙 Sell Selected"), Theme.AccentGold, (s, e) => SellSelected());
            btnDonate = MakeButton(L.T("🎁 Seçilenleri Bağışla", "🎁 Donate Selected"), Theme.AccentDonate, (s, e) => DonateSelected());
            btnDiscard = MakeButton(L.T("🗑 Seçilenleri At", "🗑 Discard Selected"), Theme.AccentDiscard, (s, e) => DiscardSelected());
            btnAbility = MakeButton(L.T("✨ Yetenek Kullan", "✨ Use Ability"), Theme.AccentMagic, (s, e) => UseAbility());
            dice = new DiceControl { Margin = new Padding(20, 0, 3, 0) };
            lblDice = new Label { AutoSize = false, Width = 150, Height = 60, ForeColor = Theme.Text, BackColor = Color.Transparent, TextAlign = ContentAlignment.MiddleLeft, Font = Theme.Serif(9.5f) };
            lblDeck = new Label { AutoSize = false, Width = 140, Height = 60, ForeColor = Theme.TextDim, BackColor = Color.Transparent, TextAlign = ContentAlignment.MiddleLeft, Font = Theme.Body(9f) };
            left.Controls.AddRange(new Control[]
            {
                Header(L.T("SIRA HAMLELERİ", "TURN ACTIONS")), btnKick, btnTrouble, btnLoot, btnEnd,
                Header(L.T("KART HAMLELERİ", "CARD ACTIONS")), btnPlay, btnSell, btnDonate, btnDiscard, btnAbility
            });
            mid.Controls.Add(left, 0, 0);

            var center = new Panel { Dock = DockStyle.Fill, Padding = new Padding(6), BackColor = Color.Transparent };
            lblInfo = new Label { Dock = DockStyle.Top, Height = 44, ForeColor = Theme.Text, BackColor = Color.Transparent, Font = Theme.Serif(13f), TextAlign = ContentAlignment.MiddleLeft };
            lblPower = new Label { Dock = DockStyle.Top, Height = 34, ForeColor = Theme.Gold, BackColor = Color.Transparent, Font = Theme.Serif(13.5f), TextAlign = ContentAlignment.MiddleLeft };
            flowMonsters = new StoneFlowPanel(Surface.Floor) { Dock = DockStyle.Fill, AutoScroll = true };
            var combatButtons = new FlowLayoutPanel { Dock = DockStyle.Bottom, Height = 68, Padding = new Padding(0, 2, 0, 0), WrapContents = false, BackColor = Color.Transparent };
            btnHelp = MakeButton(L.T("🤝 Yardım İste", "🤝 Ask for Help"), Theme.AccentTurn, (s, e) => AskHelp());
            btnResolve = MakeButton(L.T("⚔ Savaşı Bitir", "⚔ Resolve Combat"), Theme.AccentDanger, (s, e) => ResolveCombat());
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
            right.Controls.Add(new OrnateHeader { Text = L.T("📜 Oyun Günlüğü", "📜 Game Log"), Dock = DockStyle.Top, Height = 28 });
            mid.Controls.Add(right, 2, 0);
            root.Controls.Add(mid, 0, 1);

            // --- Alt bölüm: el | önündeki kartlar
            var bottom = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 2, RowCount = 1, BackColor = Color.Transparent, Margin = new Padding(0) };
            bottom.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 57));
            bottom.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 43));

            var handPanel = new Panel { Dock = DockStyle.Fill, BackColor = Color.Transparent, Margin = new Padding(4, 0, 2, 4) };
            var handTop = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 34, Padding = new Padding(4, 2, 0, 0), BackColor = Color.Transparent, WrapContents = false };
            lblHandTitle = new OrnateHeader { Text = L.T("🂠 Kartları gösterilen oyuncu:", "🂠 Showing cards of:"), AutoSize = true, MinimumSize = new Size(10, 28), Padding = new Padding(0, 0, 8, 0), Margin = new Padding(0, 0, 4, 0) };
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
            handTop.Controls.Add(new Label { Text = L.T("(tek tık: seç · çift tık: oyna)", "(click: select · double-click: play)"), AutoSize = true, ForeColor = Theme.TextDim, BackColor = Color.Transparent, Margin = new Padding(8, 7, 0, 0) });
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
            logLines.Clear();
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
            Text = L.T("Zindan Avcıları — ", "Dungeon Hunters — ") + (mode == Mode.Local ? L.T("Tek Bilgisayar", "Single Computer")
                : L.T($"Online Oda {session.Code}", $"Online Room {session.Code}") + (mode == Mode.Host ? L.T(" (kurucu)", " (host)") : ""));
            lblNet.Text = NetLabel();
        }

        /// <summary>Menü çubuğunun sağındaki yazı: zindan, hedef seviye ve oda kodu.</summary>
        private string NetLabel() =>
            $"{GameSettings.Icon(game.Settings.Difficulty)} {game.Settings.Name()} · {L.T($"Hedef {game.WinLevel}. seviye", $"Goal: level {game.WinLevel}")}   " +
            (mode == Mode.Local ? "" : $"🌐 {L.T("Oda", "Room")}: {session.Code}   ");

        private bool ConfirmLeave() =>
            game == null || game.Phase == Phase.GameOver || mode == Mode.Local ||
            DungeonMessage.Ask(this, mode == Mode.Host ? L.T("Odayı kapatırsan oyun herkes için biter. Emin misin?", "If you close the room, the game ends for everyone. Are you sure?") : L.T("Oyundan ayrılırsan yerine bilgisayar oynar. Emin misin?", "If you leave, the computer takes your seat. Are you sure?"),
                L.T("Oyundan Çık", "Leave Game"), MessageKind.Warning, L.T("Ayrıl", "Leave"), L.T("Kal", "Stay"));

        private void LeaveSession()
        {
            aiTimer.Stop();
            if (session == null) return;
            try
            {
                session.Received -= OnNetMessage;
                session.Lost -= OnNetLost;
                if (game?.Phase != Phase.GameOver)
                    session.Send(new NetMessage { T = "bye", Text = mode == Mode.Host ? L.B("Odayı kuran oyuncu oyunu kapattı.", "The host closed the game.") : null });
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
                            session.Send(new NetMessage { T = "notice", To = m.From, Text = L.B("Oyun başladı; bu odada senin için koltuk yok.", "The game has started; there is no seat for you in this room.") });
                            return;
                        }
                        seat.ClientId = m.From;
                        if (seat.IsAI) { seat.IsAI = false; game.Log(L.B($"{seat.Name} geri döndü ve koltuğunu aldı.", $"{seat.Name} is back and takes their seat.")); }
                        else game.Log(L.B($"{seat.Name} bağlandı.", $"{seat.Name} connected."));
                        AfterChange();
                        break;
                    case "bye":
                        if (seat == null || seat.IsAI) return;
                        seat.IsAI = true;
                        game.Log(L.B($"{seat.Name} oyundan ayrıldı; yerine bilgisayar oynayacak. (Aynı adla tekrar katılırsa koltuğunu geri alır.)", $"{seat.Name} left the game; the computer will play for them. (Rejoining with the same name takes the seat back.)"));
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
            lblNet.Text = L.T("⚠ Bağlantı koptu, yeniden bağlanılıyor...", "⚠ Connection lost, reconnecting...");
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
                lblNet.Text = L.T("⚠ Bağlantı yok", "⚠ No connection");
                if (DungeonMessage.Ask(this, L.T("Sunucu bağlantısı koptu ve yeniden kurulamadı.\n", "The server connection was lost and couldn't be restored.\n") + L.Pick(reason) + L.T("\n\nAna menüye dönülsün mü?", "\n\nReturn to the main menu?"),
                        L.T("Bağlantı Koptu", "Connection Lost"), MessageKind.Error, L.T("Ana Menü", "Main Menu"), L.T("Burada Kal", "Stay Here")))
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

        private void AppendLog(string raw)
        {
            logLines.Add(raw);
            WriteLog(raw);
        }

        /// <summary>Günlüğe bir satır yazar (iki dilli satırın o anki dildeki hali).</summary>
        private void WriteLog(string raw)
        {
            string s = L.Pick(raw) ?? "";
            rtbLog.SelectionStart = rtbLog.TextLength;
            rtbLog.SelectionColor = s.StartsWith("────") ? Theme.LogTurn
                : s.StartsWith("⚔") ? Theme.LogCombat
                : s.StartsWith("★") || s.StartsWith("🏆") ? Theme.LogWin
                : s.StartsWith("☠") || s.StartsWith("✖") || s.StartsWith("Kötü") || s.StartsWith("Bad Stuff") ? Theme.LogDeath
                : Theme.Ink;
            rtbLog.SelectionFont = s.StartsWith("────") || s.StartsWith("🏆") ? Theme.Body(9f, FontStyle.Bold) : Theme.Body(9f);
            rtbLog.AppendText(s + Environment.NewLine);
            rtbLog.ScrollToCaret();
        }

        private void ShowDice(string name, int roll, int total, bool esc)
        {
            dice.Roll(roll, esc);
            lblDice.Text = $"{name}: {roll} → {total}\n{(esc ? L.T("KAÇTI!", "ESCAPED!") : L.T("YAKALANDI!", "CAUGHT!"))}";
        }

        private void Warn(string msg) => DungeonMessage.Show(this, L.Pick(msg), L.T("Zindan Avcıları", "Dungeon Hunters"), MessageKind.Info);

        private void CheckGameOver()
        {
            if (game?.Phase != Phase.GameOver || gameOverShown || game.Winner == null) return;
            gameOverShown = true;
            aiTimer.Stop();
            if (DungeonMessage.Ask(this, L.T($"{game.Winner.Name} {game.WinLevel}. seviyeye ulaştı ve oyunu kazandı!\n\nAna menüye dönüp yeni bir oyun başlatabilirsin.", $"{game.Winner.Name} reached level {game.WinLevel} and won the game!\n\nGo back to the main menu to start a new game."),
                    L.T("Oyun Bitti", "Game Over"), MessageKind.Victory, L.T("Ana Menü", "Main Menu"), L.T("Masada Kal", "Stay at the Table")))
                BeginInvoke(() => BackToMenu(true));
        }

        private void TakeOver()
        {
            if (mode != Mode.Host || game == null) return;
            var p = Dialogs.Pick(this, L.T("Hangi oyuncunun yerine bilgisayar oynasın?", "Which player should the computer take over?"), game.Players.Where(x => !x.IsAI && x.ClientId != session.ClientId), x => x.Name);
            if (p == null) return;
            p.IsAI = true;
            game.Log(L.B($"{p.Name} bilgisayara devredildi. (Aynı adla tekrar katılırsa koltuğunu geri alır.)", $"{p.Name} was handed over to the computer. (Rejoining with the same name takes the seat back.)"));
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
                : Dialogs.Pick(this, L.T("Hangi canavarla savaşacaksın?", "Which monster will you fight?"), v.Hand.Where(c => c.Kind == CardKind.Monster), c => L.T($"{c.Name} (seviye {c.Level})", $"{c.NameEn} (level {c.Level})"));
            if (m == null) return;
            selected.Clear();
            Act(new Intent { A = "trouble", Card = m.Id });
        }

        private void PlaySelected()
        {
            var sel = SelectedHand();
            if (sel.Count != 1) { Warn(L.T("Oynamak için elinden tek bir kart seç.", "Select a single card from your hand to play.")); return; }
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
                    var t = Dialogs.Pick(this, L.T($"'{c.Name}' lanetini kime oynuyorsun?", $"Who do you curse with '{c.NameEn}'?"), game.Players.Where(p => !p.Dead), p => L.T($"{p.Name} (seviye {p.Level})", $"{p.Name} (level {p.Level})"));
                    if (t == null) return;
                    intent.Target = game.Players.IndexOf(t);
                    break;
                }
                case CardKind.LevelUp:
                {
                    var t = Dialogs.Pick(this, L.T("Kim seviye atlasın?", "Who goes up a level?"), game.Players.Where(p => !p.Dead), p => L.T($"{p.Name} (seviye {p.Level})", $"{p.Name} (level {p.Level})"));
                    if (t == null) return;
                    intent.Target = game.Players.IndexOf(t);
                    break;
                }
                case CardKind.WanderingMonster:
                {
                    if (game.Phase != Phase.Combat) { Warn(L.T("Bu kart sadece bir savaş sırasında oynanır.", "This card can only be played during combat.")); return; }
                    var extra = Dialogs.Pick(this, L.T("Savaşa hangi canavarı ekliyorsun?", "Which monster are you adding to the fight?"), v.Hand.Where(x => x.Kind == CardKind.Monster), x => L.T($"{x.Name} (seviye {x.Level})", $"{x.NameEn} (level {x.Level})"));
                    if (extra == null) { Warn(L.T("Elinde eklenecek canavar yok.", "You have no monster to add.")); return; }
                    intent.Extra = extra.Id;
                    break;
                }
                case CardKind.Enhancer:
                    if (game.Combat != null && game.Combat.Monsters.Count > 1)
                    {
                        var monsters = game.Combat.Monsters;
                        var mon = targetMonsterIndex >= 0 && targetMonsterIndex < monsters.Count ? monsters[targetMonsterIndex]
                            : Dialogs.Pick(this, L.T("Hangi canavara?", "Which monster?"), monsters, m => L.T($"{m.Card.Name} (güç {game.MonsterPower(m)})", $"{m.Card.NameEn} (strength {game.MonsterPower(m)})"));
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
            if (sel.Count == 0) { Warn(L.T("Satmak için elinden veya önünden eşya seç (birden fazla seçebilirsin).", "Select items from your hand or table to sell (you can select several).")); return; }
            int total = sel.Sum(c => c.Gold);
            var seller = Viewer;
            int gain = seller?.Race == RaceType.Goblin ? total * 3 / 2 : total;
            int purse = (seller?.Gold ?? 0) + gain;
            if (!DungeonMessage.Ask(this, L.T($"{sel.Count} kart, toplam {gain} altın.\nKesendeki altınla birlikte {purse} altın olacak (her 1000 altın = 1 seviye).\n\nSatılsın mı?", $"{sel.Count} card(s), {gain} gold in total.\nWith your purse that makes {purse} gold (every 1000 gold = 1 level).\n\nSell them?"), L.T("Eşya Sat", "Sell Items"),
                    MessageKind.Question, L.T("Sat", "Sell"), L.T("Vazgeç", "Cancel"))) return;
            selected.Clear();
            Act(new Intent { A = "sell", Cards = sel.Select(c => c.Id).ToList() });
        }

        private void DiscardSelected()
        {
            var sel = SelectedAll();
            if (sel.Count == 0) { Warn(L.T("Atmak için elinden veya önünden kart seç (birden fazla seçebilirsin).", "Select cards from your hand or table to discard (you can select several).")); return; }
            string names = string.Join(", ", sel.Take(5).Select(c => c.Title)) + (sel.Count > 5 ? L.T($" ve {sel.Count - 5} kart daha", $" and {sel.Count - 5} more") : "");
            if (!DungeonMessage.Ask(this, L.T($"{sel.Count} kart atılacak:\n{names}\n\nAtılan kartlar ıskartaya gider, geri alınamaz. Emin misin?", $"{sel.Count} card(s) will be discarded:\n{names}\n\nDiscarded cards go to the discard pile and can't be taken back. Are you sure?"),
                    L.T("Kartları At", "Discard Cards"), MessageKind.Warning, L.T("At", "Discard"), L.T("Vazgeç", "Cancel"))) return;
            selected.Clear();
            Act(new Intent { A = "discard", Cards = sel.Select(c => c.Id).ToList() });
        }

        // =================================================================== SEÇİLİ KART RENGİ

        private ToolStripMenuItem BuildSelectionColorMenu()
        {
            var root = new ToolStripMenuItem(L.T("Seçili kart rengi", "Selected card color"));
            foreach (var (name, color) in Theme.SelectionPresets)
            {
                var c = color;
                root.DropDownItems.Add(new ToolStripMenuItem(Theme.PresetName(name), Swatch(c), (s, e) => SetSelectionColor(c)) { Tag = c });
            }
            root.DropDownItems.Add(new ToolStripSeparator());
            root.DropDownItems.Add(L.T("Özel renk seç...", "Custom color..."), null, (s, e) =>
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

        // =================================================================== DİL

        private ToolStripMenuItem BuildLanguageMenu()
        {
            var root = new ToolStripMenuItem("🌐 Dil / Language");
            root.DropDownItems.Add(new ToolStripMenuItem("Türkçe", null, (s, e) => L.Set(Language.Turkish)) { Checked = !L.En });
            root.DropDownItems.Add(new ToolStripMenuItem("English", null, (s, e) => L.Set(Language.English)) { Checked = L.En });
            return root;
        }

        /// <summary>Dil değişti: arayüzü yeni dille yeniden kurar, oyun kaldığı yerden sürer.</summary>
        private void OnLanguageChanged()
        {
            if (IsDisposed) return;
            bool pause = miPause.Checked;
            SuspendLayout();
            foreach (Control ctl in Controls.Cast<Control>().ToList()) ctl.Dispose();
            Controls.Clear();
            BuildUi();
            miPause.Checked = pause;
            Text = L.T("Zindan Avcıları — Kart Oyunu", "Dungeon Hunters — Card Game");
            ResumeLayout(true);
            // İçerik, yerleşim bittikten sonra doldurulur (kaydırma ve günlük konumu doğru olsun)
            if (game == null) return;
            BuildPlayerBoxes();
            foreach (var line in logLines) WriteLog(line);
            RefreshAll();
            BeginInvoke(() =>
            {
                if (rtbLog.IsDisposed) return;
                rtbLog.SelectionStart = rtbLog.TextLength;
                rtbLog.ScrollToCaret();
            });
        }

        private void DonateSelected()
        {
            var sel = SelectedHand();
            if (sel.Count == 0) { Warn(L.T("Bağışlamak için elinden kart seç.", "Select cards from your hand to donate.")); return; }
            selected.Clear();
            Act(new Intent { A = "donate", Cards = sel.Select(c => c.Id).ToList() });
        }

        private void UseAbility()
        {
            var sel = SelectedAll();
            if (sel.Count != 1) { Warn(L.T("Yetenek için atılacak tek bir kart seç.", "Select a single card to discard for the ability.")); return; }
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
                !DungeonMessage.Ask(this, L.T($"Şu an kaybediyorsun ({game.PlayerPower()} - {game.MonstersPower()}).\nKaçmak için zar atılacak ({game.Settings.EscapeTarget}+ gerekli). Devam edilsin mi?", $"You're losing right now ({game.PlayerPower()} - {game.MonstersPower()}).\nYou'll roll to escape ({game.Settings.EscapeTarget}+ needed). Continue?"),
                    L.T("Kaç!", "Run!"), MessageKind.Warning, L.T("Zar At", "Roll"), L.T("Vazgeç", "Cancel")))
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
                var yes = DungeonMessage.Ask(this, L.T($"{h.Helper.Name}!\n\n{h.Fighter.Name} savaşta senden yardım istiyor.\nKarşılığında {h.Share} hazine kartı verecek.\n\nYardım ediyor musun?", $"{h.Helper.Name}!\n\n{h.Fighter.Name} asks for your help in a fight.\nYou'll get {h.Share} treasure card(s) in return.\n\nWill you help?"),
                    L.T("Yardım İsteği", "Help Request"), MessageKind.Question, L.T("Yardım Et", "Help"), L.T("Reddet", "Refuse"));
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
                lblHandTitle.Text = L.T("🂠 Kartları gösterilen oyuncu:", "🂠 Showing cards of:");
                syncingCombo = true;
                cmbViewer.SelectedItem = cmbViewer.Items.Cast<Player>().FirstOrDefault(p => p == v);
                syncingCombo = false;
            }
            else
            {
                lblHandTitle.Text = v != null ? L.T($"🂠 Elindeki kartlar — {v.Name}", $"🂠 Your hand — {v.Name}") + (v.IsAI ? L.T(" (şu an bilgisayar oynuyor)", " (the computer is playing for now)") : "") : L.T("🂠 İzleyici", "🂠 Spectator");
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
            lblDeck.Text = L.T($"Kapı destesi: {game.DoorCount}\nHazine destesi: {game.TreasureCount}", $"Door deck: {game.DoorCount}\nTreasure deck: {game.TreasureCount}");

            flowMonsters.SuspendLayout();
            foreach (Control ctl in flowMonsters.Controls.Cast<Control>().ToList()) ctl.Dispose();
            flowMonsters.Controls.Clear();

            var c = game.Combat;
            if (c != null)
            {
                int pp = game.PlayerPower(), mp = game.MonstersPower();
                bool win = game.PlayerWinning();
                int wait = WaitSecondsLeft();
                lblInfo.Text = L.T($"⚔ SAVAŞ: {c.Fighter?.Name}", $"⚔ COMBAT: {c.Fighter?.Name}") + (c.Helper != null ? L.T($" + {c.Helper.Name} (yardımcı, {c.HelperShare} hazine)", $" + {c.Helper.Name} (helper, {c.HelperShare} treasure)") : "")
                               + (game.PendingHelp != null ? L.T($"   — {game.PendingHelp.Helper?.Name} cevabı bekleniyor", $"   — waiting for {game.PendingHelp.Helper?.Name} to answer") : "")
                               + (c.WaitingHumans ? (wait > 0 ? L.T($"   — müdahale için {wait} sn", $"   — {wait} s to interfere") : L.T("   — müdahale bekleniyor", "   — waiting for interference")) : "");
                lblPower.Text = L.T($"Oyuncu Gücü: {pp}    vs    Canavar Gücü: {mp}    →  {(win ? "KAZANIYOR" : "KAYBEDİYOR")}", $"Players: {pp}    vs    Monsters: {mp}    →  {(win ? "WINNING" : "LOSING")}")
                                + (c.AutoEscape ? L.T("  (otomatik kaçış)", "  (automatic escape)") : "");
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
                        Text = L.T($"= {game.MonsterPower(m)}\nhazine {m.TreasureCount}", $"= {game.MonsterPower(m)}\ntreasure {m.TreasureCount}"), AutoSize = true, ForeColor = Theme.GoldBright, BackColor = Color.Transparent,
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
                    Phase.TurnStart => mine ? L.T("Senin sıran! Kapıyı tekmeleyerek başla.", "Your turn! Start by kicking open the door.") : L.T($"{cur.Name} sırası: kapıyı tekmeleyecek.", $"{cur.Name}'s turn: about to kick open the door."),
                    Phase.AfterDoor => mine ? L.T("Canavar çıkmadı. 'Bela Ara' (elinden canavar) ya da 'Odayı Yağmala'.", "No monster. 'Look for Trouble' (a monster from your hand) or 'Loot the Room'.") : L.T($"{cur.Name} bela arayacak ya da odayı yağmalayacak.", $"{cur.Name} will look for trouble or loot the room."),
                    Phase.TurnEnd => mine ? L.T($"Elinde en fazla {cur.HandLimit} kart kalınca turu bitir.", $"End your turn once you hold at most {cur.HandLimit} cards.") : L.T($"{cur.Name} turunu bitiriyor.", $"{cur.Name} is ending their turn."),
                    Phase.GameOver => game.Winner != null ? L.T($"🏆 Kazanan: {game.Winner.Name}", $"🏆 Winner: {game.Winner.Name}") : L.T("Oyun sona erdi.", "The game has ended."),
                    _ => ""
                };
                if (game.LastDrawn != null)
                {
                    flowMonsters.Controls.Add(new Label { Text = L.T("Son açılan kart:", "Last card revealed:"), AutoSize = true, ForeColor = Theme.TextDim, BackColor = Color.Transparent, Font = Theme.Serif(10f, FontStyle.Italic), Margin = new Padding(6, 8, 6, 0) });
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
                flowHand.Controls.Add(new Label { Text = L.T("Bu oyunda insan oyuncu yok — bilgisayarları izliyorsun.", "No human players in this game — you're watching the computers."), AutoSize = true, ForeColor = Theme.Text, BackColor = Color.Transparent, Margin = new Padding(8) });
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
                    flowHand.Controls.Add(new Label { Text = L.T("Elinde kart yok.", "Your hand is empty."), AutoSize = true, ForeColor = Theme.TextDim, BackColor = Color.Transparent, Margin = new Padding(8) });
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
            lblFront.Text = L.T($"🛡 {p.Name} — önündeki kartlar", $"🛡 {p.Name} — table") + (mine ? L.T("  (çift tık: kuşan/çıkar)", "  (double-click: equip/unequip)") : L.T("  (sadece görüntüleme)", "  (view only)"));
            lblStats.Text = L.T($"Seviye {p.Level}/{game.WinLevel} · 💰 Kese {p.Gold} altın · Güç {p.BaseStrength} (eşya +{p.GearBonus}) · Kaçma +{p.FleeBonusTotal} · Büyük eşya {p.BigCount}/{(p.MaxBig > 9 ? "∞" : p.MaxBig.ToString())}", $"Level {p.Level}/{game.WinLevel} · 💰 Purse {p.Gold} gold · Strength {p.BaseStrength} (gear +{p.GearBonus}) · Escape +{p.FleeBonusTotal} · Big items {p.BigCount}/{(p.MaxBig > 9 ? "∞" : p.MaxBig.ToString())}")
                            + (p.NextCombatPenalty > 0 ? L.T($" · Lanet -{p.NextCombatPenalty}", $" · Curse -{p.NextCombatPenalty}") : "");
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
                flowFront.Controls.Add(new Label { Text = L.T("Önünde kart yok (İnsan, sınıfsız, eşyasız).", "Nothing on the table (Human, no class, no items)."), AutoSize = true, ForeColor = Theme.TextDim, BackColor = Color.Transparent, Margin = new Padding(8) });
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
