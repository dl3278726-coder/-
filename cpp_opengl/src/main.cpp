// ИСИПИ · Протокол Удержания — OpenGL 3.3 клиент «ЗАЛ СДЕРЖИВАНИЯ» (3D-витрина)
//
// Атмосферный атракт/витрина по мотивам игры: камера SCP-зоны, орбитирующие
// карты сдержанных аномалий, тревожная подсветка, импульсы содержания.
//
//   [←]/[→]  выбор карты        [SPACE]  импульс содержания
//   [1][2][3] уровень угрозы    [F]      полноэкранный режим
//   [ESC]     выход
//
// Сборка: см. CMakeLists.txt / build.sh. Требуется OpenGL 3.3 + GLFW 3.
#include <glad/glad.h>
#include <GLFW/glfw3.h>

#define STB_IMAGE_IMPLEMENTATION
#include "stb_image.h"

#include "math3d.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <algorithm>
#include <random>

using namespace gl3;

// ---------------------------------------------------------------- шейдеры
static std::string readFile(const char* path) {
    std::ifstream f(path, std::ios::binary);
    if (!f) {
        std::fprintf(stderr, "[GL] не могу прочитать файл: %s\n", path);
        std::exit(2);
    }
    std::ostringstream ss;
    ss << f.rdbuf();
    return ss.str();
}

static GLuint compileStage(GLenum stage, const std::string& src, const char* name) {
    GLuint sh = glCreateShader(stage);
    const char* cstr = src.c_str();
    glShaderSource(sh, 1, &cstr, nullptr);
    glCompileShader(sh);
    GLint ok = 0;
    glGetShaderiv(sh, GL_COMPILE_STATUS, &ok);
    if (!ok) {
        char log[4096];
        glGetShaderInfoLog(sh, sizeof log, nullptr, log);
        std::fprintf(stderr, "[GL] ошибка компиляции %s:\n%s\n", name, log);
        std::exit(3);
    }
    return sh;
}

struct Program {
    GLuint id = 0;
    GLuint get(const char* uniform) const {
        return static_cast<GLuint>(glGetUniformLocation(id, uniform));
    }
};

static Program loadProgram(const char* vsPath, const char* fsPath) {
    Program p;
    GLuint vs = compileStage(GL_VERTEX_SHADER, readFile(vsPath), vsPath);
    GLuint fs = compileStage(GL_FRAGMENT_SHADER, readFile(fsPath), fsPath);
    p.id = glCreateProgram();
    glAttachShader(p.id, vs);
    glAttachShader(p.id, fs);
    glLinkProgram(p.id);
    GLint ok = 0;
    glGetProgramiv(p.id, GL_LINK_STATUS, &ok);
    if (!ok) {
        char log[4096];
        glGetProgramInfoLog(p.id, sizeof log, nullptr, log);
        std::fprintf(stderr, "[GL] ошибка линковки %s + %s:\n%s\n", vsPath, fsPath, log);
        std::exit(4);
    }
    glDeleteShader(vs);
    glDeleteShader(fs);
    return p;
}

// ---------------------------------------------------------------- текстуры
static GLuint findTexture(const char* const* candidates) {
    for (const char* const* c = candidates; *c; ++c) {
        if (FILE* f = std::fopen(*c, "rb")) {
            std::fclose(f);
            int w, h, ch;
            stbi_set_flip_vertically_on_load(1);
            unsigned char* px = stbi_load(*c, &w, &h, &ch, 0);
            if (!px) {
                std::fprintf(stderr, "[GL] stb не смог прочитать %s\n", *c);
                continue;
            }
            GLuint tex = 0;
            glGenTextures(1, &tex);
            glBindTexture(GL_TEXTURE_2D, tex);
            GLenum fmt = (ch == 4) ? GL_RGBA : (ch == 3 ? GL_RGB : GL_RED);
            glTexImage2D(GL_TEXTURE_2D, 0, static_cast<GLint>(fmt), w, h, 0, fmt, GL_UNSIGNED_BYTE, px);
            glGenerateMipmap(GL_TEXTURE_2D);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
            stbi_image_free(px);
            std::fprintf(stderr, "[GL] текстура %s (%dx%d, %d ch)\n", *c, w, h, ch);
            return tex;
        }
    }
    std::fprintf(stderr, "[GL] ВНИМАНИЕ: текстура не найдена, использую заглушку\n");
    // 1x1 пурпурная заглушка — сразу видно проблему
    unsigned char px[4] = {200, 30, 200, 255};
    GLuint tex = 0;
    glGenTextures(1, &tex);
    glBindTexture(GL_TEXTURE_2D, tex);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, 1, 1, 0, GL_RGBA, GL_UNSIGNED_BYTE, px);
    return tex;
}

