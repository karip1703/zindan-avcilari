"""Temalı iletişim pencereleri: mesaj, soru, listeden seçim, yardım isteği, kurallar, yeni oyun."""

import tkinter as tk

from ..lang import T, is_en, pick as pick_lang
from ..models import Difficulty, GameSettings
from . import theme as th
from .widgets import DButton, header

INFO, QUESTION, WARNING, ERROR, VICTORY = "info", "question", "warning", "error", "victory"
_ICONS = {INFO: ("📜", th.GOLD_BRIGHT), QUESTION: ("❓", th.GOLD_BRIGHT), WARNING: ("⚠", th.TORCH),
          ERROR: ("✖", th.LOSE), VICTORY: ("🏆", th.GOLD_BRIGHT)}


class Dialog(tk.Toplevel):
    """Tüm iletişim pencerelerinin ortak temeli: ana pencerenin ortasında açılır, kapanana kadar bekler."""

    def __init__(self, parent, title):
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.configure(bg=th.STONE)
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.result = None
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda e: self.cancel())

    def run(self):
        """Pencereyi gösterir ve kapanana kadar bekler; sonucu döndürür."""
        self.update_idletasks()
        top = self.master.winfo_toplevel()
        x = top.winfo_rootx() + (top.winfo_width() - self.winfo_reqwidth()) // 2
        y = top.winfo_rooty() + (top.winfo_height() - self.winfo_reqheight()) // 2
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.deiconify()
        self.grab_set()
        self.focus_set()
        self.wait_window()
        return self.result

    def finish(self, result):
        self.result = result
        self.destroy()

    def cancel(self):
        self.finish(None)


def message(parent, text, title=None, kind=INFO, yes=None, no=None):
    """Mesaj kutusu. no verilirse iki düğmeli soru olur ve True/False döner."""
    d = Dialog(parent, title or T("Zindan Avcıları", "Dungeon Hunters"))
    icon, color = _ICONS.get(kind, _ICONS[INFO])
    body = tk.Frame(d, bg=th.STONE, padx=18, pady=14)
    body.pack(fill="both")
    tk.Label(body, text=icon, bg=th.STONE, fg=color, font=th.body(26)).pack(side="left", anchor="n", padx=(0, 14))
    tk.Label(body, text=pick_lang(text), bg=th.STONE, fg=th.TEXT, font=th.body(10), justify="left",
             wraplength=420).pack(side="left", fill="both")
    row = tk.Frame(d, bg=th.STONE, pady=10)
    row.pack(fill="x", padx=14)
    if no is not None:
        DButton(row, no, th.ACCENT_DANGER, command=lambda: d.finish(False), width=110, height=34).pack(side="right", padx=4)
    ok = DButton(row, yes or T("Tamam", "OK"), th.ACCENT_PLAY, command=lambda: d.finish(True), width=110, height=34)
    ok.pack(side="right", padx=4)
    d.bind("<Return>", lambda e: d.finish(True))
    ok.focus_set()
    return bool(d.run())


def ask(parent, text, title, kind=QUESTION, yes=None, no=None):
    return message(parent, text, title, kind, yes or T("Evet", "Yes"), no or T("Hayır", "No"))


def pick(parent, title, items, label):
    """Listeden bir öğe seçtirir. İptal edilirse None döner."""
    items = list(items)
    if not items:
        return None
    d = Dialog(parent, title)
    header(d, title).pack(fill="x", padx=10, pady=(10, 4))
    lb = tk.Listbox(d, width=46, height=min(10, max(4, len(items))), bg=th.PARCHMENT_LIGHT, fg=th.INK,
                    font=th.body(10), selectbackground=th.GOLD_DARK, activestyle="none", exportselection=False)
    for it in items:
        lb.insert("end", label(it))
    lb.selection_set(0)
    lb.pack(padx=10, pady=4)

    def ok(_=None):
        sel = lb.curselection()
        d.finish(items[sel[0]] if sel else None)

    lb.bind("<Double-Button-1>", ok)
    d.bind("<Return>", ok)
    row = tk.Frame(d, bg=th.STONE, pady=8)
    row.pack(fill="x", padx=10)
    DButton(row, T("İptal", "Cancel"), th.ACCENT_DANGER, command=d.cancel, width=100, height=34).pack(side="right", padx=4)
    DButton(row, T("Seç", "Select"), th.ACCENT_PLAY, command=ok, width=100, height=34).pack(side="right", padx=4)
    lb.focus_set()
    return d.run()


