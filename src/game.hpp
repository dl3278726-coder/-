#pragma once
#include <stdint.h>

namespace core {

struct Species {
    const char *name, *element, *skill;
    int attack, defence, speed;
};

inline constexpr Species roster[] = {
    {"ИГНИС", "ОГОНЬ", "Огненный вихрь", 9, 6, 7},
    {"НОРД", "ЛЁД", "Ледяной клык", 7, 8, 7},
    {"ТИТАН", "ЗЕМЛЯ", "Разлом", 8, 10, 4},
    {"ВОЛЬТ", "ГРОЗА", "Удар грозы", 8, 4, 10},
};

enum class Phase { Menu, Aim, Roll, Unfold, Choose, Clash, Recall, Finish };
enum class Card { Barrier, Power, Energy, Miss };
enum class Move { Strike, Block, Super };
enum class Hit { Miss, Good, Perfect };
enum Sound { Click, Switch, Launch, Transform, Smash, Burst, Deflect, Victory, Defeat };

constexpr int maxHP = 100, maxCharge = 2;
constexpr int powerBonus = 10, barrierBonus = 12, perfectBonus = 6;
constexpr float rollTime = .88f, openTime = 1.08f, impactTime = .56f, clashTime = 1.66f, recallTime = .80f;

struct Fighter {
    int kind = 0, hp = maxHP, charge = 0;
    int slot = 1;
    float offset = 0; // signed timing error, -1..1
    Hit hit = Hit::Good;
    Card bonus = Card::Miss;
    Move move = Move::Strike;
    int damageTaken = 0;
    const Species& stats() const { return roster[kind]; }
};

// The simulation contains no window, rendering or wall-clock dependencies.
// One instance runs the entire duel, including both sides of each throw.
struct Game {
    Phase phase = Phase::Menu;
    Fighter f[2];
    Card cards[3] = {Card::Barrier, Card::Power, Card::Energy};
    float time = 0, animationTime = 0;
    int round = 0, difficulty = 1;
    int sounds = 0;
    uint32_t seed = 1;
    int random(int limit);
    void cue(Sound sound) { sounds |= 1 << sound; }

    void start(int player, int opponent, int level);
    void advance(float seconds);
    void point(int slot);
    void launch();
    bool decide(Move move);
    float meter() const;
    float perfectWidth(int side) const;
    static constexpr float goodWidth = .66f;
    int attack(int side, Move move) const;
    int guard(int side, Move move) const;
    int damage(int attacker, Move move, Move response) const;
    int outcome() const; // +1 win, -1 loss, 0 draw

  private:
    void enter(Phase next);
    void nextRound();
    void land();
    void resolve();
    void aimAI();
    Move decideAI();
};

} // namespace core