static GLuint makeGlowTexture() {
    const int S = 64;
    std::vector<unsigned char> px(S * S * 4);
    for (int y = 0; y < S; ++y) {
        for (int x = 0; x < S; ++x) {
            float dx = (x + 0.5f) / S * 2.0f - 1.0f;
            float dy = (y + 0.5f) / S * 2.0f - 1.0f;
            float r = std::sqrt(dx * dx + dy * dy);
            float a = std::pow(std::max(0.0f, 1.0f - r), 2.6f);
            px[(y * S + x) * 4 + 0] = 255;
            px[(y * S + x) * 4 + 1] = 244;
            px[(y * S + x) * 4 + 2] = 214;
            px[(y * S + x) * 4 + 3] = static_cast<unsigned char>(a * 255.0f);
        }
    }
    GLuint tex = 0;
    glGenTextures(1, &tex);
    glBindTexture(GL_TEXTURE_2D, tex);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, S, S, 0, GL_RGBA, GL_UNSIGNED_BYTE, px.data());
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    return tex;
}

// ---------------------------------------------------------------- частицы
struct Particle {
    Vec3 pos;
    Vec3 vel;
    float life;      // 1 → 0
    float maxLife;
    float size;
};

static constexpr size_t kMaxParticles = 320;
static Particle g_particles[kMaxParticles];
static size_t g_particleCount = 0;
static std::mt19937 g_rng{12345};

static void emitParticle(const Vec3& origin, const Vec3& vel, float size, float life) {
    if (g_particleCount >= kMaxParticles) return;
    g_particles[g_particleCount++] = {origin, vel, 1.0f, life, size};
}

static void burstPulse(const Vec3& origin, int count, float speed) {
    std::uniform_real_distribution<float> dir(-1.0f, 1.0f);
    std::uniform_real_distribution<float> spd(speed * 0.35f, speed);
    std::uniform_real_distribution<float> siz(0.05f, 0.22f);
    for (int i = 0; i < count; ++i) {
        Vec3 v{dir(g_rng), dir(g_rng) * 0.7f + 0.45f, dir(g_rng)};
        v = v.normalized() * spd(g_rng);
        emitParticle(origin, v, siz(g_rng), 1.4f + dir(g_rng) * 0.4f);
    }
}

static void spawnAmbientEmbers(int n, float threat) {
    (void)threat;
    std::uniform_real_distribution<float> rx(-6.0f, 6.0f);
    std::uniform_real_distribution<float> rz(-4.0f, 4.0f);
    std::uniform_real_distribution<float> vy(0.25f, 0.7f);
    std::uniform_real_distribution<float> siz(0.03f, 0.09f);
    for (int i = 0; i < n; ++i) {
        Vec3 p{rx(g_rng), -0.75f, rz(g_rng)};
        Vec3 v{0.0f, vy(g_rng), 0.0f};
        emitParticle(p, v, siz(g_rng), 3.2f);
    }
}

static void updateParticles(float dt) {
    for (size_t i = 0; i < g_particleCount;) {
        Particle& p = g_particles[i];
        p.life -= dt / p.maxLife;
        if (p.life <= 0.0f) {
            p = g_particles[--g_particleCount];
            continue;
        }
        p.vel.y -= 1.15f * dt;          // гравитация искр
        p.vel = p.vel * (1.0f - 0.35f * dt); // сопротивление воздуха
        p.pos = p.pos + p.vel * dt;
        if (p.pos.y < -0.78f) { p.pos.y = -0.78f; p.vel.y = std::fabs(p.vel.y) * 0.35f; }
        ++i;
    }
}

