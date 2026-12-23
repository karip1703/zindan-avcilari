"""Online oyunun mesaj biçimi. C# sürümüyle birebir aynıdır; bu yüzden Python ve C# oyuncuları aynı odada oynayabilir.

Mesaj türleri (alan "T"):
    hello  — katılan oyuncu: "ben buradayım" (Name)
    lobby  — odayı kuran: bekleme salonundaki oyuncular (Names, Seats, Settings)
    state  — odayı kuran: oyunun tam durumu (State)
    intent — oyuncu: yapmak istediği hamle (Intent)
    notice — odayı kuran: bir oyuncuya uyarı (Text)
    bye    — oyundan ayrılma (Text: odayı kuran kapattıysa açıklama)

Oyunun kurallarını sadece odayı kuran bilgisayar çalıştırır. Diğerleri hamlelerini "intent" olarak gönderir,
odayı kuran uygular ve yeni durumu herkese "state" olarak yayınlar.
"""

import time

from ..game import FINISH_WAIT, Combat, HelpRequest, MonsterInPlay
from ..lang import B
from ..models import Bad, Card, CardKind, CharClass, Difficulty, GameSettings, Phase, Player, Race, Slot

# C# tarafındaki enum sıraları (JSON'da sayı olarak gider)
_KINDS = [CardKind.MONSTER, CardKind.CURSE, CardKind.RACE, CardKind.CLASS, CardKind.ENHANCER,
          CardKind.WANDERING_MONSTER, CardKind.ITEM, CardKind.ONE_SHOT, CardKind.LEVEL_UP]
_PHASES = [Phase.TURN_START, Phase.AFTER_DOOR, Phase.COMBAT, Phase.TURN_END, Phase.GAME_OVER]

# (JSON alanı, Python alanı, dönüştürme türü)
_CARD_FIELDS = [
    ("Level", "level", int), ("Treasures", "treasures", int), ("LevelsGained", "levels_gained", int),
    ("Undead", "undead", bool), ("Bad", "bad", Bad), ("BadAmount", "bad_amount", int),
    ("VsRace", "vs_race", Race), ("VsClass", "vs_class", CharClass), ("VsBonus", "vs_bonus", int),
    ("FleeModifier", "flee_modifier", int), ("NoPursueLevel", "no_pursue_level", int),
    ("RaceValue", "race_value", Race), ("ClassValue", "class_value", CharClass),
    ("Bonus", "bonus", int), ("TreasureMod", "treasure_mod", int), ("Slot", "slot", Slot), ("Gold", "gold", int),
    ("Big", "big", bool), ("OnlyRace", "only_race", Race), ("OnlyClass", "only_class", CharClass),
    ("FleeBonus", "flee_bonus", int), ("AutoEscape", "auto_escape", bool),
    ("HelperBonus", "helper_bonus", int), ("LeaderBonus", "leader_bonus", int),
    ("OneShotBonus", "one_shot_bonus", int), ("MirrorGear", "mirror_gear", bool),
]


# =================================================================== KART

def card_to_json(c):
    if c is None:
        return None
    d = {"Id": c.id, "Name": c.name}
    if c.text:
        d["Text"] = c.text
    if _KINDS.index(c.kind):
        d["Kind"] = _KINDS.index(c.kind)
    for key, attr, kind in _CARD_FIELDS:
        v = getattr(c, attr)
        v = v.value if hasattr(v, "value") else v
        if v:                         # C# gibi varsayılan (0/false) değerler yazılmaz
            d[key] = v
    return d


def card_from_json(d):
    if not d:
        return None
    c = Card(_KINDS[d.get("Kind", 0)], d.get("Name", ""), d.get("Text") or "")
    c.id = d.get("Id", 0)
    for key, attr, kind in _CARD_FIELDS:
        if key in d:
            setattr(c, attr, kind(d[key]))
    if "LevelsGained" not in d:
        c.levels_gained = 1
    return c


def _cards(lst):
    return [card_from_json(x) for x in (lst or [])]


def settings_to_json(s):
    return {"Difficulty": int(s.difficulty), "WinLevel": s.win_level}


def settings_from_json(d):
    if not d:
        return GameSettings()
    diff = d.get("Difficulty", 2)
    return GameSettings(diff if diff in (1, 2, 3) else Difficulty.ORTA, d.get("WinLevel") or None)


# =================================================================== ANLIK GÖRÜNTÜ

