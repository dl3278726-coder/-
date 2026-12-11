# -*- coding: utf-8 -*-
"""ИСИПИ · Протокол Удержания — чистый Python-движок (fallback для Android).

Точный порт правил из cpp/src/engine.cpp (SCP-персонажи + правила Бакуган).
Используется, когда libisipi (.so) недоступна — например, на Android.
Сигнатуры совпадают с engine_bridge.Engine, поэтому UI не замечает разницы.
"""
from __future__ import annotations

import random
from typing import Any, Dict, List, Optional

# ---------- каталог карт ----------
PERSONNEL, ANOMALY, PROTOCOL = "personnel", "anomaly", "protocol"

GATE_NONE, GATE_SILVER, GATE_GOLD, GATE_VOID = "", "silver", "gold", "void"
GATE_ORDER = [GATE_SILVER, GATE_GOLD, GATE_VOID]

ATTR_ADVANTAGE = {
    # природный треугольник
    ("Pyrus", "Ventus"): 2,
    ("Ventus", "Subterra"): 2,
    ("Subterra", "Pyrus"): 2,
    # вода против огня
    ("Aquos", "Pyrus"): 2,
    # тьма и свет — взаимный бонус
    ("Haos", "Darkus"): 2,
    ("Darkus", "Haos"): 2,
}


def attr_power_bonus(mine: Optional[str], theirs: Optional[str]) -> int:
    if not mine or not theirs:
        return 0
    return ATTR_ADVANTAGE.get((mine, theirs), 0)


