# -*- coding: utf-8 -*-
"""ИСИПИ · Протокол Удержания — чистый Python-движок (fallback для Android).

Точный порт правил из cpp/src/engine.cpp («Бакуган»-формат: только SCP, типы карт,
классы SCP и HP убраны; победа — первым захватить 3 вратные карты).
Сигнатуры совпадают с engine_bridge.Engine, поэтому UI не замечает разницы.
Семантика событий и формы JSON-снимка совпадают с C++-версией.
"""
from __future__ import annotations

import json
import random
from typing import Any, Dict, List, Optional, Tuple

# ---------- каталог Бакуган-SCP (единственный тип карты, без классов) ----------
BATTLERS: List[Dict[str, Any]] = [
    # ---- Фонд (сдерживаемые) ----
    dict(id=1,  code="scp999",  name="SCP-999 «Тыквенный джек»", text="Дружелюбная слизь. Всегда счастлива. Наверное.", attr="Aquos",    gPower=500),
    dict(id=2,  code="scp055",  name="SCP-055 «Несуществующий»", text="Его не существует. Оттого страшно.",             attr="Ventus",   gPower=550),
    dict(id=3,  code="scp1471", name="SCP-1471 «Мишка Тедди»",   text="Врагам снится один и тот же сон.",              attr="Darkus",   gPower=600),
    dict(id=4,  code="scp073",  name="SCP-073 «Каин»",           text="Говорит с Богом. Отдаёт приказы.",              attr="Pyrus",    gPower=650),
    dict(id=5,  code="scp372",  name="SCP-372 «Невидимка»",      text="Чешуя отражает всё: свет, взгляд, судьбу.",     attr="Haos",     gPower=700),
    dict(id=6,  code="scp079",  name="SCP-079 «Разум»",          text="Знает каждый порт Зоны. И недолюбливает вас.",  attr="Ventus",   gPower=750),
    dict(id=7,  code="scp343",  name="SCP-343 «Бог»",            text="Всемогущ. Добр. Пациент Б.",                    attr="Haos",     gPower=900),
    # ---- Разлом (вырвавшиеся) ----
    dict(id=20, code="scp173",  name="SCP-173 «Скульптура»",     text="Неподвижен, пока вы смотрите.",                 attr="Subterra", gPower=500),
    dict(id=21, code="scp049",  name="SCP-049 «Чумной Доктор»",  text="Лечит всех. Навечно.",                          attr="Darkus",   gPower=550),
    dict(id=22, code="scp3008", name="SCP-3008 «Гигант IKEA»",   text="Сборка обязательна. Выхода нет.",               attr="Subterra", gPower=650),
    dict(id=23, code="scp087",  name="SCP-087-1 «Существо лестницы»", text="Не смотрите вниз.",                        attr="Ventus",   gPower=650),
    dict(id=24, code="scp096",  name="SCP-096 «Скромник»",       text="Не показывайте ему лицо.",                      attr="Haos",     gPower=700),
    dict(id=25, code="scp106",  name="SCP-106 «Старик»",         text="Приходит сквозь стены и лужи слизи.",           attr="Aquos",    gPower=750),
    dict(id=26, code="scp682",  name="SCP-682 «Жёсткий Низверженец»", text="Ненавидит всё живое. Сгорает за двоих.",    attr="Pyrus",    gPower=900),
]
DEF_BY_ID = {b["id"]: b for b in BATTLERS}

