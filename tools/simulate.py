"""Проверка баланса: партии ИИ против ИИ.

Запуск:  python -m tools.simulate --games 400
"""
from __future__ import annotations

import argparse
from collections import Counter

from game.ai import run_ai_game


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=200)
    parser.add_argument("--max-steps", type=int, default=900)
    args = parser.parse_args()

    wins: Counter[int | None] = Counter()
    turns: list[int] = []
    stuck = 0
    for seed in range(args.games):
        game = run_ai_game(seed, max_steps=args.max_steps)
        if not game.over:
            stuck += 1
        wins[game.winner] += 1
        turns.append(game.turn_counter)

    total = args.games
    print(f"Партий: {total}")
    print(f"Победа первого: {wins[0]} ({wins[0] / total:.1%})")
    print(f"Победа второго: {wins[1]} ({wins[1] / total:.1%})")
    print(f"Ничьи:          {wins[None] - stuck} ({wins[None] / total:.1%})")
    print(f"Без результата: {stuck}")
    turns.sort()
    print(f"Ходов (полуходов): среднее {sum(turns) / len(turns):.1f}, "
          f"медиана {turns[len(turns) // 2]}, макс {turns[-1]}")
    print(f"Раундов в среднем: {sum((t + 1) // 2 for t in turns) / len(turns):.1f}")


if __name__ == "__main__":
    main()
