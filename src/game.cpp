#include "game.hpp"
#include <math.h>

namespace core {

int Game::random(int limit) {
    // A seeded generator makes replays and headless tests deterministic.
    seed ^= seed << 13;
    seed ^= seed >> 17;
    seed ^= seed << 5;
    return int(seed % unsigned(limit));
}

void Game::enter(Phase next) {
    phase = next;
    time = 0;
}

void Game::start(int player, int opponent, int level) {
    f[0] = Fighter{player};
    f[1] = Fighter{opponent};
    round = 0;
    difficulty = level;
    animationTime = 0;
    nextRound();
}

void Game::nextRound() {
    ++round;
    enter(Phase::Aim);
    int shift = round == 1 ? 0 : random(3);
    for (int i = 0; i < 3; i++) cards[i] = Card((i + shift) % 3);
    for (auto& p : f) {
        p.bonus = Card::Miss;
        p.damageTaken = 0;
        p.offset = 0;
        p.hit = Hit::Good;
        p.slot = 1;
        p.move = Move::Strike;
    }
}

void Game::point(int slot) {
    if (phase != Phase::Aim || slot < 0 || slot > 2 || f[0].slot == slot) return;
    f[0].slot = slot;
    cue(Click);
}

float Game::meter() const {
    // Linear motion keeps a zone's width proportional to its timing window.
    float t = time * (.76f + .09f * difficulty) + .17f;
    return 1.f - 2.f * fabsf(t - 2.f * floorf(t * .5f) - 1.f);
}

float Game::perfectWidth(int side) const {
    return .10f + .021f * f[side].stats().speed;
}

void Game::aimAI() {
    auto& p = f[1];
    p.slot = random(3);
    if (difficulty > 0 && random(100) < 40 * difficulty) {
        Card goal = p.hp < 28 && f[0].charge == maxCharge ? Card::Barrier
                    : p.charge == 1                       ? Card::Energy
                                                          : Card::Power;
        for (int i = 0; i < 3; i++)
            if (cards[i] == goal) p.slot = i;
    }
    p.offset = (random(2001) - 1000) * .001f * (1.28f - .37f * difficulty);
    if (p.offset > 1) p.offset = 1;
    if (p.offset < -1) p.offset = -1;
}

void Game::launch() {
    if (phase != Phase::Aim) return;
    f[0].offset = meter();
    aimAI();
    for (int i = 0; i < 2; i++) {
        float error = fabsf(f[i].offset);
        f[i].hit = error <= perfectWidth(i) ? Hit::Perfect : error <= goodWidth ? Hit::Good : Hit::Miss;
    }
    enter(Phase::Roll);
    cue(Launch);
}

void Game::land() {
    for (auto& p : f) {
        if (p.hit != Hit::Miss) p.bonus = cards[p.slot];
        if (p.bonus == Card::Energy && p.charge < maxCharge) ++p.charge;
    }
    f[1].move = decideAI();
    enter(Phase::Unfold);
    cue(Transform);
}

int Game::attack(int side, Move move) const {
    auto& p = f[side];
    if (move == Move::Block) return 6 + p.stats().defence / 2;
    int strength = 15 + 2 * p.stats().attack - f[1 - side].stats().defence;
    if (move == Move::Super) strength += 20;
    if (p.bonus == Card::Power) strength += powerBonus;
    if (p.hit == Hit::Perfect) strength += perfectBonus;
    return strength;
}

int Game::guard(int side, Move move) const {
    auto& p = f[side];
    return (move == Move::Block ? 18 + p.stats().defence : 0) + (p.bonus == Card::Barrier ? barrierBonus : 0);
}

int Game::damage(int attacker, Move move, Move response) const {
    int amount = attack(attacker, move) - guard(1 - attacker, response);
    return amount > 0 ? amount : 0;
}

Move Game::decideAI() {
    const auto& p = f[1];
    if (p.charge == maxCharge && (difficulty || random(3) != 0)) return Move::Super;
    // The opponent commits before the human chooses a move. No input reading.
    if (difficulty == 2 && f[0].hp <= attack(1, Move::Strike)) return Move::Strike;
    int block = p.bonus == Card::Power ? 5 : 14;
    if (f[0].charge == maxCharge) block += difficulty * 22;
    if (p.hp < 25 && p.charge == 1) block += difficulty * 12;
    return random(100) < block ? Move::Block : Move::Strike;
}

bool Game::decide(Move move) {
    if (phase != Phase::Choose || (move == Move::Super && f[0].charge < maxCharge)) return false;
    f[0].move = move;
    for (auto& p : f) {
        if (p.move == Move::Super)
            p.charge = 0;
        else if (p.charge < maxCharge)
            ++p.charge;
    }
    enter(Phase::Clash);
    cue(f[0].move == Move::Super || f[1].move == Move::Super ? Burst : Launch);
    return true;
}

void Game::resolve() {
    // A simultaneous exchange: no first-strike advantage, a double KO is a draw.
    for (int i = 0; i < 2; i++) {
        auto& p = f[i];
        p.damageTaken = damage(1 - i, f[1 - i].move, p.move);
        p.hp = p.hp > p.damageTaken ? p.hp - p.damageTaken : 0;
    }
    cue(f[0].move == Move::Block || f[1].move == Move::Block ? Deflect : Smash);
}

int Game::outcome() const {
    return f[0].hp > f[1].hp ? 1 : f[0].hp < f[1].hp ? -1 : 0;
}

void Game::advance(float seconds) {
    if (phase == Phase::Menu || phase == Phase::Finish) return;
    animationTime += seconds;
    float prev = time;
    time += seconds;
    switch (phase) {
        case Phase::Roll:
            if (time >= rollTime) land();
            break;
        case Phase::Unfold:
            if (time >= openTime) enter(Phase::Choose);
            break;
        case Phase::Clash:
            if (prev < impactTime && time >= impactTime) resolve();
            if (time >= clashTime) {
                if (f[0].hp && f[1].hp)
                    enter(Phase::Recall);
                else {
                    enter(Phase::Finish);
                    cue(outcome() > 0 ? Victory : Defeat);
                }
            }
            break;
        case Phase::Recall:
            if (time >= recallTime) nextRound();
            break;
        default: break;
    }
}
} // namespace core
