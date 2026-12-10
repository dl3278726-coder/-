# -*- coding: utf-8 -*-
"""ИСИПИ · Протокол Удержания — чистый Python-движок (fallback для Android).

Точный порт правил из cpp/src/engine.cpp. Используется, когда libisipi (.so)
недоступна — например, на Android, где C++ пришлось бы кросс-компилировать.
Сигнатуры совпадают с engine_bridge.Engine, поэтому UI не замечает разницы.
"""
from __future__ import annotations

import random
from typing import Any, Dict, List, Optional

# ---------- каталог карт ----------
PERSONNEL, ANOMALY, PROTOCOL = "personnel", "anomaly", "protocol"

CARDS: List[Dict[str, Any]] = [
    dict(id=1,  code="d_class", name="Сотрудник класса D", text="1/1. Расходный персонал Зоны-19.", type=PERSONNEL, cost=1, atk=1, hp=1, effect=None, effectValue=0, scpClass=""),
    dict(id=2,  code="researcher", name="Исследователь", text="1/2. Знает слишком много.", type=PERSONNEL, cost=2, atk=1, hp=2, effect=None, effectValue=0, scpClass=""),
    dict(id=3,  code="mog_officer", name="Офицер МОГ", text="2/2. Отряд «Омега-7» на страже Зоны.", type=PERSONNEL, cost=2, atk=2, hp=2, effect=None, effectValue=0, scpClass=""),
    dict(id=4,  code="omega7", name="Оперативник «Омега-7»", text="3/2. Отстреливает аномалии на подходе.", type=PERSONNEL, cost=3, atk=3, hp=2, effect=None, effectValue=0, scpClass=""),
    dict(id=5,  code="containment_spec", name="Специалист по содержанию", text="2/3. Знает каждый болт в камерах.", type=PERSONNEL, cost=3, atk=2, hp=3, effect=None, effectValue=0, scpClass=""),
    dict(id=6,  code="dr_klein", name="Доктор Клейн", text="1/3. При розыгрыше: Зона восстанавливает 4 HP.", type=PERSONNEL, cost=2, atk=1, hp=3, effect="healSelfOnPlay", effectValue=4, scpClass=""),
    dict(id=7,  code="amnestics", name="Амнезиаки", text="Протокол: Зона восстанавливает 8 HP.", type=PROTOCOL, cost=2, atk=0, hp=0, effect="healFacility", effectValue=8, scpClass=""),
    dict(id=8,  code="protocol_yo", name="Протокол Ё", text="Протокол: возьмите 2 карты.", type=PROTOCOL, cost=1, atk=0, hp=0, effect="draw", effectValue=2, scpClass=""),
    dict(id=9,  code="alarm", name="Тревога", text="Протокол: 2 урона всем аномалиям.", type=PROTOCOL, cost=2, atk=0, hp=0, effect="aoeEnemy", effectValue=2, scpClass=""),
    dict(id=10, code="stasis", name="Стазис-поле", text="Протокол: вражеские юниты обездвижены до своего следующего хода.", type=PROTOCOL, cost=2, atk=0, hp=0, effect="stunEnemy", effectValue=0, scpClass=""),
    dict(id=11, code="scp173", name="SCP-173 «Скульптура»", text="Keter. 2/1. Неподвижен, пока вы смотрите.", type=ANOMALY, cost=1, atk=2, hp=1, effect=None, effectValue=0, scpClass="Keter"),
    dict(id=12, code="scp049", name="SCP-049 «Чумной Доктор»", text="Euclid. 2/2. Лечит всех. Навечно.", type=ANOMALY, cost=2, atk=2, hp=2, effect=None, effectValue=0, scpClass="Euclid"),
    dict(id=13, code="scp3008", name="SCP-3008 «Гигант IKEA»", text="Keter. 3/3. Сборка обязательна.", type=ANOMALY, cost=3, atk=3, hp=3, effect=None, effectValue=0, scpClass="Keter"),
    dict(id=14, code="scp087", name="SCP-087-1 «Существо лестницы»", text="Euclid. 3/2. Не смотрите вниз.", type=ANOMALY, cost=3, atk=3, hp=2, effect=None, effectValue=0, scpClass="Euclid"),
    dict(id=15, code="scp096", name="SCP-096 «Скромник»", text="Keter. 4/3. Не показывайте ему лицо.", type=ANOMALY, cost=4, atk=4, hp=3, effect=None, effectValue=0, scpClass="Keter"),
    dict(id=16, code="scp106", name="SCP-106 «Старик»", text="Keter. 4/4. Приходит сквозь стены.", type=ANOMALY, cost=5, atk=4, hp=4, effect=None, effectValue=0, scpClass="Keter"),
    dict(id=17, code="scp682", name="SCP-682 «Жёсткий Низверженец»", text="Keter. 6/6. Ненавидит всё живое.", type=ANOMALY, cost=6, atk=6, hp=6, effect=None, effectValue=0, scpClass="Keter"),
    dict(id=18, code="instability", name="Нестабильность реальности", text="Событие Разлома: 1 урон всем юнитам противника.", type=PROTOCOL, cost=2, atk=0, hp=0, effect="aoeEnemy", effectValue=1, scpClass=""),
    dict(id=19, code="whisper", name="Шёпот из-за барьера", text="Событие Разлома: 3 урона по Зоне-19.", type=PROTOCOL, cost=2, atk=0, hp=0, effect="damageFace", effectValue=3, scpClass=""),
]
DEF_BY_ID = {c["id"]: c for c in CARDS}

PLAYER_TABLE = [(1, 3), (2, 3), (3, 3), (4, 2), (5, 3), (6, 2), (7, 2), (8, 2), (9, 3), (10, 2)]
AI_TABLE = [(11, 3), (12, 3), (13, 2), (14, 3), (15, 2), (16, 2), (17, 1), (18, 4), (19, 4)]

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
    }


def _unit_view(u):
    d = DEF_BY_ID[u["defId"]]
    return {
        "uid": u["uid"], "defId": u["defId"], "code": d["code"], "name": d["name"],
        "type": d["type"], "scpClass": d["scpClass"], "atk": u["atk"],
        "hp": u["hp"], "maxHp": u["maxHp"],
        "canAttack": u["canAttack"], "stunned": u["stunned"],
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


class Engine:
    """Та же семантика, что у C++ Engine (nlohmann-подобный JSON не нужен)."""

    VERSION = "isipi-protocol-python/1.0.0"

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
                    f"{killed} сотрудник(а) пали" if is_player else f"{killed} аномали(й) сдержано",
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
            u = {
                "uid": self._next_uid, "defId": defn["id"], "atk": defn["atk"],
                "hp": defn["hp"], "maxHp": defn["hp"],
                "canAttack": True, "stunned": False,
            }
            self._next_uid += 1
            p.field.append(u)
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
            my_atk, d_atk = me["atk"], tgt["atk"]
            me["hp"] -= d_atk
            tgt["hp"] -= my_atk
            self._log_event("attack", "Юнит игрока атакует вражеский юнит")
            self._cleanup_dead()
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
            u = {
                "uid": self._next_uid, "defId": defn["id"], "atk": defn["atk"],
                "hp": defn["hp"], "maxHp": defn["hp"],
                "canAttack": True, "stunned": False,
            }
            self._next_uid += 1
            a.field.append(u)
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
                me["hp"] -= tgt["atk"]
                tgt["hp"] -= me["atk"]
                name = DEF_BY_ID[me["defId"]]["name"]
                self._log_event("ai_attack", f"{name} атакует сотрудника")
                self._cleanup_dead()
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
                "deckCount": len(s.deck),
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