class Recorder:
    """Odayı kuran bilgisayarda: son yayından beri yazılan günlük satırlarını ve zar atışlarını biriktirir."""

    def __init__(self, game):
        self.game = game
        self.seq = 0
        self.logs = []
        self.dice = []
        game.on_log.append(self.logs.append)
        game.on_dice.append(lambda p, roll, total, esc: self.dice.append(
            {"Player": game.players.index(p), "Roll": roll, "Total": total, "Escaped": esc}))

    def snapshot(self):
        g = self.game
        self.seq += 1

        def idx(p):
            return -1 if p is None else g.players.index(p)

        s = {
            "Seq": self.seq,
            "CurrentIndex": g.current_index,
            "Phase": _PHASES.index(g.phase),
            "DoorCount": g.door_count,
            "TreasureCount": g.treasure_count,
            "Logs": self.logs[:],
            "Dice": self.dice[:],
            "Settings": settings_to_json(g.settings),
            "Players": [{
                "Name": p.name, "ClientId": p.client_id, "IsAI": p.is_ai, "Dead": p.dead,
                "NeedsRevive": p.needs_revive, "Level": p.level, "NextCombatPenalty": p.next_combat_penalty,
                "Gold": p.gold, "RaceCard": card_to_json(p.race_card), "ClassCard": card_to_json(p.class_card),
                "Hand": [card_to_json(c) for c in p.hand], "Carried": [card_to_json(c) for c in p.carried],
                "Equipped": [c.id for c in p.equipped],
            } for p in g.players],
        }
        self.logs.clear()
        self.dice.clear()
        if g.winner is not None:
            s["Winner"] = idx(g.winner)
        if g.last_drawn is not None:
            s["LastDrawn"] = card_to_json(g.last_drawn)
        c = g.combat
        if c is not None:
            s["Combat"] = {
                "Monsters": [{"Card": card_to_json(m.card), "Enhancers": [card_to_json(e) for e in m.enhancers]} for m in c.monsters],
                "Fighter": idx(c.fighter),
                "Helper": idx(c.helper) if c.helper else None,
                "HelperShare": c.helper_share, "PlayerBonus": c.player_bonus,
                "Rage": {str(idx(p)): v for p, v in c.rage.items()},
                "FleeMagic": {str(idx(p)): v for p, v in c.flee_magic.items()},
                "AutoEscape": c.auto_escape, "AiPrepared": c.ai_prepared, "AiReacted": c.ai_reacted,
                "InterferenceDone": c.interference_done, "WaitingHumans": c.waiting_humans,
                "UsedCards": [card_to_json(u) for u in c.used_cards],
                "FinishPending": [idx(o) for o in c.finish_pending] if c.finish_pending is not None else None,
                "FinishRound": c.finish_round,
            }
            if c.finish_pending and not c.fighter.is_ai:
                s["Combat"]["FinishLeft"] = max(1, FINISH_WAIT - int(time.monotonic() - c.finish_since))
            if c.waiting_humans and g.human_wait_seconds > 0:
                s["WaitSeconds"] = max(1, g.human_wait_seconds - int(time.monotonic() - c.waiting_since))
        h = g.pending_help
        if h is not None:
            s["Help"] = {"Fighter": idx(h.fighter), "Helper": idx(h.helper), "Share": h.share}
        return s