CARDS: List[Dict[str, Any]] = [
    # ---- Сдерживаемые SCP Фонда (колода игрока) ----
    dict(id=1,  code="scp999",   name="SCP-999 «Тыквенный джек»", text="Safe · Aquos. 1/2. Дружелюбная слизь. При розыгрыше: Зона +2 HP.",
         type=PERSONNEL, cost=1, atk=1, hp=2, effect="healSelfOnPlay", effectValue=2, scpClass="Safe", attr="Aquos"),
    dict(id=2,  code="scp055",   name="SCP-055 «Несуществующий»", text="Euclid · Ventus. 1/2. Объект, которого не существует. Оттого страшно.",
         type=PERSONNEL, cost=1, atk=1, hp=2, effect=None, effectValue=0, scpClass="Euclid", attr="Ventus"),
    dict(id=3,  code="scp1471",  name="SCP-1471 «Мишка Тедди»", text="Euclid · Darkus. 1/3. Врагам снится один и тот же сон.",
         type=PERSONNEL, cost=2, atk=1, hp=3, effect=None, effectValue=0, scpClass="Euclid", attr="Darkus"),
    dict(id=4,  code="scp073",   name="SCP-073 «Каин»", text="Safe · Pyrus. 3/2. Проклятие братьев: он говорит с Богом.",
         type=PERSONNEL, cost=2, atk=3, hp=2, effect=None, effectValue=0, scpClass="Safe", attr="Pyrus"),
    dict(id=5,  code="scp372",   name="SCP-372 «Невидимка»", text="Safe · Haos. 2/2. Гладкие чешуйки отражают всё.",
         type=PERSONNEL, cost=2, atk=2, hp=2, effect=None, effectValue=0, scpClass="Safe", attr="Haos"),
    dict(id=6,  code="scp079",   name="SCP-079 «Разум»", text="Keter · Ventus. 2/3. Знает каждый порт Зоны.",
         type=PERSONNEL, cost=3, atk=2, hp=3, effect=None, effectValue=0, scpClass="Keter", attr="Ventus"),
    dict(id=7,  code="scp343",   name="SCP-343 «Бог»", text="Keter · Haos. 5/5. Всемогущ. Добр. «Пациент Б».",
         type=PERSONNEL, cost=6, atk=5, hp=5, effect=None, effectValue=0, scpClass="Keter", attr="Haos"),
    dict(id=8,  code="amnestics",   name="Амнезиаки", text="Протокол: Зона восстанавливает 8 HP.",
         type=PROTOCOL, cost=2, atk=0, hp=0, effect="healFacility", effectValue=8, scpClass="", attr=""),
    dict(id=9,  code="protocol_yo", name="Протокол Ё", text="Протокол: возьмите 2 карты.",
         type=PROTOCOL, cost=1, atk=0, hp=0, effect="draw", effectValue=2, scpClass="", attr=""),
    dict(id=10, code="alarm",       name="Тревога", text="Протокол: 2 урона всем аномалиям Разлома.",
         type=PROTOCOL, cost=2, atk=0, hp=0, effect="aoeEnemy", effectValue=2, scpClass="", attr=""),
    dict(id=11, code="stasis",      name="Стазис-поле", text="Протокол: аномалии обездвижены до своего следующего хода.",
         type=PROTOCOL, cost=2, atk=0, hp=0, effect="stunEnemy", effectValue=0, scpClass="", attr=""),
    # ---- Разлом (колода ИИ) — только SCP ----
    dict(id=20, code="scp173",    name="SCP-173 «Скульптура»", text="Keter · Subterra. 2/1. Неподвижен, пока вы смотрите.",
         type=ANOMALY, cost=1, atk=2, hp=1, effect=None, effectValue=0, scpClass="Keter", attr="Subterra"),
    dict(id=21, code="scp049",    name="SCP-049 «Чумной Доктор»", text="Euclid · Darkus. 2/2. Лечит всех. Навечно.",
         type=ANOMALY, cost=2, atk=2, hp=2, effect=None, effectValue=0, scpClass="Euclid", attr="Darkus"),
    dict(id=22, code="scp3008",   name="SCP-3008 «Гигант IKEA»", text="Keter · Subterra. 3/3. Сборка обязательна.",
         type=ANOMALY, cost=3, atk=3, hp=3, effect=None, effectValue=0, scpClass="Keter", attr="Subterra"),
    dict(id=23, code="scp087",    name="SCP-087-1 «Существо лестницы»", text="Euclid · Ventus. 3/2. Не смотрите вниз.",
         type=ANOMALY, cost=3, atk=3, hp=2, effect=None, effectValue=0, scpClass="Euclid", attr="Ventus"),
    dict(id=24, code="scp096",    name="SCP-096 «Скромник»", text="Keter · Haos. 4/3. Не показывайте ему лицо.",
         type=ANOMALY, cost=4, atk=4, hp=3, effect=None, effectValue=0, scpClass="Keter", attr="Haos"),
    dict(id=25, code="scp106",    name="SCP-106 «Старик»", text="Keter · Aquos. 4/4. Приходит сквозь стены и лужи слизи.",
         type=ANOMALY, cost=5, atk=4, hp=4, effect=None, effectValue=0, scpClass="Keter", attr="Aquos"),
    dict(id=26, code="scp682",    name="SCP-682 «Жёсткий Низверженец»", text="Keter · Pyrus. 6/6. Ненавидит всё живое.",
         type=ANOMALY, cost=6, atk=6, hp=6, effect=None, effectValue=0, scpClass="Keter", attr="Pyrus"),
    dict(id=27, code="instability", name="Нестабильность реальности", text="Событие Разлома: 1 урон всем юнитам Фонда.",
         type=PROTOCOL, cost=2, atk=0, hp=0, effect="aoeEnemy", effectValue=1, scpClass="", attr=""),
    dict(id=28, code="whisper",   name="Шёпот из-за барьера", text="Событие Разлома: 3 урона по Зоне-19.",
         type=PROTOCOL, cost=2, atk=0, hp=0, effect="damageFace", effectValue=3, scpClass="", attr=""),
]
DEF_BY_ID = {c["id"]: c for c in CARDS}

PLAYER_TABLE = [(1, 3), (2, 3), (3, 3), (4, 2), (5, 3), (6, 1), (7, 1), (8, 2), (9, 2), (10, 3), (11, 2)]
AI_TABLE = [(20, 3), (21, 3), (22, 2), (23, 3), (24, 2), (25, 2), (26, 1), (27, 4), (28, 4)]

