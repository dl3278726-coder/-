"""Проверки правил игры (без Kivy). Запуск: python -m unittest discover -s tests -v"""
from __future__ import annotations

import unittest

from game.ai import run_ai_game
from game.cards import (
    ABILITIES,
    CARDS_BY_ID,
    CHARACTERS,
    DECK,
    DECK_ABILITIES,
    DECK_CHARACTERS,
    MIN_STAT,
    ZONES,
    Element,
)
from game.engine import Character, Game, RuleError, snap


def new_game(seed: int = 1) -> Game:
    return Game(seed=seed)


def force_character(
    game: Game, player: int, zone: int, card_id: str, *, ready: bool = True
) -> int:
    """Поставить персонажа напрямую, минуя руку и энергию (для тестов)."""
    game._uid += 1
    char = Character(
        uid=game._uid,
        card=CARDS_BY_ID[card_id],
        owner=player,
        zone=zone,
        summoned_turn=0 if ready else game.turn_counter,
    )
    game.players[player].zones[zone].character = char
    return char.uid


def set_trap(game: Game, player: int, zone: int, card_id: str) -> None:
    game.players[player].zones[zone].trap = CARDS_BY_ID[card_id]
    game.players[player].zones[zone].trap_owner = player


class DeckTests(unittest.TestCase):
    def test_deck_size_and_composition(self) -> None:
        self.assertEqual(len(DECK), 16)
        self.assertEqual(len(CHARACTERS), DECK_CHARACTERS)
        self.assertEqual(len(ABILITIES), DECK_ABILITIES)
        self.assertEqual(sum(1 for c in DECK if c.is_character), 6)
        self.assertEqual(sum(1 for c in DECK if c.is_buff), 6)
        self.assertEqual(sum(1 for c in DECK if c.is_trap), 4)

    def test_character_stats_are_multiples_of_250(self) -> None:
        for card in CHARACTERS:
            self.assertGreaterEqual(card.attack, MIN_STAT, card.name)
            self.assertGreaterEqual(card.health, MIN_STAT, card.name)
            self.assertEqual(card.attack % MIN_STAT, 0, card.name)
            self.assertEqual(card.health % MIN_STAT, 0, card.name)

    def test_every_element_has_a_zone(self) -> None:
        zone_elements = {zone.element for zone in ZONES}
        for element in Element:
            self.assertIn(element, zone_elements)

    def test_snap_clamps_to_minimum(self) -> None:
        self.assertEqual(snap(0), 250)
        self.assertEqual(snap(120), 250)
        self.assertEqual(snap(375), 500)
        self.assertEqual(snap(1000), 1000)


class ZoneBonusTests(unittest.TestCase):
    def test_attack_doubles_in_native_zone(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 0, "ignis")  # Вулкан — Огонь
        char = game.find_character(uid)
        self.assertTrue(game.zone_bonus(char))
        self.assertEqual(game.effective_attack(char), 1000)

    def test_attack_not_doubled_elsewhere(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 1, "ignis")  # Ледник — не Огонь
        char = game.find_character(uid)
        self.assertFalse(game.zone_bonus(char))
        self.assertEqual(game.effective_attack(char), 500)

    def test_health_does_not_double(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 0, "ignis")
        self.assertEqual(game.find_character(uid).max_health, 750)


class TurnTests(unittest.TestCase):
    def test_energy_grows_and_second_player_compensation(self) -> None:
        game = new_game()
        self.assertEqual(game.players[0].energy, 2)
        self.assertEqual(game.players[1].energy, 1)
        game.end_turn()
        self.assertEqual(game.players[1].energy, 3)
        self.assertEqual(game.players[0].energy, 2)

    def test_hand_starts_with_four_cards(self) -> None:
        game = new_game()
        self.assertEqual(len(game.players[0].hand), 4)
        self.assertEqual(len(game.players[1].hand), 4)

    def test_cannot_play_out_of_turn(self) -> None:
        game = new_game()
        with self.assertRaises(RuleError):
            game.play_card(1, game.players[1].hand[0])

    def test_character_cannot_attack_when_just_played(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 0, "ignis", ready=False)
        enemy_uid = force_character(game, 1, 0, "frosta")
        ok, reason = game.can_attack(0, uid, enemy_uid)
        self.assertFalse(ok)
        self.assertIn("только что", reason)

    def test_attack_after_turn_cycle(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 1, "ignis")
        enemy_uid = force_character(game, 1, 0, "frosta")
        ok, _ = game.can_attack(0, uid, enemy_uid)
        self.assertTrue(ok)
        game.attack(0, uid, enemy_uid)
        ok, reason = game.can_attack(0, uid, enemy_uid)
        self.assertFalse(ok)
        self.assertIn("атаковал", reason)


