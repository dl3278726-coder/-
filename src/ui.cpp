#include "ui.hpp"

namespace core::ui {
namespace {
Vertex point(float x, float y, Color c, float u = 1920, float v = 292) {
    return {screen.ndc(x, y), {u / 2048, v / 2048, 0}, c};
}

void sprite(float x, float y, float w, float h, float u, float v, float uw, float vh, Color top, Color bottom,
            float slant = 0) {
    float l = x + slant * .5f, r = x - slant * .5f;
    draw.quad(point(l, y, top, u, v), point(l + w, y, top, u + uw, v),
              point(r + w, y + h, bottom, u + uw, v + vh), point(r, y + h, bottom, u, v + vh));
}

// Two pre-rasterised Cyrillic typefaces share one atlas with the pictograms.
const atlas::Glyph& readGlyph(const char*& str, bool display) {
    unsigned ch = (unsigned char)*str++;
    if ((ch == 0xd0 || ch == 0xd1) && *str) ch = ((ch & 31) << 6) | (*str++ & 63);
    int index = ch >= 32 && ch <= 90      ? int(ch) - 32
                : ch >= 1040 && ch < 1104 ? int(ch) - 1040 + 59
                : ch == 1025              ? 123
                : ch == 1105              ? 124
                                          : 0;
    return atlas::glyphs[display][index];
}

void line(const char* s, float x, float y, float cap, Color c, Align a, float limit, bool display,
          float tracking, float slant, Color bottom) {
    float sy = cap / (display ? 98.f : 44.f), sx = sy * (display ? .865f : 1.f);
    float spacing = tracking * cap;
    float width = -spacing;
    auto advance = [&](const atlas::Glyph& g) { return .25f * g.advance + (display && g.h == 4 ? 14 : 0); };
    for (auto ptr = s; *ptr;) width += advance(readGlyph(ptr, display)) * sx + spacing;
    if (limit > 0 && width > limit) {
        sx *= limit / width;
        spacing *= limit / width;
        width = limit;
    }
    if (a == Right)
        x -= width;
    else if (a == Center)
        x -= width * .5f;
    if (!bottom) bottom = c;
    while (*s) {
        auto& g = readGlyph(s, display);
        float gy = cap * .5f + g.top * sy, gh = g.h * sy;
        if (g.h > 4)
            sprite(x + g.left * sx - slant * (gy + gh * .5f), y + gy, g.w * sx, gh, g.x, g.y, g.w, g.h, c,
                   bottom, slant * gh);
        x += advance(g) * sx + spacing;
    }
}
} // namespace

void triangle(V2 a, V2 b, V2 c, Color color) {
    draw.tri(point(a.x, a.y, color), point(b.x, b.y, color), point(c.x, c.y, color));
}
void gradient(float x, float y, float w, float h, Color t, Color b, float slant) {
    float s = slant * .5f;
    draw.quad(point(x + s, y, t), point(x + w + s, y, t), point(x + w - s, y + h, b), point(x - s, y + h, b));
}
void box(float x, float y, float w, float h, Color color, float slant) {
    gradient(x, y, w, h, color, color, slant);
}
void fade(float x, float y, float w, float h, Color l, Color r, float slant) {
    float s = slant * .5f;
    draw.quad(point(x + s, y, l), point(x + w + s, y, r), point(x + w - s, y + h, r), point(x - s, y + h, l));
}
void glow(float x, float y, float w, float h, Color c) {
    sprite(x - w * .5f, y - h * .5f, w, h, 1794, 2, 252, 252, c, c);
}
void icon(Icon id, float x, float y, float size, Color c, bool flip) {
    sprite(x - size * .5f, y - size * .5f, size, size, (id % 16) * 128 + (flip ? 120 : 8), 328 + id / 16 * 128,
           flip ? -112 : 112, 112, c, c);
}
void portrait(int index, float x, float y, float w, float h, float slant, Color c, bool flip) {
    // Offset UVs along the oblique edge to keep faces undistorted.
    float u = 384 * index + 4, uw = 376;
    if (flip) {
        u += uw;
        uw = -uw;
    }
    float skew = uw * fabsf(slant) / (w + fabsf(slant));
    float s = slant > 0 ? skew : 0, t = slant < 0 ? skew : 0;
    float a = x + slant * .5f, b = x - slant * .5f;
    draw.quad(point(a, y, c, u + s, 4), point(a + w, y, c, u + uw - t, 4),
              point(b + w, y + h, c, u + uw - s, 316), point(b, y + h, c, u + t, 316));
}
void backdrop(int layer, float x, float y, float w, float h, Color color) {
    draw.layer(layer);
    sprite(0, 0, screen.w, screen.h, -x / w * 2048, -y / h * 2048, screen.w / w * 2048, screen.h / h * 2048,
           color, color);
    draw.layer(Atlas);
}
void text(const char* s, float x, float y, float cap, Color c, Align align, float limit) {
    line(s, x, y, cap, c, align, limit, false, -.01f, 0, c);
}
void title(const char* s, float x, float y, float cap, Color c, Align align, float limit, float track,
           float slant, Color bottom) {
    line(s, x, y, cap, c, align, limit, true, track, slant, bottom);
}
void number(int n, float x, float y, float cap, Color c, Align align) {
    char buf[14]{};
    bool negative = n < 0;
    if (negative) n = -n;
    int i = 13;
    do {
        buf[--i] = char('0' + n % 10);
        n /= 10;
    } while (n);
    if (negative) buf[--i] = '-';
    title(buf + i, x, y, cap, c, align);
}

void tool(int id, Icon symbol, const char* label, float x, float y, float size) {
    float target = screen.portrait ? maxf(68, size) : size;
    app.bind(id, x - target * .5f, y - target * .5f, target, target, label);
    bool over = app.over(id);
    if (app.down(id)) y += 2;
    float l = x - size * .5f, t = y - size * .5f, skew = size * .17f;
    gradient(l, t, size, size, over ? gold : alpha(white, .5f), over ? orange : alpha(pale, .24f), skew);
    gradient(l + 1.6f, t + 1.6f, size - 3.2f, size - 3.2f, over ? rgb(0x303e5d) : rgb(0x1a2b4c), rgb(0x0a142b),
             skew - .6f);
    icon(symbol, x, y, size * .51f, over ? gold : white, id == Prev);
}
void darkButton(int id, const char* label, float x, float y, float w, float h, Icon symbol) {
    bool over = app.over(id);
    app.bind(id, x, y, w, h, label);
    if (app.down(id)) y += 2;
    float skew = h * .17f;
    gradient(x, y, w, h, over ? gold : alpha(white, .48f), over ? orange : alpha(pale, .25f), skew);
    gradient(x + 1.6f, y + 1.6f, w - 3.2f, h - 3.2f, over ? rgb(0x304566) : rgb(0x1a2b4c), rgb(0x0a142b),
             skew - .6f);
    icon(symbol, x + h * .56f, y + h * .5f, h * .49f, over ? gold : white);
    text(label, x + .5f * w + .31f * h, y + .49f * h, h * .274f, over ? gold : white, Center, w - h * 1.23f);
}

void primary(int id, const char* label, float x, float y, float w, float h) {
    // Stacked bevels and fins form a continuous silhouette, including on touch.
    bool over = app.over(id);
    app.bind(id, x - h * .09f, y, w + .18f * h, h, label);
    float skew = h * .22f, lift = app.down(id) ? 3.f : over ? -3.f : 0;
    y += lift;
    auto top = over ? rgb(0xffee67) : rgb(0xffd341);
    auto bottom = over ? rgb(0xffa51c) : rgb(0xff8314);
    glow(x + w * .5f, y + h * .66f, w * 1.69f, h * 2.7f, alpha(orange, over ? .76f : .54f));
    box(x - 3, y + 5, w + 5, h + 2, alpha(black, .57f), skew);
    box(x, y + 5, w, h, rgb(0xbb440a), skew);
    gradient(x, y, w, h, rgb(0xfffaab), rgb(0xffa725), skew);
    gradient(x + 2, y + 2, w - 4, h - 4, top, bottom, skew - 1);
    gradient(x + w * .02f, y + 2, w * .26f, h - 4, alpha(white, .1f), alpha(white, 0), skew - 1);
    gradient(x - 14, y, 8, h, top, bottom, skew);
    gradient(x - 26, y, 6, h, alpha(top, .65f), alpha(bottom, .65f), skew);
    gradient(x + w - 10, y + 4, 6, h - 8, alpha(white, .4f), alpha(white, .01f), skew - 1);
    float flash = fract(app.clock * .235f);
    if (flash < .23f) {
        float p = flash / .23f;
        float at = x + w * (.12f + .76f * p);
        Color shine = alpha(white, .29f * sinf(p * pi));
        fade(at - .3f * h, y + .01f * h, .38f * h, h * .98f, alpha(white, 0), shine, skew * 2);
        fade(at + .08f * h, y + .01f * h, .26f * h, h * .98f, shine, alpha(white, 0), skew * 2);
    }
    title(label, x + w * .416f, y + h * .523f, h * (id == Resume ? .282f : .394f), ink, Center, w * .62f,
          -.013f, .20f);
    icon(atlas::Speed, x + w * .861f + (over ? 3 : 0), y + h * .505f, h * .47f, ink);
}

void brand(float x, float y, float scale) {
    float s = scale;
    sprite(x, y - 39 * s, 79 * s, 79 * s, 1539, 3, 250, 250, white, white);
    float join = x + 232 * s;
    title("BEAST", join, y, 29.5f * s, white, Right, 148 * s, -.065f, .22f, rgb(0xdfeaff));
    title("CORE", join + 1 * s, y, 29.5f * s, rgb(0xffaf32), Left, 142 * s, -.065f, .22f, rgb(0xff5712));
}

void cardFrame(int index, float x, float y, float w, float h, bool active) {
    float s = h * .185f;
    bool over = app.over(Fighter0 + index);
    Color outline = active ? gold : over ? white : rgb(0x8aa4c9);
    float border = active ? 4 : 2;
    if (active) glow(x + w * .5f, y + h * .5f, w * 2.1f, h * 1.96f, alpha(orange, .65f));
    box(x - 3, y - 3, w + 6, h + 7, alpha(black, .55f), s + 1);
    gradient(x, y, w, h, active ? rgb(0xffe34e) : outline, active ? rgb(0xff8a19) : blend(outline, ink, .44f),
             s);
    float m = border;
    box(x + m, y + m, w - 2 * m, h - 2 * m, ink, s - 2 * m * .185f);
    m += active ? 3.f : 2.f;
    portrait(index, x + m, y + m, w - m * 2, h - m * 2, s - m * .37f, (active || over) ? white : rgb(0xc9d6e9));
}
} // namespace core::ui

namespace core {
void drawInterface() {
    if (app.game.phase == Phase::Menu)
        ui::menu();
    else {
        drawArena();
        draw.layer(Atlas);
        ui::hud();
    }
    ui::overlay();
}
} // namespace core