def ask_help(parent, game):
    """Yardım isteme penceresi. (yardımcı, hazine_sayısı) ya da None döner."""
    c = game.combat
    cands = [p for p in game.players if p is not c.fighter and not p.dead]
    if not cands:
        return None
    treasures = sum(m.treasure_count for m in c.monsters)
    d = Dialog(parent, T("Yardım İste", "Ask for Help"))
    header(d, T("🤝 Kimden yardım istiyorsun?", "🤝 Who do you want help from?")).pack(fill="x", padx=10, pady=(10, 4))
    lb = tk.Listbox(d, width=58, height=6, bg=th.PARCHMENT_LIGHT, fg=th.INK, font=th.body(10),
                    selectbackground=th.GOLD_DARK, activestyle="none", exportselection=False)
    for p in cands:
        race = p.race_card.title if p.race_card else T("İnsan", "Human")
        cls = p.class_card.title if p.class_card else ""
        lb.insert("end", T(f"{p.name}{' (bilgisayar)' if p.is_ai else ''} — Seviye {p.level}, güç {p.base_strength}, {race} {cls}",
                           f"{p.name}{' (computer)' if p.is_ai else ''} — Level {p.level}, strength {p.base_strength}, {race} {cls}"))
    lb.selection_set(0)
    lb.pack(padx=10, pady=4)
    row1 = tk.Frame(d, bg=th.STONE)
    row1.pack(fill="x", padx=10, pady=6)
    tk.Label(row1, text=T(f"Teklif edilecek hazine kartı (toplam {treasures}):", f"Treasure cards to offer (total {treasures}):"),
             bg=th.STONE, fg=th.TEXT, font=th.body(10)).pack(side="left")
    share = tk.Spinbox(row1, from_=0, to=max(0, treasures), width=4, font=th.body(10), state="readonly")
    share.pack(side="left", padx=8)
    share.configure(state="normal")
    share.delete(0, "end")
    share.insert(0, str(min(treasures, max(1, treasures // 2))))
    share.configure(state="readonly")

    def ok():
        sel = lb.curselection()
        d.finish((cands[sel[0]], int(share.get())) if sel else None)

    row = tk.Frame(d, bg=th.STONE, pady=8)
    row.pack(fill="x", padx=10)
    DButton(row, T("Vazgeç", "Cancel"), th.ACCENT_DANGER, command=d.cancel, width=100, height=34).pack(side="right", padx=4)
    DButton(row, T("Teklif Et", "Offer"), th.ACCENT_PLAY, command=ok, width=100, height=34).pack(side="right", padx=4)
    return d.run()


def show_rules(parent):
    d = Dialog(parent, T("Nasıl Oynanır?", "How to Play"))
    d.resizable(True, True)
    header(d, T("📜 Zindanın Kuralları", "📜 Rules of the Dungeon"), font=th.serif(13, "bold")).pack(fill="x", pady=(10, 4))
    frame = tk.Frame(d, bg=th.GOLD_DARK, padx=2, pady=2)
    frame.pack(fill="both", expand=True, padx=12, pady=(0, 8))
    text = tk.Text(frame, width=82, height=32, wrap="word", bg=th.PARCHMENT_LIGHT, fg=th.INK, font=th.body(10),
                   relief="flat", padx=12, pady=10)
    bar = tk.Scrollbar(frame, command=text.yview)
    text.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    text.pack(side="left", fill="both", expand=True)
    text.insert("1.0", RULES_EN if is_en() else RULES_TR)
    text.configure(state="disabled")
    DButton(d, T("Kapat", "Close"), th.ACCENT_TURN, command=d.cancel, width=120, height=34).pack(pady=(0, 10))
    d.run()


# =================================================================== YENİ OYUN

class DungeonPicker(tk.Frame):
    """Zindan zorluğu ve bitiş seviyesi seçimi."""

    def __init__(self, master, bg=th.STONE, read_only=False, on_change=None):
        super().__init__(master, bg=bg)
        self.read_only = read_only
        self.on_change = on_change
        self.difficulty = Difficulty.ORTA
        self.tiles = {}
        row = tk.Frame(self, bg=bg)
        row.pack(fill="x")
        for d in Difficulty:
            b = tk.Label(row, text=f"{GameSettings.icon(d)}\n{GameSettings.short_name(d)}\n"
                                   + T(f"Hedef: {GameSettings.default_win_level(d)}. seviye", f"Goal: level {GameSettings.default_win_level(d)}"),
                         bg=th.PANEL, fg=th.TEXT, font=th.serif(10, "bold"), width=13, pady=6, cursor="hand2",
                         highlightthickness=2, relief="flat")
            b.pack(side="left", expand=True, fill="x", padx=3)
            if not read_only:
                b.bind("<Button-1>", lambda e, d=d: self.select(d, True))
            else:
                b.configure(cursor="arrow")
            self.tiles[d] = b
        lv = tk.Frame(self, bg=bg)
        lv.pack(fill="x", pady=(8, 2))
        tk.Label(lv, text=T("Bitiş seviyesi:", "Winning level:"), bg=bg, fg=th.GOLD, font=th.serif(10, "bold")).pack(side="left")
        self.level = tk.Spinbox(lv, from_=GameSettings.MIN_WIN_LEVEL, to=GameSettings.MAX_WIN_LEVEL, width=4,
                                font=th.body(10), command=self._update_info)
        self.level.pack(side="left", padx=8)
        self.level.bind("<KeyRelease>", lambda e: self._update_info())
        self.info = tk.Label(self, bg=bg, fg=th.TEXT_DIM, font=th.body(9), justify="left", wraplength=370, anchor="w")
        self.info.pack(fill="x", pady=(4, 0))
        self.select(Difficulty.ORTA, True)
        if read_only:     # değer yazıldıktan sonra kilitle (kilitli kutuya yazılamaz)
            self.level.configure(state="disabled")

    def select(self, d, reset_level):
        self.difficulty = d
        for k, b in self.tiles.items():
            on = k == d
            b.configure(bg=th.darken(th.GOLD_DARK, 0.2) if on else th.PANEL,
                        highlightbackground=th.GOLD_BRIGHT if on else th.GOLD_DARK, fg=th.GOLD_BRIGHT if on else th.TEXT)
        if reset_level:
            self.level.delete(0, "end")
            self.level.insert(0, str(GameSettings.default_win_level(d)))
        self._update_info()

    def set_settings(self, s):
        """Odayı kuranın seçtiği zindanı gösterir (bekleme salonunda)."""
        self.level.configure(state="normal")
        self.level.delete(0, "end")
        self.level.insert(0, str(s.win_level))
        self.select(s.difficulty, False)
        if self.read_only:
            self.level.configure(state="disabled")

    @property
    def settings(self):
        try:
            lvl = int(self.level.get())
        except ValueError:
            lvl = None
        return GameSettings(self.difficulty, lvl)

    def _update_info(self):
        s = self.settings
        self.info.configure(text=s.describe() + T(f"\nKazanmak için {s.win_level}. seviyeye ilk ulaşan olmalısın.",
                                                  f"\nBe the first to reach level {s.win_level} to win."))
        if self.on_change and not self.read_only:
            self.on_change()


class SetupDialog(Dialog):
    """Yeni oyun: oyuncu sayısı, adlar, insan/bilgisayar ve zindan seçimi.
    Sonuç: ([(ad, bilgisayar_mı), ...], GameSettings) ya da None."""

    def __init__(self, parent, first_name):
        super().__init__(parent, T("Yeni Oyun - Zindan Avcıları", "New Game - Dungeon Hunters"))
        tk.Label(self, text=T("ZİNDAN AVCILARI", "DUNGEON HUNTERS"), bg=th.STONE, fg=th.GOLD_BRIGHT,
                 font=th.serif(20, "bold")).pack(pady=(10, 4))
        top = tk.Frame(self, bg=th.STONE)
        top.pack(fill="x", padx=24)
        tk.Label(top, text=T("Oyuncu sayısı (3-6):", "Players (3-6):"), bg=th.STONE, fg=th.GOLD,
                 font=th.serif(10, "bold")).pack(side="left")
        self.count = tk.Spinbox(top, from_=3, to=6, width=3, font=th.body(10), command=self._rows, state="readonly")
        self.count.pack(side="left", padx=10)
        self.count.configure(state="normal")
        self.count.delete(0, "end")
        self.count.insert(0, "4")
        self.count.configure(state="readonly")

        defaults = [first_name, T("Bilge Bot", "Wise Bot"), T("Cesur Bot", "Brave Bot"), T("Kurnaz Bot", "Sly Bot"),
                    T("Şanslı Bot", "Lucky Bot"), T("Huysuz Bot", "Grumpy Bot")]
        self.rows, self.names, self.ais = [], [], []
        box = tk.Frame(self, bg=th.STONE)
        box.pack(fill="x", padx=24, pady=8)
        for i in range(6):
            row = tk.Frame(box, bg=th.STONE)
            name = tk.Entry(row, width=24, font=th.body(10))
            name.insert(0, defaults[i])
            name.pack(side="left", pady=3)
            ai = tk.BooleanVar(value=i != 0)
            tk.Checkbutton(row, text=T("Bilgisayar", "Computer"), variable=ai, bg=th.STONE, fg=th.TEXT,
                           selectcolor=th.PANEL, activebackground=th.STONE, activeforeground=th.TEXT,
                           font=th.body(10)).pack(side="left", padx=12)
            self.rows.append(row)
            self.names.append(name)
            self.ais.append(ai)

        header(self, T("ZİNDAN SEÇ", "CHOOSE A DUNGEON")).pack(fill="x", padx=20, pady=(6, 4))
        self.picker = DungeonPicker(self)
        self.picker.pack(fill="x", padx=20)
        DButton(self, T("⚔ Oyunu Başlat", "⚔ Start Game"), th.ACCENT_GOLD, command=self._ok, width=220, height=44,
                font=th.serif(12, "bold")).pack(pady=14)
        self.bind("<Return>", lambda e: self._ok())
        self._rows()

    def _rows(self):
        n = int(self.count.get())
        for i, row in enumerate(self.rows):
            if i < n:
                row.pack(fill="x")
            else:
                row.pack_forget()

    def _ok(self):
        n = int(self.count.get())
        players = [(self.names[i].get().strip() or T(f"Oyuncu {i + 1}", f"Player {i + 1}"), self.ais[i].get()) for i in range(n)]
        self.finish((players, self.picker.settings))


# =================================================================== KURALLAR

RULES_TR = """ZİNDAN AVCILARI — KURALLAR ÖZETİ

AMAÇ: Bitiş seviyesine (varsayılan 10) ilk ulaşan oyuncu kazanır. Son seviye mutlaka bir canavar öldürerek alınır.

ZİNDANLAR (oyun başlamadan seçilir, bitiş seviyesi 4-20 arası ayarlanabilir):
• 🕯 Kolay: canavarlar -2 güç, kaçış 4+, 5 kapı + 5 hazine ile başlanır, hedef 8. seviye.
• ⚔ Orta: standart kurallar, kaçış 5+, 4 + 4 kart, hedef 10. seviye.
• 💀 Zor: canavarlar +2 güç, kaçış 6+, 3 + 3 kart, hedef 12. seviye.

BAŞLANGIÇ: Herkes 1. seviye İnsan'dır, zindana göre kapı + hazine kartı alır. Irk, sınıf ve eşya kartlarını hemen oynayabilirsin.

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
  Aynı bilgisayarda oynarken alttaki listeden kendi adını seçip kartlarını oynayabilirsin.
• Yaşayan Ölü bir canavarla savaşılıyorsa elindeki başka bir Yaşayan Ölü'yü doğrudan savaşa ekleyebilirsin.

EŞYALAR
• 1 başlık, 1 zırh, 1 ayakkabı, 2 tek el (ya da 1 çift el) silah kuşanabilirsin. Aksesuarlar sınırsızdır.
• Sadece 1 Büyük eşya taşıyabilirsin (Cüceler hariç).
• Önündeki eşyaya çift tıklayarak kuşan/çıkar. Savaşta eşya değiştirilemez.
• Kart atma: İstemediğin kartları seçip '🗑 Seçilenleri At' (veya Delete tuşu). Savaşırken atılamaz.
• Satış: Eşyaları seçip 'Sat' — istediğin kadar satabilirsin, altın kesende birikir. Kesedeki her 1000 altın = 1 seviye. Son seviye satışla alınmaz.

IRKLAR: Elf (kaçmaya +1, yardım edince seviye), Cüce (sınırsız Büyük eşya, 6 kart), Ork (+1 güç), Goblin (satışta %50 fazla).
SINIFLAR: Barbar (eşitlikte kazanır, 3 karta kadar at → her biri +1 güç), Sihirbaz (3 karta kadar at → kaçmaya +1),
Rahip (Yaşayan Ölülere karşı +3), Ozan (tek başına kazanınca +1 hazine).
Sınıf yeteneği için savaşta bir kart seçip 'Yetenek Kullan' düğmesine bas.

ÖLÜM: Irk, sınıf ve seviye dışında her şeyini kaybedersin; diğer oyuncular cesedini yağmalar.
Sıran gelince zindana göre kapı + hazine kartı çekip yeniden başlarsın.

İPUÇLARI
• Kartın üzerine fareyle gelince tam açıklaması görünür.
• Tek tık: kart seç.  Çift tık: kartı oyna (önündeki eşyada: kuşan/çıkar).
• Üstteki oyuncu kutusuna tıklayarak o oyuncunun önündeki kartları görebilirsin.
• Dil: Ana menüdeki dil düğmesi veya oyunda Ayarlar → Dil / Language."""

RULES_EN = """DUNGEON HUNTERS — RULES SUMMARY

GOAL: The first player to reach the winning level (default 10) wins. The winning level must come from killing a monster.

DUNGEONS (chosen before the game; the winning level can be set from 4 to 20):
• 🕯 Easy: monsters -2 strength, escape on 4+, start with 5 door + 5 treasure, goal level 8.
• ⚔ Normal: standard rules, escape on 5+, 4 + 4 cards, goal level 10.
• 💀 Hard: monsters +2 strength, escape on 6+, 3 + 3 cards, goal level 12.

START: Everyone is a level 1 Human and gets door + treasure cards depending on the dungeon. You can play race, class and item cards right away.

TURN PHASES
1) Kick Open the Door: a card is revealed from the door deck.
   • Monster → you fight it.   • Curse → it hits you immediately.   • Anything else → goes to your hand.
2) If no monster appeared: 'Look for Trouble' (pick a monster from your hand and fight it) or 'Loot the Room' (draw a face-down card).
3) Charity: if you hold more than 5 cards, select the extras and 'Donate' them — they go to the lowest-level player.
   If you are the lowest level, the cards are discarded. Then 'End Turn'.

COMBAT
• Your strength = level + equipped items + bonuses. Monster strength = its level + enhancers.
• If your strength is HIGHER you win (a Barbarian also wins ties): you go up a level and draw treasure.
• If you can't win: play a one-shot card, 'Ask for Help' (offer treasure) or run away.
• Escape: roll the die; 5 or more and you get away. If not, the monster's 'Bad Stuff' happens to you.
• Other players can interfere: play a monster enhancer, Crowded Dungeon (+ a monster) or a curse.
  When several people share one computer, pick your name in the list at the bottom to play your own cards.
• When fighting an Undead monster, you can add another Undead from your hand straight into the fight.

ITEMS
• You can equip 1 headgear, 1 armor, 1 footgear and 2 one-hand (or 1 two-hand) weapons. Accessories are unlimited.
• You can carry only 1 Big item (except Dwarves).
• Double-click an item on your table to equip/unequip it. Equipment can't be changed during combat.
• Discarding: select unwanted cards and press '🗑 Discard Selected' (or the Delete key). Not allowed while fighting.
• Selling: select items and press 'Sell' — sell as many as you like; the gold goes to your purse. Every 1000 gold in your purse = 1 level. The winning level can't be bought.

RACES: Elf (+1 to escape, a level for helping), Dwarf (any number of Big items, 6 cards), Orc (+1 strength), Goblin (50% more gold when selling).
CLASSES: Barbarian (wins ties; discard up to 3 cards → +1 strength each), Wizard (discard up to 3 cards → +1 to escape each),
Cleric (+3 against the Undead), Bard (+1 treasure when winning alone).
To use a class ability, select a card during combat and press 'Use Ability'.

DEATH: You lose everything except race, class and level; the other players loot your corpse.
On your next turn you start again with door + treasure cards depending on the dungeon.

TIPS
• Hover over a card to see its full description.
• Click: select a card.  Double-click: play it (on your table: equip/unequip).
• Click a player box at the top to see the cards on that player's table.
• Language: the language button in the main menu, or Settings → Dil / Language in the game."""
