#pragma once
#include "game.hpp"
#include "geometry.hpp"

namespace core {

enum class Panel { None, Pause, Guide, Options };
// Consecutive ids are used for the fighter, card and move shortcuts.
enum Button {
    None,
    Guide,
    Audio,
    Settings,
    Fullscreen,
    Close,
    Prev,
    Next,
    Play,
    Pause,
    Resume,
    Again,
    Back,
    Throw,
    Ball,
    Fighter0,
    Fighter1,
    Fighter2,
    Fighter3,
    Slot0,
    Slot1,
    Slot2,
    Strike,
    Block,
    Super
};
struct Control {
    int id;
    float x, y, w, h;
    const char* label;
};
struct App {
    Game game;
    float clock = 0, changed = 10, notice = 0;
    int selected = 0, previous = 0, difficulty = 1, wins = 0;
    Panel panel = Panel::None;
    bool muted = false, fullscreen = false, canFullscreen = false;
    Control controls[32];
    int controlCount = 0, hover = 0, pressed = 0;
    V2 pointer{-1, -1}, anchor{};
    bool dragging = false;
    const char* message = "";
    void select(int i);
    void begin(bool rematch);
    void closePanel();
    int activate(int id);
    int hit() const;
    void tip(const char* text);
    bool over(int id) const { return id == hover || id == pressed; }
    bool down(int id) const { return id == pressed; }
    void bind(int id, float x, float y, float w, float h, const char* label);
};
extern App app;

// Packed return values for a single tick. All buffer views are borrowed until
// the next call to frame(); pointer positions are fractions of the viewport.
struct Packet {
    int vertexCount, batchCount, controlCount, sounds, preferences, wins, phase, round, cursor;
};
extern "C" {
void game_init(uint32_t seed, int preferences, int wins);
void window_state(int available, int fullscreen);
int key(int code);
int pointer(int event, float x, float y);
const Packet* frame(float dt, int width, int height);
}

} // namespace core
