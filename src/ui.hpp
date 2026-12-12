#pragma once
#include "app.hpp"
#include "atlas.hpp"
#include "render.hpp"

namespace core::ui {
using atlas::Icon;
constexpr Color ink = rgb(0x101522), pale = rgb(0xc6d7f3), gold = rgb(0xffb428), orange = rgb(0xff6816),
                cyan = rgb(0x41dbff), violet = rgb(0xd687ff);
enum Align { Left, Center, Right };

void triangle(V2 a, V2 b, V2 c, Color color);
void box(float x, float y, float w, float h, Color color, float slant = 0);
void gradient(float x, float y, float w, float h, Color top, Color bottom, float slant = 0);
void fade(float x, float y, float w, float h, Color left, Color right, float slant = 0);
void glow(float x, float y, float w, float h, Color color);
void icon(Icon id, float x, float y, float size, Color color = white, bool flip = false);
void portrait(int index, float x, float y, float w, float h, float slant, Color color, bool flip = false);
void backdrop(int layer, float x, float y, float w, float h, Color color = white);
void text(const char* s, float x, float y, float cap, Color c = white, Align align = Left, float limit = 0);
void title(const char* s, float x, float y, float cap, Color c = white, Align align = Left, float limit = 0,
           float tracking = -.01f, float slant = .19f, Color bottom = 0);
void number(int n, float x, float y, float cap, Color c = white, Align align = Center);
void tool(int id, Icon symbol, const char* label, float x, float y, float size);
void darkButton(int id, const char* label, float x, float y, float w, float h, Icon symbol);
void primary(int id, const char* label, float x, float y, float w, float h);
void cardFrame(int index, float x, float y, float w, float h, bool active);
void brand(float x, float y, float scale);
void menu();
void hud();
void overlay();
} // namespace core::ui
