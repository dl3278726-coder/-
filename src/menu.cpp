#include "ui.hpp"

namespace core::ui {
namespace {
const Color shade = rgb(0x040d21), navy = rgb(0x07162d);
constexpr Color elements[] = {rgb(0xff7021), rgb(0x43dcff), rgb(0x77ed68), rgb(0xe290ff)};
constexpr Icon symbols[] = {atlas::Fire, atlas::Ice, atlas::Earth, atlas::Bolt};

void scenery() {
    float W = screen.w, H = screen.h;
    bool tall = screen.portrait;
    float t = smooth(app.changed / .3f);
    // Anchor the focus of the splash art instead of cropping the fighter on phones.
    float h = tall ? minf(H * .56f, W * .90f) : minf(H * .936f, W * .567f);
    h *= 1.f + .0025f * sinf(app.clock * .78f) + .031f * (1 - t);
    float w = h * 1376 / 768;
    if (tall) w = maxf(w, W);
    float x = tall ? maxf(W - w, W * .5f - w * .619f) : W * 1.02f - w;
    float y = tall ? H * .281f - h * .5f : H * .435f - h * .5f;
    if (t < 1) backdrop(Portrait + app.previous, x, y, w, h);
    backdrop(Portrait + app.selected, x, y, w, h, alpha(white, t));
    if (tall) {
        box(0, 0, W, maxf(0, y - 4), shade);
        gradient(0, maxf(0, y - 4), W, H * .105f, shade, alpha(shade, 0));
        gradient(0, H * .39f, W, H * .214f, alpha(shade, 0), shade);
        gradient(0, H * .603f, W, H * .397f, shade, navy);
    } else {
        float end = x + w * .425f, start = minf(end * .63f, maxf(302, x + w * .165f));
        fade(0, 0, start, H, alpha(shade, .987f), alpha(shade, .77f));
        fade(start, 0, end - start, H, alpha(shade, .77f), alpha(shade, 0));
        float overhang = maxf(0, y);
        if (overhang > 0) box(0, 0, W, overhang, shade);
        gradient(0, overhang, W, H * .175f, alpha(shade, lerp(.66f, 1, clamp(overhang / 20))), alpha(shade, 0));
        float edge = y + h * .757f;
        gradient(0, edge, W, H - edge, alpha(shade, 0), alpha(shade, .97f));
        gradient(0, H * .836f, W, H * .164f, alpha(shade, 0), alpha(shade, .8f));
    }
    // Sparks, core pulsation and a mild flash on switching beasts.
    auto& palette = colors[app.selected];
    if (t < 1) glow(x + w * .64f, y + h * .48f, w * .95f, h * 1.8f, alpha(palette.glow, (1 - t) * .37f));
    float pulse = .5f + .5f * sinf(app.clock * 2.8f);
    glow(x + w * .361f, y + h * .77f, h * .155f, h * .155f, alpha(palette.glow, .44f * pulse));
    glow(x + w * .361f, y + h * .77f, h * .067f, h * .067f, alpha(white, .75f * pulse));
    for (int i = 1; i <= 44; i++) {
        float seed = fract(i * .618034f), z = fract(i * .289f + app.clock * (.129f + .083f * seed));
        float px = x + w * (.345f + fract(seed * 7.29f) * .689f + z * z * .064f);
        float py = y + h * (.83f - z * (.205f + seed * .604f));
        float r = .8f + 1.32f * fract(i * .28f);
        float a = sinf(z * pi) * .87f;
        glow(px, py, 17 * r, 16 * r, alpha(palette.glow, .37f * a));
        gradient(px - r, py - 1.7f * r, r, 3.5f * r, alpha(palette.light, a), alpha(palette.glow, .75f * a),
                 r * 2.7f);
    }
}

void header() {
    float W = screen.w;
    bool narrow = screen.portrait && W < 888;
    float margin = screen.portrait ? 32 : 60;
    float cy = screen.portrait ? 62 : 69;
    brand(margin - 5, cy, narrow ? .84f : 1);
    float x = W - margin - 28;
    tool(Settings, atlas::Gear, "Настройки", x, cy, 57);
    tool(Audio, app.muted ? atlas::Silent : atlas::Speaker, app.muted ? "Включить звук" : "Выключить звук",
         x - 72, cy, 57);
    if (narrow)
        tool(Guide, atlas::Question, "Как играть", x - 144, cy, 57);
    else
        darkButton(Guide, "Как играть", x - 294, cy - 28.5f, 177, 57, atlas::Question);
}

void identity(float x, float y, float scale) {
    auto& who = roster[app.selected];
    float s = scale;
    x -= 18 * (1 - smooth(app.changed / .24f));
    Color c = elements[app.selected];
    glow(x + 16 * s, y, 114 * s, 114 * s, alpha(c, .25f));
    icon(symbols[app.selected], x + 15 * s, y, 41 * s, c);
    title(who.element, x + 48 * s, y + 2 * s, 17.2f * s, c, Left, 152 * s, .105f, .11f);
    title(who.name, x - 6 * s, y + 93 * s, 93 * s, alpha(black, .46f), Left, 434 * s, -.019f, .192f);
    title(who.name, x - 6 * s, y + 87 * s, 93 * s, white, Left, 434 * s, -.019f, .192f, rgb(0xdbe8ff));
    box(x - 3 * s, y + 163 * s, 91 * s, 5 * s, c, 3 * s);
    for (int i = 0; i < 3; i++)
        box(x + (94 + 10 * i) * s, y + 163 * s, 6 * s, 5 * s, alpha(c, 1 - i * .24f), 3 * s);
    fade(x + 127 * s, y + 164 * s, 274 * s, 2 * s, alpha(pale, .55f), alpha(pale, 0));
}

void phoneIdentity(float x, float y) {
    const Species& who = roster[app.selected];
    Color color = elements[app.selected];
    float right = screen.w - x;
    float offset = (1 - smooth(app.changed / .24f)) * 18;
    title(who.name, x - 4 - offset, y, 79, white, Left, 382, -.019f, .192f, rgb(0xdbe8ff));
    fade(right - 222, y - 30, 215, 60, alpha(color, .23f), alpha(color, .018f), 12);
    icon(symbols[app.selected], right - 183, y, 45, color);
    title(who.element, right - 145, y, 19, color, Left, 141, .062f, .10f);
    box(x, y + 58, 85, 5, color, 3);
    fade(x + 91, y + 59, right - x - 91, 2, alpha(pale, .45f), alpha(pale, 0));
}

void stats(float x, float y, float scale, bool across = false) {
    float s = scale;
    const char* labels[] = {"Атака", "Защита", "Скорость"};
    Icon icons[] = {atlas::Sword, atlas::Shield, atlas::Bolt};
    Color bar[] = {rgb(0xff543a), rgb(0x37bfff), rgb(0xffc632)};
    auto& f = roster[app.selected];
    int values[] = {f.attack, f.defence, f.speed};
    float entrance = .2f + .8f * smooth(app.changed / .265f);
    for (int row = 0; row < 3; ++row) {
        float left = across ? x + row * 222 : x;
        float cy = across ? y : y + row * 57 * s;
        float barX = across ? left : x + 190 * s;
        float barY = across ? y + 35 : cy;
        Color c = bar[row];
        glow(left + 14 * s, cy, 68 * s, 64 * s, alpha(c, .24f));
        icon(icons[row], left + 13 * s, cy, 31 * s, c);
        text(labels[row], left + (across ? 37 : 45) * s, cy - s, (across ? 18 : 16.4f) * s, white, Left,
             across ? 110 : 0);
        for (int i = 0; i < 10; i++) {
            float at = barX + i * 20.2f * s;
            float lit = clamp(values[row] * entrance - i);
            Color end = blend(rgb(0x263754), c, lit);
            gradient(at, barY - 8 * s, 16 * s, 16 * s, blend(end, white, .055f + lit * .154f), end, 4.6f * s);
        }
        number(values[row], left + (across ? 197 : 424) * s, cy, 20 * s, white, across ? Right : Center);
    }
}

void lineup(float x, float y, float w, float h, float gap) {
    float labelY = y - h * .325f;
    title("ВЫБОР БОЙЦА", x, labelY, 15.2f, white, Left, 207, .074f, .13f);
    fade(x + 215, labelY, w * 4 + gap * 3 - 210, 1.4f, alpha(pale, .42f), alpha(pale, 0));
    for (int i = 0; i < 4; i++) {
        bool active = i == app.selected;
        float left = x + (w + gap) * i;
        int id = Fighter0 + i;
        app.bind(id, left - gap * .5f, y - h * .07f, w + gap, h * 1.12f, roster[i].name);
        float top = y - (active ? 4 : app.over(id) ? 7 : 0);
        cardFrame(i, left, top, w, h, active);
        float cx = left + 9, cy = top + h - 19;
        box(cx - 16, cy - 16, 36, 33, alpha(shade, .96f), 6);
        icon(symbols[i], cx + 2, cy, 25, elements[i]);
        if (active) {
            float tx = left + w + .09f * h;
            triangle({tx - 39, top}, {tx, top}, {tx - 7, top + 35}, rgb(0xffcb32));
            icon(atlas::Check, tx - 14.6f, top + 10.8f, 16, ink);
        }
    }
}
} // namespace

void menu() {
    float W = screen.w, H = screen.h;
    scenery();
    header();
    if (!screen.portrait) {
        float margin = maxf(79, W * .052f), y = H * .247f;
        float s = minf(1.04f, W / 1520);
        identity(margin, y, s);
        stats(margin, y + 224 * s, s);
        float cardH = H * .121f, cardW = minf(146, cardH * 1.245f);
        lineup(margin, H * .936f - cardH, cardW, cardH, 18);
        primary(Play, "В БОЙ", W - margin - 351, H * .936f - 101, 351, 101);
    } else {
        float margin = W * .055f, s = minf(.96f, W / 946);
        if (H > W * 1.58f) {
            phoneIdentity(margin, H * .55f);
            stats(margin, H * .646f, 1, true);
        } else {
            identity(margin, H * .553f, minf(s * .83f, H * .000701f));
            stats(W - margin - 433 * s, H * .562f, s);
        }
        float gap = 19, w = (W - margin * 2 - gap * 3) / 4, h = minf(w * .85f, H * .104f);
        lineup(margin, H * .842f - h, w, h, gap);
        float bh = minf(114, H * .086f), bw = minf(W * .62f, bh * 4.76f);
        primary(Play, "В БОЙ", W * .515f - bw * .5f, H * .88f, bw, bh);
    }
}
} // namespace core::ui