MAX_FIELD = 4


def _build_deck(table):
    deck = []
    for cid, count in table:
        deck.extend([cid] * count)
    return deck


def _card_view(defn):
    return {
        "defId": defn["id"], "code": defn["code"], "name": defn["name"],
        "text": defn["text"], "type": defn["type"], "cost": defn["cost"],
        "atk": defn["atk"], "hp": defn["hp"], "scpClass": defn["scpClass"],
        "attr": defn["attr"],
    }


def _unit_view(u):
    d = DEF_BY_ID[u["defId"]]
    return {
        "uid": u["uid"], "defId": u["defId"], "code": d["code"], "name": d["name"],
        "type": d["type"], "scpClass": d["scpClass"], "attr": d["attr"],
        "atk": u["atk"], "hp": u["hp"], "maxHp": u["maxHp"],
        "canAttack": u["canAttack"], "stunned": u["stunned"],
        "gate": u["gate"], "gateRevealed": u["gate_revealed"],
    }


class _Side:
    def __init__(self, hp, ap_max):
        self.hp = hp
        self.max_hp = hp
        self.ap = ap_max
        self.ap_max = ap_max
        self.fatigue = 0
        self.contained = 0
        self.lost_units = 0
        self.deck: List[int] = []
        self.hand: List[int] = []
        self.field: List[Dict[str, Any]] = []
        self.gate_index = 0   # сколько врат израсходовано при призыве


