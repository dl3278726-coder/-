"""Правила и состояние партии «Арена десяти зон».

Модуль не зависит от Kivy: его можно тестировать и просчитывать в консоли.
"""
from __future__ import annotations

import copy
import random
from dataclasses import dataclass, field

from .cards import (
    CARD_BUFF,
    CARD_CHARACTER,
    CARD_TRAP,
    ENERGY_PER_TURN,
    MAX_ENERGY,
    MIN_STAT,
    SECOND_PLAYER_ENERGY,
    START_ENERGY,
    START_HAND,
    STAT_STEP,
    TARGET_NONE,
    ZONE_NEIGHBORS,
    ZONES,
    Card,
    Element,
    ZoneDef,
    build_deck,
)


class RuleError(Exception):
    """Действие невозможно по правилам. Текст пригоден для показа игроку."""


def snap(value: float) -> int:
    """Округлить характеристику до шага 250 и не опустить ниже минимума."""
    steps = int(round(float(value) / STAT_STEP))
    return max(MIN_STAT, steps * STAT_STEP)


@dataclass
class Event:
    """Одно событие партии — для журнала боя и анимаций интерфейса."""

    kind: str
    text: str = ""
    player: int | None = None
    zone: int | None = None
    target_zone: int | None = None
    amount: int = 0
    uid: int | None = None

    # kinds: turn, draw, play, attack, damage, counter, heal, destroy,
    #        buff, trap, game_over, info


@dataclass
class Character:
    """Персонаж на поле."""

    uid: int
    card: Card
    owner: int
    zone: int
    bonus_attack: int = 0
    bonus_health: int = 0
    damage: int = 0
    shield: bool = False
    cursed: bool = False
    attacks_left: int = 1
    summoned_turn: int = 0
    alive: bool = True

    # ---- характеристики ---------------------------------------------------
    @property
    def name(self) -> str:
        return self.card.name

    @property
    def element(self) -> Element | None:
        return self.card.element

    @property
    def max_health(self) -> int:
        return self.card.health + self.bonus_health

    @property
    def health(self) -> int:
        return max(0, self.max_health - self.damage)

    @property
    def base_attack(self) -> int:
        return snap(self.card.attack + self.bonus_attack)


@dataclass
class ZoneState:
    character: Character | None = None
    trap: Card | None = None
    trap_owner: int | None = None


@dataclass
class PlayerState:
    index: int
    name: str
    deck: list[Card] = field(default_factory=list)
    hand: list[Card] = field(default_factory=list)
    zones: list[ZoneState] = field(default_factory=lambda: [ZoneState() for _ in ZONES])
    energy: int = START_ENERGY
    max_energy: int = MAX_ENERGY


