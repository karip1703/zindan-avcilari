"""Bilgisayar oyuncularının basit kurallara dayalı yapay zekâsı."""

import random
import time

from .lang import B
from .models import Bad, CardKind, CharClass, Phase, Race

_rng = random.Random()


def step(g):
    """Sırası gelen bilgisayar oyuncusu için bir adım oynar.
    İnsanların müdahalesi bekleniyorsa True döner."""
    p = g.current
    if g.phase == Phase.TURN_START:
        _manage(g, p)
        _maybe_curse(g, p)
        g.kick_door()
        return False

    if g.phase == Phase.COMBAT:
        c = g.combat
        if not c.ai_prepared:
            c.ai_prepared = True
            _prepare_fight(g, p)
            if g.interference_round() > 0:
                _prepare_fight(g, p)
            if g.pause_for_humans and any(not h.is_ai and not h.dead for h in g.players):
                c.waiting_humans = True
                c.waiting_since = time.monotonic()
                if g.human_wait_seconds > 0:
                    g.log(B(f"İnsan oyuncular bu savaşa {g.human_wait_seconds} saniye içinde müdahale edebilir ('Savaşı Bitir' ile hemen bitirilebilir).",
                            f"Human players have {g.human_wait_seconds} seconds to interfere with this fight ('Resolve Combat' ends it right away)."))
                else:
                    g.log(B("İnsan oyuncular bu savaşa müdahale edebilir. Hazır olunca 'Savaşı Bitir'e basın.",
                            "Human players can interfere with this fight. Press 'Resolve Combat' when ready."))
                return True
        if c.waiting_humans:
            if g.human_wait_seconds <= 0 or time.monotonic() - c.waiting_since < g.human_wait_seconds:
                return True
            react(g)
        g.resolve_combat()
        return False

    if g.phase == Phase.AFTER_DOOR:
        m = _best_trouble(p)
        if m:
            g.look_for_trouble(m)
        else:
            g.loot_room()
        return False

    if g.phase == Phase.TURN_END:
        _manage(g, p)
        _charity(g, p)
        g.end_turn()
        return False
    return False


def react(g):
    """İnsanlar müdahale ettikten sonra bilgisayarın son bir kez karşılık vermesi."""
    c = g.combat
    if c is None or c.ai_reacted or not c.fighter.is_ai:
        return
    c.ai_reacted = True
    _prepare_fight(g, c.fighter)


# ------------------------------------------------------------

def _manage(g, p):
    """Irk/sınıf/eşya kartlarını oyna, kuşan, seviye kartlarını kullan, gerekirse sat."""
    if p.dead or g.phase in (Phase.COMBAT, Phase.GAME_OVER):
        return
    if p.race_card is None:
        r = next((x for x in p.hand if x.kind == CardKind.RACE), None)
        if r:
            g.play(p, r)
    if p.class_card is None:
        k = next((x for x in p.hand if x.kind == CardKind.CLASS), None)
        if k:
            g.play(p, k)
    for it in [x for x in p.hand if x.kind == CardKind.ITEM]:
        if it.big and p.big_count >= p.max_big:
            continue
        g.play(p, it)
    p.auto_equip()

    for lu in [x for x in p.hand if x.kind == CardKind.LEVEL_UP]:
        if p.level < g.max_bought_level:
            g.play(p, lu)

    # Kullanılmayan eşyaları satarak seviye atla
    if p.level < g.max_bought_level:
        sellable = [x for x in p.carried if x not in p.equipped] + [x for x in p.hand if x.kind == CardKind.ITEM]
        sellable = [x for x in sellable if x.gold > 0]
        total = sum(x.gold for x in sellable)
        if p.race == Race.GOBLIN:
            total = total * 3 // 2
        if p.gold + total >= 1000:      # en az bir seviye getirecekse sat
            g.sell(p, sellable)


def _maybe_curse(g, p):
    curse = next((x for x in p.hand if x.kind == CardKind.CURSE), None)
    if curse is None:
        return
    others = sorted((o for o in g.players if o is not p and not o.dead),
                    key=lambda o: (o.level, o.base_strength), reverse=True)
    if others and others[0].level >= p.level:
        g.play(p, curse, others[0])


def _deficit(g):
    """Kazanmak için eksik olan güç (0 veya altı: kazanıyor)."""
    c = g.combat
    if c is None:
        return 0
    d = g.monsters_power() - g.player_power()
    return d if any(f.char_class == CharClass.BARBAR for f in c.fighters) else d + 1


def _junk(p):
    """Yetenek için atılabilecek kartlar (en değersizi önce)."""
    kinds = (CardKind.MONSTER, CardKind.CURSE, CardKind.RACE, CardKind.CLASS, CardKind.ITEM)
    return sorted((x for x in p.hand if x.kind in kinds), key=lambda x: x.gold)


