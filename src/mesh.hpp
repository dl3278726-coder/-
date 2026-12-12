#pragma once
#include "render.hpp"

// Geometric building blocks shared by the creatures, spheres and platform.
namespace core::mesh {
constexpr Color steel = rgb(0x37465e), carbon = rgb(0x15182a), joint = rgb(0x090f1c);
constexpr Color ivory = rgb(0xffedd0), silver = rgb(0xa2b3cd);
inline Vertex flat(V3 v, Color c) {
    return {v, {}, c};
}
inline void panel(V3 a, V3 b, V3 c, V3 d, Color tint) {
    draw.quad(flat(a, tint), flat(b, tint), flat(c, tint), flat(d, tint));
}
inline V3 faceNormal(V3 a, V3 b, V3 c) {
    V3 n = unit(cross(b - a, c - a));
    return dot(camera.eye - a, n) < 0 ? -n : n;
}
inline void face(V3 a, V3 b, V3 c, V3 d, Color color) {
    auto n = faceNormal(a, b, c);
    draw.quad({a, n, color}, {b, n, color}, {c, n, color}, {d, n, color});
}
inline void face(V3 a, V3 b, V3 c, Color color) {
    auto n = faceNormal(a, b, c);
    draw.tri({a, n, color}, {b, n, color}, {c, n, color});
}
void oval(Frame f, V3 r, Color c, int n = 10, int bands = 7);
void taper(V3 a, V3 b, float r1, float r2, Color c, int segments = 9, bool smooth = false);
void arc(V3 center, float inner, float outer, Color c, float start = 0, float end = tau, int n = 64);
void disc(V3 center, float radius, Color inner, Color outer, int n = 28);
void halo(V3 center, float radius, Color c);
void beam(V3 a, V3 b, float width, Color c);
void prism(Frame f, const V2* points, int count, float depth, Color tint, float bevel);

// Extrusion of a convex contour in a part's local XY plane. `depth` is half-width.
template <int N> void plate(Frame f, const V2 (&points)[N], float depth, Color tint, float bevel = .19f) {
    prism(f, points, N, depth, tint, bevel);
}
} // namespace core::mesh
