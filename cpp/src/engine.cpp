// ИСИПИ · ПРОТОКОЛ УДЕРЖАНИЯ — «Бакуган»-формат, реализация движка
#include "isipi/engine.h"

#include <algorithm>
#include <cstdio>
#include <cstring>
#include <random>
#include <sstream>

namespace isipi {

// ============================================================
//  Атрибуты
// ============================================================
const char* attrName(Attr a) {
    switch (a) {
        case Attr::Pyrus:    return "Pyrus";
        case Attr::Aquos:    return "Aquos";
        case Attr::Ventus:   return "Ventus";
        case Attr::Subterra: return "Subterra";
        case Attr::Haos:     return "Haos";
        case Attr::Darkus:   return "Darkus";
    }
    return "Pyrus";
}

int attrIndex(const char* name) {
    if (!name) return -1;
    for (int i = 0; i < kAttrCount; ++i)
        if (std::strcmp(attrName(static_cast<Attr>(i)), name) == 0) return i;
    return -1;
}

int attrPowerBonus(const char* mine, const char* theirs) {
    if (!mine || !theirs) return 0;
    auto eq = [](const char* a, const char* b) { return std::strcmp(a, b) == 0; };
    if (eq(mine, "Pyrus")    && eq(theirs, "Ventus"))   return 100;
    if (eq(mine, "Ventus")   && eq(theirs, "Subterra")) return 100;
    if (eq(mine, "Subterra") && eq(theirs, "Pyrus"))    return 100;
    if (eq(mine, "Aquos")    && eq(theirs, "Pyrus"))    return 100;
    if (eq(mine, "Haos")     && eq(theirs, "Darkus"))   return 100;
    if (eq(mine, "Darkus")   && eq(theirs, "Haos"))     return 100;
    return 0;
}

// ============================================================
//  Каталог Бакуган-SCP (единственный тип карты, без классов)
// ============================================================
static const std::vector<BattlerDef> kBattlers = {
    // ---- Фонд (сдерживаемые) ----
    {1,  "scp999",  "SCP-999 «Тыквенный джек»", "Дружелюбная слизь. Всегда счастлива. Наверное.", "Aquos",    500},
    {2,  "scp055",  "SCP-055 «Несуществующий»", "Его не существует. Оттого страшно.",             "Ventus",   550},
    {3,  "scp1471", "SCP-1471 «Мишка Тедди»",   "Врагам снится один и тот же сон.",              "Darkus",   600},
    {4,  "scp073",  "SCP-073 «Каин»",           "Говорит с Богом. Отдаёт приказы.",              "Pyrus",    650},
    {5,  "scp372",  "SCP-372 «Невидимка»",      "Чешуя отражает всё: свет, взгляд, судьбу.",     "Haos",     700},
    {6,  "scp079",  "SCP-079 «Разум»",          "Знает каждый порт Зоны. И недолюбливает вас.",  "Ventus",   750},
    {7,  "scp343",  "SCP-343 «Бог»",            "Всемогущ. Добр. Пациент Б.",                    "Haos",     900},
    // ---- Разлом (вырвавшиеся) ----
    {20, "scp173",  "SCP-173 «Скульптура»",     "Неподвижен, пока вы смотрите.",                 "Subterra", 500},
    {21, "scp049",  "SCP-049 «Чумной Доктор»",  "Лечит всех. Навечно.",                          "Darkus",   550},
    {22, "scp3008", "SCP-3008 «Гигант IKEA»",   "Сборка обязательна. Выхода нет.",               "Subterra", 650},
    {23, "scp087",  "SCP-087-1 «Существо лестницы»", "Не смотрите вниз.",                        "Ventus",   650},
    {24, "scp096",  "SCP-096 «Скромник»",       "Не показывайте ему лицо.",                      "Haos",     700},
    {25, "scp106",  "SCP-106 «Старик»",         "Приходит сквозь стены и лужи слизи.",           "Aquos",    750},
    {26, "scp682",  "SCP-682 «Жёсткий Низверженец»", "Ненавидит всё живое. Сгорает за двоих.",    "Pyrus",    900},
};

const std::vector<BattlerDef>& allBattlers() { return kBattlers; }

const BattlerDef& battlerDef(int id) {
    for (const auto& b : kBattlers) if (b.id == id) return b;
    return kBattlers.front();
}

// ============================================================
//  Вратные карты (6 кругов усиления, порядок: Pyrus, Aquos, Ventus, Subterra, Haos, Darkus)
// ============================================================
static const std::vector<GateDef> kGates = {
    {"Врата Нулевой камеры",  {150, 100, 150, 100, 150, 100}},
    {"Врата Тихой комнаты",   {100, 200, 100, 200, 100, 200}},
    {"Врата Сибирского склада",{  0,   0, 150, 300,   0,   0}},
    {"Врата Зала 035",        {100, 150, 250,  50, 150, 100}},
    {"Врата Чёрного хода",    {200,  50,  50, 200,  50, 100}},
    {"Врата Северного склада",{250,   0, 100,   0, 100, 150}},
    {"Врата Барьера",         { 50, 250, 150,  50, 100, 200}},
    {"Врата Зоны-19",         {150, 150, 150, 150, 150, 150}},
    {"Врата К-7",             {300, 100,  50, 100, 200,  50}},
    {"Врата Рассвета",        {100,  50, 200, 100, 300,   0}},
};

const std::vector<GateDef>& allGates() { return kGates; }
const GateDef& gateDef(int index) {
    if (index < 0 || index >= static_cast<int>(kGates.size())) return kGates.front();
    return kGates[index];
}

static const int kGatesToWin = 3;
static const int kTeamSize = 5;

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
//  Колоды → команды
// ============================================================
std::vector<int> Engine::buildRoster(bool forPlayer) {
    static const int kPlayerRoster[] = {1, 2, 3, 4, 5, 6, 7};
    static const int kAiRoster[]     = {20, 21, 22, 23, 24, 25, 26};
    const int* src = forPlayer ? kPlayerRoster : kAiRoster;
    const size_t n = forPlayer ? sizeof(kPlayerRoster) / sizeof(kPlayerRoster[0])
                               : sizeof(kAiRoster) / sizeof(kAiRoster[0]);
    std::vector<int> v(src, src + n);
    return v;
}

void Engine::shuffle(std::vector<int>& v) {
    for (size_t i = v.size(); i-- > 1;) {
        size_t j = nextRandom() % (i + 1);
        std::swap(v[i], v[j]);
    }
}

uint32_t Engine::nextRandom() {
    rngState_ ^= rngState_ << 13;
    rngState_ ^= rngState_ >> 17;
    rngState_ ^= rngState_ << 5;
    return rngState_;
}

// ============================================================
//  Конструктор / старт
// ============================================================
Engine::Engine(const GameConfig& cfg) : cfg_(cfg) {
    rngState_ = cfg.seed ? cfg.seed : static_cast<uint32_t>(std::random_device{}());
    if (rngState_ == 0) rngState_ = 0x9E3779B9u;

    player_.roster = buildRoster(true);
    ai_.roster     = buildRoster(false);
    shuffle(player_.roster);
    shuffle(ai_.roster);
    // команда матча — 5 случайных Бакуган из ростера
    player_.remaining.assign(player_.roster.begin(), player_.roster.begin() + kTeamSize);
    ai_.remaining.assign(ai_.roster.begin(),     ai_.roster.begin()     + kTeamSize);

    field_.clear();
    spawnGateIfNeeded();   // 2 врата
    spawnGateIfNeeded();

    turn_ = 1;
    playerTurn_ = true;
    log("Зона-19. Ни одной человеческой карты на столе. Только SCP. Только врата.");
    pushEvent("game_start", "Матч начался: Фонд против Разлома");
    checkWinner();
}

// ============================================================
//  Ход игрока
// ============================================================
bool Engine::deploy(int battlerIndex, int gateFieldIndex) {
    checkWinner();               // подстраховка: матч мог завершиться исчерпанием сторон
    if (winner_ != Winner::None) return false;
    SideState& p = player_;
    if (battlerIndex < 0 || battlerIndex >= static_cast<int>(p.remaining.size())) return false;
    if (gateFieldIndex < 0 || gateFieldIndex >= static_cast<int>(field_.size())) return false;
    GateInstance& g = field_[gateFieldIndex];
    if (g.playerUid != -1) {
        pushEvent("error", "Ваша ячейка на этих вратах занята");
        return false;
    }

    // Разлом выбирает ход ЗАРАНЕЕ (слепо), не видя моего вывода — как одновременное выкатывание в Бакугане
    Engine::AiPick pick;
    if (winner_ == Winner::None) pick = chooseAiMove();

    int defId = p.remaining[battlerIndex];
    p.remaining.erase(p.remaining.begin() + battlerIndex);
    BattleCard u; u.uid = nextUid_++; u.defId = defId; u.side = 0;
    units_.push_back(u);
    g.playerUid = u.uid;
    pushEvent("deploy", std::string("Фонд выводит: ") + battlerDef(defId).name);
    log(std::string("Фонд выводит ") + battlerDef(defId).name);

    maybeResolveGate(gateFieldIndex);
    spawnGateIfNeeded();

    // Ход Разлома: выполняем лучший ВСЁ ЕЩЁ валидный слепой кандидат (без подглядывания)
    if (winner_ == Winner::None && pick.valid) executeAiMove(pick);

    if (winner_ == Winner::None) {
        ++turn_;
        playerTurn_ = true;
    }
    checkWinner();
    return true;
}

// ============================================================
//  Врата
// ============================================================
void Engine::spawnGateIfNeeded() {
    while (static_cast<int>(field_.size()) < 2) {
        // кому-то ещё есть что выводить?
        bool anyoneCan = !player_.remaining.empty() || !ai_.remaining.empty()
                         || !field_.empty();
        // если у обеих сторон вообще ничего не осталось и врата пусты — не плодим
        if (player_.remaining.empty() && ai_.remaining.empty()
            && field_.empty()) return;
        (void)anyoneCan;

        int pick = -1;
        // не повторяем врата, которые уже на столе
        std::vector<int> candidates;
        for (int i = 0; i < static_cast<int>(kGates.size()); ++i) {
            bool onField = false;
            for (const auto& g : field_) if (g.defIndex == i) { onField = true; break; }
            if (!onField) candidates.push_back(i);
        }
        if (!candidates.empty()) pick = candidates[nextRandom() % candidates.size()];
        else                     pick = nextRandom() % static_cast<uint32_t>(kGates.size());

        GateInstance g; g.defIndex = pick;
        field_.push_back(g);
        pushEvent("gate_spawn", std::string("На столе: ") + kGates[pick].name);
        // максимум 2 врата на столе
        if (static_cast<int>(field_.size()) >= 2) break;
    }
}

int Engine::battlerFinalPower(const BattlerDef& def, const GateDef& gate, const char* opposingAttr) const {
    int total = def.gPower;
    total += attrPowerBonus(def.attr, opposingAttr);
    int idx = attrIndex(def.attr);
    if (idx >= 0) total += gate.boost[idx];
    return total;
}

void Engine::maybeResolveGate(int fieldIndex) {
    if (fieldIndex < 0 || fieldIndex >= static_cast<int>(field_.size())) return;
    GateInstance& g = field_[fieldIndex];
    if (g.playerUid == -1 || g.aiUid == -1) return;

    auto findUnit = [&](int uid) -> BattleCard& {
        for (auto& u : units_) if (u.uid == uid) return u;
        return units_.front(); // не должно случиться
    };
    BattleCard& pu = findUnit(g.playerUid);
    BattleCard& au = findUnit(g.aiUid);
    const BattlerDef& pd = battlerDef(pu.defId);
    const BattlerDef& ad = battlerDef(au.defId);
    const GateDef& gd = gateDef(g.defIndex);

    int pGain = battlerFinalPower(pd, gd, ad.attr);
    int aGain = battlerFinalPower(ad, gd, pd.attr);

    char buf[256];
    std::snprintf(buf, sizeof buf, "%s (%d) против %s (%d) на «%s»",
                  pd.name, pGain, ad.name, aGain, gd.name);
    pushEvent("battle", buf);
    log(buf);

    int winnerSide = -1; // 0 — игрок, 1 — AI
    if (pGain > aGain) winnerSide = 0;
    else if (aGain > pGain) winnerSide = 1;
    else {
        // Ничья → бросок Бакт-ядра
        bool heads = (nextRandom() % 2) == 0;
        winnerSide = heads ? 0 : 1;
        pushEvent("baku_core", heads
            ? "Бакт-ядро решает: врата уходят Фонду"
            : "Бакт-ядро решает: врата уходят Разлому");
        log("Ничья по G-Power. Бакт-ядро решает исход.");
    }

    SideState& ws = winnerSide == 0 ? player_ : ai_;
    ws.gates += 1;
    player_.used.push_back(pu.defId);
    ai_.used.push_back(au.defId);
    std::snprintf(buf, sizeof buf, "%s забирает «%s» (%d:%d)",
                  winnerSide == 0 ? "Фонд" : "Разлом", gd.name, pGain, aGain);
    pushEvent("gate_captured", buf);
    log(buf);
    checkWinner();              // матч может закончиться прямо здесь — не даём Разлому лишний ход

    // убрать отряды со стола
    int puid = pu.uid, auid = au.uid;
    units_.erase(std::remove_if(units_.begin(), units_.end(), [&](const BattleCard& u) {
        return u.uid == puid || u.uid == auid;
    }), units_.end());
    field_.erase(field_.begin() + fieldIndex);
    spawnGateIfNeeded();
}

// ============================================================
//  Ход ИИ (слепой выбор + исполнение)
// ============================================================
Engine::AiPick Engine::chooseAiMove() {
    Engine::AiPick pick;
    const SideState& a = ai_;
    if (a.remaining.empty()) return pick;

    struct Cand { int bIdx; int gIdx; int score; };
    std::vector<Cand> cands;
    for (int b = 0; b < static_cast<int>(a.remaining.size()); ++b) {
        const BattlerDef& bd = battlerDef(a.remaining[b]);
        for (int g = 0; g < static_cast<int>(field_.size()); ++g) {
            const GateInstance& gi = field_[g];
            if (gi.aiUid != -1) continue;
            const GateDef& gd = gateDef(gi.defIndex);
            int myTotal = battlerFinalPower(bd, gd, nullptr);
            int score = 0;
            if (gi.playerUid != -1) {
                auto it = std::find_if(units_.begin(), units_.end(),
                    [&](const BattleCard& u) { return u.uid == gi.playerUid; });
                if (it != units_.end()) {
                    const BattlerDef& pd = battlerDef(it->defId);
                    int pTotal = battlerFinalPower(pd, gd, bd.attr);
                    int mTotal = battlerFinalPower(bd, gd, pd.attr);
                    score = mTotal - pTotal;
                    if (cfg_.difficulty >= 3) score = (score > 0 ? 10000 + score : score);
                }
            } else {
                score = myTotal / 3;
                if (cfg_.difficulty >= 3) score += 50;
            }
            cands.push_back({b, g, score});
        }
    }
    if (cands.empty()) return pick;

    if (cfg_.difficulty <= 1) {
        // «Сотрудник»: случайный порядок кандидатов
        for (size_t i = cands.size(); i-- > 1;) {
            size_t j = nextRandom() % (i + 1);
            std::swap(cands[i], cands[j]);
        }
    } else {
        std::stable_sort(cands.begin(), cands.end(),
            [](const Cand& x, const Cand& y) { return x.score > y.score; });
    }
    for (const auto& c : cands) {
        pick.candidates.push_back({a.remaining[c.bIdx], field_[c.gIdx].defIndex, c.score});
    }
    pick.valid = !pick.candidates.empty();
    return pick;
}

void Engine::executeAiMove(const AiPick& pick) {
    SideState& a = ai_;
    for (const auto& cand : pick.candidates) {
        // кандидат всё ещё валиден?
        int bi = -1;
        for (int i = 0; i < static_cast<int>(a.remaining.size()); ++i)
            if (a.remaining[i] == cand.battlerDefId) { bi = i; break; }
        if (bi == -1) continue;
        int gi = -1;
        for (int i = 0; i < static_cast<int>(field_.size()); ++i)
            if (field_[i].defIndex == cand.gateDefIndex && field_[i].aiUid == -1) { gi = i; break; }
        if (gi == -1) continue;
        int defId = a.remaining[bi];
        a.remaining.erase(a.remaining.begin() + bi);
        BattleCard u; u.uid = nextUid_++; u.defId = defId; u.side = 1;
        units_.push_back(u);
        field_[gi].aiUid = u.uid;
        pushEvent("ai_deploy", std::string("Разлом выводит: ") + battlerDef(defId).name);
        log(std::string("Разлом выводит ") + battlerDef(defId).name);
        maybeResolveGate(gi);
        spawnGateIfNeeded();
        return;
    }
    // ни один слепой кандидат не валиден — Разлом пасует в этом раунде
    pushEvent("ai_pass", "Разлом не может вывести никого");
}


// ============================================================
//  Конец матча
// ============================================================
void Engine::checkWinner() {
    if (winner_ != Winner::None) return;
    if (player_.gates >= kGatesToWin) { winner_ = Winner::Player; }
    else if (ai_.gates >= kGatesToWin) { winner_ = Winner::Ai; }
    else {
        // бой возможен только если у стороны есть чем выводить;
        // если у кого-то совсем ничего не осталось (ни в резерве, ни на столе) — матч окончен
        auto sideExhausted = [&](int side) {
            const SideState& s = side == 0 ? player_ : ai_;
            if (!s.remaining.empty()) return false;
            for (const auto& g : field_) {
                int uid = side == 0 ? g.playerUid : g.aiUid;
                if (uid != -1) return false;
            }
            return true;
        };
        if (player_.remaining.empty() && ai_.remaining.empty()) {
            // резервы пусты — никто больше не выведет ни одного Бакугана: сравниваем врата
            if (player_.gates > ai_.gates) winner_ = Winner::Player;
            else if (ai_.gates > player_.gates) winner_ = Winner::Ai;
            else winner_ = Winner::Draw;
        } else if (sideExhausted(0) || sideExhausted(1)) {
            if (player_.gates > ai_.gates) winner_ = Winner::Player;
            else if (ai_.gates > player_.gates) winner_ = Winner::Ai;
            else winner_ = Winner::Draw;
        } else return;
    }
    switch (winner_) {
        case Winner::Player: pushEvent("game_over", "Фонд забрал 3 врата. Разлом сдержан."); break;
        case Winner::Ai:     pushEvent("game_over", "Разлом забрал 3 врата. Зона-19 вырвалась наружу."); break;
        case Winner::Draw:   pushEvent("game_over", "Бакуганы сгорели, врата поделены поровну. Ничья."); break;
        default: break;
    }
    log("Матч окончен.");
}

// ============================================================
//  JSON-снимок
// ============================================================
static std::string battlerToJson(int defId) {
    const BattlerDef& d = battlerDef(defId);
    std::ostringstream os;
    os << "{\"defId\":" << d.id
       << ",\"code\":\"" << jsonEscape(d.code) << "\""
       << ",\"name\":\"" << jsonEscape(d.name) << "\""
       << ",\"text\":\"" << jsonEscape(d.text) << "\""
       << ",\"attr\":\"" << jsonEscape(d.attr) << "\""
       << ",\"gPower\":" << d.gPower
       << "}";
    return os.str();
}

static std::string unitOnFieldToJson(int uid, const std::vector<BattleCard>& units) {
    auto it = std::find_if(units.begin(), units.end(),
        [&](const BattleCard& u) { return u.uid == uid; });
    if (it == units.end()) return "null";
    const BattlerDef& d = battlerDef(it->defId);
    std::ostringstream os;
    os << "{\"uid\":" << it->uid
       << ",\"defId\":" << d.id
       << ",\"name\":\"" << jsonEscape(d.name) << "\""
       << ",\"attr\":\"" << jsonEscape(d.attr) << "\""
       << ",\"gPower\":" << d.gPower
       << ",\"text\":\"" << jsonEscape(d.text) << "\""
       << "}";
    return os.str();
}

static const char* kAttrKeys[kAttrCount] = {"Pyrus", "Aquos", "Ventus", "Subterra", "Haos", "Darkus"};

std::string Engine::stateJson() const {
    std::ostringstream os;
    os << "{\"turn\":" << turn_
       << ",\"winner\":" << static_cast<int>(winner_)
       << ",\"phase\":\"" << (winner_ == Winner::None ? "player" : "gameover") << "\""
       << ",\"gatesToWin\":" << kGatesToWin
       // ---- Фонд: открытые карты ----
       << ",\"player\":{"
       << "\"gates\":" << player_.gates
       << ",\"rosterSize\":" << player_.roster.size()
       << ",\"usedCount\":" << player_.used.size()
       << ",\"remaining\":[";
    for (size_t i = 0; i < player_.remaining.size(); ++i) {
        if (i) os << ",";
        os << battlerToJson(player_.remaining[i]);
    }
    os << "]}"
       // ---- Разлом: только счётчики (карты скрыты) ----
       << ",\"ai\":{"
       << "\"gates\":" << ai_.gates
       << ",\"rosterSize\":" << ai_.roster.size()
       << ",\"remainingCount\":" << ai_.remaining.size()
       << ",\"usedCount\":" << ai_.used.size()
       << "}"
       // ---- Врата на столе ----
       << ",\"field\":[";
    for (size_t i = 0; i < field_.size(); ++i) {
        const GateInstance& g = field_[i];
        const GateDef& gd = gateDef(g.defIndex);
        if (i) os << ",";
        os << "{\"index\":" << i
           << ",\"name\":\"" << jsonEscape(gd.name) << "\""
           << ",\"boosts\":{";
        for (int a = 0; a < kAttrCount; ++a) {
            if (a) os << ",";
            os << "\"" << kAttrKeys[a] << "\":" << gd.boost[a];
        }
        os << "}"
           << ",\"playerBattler\":" << (g.playerUid == -1 ? std::string("null") : unitOnFieldToJson(g.playerUid, units_))
           << ",\"aiBattler\":"     << (g.aiUid     == -1 ? std::string("null") : unitOnFieldToJson(g.aiUid, units_))
           << "}";
    }
    os << "]";
    os << "}";
    return os.str();
}

// ============================================================
//  События / лог
// ============================================================
void Engine::log(const std::string& msg) { log_.push_back(msg); }

void Engine::pushEvent(const std::string& type, const std::string& msg) {
    std::ostringstream os;
    os << "{\"type\":\"" << jsonEscape(type) << "\",\"msg\":\"" << jsonEscape(msg) << "\"}";
    events_.push_back(os.str());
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