// ---------------------------------------------------------------- состояние сцены
struct ThreatLevel {
    float r, g, b;
    const char* label;
};
static const ThreatLevel kThreats[3] = {
    {0.24f, 0.78f, 0.72f, "УГРОЗА 1 · НАБЛЮДЕНИЕ"},
    {0.95f, 0.72f, 0.18f, "УГРОЗА 2 · ТРЕВОГА"},
    {0.90f, 0.24f, 0.16f, "УГРОЗА 3 · ПРОРЫВ"},
};
static int g_threat = 1;          // 0..2 (по умолчанию «ТРЕВОГА»)
static int g_selected = 0;        // индекс выбранной карты
static constexpr int kCardCount = 10;

struct GlState {
    GLFWwindow* window = nullptr;
    int fbWidth = 1280, fbHeight = 720;
};
static GlState g_gl;

static void onKey(GLFWwindow* win, int key, int, int action, int) {
    if (action != GLFW_PRESS) return;
    switch (key) {
        case GLFW_KEY_ESCAPE: glfwSetWindowShouldClose(win, GLFW_TRUE); break;
        case GLFW_KEY_LEFT:   g_selected = (g_selected + kCardCount - 1) % kCardCount; break;
        case GLFW_KEY_RIGHT:  g_selected = (g_selected + 1) % kCardCount; break;
        case GLFW_KEY_SPACE:  burstPulse({0.0f, 1.1f, -0.6f}, 130, 4.6f); break;
        case GLFW_KEY_1:      g_threat = 0; break;
        case GLFW_KEY_2:      g_threat = 1; break;
        case GLFW_KEY_3:      g_threat = 2; break;
        case GLFW_KEY_F: {
            static bool full = false;
            full = !full;
            if (full) {
                const GLFWvidmode* mode = glfwGetVideoMode(glfwGetPrimaryMonitor());
                glfwSetWindowMonitor(win, glfwGetPrimaryMonitor(), 0, 0, mode->width, mode->height, mode->refreshRate);
            } else {
                glfwSetWindowMonitor(win, nullptr, 80, 80, 1280, 720, 0);
            }
            break;
        }
        default: break;
    }
}

static void onFramebufferSize(GLFWwindow*, int w, int h) {
    g_gl.fbWidth = w;
    g_gl.fbHeight = h;
    glViewport(0, 0, w, h);
}

