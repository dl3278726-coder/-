#pragma once
#include <math.h>
#include <stdint.h>

namespace core {

constexpr float pi = 3.14159265f, tau = pi * 2;
inline float minf(float a, float b) {
    return a < b ? a : b;
}
inline float maxf(float a, float b) {
    return a > b ? a : b;
}
inline float clamp(float t, float a = 0, float b = 1) {
    return minf(b, maxf(a, t));
}
inline float lerp(float a, float b, float t) {
    return a + t * (b - a);
}
inline float smooth(float t) {
    t = clamp(t);
    return t * t * (3 - 2 * t);
}
inline float ease(float a, float b, float t) {
    return smooth((t - a) / (b - a));
}
inline float fract(float t) {
    return t - floorf(t);
}

struct V2 {
    float x, y;
};
struct V3 {
    float x, y, z;
    constexpr V3 operator+(V3 p) const { return {x + p.x, y + p.y, z + p.z}; }
    constexpr V3 operator-(V3 p) const { return {x - p.x, y - p.y, z - p.z}; }
    constexpr V3 operator-() const { return {-x, -y, -z}; }
    constexpr V3 operator*(float s) const { return {x * s, y * s, z * s}; }
    constexpr V3 operator*(V3 p) const { return {x * p.x, y * p.y, z * p.z}; }
};
constexpr V3 X{1, 0, 0}, Y{0, 1, 0}, Z{0, 0, 1};
inline V3 mix(V3 a, V3 b, float t) {
    return a + (b - a) * t;
}
inline float dot(V3 a, V3 b) {
    return a.x * b.x + a.y * b.y + a.z * b.z;
}
inline V3 cross(V3 a, V3 b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
inline float length(V3 a) {
    return sqrtf(dot(a, a));
}
inline V3 unit(V3 a) {
    return a * (1.f / maxf(length(a), .000001f));
}
inline V3 horizontal(float a) {
    return {cosf(a), 0, sinf(a)};
}

// Local coordinate frames let articulated parts follow the same animation tree.
struct Frame {
    V3 origin{}, x = X, y = Y, z = Z;
    V3 dir(V3 v) const { return x * v.x + y * v.y + z * v.z; }
    V3 at(V3 v) const { return origin + dir(v); }
    Frame shift(V3 v) const { return {at(v), x, y, z}; }
    Frame scale(float s) const { return {origin, x * s, y * s, z * s}; }
    Frame rotX(float a) const {
        float c = cosf(a), s = sinf(a);
        return {origin, x, y * c + z * s, z * c - y * s};
    }
    Frame rotY(float a) const {
        float c = cosf(a), s = sinf(a);
        return {origin, x * c - z * s, y, z * c + x * s};
    }
    Frame rotZ(float a) const {
        float c = cosf(a), s = sinf(a);
        return {origin, x * c + y * s, y * c - x * s, z};
    }
};

using Color = uint32_t; // 0xAARRGGBB; the shader swizzles the little-endian bytes.
constexpr Color rgb(uint32_t hex) {
    return 0xff000000u | hex;
}
constexpr Color white = rgb(0xffffff), black = rgb(0);
inline Color alpha(Color c, float a) {
    return (c & 0xffffffu) | uint32_t(clamp(a) * 255 + .5f) << 24;
}
inline Color blend(Color a, Color b, float t) {
    t = clamp(t);
    Color c = 0;
    for (int i = 0; i < 32; i += 8) c |= uint32_t(lerp((a >> i) & 255, (b >> i) & 255, t) + .5f) << i;
    return c;
}

} // namespace core
