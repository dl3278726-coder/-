#pragma once
#include "geometry.hpp"

namespace core {

struct Palette {
    Color base, dark, trim, light, glow;
};
inline constexpr Palette colors[] = {
    {rgb(0xec2423), rgb(0x830f21), rgb(0xffbb47), rgb(0xfff8a4), rgb(0xff651c)},
    {rgb(0x2377f4), rgb(0x183890), rgb(0xe6fcff), rgb(0xdaffff), rgb(0x2ee3ff)},
    {rgb(0x08ac6c), rgb(0x045746), rgb(0xffc43a), rgb(0xeeff8b), rgb(0x83f843)},
    {rgb(0x9942ed), rgb(0x4b1a83), rgb(0xfad277), rgb(0xffecb3), rgb(0xdc65ff)},
};

// A frame is submitted as a short sequence of triangle batches. For the 2D
// batches pos is in clip space and normal.xy stores the texture coordinates.
enum Layer { Additive = -3, Transparent = -2, Solid = -1, Atlas = 0, Portrait = 1, Stadium = 5 };
struct Vertex {
    V3 pos, normal;
    Color color;
};
struct Batch {
    int layer, first, count;
};
static_assert(sizeof(Vertex) == 28 && sizeof(Batch) == 12);
constexpr int vertexCapacity = 240000, batchCapacity = 96;
struct DrawList {
    Vertex vertices[vertexCapacity];
    Batch batches[batchCapacity];
    int size, count;
    bool overflow;
    void reset() {
        size = count = 0;
        overflow = false;
    }
    void layer(int id) {
        if (count && batches[count - 1].layer == id) return;
        if (count >= batchCapacity) {
            overflow = true;
            return;
        }
        batches[count++] = {id, size, 0};
    }
    void tri(Vertex a, Vertex b, Vertex c) {
        if (size + 3 > vertexCapacity || !count) {
            overflow = true;
            return;
        }
        vertices[size] = a;
        vertices[size + 1] = b;
        vertices[size + 2] = c;
        size += 3;
        batches[count - 1].count += 3;
    }
    void quad(Vertex a, Vertex b, Vertex c, Vertex d) {
        tri(a, b, c);
        tri(a, c, d);
    }
};

struct Camera {
    float matrix[16];
    V3 eye, right, up;
    void aim(V3 from, V3 target, float fov, float yOffset, float aspect);
    V2 project(V3 p) const;
};

struct Screen {
    float w = 1600, h = 900;
    bool portrait = false;
    void resize(int width, int height);
    V3 ndc(float x, float y) const { return {2 * x / w - 1, 1 - 2 * y / h, 0}; }
};
extern Screen screen;
extern DrawList draw;
extern Camera camera;

void drawArena();
void drawBeast(Frame root, int index, float unfold, float time, float strike, float block, float flash);
void drawBall(Frame root, int index, float open);
void drawInterface();
} // namespace core
