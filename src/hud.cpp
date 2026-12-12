#include "arena.hpp"
#include "ui.hpp"

namespace core::ui {
namespace {
constexpr Color dusk = rgb(0x030b1d), blue = rgb(0x41d5ff), red = rgb(0xff6348);
constexpr const char* cardNames[] = {"ЩИТ +12", "АТАКА +10", "ЗАРЯД +1"};
constexpr Icon cardIcons[] = {atlas::Shield, atlas::Sword, atlas::Energy};
constexpr const char* moves[] = {"УДАР", "БЛОК", "ОСОБЫЙ"};

void health(int side) {
    const Game& g = app.game;
    const Fighter& p = g.f[side];
    bool tall = screen.portrait;
    float W = screen.w, dir = teamSign(side);
    float sz = tall ? minf(90, W * .12f) : 100;
    float y = tall ? 33 : 36;
    float start = side ? W - (tall ? 23 : 124) : (tall ? 23 : 51);
    float available = tall ? W * .5f - sz - 92 : minf(406, W * .5f - sz - 311);
    float x = start + dir * (sz + 22), left = side ? x - available : x;
    float barH = tall ? 17 : 21, barY = y + (tall ? 34 : 39);
    auto align = side ? Right : Left;
    Color color = side ? red : blue;
    Color high = side ? rgb(0xffb266) : rgb(0x75ffe9);
    fade(left - 16, y - 15, available + 32, 109, alpha(dusk, side ? 0 : .56f), alpha(dusk, side ? .56f : 0));
    float fx = side ? start - sz : start;
    box(fx - 2, y - 2, sz + 4, sz * .907f + 4, alpha(dusk, .93f), 14 * dir);
    gradient(fx, y, sz, sz * .907f, high, color, 14 * dir);
    portrait(p.kind, fx + 4, y + 4, sz - 8, sz * .907f - 8, 12 * dir, white, !side);
    float lineY = y + 12;
    title(p.stats().name, x, lineY, tall ? 19 : 22, white, align, tall ? available : available * .57f);
    float edge = x + available * dir;
    if (!tall) {
        text(side ? "ИИ" : "ТЫ", x + dir * minf(152, available * .64f), lineY, 13, color, align);
        number(p.hp, edge, lineY, 21, white, side ? Left : Right);
    }
    box(left - 4, barY - 4, available + 8, barH + 8, alpha(dusk, .98f), 6 * dir);
    box(left - 2, barY - 2, available + 4, barH + 4, rgb(0x324261), 5 * dir);
    box(left, barY, available, barH, rgb(0x1b2437), 5 * dir);
    auto fill = [&](float amount, Color top, Color bottom) {
        float w = available * amount / maxHP;
        gradient(side ? x - w : x, barY, w, barH, top, bottom, 5 * dir);
    };
    if (g.phase == Phase::Clash && g.time >= impactTime && g.time < impactTime + .7f) {
        float ghost = p.hp + p.damageTaken * (1 - ease(impactTime + .14f, impactTime + .68f, g.time));
        fill(minf(ghost, maxHP), white, rgb(0xffdbab));
    }
    fill(p.hp, high, color);
    for (int i = 1; i < 10; i++) box(left + i * available / 10.f, barY, 1.6f, barH, alpha(dusk, .4f), 5 * dir);
    float infoY = barY + barH + 22;
    if (tall)
        number(p.hp, edge, infoY, 17, white, side ? Left : Right);
    else
        text("Заряд", x, infoY, 13.2f, pale, align);
    for (int i = 0; i < maxCharge; i++) {
        float cx = x + dir * ((tall ? 11 : 84) + i * 26);
        if (i < p.charge) glow(cx, infoY, 62, 62, alpha(violet, .49f));
        icon(atlas::Energy, cx, infoY, 24, i < p.charge ? rgb(0xf4adff) : rgb(0x7785a7));
    }
    if (g.phase != Phase::Aim && g.phase != Phase::Roll && g.phase != Phase::Recall) {
        int card = int(p.bonus);
        float by = tall ? y + sz + 21 : infoY;
        float bx = tall ? start + 21 * dir : x + dir * maxf(154, available * .56f);
        if (card < 3) {
            icon(cardIcons[card], bx, by, 22, cardColors[card]);
            title(cardNames[card], bx + 20 * dir, by, 13, white, align, 103, .018f);
        } else
            text("Промах", bx, by, 13, pale, align);
        if (p.hit == Hit::Perfect && available > 340) title("+6", edge, by, 15, gold, side ? Left : Right);
    }
}

void scoreboard() {
    float W = screen.w, x = W * .5f;
    bool tall = screen.portrait;
    float base = tall ? 156 : 68;
    gradient(0, 0, W, tall ? 255 : 210, alpha(dusk, .978f), alpha(dusk, 0));
    health(0);
    health(1);
    gradient(x - 106, base - 34, 212, 68, alpha(rgb(0x1a3558), .93f), alpha(dusk, .91f), 13);
    box(x - 112, base - 34, 5, 68, gold, 13);
    box(x + 107, base - 34, 5, 68, gold, 13);
    title("РАУНД", x - 13, base, 18, white, Center, 142, .063f);
    number(app.game.round, x + 72, base, 29, gold);
    tool(Pause, atlas::Pause, "Пауза", tall ? x : W - 54, tall ? 68 : 62, 57);
}

void gateControls() {
    const Game& g = app.game;
    for (int i = 0; i < 3; i++) {
        V3 center = gateCenter(i);
        V2 top = camera.project(center - Z * 1.78f), bottom = camera.project(center + Z * 1.78f);
        V2 pos = camera.project(center);
        float w = camera.project(center + X * 1.38f).x - camera.project(center - X * 1.38f).x;
        float h = bottom.y - top.y;
        bool active = g.f[0].slot == i;
        int bonus = int(g.cards[i]);
        int id = Slot0 + i;
        app.bind(id, pos.x - w * .5f, top.y, w, h, cardNames[bonus]);
        Color tint = active || app.over(id) ? white : rgb(0xecf2ff);
        float size = h * .388f;
        float lift = app.over(id) ? 4.f : 0;
        float y = pos.y - h * .106f - lift;
        glow(pos.x, y, w * .95f, h * .98f, alpha(cardColors[bonus], active ? .56f : .35f));
        icon(cardIcons[bonus], pos.x, y + 3, size, alpha(dusk, .58f));
        icon(cardIcons[bonus], pos.x, y, size, tint);
        title(cardNames[bonus], pos.x, pos.y + h * .229f + 2, h * .126f, alpha(dusk, .76f), Center, w * .798f);
        title(cardNames[bonus], pos.x, pos.y + h * .229f, h * .126f, tint, Center, w * .798f);
        if (active) {
            y = top.y - 29 + 4 * sinf(g.animationTime * 5);
            glow(top.x, y, 75, 73, alpha(gold, .6f));
            triangle({top.x - 16, y - 7}, {top.x + 16, y - 7}, {top.x, y + 11}, gold);
            triangle({top.x - 12, y - 7}, {top.x + 12, y - 7}, {top.x, y - 2}, white);
        }
    }
    V3 ball = startCenter(0) + Y * ballRadius;
    V2 p = camera.project(ball);
    float r = camera.project(ball + X * (ballRadius + .22f)).x - p.x;
    app.bind(Ball, p.x - r, p.y - r, r * 2, r * 2, "Потяни шар к карте");
}

void timing(float x, float y, float w) {
    const Game& g = app.game;
    glow(x + w * .5f, y, w * 1.22f, 126, alpha(rgb(0x17355d), .78f));
    box(x - 6, y - 17, w + 12, 34, rgb(0x627c9e), 7);
    box(x - 4, y - 15, w + 8, 30, dusk, 6);
    gradient(x, y - 11, w, 22, rgb(0x954343), rgb(0x5b2436), 5);
    auto zone = [&](float amount, Color a, Color b) {
        float start = x + .5f * w * (1 - amount);
        gradient(start, y - 11, w * amount, 22, a, b, 5);
    };
    zone(g.goodWidth, blue, rgb(0x0472ce));
    zone(g.perfectWidth(0), rgb(0xfff57a), rgb(0xff9a16));
    for (int i = 1; i < 24; i++) box(x + i * w / 24, y - 11, 1.8f, 22, alpha(dusk, .25f), 5);
    float at = x + w * .5f * (g.meter() + 1);
    glow(at, y, 62, 78, alpha(white, .46f));
    box(at - 5, y - 22, 10, 44, dusk);
    box(at - 3, y - 22, 6, 44, white);
    triangle({at - 11, y - 29}, {at + 11, y - 29}, {at, y - 17}, white);
    triangle({at - 11, y + 29}, {at + 11, y + 29}, {at, y + 17}, white);
    icon(atlas::Target, x + 14, y - 61, 32, gold);
    text("Выбери карту и попади в жёлтую зону", x + 43, y - 61, 17.5f, white, Left, w - 41);
}

void launchPanel() {
    float W = screen.w, H = screen.h;
    gateControls();
    if (screen.portrait) {
        timing(W * .09f, H * .833f, W * .82f);
        primary(Throw, "БРОСОК", W * .22f, H * .877f, W * .58f, minf(107, H * .085f));
    } else {
        float w = minf(W * .456f, 782);
        float left = (W - 460 - w) * .5f;
        timing(left, H - 67, w);
        primary(Throw, "БРОСОК", W - left - 359, H - 140, 359, 94);
    }
}

void lowerLabel(const char* heading, const char* sub, Color c) {
    float mid = screen.w * .5f, y = screen.h * (screen.portrait ? .831f : .895f);
    glow(mid, y, 756, 214, alpha(dusk, .89f));
    title(heading, mid, y - 19, 34, c, Center, screen.w * .88f);
    text(sub, mid, y + 30, 16.4f, white, Center, screen.w * .88f);
}

void bonusReport() {
    const Game& g = app.game;
    const Fighter& p = g.f[0];
    if (p.hit == Hit::Miss)
        lowerLabel("МИМО КАРТЫ", "В этом раунде нет бонуса", red);
    else {
        const char* sub[] = {"Щит поглотит 12 урона", "+10 к атаке в этом раунде",
                             "+1 заряд для особого приёма"};
        if (p.hit == Hit::Perfect)
            lowerLabel("ТОЧНО! +6 К АТАКЕ", sub[int(g.cards[p.slot])], gold);
        else
            lowerLabel("КАРТА АКТИВНА", sub[int(g.cards[p.slot])], cyan);
    }
}

void action(int i, float x, float y, float w, float h) {
    const Game& g = app.game;
    auto& p = g.f[0];
    const int id = Strike + i;
    const bool hover = app.over(id);
    const bool special = i == 2, locked = special && p.charge < maxCharge;
    Color accent = i == 0 ? rgb(0xff8b33) : i == 1 ? blue : locked ? rgb(0x958ab2) : rgb(0xea8dff);
    const Icon symbols[] = {atlas::Sword, atlas::Shield, atlas::Fire};
    auto symbol = special ? Icon(int(atlas::Fire) + p.kind) : symbols[i];
    app.bind(id, x, y, w, h, moves[i]);
    if (hover && !locked) y -= app.down(id) ? 1 : 5;
    Color bottom = blend(dusk, accent, locked ? .09f : hover ? .46f : .22f);
    float slant = .18f * h;
    if (hover || (special && !locked))
        glow(x + w * .5f, y + h * .64f, w * 1.7f, h * 2.15f, alpha(accent, .41f));
    box(x - 2, y + 3, w + 4, h + 3, alpha(black, .64f), slant);
    gradient(x, y, w, h, hover ? white : blend(accent, white, .17f), accent, slant);
    gradient(x + 2, y + 2, w - 4, h - 5, hover ? blend(bottom, white, .11f) : rgb(0x12233c), bottom, slant - 1);
    box(x + 9, y + h - 4, w - 37, 3, accent, 2);
    float cx = x + 61, cy = y + h * .5f;
    glow(cx, cy, 131, 128, alpha(accent, .28f));
    icon(locked ? atlas::Lock : symbol, cx, cy, locked ? 44 : 57, accent);
    number(i + 1, x + w - 23, y + 22, 14, alpha(pale, .75f));
    float start = x + 108;
    title(moves[i], start, y + h * .341f, 22, locked ? pale : white, Left, w - 161);
    float below = y + h * .728f;
    if (locked) {
        text("Заряд", start, below, 15, pale);
        number(p.charge, start + 103, below, 17, violet);
        title("/2", start + 114, below, 16, pale);
    } else if (i == 1) {
        number(-g.guard(0, Move::Block), start, below, 16, accent, Left);
        text("урона, ответ", start + 60, below, 14.3f, pale, Left, w - 244);
        number(g.damage(0, Move::Block, g.f[1].move), minf(x + w - 42, start + 223), below, 16, accent);
    } else {
        number(g.damage(0, Move(i), g.f[1].move), start, below, 17, accent, Left);
        text(special ? p.stats().skill : "ед. урона", start + 49, below, 14.3f, pale, Left, w - 180);
    }
}

void choices() {
    auto& g = app.game;
    float W = screen.w, H = screen.h, m = W * .5f;
    float y = screen.portrait ? H * .247f : 151;
    Move ai = g.f[1].move;
    box(m - 179, y - 24, 358, 48, alpha(dusk, .87f), 9);
    text("Ход ИИ:", m - 152, y, 14.8f, pale);
    title(moves[int(ai)], m + 13, y, 15.5f, white, Center, 122);
    icon(ai == Move::Block ? atlas::Shield : atlas::Sword, m + 97, y, 24, ai == Move::Block ? blue : red);
    number(ai == Move::Block ? g.guard(1, ai) : g.damage(1, ai, Move::Strike), m + 136, y, 17.5f,
           ai == Move::Block ? blue : gold);
    if (screen.portrait) {
        float h = minf(105, H * .078f), gap = h * .16f;
        y = H * .962f - h * 3 - gap * 2;
        for (int i = 0; i < 3; i++) action(i, m - 238, y + i * (h + gap), 476, h);
    } else {
        float w = minf((W - 170) / 3, 415), gap = 26;
        for (int i = 0; i < 3; i++) action(i, m - 1.5f * w - gap + i * (w + gap), H - 145, w, 106);
    }
}

void damage() {
    auto& g = app.game;
    float t = g.time - impactTime;
    for (int i = 0; i < 2; i++) {
        auto& p = g.f[i];
        float x = screen.w * (i ? .716f : .284f);
        float y = screen.h * (screen.portrait ? .83f : .88f);
        title(moves[int(p.move)], x, y, 26, white, Center, screen.w * .39f);
        if (p.move == Move::Super) text(p.stats().skill, x, y + 38, 17, violet, Center);
        if (t < 0) continue;
        float opacity = 1 - ease(.74f, 1.1f, t);
        y = screen.h * (screen.portrait ? .39f : .41f) - 96 * clamp(t);
        float size = 46 + 16 * (1 - ease(.06f, .37f, t));
        glow(x, y, 270, 149, alpha(dusk, .95f * opacity));
        if (p.damageTaken) {
            number(-p.damageTaken, x, y + 4, size, alpha(dusk, opacity));
            number(-p.damageTaken, x, y, size, alpha(i ? gold : red, opacity));
        } else
            title("БЛОК!", x, y, 29, alpha(cyan, opacity), Center);
    }
}
} // namespace

void hud() {
    if (app.game.phase == Phase::Finish) return;
    scoreboard();
    float H = screen.h;
    float y = H * (screen.portrait ? .589f : .748f);
    gradient(0, y, screen.w, H - y, alpha(dusk, 0), dusk);
    switch (app.game.phase) {
        case Phase::Aim: launchPanel(); break;
        case Phase::Roll:
        case Phase::Unfold: bonusReport(); break;
        case Phase::Choose: choices(); break;
        case Phase::Clash: damage(); break;
        default: break;
    }
}
} // namespace core::ui