def _prepare_fight(g, p):
    c = g.combat
    if c is None or _deficit(g) <= 0:
        return

    def available():
        shots = sum(x.bonus for x in p.hand if x.kind == CardKind.ONE_SHOT and not x.auto_escape)
        enh = sum(-x.bonus for x in p.hand if x.kind == CardKind.ENHANCER and x.bonus < 0)
        rage = min(3 - c.rage.get(p, 0), len(_junk(p))) if p.char_class == CharClass.BARBAR else 0
        return shots + enh + rage

    if c.helper is None and available() < _deficit(g):
        _try_help(g, p)

    if available() >= _deficit(g):
        for e in sorted((x for x in p.hand if x.kind == CardKind.ENHANCER and x.bonus < 0), key=lambda x: x.bonus):
            if _deficit(g) <= 0:
                break
            strongest = max(c.monsters, key=g.monster_power)
            g.play(p, e, on_monster=strongest)
        for s in sorted((x for x in p.hand if x.kind == CardKind.ONE_SHOT and not x.auto_escape), key=lambda x: -x.bonus):
            if _deficit(g) <= 0:
                break
            g.play(p, s)
        while _deficit(g) > 0 and p.char_class == CharClass.BARBAR and c.rage.get(p, 0) < 3 and _junk(p):
            g.use_ability(p, _junk(p)[0])

    if _deficit(g) > 0:
        # Kaybedecek: kaçmaya hazırlan
        if p.char_class == CharClass.SIHIRBAZ:
            while c.flee_magic.get(p, 0) < 3 and _junk(p):
                g.use_ability(p, _junk(p)[0])
        potion = next((x for x in p.hand if x.kind == CardKind.ONE_SHOT and x.auto_escape), None)
        dangerous = any(m.card.bad in (Bad.DEATH, Bad.LOSE_ALL_ITEMS) or
                        (m.card.bad == Bad.LOSE_LEVELS and m.card.bad_amount >= 2) for m in c.monsters)
        if potion and dangerous and not c.auto_escape:
            g.play(p, potion)


def _try_help(g, p):
    c = g.combat
    treasures = sum(m.treasure_count for m in c.monsters)
    share = max(1, treasures // 2)
    asked = 0
    # İnsanların cevabı beklenemeyeceği için bilgisayar sadece diğer bilgisayarlardan yardım ister.
    candidates = sorted((o for o in g.players if o is not p and not o.dead and o.is_ai),
                        key=lambda o: o.base_strength, reverse=True)
    for cand in candidates:
        if asked >= 2 or c.helper is not None:
            break
        if cand.base_strength < _deficit(g):
            continue
        asked += 1
        g.log(B(f"{p.name}, {cand.name} oyuncusundan {share} hazine karşılığında yardım istiyor...",
                f"{p.name} asks {cand.name} for help in exchange for {share} treasure..."))
        g.ask_for_help(cand, share)


def will_help(g, helper, share):
    c = g.combat
    if c.fighter.level >= g.win_level - 2:
        return False                                   # kazanmaya yakın birine yardım etmez
    if g.player_power() + helper.base_strength + 3 < g.monsters_power():
        return False                                   # umutsuz savaş
    worth = share >= 1 or helper.race == Race.ELF
    return _rng.random() < (0.85 if worth else 0.2)


def interfere(g, o):
    """o oyuncusu (bilgisayar) kazanmakta olan rakibin savaşını bozmaya çalışır."""
    c = g.combat
    if c is None or not g.player_winning():
        return False
    f = c.fighter
    threat = f.level >= g.win_level - 3 or f.level > o.level + 1 or _rng.random() < 0.3
    if not threat:
        return False

    enhancers = sorted((x for x in o.hand if x.kind == CardKind.ENHANCER and x.bonus > 0), key=lambda x: -x.bonus)
    if enhancers:
        return g.play(o, enhancers[0]) is None

    wm = next((x for x in o.hand if x.kind == CardKind.WANDERING_MONSTER), None)
    monsters = sorted((x for x in o.hand if x.kind == CardKind.MONSTER), key=lambda x: -x.level)
    if wm and monsters:
        return g.play(o, wm, extra=monsters[0]) is None

    if any(m.card.undead for m in c.monsters):
        und = next((x for x in o.hand if x.kind == CardKind.MONSTER and x.undead), None)
        if und:
            return g.play(o, und) is None

    curse = next((x for x in o.hand if x.kind == CardKind.CURSE and x.bad == Bad.NEXT_COMBAT_PENALTY), None)
    if curse:
        return g.play(o, curse, f) is None
    return False


def _best_trouble(p):
    """Elden güvenle yenilebilecek en güçlü canavar (yoksa None)."""
    power = p.base_strength
    best = None
    for m in p.hand:
        if m.kind != CardKind.MONSTER:
            continue
        mp = m.level
        if m.vs_bonus and ((m.vs_race != Race.NONE and m.vs_race == p.race) or
                           (m.vs_class != CharClass.NONE and m.vs_class == p.char_class)):
            mp += m.vs_bonus
        pp = power + (3 if m.undead and p.char_class == CharClass.RAHIP else 0)
        if pp >= mp + 2 and (best is None or m.level > best.level):   # biraz güvenlik payı bırak
            best = m
    return best


def _charity(g, p):
    extra = len(p.hand) - p.hand_limit
    if extra <= 0:
        return

    def keep(x):
        return {
            CardKind.LEVEL_UP: 9,
            CardKind.ONE_SHOT: 6,
            CardKind.ENHANCER: 5,
            CardKind.WANDERING_MONSTER: 4,
            CardKind.CURSE: 3,
            CardKind.MONSTER: 2,
            CardKind.ITEM: x.gold // 200,
        }.get(x.kind, 1)

    give = sorted(p.hand, key=keep)[:extra]
    g.donate(p, give)
