// ИСИПИ · ПРОТОКОЛ УДЕРЖАНИЯ — «Бакуган»-формат, автотесты (без фреймворков)
#include "isipi/engine.h"

#include <cstdio>
#include <string>
#include <cstring>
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

static void test_new_match_setup() {
    Engine e = makeEngine(123);
    const auto& p = e.player();
    const auto& a = e.ai();
    CHECK(p.gates == 0 && a.gates == 0);
    CHECK(p.remaining.size() == 5);     // команда — 5 Бакуган из ростера
    CHECK(a.remaining.size() == 5);
    CHECK(p.roster.size() == 7);
    CHECK(a.roster.size() == 7);
    CHECK(e.turn() == 1);
    CHECK(e.winner() == Winner::None);
    // на столе ровно 2 врата
    CHECK(e.field().size() == 2);
}

static void test_state_json_structure() {
    Engine e = makeEngine(7);
    std::string js = e.stateJson();
    CHECK(js.find("\"gatesToWin\":3") != std::string::npos);
    CHECK(js.find("\"player\"") != std::string::npos);
    CHECK(js.find("\"field\"") != std::string::npos);
    CHECK(js.find("\"boosts\"") != std::string::npos);
    CHECK(js.find("\"gPower\"") != std::string::npos);
    // у ИИ карты скрыты: remaining только у игрока
    CHECK(js.find("\"remainingCount\"") != std::string::npos);
    CHECK(js.find("\"attr\"") != std::string::npos);
}

static void test_deploy_places_battler_and_ai_answers() {
    Engine e = makeEngine(7);
    size_t before = e.player().remaining.size();
    bool ok = e.deploy(0, 0);
    CHECK(ok);
    CHECK(e.player().remaining.size() == before - 1);
    // после хода игрока Разлом тоже делает ход: его remaining уменьшился, либо
    // он уже что-то вывел на поле
    int aiOnField = 0;
    for (const auto& g : e.field()) if (g.aiUid != -1) ++aiOnField;
    CHECK(aiOnField >= 1 || e.ai().remaining.size() < 5);
}

static void test_invalid_deploy_rejected() {
    Engine e = makeEngine(7);
    CHECK(!e.deploy(99, 0));        // нет такого Бакугана
    CHECK(!e.deploy(0, 99));        // нет таких врат
    e.deploy(0, 0);                  // первая ячейка занята
    // повторный вывод в ту ячейку, где ещё стоит наш Бакуган, — отказ;
    // если схватка уже состоялась и врата сменились — проверять нечего
    bool checked = false;
    for (int g = 0; g < static_cast<int>(e.field().size()); ++g) {
        if (e.field()[g].playerUid != -1) { CHECK(!e.deploy(0, g)); checked = true; break; }
    }
    if (!checked) CHECK(true);
}

static void test_deploy_triggers_battle_and_capture() {
    Engine e = makeEngine(99);
    // выводим во все врата по очереди, пока не произойдёт хотя бы одна схватка
    bool sawBattle = false;
    for (int step = 0; step < 20 && !sawBattle; ++step) {
        const auto& f = e.field();
        bool moved = false;
        for (int b = 0; b < static_cast<int>(e.player().remaining.size()) && !moved; ++b) {
            for (int g = 0; g < static_cast<int>(f.size()); ++g) {
                if (f[g].playerUid == -1 && e.deploy(b, g)) { moved = true; break; }
            }
        }
        if (!moved) break;
        std::string ev = e.pollEventsJson();
        if (ev.find("\"gate_captured\"") != std::string::npos) sawBattle = true;
    }
    CHECK(sawBattle);
}

static void test_determinism_same_seed() {
    Engine a = makeEngine(777), b = makeEngine(777);
    for (int turn = 0; turn < 10 && a.winner() == Winner::None && b.winner() == Winner::None; ++turn) {
        auto move = [](Engine& e) {
            const auto& f = e.field();
            for (int bi = 0; bi < static_cast<int>(e.player().remaining.size()); ++bi)
                for (int g = 0; g < static_cast<int>(f.size()); ++g)
                    if (f[g].playerUid == -1 && e.deploy(bi, g)) return true;
            return false;
        };
        move(a); move(b);
        CHECK(a.player().gates == b.player().gates);
        CHECK(a.ai().gates == b.ai().gates);
        CHECK(a.stateJson() == b.stateJson());
    }
}

static void test_autoplay_terminates() {
    for (uint32_t seed = 1; seed <= 30; ++seed) {
        Engine e = makeEngine(seed, 2);
        int guard = 0;
        while (e.winner() == Winner::None && guard++ < 100) {
            const auto& f = e.field();
            bool moved = false;
            for (int b = 0; b < static_cast<int>(e.player().remaining.size()) && !moved; ++b) {
                for (int g = 0; g < static_cast<int>(f.size()); ++g) {
                    if (f[g].playerUid == -1 && e.deploy(b, g)) { moved = true; break; }
                }
            }
            if (!moved) break;
        }
        CHECK(e.winner() != Winner::None);
        // победитель набрал 3 врата, либо у кого-то кончились Бакуганы
        int totalGates = e.player().gates + e.ai().gates;
        CHECK(totalGates >= 1);
    }
}

static void test_events_polled_once() {
    Engine e = makeEngine(7);
    std::string first = e.pollEventsJson();
    CHECK(first.find("game_start") != std::string::npos);
    std::string second = e.pollEventsJson();
    CHECK(second == "[]");
}

static void test_attr_advantage() {
    CHECK(attrPowerBonus("Pyrus", "Ventus") == 100);
    CHECK(attrPowerBonus("Ventus", "Subterra") == 100);
    CHECK(attrPowerBonus("Subterra", "Pyrus") == 100);
    CHECK(attrPowerBonus("Aquos", "Pyrus") == 100);
    CHECK(attrPowerBonus("Haos", "Darkus") == 100);
    CHECK(attrPowerBonus("Darkus", "Haos") == 100);
    CHECK(attrPowerBonus("Pyrus", "Aquos") == 0);
    CHECK(attrPowerBonus("Subterra", "Ventus") == 0);
    CHECK(attrPowerBonus("Haos", "Pyrus") == 0);
}

static void test_battler_catalog() {
    // все Бакуганы — SCP, без типов и классов
    for (const auto& d : allBattlers()) {
        CHECK(std::strncmp(d.name, "SCP-", 4) == 0);
        CHECK(d.gPower >= 300 && d.gPower <= 900);
        CHECK(attrIndex(d.attr) >= 0);
    }
}

static void test_winner_codes() {
    CHECK(static_cast<int>(Winner::None) == 0);
    CHECK(static_cast<int>(Winner::Player) == 1);
    CHECK(static_cast<int>(Winner::Ai) == 2);
    CHECK(static_cast<int>(Winner::Draw) == 3);
}

int main() {
    test_new_match_setup();
    test_state_json_structure();
    test_deploy_places_battler_and_ai_answers();
    test_invalid_deploy_rejected();
    test_deploy_triggers_battle_and_capture();
    test_determinism_same_seed();
    test_autoplay_terminates();
    test_events_polled_once();
    test_attr_advantage();
    test_battler_catalog();
    test_winner_codes();

    std::printf("\n%d проверок, %d ошибок\n", g_checks, g_failures);
    return g_failures ? 1 : 0;
}
