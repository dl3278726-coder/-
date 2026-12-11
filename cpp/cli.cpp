// ИСИПИ · ПРОТОКОЛ УДЕРЖАНИЯ — текстовый клиент (терминал), «Бакуган»-формат
//   isipi_cli                 интерактивная партия в терминале
//   isipi_cli --autoplay N    автопилот vs автопилот N партий (стресс-тест баланса)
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
    std::printf("\n================ Б А К У - S C P ================\n");
    std::printf("Ход %d | Врата Фонда: %d/3 | Врата Разлома: %d/3\n", e.turn(), p.gates, a.gates);
    std::printf("В резерве Разлома: %zu\n", a.remaining.size());
    std::printf("---------------- В Р А Т А =====================\n");
    int gi = 0;
    for (const auto& g : e.field()) {
        const GateDef& gd = gateDef(g.defIndex);
        std::printf("  Врата [%d] «%s»\n", gi, gd.name);
        std::printf("    бонусы: Pyrus+%d Aquos+%d Ventus+%d Subterra+%d Haos+%d Darkus+%d\n",
                    gd.boost[0], gd.boost[1], gd.boost[2], gd.boost[3], gd.boost[4], gd.boost[5]);
        auto showUnit = [&](int uid, const char* who) {
            for (const auto& u : e.units()) if (u.uid == uid) {
                const BattlerDef& d = battlerDef(u.defId);
                std::printf("    %-8s %s  G-Power %d · %s\n", who, d.name, d.gPower, d.attr);
                return;
            }
            std::printf("    %-8s (uid=%d)\n", who, uid);
        };
        if (g.playerUid == -1) std::printf("    Фонд:    (пусто)\n"); else showUnit(g.playerUid, "Фонд:");
        if (g.aiUid == -1)     std::printf("    Разлом:  (пусто)\n"); else showUnit(g.aiUid, "Разлом:");
        ++gi;
    }
    std::printf("---------- ВАША КОМАНДА (%zu) ----------\n", p.remaining.size());
    int i = 0;
    for (int id : p.remaining) {
        const BattlerDef& d = battlerDef(id);
        std::printf("  (%d) %s  G-Power %d · %s\n        %s\n", i++, d.name, d.gPower, d.attr, d.text);
    }
    std::printf("==============================================\n");
}

static void drainEvents(Engine& e) {
    std::string js = e.pollEventsJson();
    if (js.size() > 2) std::printf("  … %s\n", js.c_str());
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
            while (e.winner() == Winner::None && guard++ < 200) {
                // автопилот (жадный, зеркало ИИ): выиграть схватку, если можно; иначе занять выгодные врата
                const auto& fp = e.player();
                const auto& fv = e.field();
                int bestB = -1, bestG = -1, bestScore = -1000000000;
                for (int b = 0; b < static_cast<int>(fp.remaining.size()); ++b) {
                    const BattlerDef& bd = battlerDef(fp.remaining[b]);
                    int bi = attrIndex(bd.attr);
                    for (int gidx = 0; gidx < static_cast<int>(fv.size()); ++gidx) {
                        if (fv[gidx].playerUid != -1) continue;
                        const GateDef& gd = gateDef(fv[gidx].defIndex);
                        int myTotal = bd.gPower + (bi >= 0 ? gd.boost[bi] : 0);
                        int score = myTotal / 3;
                        if (fv[gidx].aiUid != -1) {
                            const BattlerDef* pd = nullptr;
                            for (const auto& u : e.units()) if (u.uid == fv[gidx].aiUid) { pd = &battlerDef(u.defId); break; }
                            if (pd) {
                                int pi = attrIndex(pd->attr);
                                int pTotal = pd->gPower + (pi >= 0 ? gd.boost[pi] : 0) + attrPowerBonus(pd->attr, bd.attr);
                                int mTotal = myTotal + attrPowerBonus(bd.attr, pd->attr);
                                score = mTotal - pTotal;
                            }
                        }
                        if (score > bestScore) { bestScore = score; bestB = b; bestG = gidx; }
                    }
                }
                if (bestB < 0) break;
                e.deploy(bestB, bestG);
            }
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
    std::printf("ИСИПИ · ПРОТОКОЛ УДЕРЖАНИЯ — «Бакуган»-формат\nФонд против Разлома. Сложность: %d\n\n", diff);
    std::printf("Команды: 'deploy N G' — вывести Бакугана N на врата G,\n"
                "         'team' — показать команду, 'quit' — сдаться\n");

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

        if (cmd == "deploy" || cmd == "d") {
            int n = -1, g = -1; iss >> n >> g;
            if (!e.deploy(n, g)) std::printf("  Не вышло.\n");
        } else if (cmd == "team" || cmd == "t") {
            printBoard(e);
        } else if (cmd == "quit" || cmd == "q") {
            std::printf("Вы покинули врата.\n");
            return 0;
        } else if (cmd.empty()) {
            // пустая строка — ничего
        } else {
            std::printf("  Неизвестная команда '%s'\n", cmd.c_str());
        }
        drainEvents(e);
    }

    if (e.winner() == Winner::Player) std::printf("\n*** ФОНД ЗАБРАЛ ВРАТА. РАЗЛОМ СДЕРЖАН ***\n");
    else if (e.winner() == Winner::Ai) std::printf("\n=== РАЗЛОМ ЗАБРАЛ ВРАТА ===\n");
    else std::printf("\n=== НИЧЬЯ ===\n");
    return 0;
}