class Engine:
    """Та же семантика, что у C++ Engine (nlohmann-подобный JSON не нужен)."""

    VERSION = "isipi-protocol-python/2.0.0"

    def __init__(self, difficulty: int = 2, seed: int = 0):
        self.difficulty = int(difficulty)
        self._rng = random.Random(seed if seed else None)
        self.player = _Side(30, 3)
        ai_ap = {1: 2, 2: 3, 3: 4}.get(self.difficulty, 3)
        self.ai = _Side(30, ai_ap)
        self.player.deck = _build_deck(PLAYER_TABLE)
        self.ai.deck = _build_deck(AI_TABLE)
        self._rng.shuffle(self.player.deck)
        self._rng.shuffle(self.ai.deck)
        self.turn = 1
        self._winner = 0
        self._next_uid = 1
        self._events: List[Dict[str, str]] = []
        for _ in range(4):
            self._draw(self.player, is_player=True)
            self._draw(self.ai, is_player=False)
        # стартовый ход игрока
        self._start_player_turn(first=True)
        self._log_event("game_start", "Партия началась")

    # ---------------- события / лог ----------------
    def _log_event(self, etype: str, msg: str):
        self._events.append({"type": etype, "msg": msg})

    def poll_events(self) -> List[Dict[str, str]]:
        events = self._events
        self._events = []
        return events

    # ---------------- базовые операции ----------------
    def _draw(self, side: _Side, is_player: bool):
        if not side.deck:
            side.fatigue += 1
            side.hp -= side.fatigue
            who = "Зона-19" if is_player else "Разлом"
            self._log_event("fatigue", f"{who} исчерпал колоду: -{side.fatigue} HP")
            self._check_winner()
            return
        side.hand.append(side.deck.pop())

    def _cleanup_dead(self):
        for side, is_player in ((self.player, True), (self.ai, False)):
            before = len(side.field)
            side.field = [u for u in side.field if u["hp"] > 0]
            killed = before - len(side.field)
            if killed:
                side.lost_units += killed
                if is_player:
                    self.ai.contained += killed
                else:
                    self.player.contained += killed
                self._log_event(
                    "unit_destroyed",
                    f"{killed} SCP Фонда вырвалось в Разлом" if is_player else f"{killed} аномали(й) сдержано",
                )
        self._check_winner()

    def _check_winner(self):
        if self._winner:
            return
        p_dead = self.player.hp <= 0
        a_dead = self.ai.hp <= 0
        if p_dead and a_dead:
            self._winner = 3
            self._log_event("game_over", "Взаимное уничтожение. Ничья.")
        elif a_dead:
            self._winner = 1
            self._log_event("game_over", "Ядро Разлома уничтожено. Зона-19 устояла.")
        elif p_dead:
            self._winner = 2
            self._log_event("game_over", "Зона-19 пала. Разлом вышел наружу.")
        elif self.turn > 30:
            if self.player.hp == self.ai.hp:
                self._winner = 3
            else:
                self._winner = 1 if self.player.hp > self.ai.hp else 2
            self._log_event("game_over", "Лимит времени: исход по очкам здоровья.")

    def _resolve_protocol(self, side: _Side, defn: Dict[str, Any], is_ai: bool):
        enemy = self.player if is_ai else self.ai
        effect = defn["effect"]
        value = defn.get("effectValue", 0)
        if effect in ("healFacility", "healSelfOnPlay"):
            side.hp = min(side.max_hp, side.hp + value)
            self._log_event("heal", f"{defn['name']}: +{value} HP")
        elif effect == "aoeEnemy":
            for u in enemy.field:
                u["hp"] -= value
            self._log_event("aoe", f"{defn['name']}: {value} урона всем вражеским юнитам")
            self._cleanup_dead()
        elif effect == "damageFace":
            enemy.hp -= value
            target = "Зоне-19" if is_ai else "Ядру"
            self._log_event("face", f"{defn['name']}: {value} урона по {target}")
            self._check_winner()
        elif effect == "draw":
            is_player = (side is self.player)
            for _ in range(value):
                self._draw(side, is_player)
            self._log_event("draw", f"{defn['name']}: добор {value} карт")
        elif effect == "stunEnemy":
            for u in enemy.field:
                u["stunned"] = True
                u["canAttack"] = False
            self._log_event("stun", f"{defn['name']}: вражеские юниты обездвижены")

    # ---------------- врата Бакуган ----------------
    def _gate_bonus(self, unit: Dict[str, Any], defender_attr: Optional[str]) -> int:
        gate = unit["gate"]
        if gate == GATE_SILVER:
            return 2
        if gate == GATE_GOLD:
            my_attr = DEF_BY_ID[unit["defId"]]["attr"]
            return 3 if attr_power_bonus(my_attr, defender_attr) > 0 else 0
        return 0

    def _baku_core_flip(self, side: _Side, unit_uid: int):
        for u in side.field:
            if u["uid"] != unit_uid:
                continue
            if self._rng.randrange(2) == 0:
                u["atk"] += 1
                self._log_event("core", f"Бакт-ядро: {DEF_BY_ID[u['defId']]['name']} +1 B-Power")
            else:
                u["hp"] += 1
                u["maxHp"] += 1
                self._log_event("core", f"Бакт-ядро: {DEF_BY_ID[u['defId']]['name']} +1 HP")
            return

    def _reveal_gate(self, u: Dict[str, Any]):
        if not u["gate_revealed"] and u["gate"]:
            u["gate_revealed"] = True
            self._log_event("gate", f"Раскрыты врата: {DEF_BY_ID[u['defId']]['name']}")

    def _summon(self, side: _Side, defn: Dict[str, Any]):
        u = {
            "uid": self._next_uid, "defId": defn["id"], "atk": defn["atk"],
            "hp": defn["hp"], "maxHp": defn["hp"],
            "canAttack": True, "stunned": False,
            "gate": GATE_NONE, "gate_revealed": False,
        }
        self._next_uid += 1
        if side.gate_index < len(GATE_ORDER):
            u["gate"] = GATE_ORDER[side.gate_index]
            side.gate_index += 1
        side.field.append(u)
        return u

    def _unit_combat(self, me: Dict[str, Any], tgt: Dict[str, Any],
                     me_side: _Side, tgt_side: _Side, me_is_player: bool) -> bool:
        """Общая схватка с учётом атрибутов и врат. Возвращает True, если состоялась."""
        me_attr = DEF_BY_ID[me["defId"]]["attr"]
        tgt_attr = DEF_BY_ID[tgt["defId"]]["attr"]
        my_dmg = me["atk"] + attr_power_bonus(me_attr, tgt_attr) + self._gate_bonus(me, tgt_attr)
        foe_dmg = tgt["atk"] + attr_power_bonus(tgt_attr, me_attr) + self._gate_bonus(tgt, me_attr)
        self._reveal_gate(me)
        self._reveal_gate(tgt)
        me_uid = me["uid"]
        tgt_uid = tgt["uid"]
        me["hp"] -= foe_dmg
        tgt["hp"] -= my_dmg
        me_died = me["hp"] <= 0
        foe_died = tgt["hp"] <= 0
        me_void = me["gate"] == GATE_VOID and foe_died and not me_died
        foe_void = tgt["gate"] == GATE_VOID and me_died and not foe_died
        who = "Схватка" if me_is_player else "Схватка Разлома"
        self._log_event("attack" if me_is_player else "ai_attack",
                        f"{who}: {my_dmg} против {foe_dmg}")
        self._cleanup_dead()
        # Бакт-ядро: у выжившего при гибели соперника в схватке
        if not me_died and foe_died:
            self._baku_core_flip(me_side, me_uid)
        elif me_died and not foe_died:
            self._baku_core_flip(tgt_side, tgt_uid)
        # Пустота: добор за убийство в схватке
        if me_void:
            self._draw(me_side, me_is_player)
        elif foe_void:
            self._draw(tgt_side, not me_is_player)
        return True

    # ---------------- фазы хода ----------------
    def _start_player_turn(self, first: bool = False):
        p = self.player
        p.ap_max = 3
        p.ap = p.ap_max
        for u in p.field:
            u["canAttack"] = not u["stunned"]
            u["stunned"] = False
        if not first:
            self._draw(p, is_player=True)

    def _start_ai_turn(self):
        a = self.ai
        a.ap = a.ap_max
        for u in a.field:
            u["canAttack"] = not u["stunned"]
            u["stunned"] = False
        self._draw(a, is_player=False)

    # ---------------- действия игрока ----------------
    def play_card(self, hand_index: int) -> bool:
        if self._winner:
            return False
        p = self.player
        if hand_index < 0 or hand_index >= len(p.hand):
            return False
        defn = DEF_BY_ID[p.hand[hand_index]]
        if p.ap < defn["cost"]:
            self._log_event("error", "Недостаточно ОД (очков действий)")
            return False
        if defn["type"] != PROTOCOL and len(p.field) >= MAX_FIELD:
            self._log_event("error", "Поле заполнено (максимум 4 юнита)")
            return False

        p.ap -= defn["cost"]
        p.hand.pop(hand_index)

        if defn["type"] == PROTOCOL:
            self._resolve_protocol(p, defn, is_ai=False)
        else:
            self._summon(p, defn)
            if defn["effect"] == "healSelfOnPlay":
                p.hp = min(p.max_hp, p.hp + defn["effectValue"])
                self._log_event("heal", f"{defn['name']}: Зона +{defn['effectValue']} HP")
            else:
                self._log_event("summon", f"На поле: {defn['name']}")
        self._check_winner()
        return True

    def attack(self, attacker_uid: int, target_uid: int = -1) -> bool:
        if self._winner:
            return False
        p, a = self.player, self.ai
        me = next((u for u in p.field if u["uid"] == attacker_uid), None)
        if me is None or not me["canAttack"]:
            if me is not None:
                self._log_event("error", "Этот юнит не может атаковать")
            return False
        if target_uid == -1:
            a.hp -= me["atk"]
            self._log_event("attack_face", f"Атака по Ядру Разлома: -{me['atk']}")
        else:
            tgt = next((u for u in a.field if u["uid"] == target_uid), None)
            if tgt is None:
                return False
            self._unit_combat(me, tgt, p, a, me_is_player=True)
        me = next((u for u in p.field if u["uid"] == attacker_uid), None)
        if me is not None:
            me["canAttack"] = False
        self._check_winner()
        return True

    def end_turn(self):
        if self._winner:
            return
        self._log_event("turn_end", "Ход игрока окончен")
        self._ai_take_turn()
        if not self._winner:
            self.turn += 1
            self._start_player_turn(first=False)
            self._log_event("turn_start", "Ваш ход: «Доктор, совещание!»")
        self._check_winner()

    # ---------------- ИИ ----------------
    def _ai_play_one(self, ai_ap: int):
        a = self.ai
        if not a.hand:
            return None
        best_idx, best_score = -1, -1
        for i, cid in enumerate(a.hand):
            defn = DEF_BY_ID[cid]
            if defn["cost"] > ai_ap:
                continue
            if defn["type"] == ANOMALY and len(a.field) >= MAX_FIELD:
                continue
            score = defn["cost"] * 10
            if defn["type"] == ANOMALY:
                score += defn["atk"] + defn["hp"] + 6
            else:
                score += 14
            if defn["effect"] == "aoeEnemy":
                score += len(self.player.field) * 4
            if defn["effect"] == "damageFace" and not self.player.field:
                score += 6
            if score > best_score:
                best_score, best_idx = score, i
        if best_idx < 0:
            return None
        defn = DEF_BY_ID[a.hand[best_idx]]
        a.hand.pop(best_idx)
        if defn["type"] == ANOMALY:
            self._summon(a, defn)
            self._log_event("ai_summon", f"Разлом выпускает: {defn['name']}")
        else:
            self._resolve_protocol(a, defn, is_ai=True)
        return defn["cost"]

    def _ai_take_turn(self):
        self._start_ai_turn()
        if self._winner:
            return
        ai_ap = self.ai.ap
        for _ in range(12):
            if self._winner:
                self.ai.ap = ai_ap
                return
            spent = self._ai_play_one(ai_ap)
            if spent is None:
                break
            ai_ap -= spent
        self.ai.ap = ai_ap
        # атаки
        for u in list(self.ai.field):
            if self._winner:
                break
            me = next((x for x in self.ai.field if x["uid"] == u["uid"]), None)
            if me is None or not me["canAttack"] or me["atk"] <= 0:
                continue
            if self.player.field:
                tgt = min(self.player.field, key=lambda x: x["hp"])
                name = DEF_BY_ID[me["defId"]]["name"]
                self._unit_combat(me, tgt, self.ai, self.player, me_is_player=False)
            else:
                self.player.hp -= me["atk"]
                name = DEF_BY_ID[me["defId"]]["name"]
                self._log_event("ai_attack_face", f"{name} бьёт Зону-19: -{me['atk']}")
            me = next((x for x in self.ai.field if x["uid"] == u["uid"]), None)
            if me is not None:
                me["canAttack"] = False
            self._check_winner()

    # ---------------- снимок состояния ----------------
    def state(self) -> Dict[str, Any]:
        def side_dict(s: _Side, is_player: bool) -> Dict[str, Any]:
            d = {
                "hp": s.hp, "maxHp": s.max_hp, "ap": s.ap, "apMax": s.ap_max,
                "fatigue": s.fatigue, "contained": s.contained, "lostUnits": s.lost_units,
                "deckCount": len(s.deck), "gatesUsed": s.gate_index,
                "field": [_unit_view(u) for u in s.field],
            }
            if is_player:
                d["hand"] = [_card_view(DEF_BY_ID[cid]) for cid in s.hand]
            else:
                d["handCount"] = len(s.hand)
            return d

        return {
            "turn": self.turn,
            "winner": self._winner,
            "phase": "player" if self._winner == 0 else "gameover",
            "player": side_dict(self.player, True),
            "ai": side_dict(self.ai, False),
        }

    def winner(self) -> int:
        return self._winner

    def turn_count(self) -> int:
        return self.turn

    def close(self):
        pass
