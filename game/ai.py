"""Простой, но осмысленный ИИ: жадный выбор карт и разумных атак.

ИИ не «подглядывает» под рубашку ловушек: он оценивает только открытую
информацию, поэтому игрок может обмануть его ловушкой.
"""
from __future__ import annotations

from .cards import CARD_BUFF, CARD_CHARACTER, CARD_TRAP, MIN_STAT, STAT_STEP, ZONES
from .engine import Character, Event, Game, RuleError


class SimpleAI:
    """Игрок-компьютер. `step()` делает одно действие за вызов."""

    def __init__(self, game: Game, player: int = 1) -> None:
        self.game = game
        self.player = player

    # ------------------------------------------------------------------
    # Публичная точка входа
    # ------------------------------------------------------------------
    def step(self) -> list[Event] | None:
        """Одно действие. None — ИИ больше ничего не делает в этот ход."""
        g = self.game
        if g.over or g.active != self.player:
            return None
        events = self._try_play()
        if events:
            return events
        attacker, target = self._choose_attack()
        if attacker is not None and target is not None:
            try:
                return g.attack(self.player, attacker.uid, target.uid)
            except RuleError:
                return None
        return None

    # ------------------------------------------------------------------
    # Розыгрыш карт
    # ------------------------------------------------------------------
    def _try_play(self) -> list[Event]:
        best: tuple[float, object, int | None] | None = None
        for card in list(self.game.players[self.player].hand):
            if card.cost > self.game.players[self.player].energy:
                continue
            if card.kind == CARD_CHARACTER:
                for zone in range(len(ZONES)):
                    if not self.game.can_play(self.player, card, zone)[0]:
                        continue
                    score = self._character_score(card, zone)
                    if best is None or score > best[0]:
                        best = (score, card, zone)
            elif card.kind == CARD_TRAP:
                for zone in range(len(ZONES)):
                    if not self.game.can_play(self.player, card, zone)[0]:
                        continue
                    score = self._trap_score(zone) - 40
                    if best is None or score > best[0]:
                        best = (score, card, zone)
            elif card.kind == CARD_BUFF:
                if card.target == "none":
                    if self.game.can_play(self.player, card)[0]:
                        score = self._global_buff_score(card)
                        if score > 0 and (best is None or score > best[0]):
                            best = (score, card, None)
                else:
                    for zone in range(len(ZONES)):
                        if not self.game.can_play(self.player, card, zone)[0]:
                            continue
                        score = self._buff_score(card, zone)
                        if score > 0 and (best is None or score > best[0]):
                            best = (score, card, zone)
        if best is None:
            return []
        _, card, zone = best
        try:
            return self.game.play_card(self.player, card, zone)
        except RuleError:
            return []

    def _character_score(self, card, zone: int) -> float:
        g = self.game
        zone_def = ZONES[zone]
        attack = card.attack
        if card.element is not None and zone_def.element == card.element:
            attack *= 2
        score = attack * 1.0 + card.health * 0.55 - card.cost * 30
        # Бонус за то, что зона совпадает со стихией: она ценная, враг захочет её занять.
        if card.element is not None and zone_def.element == card.element:
            score += 250
        # Небольшой штраф за выставление под удар очень сильного врага.
        danger = max((g.effective_attack(c) for c in g.board_characters(1 - self.player)), default=0)
        if danger >= card.health:
            score -= 150
        return score

    def _trap_score(self, zone: int) -> float:
        g = self.game
        zs = g.players[self.player].zones[zone]
        char = zs.character
        if char is None:
            return 60
        return 120 + g.effective_attack(char) * 0.3 + char.health * 0.2

    def _buff_score(self, card, zone: int) -> float:
        g = self.game
        char = g.players[self.player].zones[zone].character
        if char is None:
            return -1
        value = g.effective_attack(char) + char.health * 0.5
        if card.effect == "attack_up":
            gain = card.amount * (2 if g.zone_bonus(char) else 1)
            return 120 + gain * 0.8
        if card.effect == "health_up":
            return 100 + card.amount * 0.5
        if card.effect == "double_strike":
            ready = char.attacks_left > 0 and char.summoned_turn < g.turn_counter
            return 200 + value * 0.4 if ready else -1
        if card.effect == "shield":
            return 120 + value * 0.3
        if card.effect == "heal":
            missing = char.max_health - char.health
            if missing <= 0:
                return -1
            return 100 + min(card.amount, missing) * 0.6
        return 80

    def _global_buff_score(self, card) -> float:
        chars = self.game.board_characters(self.player)
        if not chars:
            return -1
        return 90 + card.amount * 0.4 * len(chars)

    # ------------------------------------------------------------------
    # Атака
    # ------------------------------------------------------------------
    def _choose_attack(self) -> tuple[Character | None, Character | None]:
        g = self.game
        enemies = g.board_characters(1 - self.player)
        if not enemies:
            return None, None
        best_score = 0.0
        best_pair: tuple[Character, Character] | None = None
        for attacker in g.board_characters(self.player):
            if attacker.attacks_left <= 0 or attacker.summoned_turn >= g.turn_counter:
                continue
            for target in enemies:
                score = self._attack_score(attacker, target)
                if score > best_score:
                    best_score = score
                    best_pair = (attacker, target)
        if best_pair is None:
            return None, None
        return best_pair

    def _attack_score(self, attacker: Character, target: Character) -> float:
        g = self.game
        damage = g.effective_attack(attacker)
        if target.shield:
            damage = int(damage / 2)
        kills = damage >= target.health
        counter = max(
            MIN_STAT,
            int(round(g.effective_attack(target) / 2 / STAT_STEP)) * STAT_STEP,
        )
        if attacker.shield:
            counter = int(counter / 2)
        dies = counter >= attacker.health

        score = min(damage, target.health) * 0.9
        if kills:
            score += 900 + g.effective_attack(target) * 0.55
        if dies:
            score -= 1100 + g.effective_attack(attacker) * 0.4
        else:
            score -= counter * 0.55
        return score


def run_ai_game(seed: int, max_steps: int = 600) -> Game:
    """Полная партия ИИ против ИИ — для проверки баланса."""
    game = Game(seed=seed)
    agents = {0: SimpleAI(game, 0), 1: SimpleAI(game, 1)}
    steps = 0
    while not game.over and steps < max_steps:
        events = agents[game.active].step()
        if events is None:
            game.end_turn()
        steps += 1
    return game
