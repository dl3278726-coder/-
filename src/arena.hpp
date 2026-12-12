#pragma once
#include "app.hpp"

namespace core {
constexpr Color cardColors[] = {rgb(0x32ccff), rgb(0xff712d), rgb(0xc377ff)};
constexpr float ballRadius = .77f;
inline V3 gateCenter(int slot) {
    return {(slot - 1) * 3.24f, .10f, 0};
}
inline V3 startCenter(int side) {
    return {0, 0, side ? -4.98f : 4.98f};
}
inline float teamSign(int side) {
    return side ? -1.f : 1.f;
}
inline V3 destination(const Fighter& f, int side) {
    V3 base = gateCenter(f.slot);
    bool miss = f.hit == Hit::Miss;
    return {base.x + f.offset * .62f, miss ? 0.f : base.y, (miss ? 2.68f : 1.04f) * teamSign(side)};
}
} // namespace core
