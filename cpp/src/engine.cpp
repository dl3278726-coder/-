// ИСИПИ · Протокол Удержания — реализация движка
#include "isipi/engine.h"

#include <algorithm>
#include <cstdio>
#include <cstring>
#include <random>
#include <sstream>

namespace isipi {

// ============================================================
//  Каталог карт
// ============================================================
static const std::vector<CardDef> kCards = {
    // ---- Сдерживаемые SCP Фонда (колода игрока) ----
    {1,  "scp999",   "SCP-999 «Тыквенный джек»", "Safe · Aquos. 1/2. Дружелюбная слизь. При розыгрыше: Зона +2 HP.",
     CardType::Personnel, 1, 1, 2, Effect::HealSelfOnPlay, 2, "Safe", "Aquos"},
    {2,  "scp055",   "SCP-055 «Несуществующий»", "Euclid · Ventus. 1/2. Объект, которого не существует. Оттого страшно.",
     CardType::Personnel, 1, 1, 2, Effect::None, 0, "Euclid", "Ventus"},
    {3,  "scp1471",  "SCP-1471 «Мишка Тедди»", "Euclid · Darkus. 1/3. Врагам снится один и тот же сон.",
     CardType::Personnel, 2, 1, 3, Effect::None, 0, "Euclid", "Darkus"},
    {4,  "scp073",   "SCP-073 «Каин»", "Safe · Pyrus. 3/2. Проклятие братьев: он говорит с Богом. И отдаёт приказы.",
     CardType::Personnel, 2, 3, 2, Effect::None, 0, "Safe", "Pyrus"},
    {5,  "scp372",   "SCP-372 «Невидимка»", "Safe · Haos. 2/2. Гладкие чешуйки отражают всё: свет, взгляд, судьбу.",
     CardType::Personnel, 2, 2, 2, Effect::None, 0, "Safe", "Haos"},
    {6,  "scp079",   "SCP-079 «Разум»", "Keter · Ventus. 2/3. Знает каждый порт Зоны. И недолюбливает вас.",
     CardType::Personnel, 3, 2, 3, Effect::None, 0, "Keter", "Ventus"},
    {7,  "scp343",   "SCP-343 «Бог»", "Keter · Haos. 5/5. Всемогущ. Добр. Записывается в журнал как «Пациент Б».",
     CardType::Personnel, 6, 5, 5, Effect::None, 0, "Keter", "Haos"},
    {8,  "amnestics","Амнезиаки", "Протокол: Зона восстанавливает 8 HP.",
     CardType::Protocol, 2, 0, 0, Effect::HealFacility, 8, "", ""},
    {9,  "protocol_yo","Протокол Ё", "Протокол: возьмите 2 карты.",
     CardType::Protocol, 1, 0, 0, Effect::DrawCards, 2, "", ""},
    {10, "alarm",    "Тревога", "Протокол: 2 урона всем аномалиям Разлома.",
     CardType::Protocol, 2, 0, 0, Effect::DamageAllEnemyUnits, 2, "", ""},
    {11, "stasis",   "Стазис-поле", "Протокол: аномалии обездвижены до своего следующего хода.",
     CardType::Protocol, 2, 0, 0, Effect::StunEnemyUnits, 0, "", ""},

    // ---- Разлом (колода ИИ) ----
    {20, "scp173",    "SCP-173 «Скульптура»", "Keter · Subterra. 2/1. Неподвижен, пока вы смотрите.",
     CardType::Anomaly, 1, 2, 1, Effect::None, 0, "Keter", "Subterra"},
    {21, "scp049",    "SCP-049 «Чумной Доктор»", "Euclid · Darkus. 2/2. Лечит всех. Навечно.",
     CardType::Anomaly, 2, 2, 2, Effect::None, 0, "Euclid", "Darkus"},
    {22, "scp3008",   "SCP-3008 «Гигант IKEA»", "Keter · Subterra. 3/3. Сборка обязательна.",
     CardType::Anomaly, 3, 3, 3, Effect::None, 0, "Keter", "Subterra"},
    {23, "scp087",    "SCP-087-1 «Существо лестницы»", "Euclid · Ventus. 3/2. Не смотрите вниз.",
     CardType::Anomaly, 3, 3, 2, Effect::None, 0, "Euclid", "Ventus"},
    {24, "scp096",    "SCP-096 «Скромник»", "Keter · Haos. 4/3. Не показывайте ему лицо.",
     CardType::Anomaly, 4, 4, 3, Effect::None, 0, "Keter", "Haos"},
    {25, "scp106",    "SCP-106 «Старик»", "Keter · Aquos. 4/4. Приходит сквозь стены и лужи слизи.",
     CardType::Anomaly, 5, 4, 4, Effect::None, 0, "Keter", "Aquos"},
    {26, "scp682",    "SCP-682 «Жёсткий Низверженец»", "Keter · Pyrus. 6/6. Ненавидит всё живое. Сгорает за двоих.",
     CardType::Anomaly, 6, 6, 6, Effect::None, 0, "Keter", "Pyrus"},
    {27, "instability","Нестабильность реальности", "Событие Разлома: 1 урон всем юнитам Фонда.",
     CardType::Protocol, 2, 0, 0, Effect::DamageAllEnemyUnits, 1, "", ""},
    {28, "whisper",   "Шёпот из-за барьера", "Событие Разлома: 3 урона по Зоне-19.",
     CardType::Protocol, 2, 0, 0, Effect::DamageFace, 3, "", ""},
};

const std::vector<CardDef>& allCardDefs() { return kCards; }

const CardDef& cardDef(int id) {
    for (const auto& c : kCards) if (c.id == id) return c;
    return kCards.front(); // некорректный id не должен ронять движок
}

int attrPowerBonus(const char* mine, const char* theirs) {
    if (!mine || !theirs || !*mine || !*theirs) return 0;
    auto eq = [](const char* a, const char* b) { return std::strcmp(a, b) == 0; };
    // природный треугольник
    if (eq(mine, "Pyrus")    && eq(theirs, "Ventus"))   return 2;
    if (eq(mine, "Ventus")   && eq(theirs, "Subterra")) return 2;
    if (eq(mine, "Subterra") && eq(theirs, "Pyrus"))    return 2;
    // вода против огня
    if (eq(mine, "Aquos")    && eq(theirs, "Pyrus"))    return 2;
    // тьма и свет — взаимный бонус
    if (eq(mine, "Haos")     && eq(theirs, "Darkus"))   return 2;
    if (eq(mine, "Darkus")   && eq(theirs, "Haos"))     return 2;
    return 0;
}

static const char* cardTypeName(CardType t) {
    switch (t) {
        case CardType::Personnel: return "personnel";
        case CardType::Anomaly:   return "anomaly";
        case CardType::Protocol:  return "protocol";
    }
    return "?";
}

// ============================================================
//  JSON
// ============================================================
std::string jsonEscape(const std::string& s) {
    std::string out;
    out.reserve(s.size() + 8);
    for (char ch : s) {
        switch (ch) {
            case '"':  out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n";  break;
            case '\r': out += "\\r";  break;
            case '\t': out += "\\t";  break;
            default:
                if (static_cast<unsigned char>(ch) < 0x20) {
                    char buf[8];
                    std::snprintf(buf, sizeof buf, "\\u%04x", ch);
                    out += buf;
                } else {
                    out += ch;
                }
        }
    }
    return out;
}

// ============================================================
//  Построение колод
// ============================================================
std::vector<int> Engine::buildDeck(bool forPlayer) {
    struct Entry { int id; int count; };
    static const Entry kPlayerDeck[] = {
        {1,3},{2,3},{3,3},{4,2},{5,3},{6,1},{7,1}, // SCP Фонда, 16
        {8,2},{9,2},{10,3},{11,2}                   // протоколы, 9  → 25
    };
    static const Entry kAiDeck[] = {
        {20,3},{21,3},{22,2},{23,3},{24,2},{25,2},{26,1}, // SCP Разлома, 16
        {27,4},{28,4}                                     // события, 8 → 24
    };
    std::vector<int> deck;
    const Entry* table = forPlayer ? kPlayerDeck : kAiDeck;
    size_t count = forPlayer ? sizeof(kPlayerDeck) / sizeof(kPlayerDeck[0])
                             : sizeof(kAiDeck) / sizeof(kAiDeck[0]);
    for (size_t i = 0; i < count; ++i)
        for (int j = 0; j < table[i].count; ++j) deck.push_back(table[i].id);
    return deck;
}

void Engine::shuffle(std::vector<int>& deck) {
    // xorshift32 — детерминированный при заданном seed
    for (size_t i = deck.size(); i-- > 1;) {
        size_t j = nextRandom() % (i + 1);
        std::swap(deck[i], deck[j]);
    }
}

// ============================================================
//  Конструктор / старт
// ============================================================
Engine::Engine(const GameConfig& cfg) : cfg_(cfg) {
    rngState_ = cfg.seed ? cfg.seed : static_cast<uint32_t>(std::random_device{}());
    if (rngState_ == 0) rngState_ = 0x9E3779B9u;

    player_.hp = player_.maxHp = 30;
    ai_.hp     = ai_.maxHp     = 30;
    player_.apMax = 3;
    ai_.apMax     = aiApForTurn(); // выставляется по сложности

    player_.deck = buildDeck(true);
    ai_.deck     = buildDeck(false);
    shuffle(player_.deck);
    shuffle(ai_.deck);

    // стартовая рука: 4 карты каждому
    for (int i = 0; i < 4; ++i) {
        drawCard(player_, true);
        drawCard(ai_, false);
    }

    turn_ = 1;
    playerTurn_ = true;
    startPlayerTurn();
    log("Зона-19. Условия содержания в норме. Пока что.");
    pushEvent("game_start", "Партия началась");
}

int Engine::aiApForTurn() const {
    switch (cfg_.difficulty) {
        case 1:  return 2;   // «Сотрудник» — лень Разлома
        case 3:  return 4;   // «Кетер» — чистый ужас
        default: return 3;   // «Специалист»
    }
}

// ============================================================
//  Базовые операции
// ============================================================
void Engine::drawCard(SideState& side, bool isPlayer) {
    if (side.deck.empty()) {
        side.fatigue += 1;
        side.hp -= side.fatigue;
        pushEvent("fatigue", (isPlayer ? "Зона-19" : "Разлом") +
                    std::string(" исчерпал колоду: -") + std::to_string(side.fatigue) + " HP");
        log((isPlayer ? "Зона-19" : "Разлом") + std::string(": колода пуста, усталость -") +
            std::to_string(side.fatigue));
        checkWinner();
        return;
    }
    int id = side.deck.back();
    side.deck.pop_back();
    side.hand.push_back(id);
}

// ---------- Врата Бакуган ----------
// Каждая сторона получает 3 врата в фиксированном порядке: серебро → золото → пустота.
// Призванный юнит занимает следующие врата (Sliver/Gold/Void).
//   Silver — +2 B-Power в любой схватке.
//   Gold   — +3 B-Power в схватке, если атрибут юнита сильнее атрибута цели.
//   Void   — после уничтожения юнита в схватке владелец добирает 1 карту.
// Против базы (Ядро/Зона) врата не действуют.
uint32_t Engine::nextRandom() {
    rngState_ ^= rngState_ << 13;
    rngState_ ^= rngState_ >> 17;
    rngState_ ^= rngState_ << 5;
    return rngState_;
}

int Engine::gateBonus(const Unit& u, const char* defenderAttr) const {
    switch (u.gate) {
        case Gate::Silver: return 2;
        case Gate::Gold: {
            const char* myAttr = cardDef(u.defId).attr;
            return attrPowerBonus(myAttr, defenderAttr) > 0 ? 3 : 0;
        }
        case Gate::Void:  return 0;
        default: return 0;
    }
}

void Engine::bakuCoreFlip(SideState& side, int unitUid) {
    // Бросок Бакт-ядра: победитель схватки (выживший юнит) усиливается.
    for (auto& u : side.field) {
        if (u.uid != unitUid) continue;
        if (nextRandom() % 2 == 0) {
            u.atk += 1;
            pushEvent("core", std::string("Бакт-ядро: ") + cardDef(u.defId).name + " +1 B-Power");
            log("Бакт-ядро: +1 B-Power");
        } else {
            u.hp += 1; u.maxHp += 1;
            pushEvent("core", std::string("Бакт-ядро: ") + cardDef(u.defId).name + " +1 HP");
            log("Бакт-ядро: +1 HP");
        }
        return;
    }
}

bool Engine::summon(SideState& side, const CardDef& def) {
    if (static_cast<int>(side.field.size()) >= SideState::kMaxField) return false;
    Unit u;
    u.uid = nextUid_++;
    u.defId = def.id;
    u.atk = def.atk;
    u.hp = def.hp;
    u.maxHp = def.hp;
    u.canAttack = true;      // без болезни призыва — партия идёт быстрее
    u.stunned = false;
    u.justSummoned = true;
    if (side.gateIndex < 3) {
        u.gate = SideState::kGateOrder[side.gateIndex++];
    }
    side.field.push_back(u);
    return true;
}

bool Engine::resolveProtocol(SideState& side, const CardDef& def) {
    SideState& enemy = (&side == &player_) ? ai_ : player_;
    switch (def.effect) {
        case Effect::HealSelfOnPlay: // не должно сюда попадать, но на всякий случай
            side.hp = std::min(side.maxHp, side.hp + def.effectValue);
            pushEvent("heal", std::string("+") + std::to_string(def.effectValue) + " HP");
            return true;
        case Effect::DamageAllEnemyUnits:
            for (auto& u : enemy.field) { u.hp -= def.effectValue; }
            pushEvent("aoe", std::string(def.name) + ": " + std::to_string(def.effectValue) + " урона всем вражеским юнитам");
            log(std::string(def.name) + ": " + std::to_string(def.effectValue) + " ед. урона по полю противника");
            cleanupDead();
            return true;
        case Effect::DamageFace:
            enemy.hp -= def.effectValue;
            pushEvent("face", std::string(def.name) + ": " + std::to_string(def.effectValue) + " урона по Зоне");
            log(std::string(def.name) + ": +" + std::to_string(def.effectValue) + " урона по " +
                (&enemy == &player_ ? "Зоне-19" : "Ядру Разлома"));
            checkWinner();
            return true;
        case Effect::HealFacility:
            side.hp = std::min(side.maxHp, side.hp + def.effectValue);
            pushEvent("heal", std::string(def.name) + ": +" + std::to_string(def.effectValue) + " HP");
            log(std::string(def.name) + ": Зона +" + std::to_string(def.effectValue) + " HP");
            return true;
        case Effect::DrawCards:
            for (int i = 0; i < def.effectValue; ++i) drawCard(side, &side == &player_);
            pushEvent("draw", std::string(def.name) + ": добор " + std::to_string(def.effectValue) + " карт");
            log(std::string(def.name) + ": добор " + std::to_string(def.effectValue) + " карт");
            return true;
        case Effect::StunEnemyUnits:
            for (auto& u : enemy.field) { u.stunned = true; u.canAttack = false; }
            pushEvent("stun", std::string(def.name) + ": вражеские юниты обездвижены");
            log(std::string(def.name) + ": противник пропустит атаки");
            return true;
        default:
            return true;
    }
}

void Engine::damageUnit(SideState& /*side*/, Unit& u, int amount) {
    u.hp -= amount;
}

void Engine::cleanupDead() {
    auto sweep = [&](SideState& side, bool isPlayer) {
        size_t before = side.field.size();
        side.field.erase(std::remove_if(side.field.begin(), side.field.end(),
                                        [](const Unit& u) { return u.hp <= 0; }),
                         side.field.end());
        size_t killed = before - side.field.size();
        if (killed) {
            side.lostUnits += static_cast<int>(killed);
            if (isPlayer) ai_.contained += static_cast<int>(killed); else player_.contained += static_cast<int>(killed);
            pushEvent("unit_destroyed", std::to_string(killed) + (isPlayer ? " SCP Фонда вырвалось в Разлом" : " аномали(й) сдержано"));
            log(isPlayer ? std::to_string(killed) + " SCP потеряно"
                         : std::to_string(killed) + " аномалий сдержано");
        }
    };
    sweep(player_, true);
    sweep(ai_, false);
    checkWinner();
}

void Engine::checkWinner() {
    if (winner_ != Winner::None) return;
    bool pDead = player_.hp <= 0;
    bool aDead = ai_.hp <= 0;
    if (pDead && aDead) { winner_ = Winner::Draw; pushEvent("game_over", "Взаимное уничтожение. Ничья."); return; }
    if (aDead) { winner_ = Winner::Player; pushEvent("game_over", "Ядро Разлома уничтожено. Зона-19 устояла."); return; }
    if (pDead) { winner_ = Winner::Ai;     pushEvent("game_over", "Зона-19 пала. Разлом вышел наружу."); return; }
    if (turn_ > 30) {
        if (player_.hp == ai_.hp) winner_ = Winner::Draw;
        else winner_ = player_.hp > ai_.hp ? Winner::Player : Winner::Ai;
        pushEvent("game_over", "Лимит времени: исход по очкам здоровья.");
    }
}

void Engine::log(const std::string& msg) { log_.push_back(msg); }
void Engine::pushEvent(const std::string& type, const std::string& msg) {
    events_.push_back(std::string("{\"type\":\"") + jsonEscape(type) + "\",\"msg\":\"" + jsonEscape(msg) + "\"}");
}

// ============================================================
//  Фазы хода
// ============================================================
void Engine::startPlayerTurn() {
    SideState& p = player_;
    p.apMax = 3;
    p.ap = p.apMax;
    for (auto& u : p.field) { u.canAttack = !u.stunned; u.stunned = false; u.justSummoned = false; }
    if (turn_ > 1) drawCard(p, true);   // первый ход: рука уже из 4 карт
}

void Engine::startAiTurn() {
    SideState& a = ai_;
    a.apMax = aiApForTurn();
    a.ap = a.apMax;
    for (auto& u : a.field) { u.canAttack = !u.stunned; u.stunned = false; u.justSummoned = false; }
    drawCard(a, false);
}

bool Engine::playCard(int handIndex) {
    if (winner_ != Winner::None || !playerTurn_) return false;
    SideState& p = player_;
    if (handIndex < 0 || handIndex >= static_cast<int>(p.hand.size())) return false;
    int defId = p.hand[handIndex];
    const CardDef& def = cardDef(defId);
    if (p.ap < def.cost) { pushEvent("error", "Недостаточно ОД (очков действий)"); return false; }

    if (def.type == CardType::Personnel) {
        if (static_cast<int>(p.field.size()) >= SideState::kMaxField) {
            pushEvent("error", "Поле заполнено (максимум 4 юнита)");
            return false;
        }
    }

    p.ap -= def.cost;
    p.hand.erase(p.hand.begin() + handIndex);

    if (def.type == CardType::Personnel) {
        summon(p, def); // врата назначаются внутри summon()
        if (def.effect == Effect::HealSelfOnPlay) {
            p.hp = std::min(p.maxHp, p.hp + def.effectValue);
            pushEvent("heal", std::string(def.name) + ": Зона +" + std::to_string(def.effectValue) + " HP");
            log(std::string(def.name) + " выходит: Зона +" + std::to_string(def.effectValue) + " HP");
        } else {
            pushEvent("summon", std::string("На поле: ") + def.name);
            log(std::string("В игру вступает ") + def.name);
        }
    } else if (def.type == CardType::Protocol) {
        resolveProtocol(p, def);
    }
    checkWinner();
    return true;
}

bool Engine::attackWith(int attackerUid, int targetUid) {
    if (winner_ != Winner::None || !playerTurn_) return false;
    SideState& p = player_;
    SideState& a = ai_;
    auto it = std::find_if(p.field.begin(), p.field.end(),
                           [&](const Unit& u) { return u.uid == attackerUid; });
    if (it == p.field.end()) return false;
    if (!it->canAttack) { pushEvent("error", "Этот юнит не может атаковать"); return false; }

    if (targetUid == -1) {
        a.hp -= it->atk;
        pushEvent("attack_face", std::string("Атака по Ядру Разлома: -") + std::to_string(it->atk));
        log(std::string("Атака по Ядру: -") + std::to_string(it->atk) + " HP");
    } else {
        auto tid = std::find_if(a.field.begin(), a.field.end(),
                                [&](const Unit& u) { return u.uid == targetUid; });
        if (tid == a.field.end()) return false;
        const char* myAttr = cardDef(it->defId).attr;
        const char* foeAttr = cardDef(tid->defId).attr;
        int myDmg = it->atk + attrPowerBonus(myAttr, foeAttr) + gateBonus(*it, foeAttr);
        int foeDmg = tid->atk + attrPowerBonus(foeAttr, myAttr) + gateBonus(*tid, myAttr);
        // раскрытие врат — первая схватка с их участием
        if (!it->gateRevealed && it->gate != Gate::None) {
            it->gateRevealed = true;
            pushEvent("gate", std::string("Раскрыты врата: ") + cardDef(it->defId).name);
        }
        if (!tid->gateRevealed && tid->gate != Gate::None) {
            tid->gateRevealed = true;
            pushEvent("gate", std::string("Раскрыты врата: ") + cardDef(tid->defId).name);
        }
        it->hp -= foeDmg;
        tid->hp -= myDmg;
        bool meDied  = it->hp <= 0;
        bool foeDied = tid->hp <= 0;
        bool meVoid  = (it->gate == Gate::Void) && foeDied && !meDied;
        bool foeVoid = (tid->gate == Gate::Void) && meDied && !foeDied;
        pushEvent("attack", std::string("Схватка: ") + std::to_string(myDmg) + " против " + std::to_string(foeDmg));
        log(std::string("Схватка: ") + std::to_string(myDmg) + " против " + std::to_string(foeDmg));
        cleanupDead();
        // Бакт-ядро: у выжившего при гибели соперника в схватке
        if (!meDied && foeDied) bakuCoreFlip(p, attackerUid);
        else if (meDied && !foeDied) bakuCoreFlip(a, tid->uid);
        // Пустота: добор за убийство в схватке
        if (meVoid) drawCard(p, true);
        if (foeVoid) drawCard(a, false);
    }
    auto it2 = std::find_if(p.field.begin(), p.field.end(),
                            [&](const Unit& u) { return u.uid == attackerUid; });
    if (it2 != p.field.end()) it2->canAttack = false;
    checkWinner();
    return true;
}

void Engine::endTurn() {
    if (winner_ != Winner::None || !playerTurn_) return;
    playerTurn_ = false;
    pushEvent("turn_end", "Ход игрока окончен");
    aiTakeTurn();
    if (winner_ == Winner::None) {
        ++turn_;
        playerTurn_ = true;
        startPlayerTurn();
        pushEvent("turn_start", "Ваш ход: «Доктор, совещание!»");
    }
    checkWinner();
}

// ============================================================
//  Ход ИИ
// ============================================================
bool Engine::aiPlayOne(int& aiAp) {
    SideState& a = ai_;
    if (a.hand.empty()) return false;

    // выбираем лучшую карту по эвристике: ценность = cost*10 + бой + эффект
    int bestIdx = -1, bestScore = -1;
    for (size_t i = 0; i < a.hand.size(); ++i) {
        const CardDef& def = cardDef(a.hand[i]);
        if (def.cost > aiAp) continue;
        if (def.type == CardType::Anomaly &&
            static_cast<int>(a.field.size()) >= SideState::kMaxField) continue;
        int score = def.cost * 10;
        if (def.type == CardType::Anomaly) score += def.atk + def.hp + 6;
        else score += 14; // событие обычно полезно
        // «Нестабильность» хороша против толпы
        if (def.effect == Effect::DamageAllEnemyUnits) score += static_cast<int>(player_.field.size()) * 4;
        if (def.effect == Effect::DamageFace && player_.field.empty()) score += 6;
        if (score > bestScore) { bestScore = score; bestIdx = static_cast<int>(i); }
    }
    if (bestIdx < 0) return false;

    int defId = a.hand[bestIdx];
    const CardDef& def = cardDef(defId);
    aiAp -= def.cost;
    a.hand.erase(a.hand.begin() + bestIdx);

    if (def.type == CardType::Anomaly) {
        summon(a, def); // врата назначаются внутри summon()
        pushEvent("ai_summon", std::string("Разлом выпускает: ") + def.name);
        log(std::string("Разлом выпускает ") + def.name);
    } else {
        resolveProtocol(a, def);
    }
    return true;
}

void Engine::aiDeclareAttacks() {
    SideState& a = ai_;
    // копия uid-списка: поле может меняться во время cleanupDead
    std::vector<int> order;
    for (auto& u : a.field) order.push_back(u.uid);

    for (int uid : order) {
        if (winner_ != Winner::None) return;
        auto it = std::find_if(a.field.begin(), a.field.end(),
                               [&](const Unit& u) { return u.uid == uid; });
        if (it == a.field.end() || !it->canAttack || it->atk <= 0) continue;

        if (!player_.field.empty()) {
            // целимся в самого хилого юнита; если можем добить его насмерть — отлично
            auto target = std::min_element(player_.field.begin(), player_.field.end(),
                [](const Unit& x, const Unit& y) { return x.hp < y.hp; });
            const char* myAttr = cardDef(it->defId).attr;
            const char* foeAttr = cardDef(target->defId).attr;
            int myDmg = it->atk + attrPowerBonus(myAttr, foeAttr) + gateBonus(*it, foeAttr);
            int foeDmg = target->atk + attrPowerBonus(foeAttr, myAttr) + gateBonus(*target, myAttr);
            if (!it->gateRevealed && it->gate != Gate::None) {
                it->gateRevealed = true;
                pushEvent("gate", std::string("Врата раскрыты: ") + cardDef(it->defId).name);
            }
            if (!target->gateRevealed && target->gate != Gate::None) {
                target->gateRevealed = true;
                pushEvent("gate", std::string("Врата раскрыты: ") + cardDef(target->defId).name);
            }
            int targetUid = target->uid;
            it->hp -= foeDmg;
            target->hp -= myDmg;
            bool meDied  = it->hp <= 0;
            bool foeDied = target->hp <= 0;
            bool foeVoid = (target->gate == Gate::Void) && meDied && !foeDied;
            bool meVoid  = (it->gate == Gate::Void) && foeDied && !meDied;
            pushEvent("ai_attack", std::string(cardDef(it->defId).name) +
                      " сталкивается с " + cardDef(target->defId).name +
                      ": " + std::to_string(myDmg) + " против " + std::to_string(foeDmg));
            log(std::string(cardDef(it->defId).name) + ": схватка " + std::to_string(myDmg) +
                " против " + std::to_string(foeDmg));
            cleanupDead();
            if (!meDied && foeDied) bakuCoreFlip(a, uid);
            else if (meDied && !foeDied) bakuCoreFlip(player_, targetUid);
            if (meVoid) drawCard(a, false);
            if (foeVoid) drawCard(player_, true);
        } else {
            player_.hp -= it->atk;
            pushEvent("ai_attack_face", std::string(cardDef(it->defId).name) +
                      " бьёт Зону-19: -" + std::to_string(it->atk));
            log(std::string(cardDef(it->defId).name) + " бьёт по Зоне: -" + std::to_string(it->atk) + " HP");
        }
        auto it2 = std::find_if(a.field.begin(), a.field.end(),
                                [&](const Unit& u) { return u.uid == uid; });
        if (it2 != a.field.end()) it2->canAttack = false;
        checkWinner();
    }
}

void Engine::aiTakeTurn() {
    startAiTurn();
    if (winner_ != Winner::None) return;
    int ap = ai_.ap;
    for (int guard = 0; guard < 12; ++guard) {
        if (!aiPlayOne(ap)) break;
        if (winner_ != Winner::None) return;
    }
    ai_.ap = ap;
    aiDeclareAttacks();
}

// ============================================================
//  Сериализация состояния (JSON, без зависимостей)
// ============================================================
static std::string unitToJson(const Unit& u) {
    const CardDef& def = cardDef(u.defId);
    std::ostringstream os;
    os << "{\"uid\":" << u.uid
       << ",\"defId\":" << u.defId
       << ",\"code\":\"" << jsonEscape(def.code) << "\""
       << ",\"name\":\"" << jsonEscape(def.name) << "\""
       << ",\"type\":\"" << cardTypeName(def.type) << "\""
       << ",\"scpClass\":\"" << jsonEscape(def.scpClass) << "\""
       << ",\"attr\":\"" << jsonEscape(def.attr) << "\""
       << ",\"gate\":\"" << (u.gate == Gate::Silver ? "silver" : u.gate == Gate::Gold ? "gold" : u.gate == Gate::Void ? "void" : "") << "\""
       << ",\"gateRevealed\":" << (u.gateRevealed ? "true" : "false")
       << ",\"atk\":" << u.atk
       << ",\"hp\":" << u.hp
       << ",\"maxHp\":" << u.maxHp
       << ",\"canAttack\":" << (u.canAttack ? "true" : "false")
       << ",\"stunned\":" << (u.stunned ? "true" : "false")
       << "}";
    return os.str();
}

static std::string cardToJson(int defId) {
    const CardDef& def = cardDef(defId);
    std::ostringstream os;
    os << "{\"defId\":" << def.id
       << ",\"code\":\"" << jsonEscape(def.code) << "\""
       << ",\"name\":\"" << jsonEscape(def.name) << "\""
       << ",\"text\":\"" << jsonEscape(def.text) << "\""
       << ",\"type\":\"" << cardTypeName(def.type) << "\""
       << ",\"cost\":" << def.cost
       << ",\"atk\":" << def.atk
       << ",\"hp\":" << def.hp
       << ",\"scpClass\":\"" << jsonEscape(def.scpClass) << "\""
       << ",\"attr\":\"" << jsonEscape(def.attr) << "\""
       << "}";
    return os.str();
}

static std::string fieldToJson(const std::vector<Unit>& field) {
    std::ostringstream os;
    os << "[";
    for (size_t i = 0; i < field.size(); ++i) {
        if (i) os << ",";
        os << unitToJson(field[i]);
    }
    os << "]";
    return os.str();
}

static std::string handToJson(const std::vector<int>& hand) {
    std::ostringstream os;
    os << "[";
    for (size_t i = 0; i < hand.size(); ++i) {
        if (i) os << ",";
        os << cardToJson(hand[i]);
    }
    os << "]";
    return os.str();
}

std::string Engine::stateJson() const {
    std::ostringstream os;
    os << "{";
    os << "\"turn\":" << turn_ << ",";
    os << "\"winner\":" << static_cast<int>(winner_) << ",";
    os << "\"phase\":\"" << (winner_ == Winner::None ? "player" : "gameover") << "\",";
    os << "\"player\":{"
       << "\"hp\":" << player_.hp << ",\"maxHp\":" << player_.maxHp
       << ",\"ap\":" << player_.ap << ",\"apMax\":" << player_.apMax
       << ",\"fatigue\":" << player_.fatigue
       << ",\"contained\":" << player_.contained
       << ",\"lostUnits\":" << player_.lostUnits
       << ",\"deckCount\":" << player_.deck.size()
       << ",\"gatesUsed\":" << player_.gateIndex
       << ",\"hand\":" << handToJson(player_.hand)
       << ",\"field\":" << fieldToJson(player_.field)
       << "},";
    os << "\"ai\":{"
       << "\"hp\":" << ai_.hp << ",\"maxHp\":" << ai_.maxHp
       << ",\"ap\":" << ai_.ap << ",\"apMax\":" << ai_.apMax
       << ",\"fatigue\":" << ai_.fatigue
       << ",\"contained\":" << ai_.contained
       << ",\"lostUnits\":" << ai_.lostUnits
       << ",\"deckCount\":" << ai_.deck.size()
       << ",\"gatesUsed\":" << ai_.gateIndex
       << ",\"handCount\":" << ai_.hand.size()
       << ",\"field\":" << fieldToJson(ai_.field)
       << "}";
    os << "}";
    return os.str();
}

std::string Engine::pollEventsJson() {
    std::ostringstream os;
    os << "[";
    for (size_t i = 0; i < events_.size(); ++i) {
        if (i) os << ",";
        os << events_[i];
    }
    os << "]";
    events_.clear();
    return os.str();
}

} // namespace isipi
