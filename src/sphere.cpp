#include "mesh.hpp"

namespace core {
namespace {
// Polar axis is local +Z so that every segmented shell surrounds the reactor.
V3 sphereNormal(float theta, float phi) {
    return {sinf(theta) * cosf(phi), sinf(theta) * sinf(phi), cosf(theta)};
}

void shell(Frame f, float a, float b, float phi, float width, float twist, Color c) {
    constexpr int steps = 8;
    Vertex prev[steps + 1];
    for (int j = 0; j <= steps; j++) {
        float v = j == 1 ? .065f : j == steps - 1 ? .935f : float(j) / steps;
        float theta = lerp(a, b, v);
        float turn = phi + twist * v;
        Vertex left{};
        for (int i = 0; i <= steps; i++) {
            float u = i == 1 ? .045f : i == steps - 1 ? .955f : float(i) / steps;
            float angle = turn + width * (u - .5f);
            V3 n = sphereNormal(theta, angle);
            bool edge = i == 0 || j == 0 || i == steps || j == steps;
            float r = edge ? .96f : 1.f;
            V3 normal = n;
            if (edge) {
                // Deflected edge normals turn the narrow seams into bevels.
                float du = i == 0 ? -.36f : i == steps ? .36f : 0;
                float dv = j == 0 ? -.39f : j == steps ? .39f : 0;
                normal = sphereNormal(theta + dv, angle + du);
            }
            Vertex p{f.at(n * r), unit(f.dir(normal)), edge ? blend(c, mesh::joint, .67f) : c};
            if (i && j) draw.quad(prev[i - 1], prev[i], p, left);
            if (i) prev[i - 1] = left;
            left = p;
        }
        prev[steps] = left;
    }
}

void lens(Frame f, float a, float b, float radius, Color c, bool emissive) {
    constexpr int n = 32;
    for (int i = 0; i < n; i++) {
        auto pt = [&](float theta, int k) -> Vertex {
            V3 v = sphereNormal(theta, tau * k / n);
            return {f.at(v * radius), emissive ? V3{} : unit(f.dir(v)), c};
        };
        draw.quad(pt(a, i), pt(a, i + 1), pt(b, i + 1), pt(b, i));
    }
}
} // namespace

void drawBall(Frame f, int index, float open) {
    using namespace mesh;
    auto p = colors[index];
    oval(f, {.946f, .946f, .946f}, carbon, 24, 16);
    for (int k = 0; k < 6; k++) {
        float a = tau * k / 6;
        float angle = a + .26f;
        V3 out = V3{cosf(angle), sinf(angle), 0};
        Frame petal = f.shift(out * (open * .92f)).rotZ(angle).rotY(open * .70f).rotZ(-angle);
        Color base = (k % 3 == 2) ? blend(p.base, p.dark, .32f) : p.base;
        shell(petal, .411f, 1.143f, a, .992f, .27f, base);
        shell(petal, 1.178f, 1.982f, a + .29f, 1.005f, -.19f, base);
        shell(petal, 2.013f, 2.75f, a + .086f, .99f, .2f, p.base);
    }
    for (float side = -1; side <= 1; side += 2) {
        Frame front = f.rotY(side < 0 ? pi : 0);
        lens(front, .31f, .407f, 1, carbon, false);
        lens(front, .282f, .325f, 1.004f, p.trim, false);
        lens(front, .224f, .282f, 1.006f, p.dark, false);
        lens(front, .19f, .224f, 1.008f, p.glow, true);
        lens(front, .13f, .19f, 1.009f, blend(p.light, p.glow, .52f), true);
        lens(front, .0f, .13f, 1.01f, p.light, true);
    }
}
} // namespace core
