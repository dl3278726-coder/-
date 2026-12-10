// ИСИПИ · Протокол Удержания — текстовый клиент (терминал)
// Режимы:
//   isipi_cli                 интерактивная партия в терминале
//   isipi_cli --autoplay N    ИИ против игрока-автопилота N партий (стресс-тест баланса)
//   isipi_cli --diff 1|2|3    сложность Разлома
#include "isipi/engine.h"

#include <cstdio>
#include <iostream>
#include <sstream>
#include <string>
#include <cctype>

using namespace isipi;

static void printBoard(const Engine& e) {
    const auto& p = e.player();
    const auto& a = e.ai();
    std::printf("\n================ З О Н А - 1 9 ================\n");
    std::printf("Ход %d | Зона-19: %d/30 HP | Ядро Разлома: %d/30 HP\n", e.turn(), p.hp, a.hp);
    std::printf("Колода игрока: %zu | Ядро Разлома: %zu\n", p.deck.size(), a.deck.size());
    std::printf("---------------- РАЗЛОМ (поле) ---------------\n");
    if (a.field.empty()) std::printf("  (пусто)\n");
    int i = 0;
    for (const auto& u : a.field) {
        std::printf("  [%d] %s  ATK %d  HP %d/%d\n", i++, cardDef(u.defId).name, u.atk, u.hp, u.maxHp);
    }
    std::printf("---------------- ФОНД (поле) -----------------\n");
    if (p.field.empty()) std::printf("  (пусто)\n");
    i = 0;
    for (const auto& u : p.field) {
        std::printf("  [%d] %s  ATK %d  HP %d/%d  uid=%d%s\n", i++, cardDef(u.defId).name,
                    u.atk, u.hp, u.maxHp, u.uid, u.canAttack ? "" : " (атакует в след. ход)");
    }
    std::printf("---------------- РУКА (%d) ------------------\n", static_cast<int>(p.hand.size()));
    i = 0;
    for (int id : p.hand) {
        const CardDef& d = cardDef(id);
        std::printf("  (%d) [%d ОД] %s", i++, d.cost, d.name);
        if (d.type == CardType::Personnel) std::printf("  %d/%d", d.atk, d.hp);
        std::printf("\n      %s\n", d.text);
    }
    std::printf("ОД: %d/%d\n", p.ap, p.apMax);
    std::printf("==============================================\n");
}

static void drainEvents(Engine& e) {
    // pollEventsJson чистит очередь, печатаем «сырые» строки событий
    std::string js = e.pollEventsJson();
    if (js.size() <= 2) return; // "[]"
    std::printf("  … %s\n", js.c_str());
}

static int difficultyFromArgs(int argc, char** argv) {
    for (int i = 1; i + 1 < argc; ++i)
        if (std::string(argv[i]) == "--diff") return std::stoi(argv[i + 1]);
    return 2;
}

static int autoplayFromArgs(int argc, char** argv) {
    for (int i = 1; i + 1 < argc; ++i)
        if (std::string(argv[i]) == "--autoplay") return std::stoi(argv[i + 1]);
    return 0;
}

// Простейшая эвристика для автопилота: сыграть всё что можно, затем бить юнитов или лицо.
static void autoplayOneTurn(Engine& e) {
    // 1) разыгрываем карты, пока есть ОД
    for (int guard = 0; guard < 12; ++guard) {
        const auto& p = e.player();
        bool played = false;
        for (int i = 0; i < static_cast<int>(p.hand.size()); ++i) {
            if (e.playCard(i)) { played = true; break; }
        }
        if (!played) break;
    }
    // 2) атаки
    for (int guard = 0; guard < 8; ++guard) {
        const auto& p = e.player();
        const auto& a = e.ai();
        bool attacked = false;
        for (const auto& u : p.field) {
            if (!u.canAttack) continue;
            int target = -1;
            if (!a.field.empty()) target = a.field.front().uid;
            if (e.attackWith(u.uid, target)) { attacked = true; break; }
        }
        if (!attacked) break;
    }
    e.endTurn();
}

int main(int argc, char** argv) {
    std::setlocale(LC_ALL, "");
    int diff = difficultyFromArgs(argc, argv);
    int autoplay = autoplayFromArgs(argc, argv);

    if (autoplay > 0) {
        int wins = 0, losses = 0, draws = 0;
        for (int g = 0; g < autoplay; ++g) {
            GameConfig cfg; cfg.difficulty = diff; cfg.seed = static_cast<uint32_t>(g * 2654435761u + 12345u);
            Engine e(cfg);
            int guard = 0;
            while (e.winner() == Winner::None && guard++ < 200) autoplayOneTurn(e);
            if (e.winner() == Winner::Player) ++wins;
            else if (e.winner() == Winner::Ai) ++losses;
            else ++draws;
        }
        std::printf("Автопилот vs Разлом (%d партий, сложность %d): победы %d, поражения %d, ничьи %d\n",
                    autoplay, diff, wins, losses, draws);
        return 0;
    }

    GameConfig cfg; cfg.difficulty = diff; cfg.seed = 0;
    Engine e(cfg);
    std::printf("ИСИПИ · ПРОТОКОЛ УДЕРЖАНИЯ\nФонд SCP против Ядра Разлома. Сложность: %d\n\n", diff);
    std::printf("Команды: 'play N' — сыграть карту N, 'atk U [T]' — юнит uid U бьёт цель T (или -1 = лицо),\n"
                "         'end' — завершить ход, 'quit' — сдаться, 'help' — подсказка\n");

    while (e.winner() == Winner::None) {
        printBoard(e);
        drainEvents(e);
        std::printf("> ");
        std::string line;
        if (!std::getline(std::cin, line)) break;
        std::istringstream iss(line);
        std::string cmd;
        iss >> cmd;
        for (auto& c : cmd) c = static_cast<char>(std::tolower(c));

        if (cmd == "play" || cmd == "p") {
            int idx = -1; iss >> idx;
            if (!e.playCard(idx)) std::printf("  Не вышло (не хватает ОД / карты / места).\n");
        } else if (cmd == "atk" || cmd == "a") {
            int u = -1, t = -1; iss >> u >> t;
            if (!e.attackWith(u, t)) std::printf("  Атака не удалась.\n");
        } else if (cmd == "end" || cmd == "e") {
            e.endTurn();
        } else if (cmd == "help" || cmd == "h" || cmd == "?") {
            std::printf("Команды: play N | atk U [T] | end | quit\n");
        } else if (cmd == "quit" || cmd == "q") {
            std::printf("Вы покинули Зону-19.\n");
            return 0;
        } else if (!cmd.empty()) {
            std::printf("  Неизвестная команда '%s'\n", cmd.c_str());
        }
        drainEvents(e);
    }

    printBoard(e);
    if (e.winner() == Winner::Player) std::printf("\n*** З О Н А - 1 9   У Д Е Р Ж А Л А С Ь ***\n");
    else if (e.winner() == Winner::Ai) std::printf("\n=== РАЗЛОМ ВЫШЕЛ НАРУЖУ ===\n");
    else std::printf("\n=== НИЧЬЯ ===\n");
    return 0;
}
