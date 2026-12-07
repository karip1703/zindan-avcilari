"""Oyun masası: oyuncular, savaş alanı, düğmeler, günlük, el ve önündeki kartlar.

Üç şekilde çalışır:
    local  — tek bilgisayar: birden fazla insan sırayla oynayabilir, boş koltuklarda bilgisayar oynar.
    host   — online, odayı kuran: kuralları bu bilgisayar çalıştırır ve durumu odaya yayınlar.
    client — online, katılan: hamleler odayı kurana gönderilir, gelen durum ekrana yansıtılır.

Her hamle bir "intent" sözlüğüdür (net/protocol.py → execute); üç şekilde de aynı yoldan geçer.
"""

import time
import tkinter as tk
from tkinter import ttk

from .. import ai, lang, prefs
from ..game import Game
from ..lang import B, T
from ..models import CardKind, CharClass, GameSettings, Phase, Race
from ..net import protocol
from ..net.room import NetSession
from . import backdrop, dialogs
from .backdrop import WallFrame, WallLabel
from . import theme as th
from .widgets import CardRow, CardView, Dice, DButton, PlayerBox, header

HOST_WAIT_SECONDS = 20       # online: bilgisayar savaşlarında insanların müdahalesi için bekleme
BROADCAST_EVERY_MS = 10000   # online: geç gelenler/yeniden bağlananlar için düzenli durum yayını
RECONNECT_TRIES = 5


