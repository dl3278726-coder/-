// ИСИПИ · Протокол Удержания — автотесты движка (без фреймворков)
#include "isipi/engine.h"

#include <cstdio>
#include <string>
#include <vector>
#include <cstdlib>

using namespace isipi;

static int g_failures = 0;
static int g_checks = 0;

#define CHECK(cond) do { \
    ++g_checks; \
    if (!(cond)) { ++g_failures; std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); } \
} while (0)

static Engine makeEngine(uint32_t seed = 42, int diff = 2) {
    GameConfig cfg; cfg.seed = seed; cfg.difficulty = diff;
    return Engine(cfg);
}

static void test_deck_and_hands() {
    Engine e = makeEngine(123);
    const auto& p = e.player();
    const auto& a = e.ai();
    CHECK(p.hp == 30 && a.hp == 30);
    CHECK(p.hand.size() == 4);          // стартовая рука
    CHECK(a.hand.size() == 4);
    CHECK(p.deck.size() == 25 - 4);     // 25 карт всего
    CHECK(a.deck.size() == 24 - 4);     // 24 карты всего
    CHECK(e.turn() == 1);
}

static void test_state_json_structure() {
    Engine e = makeEngine(7);
    std::string js = e.stateJson();
    CHECK(js.find("\"player\"") != std::string::npos);
    CHECK(js.find("\"ai\"") != std::string::npos);
    CHECK(js.find("\"hand\":[") != std::string::npos);
    CHECK(js.find("\"field\":[") != std::string::npos);
    // простая проверка баланса скобок
    int depth = 0; bool inStr = false; bool esc = false;
    for (char c : js) {
        if (esc) { esc = false; continue; }
        if (c == '\\') { esc = true; continue; }
        if (c == '"') inStr = !inStr;
        else if (!inStr && c == '{') ++depth;
        else if (!inStr && c == '}') --depth;
    }
    CHECK(depth == 0);
    CHECK(!inStr);
}

static void test_play_card_spends_ap_and_hand() {
    Engine e = makeEngine(99);
    const auto p0 = e.player();
    int handBefore = static_cast<int>(p0.hand.size());
    int apBefore = p0.ap;
    // выбираем самую дешёвую карту, которая не добирает карты (иначе рука снова вырастет)
    int best = -1;
    for (int i = 0; i < handBefore; ++i) {
        const CardDef& d = cardDef(p0.hand[i]);
        if (d.effect == Effect::DrawCards) continue;
        if (best < 0 || d.cost < cardDef(p0.hand[best]).cost) best = i;
    }
    if (best < 0) best = 0; // в руке только «Протокол Ё» — сыграем его и ждём рост руки
    int drawBack = (cardDef(p0.hand[best]).effect == Effect::DrawCards)
                       ? cardDef(p0.hand[best]).effectValue : 0;
    bool ok = e.playCard(best);
    CHECK(ok);
    const auto& p1 = e.player();
    CHECK(static_cast<int>(p1.hand.size()) == handBefore - 1 + drawBack);
    CHECK(p1.ap < apBefore);
}

static void test_determinism_same_seed() {
    Engine a = makeEngine(777), b = makeEngine(777);
    CHECK(a.stateJson() == b.stateJson());
}

static void test_autoplay_terminates_and_someone_wins_or_draw() {
    for (uint32_t seed = 1; seed <= 40; ++seed) {
        Engine e = makeEngine(seed, 2);
        int guard = 0;
        while (e.winner() == Winner::None && guard++ < 400) {
            // автопилот: сыграть всё, атаковать первым юнитом/лицом
            for (int t = 0; t < 12; ++t) {
                bool played = false;
                for (int i = 0; i < 40; ++i) if (e.playCard(i)) { played = true; break; }
                if (!played) break;
            }
            for (int t = 0; t < 8; ++t) {
                const auto& p = e.player();
                const auto& a = e.ai();
                bool atk = false;
                for (const auto& u : p.field) {
                    if (!u.canAttack) continue;
                    int tgt = a.field.empty() ? -1 : a.field.front().uid;
                    if (e.attackWith(u.uid, tgt)) { atk = true; break; }
                }
                if (!atk) break;
            }
            e.endTurn();
        }
        CHECK(guard < 400);  // партия обязана завершиться
        CHECK(e.winner() != Winner::None);
    }
}

static void test_events_polled_once() {
    Engine e = makeEngine(55);
    std::string first = e.pollEventsJson();
    std::string second = e.pollEventsJson();
    CHECK(first.find("game_start") != std::string::npos);
    CHECK(second == "[]");
}

static void test_winner_codes() {
    Engine e = makeEngine(2024, 3); // «Кетер» — должен проигрываться или заканчиваться
    int guard = 0;
    while (e.winner() == Winner::None && guard++ < 400) {
        for (int i = 0; i < 12; ++i) if (!e.playCard(i)) break;
        e.endTurn();
    }
    CHECK(e.winner() != Winner::None);
}

int main() {
    test_deck_and_hands();
    test_state_json_structure();
    test_play_card_spends_ap_and_hand();
    test_determinism_same_seed();
    test_autoplay_terminates_and_someone_wins_or_draw();
    test_events_polled_once();
    test_winner_codes();

    std::printf("\n%d проверок, %d ошибок\n", g_checks, g_failures);
    return g_failures ? 1 : 0;
}