# ---------- вратные карты (6 кругов усиления; порядок Pyrus, Aquos, Ventus, Subterra, Haos, Darkus) ----------
ATTR_ORDER = ["Pyrus", "Aquos", "Ventus", "Subterra", "Haos", "Darkus"]
GATES: List[Dict[str, Any]] = [
    dict(name="Врата Нулевой камеры",   boosts={"Pyrus": 150, "Aquos": 100, "Ventus": 150, "Subterra": 100, "Haos": 150, "Darkus": 100}),
    dict(name="Врата Тихой комнаты",    boosts={"Pyrus": 100, "Aquos": 200, "Ventus": 100, "Subterra": 200, "Haos": 100, "Darkus": 200}),
    dict(name="Врата Сибирского склада",boosts={"Pyrus":   0, "Aquos":   0, "Ventus": 150, "Subterra": 300, "Haos":   0, "Darkus":   0}),
    dict(name="Врата Зала 035",         boosts={"Pyrus": 100, "Aquos": 150, "Ventus": 250, "Subterra":  50, "Haos": 150, "Darkus": 100}),
    dict(name="Врата Чёрного хода",     boosts={"Pyrus": 200, "Aquos":  50, "Ventus":  50, "Subterra": 200, "Haos":  50, "Darkus": 100}),
    dict(name="Врата Северного склада", boosts={"Pyrus": 250, "Aquos":   0, "Ventus": 100, "Subterra":   0, "Haos": 100, "Darkus": 150}),
    dict(name="Врата Барьера",          boosts={"Pyrus":  50, "Aquos": 250, "Ventus": 150, "Subterra":  50, "Haos": 100, "Darkus": 200}),
    dict(name="Врата Зоны-19",          boosts={"Pyrus": 150, "Aquos": 150, "Ventus": 150, "Subterra": 150, "Haos": 150, "Darkus": 150}),
    dict(name="Врата К-7",              boosts={"Pyrus": 300, "Aquos": 100, "Ventus":  50, "Subterra": 100, "Haos": 200, "Darkus":  50}),
    dict(name="Врата Рассвета",         boosts={"Pyrus": 100, "Aquos":  50, "Ventus": 200, "Subterra": 100, "Haos": 300, "Darkus":   0}),
]

PLAYER_ROSTER = [1, 2, 3, 4, 5, 6, 7]
AI_ROSTER = [20, 21, 22, 23, 24, 25, 26]
TEAM_SIZE = 5
GATES_TO_WIN = 3
GATES_ON_FIELD = 2

ATTR_ADVANTAGE = {
    ("Pyrus", "Ventus"),
    ("Ventus", "Subterra"),
    ("Subterra", "Pyrus"),
    ("Aquos", "Pyrus"),
    ("Haos", "Darkus"),
    ("Darkus", "Haos"),
}


def attr_power_bonus(mine: Optional[str], theirs: Optional[str]) -> int:
    if not mine or not theirs:
        return 0
    return 100 if (mine, theirs) in ATTR_ADVANTAGE else 0


def battler_final_power(battler: Dict[str, Any], gate: Dict[str, Any], opposing_attr: Optional[str]) -> int:
    total = battler["gPower"]
    total += attr_power_bonus(battler["attr"], opposing_attr)
    total += gate["boosts"].get(battler["attr"], 0)
    return total


def _battler_view(deft: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "defId": deft["id"], "code": deft["code"], "name": deft["name"],
        "text": deft["text"], "attr": deft["attr"], "gPower": deft["gPower"],
    }


def _unit_view(u: Dict[str, Any]) -> Dict[str, Any]:
    d = DEF_BY_ID[u["defId"]]
    return {
        "uid": u["uid"], "defId": d["id"], "name": d["name"],
        "attr": d["attr"], "gPower": d["gPower"], "text": d["text"],
    }


class _Side:
    def __init__(self) -> None:
        self.gates = 0
        self.roster: List[int] = []
        self.remaining: List[int] = []
        self.used: List[int] = []


