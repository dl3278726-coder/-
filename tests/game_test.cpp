#include "app.hpp"
#include "render.hpp"
#include <cassert>
#include <cmath>
#include <cstdio>

using namespace core;

static void land(Game& game, int slot, float aimTime) {
    assert(game.phase == Phase::Aim);
    game.point(slot);
    game.advance(aimTime);
    game.launch();
    assert(game.phase == Phase::Roll);
    game.advance(rollTime);
    assert(game.phase == Phase::Unfold);
    game.advance(openTime);
    assert(game.phase == Phase::Choose);
}

static void timing_and_cards() {
    Game game;
    constexpr float center = (.50f - .17f) / .85f;
    for (int kind = 0; kind < 4; kind++) {
        game.start(kind, (kind + 1) % 4, 1);
        assert(game.f[0].hp == maxHP && game.f[0].charge == 0);
        assert(!game.decide(Move::Strike));
        game.point(-1);
        assert(game.f[0].slot == 1);
        int base = game.attack(0, Move::Strike);
        land(game, 1, center);
        assert(game.f[0].hit == Hit::Perfect && game.f[0].bonus == Card::Power);
        assert(game.attack(0, Move::Strike) == base + powerBonus + perfectBonus);
        assert(!game.decide(Move::Super));
        assert(game.phase == Phase::Choose);
        game.start(kind, (kind + 1) % 4, 1);
        land(game, 0, .12f);
        assert(game.f[0].hit == Hit::Good && game.guard(0, Move::Strike) == barrierBonus);
        assert(game.guard(0, Move::Block) > barrierBonus);
        game.start(kind, (kind + 1) % 4, 1);
        land(game, 2, .97f);
        assert(game.f[0].hit == Hit::Miss && game.f[0].bonus == Card::Miss);
        assert(game.f[0].charge == 0);
        game.start(kind, (kind + 1) % 4, 1);
        land(game, 2, center);
        assert(game.f[0].charge == 1);
        assert(game.decide(Move::Block));
        assert(game.f[0].charge == maxCharge);
        assert(!game.decide(Move::Strike)); // cannot act twice
        game.advance(clashTime);
        game.advance(recallTime);
        assert(game.round == 2 && game.f[0].charge == maxCharge);
        land(game, 0, center);
        assert(game.decide(Move::Super));
        assert(game.f[0].charge == 0);
    }
}

static void simultaneous_damage() {
    Game game;
    game.start(0, 1, 2);
    land(game, 1, .39f);
    game.f[0].hp = game.f[1].hp = 1;
    game.f[1].move = Move::Strike;
    game.decide(Move::Strike);
    game.advance(impactTime - .01f);
    assert(game.f[0].hp == 1 && game.f[1].hp == 1);
    game.advance(.02f);
    assert(game.f[0].hp == 0 && game.f[1].hp == 0);
    game.advance(clashTime);
    assert(game.phase == Phase::Finish && game.outcome() == 0);
}

static void all_matchups() {
    for (int level = 0; level < 3; level++) {
        for (int hero = 0; hero < 4; hero++)
            for (int opponent = 0; opponent < 4; opponent++) {
                if (opponent == hero) continue;
                for (unsigned seed = 1; seed <= 32; seed++) {
                    Game g;
                    g.seed = seed * 1103515245u;
                    g.start(hero, opponent, level);
                    while (g.phase != Phase::Finish) {
                        assert(g.round < 30);
                        land(g, g.random(3), .01f * g.random(260));
                        Move action = g.f[0].charge == maxCharge ? Move::Super : Move::Strike;
                        int prediction = g.damage(0, action, g.f[1].move);
                        assert(g.decide(action));
                        int prior = g.f[1].hp;
                        g.advance(impactTime);
                        assert(g.f[1].hp == (prediction > prior ? 0 : prior - prediction));
                        g.advance(clashTime); // advancing past the boundary must not hit twice
                        if (g.phase == Phase::Recall) g.advance(recallTime);
                        for (auto& p : g.f) {
                            assert(p.hp >= 0 && p.hp <= maxHP);
                            assert(p.charge >= 0 && p.charge <= maxCharge);
                        }
                    }
                }
            }
    }
}

static int width = 1280, height = 720;
static void render(float dt = 0) {
    auto packet = frame(dt, width, height);
    assert(packet->vertexCount > 0 && packet->batchCount > 0);
    int vertices = 0;
    for (int i = 0; i < draw.count; i++) {
        auto batch = draw.batches[i];
        assert(batch.first == vertices && batch.count % 3 == 0);
        vertices += batch.count;
    }
    assert(vertices == draw.size);
    for (int i = 0; i < vertices; i++) {
        auto& v = draw.vertices[i];
        assert(std::isfinite(v.pos.x + v.pos.y + v.pos.z + v.normal.x + v.normal.y + v.normal.z));
    }
}

static Control control(int id) {
    for (int i = 0; i < app.controlCount; i++)
        if (app.controls[i].id == id) return app.controls[i];
    std::fprintf(stderr, "Missing button %d in phase %d\n", id, int(app.game.phase));
    assert(false);
    return {};
}
static void click(int id) {
    auto c = control(id);
    pointer(1, c.x + c.w * .5f, c.y + c.h * .5f);
    pointer(2, c.x + c.w * .5f, c.y + c.h * .5f);
    render();
}
static void interaction() {
    game_init(34567, 4, 7);
    render();
    click(Settings);
    click(Next);
    click(Audio);
    click(Close);
    assert(app.difficulty == 2 && app.muted);
    click(Fighter2);
    click(Play);
    auto& g = app.game;
    assert(g.phase == Phase::Aim && g.f[0].kind == 2 && g.f[1].kind != 2);
    key(0); // focus loss must freeze the timing window
    render(.08f);
    assert(g.time == 0 && app.panel == Panel::Pause);
    click(Guide);
    click(Close);
    click(Resume);
    click(Slot2);
    assert(g.f[0].slot == 2);
    auto ball = control(Ball);
    pointer(1, ball.x + .5f * ball.w, ball.y + .5f * ball.h);
    pointer(0, .23f, .5f);
    pointer(2, .23f, .5f);
    assert(g.f[0].slot == 0 && g.phase == Phase::Roll);
    for (int i = 0; i < 24; i++) render(.09f);
    assert(g.phase == Phase::Choose);
    click(Super);
    assert(g.phase == Phase::Choose && app.notice > 0);
    click(Strike);
    g.f[1].hp = 0; // force a victory to exercise the results panel and persistence
    for (int i = 0; i < 23; i++) render(.09f);
    assert(app.wins == 8 && g.phase == Phase::Finish);
    int opponent = g.f[1].kind;
    click(Again);
    assert(g.f[1].kind == opponent && g.round == 1 && g.f[1].hp == maxHP);
    key(27);
    render();
    click(Back);
    assert(g.phase == Phase::Menu);
}

int main() {
    timing_and_cards();
    simultaneous_damage();
    all_matchups();
    interaction();
    width = 390;
    height = 844;
    interaction();
    std::puts("OK: throws, card bonuses, AI, moves, damage, 1152 duels, desktop and touch UI");
}