class Game:
    """Партия на двух игроков. Игрок 0 ходит первым."""

    def __init__(
        self,
        seed: int | None = None,
        names: tuple[str, str] = ("Вы", "Тёмный жрец"),
    ) -> None:
        self.rng = random.Random(seed)
        self.names = names
        self.players: list[PlayerState] = [
            PlayerState(0, names[0]),
            PlayerState(1, names[1]),
        ]
        for player in self.players:
            player.deck = build_deck()
            self.rng.shuffle(player.deck)
        self.active: int = 0
        self.turn_counter: int = 1
        self.round: int = 1
        self.over: bool = False
        self.winner: int | None = None
        self.is_draw: bool = False
        self._uid: int = 0
        self.history: list[Event] = []
        self._start()

    # ------------------------------------------------------------------
    # Стартовые приготовления
    # ------------------------------------------------------------------
    def _start(self) -> None:
        for player in self.players:
            self._draw(player.index, START_HAND, silent=True)
        # Второй игрок ходит после первого — небольшая компенсация.
        self.players[1].energy += SECOND_PLAYER_ENERGY
        self._begin_turn(0, opening=True)
        self.history.append(
            Event("info", "Партия началась. Победит тот, кто уничтожит всех персонажей врага.")
        )

    def _begin_turn(self, player: int, opening: bool = False) -> list[Event]:
        events: list[Event] = []
        ps = self.players[player]
        ps.energy = min(ps.max_energy, ps.energy + ENERGY_PER_TURN)
        for zone in ps.zones:
            char = zone.character
            if char is not None:
                char.attacks_left = 1
                char.shield = False
        if not opening:
            events.extend(self._draw(player, 1))
        events.append(
            Event(
                "turn",
                f"Ход {'ваш' if player == 0 else 'противника'} · раунд {self.round}",
                player=player,
            )
        )
        self.history.extend(events)
        return events

    def _draw(self, player: int, count: int, silent: bool = False) -> list[Event]:
        ps = self.players[player]
        events: list[Event] = []
        drawn = 0
        for _ in range(count):
            if not ps.deck:
                break
            card = ps.deck.pop()
            ps.hand.append(card)
            drawn += 1
        if drawn and not silent:
            events.append(
                Event(
                    "draw",
                    f"{ps.name}: взято карт — {drawn} (в колоде осталось {len(ps.deck)})",
                    player=player,
                )
            )
            self.history.extend(events)
        return events

    # ------------------------------------------------------------------
    # Свойства и вычисления
    # ------------------------------------------------------------------
    @property
    def current(self) -> PlayerState:
        return self.players[self.active]

    @property
    def opponent(self) -> PlayerState:
        return self.players[1 - self.active]

    def zone_def(self, zone: int) -> ZoneDef:
        return ZONES[zone]

    def zone_of(self, player: int, zone: int) -> ZoneState:
        return self.players[player].zones[zone]

    def effective_attack(self, char: Character) -> int:
        """Сила персонажа: усиления, затем бонус зоны, затем проклятие."""
        value = float(char.card.attack + char.bonus_attack)
        zone_def = ZONES[char.zone]
        if char.element is not None and zone_def.element == char.element:
            value *= 2
        if char.cursed:
            value /= 2
        return snap(value)

    def zone_bonus(self, char: Character) -> bool:
        zone_def = ZONES[char.zone]
        return char.element is not None and zone_def.element == char.element

    def characters_left(self, player: int) -> int:
        """Живые персонажи на поле + персонажи в руке и колоде."""
        ps = self.players[player]
        alive = sum(1 for z in ps.zones if z.character is not None and z.character.alive)
        in_hand = sum(1 for c in ps.hand if c.is_character)
        in_deck = sum(1 for c in ps.deck if c.is_character)
        return alive + in_hand + in_deck

    def board_characters(self, player: int) -> list[Character]:
        return [z.character for z in self.players[player].zones if z.character is not None]

    def find_character(self, uid: int) -> Character | None:
        for player in self.players:
            for zone in player.zones:
                if zone.character is not None and zone.character.uid == uid:
                    return zone.character
        return None

    # ------------------------------------------------------------------
    # Проверки
    # ------------------------------------------------------------------
    def _require_playing(self, player: int) -> None:
        if self.over:
            raise RuleError("Партия уже закончена.")
        if player != self.active:
            raise RuleError("Сейчас не ваш ход.")

    def can_play(
        self, player: int, card: Card, zone: int | None = None
    ) -> tuple[bool, str]:
        """Можно ли разыграть карту (без изменения состояния)."""
        if self.over:
            return False, "Партия закончена"
        if player != self.active:
            return False, "Не ваш ход"
        ps = self.players[player]
        if card not in ps.hand:
            return False, "Карты нет в руке"
        if card.cost > ps.energy:
            return False, "Недостаточно энергии"

        if card.kind == CARD_CHARACTER:
            if zone is None:
                return False, "Выберите зону"
            zs = self.zone_of(player, zone)
            if zs.character is not None:
                return False, "Зона занята"
            return True, ""

        if card.kind == CARD_TRAP:
            if zone is None:
                return False, "Выберите зону"
            zs = self.zone_of(player, zone)
            if zs.trap is not None:
                return False, "В этой зоне уже есть ловушка"
            return True, ""

        if card.kind == CARD_BUFF:
            if card.target == TARGET_NONE:
                if not self.board_characters(player):
                    return False, "На поле нет ваших персонажей"
                return True, ""
            if zone is None:
                return False, "Выберите персонажа"
            zs = self.zone_of(player, zone)
            if zs.character is None:
                return False, "В зоне нет персонажа"
            if card.effect == "heal" and zs.character.health >= zs.character.max_health:
                return False, "Персонаж не ранен"
            return True, ""

        return False, "Неизвестный тип карты"

    def can_attack(
        self, player: int, attacker_uid: int, target_uid: int
    ) -> tuple[bool, str]:
        if self.over:
            return False, "Партия закончена"
        if player != self.active:
            return False, "Не ваш ход"
        attacker = self.find_character(attacker_uid)
        target = self.find_character(target_uid)
        if attacker is None or target is None:
            return False, "Персонаж не найден"
        if attacker.owner != player:
            return False, "Это чужой персонаж"
        if target.owner == player:
            return False, "Нельзя атаковать своих"
        if attacker.summoned_turn >= self.turn_counter:
            return False, "Персонаж только что выставлен"
        if attacker.attacks_left <= 0:
            return False, "Персонаж уже атаковал"
        return True, ""

    # ------------------------------------------------------------------
    # Розыгрыш карт
    # ------------------------------------------------------------------
    def play_card(self, player: int, card: Card, zone: int | None = None) -> list[Event]:
        self._require_playing(player)
        ok, reason = self.can_play(player, card, zone)
        if not ok:
            raise RuleError(reason)

        ps = self.players[player]
        ps.hand.remove(card)
        ps.energy -= card.cost
        events: list[Event] = []

        if card.kind == CARD_CHARACTER:
            self._uid += 1
            char = Character(
                uid=self._uid,
                card=card,
                owner=player,
                zone=int(zone),
                summoned_turn=self.turn_counter,
            )
            self.players[player].zones[zone].character = char
            doubled = self.zone_bonus(char)
            events.append(
                Event(
                    "play",
                    f"{ps.name} выставляет «{card.name}» в зону «{ZONES[zone].name}»"
                    + (" — сила удвоена!" if doubled else ""),
                    player=player,
                    zone=zone,
                    uid=char.uid,
                )
            )

        elif card.kind == CARD_TRAP:
            zs = self.players[player].zones[zone]
            zs.trap = card
            zs.trap_owner = player
            events.append(
                Event(
                    "trap_set",
                    f"{ps.name} ставит карту рубашкой вверх в зону «{ZONES[zone].name}»",
                    player=player,
                    zone=zone,
                )
            )

        else:
            events.extend(self._apply_buff(player, card, zone))

        self.history.extend(events)
        self._check_game_over(events)
        return events

    def _apply_buff(self, player: int, card: Card, zone: int | None) -> list[Event]:
        ps = self.players[player]
        events: list[Event] = []

        if card.target == TARGET_NONE:
            targets = self.board_characters(player)
        else:
            targets = [ps.zones[zone].character] if ps.zones[zone].character else []
            targets = [t for t in targets if t is not None]

        for char in targets:
            if card.effect == "attack_up":
                char.bonus_attack += card.amount
                events.append(self._buff_event(char, f"+{card.amount} силы"))
            elif card.effect == "health_up":
                char.bonus_health += card.amount
                char.damage = max(0, char.damage - card.amount)
                events.append(self._buff_event(char, f"+{card.amount} здоровья"))
            elif card.effect == "double_strike":
                char.attacks_left += card.amount
                events.append(self._buff_event(char, "может атаковать ещё раз"))
            elif card.effect == "shield":
                char.shield = True
                events.append(self._buff_event(char, "получает вдвое меньше урона"))
            elif card.effect == "heal":
                healed = min(card.amount, char.damage)
                char.damage -= healed
                events.append(
                    Event(
                        "heal",
                        f"«{card.name}»: {char.name} восстановил {healed} здоровья",
                        player=player,
                        zone=char.zone,
                        amount=healed,
                        uid=char.uid,
                    )
                )
            elif card.effect == "attack_all":
                char.bonus_attack += card.amount
                events.append(self._buff_event(char, f"+{card.amount} силы"))
        return events

    def _buff_event(self, char: Character, suffix: str) -> Event:
        return Event(
            "buff",
            f"{char.name} ({ZONES[char.zone].name}): {suffix}",
            player=char.owner,
            zone=char.zone,
            uid=char.uid,
        )

    # ------------------------------------------------------------------
    # Бой
    # ------------------------------------------------------------------
    def attack(self, player: int, attacker_uid: int, target_uid: int) -> list[Event]:
        self._require_playing(player)
        ok, reason = self.can_attack(player, attacker_uid, target_uid)
        if not ok:
            raise RuleError(reason)

        attacker = self.find_character(attacker_uid)
        target = self.find_character(target_uid)
        assert attacker is not None and target is not None

        events: list[Event] = []
        attacker.attacks_left -= 1
        attack_value = self.effective_attack(attacker)

        events.append(
            Event(
                "attack",
                f"{attacker.name} (сила {attack_value}) атакует {target.name}",
                player=player,
                zone=attacker.zone,
                target_zone=target.zone,
                uid=attacker.uid,
            )
        )

        # --- ловушка в зоне защиты -------------------------------------
        guard_zone = self.players[target.owner].zones[target.zone]
        cancelled = False
        damage_scale = 1.0
        if guard_zone.trap is not None and guard_zone.trap_owner == target.owner:
            trap = guard_zone.trap
            guard_zone.trap = None
            guard_zone.trap_owner = None
            events.append(
                Event(
                    "trap",
                    f"Ловушка «{trap.name}» срабатывает в зоне «{ZONES[target.zone].name}»!",
                    player=target.owner,
                    zone=target.zone,
                )
            )
            cancelled = self._resolve_trap(trap, attacker, target, events)
            if trap.effect == "trap_curse":
                damage_scale = 0.5

        if not attacker.alive:
            events.append(
                Event(
                    "info",
                    f"{attacker.name} погиб в ловушке — атака сорвана",
                    player=player,
                    zone=attacker.zone,
                )
            )
            self._cleanup(events)
            self._check_game_over(events)
            return events

        if cancelled:
            events.append(
                Event(
                    "info",
                    f"Атака по {target.name} отменена",
                    player=target.owner,
                    zone=target.zone,
                )
            )
            self._cleanup(events)
            self._check_game_over(events)
            return events

        # --- урон по цели ----------------------------------------------
        damage = int(round(attack_value * damage_scale))
        if target.shield:
            damage = int(damage / 2)
        self._deal_damage(target, damage, events)

        # --- ответный удар ---------------------------------------------
        if target.alive and attacker.alive:
            counter = max(MIN_STAT, int(round(self.effective_attack(target) / 2 / STAT_STEP)) * STAT_STEP)
            if attacker.shield:
                counter = int(counter / 2)
            if counter > 0:
                events.append(
                    Event(
                        "counter",
                        f"{target.name} отвечает ударом на {counter}",
                        player=target.owner,
                        zone=target.zone,
                        target_zone=attacker.zone,
                        amount=counter,
                    )
                )
                self._deal_damage(attacker, counter, events)

        self._cleanup(events)
        self._check_game_over(events)
        return events

    def _resolve_trap(
        self,
        trap: Card,
        attacker: Character,
        target: Character,
        events: list[Event],
    ) -> bool:
        """Применить эффект ловушки. True — атака отменяется."""
        if trap.effect == "trap_damage":
            self._deal_damage(attacker, trap.amount, events)
            return False
        if trap.effect == "trap_mirror":
            self._deal_damage(attacker, trap.amount, events)
            return True
        if trap.effect == "trap_blast":
            self._deal_damage(attacker, trap.amount, events)
            neighbours = ZONE_NEIGHBORS[attacker.zone]
            field = self.players[attacker.owner]
            for zone_index in neighbours:
                char = field.zones[zone_index].character
                if char is not None and char.alive and char is not attacker:
                    self._deal_damage(char, MIN_STAT, events)
            return False
        if trap.effect == "trap_curse":
            if not attacker.cursed:
                attacker.cursed = True
                events.append(
                    Event(
                        "buff",
                        f"{attacker.name} проклят: его сила уменьшена вдвое (минимум 250)",
                        player=attacker.owner,
                        zone=attacker.zone,
                    )
                )
            return False
        return False

    def _deal_damage(self, char: Character, amount: int, events: list[Event]) -> None:
        amount = max(0, int(amount))
        if amount <= 0 or not char.alive:
            return
        char.damage += amount
        events.append(
            Event(
                "damage",
                f"{char.name} получает {amount} урона (осталось {char.health})",
                player=char.owner,
                zone=char.zone,
                amount=amount,
                uid=char.uid,
            )
        )
        if char.health <= 0:
            self._destroy(char, events)

    def _destroy(self, char: Character, events: list[Event]) -> None:
        char.alive = False
        zone = self.players[char.owner].zones[char.zone]
        if zone.character is char:
            zone.character = None
        events.append(
            Event(
                "destroy",
                f"{char.name} повержен!",
                player=char.owner,
                zone=char.zone,
                uid=char.uid,
            )
        )

    def _cleanup(self, events: list[Event]) -> None:
        for player in self.players:
            for zone in player.zones:
                if zone.character is not None and not zone.character.alive:
                    zone.character = None

    # ------------------------------------------------------------------
    # Конец хода и итог партии
    # ------------------------------------------------------------------
    def end_turn(self, player: int | None = None) -> list[Event]:
        if self.over:
            return []
        if player is not None and player != self.active:
            raise RuleError("Сейчас не ваш ход.")
        events: list[Event] = []
        previous = self.active
        self.active = 1 - self.active
        self.turn_counter += 1
        if self.active == 0:
            self.round += 1
        self.history.append(
            Event(
                "info",
                f"{self.players[previous].name} завершает ход",
                player=previous,
            )
        )
        events.extend(self._begin_turn(self.active))
        self._check_game_over(events)
        return events

    def _check_game_over(self, events: list[Event]) -> None:
        if self.over:
            return
        left = [self.characters_left(0), self.characters_left(1)]
        if left[0] == 0 and left[1] == 0:
            self.over = True
            self.is_draw = True
            events.append(Event("game_over", "Ничья: обе армии уничтожены."))
        elif left[1] == 0:
            self.over = True
            self.winner = 0
            events.append(Event("game_over", f"{self.players[1].name} потерял всех персонажей. Победа!"))
        elif left[0] == 0:
            self.over = True
            self.winner = 1
            events.append(Event("game_over", f"{self.players[0].name} потерял всех персонажей. Поражение."))
        if self.over:
            self.history.extend(events[-1:])

    # ------------------------------------------------------------------
    # Вспомогательное
    # ------------------------------------------------------------------
    def clone(self) -> "Game":
        """Глубокая копия партии — используется ИИ для просчёта вариантов."""
        return copy.deepcopy(self)

    def energy_of(self, player: int) -> int:
        return self.players[player].energy

    def deck_count(self, player: int) -> int:
        return len(self.players[player].deck)

    def hand_count(self, player: int) -> int:
        return len(self.players[player].hand)

    def legal_placements(self, player: int, card: Card) -> list[int]:
        """Список зон, куда можно положить карту."""
        result: list[int] = []
        if card.is_buff and card.target == TARGET_NONE:
            if self.can_play(player, card)[0]:
                result = list(range(len(ZONES)))
        elif card.is_character or card.is_trap or card.is_buff:
            for zone in range(len(ZONES)):
                ok, _ = self.can_play(player, card, zone)
                if ok:
                    result.append(zone)
        return result
