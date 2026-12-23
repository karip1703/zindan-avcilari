"""Oyun masası: oyuncular, savaş alanı, düğmeler, günlük, el ve önündeki kartlar.

Üç şekilde çalışır:
    local  — tek bilgisayar: birden fazla insan sırayla oynayabilir, boş koltuklarda bilgisayar oynar.
    host   — online, odayı kuran: kuralları bu bilgisayar çalıştırır ve durumu odaya yayınlar.
    client — online, katılan: hamleler odayı kurana gönderilir, gelen durum ekrana yansıtılır.

Her hamle bir "intent" sözlüğüdür (net/protocol.py → execute); üç şekilde de aynı yoldan geçer.
Ekran her karede oyunun o anki durumundan çizilir; refresh_all() sadece kart dizilerini ve
düğmelerin açık/kapalı durumunu yeniler.
"""

import math
import random
import time

import pygame

from .. import ai, lang, prefs
from ..game import FINISH_WAIT, Game
from ..lang import B, T
from ..models import CardKind, CharClass, DeckType, GameSettings, Phase, Race, class_name, race_name
from ..net import protocol
from ..net.room import NetSession
from . import assets, core, dialogs, draw
from . import theme as th
from .cards import CARD_H, CARD_W, CardRow, CardSprite, face
from .cinema import Cinematic
from .widgets import Button, TextView, approach, dispatch

HOST_WAIT_SECONDS = 20       # online: bilgisayar savaşlarında insanların müdahalesi için bekleme
BROADCAST_EVERY_MS = 10000   # online: geç gelenler/yeniden bağlananlar için düzenli durum yayını
RECONNECT_TRIES = 5
_UNSEEN = object()           # kapı sinematiği: henüz hiç bakılmadı

BOTTOM_H = 262               # el ve önündeki kartlar
LOG_W = 360


# =================================================================== ZAR

class Dice:
    """Fildişi zar: atılınca dönerek sekip durur. Kaçış yeşil, yakalanma kırmızı parlar."""

    def __init__(self):
        self.value = 6
        self.final = 6
        self.t = 9.0              # atıştan beri geçen süre
        self.glow = None
        self._face_t = 0.0

    def roll(self, result, escaped):
        self.final = result
        self.t = 0.0
        self.glow = th.ESCAPE_GLOW if escaped else th.CAUGHT_GLOW

    def update(self, dt):
        self.t += dt
        if self.t < 0.9:
            self._face_t += dt
            if self._face_t > 0.07:
                self._face_t = 0
                self.value = random.randint(1, 6)
        else:
            self.value = self.final

    def draw(self, surf, cx, cy):
        rolling = self.t < 0.9
        bounce = abs(math.sin(self.t * 11)) * 14 * max(0.0, 1 - self.t / 0.9) if rolling else 0
        angle = (1 - self.t / 0.9) * 540 if rolling else 0
        if self.glow and not rolling:
            a = max(0.0, 1 - (self.t - 0.9) / 3) * 0.6 + 0.4
            surf.blit(draw.glow(46, self.glow, 0.55 * a), (cx - 46, cy - 46))
        surf.blit(draw.soft_shadow(44, 44, 9, 6, 120), (cx - 28, cy - 20))
        face = pygame.Surface((46, 46), pygame.SRCALPHA)
        draw.rrect(face, th.DICE_IVORY, (1, 1, 44, 44), 9)
        draw.rrect(face, th.DICE_EDGE, (1, 1, 44, 44), 9, 2)
        a, b, c = 12, 23, 34
        pips = {1: [(b, b)], 2: [(a, a), (c, c)], 3: [(a, a), (b, b), (c, c)], 4: [(a, a), (c, a), (a, c), (c, c)],
                5: [(a, a), (c, a), (b, b), (a, c), (c, c)], 6: [(a, a), (c, a), (a, b), (c, b), (a, c), (c, c)]}[self.value]
        for px, py in pips:
            pygame.draw.circle(face, th.DICE_PIP, (px, py), 4)
        if angle:
            face = pygame.transform.rotozoom(face, angle, 1.0)
        surf.blit(face, face.get_rect(center=(cx, int(cy - bounce))))


# =================================================================== MASA

