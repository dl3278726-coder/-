#include "arena.hpp"
#include "mesh.hpp"
#include "ui.hpp"

namespace core {
namespace {
using namespace mesh;
constexpr Color ice = rgb(0x4beaff), blue = rgb(0x1395fa), gold = rgb(0xffbb36);

struct Motion {
    float flight = 0, open = 0, turn = 0, strike = 0, recoil = 0, shock = 0, prep = 0;
    V3 ball[2], beast[2];

    Motion(const Game& g) {
        float t = g.time;
        switch (g.phase) {
            case Phase::Aim: break;
            case Phase::Roll:
                flight = ease(0, rollTime, t);
                turn = .1f * ease(.48f, rollTime, t);
                break;
            case Phase::Unfold:
                flight = 1;
                open = clamp(t / openTime);
                turn = .1f + .9f * ease(0, openTime * .98f, t);
                break;
            case Phase::Recall:
                flight = 1 - ease(.35f, recallTime, t);
                open = 1 - ease(0, .49f, t);
                turn = 1 - ease(.02f, recallTime, t);
                break;
            default: flight = open = turn = 1; break;
        }
        if (g.phase == Phase::Clash) {
            prep = ease(0, .21f, t) * (1 - ease(.22f, .36f, t));
            strike = ease(.20f, impactTime, t) * (1 - ease(impactTime + .04f, 1.09f, t));
            recoil = ease(impactTime, .82f, t) * (1 - ease(.82f, 1.44f, t));
            if (t >= impactTime) shock = 1 - ease(impactTime, 1.05f, t);
        }
        for (int i = 0; i < 2; i++) {
            auto& p = g.f[i];
            float dir = teamSign(i), reach = ease(.10f, .91f, open);
            V3 target = destination(p, i);
            V3 at = mix(startCenter(i), target, flight);
            float bounce = fabsf(sinf(flight * pi * 1.98f)) * (1 - flight) * .83f;
            at.y += ballRadius + bounce + .025f + .022f * sinf(g.animationTime * 2.7f + i);
            float lunge = p.move == Move::Strike ? .64f : p.move == Move::Block ? -.11f : .17f;
            float knock = p.damageTaken > 0 ? .57f : 0.f;
            float jump = sinf(reach * pi) * .68f;
            V3 site{0, 0, (2.54f - lunge * strike + prep * .18f + recoil * knock) * dir};
            beast[i] =
                mix(target, site, reach) + Y * (jump + maxf(lunge, 0) * strike * .32f + knock * recoil * .34f);
            ball[i] = mix(at, beast[i] + Y * 1.2f, reach);
        }
    }
};

void positionCamera(const Game& g, const Motion& m) {
    float t = m.turn, clock = g.animationTime;
    float a = t * (.5f * pi + .038f * sinf(clock * 1.34f));
    float elevation = lerp(.632f, .189f, t);
    float distance = lerp(15.28f, 9.20f, t) - .50f * m.strike;
    float aspect = screen.w / screen.h;
    float fov = 2 * atanf(tanf(.399f) * maxf(screen.portrait ? 1.13f : 1, lerp(.915f, 1.426f, t) / aspect));
    V3 target{0, 1.67f * t, 0};
    target = target + V3{0, .083f * sinf(clock * 64), .093f * sinf(clock * 39)} * m.shock;
    V3 dir = V3{sinf(a), 0, cosf(a)} * cosf(elevation) + Y * sinf(elevation);
    float offset = lerp(.068f, .016f, t) + (screen.portrait ? .038f : 0);
    camera.aim(target + dir * distance, target, fov, offset, aspect);
}

void wall(float r1, float y1, float r2, float y2, Color low, Color high) {
    V3 a = X;
    for (int i = 1; i <= 96; i++) {
        V3 b = horizontal(tau * i / 96);
        draw.quad(flat(a * r1 + Y * y1, low), flat(b * r1 + Y * y1, low), flat(b * r2 + Y * y2, high),
                  flat(a * r2 + Y * y2, high));
        a = b;
    }
}

void deck(float clock) {
    draw.layer(Solid);
    wall(8.36f, -1, 8.36f, -.06f, rgb(0x030d22), rgb(0x172744));
    wall(8.36f, -.22f, 8.36f, -.13f, blue, ice);
    wall(8.36f, -.06f, 8.08f, .115f, rgb(0x142f52), rgb(0x41608d));
    wall(8.08f, .115f, 7.3f, .115f, rgb(0x122240), rgb(0x254675));
    wall(7.3f, .115f, 7.0f, .0f, rgb(0x193357), rgb(0x407ab1));
    arc(Y * .117f, 7.94f, 8.00f, ice, 0, tau, 96);
    arc(Y * .117f, 7.32f, 7.38f, blue, 0, tau, 96);
    // Flag the playing surface with a length-2 normal for the grid material.
    V3 a = X;
    for (int i = 1; i <= 96; i++) {
        V3 b = horizontal(tau * i / 96), n = Y * 2;
        draw.tri({{}, n, white}, {a * 7.02f, n, white}, {b * 7.02f, n, white});
        a = b;
    }
    for (int i = 0; i < 48; i++) {
        float s = i * tau / 48;
        Color light = i % 6 == 0 ? gold : ice;
        arc(Y * .125f, 7.50f, 7.84f, rgb(0x0a162e), s + .006f, s + .124f, 3);
        for (int j = 0; j < 4; j++) {
            float start = s + .014f + j * .027f;
            arc(Y * .133f, 7.607f, 7.74f, light, start, start + .02f, 1);
        }
        V3 r = horizontal(s), v = cross(Y, r);
        panel(r * 6.27f + Y * .01f, r * 6.27f + Y * .01f + v * .04f, r * 6.86f + v * .13f + Y * .01f,
              r * 6.86f + v * .09f + Y * .01f, rgb(0x102642));
        arc(Y * .013f, 6.34f, 6.61f, i % 4 == 0 ? rgb(0x44618b) : rgb(0x244570), s + .005f, s + .10f, 3);
    }
    arc(Y * .009f, 6.94f, 7.02f, ice, 0, tau, 96);
    arc(Y * .012f, 6.08f, 6.115f, rgb(0x5595bd), 0, tau, 96);
    arc(Y * .008f, 4.69f, 4.726f, rgb(0x40689e), 0, tau, 96);
    arc(Y * .005f, 3.86f, 3.91f, rgb(0x345985));
    arc(Y * .012f, 2.445f, 2.49f, rgb(0x396f99));
    arc(Y * .014f, 1.18f, 1.28f, rgb(0x325b86));
    for (int i = 0; i < 16; i++) {
        float start = tau * i / 16;
        arc(Y * .016f, 5.83f, 5.90f, i % 4 ? rgb(0x277bb5) : ice, start + .066f, start + .237f, 4);
        float s = start + clock * .06f;
        arc(Y * .013f, 3.91f, 4.0f, blue, s, s + .105f, 3);
    }
}

void gateLayer(Frame frame, float x, float z, float trim, Color edge, Color center) {
    V3 v[8] = {{-x + trim, 0, z}, {x - trim, 0, z},   {x, 0, z - trim},   {x, 0, -z + trim},
               {x - trim, 0, -z}, {-x + trim, 0, -z}, {-x, 0, -z + trim}, {-x, 0, z - trim}};
    for (int i = 0; i < 8; i++)
        draw.tri(flat(frame.origin, center), flat(frame.at(v[i]), edge), flat(frame.at(v[(i + 1) % 8]), edge));
}

void gates(const Game& game, float turn) {
    float squeeze = 1 - ease(.08f, .53f, turn);
    if (squeeze < .01f) return;
    for (int i = 0; i < 3; i++) {
        bool active = game.f[0].slot == i;
        Color c = cardColors[int(game.cards[i])];
        Frame f = Frame{gateCenter(i)}.rotY((i - 1) * .058f).scale(squeeze);
        float w = 1.27f, h = 1.835f;
        gateLayer(f.shift({0, -.075f, .05f}), w + .13f, h + .14f, .21f, carbon, joint);
        if (active) {
            gateLayer(f.shift({0, -.061f, 0}), w + .08f, h + .09f, .21f, white, c);
            gateLayer(f.shift({0, -.052f, 0}), w + .009f, h + .028f, .2f, c, c);
        }
        gateLayer(f.shift({0, -.04f, 0}), w, h, .19f, c, c);
        gateLayer(f.shift({0, -.034f, 0}), w - .049f, h - .05f, .18f, joint, steel);
        gateLayer(f.shift({0, -.018f, 0}), w - .128f, h - .138f, .17f, blend(c, carbon, .64f),
                  active ? c : blend(c, carbon, .29f));
        for (float s = -1; s <= 1; s += 2) {
            auto strip = [&](float x, float z, float dx, float dz, Color col) {
                panel(f.at({x - dx, 0, s * (z - dz)}), f.at({x + dx, 0, s * (z - dz)}),
                      f.at({x + dx, 0, s * (z + dz)}), f.at({x - dx, 0, s * (z + dz)}), col);
            };
            strip(0, 1.46f, .78f, .018f, c);
            strip(0, 1.55f, .41f, .036f, blend(c, white, .38f));
            for (int j = 0; j < 3; j++) strip(.96f * s, 1.09f - .155f * j, .065f, .038f, c);
        }
    }
}

void pads(const Game& g, const Motion& m) {
    for (int i = 0; i < 2; i++) {
        float t = m.turn;
        V3 p = mix(startCenter(i), V3{0, 0, 2.54f * teamSign(i)}, ease(.19f, .94f, t)) + Y * .031f;
        auto color = colors[g.f[i].kind];
        float size = lerp(1.15f, 1.95f, t);
        arc(p, .83f * size, size, rgb(0x0b192e));
        arc(p + Y * .004f, .86f * size, .91f * size, color.glow);
        arc(p + Y * .004f, .96f * size, .98f * size, color.light);
        for (int k = 0; k < 8; k++) {
            float a = g.animationTime * (i ? 1 : -1) * .47f + k * tau / 8;
            arc(p + Y * .012f, 1.02f * size, 1.072f * size, color.glow, a, a + .40f, 6);
        }
    }
}

void trajectory(const Game& g) {
    V3 origin = startCenter(0);
    V3 target = gateCenter(g.f[0].slot) + Z * 1.88f;
    Color c = cardColors[int(g.cards[g.f[0].slot])];
    auto point = [&](float t) { return mix(origin, target, t) + Y * (.17f + .87f * sinf(t * pi)); };
    for (int i = 0; i < 11; i++) {
        float t = (i + fract(g.animationTime * 2.5f)) / 12;
        V3 a = point(t), b = point(t + .044f);
        beam(a, b, .083f, alpha(c, .52f));
        beam(a, b, .033f, white);
    }
    V3 arrow = point(.992f), d = unit(arrow - point(.9f)), r = unit(cross(arrow - camera.eye, d));
    draw.tri(flat(arrow + d * .17f, white), flat(arrow - d * .18f + r * .16f, white),
             flat(arrow - d * .18f - r * .16f, white));
}

void actors(const Game& g, const Motion& m) {
    draw.layer(Transparent);
    for (int i = 0; i < 2; i++) {
        V3 p = m.beast[i];
        if (m.open < .1f) p = m.ball[i];
        p.y = .06f;
        disc(p, 1.11f + .74f * m.open, alpha(black, .95f), alpha(black, 0));
        disc(p, 1.52f + .95f * m.open, alpha(black, .72f), alpha(black, 0));
    }
    draw.layer(Solid);
    for (int i = 0; i < 2; i++) {
        auto& p = g.f[i];
        float t = m.open, dir = teamSign(i);
        float opened = ease(.01f, .60f, t), shrink = ease(.29f, .77f, t);
        if (shrink < .986f) {
            float spin = m.flight * 7.3f * dir;
            Frame ball = Frame{m.ball[i]}
                             .rotY(-.34f + p.offset * .25f)
                             .rotX(-.50f - spin)
                             .rotZ(.26f * sinf(1.5f * g.animationTime + i))
                             .scale(ballRadius * (1 - shrink));
            drawBall(ball, p.kind, opened);
        }
        if (t > .17f) {
            float show = ease(.17f, .79f, t);
            float turn = dir * (1.345f + .048f * sinf(g.animationTime * 1.53f));
            V3 center = m.beast[i] + Y * ((1 - show) * .86f);
            if (g.phase == Phase::Finish && !p.hp) center.y -= .56f;
            Frame root = Frame{center}.rotY(turn).rotZ(m.recoil * .12f + m.prep * .035f).scale(show);
            float guard = p.move == Move::Block ? m.strike : 0;
            drawBeast(root, p.kind, opened, g.animationTime + i, m.strike - guard, guard,
                      p.damageTaken ? m.shock : 0);
        }
    }
}

void shield(V3 p, Color c) {
    for (int i = 0; i < 6; i++) {
        auto v = [&](float j) {
            float a = tau * j / 6;
            return p + V3{1.08f * cosf(a), 1.38f * sinf(a), 0};
        };
        V3 a = v(i), b = v(i + 1);
        draw.tri(flat(p, alpha(white, .35f)), flat(a, alpha(c, .55f)), flat(b, alpha(c, .55f)));
        beam(a, b, .037f, ice);
    }
}

void emit(V3 origin, Color c, float age, int count, float extent) {
    if (age >= 1 || age < 0) return;
    for (int i = 0; i < count; i++) {
        float v = fract(.3877f * i), a = i * 2.39996f;
        V3 velocity = horizontal(a) * (v + .49f) + Y * (1.4f + fract(i * .575f) * 1.9f);
        auto at = [&](float t) { return origin + (velocity - Y * (t * 2.83f)) * (extent * t); };
        V3 p = at(age);
        beam(p, at(age + .039f), .018f * (1 - age), alpha(c, 1 - age));
        halo(p, (1 - age) * .124f, c);
    }
}

// The four finishers share one impact time, so the visible hit and the HP
// change stay in sync even when the two beasts use different moves.
void signature(V3 origin, float direction, int kind, float time) {
    float power = ease(.02f, .27f, time) * (1 - ease(.59f, .94f, time));
    if (power < .01f) return;
    float progress = ease(.26f, impactTime, time);
    Color c = colors[kind].glow;
    V3 end = origin - Z * (direction * progress * 2.69f);
    halo(origin, power * 1.21f, alpha(c, .74f));
    if (progress <= 0) return;
    if (kind == 0) {
        // A double helix of incandescent fragments.
        beam(origin, end, .173f * power, alpha(gold, .8f));
        for (int i = 0; i < 40; i++) {
            float f = i / 40.f, a = f * 18 + time * 21;
            V3 q = mix(origin, end, f) + V3{cosf(a), sinf(a), 0} * (.28f * power);
            halo(q, .4f * power, alpha(i % 3 ? c : gold, .58f));
            halo(q, .14f * power, white);
        }
    } else if (kind == 1) {
        // A fan of ice fangs with bright cutting edges.
        for (int i = -2; i <= 2; i++) {
            V3 base = origin + Y * (i * .42f * power), tip = end + Y * (i * .12f);
            V3 center = mix(base, tip, .23f);
            V3 a = center + Y * (.17f * power), b = center - Y * (.17f * power);
            draw.quad(flat(base, c), flat(a, white), flat(tip, c), flat(b, blue));
            beam(a, tip, .022f, white);
        }
    } else if (kind == 2) {
        // Ground shockwave followed by a line of rising crags.
        for (int i = 0; i < 8; i++) {
            float f = i / 8.f, h = ease(f, f + .13f, progress) * power * (1 + f);
            V3 base = origin - Z * (direction * 2.72f * f);
            base.y = .1f;
            V3 tip = base + V3{.15f, h, -direction * .38f};
            draw.tri(flat(base + X * .45f, c), flat(base - X * .47f, ice), flat(tip, gold));
            beam(base, tip, .05f * power, c);
            halo(tip, .39f * power, c);
        }
        arc({end.x, .13f, end.z}, power, power + .12f, alpha(c, power));
    } else {
        // Three independently flickering plasma arcs.
        for (int j = 0; j < 3; j++) {
            V3 prev = origin;
            for (int i = 1; i <= 13; i++) {
                float t = i / 13.f, d = fract(i * 1.311f + j * .297f + floorf(time * 31) * .387f) - .5f;
                V3 next = mix(origin, end, t) + V3{d, .56f * (j - 1) + d * .9f, 0} * (power * sinf(t * pi));
                beam(prev, next, .085f * power, alpha(c, .58f));
                beam(prev, next, .022f * power, white);
                prev = next;
            }
        }
    }
    halo(end, .62f * power, white);
}

void effects(const Game& g, const Motion& m) {
    draw.layer(Additive);
    if (g.phase == Phase::Aim) {
        Color c = cardColors[int(g.cards[g.f[0].slot])];
        auto p = gateCenter(g.f[0].slot) + Y * .01f;
        disc(p, 2.65f, alpha(c, .27f), alpha(c, 0));
        trajectory(g);
    }
    for (int i = 0; i < 2; i++) {
        auto& p = g.f[i];
        Color c = colors[p.kind].glow;
        float dir = teamSign(i);
        if (m.open < .7f) {
            float size = .28f + .05f * sinf(g.animationTime * 5 + i);
            V3 v = m.ball[i] + unit(camera.eye - m.ball[i]) * ballRadius;
            halo(v, size, alpha(c, .64f));
            disc({v.x, .048f, v.z}, 1.72f, alpha(c, .55f), alpha(c, 0));
        }
        if (g.phase == Phase::Roll) {
            for (int j = 1; j <= 12; j++) {
                float f = j / 12.f;
                V3 v = mix(m.ball[i], startCenter(i) + Y * ballRadius, m.flight * .71f * f);
                halo(v, .52f * (1 - f) + .12f, alpha(c, .72f - .72f * f));
            }
        } else if (g.phase == Phase::Unfold) {
            float t = m.open;
            V3 v = m.beast[i];
            halo(v + Y, 2.39f, alpha(c, sinf(t * pi)));
            arc(v + Y * .145f, .4f + 2 * t, .51f + 2 * t, alpha(c, 1 - t));
            emit(v + Y * .44f, c, t, 53, 2.18f);
            for (int j = 0; j < 12; j++) {
                V3 b = v + horizontal(tau * j / 12 + 2 * t) * (t + .57f);
                beam(b, b + Y * (2.97f * sinf(pi * t)), .027f, alpha(c, 1 - t));
            }
        } else if (g.phase == Phase::Clash) {
            V3 v = m.beast[i] + V3{.38f, 1.42f, -1.64f * dir};
            if (p.move == Move::Block && m.strike > .05f) shield(v - Z * (.29f * dir), blue);
            if (p.move == Move::Super) signature(v, dir, p.kind, g.time);
            if (m.shock > 0) {
                V3 hit = {.8f, 1.41f, 0};
                emit(hit, c, (g.time - impactTime) / .6f, 48, 2.87f);
                halo(hit, 1.63f * m.shock, alpha(c, m.shock));
                halo(hit, .81f * m.shock, alpha(white, m.shock));
            }
        }
    }
}
} // namespace

void drawArena() {
    const Game& g = app.game;
    Motion m(g);
    positionCamera(g, m);
    float w = screen.w, h = screen.h;
    float skyW = maxf(w * 1.12f, h * 1.65f);
    float skyH = lerp(1.29f, 1.16f, m.turn) * h;
    ui::backdrop(Stadium, (w - skyW) * (.15f + .68f * m.turn), h * lerp(-.478f, -.164f, m.turn), skyW, skyH);
    ui::gradient(0, h * .16f, w, h * .84f, alpha(rgb(0x001444), 0), alpha(rgb(0x040d21), .983f));
    draw.layer(Solid);
    deck(g.animationTime);
    gates(g, m.turn);
    pads(g, m);
    actors(g, m);
    effects(g, m);
}
} // namespace core
