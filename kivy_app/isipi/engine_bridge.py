# -*- coding: utf-8 -*-
"""ctypes-мост к движку libisipi (C++ ядро «ИСИПИ · Протокол Удержания»).

Поиск библиотеки по порядку:
  1. переменная окружения ISIPI_ENGINE (полный путь к .so/.dylib/.dll)
  2. ../cpp/build/libisipi.so относительно этого файла
  3. libisipi в системных путях (ldconfig)
Если библиотека не найдена — поднимается EngineUnavailable с подсказкой по сборке.
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
from typing import Any, Dict, List, Optional


class EngineUnavailable(RuntimeError):
    pass


_CANDIDATES = [
    os.environ.get("ISIPI_ENGINE"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "cpp", "build", "libisipi.so"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "cpp", "build", "libisipi.dylib"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "cpp", "build", "isipi.dll"),
    "libisipi.so",
    "libisipi.dylib",
    "isipi.dll",
]


def _load_lib():
    errors = []
    for path in _CANDIDATES:
        if not path:
            continue
        try:
            if not os.path.exists(path) and os.path.sep in path:
                errors.append(f"нет файла: {path}")
                continue
            return ctypes.CDLL(path)
        except OSError as e:  # noqa: PERF203
            errors.append(f"{path}: {e}")
    raise EngineUnavailable(
        "Не удалось загрузить libisipi.\n"
        "Соберите движок:\n"
        "  cd cpp && make            # или: cmake -B build && cmake --build build\n"
        "Либо задайте путь: ISIPI_ENGINE=/путь/к/libisipi.so\n"
        "Детали: " + "; ".join(errors)
    )


def load_engine():
    lib = _load_lib()
    lib.isipi_engine_new.restype = ctypes.c_void_p
    lib.isipi_engine_new.argtypes = [ctypes.c_int, ctypes.c_uint]
    lib.isipi_engine_delete.argtypes = [ctypes.c_void_p]
    lib.isipi_engine_state.restype = ctypes.c_char_p
    lib.isipi_engine_state.argtypes = [ctypes.c_void_p]
    lib.isipi_engine_poll_events.restype = ctypes.c_char_p
    lib.isipi_engine_poll_events.argtypes = [ctypes.c_void_p]
    lib.isipi_engine_play_card.restype = ctypes.c_int
    lib.isipi_engine_play_card.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.isipi_engine_attack.restype = ctypes.c_int
    lib.isipi_engine_attack.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    lib.isipi_engine_end_turn.argtypes = [ctypes.c_void_p]
    lib.isipi_engine_winner.restype = ctypes.c_int
    lib.isipi_engine_winner.argtypes = [ctypes.c_void_p]
    lib.isipi_engine_turn.restype = ctypes.c_int
    lib.isipi_engine_turn.argtypes = [ctypes.c_void_p]
    lib.isipi_free_string.argtypes = [ctypes.c_char_p]
    lib.isipi_engine_version.restype = ctypes.c_char_p
    return lib


class Engine:
    """Тонкая Python-обёртка над C++ Engine. Победитель: 0=игра идёт, 1=Фонд, 2=Разлом, 3=ничья."""

    WINNER_NONE, WINNER_PLAYER, WINNER_AI, WINNER_DRAW = 0, 1, 2, 3

    def __init__(self, difficulty: int = 2, seed: int = 0):
        self._lib = load_engine()
        self._h = self._lib.isipi_engine_new(int(difficulty), int(seed) & 0xFFFFFFFF)
        if not self._h:
            raise EngineUnavailable("isipi_engine_new вернул NULL")

    # ---------- состояние ----------
    def state(self) -> Dict[str, Any]:
        raw = self._lib.isipi_engine_state(self._h)
        return json.loads(raw.decode("utf-8")) if raw else {}

    def poll_events(self) -> List[Dict[str, str]]:
        raw = self._lib.isipi_engine_poll_events(self._h)
        return json.loads(raw.decode("utf-8")) if raw else []

    def winner(self) -> int:
        return int(self._lib.isipi_engine_winner(self._h))

    def turn(self) -> int:
        return int(self._lib.isipi_engine_turn(self._h))

    @staticmethod
    def version() -> str:
        try:
            lib = load_engine()
            v = lib.isipi_engine_version()
            return v.decode("utf-8") if v else "unknown"
        except EngineUnavailable:
            return "engine-not-found"

    # ---------- действия игрока ----------
    def play_card(self, hand_index: int) -> bool:
        return bool(self._lib.isipi_engine_play_card(self._h, int(hand_index)))

    def attack(self, attacker_uid: int, target_uid: int = -1) -> bool:
        return bool(self._lib.isipi_engine_attack(self._h, int(attacker_uid), int(target_uid)))

    def end_turn(self) -> None:
        self._lib.isipi_engine_end_turn(self._h)

    # ---------- уборка ----------
    def close(self) -> None:
        h: Optional[int] = getattr(self, "_h", None)
        if h:
            self._lib.isipi_engine_delete(h)
            self._h = None

    def __del__(self):  # noqa: D105
        try:
            self.close()
        except Exception:
            pass

    def __enter__(self) -> "Engine":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
