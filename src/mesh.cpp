#include "mesh.hpp"

namespace core::mesh {
void oval(Frame f, V3 r, Color c, int n, int bands) {
    V3 inv = {1 / r.x, 1 / r.y, 1 / r.z};
    for (int i = 0; i < n; i++) {
        V3 a = horizontal(tau * i / n), b = horizontal(tau * (i + 1) / n);
        Vertex lastA{}, lastB{};
        for (int ring = 0; ring <= bands; ring++) {
            float angle = pi * (float(ring) / bands - .5f);
            float cs = cosf(angle), sn = sinf(angle);
            auto point = [&](V3 v) -> Vertex {
                V3 p = v * cs + Y * sn;
                return {f.at(p * r), unit(f.dir(p * inv)), c};
            };
            Vertex p = point(a), q = point(b);
            if (ring > 1) draw.tri(lastA, lastB, q);
            if (ring > 0 && ring < bands) draw.tri(lastA, q, p);
            lastA = p;
            lastB = q;
        }
    }
}

void taper(V3 a, V3 b, float r1, float r2, Color c, int segments, bool smooth) {
    V3 axis = unit(b - a);
    V3 u = unit(cross(axis, fabsf(axis.y) > .95f ? X : Y)), v = cross(axis, u);
    V3 m = u;
    for (int i = 1; i <= segments; i++) {
        float angle = tau * i / segments;
        V3 n = u * cosf(angle) + v * sinf(angle);
        V3 p = a + m * r1, q = a + n * r1, r = b + n * r2, s = b + m * r2;
        if (smooth)
            draw.quad({p, m, c}, {q, n, c}, {r, n, c}, {s, m, c});
        else
            face(p, q, r, s, c);
        if (r1 > .001f) draw.tri({a, -axis, c}, {p, -axis, c}, {q, -axis, c});
        if (r2 > .001f) draw.tri({b, axis, c}, {r, axis, c}, {s, axis, c});
        m = n;
    }
}

void arc(V3 p, float inner, float outer, Color c, float start, float end, int n) {
    V3 a = horizontal(start);
    for (int i = 1; i <= n; i++) {
        V3 b = horizontal(lerp(start, end, float(i) / n));
        panel(p + a * inner, p + b * inner, p + b * outer, p + a * outer, c);
        a = b;
    }
}
void disc(V3 p, float radius, Color inner, Color outer, int n) {
    V3 prev = p + X * radius;
    for (int i = 1; i <= n; i++) {
        V3 cur = p + horizontal(tau * i / n) * radius;
        draw.tri(flat(p, inner), flat(prev, outer), flat(cur, outer));
        prev = cur;
    }
}
void halo(V3 p, float radius, Color c) {
    V3 a = camera.right * radius;
    for (int i = 1; i <= 16; i++) {
        float angle = tau * i / 16;
        V3 b = (camera.right * cosf(angle) + camera.up * sinf(angle)) * radius;
        draw.tri(flat(p, c), flat(p + a, alpha(c, 0)), flat(p + b, alpha(c, 0)));
        a = b;
    }
}
void beam(V3 a, V3 b, float width, Color c) {
    V3 side = unit(cross(b - a, camera.eye - a)) * width;
    panel(a + side, b + side, b - side, a - side, c);
}

void prism(Frame f, const V2* points, int count, float depth, Color tint, float bevel) {
    V3 center{};
    for (int i = 0; i < count; i++) center = center + V3{points[i].x, points[i].y, 0};
    center = center * (1.f / count);
    V3 p{points[count - 1].x, points[count - 1].y, 0};
    V3 inner = mix(p, center, bevel);
    V3 z = Z * depth, edge = z * (1 - bevel * 1.43f);
    for (int i = 0; i < count; i++) {
        V3 q{points[i].x, points[i].y, 0}, far = mix(q, center, bevel);
        face(f.at(p - edge), f.at(q - edge), f.at(q + edge), f.at(p + edge), tint);
        for (float side = -1; side <= 1; side += 2) {
            V3 a = f.at(inner + z * side), b = f.at(far + z * side);
            face(a, b, f.at(q + edge * side), f.at(p + edge * side), tint);
            // Slightly crowned surface splits up large flat plates into facets.
            face(a, b, f.at(center + z * (side * 1.09f)), tint);
        }
        p = q;
        inner = far;
    }
}
} // namespace core::mesh
