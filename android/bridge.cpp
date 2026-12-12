// Android uses the same scene as the desktop build. Keep the vertex stream on
// the native side; only input events, sound flags and saved scores cross JNI.
#include "app.hpp"
#include "render.hpp"
#include <GLES3/gl3.h>
#include <jni.h>
#include <stddef.h>

namespace {
GLint matrix, eye, world;
jint textures[core::Stadium + 1];
} // namespace

extern "C" {
JNIEXPORT void JNICALL Java_io_beastcore_arena_GameRenderer_start(JNIEnv*, jclass, jint seed, jint prefs,
                                                                  jint wins) {
    core::game_init(seed, prefs, wins);
}

JNIEXPORT void JNICALL Java_io_beastcore_arena_GameRenderer_windowState(JNIEnv*, jclass, jboolean fullscreen) {
    core::window_state(1, fullscreen);
}

JNIEXPORT jint JNICALL Java_io_beastcore_arena_GameRenderer_key(JNIEnv*, jclass, jint code) {
    // Android Back dismisses the current panel, pauses a duel, or leaves the app.
    if (code == 27 && core::app.panel == core::Panel::None && core::app.game.phase == core::Phase::Menu)
        return -1;
    return core::key(code);
}

JNIEXPORT jint JNICALL Java_io_beastcore_arena_GameRenderer_pointer(JNIEnv*, jclass, jint event, jfloat x,
                                                                    jfloat y) {
    int command = core::pointer(event, x, y);
    if (event == 2 || event == 3) core::pointer(0, -1, -1); // no hover after lifting the finger
    return command;
}

// Called again if EGL recreates the context. GL owns these objects until the
// context is destroyed; rebuilding them must not restart an ongoing match.
JNIEXPORT void JNICALL Java_io_beastcore_arena_GameRenderer_configure(JNIEnv* env, jclass, jint program,
                                                                      jintArray images) {
    using core::Vertex;
    env->GetIntArrayRegion(images, 0, core::Stadium + 1, textures);
    glUseProgram(program);
    matrix = glGetUniformLocation(program, "viewProjection");
    eye = glGetUniformLocation(program, "eye");
    world = glGetUniformLocation(program, "world");
    GLuint buffer;
    glGenBuffers(1, &buffer);
    glBindBuffer(GL_ARRAY_BUFFER, buffer);
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, sizeof(Vertex), nullptr);
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, sizeof(Vertex), (void*)offsetof(Vertex, normal));
    glVertexAttribPointer(2, 4, GL_UNSIGNED_BYTE, GL_TRUE, sizeof(Vertex), (void*)offsetof(Vertex, color));
    for (int i = 0; i < 3; ++i) glEnableVertexAttribArray(i);
    glClearColor(.02f, .055f, .13f, 1);
    glDepthFunc(GL_LEQUAL);
}

JNIEXPORT jint JNICALL Java_io_beastcore_arena_GameRenderer_render(JNIEnv* env, jclass, jfloat dt, jint width,
                                                                   jint height, jintArray settings) {
    using namespace core;
    auto* info = frame(dt, width, height);
    const jint saved[] = {info->preferences, info->wins};
    env->SetIntArrayRegion(settings, 0, 2, saved);

    glViewport(0, 0, width, height);
    glDepthMask(GL_TRUE);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    glBufferData(GL_ARRAY_BUFFER, info->vertexCount * sizeof(Vertex), draw.vertices, GL_STREAM_DRAW);
    glUniformMatrix4fv(matrix, 1, GL_FALSE, camera.matrix);
    glUniform3f(eye, camera.eye.x, camera.eye.y, camera.eye.z);
    for (int i = 0; i < info->batchCount; ++i) {
        auto batch = draw.batches[i];
        glUniform1i(world, batch.layer < 0);
        if (batch.layer < 0) {
            glEnable(GL_DEPTH_TEST);
        } else {
            glDisable(GL_DEPTH_TEST);
            glBindTexture(GL_TEXTURE_2D, textures[batch.layer]);
        }
        glDepthMask(batch.layer == Solid);
        if (batch.layer == Solid) {
            glDisable(GL_BLEND);
        } else {
            glEnable(GL_BLEND);
            glBlendFunc(GL_SRC_ALPHA, batch.layer == Additive ? GL_ONE : GL_ONE_MINUS_SRC_ALPHA);
        }
        glDrawArrays(GL_TRIANGLES, batch.first, batch.count);
    }
    return info->sounds;
}
} // extern "C"