def apply_snapshot(g, s):
    """Katılan oyuncuda: odayı kurandan gelen durumu "ayna" oyuna uygular."""
    g.is_mirror = True
    g.settings = settings_from_json(s.get("Settings"))
    g.players = []
    for ps in s.get("Players") or []:
        p = Player(ps.get("Name") or "?", ps.get("IsAI", False))
        p.client_id = ps.get("ClientId")
        p.dead = ps.get("Dead", False)
        p.needs_revive = ps.get("NeedsRevive", False)
        p.level = ps.get("Level", 1) or 1
        p.next_combat_penalty = ps.get("NextCombatPenalty", 0)
        p.gold = ps.get("Gold", 0)
        p.race_card = card_from_json(ps.get("RaceCard"))
        p.class_card = card_from_json(ps.get("ClassCard"))
        p.hand = _cards(ps.get("Hand"))
        p.carried = _cards(ps.get("Carried"))
        by_id = {c.id: c for c in p.carried}
        p.equipped = [by_id[i] for i in ps.get("Equipped") or [] if i in by_id]   # C# gibi gönderilen sırayla
        g.players.append(p)

    def at(i):
        return g.players[i] if i is not None and 0 <= i < len(g.players) else None

    g.current_index = max(0, min(s.get("CurrentIndex", 0), len(g.players) - 1))
    g.phase = _PHASES[s.get("Phase", 0)]
    g.winner = at(s.get("Winner"))
    g.last_drawn = card_from_json(s.get("LastDrawn"))
    g.mirror_door = s.get("DoorCount", 0)
    g.mirror_treasure = s.get("TreasureCount", 0)
    g.mirror_wait_seconds = s.get("WaitSeconds", 0)

    g.combat = None
    cs = s.get("Combat")
    if cs:
        c = Combat(at(cs.get("Fighter", 0)))
        c.helper = at(cs.get("Helper"))
        c.helper_share = cs.get("HelperShare", 0)
        c.player_bonus = cs.get("PlayerBonus", 0)
        c.auto_escape = cs.get("AutoEscape", False)
        c.ai_prepared = cs.get("AiPrepared", False)
        c.ai_reacted = cs.get("AiReacted", False)
        c.interference_done = cs.get("InterferenceDone", False)
        c.waiting_humans = cs.get("WaitingHumans", False)
        for ms in cs.get("Monsters") or []:
            m = MonsterInPlay(card_from_json(ms.get("Card")))
            m.enhancers = _cards(ms.get("Enhancers"))
            c.monsters.append(m)
        for k, v in (cs.get("Rage") or {}).items():
            if at(int(k)):
                c.rage[at(int(k))] = v
        for k, v in (cs.get("FleeMagic") or {}).items():
            if at(int(k)):
                c.flee_magic[at(int(k))] = v
        c.used_cards = _cards(cs.get("UsedCards"))
        fp = cs.get("FinishPending")
        c.finish_pending = [at(i) for i in fp if at(i)] if fp is not None else None
        c.finish_round = cs.get("FinishRound", 0)
        c.mirror_finish_left = cs.get("FinishLeft", 0)
        g.combat = c
    hs = s.get("Help")
    g.pending_help = HelpRequest(at(hs.get("Fighter", 0)), at(hs.get("Helper", 0)), hs.get("Share", 0)) if hs else None


# =================================================================== HAMLELER

def execute(g, p, intent):
    """Bir oyuncunun hamlesini uygular (yerel oyunda ve odayı kuran bilgisayarda). Hata metni ya da None döner."""
    if p is None or not intent:
        return B("Geçersiz hamle.", "Invalid move.")
    if g.phase == Phase.GAME_OVER:
        return B("Oyun bitti.", "The game is over.")

    def find(card_id):
        return next((x for x in p.hand + p.carried if x.id == card_id), None)

    def player_at(i):
        return g.players[i] if isinstance(i, int) and 0 <= i < len(g.players) else None

    my_turn = p is g.current
    not_your_turn = B("Sıra sende değil.", "It's not your turn.")
    missing = B("Kart bulunamadı.", "Card not found.")
    a = intent.get("A")

    if a == "kick":
        return g.kick_door() if my_turn else not_your_turn
    if a == "trouble":
        return g.look_for_trouble(find(intent.get("Card", 0))) if my_turn else not_your_turn
    if a == "loot":
        return g.loot_room() if my_turn else not_your_turn
    if a == "end":
        return g.end_turn() if my_turn else not_your_turn
    if a == "play":
        c = find(intent.get("Card", 0))
        if c is None:
            return missing
        mi = intent.get("Monster")
        mon = g.combat.monsters[mi] if g.combat and isinstance(mi, int) and 0 <= mi < len(g.combat.monsters) else None
        extra = find(intent["Extra"]) if intent.get("Extra") else None
        return g.play(p, c, player_at(intent.get("Target")), extra, mon)
    if a in ("sell", "donate"):
        cards = [find(i) for i in intent.get("Cards") or []]
        if any(x is None for x in cards):
            return missing
        return {"sell": g.sell, "donate": g.donate}[a](p, cards)
    if a == "equip":
        return g.toggle_equip(p, find(intent.get("Card", 0)))
    if a == "ability":
        return g.use_ability(p, find(intent.get("Card", 0)))
    if a == "help":
        if g.combat is None or g.combat.fighter is not p:
            return B("Sadece savaşan oyuncu yardım isteyebilir.", "Only the fighting player can ask for help.")
        return g.ask_for_help(player_at(intent.get("Target")), max(0, intent.get("Share", 0)))
    if a == "helpReply":
        return g.respond_help(p, bool(intent.get("Yes")))
    if a == "resolve":
        return g.human_resolve(p)
    if a == "allowFinish":
        return g.allow_finish(p)
    return B("Bilinmeyen hamle.", "Unknown move.")