class GameView(tk.Canvas):
    def __init__(self, app, launch):
        super().__init__(app.root, bg=th.STONE_DARK, highlightthickness=0)
        # arka plan: taş duvar (ortalanmış) ve üst köşelerde örümcek ağları ile sarmaşıklar
        backdrop.make_holder(self, [("masa-duvar", "center"), ("masa-sol-ust", "nw"), ("masa-sag-ust", "ne")])
        backdrop.paint_under(self)
        self.app = app
        self.mode = launch["mode"]
        self.session = launch.get("session")
        self.online = self.mode != "local"
        self.game = None
        self.recorder = None
        self.my_index = -1              # online: bu bilgisayardaki oyuncunun koltuğu
        self.viewer_index = -1          # kartları gösterilen (insan) oyuncu
        self.front_index = -1           # önündeki kartları görüntülenen oyuncu
        self.last_current_index = -1
        self.target_monster_index = -1  # geliştiricinin oynanacağı canavar
        self.selected = set()           # seçili kartlar
        self.log_lines = []             # dil değişince günlüğü yeniden yazmak için (iki dilli ham satırlar)
        self.busy = False
        self.modal = 0                  # açık iletişim penceresi sayısı (açıkken bilgisayar beklesin)
        self.game_over_shown = False
        self.answered_help_key = None
        self.last_seq = 0
        self.left = False               # odadan ayrıldık (veda gönderildi)
        self.reconnecting = 0
        self.pause_var = tk.BooleanVar(value=True)
        self.speed_var = tk.IntVar(value=prefs.data.get("ai_speed", 900))
        self.ai_job = self.poll_job = self.broadcast_job = None
        self.build_ui()
        lang.on_change(self.on_language_changed)
        self.bind("<Destroy>", self._on_destroy)
        if self.mode == "local":
            self.start_local(launch["players"], launch["settings"])
        elif self.mode == "host":
            self.start_host(launch["seating"], launch["settings"])
        else:
            self.start_client(launch["state"])

    # =================================================================== ARAYÜZ KURULUMU

    def build_ui(self):
        root = self.app.root
        title = T("Zindan Avcıları — Kart Oyunu", "Dungeon Hunters — Card Game")
        if self.online:
            title += T(f" — Oda {self.session.code}", f" — Room {self.session.code}")
        root.title(title)

        # --- menü çubuğu
        bar = tk.Menu(root)
        m_game = tk.Menu(bar, tearoff=False)
        m_game.add_command(label=T("Ana Menüye Dön", "Back to Main Menu"), command=self.back_to_menu)
        if self.online:
            m_game.add_command(label=T(f"Oda kodunu kopyala ({self.session.code})", f"Copy the room code ({self.session.code})"),
                               command=self.copy_code)
        if self.mode == "host":
            m_game.add_command(label=T("Ayrılan oyuncunun yerine bilgisayar oynasın...", "Let the computer take a missing player's seat..."),
                               command=self.take_over)
        m_game.add_command(label=T("Nasıl Oynanır?", "How to Play"), command=lambda: self._modal(dialogs.show_rules, self))
        m_game.add_separator()
        m_game.add_command(label=T("Çıkış", "Exit"), command=self.app.quit)
        bar.add_cascade(label=T("Oyun", "Game"), menu=m_game)

        m_set = tk.Menu(bar, tearoff=False)
        if self.mode == "local":
            m_set.add_checkbutton(label=T("Bilgisayar savaşlarında müdahale için bekle", "Wait for interference in computer fights"),
                                  variable=self.pause_var, command=self._pause_changed)
        if self.mode != "client":
            m_speed = tk.Menu(m_set, tearoff=False)
            for name, ms in ((T("Yavaş", "Slow"), 1600), ("Normal", 900), (T("Hızlı", "Fast"), 350)):
                m_speed.add_radiobutton(label=name, value=ms, variable=self.speed_var, command=self._speed_changed)
            m_set.add_cascade(label=T("Bilgisayar hızı", "Computer speed"), menu=m_speed)
        m_color = tk.Menu(m_set, tearoff=False)
        self.color_var = tk.StringVar(value=th.selection)
        for tr_name, en_name, color in th.SELECTION_PRESETS:
            m_color.add_radiobutton(label=T(tr_name, en_name), value=color, variable=self.color_var, command=self._color_changed)
        m_set.add_cascade(label=T("Seçili kart rengi", "Selected card color"), menu=m_color)
        m_lang = tk.Menu(m_set, tearoff=False)
        self.lang_var = tk.StringVar(value=lang.current())
        m_lang.add_radiobutton(label="Türkçe", value=lang.TURKISH, variable=self.lang_var, command=self._lang_changed)
        m_lang.add_radiobutton(label="English", value=lang.ENGLISH, variable=self.lang_var, command=self._lang_changed)
        m_set.add_cascade(label="🌐 Dil / Language", menu=m_lang)
        bar.add_cascade(label=T("Ayarlar", "Settings"), menu=m_set)
        bar.add_command(label=T("Kurallar", "Rules"), command=lambda: self._modal(dialogs.show_rules, self))
        root.config(menu=bar)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # --- üst: zindan / oda bilgisi ve oyuncular
        top_line = WallFrame(self, bg=th.STONE)
        top_line.grid(row=0, column=0, sticky="ew", padx=10)
        self.lbl_room = WallLabel(top_line, fg=th.TEXT_DIM, font=th.body(9))
        self.lbl_room.pack(side="left")
        self.lbl_dungeon = WallLabel(top_line, fg=th.GOLD_BRIGHT, font=th.serif(10, "bold"), anchor="e")
        self.lbl_dungeon.pack(side="right")
        self.players_frame = WallFrame(self, bg=th.STONE, height=112)
        self.players_frame.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 4))

        # --- orta: sol düğmeler | savaş alanı | günlük
        mid = WallFrame(self, bg=th.STONE)
        mid.grid(row=2, column=0, sticky="nsew")
        mid.rowconfigure(0, weight=1)
        mid.columnconfigure(1, weight=1)

        left = WallFrame(mid, bg=th.STONE)
        left.grid(row=0, column=0, sticky="ns", padx=(8, 4))
        self.b_kick = DButton(left, T("🚪 Kapıyı Tekmele", "🚪 Kick Open Door"), th.ACCENT_DOOR, lambda: self.do({"A": "kick"}))
        self.b_trouble = DButton(left, T("👹 Bela Ara", "👹 Look for Trouble"), th.ACCENT_DANGER, self.look_for_trouble)
        self.b_loot = DButton(left, T("💰 Odayı Yağmala", "💰 Loot the Room"), th.ACCENT_GOLD, lambda: self.do({"A": "loot"}))
        self.b_end = DButton(left, T("⏭ Turu Bitir", "⏭ End Turn"), th.ACCENT_TURN, lambda: self.do({"A": "end"}))
        self.b_play = DButton(left, T("▶ Seçili Kartı Oyna", "▶ Play Selected Card"), th.ACCENT_PLAY, self.play_selected)
        self.b_sell = DButton(left, T("🪙 Seçilenleri Sat", "🪙 Sell Selected"), th.ACCENT_GOLD, self.sell_selected)
        self.b_donate = DButton(left, T("🎁 Seçilenleri Bağışla", "🎁 Donate Selected"), th.ACCENT_DONATE, self.donate_selected)
        self.b_discard = DButton(left, T("🗑 Seçilenleri At", "🗑 Discard Selected"), th.ACCENT_DISCARD, self.discard_selected)
        self.b_ability = DButton(left, T("✨ Yetenek Kullan", "✨ Use Ability"), th.ACCENT_MAGIC, self.use_ability)
        header(left, T("SIRA HAMLELERİ", "TURN ACTIONS"), width=190).pack(fill="x", pady=(6, 2))
        for b in (self.b_kick, self.b_trouble, self.b_loot, self.b_end):
            b.pack(fill="x", pady=2)
        header(left, T("KART HAMLELERİ", "CARD ACTIONS"), width=190).pack(fill="x", pady=(10, 2))
        for b in (self.b_play, self.b_sell, self.b_donate, self.b_discard, self.b_ability):
            b.pack(fill="x", pady=2)

        center = WallFrame(mid, bg=th.STONE)
        center.grid(row=0, column=1, sticky="nsew", padx=4)
        self.lbl_info = WallLabel(center, fg=th.TEXT, font=th.serif(13, "bold"))
        self.lbl_info.pack(fill="x")
        self.lbl_power = WallLabel(center, fg=th.GOLD, font=th.serif(13, "bold"))
        self.lbl_power.pack(fill="x")
        combat_row = WallFrame(center, bg=th.STONE)
        combat_row.pack(side="bottom", fill="x", pady=4)
        self.b_help = DButton(combat_row, T("🤝 Yardım İste", "🤝 Ask for Help"), th.ACCENT_TURN, self.ask_help, width=170, height=36)
        self.b_resolve = DButton(combat_row, T("⚔ Savaşı Bitir", "⚔ Resolve Combat"), th.ACCENT_DANGER, self.resolve_combat, width=170, height=36)
        self.combat_buttons = (self.b_help, self.b_resolve)
        self.combat_row = combat_row
        self.lbl_deck = WallLabel(combat_row, fg=th.TEXT_DIM, font=th.body(9), lines=2)
        self.lbl_deck.pack(side="right", padx=6)
        self.lbl_dice = WallLabel(combat_row, fg=th.TEXT, font=th.serif(10, "bold"), width=160, lines=2)
        self.lbl_dice.pack(side="right")
        self.dice = Dice(combat_row)
        self.dice.pack(side="right", padx=6)
        self.monsters = CardRow(center, bg=th.STONE_DARK, texture="masa-zemin")
        self.monsters.configure(highlightthickness=1, highlightbackground=th.GOLD_DARK)
        self.monsters.pack(fill="both", expand=True)

        right = WallFrame(mid, bg=th.STONE, width=380)
        right.grid(row=0, column=2, sticky="ns", padx=(4, 8))
        right.pack_propagate(False)
        header(right, T("📜 Oyun Günlüğü", "📜 Game Log")).pack(fill="x", pady=(2, 2))
        frame = tk.Frame(right, bg=th.GOLD_DARK, padx=2, pady=2)
        frame.pack(fill="both", expand=True)
        self.log = tk.Text(frame, wrap="word", bg=th.PARCHMENT_LIGHT, fg=th.INK, font=th.body(9), relief="flat",
                           padx=6, pady=4, state="disabled", cursor="arrow")
        bar_log = tk.Scrollbar(frame, command=self.log.yview)
        self.log.configure(yscrollcommand=bar_log.set)
        bar_log.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        self.log.tag_configure("turn", foreground=th.LOG_TURN, font=th.body(9, "bold"))
        self.log.tag_configure("combat", foreground=th.LOG_COMBAT)
        self.log.tag_configure("win", foreground=th.LOG_WIN)
        self.log.tag_configure("trophy", foreground=th.LOG_WIN, font=th.body(9, "bold"))
        self.log.tag_configure("death", foreground=th.LOG_DEATH)
        self.log.tag_configure("net", foreground=th.LOG_TURN, font=th.body(9, slant="italic"))

        # --- alt: el | önündeki kartlar
        bottom = WallFrame(self, bg=th.STONE)
        bottom.grid(row=3, column=0, sticky="ew", padx=6, pady=(4, 6))
        bottom.columnconfigure(0, weight=57, uniform="b")
        bottom.columnconfigure(1, weight=43, uniform="b")

        hand_panel = WallFrame(bottom, bg=th.STONE)
        hand_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 3))
        top = WallFrame(hand_panel, bg=th.STONE)
        top.pack(fill="x")
        self.lbl_hand = header(top, T("🂠 Kartları gösterilen oyuncu:", "🂠 Showing cards of:") if not self.online
                               else T("🂠 Elindeki kartlar", "🂠 Your hand"))
        self.lbl_hand.pack(side="left")
        self.viewer_box = ttk.Combobox(top, state="readonly", width=20)
        self.viewer_box.bind("<<ComboboxSelected>>", self._viewer_changed)
        if not self.online:
            self.viewer_box.pack(side="left", padx=6)
        WallLabel(top, text=T("(tek tık: seç · çift tık: oyna)", "(click: select · double-click: play)"), fg=th.TEXT_DIM, font=th.body(9)).pack(side="left", padx=6)
        self.hand = CardRow(hand_panel, texture="masa-panel")
        self.hand.configure(highlightthickness=1, highlightbackground=th.GOLD_DARK)
        self.hand.pack(fill="both", expand=True)

        front_panel = WallFrame(bottom, bg=th.STONE)
        front_panel.grid(row=0, column=1, sticky="nsew", padx=(3, 0))
        self.lbl_front = header(front_panel, "", width=300)
        self.lbl_front.pack(fill="x")
        self.lbl_stats = WallLabel(front_panel, fg=th.TEXT_DIM, font=th.body(9))
        self.lbl_stats.pack(fill="x")
        self.front = CardRow(front_panel, texture="masa-panel")
        self.front.configure(highlightthickness=1, highlightbackground=th.GOLD_DARK)
        self.front.pack(fill="both", expand=True)

        root.bind("<Delete>", self._delete_key)

    # =================================================================== OYUN BAŞLATMA

    def _hook_game(self):
        self.game.on_log.append(self.append_log)
        self.game.on_dice.append(lambda p, roll, total, esc: self.show_dice(p.name, roll, total, esc))

    def start_local(self, players, settings):
        self.game = Game(players, settings)
        self.game.pause_for_humans = self.pause_var.get()
        self._hook_game()
        self.build_player_boxes()
        self.game.start()
        self.after_change()
        self._schedule_ai()

    def start_host(self, seating, settings):
        g = self.game = Game([(name, is_ai) for name, _, is_ai in seating], settings)
        for p, (_, cid, _) in zip(g.players, seating):
            p.client_id = cid
        g.pause_for_humans = True
        g.human_wait_seconds = HOST_WAIT_SECONDS
        self.my_index = self.viewer_index = self.front_index = 0
        self.recorder = protocol.Recorder(g)
        self._hook_game()
        self._attach_session()
        self.build_player_boxes()
        g.start()
        self.after_change()
        self._schedule_ai()
        self.broadcast_job = self.after(BROADCAST_EVERY_MS, self._periodic_broadcast)

    def start_client(self, state):
        self.game = Game([], None)
        self._attach_session()
        self.apply_state(state, first=True)

    def build_player_boxes(self):
        for w in self.players_frame.winfo_children():
            w.destroy()
        self.boxes = []
        for i, p in enumerate(self.game.players):
            box = PlayerBox(self.players_frame, p, lambda i=i: self._show_front(i))
            box.pack(side="left", padx=4, pady=4)
            self.boxes.append(box)
        if self.online:
            me = self._player_at(self.my_index)
            self.humans = [me] if me else []
        else:
            self.humans = [p for p in self.game.players if not p.is_ai]
        self.viewer_box.configure(values=[p.name for p in self.humans])
        g = self.game
        self.lbl_dungeon.configure(text=f"{GameSettings.icon(g.settings.difficulty)} {g.settings.name()} · "
                                        + T(f"Hedef {g.win_level}. seviye", f"Goal: level {g.win_level}"))
        self.refresh_room_label()

    def refresh_room_label(self):
        if not self.online:
            self.lbl_room.configure(text=T("🖥 Tek bilgisayar", "🖥 Single PC"))
            return
        role = T("oda kurucu", "host") if self.mode == "host" else T("katılan", "guest")
        text = T(f"🌐 Oda {self.session.code} · {role}", f"🌐 Room {self.session.code} · {role}")
        if self.reconnecting:
            text += T(" · ⚠ yeniden bağlanılıyor...", " · ⚠ reconnecting...")
        self.lbl_room.configure(text=text, fg=th.LOSE if self.reconnecting else th.TEXT_DIM)

    def _show_front(self, i):
        self.front_index = i
        self.refresh_all()

    def back_to_menu(self):
        if self.game.phase != Phase.GAME_OVER and not self.confirm_leave():
            return
        self.leave_room()
        self.app.show_menu()

    def confirm_leave(self):
        if self.mode == "host":
            text = T("Oyun bitmedi. Odayı kuran sensin; ayrılırsan oyun herkes için biter. Emin misin?",
                     "The game isn't over. You're the host; if you leave, the game ends for everyone. Are you sure?")
        elif self.mode == "client":
            text = T("Oyun bitmedi. Ayrılırsan yerine bilgisayar oynar. Emin misin?",
                     "The game isn't over. If you leave, the computer plays in your place. Are you sure?")
        else:
            text = T("Oyun bitmedi. Masadan kalkarsan bu oyun kaybolur. Emin misin?",
                     "The game isn't over. If you leave the table, this game is lost. Are you sure?")
        return self._modal(dialogs.ask, self, text, T("Oyundan Çık", "Leave Game"), dialogs.WARNING,
                           T("Ayrıl", "Leave"), T("Kal", "Stay"))

    def leave_room(self):
        """Online oyunda odaya veda eder ve bağlantıyı kapatır."""
        if not self.online or self.left:
            return
        self.left = True
        if self.mode == "host":
            bye = {"T": "bye", "Text": B("Odayı kuran oyuncu oyundan ayrıldı; oyun sona erdi.",
                                         "The host left the game; the game is over.")}
        else:
            bye = {"T": "bye"}
        self.session.close(goodbye=None if self.reconnecting else bye)

    def _on_destroy(self, event):
        if event.widget is self:
            lang.remove_listener(self.on_language_changed)
            for job in (self.ai_job, self.poll_job, self.broadcast_job):
                if job:
                    self.after_cancel(job)
            self.app.root.unbind("<Delete>")
            self.leave_room()

    # =================================================================== ONLINE

    def _attach_session(self):
        s = self.session
        s.on_message = self.on_net_message
        s.on_lost = self.on_net_lost
        s.on_connected = self.on_net_reconnected
        s.on_error = self.on_net_reconnect_failed
        if not self.poll_job:
            self._poll()

    def _poll(self):
        self.poll_job = None
        if self.session and not self.left:
            self.session.poll()
        if self.winfo_exists() and not self.left:
            self.poll_job = self.after(50, self._poll)

    def copy_code(self):
        self.clipboard_clear()
        self.clipboard_append(self.session.code)
        self.add_net_log(T(f"Oda kodu panoya kopyalandı: {self.session.code}", f"Room code copied: {self.session.code}"))

    def add_net_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", "🌐 " + text + "\n", "net")
        self.log.configure(state="disabled")
        self.log.see("end")

    def broadcast(self):
        if self.mode == "host" and not self.left and not self.reconnecting:
            self.session.send({"T": "state", "State": self.recorder.snapshot()})

    def _periodic_broadcast(self):
        self.broadcast()
        self.broadcast_job = self.after(BROADCAST_EVERY_MS, self._periodic_broadcast)

    def _player_by_client(self, cid):
        return next((p for p in self.game.players if cid and p.client_id == cid), None)

    def on_net_message(self, m):
        t = m.get("T")
        if self.mode == "host":
            sender = m.get("From")
            if t == "intent":
                p = self._player_by_client(sender)
                if p is None or p.is_ai:
                    return
                err = protocol.execute(self.game, p, m.get("Intent") or {})
                if err:
                    self.session.send({"T": "notice", "To": sender, "Text": err})
                self.after_change()
            elif t == "hello":
                # oyun başladıktan sonra gelen: yeniden bağlanan oyuncu (kimliğiyle ya da aynı adla — C# sürümüyle aynı kural)
                g = self.game
                seat = self._player_by_client(sender) or next(
                    (p for p in g.players if p.name == m.get("Name") and p.client_id != self.session.client_id
                     and (not p.is_ai or p.client_id is not None)), None)
                if seat is None:
                    self.session.send({"T": "notice", "To": sender,
                                       "Text": B("Oyun başladı; bu odada senin için koltuk yok.", "The game has started; there is no seat for you in this room.")})
                    return
                seat.client_id = sender
                if seat.is_ai:
                    seat.is_ai = False
                    g.log(B(f"{seat.name} geri döndü ve koltuğunu aldı.", f"{seat.name} is back and takes their seat."))
                    self.build_player_boxes()
                else:
                    g.log(B(f"{seat.name} bağlandı.", f"{seat.name} connected."))
                self.after_change()
            elif t == "bye":
                p = self._player_by_client(sender)
                if p is not None and not p.is_ai:
                    self._hand_to_computer(p, B(f"{p.name} oyundan ayrıldı; yerine bilgisayar oynayacak. (Aynı adla tekrar katılırsa koltuğunu geri alır.)",
                                                f"{p.name} left the game; the computer will play for them. (Rejoining with the same name takes the seat back.)"))
        else:
            if t == "state":
                self.apply_state(m.get("State") or {})
            elif t == "notice":
                self.warn(m.get("Text") or "")
            elif t == "bye" and m.get("Text"):
                self.left = True
                self.session.close()
                self._modal(dialogs.message, self, lang.pick(m["Text"]), T("Oda", "Room"), dialogs.WARNING)
                self.after_idle(self.app.show_menu)

    def _hand_to_computer(self, p, line):
        p.is_ai = True              # kimliği kalır: aynı adla dönerse koltuğunu geri alır
        self.game.log(line)
        self.build_player_boxes()
        self.after_change()

    def take_over(self):
        g = self.game
        remote = [p for i, p in enumerate(g.players) if not p.is_ai and i != self.my_index]
        if not remote:
            self.warn(T("Masada başka insan oyuncu yok.", "There are no other human players at the table."))
            return
        p = self._modal(dialogs.pick, self, T("Kimin yerine bilgisayar oynasın?", "Who should the computer replace?"),
                        remote, lambda x: x.name)
        if p is not None:
            self._hand_to_computer(p, B(f"{p.name} yerine artık bilgisayar oynuyor.", f"The computer now plays for {p.name}."))

    def apply_state(self, s, first=False):
        """Katılan: odayı kurandan gelen durumu uygular."""
        if not s.get("Players"):
            return
        seq = s.get("Seq", 0)
        if not first and seq <= self.last_seq and seq > 1:
            return          # eski ya da tekrar gelen durum
        self.last_seq = seq
        g = self.game
        old_names = [(p.name, p.is_ai) for p in g.players]
        protocol.apply_snapshot(g, s)
        self.my_index = next((i for i, p in enumerate(g.players) if p.client_id == self.session.client_id), -1)
        if self.my_index < 0 and not first and old_names and not self.game_over_shown:
            self.add_net_log(T("Masadaki yerin bilgisayara verildi; artık izliyorsun.", "Your seat was given to the computer; you're now watching."))
        self.viewer_index = self.my_index
        if self.front_index < 0 or self.front_index >= len(g.players):
            self.front_index = self.my_index
        for line in s.get("Logs") or []:
            self.append_log(line)
        dice = s.get("Dice") or []
        if dice:
            d = dice[-1]
            p = self._player_at(d.get("Player", -1))
            self.show_dice(p.name if p else "?", d.get("Roll", 1), d.get("Total", 0), d.get("Escaped", False))
        if first or [(p.name, p.is_ai) for p in g.players] != old_names:
            self.build_player_boxes()
        self.after_change()

    def on_net_lost(self, reason):
        if self.left:
            return
        self.reconnecting = 1
        self.add_net_log(T("Bağlantı koptu: ", "Connection lost: ") + lang.pick(reason))
        self.refresh_room_label()
        self.after(1500, self._try_reconnect)

    def _try_reconnect(self):
        if self.left or not self.winfo_exists():
            return
        old = self.session
        self.session = NetSession(old.code, old.my_name, old.is_host, old.client_id)
        self._attach_session()
        self.add_net_log(T(f"Yeniden bağlanılıyor (deneme {self.reconnecting}/{RECONNECT_TRIES})...",
                           f"Reconnecting (try {self.reconnecting}/{RECONNECT_TRIES})..."))
        self.session.connect_async()

    def on_net_reconnected(self):
        self.reconnecting = 0
        self.refresh_room_label()
        self.add_net_log(T("Yeniden bağlandı.", "Reconnected."))
        if self.mode == "host":
            self.broadcast()
        else:
            self.session.send({"T": "hello", "Name": self.session.my_name})

    def on_net_reconnect_failed(self, reason):
        if self.left:
            return
        if self.reconnecting < RECONNECT_TRIES:
            self.reconnecting += 1
            self.refresh_room_label()
            self.after(3000, self._try_reconnect)
            return
        self.left = True
        self._modal(dialogs.message, self,
                    T("Sunucuya yeniden bağlanılamadı; oyundan çıkılıyor.\n", "Couldn't reconnect to the server; leaving the game.\n")
                    + lang.pick(reason), T("Bağlantı", "Connection"), dialogs.ERROR)
        self.after_idle(self.app.show_menu)

    # =================================================================== OYUN DÖNGÜSÜ

    def _schedule_ai(self):
        self.ai_job = self.after(self.speed_var.get(), self.ai_tick)

    def ai_tick(self):
        """Bilgisayar oyuncularını belli aralıklarla oynatır (tek bilgisayarda ve odayı kuranda)."""
        self.ai_job = None
        g = self.game
        try:
            if self.busy or self.modal or g.phase == Phase.GAME_OVER:
                return
            self.busy = True
            changed = g.tick()
            if g.current.is_ai:
                waiting = g.combat is not None and g.combat.waiting_humans
                ai.step(g)
                changed = True
                if waiting and g.combat is not None and g.combat.waiting_humans:
                    changed = False   # insanların müdahalesi bekleniyor: değişen bir şey yok
            if changed:
                self.after_change()
            elif self.mode == "host" and g.combat is not None and g.combat.waiting_humans:
                self.refresh_center()     # geri sayımı güncelle
        finally:
            self.busy = False
            if g.phase != Phase.GAME_OVER and self.winfo_exists():
                self._schedule_ai()

    def _modal(self, fn, *args):
        """İletişim penceresi açıkken bilgisayar oyuncuları beklesin."""
        self.modal += 1
        try:
            return fn(*args)
        finally:
            self.modal -= 1

    def do(self, intent):
        """Bu bilgisayardaki oyuncunun hamlesi: yerelde/odayı kuranda uygulanır, katılanda odayı kurana gönderilir."""
        if self.mode == "client":
            if self.reconnecting:
                self.warn(T("Bağlantı yeniden kuruluyor, biraz bekle.", "Reconnecting, please wait a moment."))
                return
            self.session.send({"T": "intent", "Intent": intent})
            return
        err = protocol.execute(self.game, self.viewer, intent)
        self.after_change()
        if err:
            self.warn(err)

    def after_change(self):
        self.broadcast()
        self.refresh_all()
        self.check_game_over()

    def append_log(self, raw):
        self.log_lines.append(raw)
        self.write_log(raw)

    def write_log(self, raw):
        """Günlüğe bir satır yazar (iki dilli satırın o anki dildeki hali)."""
        s = lang.pick(raw) or ""
        tag = ("turn" if s.startswith("────") else "combat" if s.startswith("⚔") else
               "trophy" if s.startswith("🏆") else "win" if s.startswith("★") else
               "death" if s.startswith(("☠", "✖", "Kötü", "Bad Stuff")) else ())
        self.log.configure(state="normal")
        self.log.insert("end", s + "\n", tag)
        self.log.configure(state="disabled")
        self.log.see("end")

    def show_dice(self, name, roll, total, escaped):
        self.dice.roll(roll, escaped)
        self.lbl_dice.configure(text=f"{name}: {roll} → {total}\n" + (T("KAÇTI!", "ESCAPED!") if escaped else T("YAKALANDI!", "CAUGHT!")))

    def warn(self, msg):
        self._modal(dialogs.message, self, lang.pick(msg))

    def check_game_over(self):
        g = self.game
        if g.phase != Phase.GAME_OVER or self.game_over_shown or g.winner is None:
            return
        self.game_over_shown = True

        def show():
            if self._modal(dialogs.ask, self,
                           T(f"{g.winner.name} {g.win_level}. seviyeye ulaştı ve oyunu kazandı!\n\nAna menüye dönüp yeni bir oyun başlatabilirsin.",
                             f"{g.winner.name} reached level {g.win_level} and won the game!\n\nGo back to the main menu to start a new game."),
                           T("Oyun Bitti", "Game Over"), dialogs.VICTORY, T("Ana Menü", "Main Menu"), T("Masada Kal", "Stay at the Table")):
                self.leave_room()
                self.app.show_menu()

        self.after_idle(show)

    # =================================================================== KULLANICI HAMLELERİ

    def _player_at(self, i):
        return self.game.players[i] if 0 <= i < len(self.game.players) else None

    @property
    def viewer(self):
        return self._player_at(self.viewer_index)

    @property
    def front_player(self):
        return self._player_at(self.front_index) or self.viewer or (self.game.current if self.game.players else None)

    def selected_hand(self):
        v = self.viewer
        return [c for c in v.hand if c in self.selected] if v else []

    def selected_all(self):
        v = self.viewer
        return [c for c in v.hand + v.carried if c in self.selected] if v else []

    def look_for_trouble(self):
        v = self.viewer
        sel = [c for c in self.selected_hand() if c.kind == CardKind.MONSTER]
        m = sel[0] if len(sel) == 1 else self._modal(
            dialogs.pick, self, T("Hangi canavarla savaşacaksın?", "Which monster will you fight?"),
            [c for c in v.hand if c.kind == CardKind.MONSTER],
            lambda c: T(f"{c.title} (seviye {c.level})", f"{c.title} (level {c.level})"))
        if m is None:
            return
        self.selected.clear()
        self.do({"A": "trouble", "Card": m.id})

    def play_selected(self):
        sel = self.selected_hand()
        if len(sel) != 1:
            self.warn(T("Oynamak için elinden tek bir kart seç.", "Select a single card from your hand to play."))
            return
        self.play_card(sel[0])

    def play_card(self, c):
        g, v = self.game, self.viewer
        if v is None or v.is_ai:
            return
        intent = {"A": "play", "Card": c.id}

        def level_label(p):
            return T(f"{p.name} (seviye {p.level})", f"{p.name} (level {p.level})")

        alive = [p for p in g.players if not p.dead]
        if c.kind == CardKind.CURSE:
            target = self._modal(dialogs.pick, self, T(f"'{c.title}' lanetini kime oynuyorsun?", f"Who do you curse with '{c.title}'?"), alive, level_label)
            if target is None:
                return
            intent["Target"] = g.players.index(target)
        elif c.kind == CardKind.LEVEL_UP:
            target = self._modal(dialogs.pick, self, T("Kim seviye atlasın?", "Who goes up a level?"), alive, level_label)
            if target is None:
                return
            intent["Target"] = g.players.index(target)
        elif c.kind == CardKind.WANDERING_MONSTER:
            if g.phase != Phase.COMBAT:
                self.warn(T("Bu kart sadece bir savaş sırasında oynanır.", "This card can only be played during combat."))
                return
            extra = self._modal(dialogs.pick, self, T("Savaşa hangi canavarı ekliyorsun?", "Which monster are you adding to the fight?"),
                                [x for x in v.hand if x.kind == CardKind.MONSTER],
                                lambda x: T(f"{x.title} (seviye {x.level})", f"{x.title} (level {x.level})"))
            if extra is None:
                self.warn(T("Elinde eklenecek canavar yok.", "You have no monster to add."))
                return
            intent["Extra"] = extra.id
        elif c.kind == CardKind.ENHANCER and g.combat and len(g.combat.monsters) > 1:
            ms = g.combat.monsters
            if 0 <= self.target_monster_index < len(ms):
                intent["Monster"] = self.target_monster_index
            else:
                monster = self._modal(dialogs.pick, self, T("Hangi canavara?", "Which monster?"), ms,
                                      lambda m: T(f"{m.card.title} (güç {g.monster_power(m)})", f"{m.card.title} (strength {g.monster_power(m)})"))
                if monster is None:
                    return
                intent["Monster"] = ms.index(monster)
        self.selected.discard(c)
        self.do(intent)

    def sell_selected(self):
        sel = self.selected_all()
        if not sel:
            self.warn(T("Satmak için elinden veya önünden eşya seç (birden fazla seçebilirsin).",
                        "Select items from your hand or table to sell (you can select several)."))
            return
        v = self.viewer
        total = sum(c.gold for c in sel)
        gain = total * 3 // 2 if v.race == Race.GOBLIN else total
        purse = v.gold + gain
        if not self._modal(dialogs.ask, self,
                           T(f"{len(sel)} kart, toplam {gain} altın.\nKesendeki altınla birlikte {purse} altın olacak (her 1000 altın = 1 seviye).\n\nSatılsın mı?",
                             f"{len(sel)} card(s), {gain} gold in total.\nWith your purse that makes {purse} gold (every 1000 gold = 1 level).\n\nSell them?"),
                           T("Eşya Sat", "Sell Items"), dialogs.QUESTION, T("Sat", "Sell"), T("Vazgeç", "Cancel")):
            return
        self.selected.clear()
        self.do({"A": "sell", "Cards": [c.id for c in sel]})

    def discard_selected(self):
        sel = self.selected_all()
        if not sel:
            self.warn(T("Atmak için elinden veya önünden kart seç (birden fazla seçebilirsin).",
                        "Select cards from your hand or table to discard (you can select several)."))
            return
        names = ", ".join(c.title for c in sel[:5]) + (T(f" ve {len(sel) - 5} kart daha", f" and {len(sel) - 5} more") if len(sel) > 5 else "")
        if not self._modal(dialogs.ask, self,
                           T(f"{len(sel)} kart atılacak:\n{names}\n\nAtılan kartlar ıskartaya gider, geri alınamaz. Emin misin?",
                             f"{len(sel)} card(s) will be discarded:\n{names}\n\nDiscarded cards go to the discard pile and can't be taken back. Are you sure?"),
                           T("Kartları At", "Discard Cards"), dialogs.WARNING, T("At", "Discard"), T("Vazgeç", "Cancel")):
            return
        self.selected.clear()
        self.do({"A": "discard", "Cards": [c.id for c in sel]})

    def _delete_key(self, event):
        if isinstance(event.widget, (tk.Entry, ttk.Combobox, tk.Spinbox)):
            return
        if self.b_discard.enabled:
            self.discard_selected()

    def donate_selected(self):
        sel = self.selected_hand()
        if not sel:
            self.warn(T("Bağışlamak için elinden kart seç.", "Select cards from your hand to donate."))
            return
        self.selected.clear()
        self.do({"A": "donate", "Cards": [c.id for c in sel]})

    def use_ability(self):
        sel = self.selected_all()
        if len(sel) != 1:
            self.warn(T("Yetenek için atılacak tek bir kart seç.", "Select a single card to discard for the ability."))
            return
        self.selected.clear()
        self.do({"A": "ability", "Card": sel[0].id})

    def ask_help(self):
        r = self._modal(dialogs.ask_help, self, self.game)
        if r is None:
            return
        helper, share = r
        g = self.game
        if g.combat is None or g.combat.fighter is not self.viewer:
            return
        self.do({"A": "help", "Target": g.players.index(helper), "Share": share})

    def resolve_combat(self):
        g = self.game
        c = g.combat
        if c is None:
            return
        if (c.fighter is self.viewer and not g.player_winning() and c.interference_done and
                not self._modal(dialogs.ask, self,
                                T(f"Şu an kaybediyorsun ({g.player_power()} - {g.monsters_power()}).\nKaçmak için zar atılacak ({g.settings.escape_target}+ gerekli). Devam edilsin mi?",
                                  f"You're losing right now ({g.player_power()} - {g.monsters_power()}).\nYou'll roll to escape ({g.settings.escape_target}+ needed). Continue?"),
                                T("Kaç!", "Run!"), dialogs.WARNING, T("Zar At", "Roll"), T("Vazgeç", "Cancel"))):
            return
        self.target_monster_index = -1
        self.do({"A": "resolve"})

    def check_help_request(self):
        """Bu bilgisayardaki bir insana yardım isteği geldiyse ona sor."""
        g = self.game
        h = g.pending_help
        if h is None or h.helper is None or h.fighter is None:
            self.answered_help_key = None
            return
        if h.helper.is_ai:
            return
        if self.online and g.players.index(h.helper) != self.my_index:
            return            # başka bilgisayardaki oyuncuya soruluyor
        key = (g.players.index(h.fighter), g.players.index(h.helper), h.share)
        if key == self.answered_help_key:
            return
        self.answered_help_key = key
        helper_index = g.players.index(h.helper)

        def ask():
            yes = self._modal(dialogs.ask, self,
                              T(f"{h.helper.name}!\n\n{h.fighter.name} savaşta senden yardım istiyor.\nKarşılığında {h.share} hazine kartı verecek.\n\nYardım ediyor musun?",
                                f"{h.helper.name}!\n\n{h.fighter.name} asks for your help in a fight.\nYou'll get {h.share} treasure card(s) in return.\n\nWill you help?"),
                              T("Yardım İsteği", "Help Request"), dialogs.QUESTION, T("Yardım Et", "Help"), T("Reddet", "Refuse"))
            if self.mode == "local":     # yerelde soru, yardım istenen insanın adına cevaplanır
                err = protocol.execute(self.game, self._player_at(helper_index), {"A": "helpReply", "Yes": yes})
                self.after_change()
                if err:
                    self.warn(err)
            else:
                self.do({"A": "helpReply", "Yes": yes})

        self.after_idle(ask)

    # =================================================================== AYARLAR

    def _pause_changed(self):
        self.game.pause_for_humans = self.pause_var.get()

    def _speed_changed(self):
        prefs.data["ai_speed"] = self.speed_var.get()
        prefs.save()

    def _color_changed(self):
        th.selection = self.color_var.get()
        prefs.data["selection"] = th.selection
        prefs.save()
        self.refresh_all()

    def _lang_changed(self):
        lang.set_language(self.lang_var.get())
        prefs.save()

    def _viewer_changed(self, _):
        i = self.viewer_box.current()
        if 0 <= i < len(self.humans):
            self.viewer_index = self.game.players.index(self.humans[i])
            self.front_index = self.viewer_index
            self.selected.clear()
            self.refresh_all()

    def on_language_changed(self):
        """Dil değişti: arayüz yeni dille yeniden kurulur, oyun kaldığı yerden sürer."""
        for w in self.winfo_children():
            w.destroy()
        self.build_ui()
        self.build_player_boxes()
        for line in self.log_lines:
            self.write_log(line)
        self.refresh_all()

    # =================================================================== EKRANI GÜNCELLE

    def refresh_all(self):
        g = self.game
        if not g.players:
            return
        cur = g.current
        if g.current_index != self.last_current_index:
            self.last_current_index = g.current_index
            if not self.online and not cur.is_ai:   # tek bilgisayarda sırası gelen insanın kartlarını göster
                self.viewer_index = g.current_index
                self.front_index = self.viewer_index
            self.selected.clear()
        if self.viewer_index < 0 and not self.online:
            self.viewer_index = next((i for i, p in enumerate(g.players) if not p.is_ai), -1)
        v = self.viewer
        if v:
            # kartlar kimlikle karşılaştırılır (katılanda her durum yeni kart nesneleri getirir)
            self.selected = {c for c in v.hand + v.carried if c in self.selected}
            if v in self.humans and not self.online:
                self.viewer_box.current(self.humans.index(v))
        self.viewer_box.configure(state="readonly" if len(self.humans) > 1 else "disabled")

        self.refresh_players()
        self.refresh_center()
        self.refresh_hand()
        self.refresh_front()
        self.refresh_buttons()
        self.check_help_request()

    def refresh_players(self):
        front = self.front_player
        for i, box in enumerate(self.boxes):
            if i >= len(self.game.players):
                break
            box.player = self.game.players[i]
            box.is_current = i == self.game.current_index
            box.is_viewed = box.player is front
            box.draw()

    def _wait_left(self):
        g = self.game
        if g.is_mirror:
            return g.mirror_wait_seconds
        if g.human_wait_seconds > 0 and g.combat is not None:
            return max(1, g.human_wait_seconds - int(time.monotonic() - g.combat.waiting_since))
        return 0

    def refresh_center(self):
        g = self.game
        cur = g.current
        self.lbl_deck.configure(text=T(f"Kapı destesi: {g.door_count}\nHazine destesi: {g.treasure_count}",
                                       f"Door deck: {g.door_count}\nTreasure deck: {g.treasure_count}"))
        self.monsters.clear()
        c = g.combat
        if c is not None:
            pp, mp = g.player_power(), g.monsters_power()
            win = g.player_winning()
            info = T(f"⚔ SAVAŞ: {c.fighter.name}", f"⚔ COMBAT: {c.fighter.name}")
            if c.helper:
                info += T(f" + {c.helper.name} (yardımcı, {c.helper_share} hazine)", f" + {c.helper.name} (helper, {c.helper_share} treasure)")
            if g.pending_help:
                info += T(f"   — {g.pending_help.helper.name} cevabı bekleniyor", f"   — waiting for {g.pending_help.helper.name} to answer")
            if c.waiting_humans:
                left = self._wait_left()
                info += T("   — müdahale bekleniyor", "   — waiting for interference") + (f" ({left} sn)" if left and not lang.is_en() else f" ({left}s)" if left else "")
            self.lbl_info.configure(text=info)
            self.lbl_power.configure(
                text=T(f"Oyuncu Gücü: {pp}    vs    Canavar Gücü: {mp}    →  {'KAZANIYOR' if win else 'KAYBEDİYOR'}",
                       f"Players: {pp}    vs    Monsters: {mp}    →  {'WINNING' if win else 'LOSING'}")
                + (T("  (otomatik kaçış)", "  (automatic escape)") if c.auto_escape else ""),
                fg=th.WIN if win else th.LOSE)
            for i, m in enumerate(c.monsters):
                cv = self.monsters.add(CardView(self.monsters.inner, m.card, selected=i == self.target_monster_index, bg=th.STONE_DARK))
                cv.bind("<Button-1>", lambda e, i=i: self._target_monster(i))
                for e in m.enhancers:
                    self.monsters.add(CardView(self.monsters.inner, e, bg=th.STONE_DARK))
                self.monsters.label(T(f"= {g.monster_power(m)}\nhazine {m.treasure_count}", f"= {g.monster_power(m)}\ntreasure {m.treasure_count}"),
                                    fg=th.GOLD_BRIGHT, font=th.serif(12, "bold"))
            for u in c.used_cards:
                self.monsters.add(CardView(self.monsters.inner, u, bg=th.STONE_DARK))
        else:
            self.lbl_power.configure(text="")
            mine = self.viewer is cur
            ph = g.phase
            if ph == Phase.TURN_START:
                info = T("Senin sıran! Kapıyı tekmeleyerek başla.", "Your turn! Start by kicking open the door.") if mine else \
                    T(f"{cur.name} sırası: kapıyı tekmeleyecek.", f"{cur.name}'s turn: about to kick open the door.")
            elif ph == Phase.AFTER_DOOR:
                info = T("Canavar çıkmadı. 'Bela Ara' (elinden canavar) ya da 'Odayı Yağmala'.",
                         "No monster. 'Look for Trouble' (a monster from your hand) or 'Loot the Room'.") if mine else \
                    T(f"{cur.name} bela arayacak ya da odayı yağmalayacak.", f"{cur.name} will look for trouble or loot the room.")
            elif ph == Phase.TURN_END:
                info = T(f"Elinde en fazla {cur.hand_limit} kart kalınca turu bitir.", f"End your turn once you hold at most {cur.hand_limit} cards.") if mine else \
                    T(f"{cur.name} turunu bitiriyor.", f"{cur.name} is ending their turn.")
            elif ph == Phase.GAME_OVER:
                info = T(f"🏆 Kazanan: {g.winner.name}", f"🏆 Winner: {g.winner.name}") if g.winner else T("Oyun sona erdi.", "The game has ended.")
            else:
                info = ""
            self.lbl_info.configure(text=info)
            if g.last_drawn is not None:
                self.monsters.label(T("Son açılan kart:", "Last card revealed:"), font=th.serif(10, slant="italic"))
                self.monsters.add(CardView(self.monsters.inner, g.last_drawn, bg=th.STONE_DARK))

    def _target_monster(self, i):
        self.target_monster_index = i
        self.refresh_center()

    def _card(self, row, card, interactive):
        cv = CardView(row.inner, card, selected=card in self.selected)
        if interactive:
            cv.bind("<Button-1>", lambda e: self._toggle(cv))
        return row.add(cv)

    def _toggle(self, cv):
        if cv.card in self.selected:
            self.selected.discard(cv.card)
        else:
            self.selected.add(cv.card)
        cv.set_selected(cv.card in self.selected)
        self.refresh_buttons()

    def refresh_hand(self):
        self.hand.clear()
        v = self.viewer
        if v is None:
            self.hand.label(T("İzleyicisin — masada senin adına oynayan yok.", "You're watching — nobody at the table plays for you.") if self.online
                            else T("Bu oyunda insan oyuncu yok — bilgisayarları izliyorsun.", "No human players in this game — you're watching the computers."),
                            fg=th.TEXT)
            return
        for card in v.hand:
            cv = self._card(self.hand, card, True)
            cv.bind("<Double-Button-1>", lambda e, c=card: self.play_card(c))
        if not v.hand:
            self.hand.label(T("Elinde kart yok.", "Your hand is empty."))

    def refresh_front(self):
        self.front.clear()
        p = self.front_player
        if p is None:
            return
        g = self.game
        mine = p is self.viewer and not p.is_ai
        self.lbl_front.set_text(T(f"🛡 {p.name} — önündeki kartlar", f"🛡 {p.name} — table")
                                + (T("  (çift tık: kuşan/çıkar)", "  (double-click: equip/unequip)") if mine else T("  (sadece görüntüleme)", "  (view only)")))
        big = "∞" if p.max_big > 9 else str(p.max_big)
        stats = T(f"Seviye {p.level}/{g.win_level} · 💰 Kese {p.gold} altın · Güç {p.base_strength} (eşya +{p.gear_bonus}) · Kaçma +{p.flee_bonus_total} · Büyük eşya {p.big_count}/{big}",
                  f"Level {p.level}/{g.win_level} · 💰 Purse {p.gold} gold · Strength {p.base_strength} (gear +{p.gear_bonus}) · Escape +{p.flee_bonus_total} · Big items {p.big_count}/{big}")
        if p.next_combat_penalty > 0:
            stats += T(f" · Lanet -{p.next_combat_penalty}", f" · Curse -{p.next_combat_penalty}")
        self.lbl_stats.configure(text=stats)
        if p.race_card:
            self.front.add(CardView(self.front.inner, p.race_card))
        if p.class_card:
            self.front.add(CardView(self.front.inner, p.class_card))
        for item in p.carried:
            cv = self._card(self.front, item, mine)
            if item not in p.equipped:
                cv.dimmed = True
                cv.draw()
            if mine:
                cv.bind("<Double-Button-1>", lambda e, c=item: self.do({"A": "equip", "Card": c.id}))
        if not p.race_card and not p.class_card and not p.carried:
            self.front.label(T("Önünde kart yok (İnsan, sınıfsız, eşyasız).", "Nothing on the table (Human, no class, no items)."))

    def refresh_buttons(self):
        g = self.game
        v = self.viewer
        over = g.phase == Phase.GAME_OVER
        can_act = not over and v is not None and not v.is_ai
        my_turn = can_act and v is g.current
        c = g.combat
        sel_hand, sel_all = len(self.selected_hand()), len(self.selected_all())

        self.b_kick.set_enabled(my_turn and g.phase == Phase.TURN_START)
        self.b_trouble.set_enabled(my_turn and g.phase == Phase.AFTER_DOOR and any(x.kind == CardKind.MONSTER for x in v.hand))
        self.b_loot.set_enabled(my_turn and g.phase == Phase.AFTER_DOOR)
        self.b_end.set_enabled(my_turn and g.phase == Phase.TURN_END)
        self.b_play.set_enabled(can_act and sel_hand == 1)
        self.b_sell.set_enabled(my_turn and c is None and sel_all > 0)
        self.b_donate.set_enabled(my_turn and c is None and sel_hand > 0)
        self.b_discard.set_enabled(can_act and sel_all > 0 and not v.dead and (c is None or v not in c.fighters))
        self.b_ability.set_enabled(can_act and c is not None and v in c.fighters and sel_all == 1
                                   and v.char_class in (CharClass.BARBAR, CharClass.SIHIRBAZ))
        self.b_help.set_enabled(can_act and c is not None and c.fighter is v and c.helper is None and g.pending_help is None)
        self.b_resolve.set_enabled(can_act and c is not None and g.pending_help is None and
                                   ((not c.fighter.is_ai and c.fighter is v) or (c.fighter.is_ai and c.waiting_humans)))
        # savaş düğmeleri sadece savaşta görünür
        for b in self.combat_buttons:
            if c is not None and not b.winfo_ismapped():
                b.pack(side="left", padx=4, before=self.dice)
            elif c is None and b.winfo_ismapped():
                b.pack_forget()
        too_many = self.b_end.enabled and len(g.current.hand) > g.current.hand_limit
        self.b_end.set_accent(th.BLOOD if too_many else th.ACCENT_TURN)