class Engine:
    """Та же семантика, что у C++ Engine (JSON-совместимый снимок)."""

    VERSION = "isipi-protocol-python/3.0.0"

    def __init__(self, difficulty: int = 2, seed: int = 0):
        self.difficulty = int(difficulty)
        self._rng = random.Random(seed if seed else None)
        self.player = _Side()
        self.ai = _Side()
        self.player.roster = list(PLAYER_ROSTER)
        self.ai.roster = list(AI_ROSTER)
        self._rng.shuffle(self.player.roster)
        self._rng.shuffle(self.ai.roster)
        self.player.remaining = self.player.roster[:TEAM_SIZE]
        self.ai.remaining = self.ai.roster[:TEAM_SIZE]
        self.units: List[Dict[str, Any]] = []
        self.field: List[Dict[str, Any]] = []
        self.turn = 1
        self._winner = 0
        self._next_uid = 1
        self._events: List[Dict[str, str]] = []
        self._spawn_gate_if_needed()
        self._spawn_gate_if_needed()
        self._log_event("game_start", "Матч начался: Фонд против Разлома")
        self._check_winner()

    # ---------------- события / лог ----------------
    def _log_event(self, etype: str, msg: str):
        self._events.append({"type": etype, "msg": msg})

    def poll_events(self) -> List[Dict[str, str]]:
        events = self._events
        self._events = []
        return events

    # ---------------- врата ----------------
    def _spawn_gate_if_needed(self):
        while len(self.field) < GATES_ON_FIELD:
            if not self.player.remaining and not self.ai.remaining and not self.field:
                return
            on_field = {g["defIndex"] for g in self.field}
            candidates = [i for i in range(len(GATES)) if i not in on_field]
            pick = self._rng.choice(candidates) if candidates else self._rng.randrange(len(GATES))
            self.field.append({"defIndex": pick, "playerUid": -1, "aiUid": -1})
            self._log_event("gate_spawn", f"На столе: {GATES[pick]['name']}")
            if len(self.field) >= GATES_ON_FIELD:
                break

    def _find_unit(self, uid: int) -> Optional[Dict[str, Any]]:
        for u in self.units:
            if u["uid"] == uid:
                return u
        return None

    def _remove_units(self, uids: List[int]):
        self.units = [u for u in self.units if u["uid"] not in uids]

    def _maybe_resolve_gate(self, field_index: int):
        if field_index < 0 or field_index >= len(self.field):
            return
        g = self.field[field_index]
        if g["playerUid"] == -1 or g["aiUid"] == -1:
            return
        pu = self._find_unit(g["playerUid"])
        au = self._find_unit(g["aiUid"])
        if pu is None or au is None:
            return
        pd = DEF_BY_ID[pu["defId"]]
        ad = DEF_BY_ID[au["defId"]]
        gd = GATES[g["defIndex"]]

        p_gain = battler_final_power(pd, gd, ad["attr"])
        a_gain = battler_final_power(ad, gd, pd["attr"])
        self._log_event("battle", f"{pd['name']} ({p_gain}) против {ad['name']} ({a_gain}) на «{gd['name']}»")

        if p_gain > a_gain:
            winner_side = 0
        elif a_gain > p_gain:
            winner_side = 1
        else:
            heads = self._rng.randrange(2) == 0
            winner_side = 0 if heads else 1
            self._log_event("baku_core", "Бакт-ядро решает: врата уходят Фонду" if heads
                            else "Бакт-ядро решает: врата уходят Разлому")

        if winner_side == 0:
            self.player.gates += 1
        else:
            self.ai.gates += 1
        self.player.used.append(pu["defId"])
        self.ai.used.append(au["defId"])
        who = "Фонд" if winner_side == 0 else "Разлом"
        self._log_event("gate_captured", f"{who} забирает «{gd['name']}» ({p_gain}:{a_gain})")
        self._check_winner()   # матч может завершиться прямо здесь

        self._remove_units([pu["uid"], au["uid"]])
        del self.field[field_index]
        self._spawn_gate_if_needed()

    # ---------------- слепой выбор Разлома ----------------
    def _choose_ai_move(self) -> Dict[str, Any]:
        a = self.ai
        if not a.remaining:
            return {"candidates": [], "valid": False}
        cands: List[Dict[str, Any]] = []
        for b_idx, def_id in enumerate(a.remaining):
            bd = DEF_BY_ID[def_id]
            for g_idx, g in enumerate(self.field):
                if g["aiUid"] != -1:
                    continue
                gd = GATES[g["defIndex"]]
                my_total = battler_final_power(bd, gd, None)
                score = 0
                if g["playerUid"] != -1:
                    pu = self._find_unit(g["playerUid"])
                    if pu is not None:
                        pd = DEF_BY_ID[pu["defId"]]
                        p_total = battler_final_power(pd, gd, bd["attr"])
                        m_total = battler_final_power(bd, gd, pd["attr"])
                        score = m_total - p_total
                        if self.difficulty >= 3:
                            score = (10000 + score) if score > 0 else score
                else:
                    score = my_total // 3
                    if self.difficulty >= 3:
                        score += 50
                cands.append({"defId": def_id, "gateDefIndex": g["defIndex"], "score": score})
        if not cands:
            return {"candidates": [], "valid": False}
        if self.difficulty <= 1:
            self._rng.shuffle(cands)
        else:
            cands.sort(key=lambda c: -c["score"])
        return {"candidates": cands, "valid": True}

    def _execute_ai_move(self, pick: Dict[str, Any]):
        a = self.ai
        for cand in pick["candidates"]:
            if cand["defId"] not in a.remaining:
                continue
            gi = -1
            for i, g in enumerate(self.field):
                if g["defIndex"] == cand["gateDefIndex"] and g["aiUid"] == -1:
                    gi = i
                    break
            if gi == -1:
                continue
            def_id = cand["defId"]
            a.remaining.remove(def_id)
            u = {"uid": self._next_uid, "defId": def_id, "side": 1}
            self._next_uid += 1
            self.units.append(u)
            self.field[gi]["aiUid"] = u["uid"]
            self._log_event("ai_deploy", f"Разлом выводит: {DEF_BY_ID[def_id]['name']}")
            self._maybe_resolve_gate(gi)
            self._spawn_gate_if_needed()
            return
        self._log_event("ai_pass", "Разлом не может вывести никого")

    # ---------------- ход игрока ----------------
    def deploy(self, battler_index: int, gate_field_index: int) -> bool:
        self._check_winner()
        if self._winner:
            return False
        p = self.player
        if battler_index < 0 or battler_index >= len(p.remaining):
            return False
        if gate_field_index < 0 or gate_field_index >= len(self.field):
            return False
        g = self.field[gate_field_index]
        if g["playerUid"] != -1:
            self._log_event("error", "Ваша ячейка на этих вратах занята")
            return False

        # Разлом выбирает ход ЗАРАНЕЕ (слепо), не видя моего вывода
        ai_pick = self._choose_ai_move() if not self._winner else {"candidates": [], "valid": False}

        def_id = p.remaining[battler_index]
        del p.remaining[battler_index]
        u = {"uid": self._next_uid, "defId": def_id, "side": 0}
        self._next_uid += 1
        self.units.append(u)
        g["playerUid"] = u["uid"]
        self._log_event("deploy", f"Фонд выводит: {DEF_BY_ID[def_id]['name']}")

        self._maybe_resolve_gate(gate_field_index)
        self._spawn_gate_if_needed()

        if not self._winner and ai_pick["valid"]:
            self._execute_ai_move(ai_pick)

        if not self._winner:
            self.turn += 1
        self._check_winner()
        return True

    # ---------------- конец матча ----------------
    def _side_exhausted(self, side: int) -> bool:
        s = self.player if side == 0 else self.ai
        if s.remaining:
            return False
        for g in self.field:
            uid = g["playerUid"] if side == 0 else g["aiUid"]
            if uid != -1:
                return False
        return True

    def _check_winner(self):
        if self._winner:
            return
        if self.player.gates >= GATES_TO_WIN:
            self._winner = 1
        elif self.ai.gates >= GATES_TO_WIN:
            self._winner = 2
        elif not self.player.remaining and not self.ai.remaining:
            # резервы пусты — сравниваем врата
            if self.player.gates > self.ai.gates:
                self._winner = 1
            elif self.ai.gates > self.player.gates:
                self._winner = 2
            else:
                self._winner = 3
        elif self._side_exhausted(0) or self._side_exhausted(1):
            if self.player.gates > self.ai.gates:
                self._winner = 1
            elif self.ai.gates > self.player.gates:
                self._winner = 2
            else:
                self._winner = 3
        else:
            return
        if self._winner == 1:
            self._log_event("game_over", "Фонд забрал 3 врата. Разлом сдержан.")
        elif self._winner == 2:
            self._log_event("game_over", "Разлом забрал 3 врата. Зона-19 вырвалась наружу.")
        else:
            self._log_event("game_over", "Бакуганы сгорели, врата поделены поровну. Ничья.")

    # ---------------- снимок состояния ----------------
    def state(self) -> Dict[str, Any]:
        field_view = []
        for i, g in enumerate(self.field):
            gd = GATES[g["defIndex"]]
            pu = self._find_unit(g["playerUid"]) if g["playerUid"] != -1 else None
            au = self._find_unit(g["aiUid"]) if g["aiUid"] != -1 else None
            field_view.append({
                "index": i,
                "name": gd["name"],
                "boosts": dict(gd["boosts"]),
                "playerBattler": _unit_view(pu) if pu else None,
                "aiBattler": _unit_view(au) if au else None,
            })
        return {
            "turn": self.turn,
            "winner": self._winner,
            "phase": "player" if self._winner == 0 else "gameover",
            "gatesToWin": GATES_TO_WIN,
            "player": {
                "gates": self.player.gates,
                "rosterSize": len(self.player.roster),
                "usedCount": len(self.player.used),
                "remaining": [_battler_view(DEF_BY_ID[cid]) for cid in self.player.remaining],
            },
            "ai": {
                "gates": self.ai.gates,
                "rosterSize": len(self.ai.roster),
                "remainingCount": len(self.ai.remaining),
                "usedCount": len(self.ai.used),
            },
            "field": field_view,
        }

    def winner(self) -> int:
        return self._winner

    def turn_count(self) -> int:
        return self.turn

    def close(self):
        pass