class GameView(core.View):
    size = (1440, 900)
    resizable = True
    min_size = (1200, 780)

    def __init__(self, launch):
        self.mode = launch["mode"]
        self.session = launch.get("session")
        self.online = self.mode != "local"
        self.title = T("Zindan Avcıları — Kart Oyunu", "Dungeon Hunters — Card Game")
        if self.online:
            self.title += T(f" — Oda {self.session.code}", f" — Room {self.session.code}")
        self.game = None
        self.recorder = None
        self.my_index = -1              # online: bu bilgisayardaki oyuncunun koltuğu
        self.viewer_index = -1          # kartları gösterilen (insan) oyuncu
        self.front_index = -1           # önündeki kartları görüntülenen oyuncu
        self.last_current_index = -1
        self.target_monster_index = -1  # geliştiricinin oynanacağı canavar
        self.selected = set()           # seçili kartlar
        self.log_lines = []             # dil değişince günlüğü yeniden yazmak için (iki dilli ham satırlar)
        self.humans = []
        self.busy = False
        self.modal = 0                  # açık iletişim penceresi sayısı (açıkken bilgisayar beklesin)
        self.game_over_shown = False
        self.answered_help_key = None
        self.asked_finish = set()
        self.last_seq = 0
        self.left = False               # odadan ayrıldık (veda gönderildi)
        self.reconnecting = 0
        self.ai_speed = prefs.data.get("ai_speed", 900)
        self.ai_job = self.poll_job = self.broadcast_job = None
        self.alive = True

        # görsel durum
        self.sprites = {}               # kart kimliği → CardSprite (kartlar yer değiştirirken kayarak gitsin)
        self.ghosts = []                # masadan kalkan, solarak kaybolan kartlar
        self.floaters = []              # oyuncu kutularından yükselen yazılar (+1 seviye, ☠ ...)
        self.banner = None              # (yazı, başlangıç) — sıra değişince
        self.prev_levels = {}
        self.prev_dead = {}
        self.snap_next = True           # bir sonraki dizilişte kartlar uçmadan yerinde belirsin
        self.dice = Dice()
        self.dice_text = ""
        self.cinema = None              # kapı sinematiği (oynarken bilgisayarlar bekler)
        self.seen_drawn = _UNSEEN       # en son sahnesi gösterilen kapı kartı
        self.prev_cur_hand = set()      # sıradaki oyuncunun elindeki kartlar (bela ara'yı ayırt etmek için)
        self.power_shown = [0.0, 0.0]
        self.info_text = ""
        self.power = None               # (oyuncu, canavar, kazanıyor, otomatik_kaçış)
        self.hand = CardRow("masa-panel")
        self.front = CardRow("masa-panel")
        self.monsters = CardRow("masa-zemin")
        self.hand.on_click = self._hand_click
        self.front.on_click = self._front_click
        self.monsters.on_click = self._monster_click
        self.box_rects = []
        self.log = TextView(font=th.body(13), follow=True)
        self.build_ui()
        lang.on_change(self.on_language_changed)

        if self.mode == "local":
            self.start_local(launch["players"], launch["settings"])
        elif self.mode == "host":
            self.start_host(launch["seating"], launch["settings"])
        else:
            self.start_client(launch["state"])

    # =================================================================== ARAYÜZ KURULUMU

    def build_ui(self):
        core.app.set_title(self.title)
        self.b_menu = Button(T("☰ Oyun", "☰ Game"), th.ACCENT_DOOR, self.open_menu, font=th.body(13, True))
        self.b_settings = Button(T("⚙ Ayarlar", "⚙ Settings"), th.ACCENT_MAGIC, self.open_settings, font=th.body(13, True))
        self.b_rules = Button(T("📜 Kurallar", "📜 Rules"), th.ACCENT_TURN, lambda: self._modal(dialogs.show_rules), font=th.body(13, True))
        self.b_kick = Button(T("🚪 Kapıyı Tekmele", "🚪 Kick Open Door"), th.ACCENT_DOOR, lambda: self.do({"A": "kick"}))
        self.b_trouble = Button(T("👹 Bela Ara", "👹 Look for Trouble"), th.ACCENT_DANGER, self.look_for_trouble)
        self.b_loot = Button(T("💰 Odayı Yağmala", "💰 Loot the Room"), th.ACCENT_GOLD, lambda: self.do({"A": "loot"}))
        self.b_end = Button(T("⏭ Turu Bitir", "⏭ End Turn"), th.ACCENT_TURN, lambda: self.do({"A": "end"}))
        self.b_play = Button(T("▶ Seçili Kartı Oyna", "▶ Play Selected Card"), th.ACCENT_PLAY, self.play_selected)
        self.b_sell = Button(T("🪙 Seçilenleri Sat", "🪙 Sell Selected"), th.ACCENT_GOLD, self.sell_selected)
        self.b_donate = Button(T("🎁 Seçilenleri Bağışla", "🎁 Donate Selected"), th.ACCENT_DONATE, self.donate_selected)
        self.b_ability = Button(T("✨ Yetenek Kullan", "✨ Use Ability"), th.ACCENT_MAGIC, self.use_ability)
        self.b_help = Button(T("🤝 Yardım İste", "🤝 Ask for Help"), th.ACCENT_TURN, self.ask_help, font=th.body(14, True))
        self.b_resolve = Button(T("⚔ Savaşı Bitir", "⚔ Resolve Combat"), th.ACCENT_DANGER, self.resolve_combat, font=th.body(14, True))
        self.b_prev = Button("◀", th.ACCENT_TURN, lambda: self._cycle_viewer(-1), font=th.body(12, True))
        self.b_next = Button("▶", th.ACCENT_TURN, lambda: self._cycle_viewer(1), font=th.body(12, True))
        self.b_char = Button(T("🧍 Karakter", "🧍 Character"), th.ACCENT_MAGIC, lambda: self.open_character(self.front_index_or_viewer()),
                             font=th.body(12, True))
        self.turn_buttons = [self.b_kick, self.b_trouble, self.b_loot, self.b_end]
        self.card_buttons = [self.b_play, self.b_sell, self.b_donate, self.b_ability]
        self.combat_buttons = [self.b_help, self.b_resolve]
        self.widgets = ([self.b_menu, self.b_settings, self.b_rules] + self.turn_buttons + self.card_buttons
                        + self.combat_buttons + [self.b_prev, self.b_next, self.b_char, self.log])

    def layout(self):
        """Pencere boyutuna göre her şeyin yerini hesaplar (her karede)."""
        W, H = core.app.size
        self.W, self.H = W, H
        x = 10
        for b, w in ((self.b_menu, 104), (self.b_settings, 118), (self.b_rules, 118)):
            b.rect = pygame.Rect(x, 8, w, 30)
            x += w + 8
        self.room_pos = (x + 6, 23)

        n = max(1, len(self.game.players) if self.game else 1)
        bw = min(220, (W - 20) // n - 10)
        self.box_rects = [pygame.Rect(10 + i * (bw + 10), 46, bw, 98) for i in range(n)]

        mid_top, mid_bottom = 154, H - BOTTOM_H - 8
        self.left_rect = pygame.Rect(10, mid_top, 200, mid_bottom - mid_top)
        log_w = LOG_W if W >= 1350 else 300
        self.log_rect = pygame.Rect(W - 10 - log_w, mid_top, log_w, mid_bottom - mid_top)
        self.center_rect = pygame.Rect(self.left_rect.right + 12, mid_top, self.log_rect.x - self.left_rect.right - 24, mid_bottom - mid_top)

        # sol sütun: düğmeler
        avail = self.left_rect.h - 2 * 28
        bh = max(26, min(34, avail // 9 - 4))
        y = self.left_rect.y + 26
        self.turn_head_y = self.left_rect.y
        for b in self.turn_buttons:
            b.rect = pygame.Rect(self.left_rect.x, y, self.left_rect.w, bh)
            y += bh + 4
        self.card_head_y = y + 4
        y += 30
        for b in self.card_buttons:
            b.rect = pygame.Rect(self.left_rect.x, y, self.left_rect.w, bh)
            y += bh + 4

        # orta: bilgi, güç, savaş alanı, alt satır (savaş düğmeleri, zar, desteler)
        c = self.center_rect
        self.info_pos = (c.x + 4, c.y + 2)
        self.power_rect = pygame.Rect(c.x, c.y + 32, c.w, 30)
        row_bottom = c.bottom - 66
        self.monsters.rect = pygame.Rect(c.x, c.y + 70, c.w, row_bottom - c.y - 70)
        cy = c.bottom - 33
        bw = 176 if c.w > 700 else 156
        self.b_help.rect = pygame.Rect(c.x, cy - 19, bw, 38)
        self.b_resolve.rect = pygame.Rect(c.x + bw + 10, cy - 19, bw, 38)
        self.deck_pos = {DeckType.DOOR: (c.right - 76, cy), DeckType.TREASURE: (c.right - 26, cy)}
        self.dice_text_right = c.right - 112

        # sağ: günlük
        self.log.rect = pygame.Rect(self.log_rect.x, self.log_rect.y + 28, self.log_rect.w, self.log_rect.h - 28)

        # alt: el | önündeki kartlar
        by = H - BOTTOM_H
        split = int((W - 26) * 0.57)
        self.hand_rect = pygame.Rect(10, by, split, BOTTOM_H - 8)
        self.front_rect = pygame.Rect(10 + split + 6, by, W - 26 - split, BOTTOM_H - 8)
        self.hand.rect = pygame.Rect(self.hand_rect.x, by + 30, self.hand_rect.w, self.hand_rect.h - 30)
        self.front.rect = pygame.Rect(self.front_rect.x, by + 50, self.front_rect.w, self.front_rect.h - 50)
        title_w = th.serif(15, True).measure(self._hand_title())
        bx = self.hand_rect.x + title_w + 16
        self.b_prev.rect = pygame.Rect(bx, by + 2, 26, 24)
        self.b_next.rect = pygame.Rect(bx + 30 + self._viewer_name_w(), by + 2, 26, 24)
        p = self.front_player if self.game and self.game.players else None
        ft = T(f"🛡 {p.name} — önündeki kartlar", f"🛡 {p.name} — table") if p else ""
        self.b_char.rect = pygame.Rect(self.front_rect.x + 16 + th.serif(15, True).measure(ft), by + 2, 112, 24)

    # =================================================================== OYUN BAŞLATMA

    def _hook_game(self):
        self.game.on_log.append(self.append_log)
        self.game.on_dice.append(lambda p, roll, total, esc: self.show_dice(p.name, roll, total, esc))

    def start_local(self, players, settings):
        self.game = Game(players, settings)
        self.game.pause_for_humans = True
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
        self.broadcast_job = core.app.after(BROADCAST_EVERY_MS, self._periodic_broadcast)

    def start_client(self, state):
        self.game = Game([], None)
        self._attach_session()
        self.apply_state(state, first=True)

    def build_player_boxes(self):
        if self.online:
            me = self._player_at(self.my_index)
            self.humans = [me] if me else []
        else:
            self.humans = [p for p in self.game.players if not p.is_ai]

    def room_text(self):
        if not self.online:
            return T("🖥 Tek bilgisayar", "🖥 Single PC"), th.TEXT_DIM
        role = T("oda kurucu", "host") if self.mode == "host" else T("katılan", "guest")
        text = T(f"🌐 Oda {self.session.code} · {role}", f"🌐 Room {self.session.code} · {role}")
        if self.reconnecting:
            text += T(" · ⚠ yeniden bağlanılıyor...", " · ⚠ reconnecting...")
        return text, th.LOSE if self.reconnecting else th.TEXT_DIM

    def _show_front(self, i):
        self.front_index = i
        self.snap_next = True
        self.refresh_all()

    def open_menu(self):
        entries = [(T("🏠 Ana Menüye Dön", "🏠 Back to Main Menu"), self.back_to_menu)]
        if self.online:
            entries.append((T(f"📋 Oda kodunu kopyala ({self.session.code})", f"📋 Copy the room code ({self.session.code})"), self.copy_code))
        if self.mode == "host":
            entries.append((T("🤖 Ayrılanın yerine bilgisayar oynasın...", "🤖 Let the computer take a missing seat..."), self.take_over))
        entries.append((T("📜 Nasıl Oynanır?", "📜 How to Play"), lambda: self._modal(dialogs.show_rules)))
        entries.append((T("✕ Çıkış", "✕ Exit"), self._exit))
        self.modal += 1
        try:
            dialogs.popup(self.b_menu.rect, entries)
        finally:
            self.modal -= 1

    def front_index_or_viewer(self):
        p = self.front_player
        return self.game.players.index(p) if p in self.game.players else max(0, self.viewer_index)

    def open_character(self, index):
        """Oyuncunun karakter penceresi (3B karakter ve kuşandığı eşyalar)."""
        from .character import CharacterDialog
        if self.game and 0 <= index < len(self.game.players):
            self._modal(lambda: core.app.modal(CharacterDialog(self, index)))

    def open_settings(self):
        self._modal(lambda: core.app.modal(dialogs.SettingsDialog(self)))

    def _exit(self):
        core.app.quit_requested = True

    def back_to_menu(self):
        if self.game.phase != Phase.GAME_OVER and not self.confirm_leave():
            return
        self.leave_room()
        from .menu import show_menu
        show_menu()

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
        return self._modal(dialogs.ask, text, T("Oyundan Çık", "Leave Game"), dialogs.WARNING, T("Ayrıl", "Leave"), T("Kal", "Stay"))

    def request_quit(self):
        if not self.game_over_shown and not self.confirm_leave():
            return False
        self.leave_room()
        return True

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

    def closed(self):
        self.alive = False
        lang.remove_listener(self.on_language_changed)
        for job in (self.ai_job, self.poll_job, self.broadcast_job):
            core.app.cancel(job)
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
        if self.alive and not self.left:
            self.poll_job = core.app.after(50, self._poll)

    def copy_code(self):
        core.clipboard_set(self.session.code)
        self.add_net_log(T(f"Oda kodu panoya kopyalandı: {self.session.code}", f"Room code copied: {self.session.code}"))

    def add_net_log(self, text):
        self.log.add("🌐 " + text, th.LOG_TURN, th.body(13, italic=True))

    def broadcast(self):
        if self.mode == "host" and not self.left and not self.reconnecting:
            self.session.send({"T": "state", "State": self.recorder.snapshot()})

    def _periodic_broadcast(self):
        self.broadcast()
        if self.alive:
            self.broadcast_job = core.app.after(BROADCAST_EVERY_MS, self._periodic_broadcast)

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
                self._modal(dialogs.message, lang.pick(m["Text"]), T("Oda", "Room"), dialogs.WARNING)
                core.app.after(0, self._to_menu)

    def _to_menu(self):
        if core.app.view is self:
            from .menu import show_menu
            show_menu()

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
        p = self._modal(dialogs.pick, T("Kimin yerine bilgisayar oynasın?", "Who should the computer replace?"), remote, lambda x: x.name)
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
        core.app.after(1500, self._try_reconnect)

    def _try_reconnect(self):
        if self.left or not self.alive:
            return
        old = self.session
        self.session = NetSession(old.code, old.my_name, old.is_host, old.client_id)
        self._attach_session()
        self.add_net_log(T(f"Yeniden bağlanılıyor (deneme {self.reconnecting}/{RECONNECT_TRIES})...",
                           f"Reconnecting (try {self.reconnecting}/{RECONNECT_TRIES})..."))
        self.session.connect_async()

    def on_net_reconnected(self):
        self.reconnecting = 0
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
            core.app.after(3000, self._try_reconnect)
            return
        self.left = True
        self._modal(dialogs.message, T("Sunucuya yeniden bağlanılamadı; oyundan çıkılıyor.\n", "Couldn't reconnect to the server; leaving the game.\n")
                    + lang.pick(reason), T("Bağlantı", "Connection"), dialogs.ERROR)
        core.app.after(0, self._to_menu)

    # =================================================================== OYUN DÖNGÜSÜ

    def _schedule_ai(self):
        self.ai_job = core.app.after(self.ai_speed, self.ai_tick)

    def ai_tick(self):
        """Bilgisayar oyuncularını belli aralıklarla oynatır (tek bilgisayarda ve odayı kuranda)."""
        self.ai_job = None
        g = self.game
        try:
            if self.busy or self.modal or self.cinema or g.phase == Phase.GAME_OVER:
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
        finally:
            self.busy = False
            if g.phase != Phase.GAME_OVER and self.alive:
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
        if s.startswith("────"):
            color, f = th.LOG_TURN, th.body(13, True)
        elif s.startswith("⚔"):
            color, f = th.LOG_COMBAT, None
        elif s.startswith("🏆"):
            color, f = th.LOG_WIN, th.body(13, True)
        elif s.startswith("★"):
            color, f = th.LOG_WIN, None
        elif s.startswith(("☠", "✖", "Kötü", "Bad Stuff")):
            color, f = th.LOG_DEATH, None
        else:
            color, f = th.INK, None
        self.log.add(s, color, f)

    def show_dice(self, name, roll, total, escaped):
        self.dice.roll(roll, escaped)
        self.dice_text = (f"{name}: {roll} → {total}", T("KAÇTI!", "ESCAPED!") if escaped else T("YAKALANDI!", "CAUGHT!"), escaped)

    def warn(self, msg):
        self._modal(dialogs.message, lang.pick(msg))

    def check_game_over(self):
        g = self.game
        if g.phase != Phase.GAME_OVER or self.game_over_shown or g.winner is None:
            return
        self.game_over_shown = True

        def show():
            if self._modal(dialogs.ask,
                           T(f"{g.winner.name} {g.win_level}. seviyeye ulaştı ve oyunu kazandı!\n\nAna menüye dönüp yeni bir oyun başlatabilirsin.",
                             f"{g.winner.name} reached level {g.win_level} and won the game!\n\nGo back to the main menu to start a new game."),
                           T("Oyun Bitti", "Game Over"), dialogs.VICTORY, T("Ana Menü", "Main Menu"), T("Masada Kal", "Stay at the Table")):
                self.leave_room()
                self._to_menu()

        core.app.after(0, show)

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
            dialogs.pick, T("Hangi canavarla savaşacaksın?", "Which monster will you fight?"),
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

        def level_label(entry):
            p = entry[1]
            return T(f"{p.name} (seviye {p.level})", f"{p.name} (level {p.level})")

        # Pencere açıkken ağdan yeni durum gelirse oyuncu nesneleri yenilenir; bu yüzden nesne değil sıra numarası seçilir.
        alive = [(i, p) for i, p in enumerate(g.players) if not p.dead]
        if c.kind == CardKind.CURSE:
            target = self._modal(dialogs.pick, T(f"'{c.title}' lanetini kime oynuyorsun?", f"Who do you curse with '{c.title}'?"), alive, level_label)
            if target is None:
                return
            intent["Target"] = target[0]
        elif c.kind == CardKind.LEVEL_UP:
            target = self._modal(dialogs.pick, T("Kim seviye atlasın?", "Who goes up a level?"), alive, level_label)
            if target is None:
                return
            intent["Target"] = target[0]
        elif c.kind == CardKind.WANDERING_MONSTER:
            if g.phase != Phase.COMBAT:
                self.warn(T("Bu kart sadece bir savaş sırasında oynanır.", "This card can only be played during combat."))
                return
            extra = self._modal(dialogs.pick, T("Savaşa hangi canavarı ekliyorsun?", "Which monster are you adding to the fight?"),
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
                monster = self._modal(dialogs.pick, T("Hangi canavara?", "Which monster?"), ms,
                                      lambda m: T(f"{m.card.title} (güç {g.monster_power(m)})", f"{m.card.title} (strength {g.monster_power(m)})"))
                if monster is None:
                    return
                now = g.combat.monsters if g.combat else []      # pencere açıkken savaş değişmiş olabilir
                index = next((i for i, m in enumerate(now) if m.card.id == monster.card.id), None)
                if index is None:
                    self.warn(T("O canavar artık savaşta değil.", "That monster is no longer in the fight."))
                    return
                intent["Monster"] = index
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
        if not self._modal(dialogs.ask,
                           T(f"{len(sel)} kart, toplam {gain} altın.\nKesendeki altınla birlikte {purse} altın olacak (her 1000 altın = 1 seviye).\n\nSatılsın mı?",
                             f"{len(sel)} card(s), {gain} gold in total.\nWith your purse that makes {purse} gold (every 1000 gold = 1 level).\n\nSell them?"),
                           T("Eşya Sat", "Sell Items"), dialogs.QUESTION, T("Sat", "Sell"), T("Vazgeç", "Cancel")):
            return
        self.selected.clear()
        self.do({"A": "sell", "Cards": [c.id for c in sel]})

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
        r = self._modal(dialogs.ask_help, self.game)
        if r is None:
            return
        helper_index, share = r
        g = self.game
        if g.combat is None or g.combat.fighter is not self.viewer:
            return
        self.do({"A": "help", "Target": helper_index, "Share": share})

    def resolve_combat(self):
        g = self.game
        c = g.combat
        if c is None:
            return
        if c.finish_pending and self.viewer in c.finish_pending:
            self.do({"A": "allowFinish"})
            return
        if (c.fighter is self.viewer and not g.player_winning() and c.interference_done and
                not self._modal(dialogs.ask,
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
            yes = self._modal(dialogs.ask,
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

        core.app.after(0, ask)

    def check_finish_request(self):
        """Biri savaşı bitirmek istiyor: bu bilgisayardaki ilgili insanlara "Bitirebilir mi?" diye sor."""
        g = self.game
        c = g.combat
        if c is None or not c.finish_pending:
            return
        for p in list(c.finish_pending):
            if p.is_ai or (self.online and g.players.index(p) != self.my_index):
                continue
            key = (c.finish_round, g.players.index(p))
            if key in self.asked_finish:
                continue
            self.asked_finish.add(key)
            core.app.after(0, lambda key=key: self._ask_finish(key))

    def _finish_asked(self, key):
        """(tur, oyuncu sırası) sorusu hâlâ geçerliyse o oyuncunun güncel nesnesi, değilse None."""
        c = self.game.combat
        p = self._player_at(key[1])
        if c is None or not c.finish_pending or p not in c.finish_pending or c.finish_round != key[0]:
            return None
        return p

    def _ask_finish(self, key):
        g = self.game
        p = self._finish_asked(key)
        if p is None:
            return                                     # soru çoktan kapandı
        c = g.combat
        state = T("kazanıyor", "winning") if g.player_winning() else T("kaybediyor", "losing")
        t0 = time.monotonic()
        yes = self._modal(dialogs.ask,
                          T(f"{p.name}!\n\n{c.fighter.name} savaşı bitirmek istiyor.\n"
                            f"Oyuncu gücü {g.player_power()} – canavar gücü {g.monsters_power()} ({state}).\n\n"
                            f"Önce canavarı güçlendirmek ya da lanet oynamak istersen 'Bekle'yi seç, "
                            f"kartını oyna, sonra 'Bitirebilir'e bas.",
                            f"{p.name}!\n\n{c.fighter.name} wants to resolve the combat.\n"
                            f"Player strength {g.player_power()} – monster strength {g.monsters_power()} ({state}).\n\n"
                            f"To boost the monster or play a curse first, choose 'Wait', "
                            f"play your card, then press 'Go Ahead'."),
                          T("Bitirebilir miyim?", "May I finish?"), dialogs.QUESTION,
                          T("✔ Bitirebilir", "✔ Go Ahead"), T("✋ Bekle", "✋ Wait"))
        # Katılan oyuncuda ağdan gelen her durum savaşı ve oyuncuları yeniler: eski nesnelerle karşılaştırma.
        if not g.is_mirror and g.combat is not c:
            return
        p, c = self._finish_asked(key), g.combat
        if p is None:
            return
        if not g.is_mirror and c.fighter.is_ai and c.waiting_humans:
            c.waiting_since += time.monotonic() - t0       # soru açıkken bekleme süresi işlemesin
        if not g.is_mirror and not c.fighter.is_ai:
            c.finish_since += time.monotonic() - t0
        i = key[1]
        if yes:
            if self.mode == "local":                       # yerelde cevap, sorulan oyuncunun adına verilir
                err = protocol.execute(g, p, {"A": "allowFinish"})
                self.after_change()
                if err:
                    self.warn(err)
            else:
                self.do({"A": "allowFinish"})
        elif not self.online and self.viewer_index != i:   # aynı bilgisayarda: bekleyen oyuncunun kartlarını göster
            self.viewer_index = self.front_index = i
            self.selected.clear()
            self.snap_next = True
            self.refresh_all()

    # --- kartlara tıklama

    def _toggle(self, card):
        if card in self.selected:
            self.selected.discard(card)
        else:
            self.selected.add(card)
        self._mark_selection()
        self.refresh_buttons()

    def _hand_click(self, sprite, double):
        v = self.viewer
        if v is None or v.is_ai:
            return
        if double:
            self.selected.discard(sprite.card)
            self.play_card(sprite.card)
        else:
            self._toggle(sprite.card)

    def _front_click(self, sprite, double):
        p = self.front_player
        if p is None or p is not self.viewer or p.is_ai or sprite.card not in p.carried:
            return
        if double:
            self.selected.discard(sprite.card)
            self.do({"A": "equip", "Card": sprite.card.id})
        else:
            self._toggle(sprite.card)

    def _monster_click(self, sprite, double):
        c = self.game.combat
        if c is None:
            return
        for i, m in enumerate(c.monsters):
            if m.card.id == sprite.card.id:
                self.target_monster_index = -1 if self.target_monster_index == i else i
                self._mark_selection()
                return

    def _cycle_viewer(self, step):
        if len(self.humans) < 2:
            return
        v = self.viewer
        i = self.humans.index(v) if v in self.humans else 0
        self.viewer_index = self.game.players.index(self.humans[(i + step) % len(self.humans)])
        self.front_index = self.viewer_index
        self.selected.clear()
        self.snap_next = True
        self.refresh_all()

    # =================================================================== AYARLAR / DİL

    def on_language_changed(self):
        """Dil değişti: düğmeler yeni dille yeniden kurulur, günlük yeniden yazılır, oyun kaldığı yerden sürer."""
        self.title = T("Zindan Avcıları — Kart Oyunu", "Dungeon Hunters — Card Game") + (
            T(f" — Oda {self.session.code}", f" — Room {self.session.code}") if self.online else "")
        self.build_ui()
        self.log.clear()
        for line in self.log_lines:
            self.write_log(line)
        self.log.at_bottom = True
        self.refresh_all()

    # =================================================================== DURUMU YENİLE

    def refresh_all(self):
        g = self.game
        if not g.players:
            return
        self.check_cinema()
        cur = g.current
        if g.current_index != self.last_current_index:
            self.last_current_index = g.current_index
            if not self.online and not cur.is_ai:   # tek bilgisayarda sırası gelen insanın kartlarını göster
                if self.viewer_index != g.current_index:
                    self.snap_next = True
                self.viewer_index = g.current_index
                self.front_index = self.viewer_index
            if cur is self.viewer and not cur.is_ai:
                text = T("⚔ Senin sıran!", "⚔ Your turn!") if len(self.humans) < 2 else T(f"⚔ Sıra sende, {cur.name}!", f"⚔ Your turn, {cur.name}!")
            else:
                text = T(f"{cur.name} sırası", f"{cur.name}'s turn")
            self.banner = (text, core.app.now)
            self.selected.clear()
        if self.viewer_index < 0 and not self.online:
            self.viewer_index = next((i for i, p in enumerate(g.players) if not p.is_ai), -1)
        v = self.viewer
        if v:
            # kartlar kimlikle karşılaştırılır (katılanda her durum yeni kart nesneleri getirir)
            self.selected = {c for c in v.hand + v.carried if c in self.selected}

        self.refresh_players()
        self.refresh_center()
        self.refresh_cards()
        self.refresh_buttons()
        self.check_help_request()
        self.check_finish_request()

    def check_cinema(self):
        """Yeni bir kapı kartı açıldıysa (ya da bela arandıysa) sahnesini başlatır."""
        g = self.game
        card = g.last_drawn
        cid = card.id if card is not None else None
        first = self.seen_drawn is _UNSEEN
        new = not first and cid is not None and cid != self.seen_drawn
        trouble = cid in self.prev_cur_hand
        self.seen_drawn = cid
        self.prev_cur_hand = {c.id for c in g.current.hand}
        if not new or g.phase == Phase.GAME_OVER:
            return
        mode = prefs.data.get("door_anim", "all")
        actor = g.current
        mine = not actor.is_ai and (not self.online or actor is self.viewer)
        if mode == "off" or (mode == "mine" and not mine):
            return
        speed = 1.0 if mine else 1.35
        if self.ai_speed <= 350 and not mine:
            speed *= 1.4
        self.cinema = Cinematic(card, actor.name, trouble, speed)
        self.cinema.started = time.monotonic()

    def _cinema_done(self):
        c, self.cinema = self.cinema, None
        g = self.game
        # müdahale beklemesi sahne sırasında da saydıysa, sahnenin süresi kadar uzatılır
        if g.combat is not None and g.combat.waiting_humans and not g.is_mirror and g.combat.waiting_since <= c.started + 0.5:
            g.combat.waiting_since += time.monotonic() - c.started

    def _float(self, i, amount, text=None):
        """Oyuncu kutusundan yükselen yazı. Kısa sürede gelen seviye değişiklikleri tek yazıda toplanır."""
        for f in self.floaters:
            if f[0] == i and f[4] is not None and text is None and core.app.now - f[3] < 1.2 and (f[4] > 0) == (amount > 0):
                f[4] += amount
                f[1] = (f"+{f[4]} " if f[4] > 0 else f"{f[4]} ") + T("Seviye", "Level")
                f[3] = core.app.now
                return
        self.floaters = [f for f in self.floaters if f[0] != i]
        label = text or ((f"+{amount} " if amount > 0 else f"{amount} ") + T("Seviye", "Level"))
        self.floaters.append([i, label, th.WIN if amount > 0 else th.LOSE, core.app.now, None if text else amount])

    def refresh_players(self):
        for i, p in enumerate(self.game.players):
            key = (i, p.name)
            old = self.prev_levels.get(key)
            if old is not None and p.level != old:
                self._float(i, p.level - old)
            if p.dead and not self.prev_dead.get(key, False):
                self._float(i, -1, "☠ " + T("Öldü!", "Died!"))
            self.prev_levels[key] = p.level
            self.prev_dead[key] = p.dead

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
        c = g.combat
        if c is not None:
            pp, mp = g.player_power(), g.monsters_power()
            self.power = (pp, mp, g.player_winning(), c.auto_escape)
        else:
            self.power = None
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
            self.info_text = info

    def combat_info(self):
        """Savaş bilgisi her karede hesaplanır (bekleme süresi geri sayar)."""
        g = self.game
        c = g.combat
        info = T(f"⚔ SAVAŞ: {c.fighter.name}", f"⚔ COMBAT: {c.fighter.name}")
        if c.helper:
            info += T(f" + {c.helper.name} (yardımcı, {c.helper_share} hazine)", f" + {c.helper.name} (helper, {c.helper_share} treasure)")
        if g.pending_help:
            info += T(f"   — {g.pending_help.helper.name} cevabı bekleniyor", f"   — waiting for {g.pending_help.helper.name} to answer")
        if c.finish_pending:
            left = c.mirror_finish_left if g.is_mirror else \
                (0 if c.fighter.is_ai else max(1, FINISH_WAIT - int(time.monotonic() - c.finish_since)))
            names = ", ".join(o.name for o in c.finish_pending)
            info += T(f"   — onay bekleniyor: {names}", f"   — waiting for: {names}") + (T(f" ({left} sn)", f" ({left}s)") if left else "")
            if c.fighter.is_ai and c.waiting_humans and self._wait_left():
                info += T(f" · {self._wait_left()} sn", f" · {self._wait_left()}s")
        elif c.waiting_humans:
            left = self._wait_left()
            info += T("   — müdahale bekleniyor", "   — waiting for interference") + (f" ({left} sn)" if left and not lang.is_en() else f" ({left}s)" if left else "")
        return info

    def _sprite(self, card, deck_spawn=True, key=None):
        key = key if key is not None else card.id
        s = self.sprites.get(key)
        if s is None:
            spawn = self.deck_pos.get(card.deck, (self.W // 2, self.H // 2)) if hasattr(self, "deck_pos") else (0, 0)
            s = CardSprite(card, (spawn[0] - CARD_W // 2, spawn[1] - CARD_H // 2))
            s.appear = 0.0
            s.snap = self.snap_next or not deck_spawn
            self.sprites[key] = s
        else:
            s.card = card
            s.snap = False
        return s

    def refresh_cards(self):
        """Kart dizilerini oyunun durumuna göre yeniden kurar (aynı kart aynı nesneyle kalır, kayarak yer değiştirir)."""
        if not hasattr(self, "deck_pos"):
            self.layout()
        g = self.game
        used = set()

        def card(row_entries, c, interactive=False, dimmed=False, deck_spawn=True, key=None):
            s = self._sprite(c, deck_spawn, key)
            s.interactive = interactive
            s.dimmed = dimmed
            used.add(key if key is not None else c.id)
            row_entries.append(("card", s))
            return s

        # savaş alanı
        mon = []
        c = g.combat
        if c is not None:
            for i, m in enumerate(c.monsters):
                card(mon, m.card, interactive=True)
                for e in m.enhancers:
                    card(mon, e)
                easy = T("\nseviye vermez", "\nno level") if g.is_easy_prey(m, c.fighter) else ""
                mon.append(("label", T(f"= {g.monster_power(m)}\nhazine {m.treasure_count}", f"= {g.monster_power(m)}\ntreasure {m.treasure_count}") + easy,
                            th.GOLD_BRIGHT, th.serif(17, True)))
            for u in c.used_cards:
                card(mon, u)
        elif g.last_drawn is not None:
            mon.append(("label", T("Son açılan kart:", "Last card revealed:"), th.TEXT_DIM, th.serif(14, italic=True)))
            card(mon, g.last_drawn, key=("son", g.last_drawn.id))   # aynı kart elde de görünebilir: ayrı kopya
        self.monsters.entries = mon

        # el
        hand = []
        v = self.viewer
        if v is None:
            hand.append(("label", T("İzleyicisin — masada senin adına oynayan yok.", "You're watching — nobody at the table plays for you.") if self.online
                         else T("Bu oyunda insan oyuncu yok — bilgisayarları izliyorsun.", "No human players in this game — you're watching the computers."),
                         th.TEXT, th.body(14)))
        else:
            for x in v.hand:
                card(hand, x, interactive=not v.is_ai)
            if not v.hand:
                hand.append(("label", T("Elinde kart yok.", "Your hand is empty."), th.TEXT_DIM, th.body(14)))
        self.hand.entries = hand

        # önündeki kartlar
        front = []
        p = self.front_player
        if p is not None:
            mine = p is self.viewer and not p.is_ai
            if p.race_card:
                card(front, p.race_card)
            if p.class_card:
                card(front, p.class_card)
            for item in p.carried:
                card(front, item, interactive=mine, dimmed=item not in p.equipped)
            if not p.race_card and not p.class_card and not p.carried:
                front.append(("label", T("Önünde kart yok (İnsan, sınıfsız, eşyasız).", "Nothing on the table (Human, no class, no items)."),
                              th.TEXT_DIM, th.body(14)))
        self.front.entries = front

        # masadan kalkan kartlar solarak kaybolur
        for cid in list(self.sprites):
            if cid not in used:
                s = self.sprites.pop(cid)
                if s.appear > 0.5 and not self.snap_next:
                    s.fade = 1.0
                    self.ghosts.append(s)
        self.snap_next = False
        self._mark_selection()

    def _mark_selection(self):
        for s in self.hand.sprites + self.front.sprites:
            s.selected = s.card in self.selected
        c = self.game.combat
        for s in self.monsters.sprites:
            s.selected = False
            s.target_mark = c is not None and 0 <= self.target_monster_index < len(c.monsters) and \
                c.monsters[self.target_monster_index].card.id == s.card.id

    def refresh_buttons(self):
        g = self.game
        v = self.viewer
        over = g.phase == Phase.GAME_OVER
        can_act = not over and v is not None and not v.is_ai
        my_turn = can_act and v is g.current
        c = g.combat
        sel_hand, sel_all = len(self.selected_hand()), len(self.selected_all())

        self.b_kick.enabled = my_turn and g.phase == Phase.TURN_START
        self.b_trouble.enabled = my_turn and g.phase == Phase.AFTER_DOOR and any(x.kind == CardKind.MONSTER for x in v.hand)
        self.b_loot.enabled = my_turn and g.phase == Phase.AFTER_DOOR
        self.b_end.enabled = my_turn and g.phase == Phase.TURN_END
        self.b_play.enabled = can_act and sel_hand == 1
        self.b_sell.enabled = my_turn and c is None and sel_all > 0
        self.b_donate.enabled = my_turn and c is None and sel_hand > 0
        self.b_ability.enabled = can_act and c is not None and v in c.fighters and sel_all == 1 \
            and v.char_class in (CharClass.BARBAR, CharClass.SIHIRBAZ)
        self.b_help.enabled = can_act and c is not None and c.fighter is v and c.helper is None and g.pending_help is None
        asked = c is not None and bool(c.finish_pending)
        if asked and v in c.finish_pending:                       # bana soruluyor: "Bitirebilir"
            self.b_resolve.text = T("✔ Bitirebilir", "✔ Go Ahead")
            self.b_resolve.enabled = can_act
        elif asked:                                               # cevaplar bekleniyor
            self.b_resolve.text = T("⏳ Onay bekleniyor", "⏳ Waiting…")
            self.b_resolve.enabled = False
        else:
            self.b_resolve.text = T("⚔ Savaşı Bitir", "⚔ Resolve Combat")
            self.b_resolve.enabled = can_act and c is not None and g.pending_help is None and \
                ((not c.fighter.is_ai and c.fighter is v) or (c.fighter.is_ai and c.waiting_humans))
        self.b_resolve.pulse = asked and self.b_resolve.enabled
        for b in self.combat_buttons:
            b.visible = c is not None
        too_many = self.b_end.enabled and len(g.current.hand) > g.current.hand_limit
        self.b_end.accent = th.BLOOD if too_many else th.ACCENT_TURN
        self.b_end.pulse = self.b_end.enabled and not too_many
        self.b_kick.pulse = self.b_kick.enabled
        many = len(self.humans) > 1 and not self.online
        self.b_prev.visible = self.b_next.visible = many

    # =================================================================== OLAYLAR

    def handle(self, e):
        if not self.game or not self.game.players:
            return
        self.layout()
        if self.cinema is not None:
            if e.type == pygame.MOUSEBUTTONDOWN or (e.type == pygame.KEYDOWN and e.key in (pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_RETURN)):
                self.cinema.skip()
            return
        if dispatch(self.widgets, e):
            if e.type != pygame.MOUSEMOTION:
                return
        for row in (self.hand, self.front, self.monsters):
            if row.handle(e) and e.type != pygame.MOUSEMOTION:
                return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(self.box_rects):
                if r.collidepoint(e.pos) and i < len(self.game.players):
                    last_i, t0 = getattr(self, "_box_click", (-1, 0.0))
                    self._box_click = (i, core.app.now)
                    if last_i == i and core.app.now - t0 < 0.4:      # çift tık: karakter penceresi
                        self._box_click = (-1, 0.0)
                        self.open_character(i)
                        return
                    self._show_front(i)
                    return

    def update(self, dt):
        if not self.game or not self.game.players:
            return
        self.layout()
        for w in self.widgets:
            if w.visible:
                w.update(dt)
        for row in (self.monsters, self.hand, self.front):
            row.layout()
            for s in row.sprites:
                if getattr(s, "snap", False):
                    s.x, s.y = s.tx, s.ty
                    s.snap = False
            row.update(dt)
        for s in self.ghosts:
            s.fade -= dt * 3
            s.y -= dt * 40
        self.ghosts = [s for s in self.ghosts if s.fade > 0]
        self.dice.update(dt)
        if self.power:
            self.power_shown[0] = approach(self.power_shown[0], self.power[0], dt, 6)
            self.power_shown[1] = approach(self.power_shown[1], self.power[1], dt, 6)
        self.floaters = [f for f in self.floaters if core.app.now - f[3] < 2.2]
        if self.cinema is not None:
            self.cinema.update(dt)
            if self.cinema.done:
                self._cinema_done()

    # =================================================================== ÇİZİM

    def draw(self, surf):
        if not self.game or not self.game.players:
            return
        self.layout()
        W, H = self.W, self.H
        g = self.game
        bg = assets.image("masa-duvar")
        if bg is not None:
            surf.blit(draw.cover(bg, W, H), (0, 0))
        for name, pos in (("masa-sol-ust", (0, 0)), ("masa-sag-ust", (W - 340, 0))):
            img = assets.image(name)
            if img is not None:
                surf.blit(img, pos)
        surf.blit(draw.vignette(W, H, 140), (0, 0))

        # üst satır
        text, color = self.room_text()
        draw.blit_text(surf, text, th.body(13), color, self.room_pos, "midleft", shadow=(0, 0, 0))
        dungeon = f"{GameSettings.icon(g.settings.difficulty)} {g.settings.name()} · " + T(f"Hedef {g.win_level}. seviye", f"Goal: level {g.win_level}")
        draw.blit_text(surf, dungeon, th.serif(15, True), th.GOLD_BRIGHT, (W - 14, 23), "midright", shadow=(0, 0, 0))

        self.draw_players(surf)

        # sol sütun başlıkları
        f = th.serif(14, True)
        draw.ornate_header(surf, T("SIRA HAMLELERİ", "TURN ACTIONS"), f, self.left_rect.x, self.turn_head_y, self.left_rect.w)
        draw.ornate_header(surf, T("KART HAMLELERİ", "CARD ACTIONS"), f, self.left_rect.x, self.card_head_y, self.left_rect.w)

        self.draw_center(surf)

        # günlük
        draw.ornate_header(surf, T("📜 Oyun Günlüğü", "📜 Game Log"), th.serif(15, True), self.log_rect.x, self.log_rect.y, self.log_rect.w)

        # alt paneller
        self.draw_panel(surf, self.hand_rect, self.hand)
        self.draw_panel(surf, self.front_rect, self.front)
        hf = th.serif(15, True)
        draw.blit_text(surf, self._hand_title(), hf, th.GOLD, (self.hand_rect.x + 6, self.hand_rect.y + 4), shadow=(0, 0, 0))
        hx = self.hand_rect.x + 16 + hf.measure(self._hand_title())
        if self.b_prev.visible:
            v = self.viewer
            draw.blit_text(surf, v.name if v else "-", th.body(14, True), th.GOLD_BRIGHT, (hx + 30, self.hand_rect.y + 14), "midleft", shadow=(0, 0, 0))
            hx = self.b_next.rect.right + 10
        draw.blit_text(surf, T("(tek tık: seç · çift tık: oyna)", "(click: select · double-click: play)"), th.body(12), th.TEXT_DIM,
                       (hx, self.hand_rect.y + 14), "midleft", shadow=(0, 0, 0))
        p = self.front_player
        if p is not None:
            mine = p is self.viewer and not p.is_ai
            draw.blit_text(surf, T(f"🛡 {p.name} — önündeki kartlar", f"🛡 {p.name} — table"), hf, th.GOLD,
                           (self.front_rect.x + 6, self.front_rect.y + 4), shadow=(0, 0, 0))
            draw.blit_text(surf, T("(çift tık: kuşan/çıkar)", "(double-click: equip/unequip)") if mine else T("(sadece görüntüleme)", "(view only)"),
                           th.body(12), th.TEXT_DIM, (self.front_rect.right - 8, self.front_rect.y + 14), "midright", shadow=(0, 0, 0))
            big = "∞" if p.max_big > 9 else str(p.max_big)
            stats = T(f"Seviye {p.level}/{g.win_level} · 💰 Kese {p.gold} altın · Güç {p.base_strength} (eşya +{p.gear_bonus}) · Kaçma +{p.flee_bonus_total} · Büyük eşya {p.big_count}/{big}",
                      f"Level {p.level}/{g.win_level} · 💰 Purse {p.gold} gold · Strength {p.base_strength} (gear +{p.gear_bonus}) · Escape +{p.flee_bonus_total} · Big items {p.big_count}/{big}")
            if p.next_combat_penalty > 0:
                stats += T(f" · Lanet -{p.next_combat_penalty}", f" · Curse -{p.next_combat_penalty}")
            draw.blit_text(surf, stats, th.body(12), th.TEXT, (self.front_rect.x + 8, self.front_rect.y + 36), "midleft", shadow=(0, 0, 0))
        self.hand.draw_cards(surf)
        self.front.draw_cards(surf)

        for s in self.ghosts:
            img = face(s.card, s.dimmed).copy()
            img.set_alpha(int(255 * max(0.0, s.fade)))
            surf.blit(img, (int(s.x), int(s.y)))

        for w in self.widgets:
            if w.visible:
                w.draw(surf)
        self.draw_banner(surf)
        if self.cinema is not None:
            self.cinema.draw(surf, W, H)

    def _hand_title(self):
        if self.online:
            return T("🂠 Elindeki kartlar", "🂠 Your hand")
        if len(self.humans) > 1:
            return T("🂠 Kartları gösterilen:", "🂠 Showing cards of:")
        return T("🂠 Elindeki kartlar", "🂠 Your hand")

    def _viewer_name_w(self):
        v = self.viewer if self.game else None
        return th.body(14, True).measure(v.name if v else "-") + 8

    def draw_panel(self, surf, r, row):
        surf.blit(draw.soft_shadow(r.w, r.h, 8, 8, 120), (r.x - 8, r.y - 4))
        tex = assets.image(row.texture) if row.texture else None
        if tex is not None:
            img = draw.cover(tex, r.w, r.h)
            surf.blit(img, r.topleft)
            m = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.rect(m, (0, 0, 0, 60), m.get_rect(), border_radius=8)
            surf.blit(m, r.topleft)
        else:
            draw.rrect(surf, th.PANEL, r, 8)
        draw.rrect(surf, th.GOLD_DARK, r, 8, 1)

    def draw_players(self, surf):
        g = self.game
        front = self.front_player
        for i, p in enumerate(g.players):
            if i >= len(self.box_rects):
                break
            r = self.box_rects[i]
            current = i == g.current_index
            viewed = p is front
            dead = p.dead
            hover = r.collidepoint(core.app.mouse) and not core.app.modals
            if hover:
                core.app.hand_cursor = True
            if current and not dead:
                pulse = 0.55 + 0.45 * math.sin(core.app.now * 3.2)
                surf.blit(draw.glow_rect(r.w, r.h, 10, th.TORCH, 14, int(110 + 120 * pulse)), (r.x - 14, r.y - 14))
            surf.blit(draw.soft_shadow(r.w, r.h, 9, 8, 140), (r.x - 8, r.y - 4))
            face_top = th.DEAD_STONE if dead else th.rgb("#43382A") if current else th.rgb("#352E25") if hover else th.rgb("#2E2820")
            surf.blit(draw.gradient(r.w, r.h, face_top, th.darken(face_top, 0.45), 9), r.topleft)
            border = th.TEXT_DISABLED if dead else th.GOLD_BRIGHT if current else th.GOLD if viewed else th.GOLD_DARK
            draw.rrect(surf, border, r, 9, 3 if current else 2 if viewed else 1)
            for rx, ry in ((r.x + 8, r.y + 8), (r.right - 9, r.y + 8), (r.x + 8, r.bottom - 9), (r.right - 9, r.bottom - 9)):
                pygame.draw.circle(surf, th.TEXT_DIM if dead else th.GOLD, (rx, ry), 2)

            # seviye madalyonu
            mx, my = r.right - 34, r.y + 34
            pygame.draw.circle(surf, th.TEXT_DIM if dead else th.GOLD, (mx, my), 24)
            pygame.draw.circle(surf, th.darken(th.GOLD_DARK, 0.4), (mx, my), 24, 1)
            pygame.draw.circle(surf, th.DEAD_STONE if dead else th.GOLD_BRIGHT, (mx, my), 20)
            pygame.draw.circle(surf, th.GOLD_DARK, (mx, my), 20, 1)
            draw.blit_text(surf, str(p.level), th.serif(24, True), th.INK, (mx, my), "center")
            draw.blit_text(surf, T("Seviye", "Level"), th.body(10), th.TEXT_DIM, (mx, my + 33), "center")

            name = ("☠ " if dead else "") + p.name + ("  🤖" if p.is_ai else "")
            color = th.TEXT_DIM if dead else th.GOLD_BRIGHT if current else th.TEXT
            x0 = r.x + 12
            clip = surf.get_clip()
            surf.set_clip(pygame.Rect(r.x, r.y, r.w - 64, r.h))
            draw.blit_text(surf, name, th.serif(15, True), color, (x0, r.y + 7), shadow=(0, 0, 0))
            race = p.race_card.title if p.race_card else race_name(Race.NONE)
            cls = p.class_card.title if p.class_card else class_name(CharClass.NONE)
            draw.blit_text(surf, f"{race} · {cls}", th.body(12), th.TEXT_DIM, (x0, r.y + 31))
            tc = th.TEXT_DIM if dead else th.TEXT
            draw.blit_text(surf, T(f"⚔ Güç: {p.base_strength}   🏃 +{p.flee_bonus_total}", f"⚔ Str: {p.base_strength}   🏃 +{p.flee_bonus_total}"),
                           th.body(12), tc, (x0, r.y + 50))
            draw.blit_text(surf, T(f"🂠 El: {len(p.hand)}   🛡 Eşya: {len(p.carried)}", f"🂠 Hand: {len(p.hand)}   🛡 Items: {len(p.carried)}"),
                           th.body(12), tc, (x0, r.y + 69))
            surf.set_clip(clip)
            if p.next_combat_penalty > 0:
                draw.blit_text(surf, T(f"Lanet -{p.next_combat_penalty}", f"Curse -{p.next_combat_penalty}"), th.body(10, True), th.CURSE,
                               (r.right - 34, r.bottom - 9), "center")
        # yükselen yazılar
        for i, text, color, t0, _ in self.floaters:
            if i >= len(self.box_rects):
                continue
            k = (core.app.now - t0) / 2.2
            r = self.box_rects[i]
            alpha = int(255 * (1 - max(0.0, k - 0.6) / 0.4))
            draw.blit_text(surf, text, th.serif(20, True), color, (r.centerx, int(r.y + 40 - 46 * k)), "center", shadow=(0, 0, 0), alpha=alpha)

    def draw_center(self, surf):
        g = self.game
        c = self.center_rect
        if g.combat is not None:
            draw.blit_text(surf, self.combat_info(), th.serif(17, True), th.TEXT, self.info_pos, shadow=(0, 0, 0))
            self.draw_power(surf)
        else:
            draw.blit_text(surf, self.info_text, th.serif(17, True), th.TEXT, self.info_pos, shadow=(0, 0, 0))
        r = self.monsters.rect
        surf.blit(draw.soft_shadow(r.w, r.h, 10, 10, 150), (r.x - 10, r.y - 5))
        tex = assets.image("masa-zemin")
        if tex is not None:
            surf.blit(draw.cover(tex, r.w, r.h), r.topleft)
        draw.rrect(surf, th.GOLD_DARK if g.combat is None else th.mix(th.GOLD_DARK, th.BLOOD, 0.5 + 0.5 * math.sin(core.app.now * 2.5)), r, 6, 2)
        self.monsters.draw_cards(surf)

        # desteler
        for deck, (x, y) in self.deck_pos.items():
            n = g.door_count if deck == DeckType.DOOR else g.treasure_count
            self.draw_deck(surf, x, y, deck, n)
        cy = self.deck_pos[DeckType.DOOR][1]
        x = self.dice_text_right
        if self.dice_text:
            line1, line2, esc = self.dice_text
            f = th.serif(14, True)
            draw.blit_text(surf, line1, f, th.TEXT, (x, cy - 10), "midright", shadow=(0, 0, 0))
            if self.dice.t >= 0.9:
                draw.blit_text(surf, line2, f, th.WIN if esc else th.LOSE, (x, cy + 10), "midright", shadow=(0, 0, 0))
            x -= max(f.measure(line1), f.measure(line2)) + 14
        self.dice.draw(surf, x - 26, cy)

    def draw_deck(self, surf, cx, cy, deck, n):
        w, h = 40, 56
        door = deck == DeckType.DOOR
        base = th.rgb("#5E3A22") if door else th.rgb("#6E5210")
        for k in range(min(3, max(0, (n + 9) // 10)), 0, -1):
            draw.rrect(surf, th.darken(base, 0.5), (cx - w // 2 + k * 2, cy - h // 2 - k * 2 + 4, w, h), 5)
        r = pygame.Rect(cx - w // 2, cy - h // 2 + 4, w, h)
        surf.blit(draw.soft_shadow(w, h, 5, 5, 120), (r.x - 5, r.y - 2))
        surf.blit(draw.gradient(w, h, th.lighten(base, 0.15), th.darken(base, 0.4), 5), r.topleft)
        draw.rrect(surf, th.GOLD if n else th.TEXT_DISABLED, r, 5, 1)
        draw.blit_text(surf, "🚪" if door else "💰", th.body(16), th.TEXT, (r.centerx, r.centery - 6), "center")
        draw.blit_text(surf, str(n), th.body(12, True), th.GOLD_BRIGHT, (r.centerx, r.bottom - 10), "center", shadow=(0, 0, 0))
        tip = T(f"Kapı destesi: {n} kart", f"Door deck: {n} cards") if door else T(f"Hazine destesi: {n} kart", f"Treasure deck: {n} cards")
        if r.collidepoint(core.app.mouse) and not core.app.modals:
            core.app.show_tooltip(("deck", deck), lambda: tip, r)

    def draw_power(self, surf):
        pp, mp, win, auto = self.power
        r = self.power_rect
        sp, sm = self.power_shown
        total = max(1.0, sp + sm)
        mid = r.x + int(r.w * sp / total)
        bar = pygame.Rect(r.x, r.y + 4, r.w, 22)
        draw.rrect(surf, th.MORTAR, bar.inflate(4, 4), 6)
        if mid - bar.x > 2:
            surf.blit(draw.gradient(mid - bar.x, bar.h, th.lighten(th.WIN, 0.1), th.darken(th.WIN, 0.45), 5), bar.topleft)
        if bar.right - mid > 2:
            surf.blit(draw.gradient(bar.right - mid, bar.h, th.lighten(th.LOSE, 0.05), th.darken(th.BLOOD, 0.3), 5), (mid, bar.y))
        pygame.draw.line(surf, th.GOLD_BRIGHT, (mid, bar.y - 3), (mid, bar.bottom + 2), 2)
        draw.rrect(surf, th.GOLD_DARK, bar.inflate(4, 4), 6, 1)
        f = th.serif(15, True)
        draw.blit_text(surf, T(f"⚔ Oyuncular {pp}", f"⚔ Players {pp}"), f, th.TEXT, (bar.x + 10, bar.centery), "midleft", shadow=(0, 0, 0))
        draw.blit_text(surf, T(f"Canavarlar {mp} 👹", f"Monsters {mp} 👹"), f, th.TEXT, (bar.right - 10, bar.centery), "midright", shadow=(0, 0, 0))
        verdict = (T("KAZANIYOR", "WINNING") if win else T("KAYBEDİYOR", "LOSING")) + (T(" · otomatik kaçış", " · automatic escape") if auto else "")
        vf = th.serif(15, True)
        pill = pygame.Rect(0, 0, vf.measure(verdict) + 28, bar.h + 6)
        pill.center = bar.center
        draw.rrect(surf, (*th.MORTAR, 225), pill, pill.h // 2)
        draw.rrect(surf, th.WIN if win else th.LOSE, pill, pill.h // 2, 1)
        draw.blit_text(surf, verdict, vf, th.WIN if win else th.LOSE, pill.center, "center")

    def draw_banner(self, surf):
        if not self.banner:
            return
        text, t0 = self.banner
        k = core.app.now - t0
        if k > 1.6:
            self.banner = None
            return
        alpha = min(1.0, k / 0.2) * (1 - max(0.0, k - 1.2) / 0.4)
        c = self.monsters.rect
        f = th.serif(30, True)
        w = f.measure(text) + 80
        y = c.centery - 30 + int(10 * (1 - min(1.0, k / 0.25)))
        band = pygame.Surface((w, 60), pygame.SRCALPHA)
        band.blit(draw.gradient(w, 60, th.rgb("#2A1E12"), th.rgb("#120D08"), 10), (0, 0))
        pygame.draw.rect(band, th.GOLD, band.get_rect(), 2, border_radius=10)
        draw.blit_text(band, text, f, th.GOLD_BRIGHT, (w // 2, 30), "center", shadow=(0, 0, 0))
        band.set_alpha(int(230 * max(0.0, alpha)))
        surf.blit(band, (c.centerx - w // 2, y))
