#include "ui.hpp"

namespace core::ui {
namespace {
struct PanelBox {
    float x, y, w, h;
    PanelBox(const char* caption, float width, float height, Color accent = gold) {
        w = minf(width, screen.w - 56);
        h = height;
        float mid = screen.w * .5f;
        x = mid - w * .5f;
        y = (screen.h - h) * .5f;
        box(0, 0, screen.w, screen.h, alpha(rgb(0x01081b), .79f));
        glow(mid, y + h * .54f, w * 1.72f, h * 1.65f, alpha(rgb(0x1268d5), .31f));
        gradient(x - 2, y - 2, w + 4, h + 4, rgb(0x628bbd), rgb(0x182c4f));
        gradient(x, y, w, h, rgb(0x152b50), rgb(0x060f24));
        glow(mid, y + 1, w * .79f, 122, alpha(accent, .27f));
        box(mid - 70, y - 3, 140, 6, accent, 4);
        for (int i = 0; i < 3; i++) {
            box(mid - 84 - i * 13, y - 3, 8, 6, alpha(accent, 1.f - i * .25f), 4);
            box(mid + 76 + i * 13, y - 3, 8, 6, alpha(accent, 1.f - i * .25f), 4);
        }
        title(caption, mid, y + 65, 33, white, Center, w - 150);
        if (app.panel != Panel::None) tool(Close, atlas::Close, "Закрыть", x + w - 45, y + 44, 45);
    }
};

void guide() {
    PanelBox p("КАК ИГРАТЬ", 818, 745);
    float x = p.x + 45, m = screen.w * .5f, col = x + 63, limit = p.w - 150;
    auto step = [&](float y, Icon sym, const char* s) {
        glow(x + 21, y, 98, 93, alpha(gold, .19f));
        icon(sym, x + 20, y, 44, gold);
        title(s, col, y, 19.5f, gold, Left, limit);
    };
    auto info = [&](float y, const char* s) { text(s, col, y, 15.5f, pale, Left, limit); };
    step(p.y + 147, atlas::Cards, "ВЫБЕРИ КАРТУ");
    info(p.y + 192, "Нажми на карту или выбери её стрелками.");
    info(p.y + 224, "Бонус действует до конца раунда.");
    const Icon icons[] = {atlas::Sword, atlas::Shield, atlas::Energy};
    const Color colors[] = {orange, cyan, violet};
    const char* bonuses[] = {"+10 к атаке", "-12 урона", "+1 заряд"};
    for (int i = 0; i < 3; i++) {
        float w = (p.w - 86) / 3, l = x + w * i;
        box(l, p.y + 255, w - 10, 52, alpha(colors[i], .11f), 8);
        icon(icons[i], l + 29, p.y + 281, 31, colors[i]);
        text(bonuses[i], l + 54, p.y + 281, 14.6f, white, Left, w - 74);
    }
    step(p.y + 355, atlas::Target, "БРОСЬ ШАР");
    info(p.y + 400, "Нажми кнопку броска, пробел или потяни шар к карте.");
    info(p.y + 432, "Синяя зона даёт бонус карты, жёлтая ещё +6 к атаке.");
    info(p.y + 464, "Чем выше скорость бойца, тем шире жёлтая зона.");
    step(p.y + 519, atlas::Fight, "ПОБЕДИ В ДУЭЛИ");
    info(p.y + 562, "Удар и блок дают по заряду. Блок ещё и бьёт в ответ.");
    info(p.y + 592, "Два заряда откроют особый приём. Выбирай кнопками");
    info(p.y + 622, "или клавишами 1, 2, 3. Снизь здоровье соперника до 0.");
    primary(Close, "ПОНЯТНО", m - 149, p.y + 657, 306, 62);
}

void options() {
    PanelBox p("НАСТРОЙКИ", 667, 577);
    float m = screen.w * .5f, x = p.x + 52, r = p.x + p.w - 55;
    const char* names[] = {"Лёгкая", "Средняя", "Сложная"};
    float y = p.y + 163;
    auto row = [&](const char* s, Icon iconId, Color c) {
        icon(iconId, x + 10, y, 34, c);
        text(s, x + 50, y, 17.2f, white);
        box(x - 2, y + 43, p.w - 104, 1.5f, alpha(pale, .13f));
    };
    row("Сложность", atlas::Speed, gold);
    if (app.game.phase == Phase::Menu) {
        tool(Prev, atlas::Arrow, "Проще", r - 222, y, 48);
        tool(Next, atlas::Arrow, "Сложнее", r - 14, y, 48);
    }
    text(names[app.difficulty], r - 116, y, 16.2f, gold, Center);
    y += 87;
    row("Звук", atlas::Speaker, cyan);
    darkButton(Audio, app.muted ? "Выкл." : "Вкл.", r - 222, y - 27, 216, 54,
               app.muted ? atlas::Silent : atlas::Speaker);
    y += 87;
    row("Полный экран", atlas::Expand, cyan);
    if (app.canFullscreen)
        darkButton(Fullscreen, app.fullscreen ? "Выйти" : "Включить", r - 222, y - 27, 216, 54, atlas::Expand);
    else
        text("Недоступно", r - 116, y, 15, pale, Center);
    y += 87;
    icon(atlas::Trophy, x + 10, y, 34, gold);
    text("Победы", x + 50, y, 17.2f, white);
    number(app.wins, r - 116, y, 22, gold);
    primary(Close, "ГОТОВО", m - 142, p.y + 478, 303, 66);
}

void pause() {
    PanelBox p("ПАУЗА", 548, 622);
    float m = screen.w * .5f, x = m - 168;
    primary(Resume, "ПРОДОЛЖИТЬ", x + 8, p.y + 133, 328, 75);
    darkButton(Guide, "Как играть", x, p.y + 240, 336, 70, atlas::Question);
    darkButton(Settings, "Настройки", x, p.y + 331, 336, 70, atlas::Gear);
    darkButton(Again, "Начать заново", x, p.y + 422, 336, 70, atlas::Restart);
    darkButton(Back, "Выбор бойца", x, p.y + 513, 336, 70, atlas::Home);
}

void result() {
    const Game& g = app.game;
    int out = g.outcome();
    Color color = out == 1 ? gold : out == 0 ? pale : rgb(0xff6540);
    PanelBox p(out > 0 ? "ПОБЕДА!" : out ? "ПОРАЖЕНИЕ" : "НИЧЬЯ", 635, 574, color);
    float m = screen.w * .5f;
    glow(m, p.y + 175, 290, 202, alpha(color, .32f));
    icon(out == 1 ? atlas::Trophy : atlas::Fight, m, p.y + 162, 96, color);
    title(roster[g.f[0].kind].name, m - 50, p.y + 252, 22, white, Right, 205);
    title(roster[g.f[1].kind].name, m + 50, p.y + 252, 22, white, Left, 205);
    title("VS", m, p.y + 252, 18, gold, Center);
    number(g.f[0].hp, m - 133, p.y + 306, 33, cyan);
    number(g.f[1].hp, m + 133, p.y + 306, 33, rgb(0xff7152));
    text("Здоровье", m, p.y + 305, 14, pale, Center);
    text("Раунд", m - 23, p.y + 366, 16.5f, pale, Center);
    number(g.round, m + 38, p.y + 367, 16.5f, white);
    primary(Again, "ЕЩЁ БОЙ", m - 150, p.y + 402, 311, 69);
    darkButton(Back, "Выбор бойца", m - 152, p.y + 494, 304, 56, atlas::Home);
}
} // namespace

void overlay() {
    if (app.panel != Panel::None || app.game.phase == Phase::Finish) {
        app.controlCount = 0; // only the front panel accepts input
        if (app.panel == Panel::Guide)
            guide();
        else if (app.panel == Panel::Options)
            options();
        else if (app.panel == Panel::Pause)
            pause();
        else
            result();
    } else if (app.notice > 0) {
        float m = screen.w * .5f, y = screen.h * .69f;
        box(m - 249, y - 27, 498, 54, alpha(ink, .96f), 10);
        text(app.message, m, y, 16, gold, Center, 460);
    }
}
} // namespace core::ui