def _greedy_step(e: "Engine") -> bool:
    """Зеркало chooseAiMove для игрока: лучший ход по той же эвристике."""
    s = e.state()
    best = None
    for b_idx, bd in enumerate(s["player"]["remaining"]):
        for g in s["field"]:
            if g["playerBattler"]:
                continue
            gd = g["boosts"]
            my_total = bd["gPower"] + gd.get(bd["attr"], 0)
            score = my_total // 3
            opp = g["aiBattler"]
            if opp:
                o_def = DEF_BY_ID[opp["defId"]]
                a_total = battler_final_power(o_def, GATES[g.get("defIndex", 0)] if False else {"boosts": gd}, bd["attr"])
                m_total = battler_final_power(bd, {"boosts": gd}, o_def["attr"])
                score = m_total - a_total
            if best is None or score > best[0]:
                best = (score, b_idx, g["index"])
    if best is None:
        return False
    return e.deploy(best[1], best[2])


if __name__ == "__main__":
    # самопроверка: жадные зеркальные игры доигрываются до победителя
    import sys
    ok = True
    for difficulty in (1, 2, 3):
        w = l = d = 0
        for seed in range(1, 61):
            e = Engine(difficulty=difficulty, seed=seed)
            guard = 0
            while not e.winner() and guard < 100:
                guard += 1
                if not _greedy_step(e):
                    break
            w += e.winner() == 1
            l += e.winner() == 2
            d += e.winner() == 3
            if not e.winner():
                print(f"STUCK difficulty={difficulty} seed={seed}", file=sys.stderr)
                ok = False
    print("fallback autoplay:", "OK" if ok else "FAILED")
    print("json ok:", bool(json.dumps(Engine(seed=1).state())))
    sys.exit(0 if ok else 1)
