#include "app.hpp"
#include "render.hpp"

namespace core {
App app;
Screen screen;
DrawList draw;
Camera camera;

void Screen::resize(int width, int height) {
    float aspect = maxf(width, 1) / maxf(height, 1);
    portrait = aspect < 1.12f;
    if (portrait) {
        w = maxf(720, 1040 * aspect);
        h = w / aspect;
    } else {
        h = maxf(900, 1340 / aspect);
        w = h * aspect;
    }
}

void Camera::aim(V3 from, V3 target, float fov, float yOffset, float aspect) {
    eye = from;
    V3 dir = unit(target - from);
    right = unit(cross(dir, Y));
    up = cross(right, dir);
    float f = 1 / tanf(.5f * fov);
    V3 a = right * (f / aspect), b = up * f + dir * yOffset;
    constexpr float nearPlane = .2f, farPlane = 80;
    float scale = (farPlane + nearPlane) / (farPlane - nearPlane);
    V3 c = dir * scale;
    // Column-major world-to-clip matrix. Offset leaves space for the HUD.
    matrix[0] = a.x;
    matrix[4] = a.y;
    matrix[8] = a.z;
    matrix[12] = -dot(a, from);
    matrix[1] = b.x;
    matrix[5] = b.y;
    matrix[9] = b.z;
    matrix[13] = -dot(b, from);
    matrix[2] = c.x;
    matrix[6] = c.y;
    matrix[10] = c.z;
    matrix[14] = -dot(c, from) - 2 * nearPlane * farPlane / (farPlane - nearPlane);
    matrix[3] = dir.x;
    matrix[7] = dir.y;
    matrix[11] = dir.z;
    matrix[15] = -dot(dir, from);
}

V2 Camera::project(V3 p) const {
    auto coord = [&](int row) {
        return matrix[row] * p.x + matrix[row + 4] * p.y + matrix[row + 8] * p.z + matrix[row + 12];
    };
    float w = coord(3);
    return {(.5f + .5f * coord(0) / w) * screen.w, (.5f - .5f * coord(1) / w) * screen.h};
}

void App::select(int i) {
    if (i == selected) return;
    previous = selected;
    selected = i;
    changed = 0;
    game.cue(Switch);
}

void App::begin(bool rematch) {
    panel = Panel::None;
    int opponent = rematch ? game.f[1].kind : (selected + 1 + game.random(3)) % 4;
    game.start(selected, opponent, difficulty);
    notice = 0;
    game.cue(Switch);
}

void App::tip(const char* text) {
    message = text;
    notice = 1.7f;
}

void App::closePanel() {
    if ((panel == Panel::Guide || panel == Panel::Options) && game.phase != Phase::Menu)
        panel = Panel::Pause;
    else
        panel = Panel::None;
}

// A nonzero return requests an OS operation in the original gesture callback.
int App::activate(int id) {
    if (id == None || id == Ball) return 0;
    if (id == Fullscreen) return 1;
    if (id >= Fighter0 && id <= Fighter3)
        select(id - Fighter0);
    else if (id >= Slot0 && id <= Slot2)
        game.point(id - Slot0);
    else if (id >= Strike && id <= Super) {
        if (!game.decide(Move(id - Strike))) {
            tip("Для особого приёма нужно 2 заряда");
            game.cue(Click);
        } else
            notice = 0;
    } else if (id == Throw) {
        notice = 0;
        game.launch();
    } else if (id == Play || id == Again)
        begin(id == Again);
    else {
        game.cue(Click);
        switch (id) {
            case Audio: muted = !muted; break;
            case Guide: panel = Panel::Guide; break;
            case Settings: panel = Panel::Options; break;
            case Pause: panel = Panel::Pause; break;
            case Close:
            case Resume: closePanel(); break;
            case Back:
                game.phase = Phase::Menu;
                panel = Panel::None;
                notice = 0;
                break;
            case Prev:
            case Next: difficulty = (difficulty + (id == Prev ? 2 : 1)) % 3; break;
            default: break;
        }
    }
    return 0;
}

void App::bind(int id, float x, float y, float w, float h, const char* label) {
    if (controlCount < 32)
        controls[controlCount++] = {id, x / screen.w, y / screen.h, w / screen.w, h / screen.h, label};
}

int App::hit() const {
    for (int i = controlCount - 1; i >= 0; i--) {
        auto& c = controls[i];
        if (pointer.x >= c.x && pointer.x <= c.x + c.w && pointer.y >= c.y && pointer.y <= c.y + c.h)
            return c.id;
    }
    return None;
}

static int handleKey(int code) {
    auto& g = app.game;
    bool playing = g.phase != Phase::Finish && g.phase != Phase::Menu;
    if (code == 0) { // a lost window focus cancels a drag and pauses a live duel
        app.pressed = None;
        app.dragging = false;
        if (playing && app.panel == Panel::None) app.panel = Panel::Pause;
        return 0;
    }
    if (code == 'M') return app.activate(Audio);
    if (code == 'F' && app.canFullscreen) return app.activate(Fullscreen);
    if (code == 27 || code == 'P') {
        if (app.panel != Panel::None) return app.activate(Close);
        if (playing) return app.activate(Pause);
        if (g.phase == Phase::Finish) return app.activate(Back);
        return 0;
    }
    int arrow = code == 37 || code == 'A' ? -1 : code == 39 || code == 'D' ? 1 : 0;
    bool ok = code == 32 || code == 13;
    if (app.panel != Panel::None) {
        if (app.panel == Panel::Options && arrow && !playing) return app.activate(arrow < 0 ? Prev : Next);
        if (ok || code == 'H') return app.activate(Close);
        return 0;
    }
    if (code == 'H' && g.phase != Phase::Finish) return app.activate(Guide);
    int n = code - '1';
    switch (g.phase) {
        case Phase::Menu:
            if (arrow) app.select((app.selected + 4 + arrow) % 4);
            if (n >= 0 && n < 4) app.select(n);
            if (ok) app.begin(false);
            break;
        case Phase::Aim:
            if (arrow) g.point((g.f[0].slot + 3 + arrow) % 3);
            if (n >= 0 && n < 3) g.point(n);
            if (ok) return app.activate(Throw);
            break;
        case Phase::Choose:
            if (n >= 0 && n < 3) return app.activate(Strike + n);
            if (ok) return app.activate(Strike);
            break;
        case Phase::Finish:
            if (ok) app.begin(true);
            break;
        default: break;
    }
    return 0;
}

// The small C ABI below is shared by the ctypes and WebAssembly hosts.
#ifdef __wasm__
#define EXPORT(name) extern "C" __attribute__((export_name(#name)))
#elif defined(_WIN32)
#define EXPORT(name) extern "C" __declspec(dllexport)
#else
#define EXPORT(name) extern "C"
#endif

EXPORT(game_init) void game_init(uint32_t seed, int preferences, int wins) {
    app = App{};
    app.game.seed = seed ? seed : 1;
    app.selected = preferences & 3;
    app.difficulty = ((preferences >> 2) & 3) % 3;
    app.muted = (preferences & 16) != 0;
    app.wins = wins;
}

EXPORT(window_state) void window_state(int available, int fullscreen) {
    app.canFullscreen = available;
    app.fullscreen = fullscreen;
}

EXPORT(key) int key(int code) {
    return handleKey(code);
}

EXPORT(pointer) int pointer(int event, float x, float y) {
    app.pointer = {x, y};
    app.hover = app.hit();
    if (event == 1) {
        app.pressed = app.hover;
        app.anchor = app.pointer;
    } else if (event == 0 && app.pressed == Ball && app.panel == Panel::None) {
        V2 d = {(x - app.anchor.x) * screen.w, (y - app.anchor.y) * screen.h};
        app.dragging = d.y < -24;
        if (app.dragging) {
            float slope = d.x / -d.y;
            app.game.point(slope < -.28f ? 0 : slope > .28f ? 2 : 1);
        }
    } else if (event == 2 || event == 3) {
        int target = app.dragging ? int(Throw) : app.pressed == app.hover ? app.pressed : int(None);
        app.pressed = None;
        app.dragging = false;
        if (event == 2 && app.panel == Panel::None && target == Ball) app.tip("Потяни шар к карте и отпусти");
        if (event == 2 && (target != Throw || app.panel == Panel::None)) return app.activate(target);
    }
    return 0;
}

EXPORT(vertices) const Vertex* vertices() {
    return draw.vertices;
}
EXPORT(batches) const Batch* batches() {
    return draw.batches;
}
EXPORT(view) const float* view() {
    return camera.matrix;
}
EXPORT(controls) const Control* controls() {
    return app.controls;
}

EXPORT(frame) const Packet* frame(float dt, int width, int height) {
    static Packet packet;
    dt = clamp(dt, 0, .10f);
    screen.resize(width, height);
    app.clock += dt;
    app.changed += dt;
    app.notice = maxf(0, app.notice - dt);
    auto& game = app.game;
    Phase previous = game.phase;
    if (app.panel == Panel::None) game.advance(dt);
    if (game.phase == Phase::Finish && previous != Phase::Finish && game.outcome() > 0) ++app.wins;
    app.controlCount = 0;
    draw.reset();
    drawInterface();
    app.hover = app.hit();
    int prefs = app.selected | (app.difficulty << 2) | (app.muted ? 16 : 0);
    packet = {draw.size,
              draw.overflow ? -1 : draw.count,
              app.controlCount,
              app.muted ? 0 : game.sounds,
              prefs,
              app.wins,
              int(game.phase),
              game.round,
              app.dragging        ? 3
              : app.hover == Ball ? 2
              : app.hover         ? 1
                                  : 0};
    game.sounds = 0;
    return &packet;
}
} // namespace core
