// ИСИПИ · ПРОТОКОЛ УДЕРЖАНИЯ — «Бакуган»-формат (G0, C++17 без зависимостей)
//
// Правила (полные — docs/RULES.md):
//   Каждый игрок ведёт команду из 5 Бакуган-SCP (случайная пятёрка из ростера).
//   На поле одновременно выложены ворота (до 2). Каждое врата несут шесть
//   кругов усиления — по одному на атрибут.
//   Ход игрока = вывод одного Бакугана на свободную ячейку врат.
//   Схватка на вратах: G-Power = база + бонус атрибута (+100 за превосходство) + бонус врат.
//   Победитель забирает врата. Ничья → бросок Бакт-ядра.
//   Первый набравший 3 врата побеждает. Типов карт и классов SCP нет.
#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace isipi {

// ---------- Атрибуты ----------
enum class Attr : int { Pyrus = 0, Aquos = 1, Ventus = 2, Subterra = 3, Haos = 4, Darkus = 5 };
constexpr int kAttrCount = 6;
const char* attrName(Attr a);
int attrIndex(const char* name);   // -1, если неизвестен

// Превосходство по кругу Бакуган (Pyrus>Ventus>Subterra>Pyrus, Aquos>Pyrus, Haos<->Darkus).
// Возвращает +100 (в единицах G-Power) или 0.
int attrPowerBonus(const char* mine, const char* theirs);

// ---------- Бакуган-карты (единственный тип карты) ----------
struct BattlerDef {
    int id = 0;
    const char* code = "";
    const char* name = "";
    const char* text = "";   // вкусовая строка (SCP-фон)
    const char* attr = "";   // один из шести атрибутов
    int gPower = 0;          // базовый G-Power
};

const std::vector<BattlerDef>& allBattlers();
const BattlerDef& battlerDef(int id);

// ---------- Вратные карты ----------
struct GateDef {
    const char* name = "";
    int boost[kAttrCount] = {0, 0, 0, 0, 0, 0};  // бонус по атрибутам (порядок Pyrus, Aquos, Ventus, Subterra, Haos, Darkus)
};
const std::vector<GateDef>& allGates();
const GateDef& gateDef(int index);

// ---------- Состояние ----------
enum class Winner : int { None = 0, Player = 1, Ai = 2, Draw = 3 };

struct BattleCard {     // выведенный на врата Бакуган
    int uid = 0;
    int defId = 0;
    int side = 0;       // 0 — Фонд, 1 — Разлом
};

struct GateInstance {
    int defIndex = 0;   // индекс в allGates()
    int playerUid = -1; // -1 — ячейка пуста
    int aiUid = -1;
};

struct SideState {
    int gates = 0;              // захваченные врата (цель — 3)
    std::vector<int> roster;    // defId начальной команды (5)
    std::vector<int> remaining; // defId ещё не использованных
    std::vector<int> used;      // defId уже отыгравших (забирались в схватке)
};

struct GameConfig {
    int difficulty = 2;     // 1 — «Сотрудник» (случайно), 2 — «Специалист» (жадно), 3 — «Кетер» (жадно + берёт свободные врата)
    uint32_t seed = 0;      // 0 => случайный seed
};

// ---------- Движок ----------
class Engine {
public:
    explicit Engine(const GameConfig& cfg);

    // --- Ход игрока: вывести Бакугана (индекс в remaining игрока) на врата (индекс в field) ---
    bool deploy(int battlerIndex, int gateFieldIndex);

    // --- Снимки состояния / события ---
    std::string stateJson() const;
    std::string pollEventsJson();       // накопленные события, затем очищает очередь
    Winner winner() const { return winner_; }
    int turn() const { return turn_; }

    const SideState& player() const { return player_; }
    const SideState& ai() const { return ai_; }
    const std::vector<GateInstance>& field() const { return field_; }
    const std::vector<BattleCard>& units() const { return units_; }

private:
    // внутреннее
    void spawnGateIfNeeded();
    void maybeResolveGate(int fieldIndex);
    int  battlerFinalPower(const BattlerDef& def, const GateDef& gate, const char* opposingAttr) const;
    struct AiCandidate { int battlerDefId = 0; int gateDefIndex = 0; int score = 0; };
    struct AiPick { std::vector<AiCandidate> candidates; bool valid = false; };
    AiPick chooseAiMove();      // слепой выбор (до раскрытия хода игрока)
    void executeAiMove(const AiPick& pick);  // исполняет ПЕРВЫЙ всё ещё валидный слепой кандидат
    void checkWinner();
    uint32_t nextRandom();

    void log(const std::string& msg);
    void pushEvent(const std::string& type, const std::string& msg);

    static std::vector<int> buildRoster(bool forPlayer);
    void shuffle(std::vector<int>& v);

    GameConfig cfg_;
    SideState player_;
    SideState ai_;
    std::vector<BattleCard> units_;          // все выведенные экземпляры (для uid)
    std::vector<GateInstance> field_;        // до 2 врат
    int turn_ = 1;
    int nextUid_ = 1;
    Winner winner_ = Winner::None;
    bool playerTurn_ = true;
    std::vector<std::string> log_;
    std::vector<std::string> events_;
    uint32_t rngState_ = 0;
};

// --- JSON-утилиты (доступны и для тестов) ---
std::string jsonEscape(const std::string& s);

} // namespace isipi