class CombatTests(unittest.TestCase):
    def _duel(self, zone_att: int = 1, zone_def: int = 1) -> tuple[Game, int, int]:
        game = new_game()
        uid = force_character(game, 0, zone_att, "ignis")
        enemy_uid = force_character(game, 1, zone_def, "frosta")
        game.active = 0
        return game, uid, enemy_uid

    def test_damage_equals_attack(self) -> None:
        game, uid, enemy_uid = self._duel()
        game.attack(0, uid, enemy_uid)
        self.assertEqual(game.find_character(enemy_uid).health, 1000 - 500)

    def test_counterattack_is_half_attack(self) -> None:
        game, uid, enemy_uid = self._duel()
        game.attack(0, uid, enemy_uid)
        # Фроста в Леднике: сила 500, контрудар 250
        self.assertEqual(game.find_character(uid).health, 750 - 250)

    def test_doubled_character_kills(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 2, "silva")  # Чаща — Лес, сила 1500
        enemy_uid = force_character(game, 1, 3, "zephyr")
        game.active = 0
        game.attack(0, uid, enemy_uid)
        self.assertIsNone(game.find_character(enemy_uid))

    def test_trap_triggers_and_is_consumed(self) -> None:
        game, uid, enemy_uid = self._duel()
        set_trap(game, 1, 1, "bear_trap")
        events = game.attack(0, uid, enemy_uid)
        self.assertIn("trap", [e.kind for e in events])
        self.assertIsNone(game.players[1].zones[1].trap)
        self.assertTrue(any(e.kind == "damage" and e.amount == 750 for e in events))

    def test_bear_trap_can_cancel_attack(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 1, "zephyr")   # 500 HP
        enemy_uid = force_character(game, 1, 0, "frosta")
        set_trap(game, 1, 0, "bear_trap")
        game.active = 0
        game.attack(0, uid, enemy_uid)
        self.assertIsNone(game.find_character(uid))          # атакующий погиб
        self.assertEqual(game.find_character(enemy_uid).health, 1000)  # урона не было

    def test_mirror_barrier_cancels_attack(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 2, "silva")
        enemy_uid = force_character(game, 1, 0, "frosta")
        set_trap(game, 1, 0, "mirror_barrier")
        game.active = 0
        game.attack(0, uid, enemy_uid)
        self.assertEqual(game.find_character(enemy_uid).health, 1000)
        self.assertEqual(game.find_character(uid).health, 500 - 250)

    def test_curse_halves_attack_after_zone_bonus(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 2, "silva")   # 750 * 2 = 1500
        enemy_uid = force_character(game, 1, 0, "frosta")
        set_trap(game, 1, 0, "weakness_seal")
        game.active = 0
        game.attack(0, uid, enemy_uid)
        attacker = game.find_character(uid)
        self.assertTrue(attacker.cursed)
        self.assertEqual(game.effective_attack(attacker), 750)
        self.assertEqual(game.find_character(enemy_uid).health, 250)

    def test_blast_rune_hits_attacker_and_neighbours(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 0, "ignis")
        neighbour = force_character(game, 0, 1, "zephyr")
        far = force_character(game, 0, 9, "frosta")
        enemy_uid = force_character(game, 1, 0, "golem")
        set_trap(game, 1, 0, "blast_rune")
        game.active = 0
        game.attack(0, uid, enemy_uid)
        self.assertIsNone(game.find_character(enemy_uid))       # цель погибла
        self.assertEqual(game.find_character(uid).health, 750 - 500)
        self.assertEqual(game.find_character(neighbour).health, 500 - 250)
        self.assertEqual(game.find_character(far).health, 1000)

    def test_shield_reduces_damage(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 0, "ignis")
        enemy_uid = force_character(game, 1, 0, "frosta")
        shield = CARDS_BY_ID["ancestors_shield"]
        ps = game.players[0]
        ps.hand.append(shield)
        ps.energy = 10
        game.active = 0
        game.play_card(0, shield, 0)
        game.active = 1
        game.attack(1, enemy_uid, uid)  # Фроста не в зоне Льда: сила 250
        self.assertEqual(game.find_character(uid).health, 750 - 125)

    def test_buff_attack_increases_doubled_power(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 2, "silva")
        blessing = CARDS_BY_ID["blessing"]
        ps = game.players[0]
        ps.hand.append(blessing)
        ps.energy = 10
        game.active = 0
        game.play_card(0, blessing, 2)
        self.assertEqual(game.effective_attack(game.find_character(uid)), 2500)

    def test_double_strike_grants_extra_attack(self) -> None:
        game = new_game()
        uid = force_character(game, 0, 2, "silva")
        enemy_a = force_character(game, 1, 0, "frosta")
        enemy_b = force_character(game, 1, 1, "frosta")
        strike = CARDS_BY_ID["double_strike"]
        ps = game.players[0]
        ps.hand.append(strike)
        ps.energy = 10
        game.active = 0
        game.play_card(0, strike, 2)
        self.assertEqual(game.find_character(uid).attacks_left, 2)
        game.attack(0, uid, enemy_a)
        ok, _ = game.can_attack(0, uid, enemy_b)
        self.assertTrue(ok)
        game.attack(0, uid, enemy_b)
        self.assertFalse(game.can_attack(0, uid, enemy_b)[0])
        self.assertIsNone(game.find_character(enemy_a))
        self.assertIsNone(game.find_character(enemy_b))