// ---------------------------------------------------------------- main
int main(int argc, char** argv) {
    const char* titleTexPaths[] = {
        (argc > 1) ? argv[1] : nullptr,
        "cpp_opengl/assets/title.png",
        "assets/title.png",
        "../cpp_opengl/assets/title.png",
        nullptr
    };
    const char* floorTexPaths[] = {
        (argc > 2) ? argv[2] : nullptr,
        "cpp_opengl/assets/floor_tile.png",
        "assets/floor_tile.png",
        "../cpp_opengl/assets/floor_tile.png",
        nullptr
    };
    const char* cardTexPaths[] = {
        (argc > 3) ? argv[3] : nullptr,
        "assets/art/card_back.jpg",
        "../assets/art/card_back.jpg",
        "cpp_opengl/../assets/art/card_back.jpg",
        nullptr
    };
    const char* shaderDirs[] = {
        (argc > 4) ? argv[4] : nullptr,
        "cpp_opengl/shaders/",
        "shaders/",
        "../cpp_opengl/shaders/",
        nullptr
    };

    // --- GLFW init ---
    glfwSetErrorCallback([](int code, const char* desc) {
        std::fprintf(stderr, "[glfw] %d: %s\n", code, desc);
    });
    if (!glfwInit()) {
        std::fprintf(stderr, "[GL] GLFW не инициализировался. Установите glfw3 (см. README).\n");
        return 1;
    }
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 3);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 3);
    glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE);
    glfwWindowHint(GLFW_SAMPLES, 4);
    g_gl.window = glfwCreateWindow(1280, 720, "ИСИПИ · Зал Сдерживания — OpenGL 3.3", nullptr, nullptr);
    if (!g_gl.window) {
        std::fprintf(stderr, "[GL] Окно не создано (нужен GPU/драйвер с OpenGL 3.3).\n");
        glfwTerminate();
        return 1;
    }
    glfwMakeContextCurrent(g_gl.window);
    glfwSwapInterval(1);

    // --- GLAD ---
    if (!gladLoadGLLoader(reinterpret_cast<GLADloadproc>(glfwGetProcAddress))) {
        std::fprintf(stderr, "[GL] GLAD не загрузил указатели OpenGL.\n");
        return 1;
    }
    std::fprintf(stderr, "[GL] Открытый GL: %s | %s\n", glGetString(GL_VERSION), glGetString(GL_RENDERER));

    glfwSetKeyCallback(g_gl.window, onKey);
    glfwSetFramebufferSizeCallback(g_gl.window, onFramebufferSize);
    glfwGetFramebufferSize(g_gl.window, &g_gl.fbWidth, &g_gl.fbHeight);
    glViewport(0, 0, g_gl.fbWidth, g_gl.fbHeight);

    glEnable(GL_MULTISAMPLE);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LESS);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);

    // --- программы ---
    const char* sd = nullptr;
    for (const char* const* d = shaderDirs; *d; ++d) {
        if (!*d) continue;
        std::string probe = std::string(*d) + "bg.frag";
        if (FILE* f = std::fopen(probe.c_str(), "rb")) { std::fclose(f); sd = *d; break; }
    }
    if (!sd) {
        std::fprintf(stderr, "[GL] каталог шейдеров не найден\n");
        return 2;
    }
    std::string sdp = sd;
    Program progFullscreen = loadProgram((sdp + "fullscreen.vert").c_str(), (sdp + "bg.frag").c_str());
    Program progFloor      = loadProgram((sdp + "floor.vert").c_str(),     (sdp + "floor.frag").c_str());
    Program progQuad       = loadProgram((sdp + "quad.vert").c_str(),      (sdp + "quad.frag").c_str());
    Program progParticle   = loadProgram((sdp + "particle.vert").c_str(),  (sdp + "particle.frag").c_str());

    // --- текстуры ---
    GLuint texTitle = findTexture(titleTexPaths);
    GLuint texFloor = findTexture(floorTexPaths);
    GLuint texCard  = findTexture(cardTexPaths);
    GLuint texGlow  = makeGlowTexture();

    // --- VBO: единичный квад (позиция + UV) ---
    const float quadVerts[] = {
        -0.5f, -0.5f, 0.0f, 0.0f,
         0.5f, -0.5f, 1.0f, 0.0f,
         0.5f,  0.5f, 1.0f, 1.0f,
        -0.5f, -0.5f, 0.0f, 0.0f,
         0.5f,  0.5f, 1.0f, 1.0f,
        -0.5f,  0.5f, 0.0f, 1.0f,
    };
    GLuint quadVao = 0, quadVbo = 0;
    glGenVertexArrays(1, &quadVao);
    glGenBuffers(1, &quadVbo);
    glBindVertexArray(quadVao);
    glBindBuffer(GL_ARRAY_BUFFER, quadVbo);
    glBufferData(GL_ARRAY_BUFFER, sizeof quadVerts, quadVerts, GL_STATIC_DRAW);
    glEnableVertexAttribArray(0);
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 4 * sizeof(float), reinterpret_cast<void*>(0));
    glEnableVertexAttribArray(1);
    glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 4 * sizeof(float), reinterpret_cast<void*>(2 * sizeof(float)));
    glBindVertexArray(0);

    // --- VBO: пол (большой квад в XZ, y = -0.8), UV = xz/4 для повтора плит ---
    const float E = 34.0f, FY = -0.8f, TS = 0.25f;   // TS = 1/размер тайла
    const float floorVerts[] = {
        -E, FY, -E,  -E * TS, -E * TS,
         E, FY, -E,   E * TS, -E * TS,
         E, FY,  E,   E * TS,  E * TS,
        -E, FY, -E,  -E * TS, -E * TS,
         E, FY,  E,   E * TS,  E * TS,
        -E, FY,  E,  -E * TS,  E * TS,
    };
    GLuint floorVao = 0, floorVbo = 0;
    glGenVertexArrays(1, &floorVao);
    glGenBuffers(1, &floorVbo);
    glBindVertexArray(floorVao);
    glBindBuffer(GL_ARRAY_BUFFER, floorVbo);
    glBufferData(GL_ARRAY_BUFFER, sizeof floorVerts, floorVerts, GL_STATIC_DRAW);
    glEnableVertexAttribArray(0);
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 5 * sizeof(float), reinterpret_cast<void*>(0));
    glEnableVertexAttribArray(1);
    glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 5 * sizeof(float), reinterpret_cast<void*>(3 * sizeof(float)));
    glBindVertexArray(0);

    // --- VBO: частицы (динамический) ---
    GLuint partVao = 0, partVbo = 0;
    glGenVertexArrays(1, &partVao);
    glGenBuffers(1, &partVbo);
    glBindVertexArray(partVao);
    glBindBuffer(GL_ARRAY_BUFFER, partVbo);
    glBufferData(GL_ARRAY_BUFFER, kMaxParticles * 5 * sizeof(float), nullptr, GL_DYNAMIC_DRAW);
    glEnableVertexAttribArray(0);
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 5 * sizeof(float), reinterpret_cast<void*>(0));
    glEnableVertexAttribArray(1);
    glVertexAttribPointer(1, 1, GL_FLOAT, GL_FALSE, 5 * sizeof(float), reinterpret_cast<void*>(3 * sizeof(float)));
    glEnableVertexAttribArray(2);
    glVertexAttribPointer(2, 1, GL_FLOAT, GL_FALSE, 5 * sizeof(float), reinterpret_cast<void*>(4 * sizeof(float)));
    glBindVertexArray(0);

    // стартовый залп, чтобы сцена не была пустой
    burstPulse({0.0f, 1.0f, -0.5f}, 90, 3.4f);

    const Vec3 camPos{0.0f, 3.05f, 8.3f};
    const Vec3 camTarget{0.0f, 0.75f, -0.6f};
    const Vec3 camUp{0.0f, 1.0f, 0.0f};
    const float fov = 0.94f; // ~54°

    float lastTime = static_cast<float>(glfwGetTime());
    std::fprintf(stderr, "[GL] Управление: стрелки — выбор карты, SPACE — импульс, 1/2/3 — угроза, F — fullscreen, ESC — выход\n");

    while (!glfwWindowShouldClose(g_gl.window)) {
        float now = static_cast<float>(glfwGetTime());
        float dt = std::min(0.05f, now - lastTime);
        lastTime = now;

        spawnAmbientEmbers(1, static_cast<float>(g_threat));
        updateParticles(dt);

        const ThreatLevel& threat = kThreats[g_threat];
        Mat4 view = Mat4::lookAt(camPos, camTarget, camUp);
        float aspect = static_cast<float>(g_gl.fbWidth) / static_cast<float>(std::max(1, g_gl.fbHeight));
        Mat4 proj = Mat4::perspective(fov, aspect, 0.1f, 100.0f);
        Mat4 viewProj = proj * view;

        glClearColor(0.012f, 0.012f, 0.02f, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

        // ---- фон ----
        glDisable(GL_DEPTH_TEST);
        glUseProgram(progFullscreen.id);
        glUniform1f(glGetUniformLocation(progFullscreen.id, "uTime"), now);
        glUniform3f(glGetUniformLocation(progFullscreen.id, "uTint"), threat.r, threat.g, threat.b);
        glUniform2f(glGetUniformLocation(progFullscreen.id, "uResolution"),
                    static_cast<float>(g_gl.fbWidth), static_cast<float>(g_gl.fbHeight));
        glDrawArrays(GL_TRIANGLES, 0, 3);
        glEnable(GL_DEPTH_TEST);

        // ---- пол ----
        glUseProgram(progFloor.id);
        glUniformMatrix4fv(glGetUniformLocation(progFloor.id, "uViewProj"), 1, GL_FALSE, viewProj.data());
        glUniform3f(glGetUniformLocation(progFloor.id, "uTint"), threat.r, threat.g, threat.b);
        glUniform1f(glGetUniformLocation(progFloor.id, "uTime"), now);
        glActiveTexture(GL_TEXTURE0);
        glBindTexture(GL_TEXTURE_2D, texFloor);
        glUniform1i(glGetUniformLocation(progFloor.id, "uFloorTex"), 0);
        glBindVertexArray(floorVao);
        glDrawArrays(GL_TRIANGLES, 0, 6);
        glBindVertexArray(0);

        // ---- орбитирующие карты ----
        glUseProgram(progQuad.id);
        glActiveTexture(GL_TEXTURE0);
        glBindTexture(GL_TEXTURE_2D, texCard);
        glUniform1i(glGetUniformLocation(progQuad.id, "uTex"), 0);
        glUniform4f(glGetUniformLocation(progQuad.id, "uTint"), 1.0f, 1.0f, 1.0f, 1.0f);
        glUniform3f(glGetUniformLocation(progQuad.id, "uGlowColor"), threat.r, threat.g, threat.b);
        glUniform1f(glGetUniformLocation(progQuad.id, "uAlpha"), 1.0f);
        glUniformMatrix4fv(glGetUniformLocation(progQuad.id, "uViewProj"), 1, GL_FALSE, viewProj.data());

        glBindVertexArray(quadVao);
        for (int i = 0; i < kCardCount; ++i) {
            float angle = now * 0.23f + i * (6.2831853f / kCardCount);
            float cx = std::sin(angle) * 4.35f;
            float cz = std::cos(angle) * 2.35f - 0.6f;
            float cy = 1.12f + std::sin(now * 1.6f + i * 1.7f) * 0.14f;
            bool selected = (i == g_selected);
            if (selected) cy += 0.95f;
            float sc = selected ? 1.32f : 0.86f;
            float face = std::atan2(camPos.x - cx, camPos.z - cz);
            Mat4 model = Mat4::Mat4trs({cx, cy, cz}, face, {sc * 0.62f, sc * 0.88f, 1.0f});
            glUniformMatrix4fv(glGetUniformLocation(progQuad.id, "uModel"), 1, GL_FALSE, model.data());
            float glow = selected ? (0.65f + 0.35f * std::sin(now * 3.1f)) : 0.0f;
            glUniform1f(glGetUniformLocation(progQuad.id, "uGlow"), glow);
            glDrawArrays(GL_TRIANGLES, 0, 6);
        }

        // ---- заголовок (билборд перед камерой) ----
        glBindTexture(GL_TEXTURE_2D, texTitle);
        glUniform1i(glGetUniformLocation(progQuad.id, "uTex"), 0);
        glUniform1f(glGetUniformLocation(progQuad.id, "uGlow"), 0.0f);
        glUniform1f(glGetUniformLocation(progQuad.id, "uAlpha"), 0.97f);
        {
            Mat4 model = Mat4::Mat4trs({0.0f, 3.62f, -1.4f}, 0.0f, {5.6f, 1.75f, 1.0f});
            glUniformMatrix4fv(glGetUniformLocation(progQuad.id, "uModel"), 1, GL_FALSE, model.data());
            glDrawArrays(GL_TRIANGLES, 0, 6);
        }
        glBindVertexArray(0);

        // ---- частицы (аддитивные) ----
        if (g_particleCount > 0) {
            float packed[kMaxParticles * 5];
            for (size_t i = 0; i < g_particleCount; ++i) {
                packed[i * 5 + 0] = g_particles[i].pos.x;
                packed[i * 5 + 1] = g_particles[i].pos.y;
                packed[i * 5 + 2] = g_particles[i].pos.z;
                packed[i * 5 + 3] = g_particles[i].size;
                packed[i * 5 + 4] = g_particles[i].life;
            }
            glUseProgram(progParticle.id);
            glUniformMatrix4fv(glGetUniformLocation(progParticle.id, "uViewProj"), 1, GL_FALSE, viewProj.data());
            glUniform1f(glGetUniformLocation(progParticle.id, "uPixelScale"),
                        static_cast<float>(g_gl.fbHeight) / (2.0f * std::tan(fov * 0.5f)));
            glUniform3f(glGetUniformLocation(progParticle.id, "uTint"), threat.r, threat.g, threat.b);
            glBindBuffer(GL_ARRAY_BUFFER, partVbo);
            glBufferSubData(GL_ARRAY_BUFFER, 0, static_cast<GLsizeiptr>(g_particleCount * 5 * sizeof(float)), packed);
            glBindVertexArray(partVao);
            glEnable(GL_BLEND);
            glBlendFunc(GL_SRC_ALPHA, GL_ONE);       // аддитивное свечение
            glDepthMask(GL_FALSE);
            glActiveTexture(GL_TEXTURE0);
            glBindTexture(GL_TEXTURE_2D, texGlow);
            glDrawArrays(GL_POINTS, 0, static_cast<GLsizei>(g_particleCount));
            glDepthMask(GL_TRUE);
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
            glBindVertexArray(0);
        }

        glfwSwapBuffers(g_gl.window);
        glfwPollEvents();
    }

    std::fprintf(stderr, "[GL] Выход из Зала Сдерживания.\n");
    glfwDestroyWindow(g_gl.window);
    glfwTerminate();
    return 0;
}
