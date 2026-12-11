// ИСИПИ · Протокол Удержания — игровой движок Фонда SCP
// C++17, без внешних зависимостей. Ядро общее для CLI, Kivy (ctypes) и OpenGL-клиента.
#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace isipi {

// ---------- Типы карт ----------
enum class CardType { Personnel = 0, Anomaly = 1, Protocol = 2 };

enum class Effect : int {
    None = 0,
    HealSelfOnPlay = 1,     // «Доктор Клейн»: лечит Зону при разыгрывании
    DamageAllEnemyUnits = 2,// «Тревога» / «Нестабильность реальности»
    DamageFace = 3,         // «Шёпот из-за барьера»: урон по Зоне/Ядру напрямую
    HealFacility = 4,       // «Амнезиаки»
    DrawCards = 5,          // «Протокол Ё»
    StunEnemyUnits = 6,     // «Стазис-поле»
    DamageAllUnitsBothSides = 7 // резерв, не используется базовыми картами
};

struct CardDef {
    int id = 0;
    const char* code = "";     // машинный код, напр. "scp096"
    const char* name = "";     // отображаемое имя (RU)
    const char* text = "";     // текст правила (RU)
    CardType type = CardType::Personnel;
    int cost = 0;
    int atk = 0;               // для юнитов (B-Power)
    int hp = 0;                // для юнитов
    Effect effect = Effect::None;
    int effectValue = 0;
    const char* scpClass = "";  // Safe / Euclid / Keter / ""
    const char* attr = "";      // Pyrus / Aquos / Ventus / Subterra / Haos / Darkus
};

// Бонус атрибута в схватке (0 или +2):
//  Pyrus > Ventus > Subterra > Pyrus  (природный треугольник)
//  Aquos > Pyrus                      (вода гасит пламя)
//  Haos <-> Darkus                    (взаимный бонус +2)
//  Всё остальное — без бонуса.
int attrPowerBonus(const char* mine, const char* theirs);

const std::vector<CardDef>& allCardDefs();
const CardDef& cardDef(int id);

// ---------- Юниты на столе ----------
// Боевой статус + врата Бакуган (выдаются при выходе по порядку: серебро, золото, пустота)
enum class Gate : int { None = 0, Silver = 1, Gold = 2, Void = 3 };

struct Unit {
    int uid = 0;
    int defId = 0;
    int atk = 0;
    int hp = 0;
    int maxHp = 0;
    bool canAttack = false;
    bool stunned = false;
    bool justSummoned = false;
    Gate gate = Gate::None;   // врата Бакуган, назначаются при призыве
    bool gateRevealed = false;// раскрыта при первой схватке
};

// ---------- Стороны ----------
enum class Winner : int { None = 0, Player = 1, Ai = 2, Draw = 3 };

struct SideState {
    int hp = 30;
    int maxHp = 30;
    int ap = 0;
    int apMax = 3;
    int fatigue = 0;
    int contained = 0;      // сколько вражеских юнитов уничтожено (вкусовая статистика)
    int lostUnits = 0;
    std::vector<int> deck;  // id определений карт, вершина = back()
    std::vector<int> hand;  // id определений карт
    std::vector<Unit> field;// максимум 4
    int gateIndex = 0;      // сколько врат израсходовано при призыве (порядок: Silver, Gold, Void)
    static constexpr int kMaxField = 4;
    static constexpr Gate kGateOrder[3] = {Gate::Silver, Gate::Gold, Gate::Void};
};

struct GameConfig {
    int difficulty = 2;     // 1 — «Сотрудник», 2 — «Специалист», 3 — «Кетер»
    uint32_t seed = 0;      // 0 => случайный seed
};

// ---------- Движок ----------
class Engine {
public:
    explicit Engine(const GameConfig& cfg);

    // --- Ход игрока ---
    bool playCard(int handIndex);                     // сыграть карту с руки
    bool attackWith(int attackerUid, int targetUid);  // targetUid == -1 => атака по Ядру/Зоне
    void endTurn();                                   // закончить ход игрока; затем ход ИИ

    // --- Снимки состояния / события ---
    std::string stateJson() const;
    std::string pollEventsJson();       // возвращает накопившиеся события и очищает их
    Winner winner() const { return winner_; }
    int turn() const { return turn_; }

    const SideState& player() const { return player_; }
    const SideState& ai() const { return ai_; }

private:
    // ходовые фазы
    void startPlayerTurn();
    void startAiTurn();
    void aiTakeTurn();
    bool aiPlayOne(int& aiAp);
    void aiDeclareAttacks();

    // прикладная логика
    void drawCard(SideState& side, bool isPlayer);
    bool summon(SideState& side, const CardDef& def);
    bool resolveProtocol(SideState& side, const CardDef& def);
    void damageUnit(SideState& side, Unit& u, int amount);
    void cleanupDead();               // убрать умерших с полей + счётчики
    void checkWinner();
    int  aiApForTurn() const;
    int  gateBonus(const Unit& u, const char* defenderAttr) const; // бонус врат в схватке
    void bakuCoreFlip(SideState& side, int unitUid);  // бросок Бакт-ядра после схватки
    uint32_t nextRandom();                            // xorshift32, общий генератор

    void log(const std::string& msg);
    void pushEvent(const std::string& type, const std::string& msg);

    static std::vector<int> buildDeck(bool forPlayer);
    void shuffle(std::vector<int>& deck);

    GameConfig cfg_;
    SideState player_;
    SideState ai_;
    int turn_ = 0;          // номер хода игрока, начинается с 1
    int nextUid_ = 1;
    Winner winner_ = Winner::None;
    bool playerTurn_ = true;
    std::vector<std::string> log_;
    std::vector<std::string> events_;  // json-фрагменты событий
    uint32_t rngState_ = 0;
};

// --- JSON-утилиты (доступны и для тестов) ---
std::string jsonEscape(const std::string& s);

} // namespace isipi
