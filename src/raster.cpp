// Browser fallback for systems that deny WebGL contexts (e.g. remote desktops).
// It consumes the same transformed models and depth-tested batches as OpenGL.
#ifdef __wasm__
#include "render.hpp"
#include <string.h>

namespace core {
namespace {
constexpr int maxPixels = 1600 * 900;
Color pixels[maxPixels];
float depth[maxPixels];

// The canvas ImageData format is little-endian RGBA, unlike the input colours.
Color shade(const Vertex& v) {
    auto c = v.color;
    auto n = v.normal;
    if (n.y > 1.5f) return dot(v.pos, v.pos) < 1 ? 0xff794928 : 0xff2e170b;
    if (dot(n, n) < .01f) return (c & 0xff00ff00) | ((c & 255) << 16) | ((c >> 16) & 255);
    V3 view = unit(camera.eye - v.pos);
    constexpr V3 light = {.507f, .792f, -.341f};
    float nl = dot(n, light), nv = clamp(dot(n, view));
    float sun = ease(-.10f, .07f, nl) * .24f + maxf(nl, 0) * .52f;
    float rim = 1 - nv;
    rim = rim * rim * rim * .64f;
    float spec = clamp(dot(n, unit(view + light)));
    spec *= spec;
    spec *= spec;
    spec *= spec;
    spec *= spec;
    spec *= spec;
    V3 tint = {float((c >> 16) & 255), float((c >> 8) & 255), float(c & 255)};
    V3 lit = tint * (V3{.375f, .423f, .547f} + V3{1.12f, 1.03f, .89f} * sun);
    lit = lit + V3{79, 168, 255} * rim + V3{215, 196, 148} * spec;
    lit = lit * lerp(.69f, 1, ease(.04f, .7f, v.pos.y));
    return (c & 0xff000000u) | Color(minf(lit.x, 255)) | Color(minf(lit.y, 255)) << 8 |
           Color(minf(lit.z, 255)) << 16;
}

inline Color interpolate(Color a, Color b, unsigned t) {
    constexpr unsigned mask = 0xff00ff;
    unsigned rb = ((a & mask) * (256 - t) + (b & mask) * t) >> 8;
    unsigned ga = ((a >> 8 & mask) * (256 - t) + (b >> 8 & mask) * t);
    return (rb & mask) | (ga & ~mask);
}

struct Point {
    float x, y, z;
    Color c;
};
Point project(const Vertex& v, int w, int h) {
    auto coord = [&](int i) {
        const float* m = camera.matrix + i;
        return m[0] * v.pos.x + m[4] * v.pos.y + m[8] * v.pos.z + m[12];
    };
    float z = 1.f / maxf(coord(3), .01f);
    return {(.5f + .5f * coord(0) * z) * w, (.5f - .5f * coord(1) * z) * h, z, shade(v)};
}
void exchange(Point& a, Point& b) {
    Point temp = a;
    a = b;
    b = temp;
}
Point along(Point a, Point b, float y) {
    float t = clamp((y - a.y) / (b.y - a.y));
    return {lerp(a.x, b.x, t), y, lerp(a.z, b.z, t), interpolate(a.c, b.c, unsigned(t * 256))};
}

void triangle(Point a, Point b, Point c, int w, int h, int layer) {
    if (a.y > b.y) exchange(a, b);
    if (b.y > c.y) exchange(b, c);
    if (a.y > b.y) exchange(a, b);
    const int last = int(minf(h, ceilf(c.y - .5f)));
    for (int y = int(maxf(0, ceilf(a.y - .5f))); y < last; y++) {
        Point left = along(a, c, y + .5f);
        Point right = y + .5f < b.y ? along(a, b, y + .5f) : along(b, c, y + .5f);
        if (left.x > right.x) exchange(left, right);
        int lo = int(maxf(0, ceilf(left.x - .5f))), hi = int(minf(w, ceilf(right.x - .5f)));
        if (lo >= hi) continue;
        float inv = 1 / (right.x - left.x), dz = (right.z - left.z) * inv;
        float z = left.z + (lo + .5f - left.x) * dz;
        for (int x = lo; x < hi; x++, z += dz) {
            int idx = y * w + x;
            if (z < depth[idx] - .000001f) continue;
            unsigned t = unsigned((x + .5f - left.x) * inv * 256);
            Color src = interpolate(left.c, right.c, t);
            Color& dst = pixels[idx];
            if (layer == Solid) {
                depth[idx] = z;
                dst = src;
            } else if (!depth[idx]) {
                // Pixels beyond the deck will be composited over the sky by Canvas.
                if ((src >> 24) > (dst >> 24)) dst = src;
            } else if (layer == Transparent)
                dst = interpolate(dst, src | 0xff000000u, src >> 24);
            else {
                unsigned alpha = src >> 24;
                auto add = [&](int shift) {
                    auto value = ((dst >> shift) & 255) + ((((src >> shift) & 255) * alpha) >> 8);
                    return (value > 255 ? 255u : value) << shift;
                };
                dst = 0xff000000u | add(0) | add(8) | add(16);
            }
        }
    }
}
} // namespace

extern "C" __attribute__((export_name("raster"))) const Color* raster(int w, int h) {
    if (w <= 0 || h <= 0 || w > maxPixels / h) return nullptr;
    memset(pixels, 0, w * h * sizeof(Color));
    memset(depth, 0, w * h * sizeof(float));
    for (int i = 0; i < draw.count; i++) {
        Batch b = draw.batches[i];
        if (b.layer >= 0) continue;
        for (int k = b.first; k < b.first + b.count; k += 3) {
            auto* v = draw.vertices + k;
            triangle(project(v[0], w, h), project(v[1], w, h), project(v[2], w, h), w, h, b.layer);
        }
    }
    return pixels;
}
} // namespace core
#endif