class WinTests(unittest.TestCase):
    def test_win_when_all_enemy_characters_gone(self) -> None:
        game = new_game()
        ps = game.players[1]
        ps.hand = [c for c in ps.hand if not c.is_character]
        ps.deck = [c for c in ps.deck if not c.is_character]
        enemy_uid = force_character(game, 1, 0, "zephyr")
        enemy = game.find_character(enemy_uid)
        enemy.damage = enemy.max_health - 250
        attacker = force_character(game, 0, 2, "silva")
        game.active = 0
        game.attack(0, attacker, enemy_uid)
        self.assertTrue(game.over)
        self.assertEqual(game.winner, 0)

    def test_game_not_over_while_enemy_has_cards(self) -> None:
        game = new_game()
        enemy_uid = force_character(game, 1, 0, "zephyr")
        enemy = game.find_character(enemy_uid)
        enemy.damage = enemy.max_health - 250
        attacker = force_character(game, 0, 2, "silva")
        game.active = 0
        game.attack(0, attacker, enemy_uid)
        self.assertFalse(game.over)  # у противника ещё есть персонажи в руке/колоде

    def test_ai_games_terminate(self) -> None:
        for seed in range(8):
            game = run_ai_game(seed)
            self.assertTrue(game.over, f"партия {seed} не завершилась")


if __name__ == "__main__":
    unittest.main()


class FuzzTests(unittest.TestCase):
    """Случайные легальные действия: ловим исключения и нарушения инвариантов."""

    def _check_invariants(self, game: Game) -> None:
        for player in game.players:
            self.assertGreaterEqual(player.energy, 0)
            self.assertLessEqual(player.energy, player.max_energy)
            for zone in player.zones:
                char = zone.character
                if char is not None:
                    self.assertTrue(char.alive)
                    self.assertGreaterEqual(char.health, 0)
                    self.assertGreaterEqual(char.max_health, MIN_STAT)
                    self.assertEqual(char.max_health % MIN_STAT, 0)
                    self.assertGreaterEqual(game.effective_attack(char), MIN_STAT)
                    self.assertEqual(game.effective_attack(char) % MIN_STAT, 0)
                if zone.trap is not None:
                    self.assertIn(zone.trap_owner, (0, 1))

    def test_random_legal_games(self) -> None:
        import random

        for seed in range(60):
            rng = random.Random(seed)
            game = new_game(seed)
            steps = 0
            while not game.over and steps < 3000:
                player = game.active
                ps = game.players[player]
                actions = []
                for card in ps.hand:
                    if card.cost > ps.energy:
                        continue
                    if card.is_buff and card.target == "none":
                        if game.can_play(player, card)[0]:
                            actions.append(("play", card, None))
                    else:
                        for zone in range(len(ZONES)):
                            if game.can_play(player, card, zone)[0]:
                                actions.append(("play", card, zone))
                for attacker in game.board_characters(player):
                    for target in game.board_characters(1 - player):
                        if game.can_attack(player, attacker.uid, target.uid)[0]:
                            actions.append(("attack", attacker.uid, target.uid))
                if actions and rng.random() < 0.85:
                    action = rng.choice(actions)
                    if action[0] == "play":
                        game.play_card(player, action[1], action[2])
                    else:
                        game.attack(player, action[1], action[2])
                else:
                    game.end_turn()
                self._check_invariants(game)
                steps += 1
            self.assertTrue(game.over, f"seed {seed}: партия не завершилась за {steps} шагов")
