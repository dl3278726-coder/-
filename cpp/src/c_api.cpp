// ИСИПИ · Протокол Удержания — стабильный C API для ctypes/FFI
#include "isipi/engine.h"

#include <cstdlib>
#include <cstring>
#include <string>

#if defined(_WIN32)
#  define ISIPI_API __declspec(dllexport)
#else
#  define ISIPI_API __attribute__((visibility("default")))
#endif

extern "C" {

typedef struct IsipiEngine IsipiEngine; // непрозрачный хэндл

ISIPI_API IsipiEngine* isipi_engine_new(int difficulty, unsigned int seed) {
    isipi::GameConfig cfg;
    cfg.difficulty = difficulty;
    cfg.seed = seed;
    return reinterpret_cast<IsipiEngine*>(new isipi::Engine(cfg));
}

ISIPI_API void isipi_engine_delete(IsipiEngine* h) {
    delete reinterpret_cast<isipi::Engine*>(h);
}

static char* dup(const std::string& s) {
    char* out = static_cast<char*>(std::malloc(s.size() + 1));
    if (out) std::memcpy(out, s.c_str(), s.size() + 1);
    return out;
}

ISIPI_API char* isipi_engine_state(IsipiEngine* h) {
    if (!h) return dup("{}");
    return dup(reinterpret_cast<isipi::Engine*>(h)->stateJson());
}

ISIPI_API char* isipi_engine_poll_events(IsipiEngine* h) {
    if (!h) return dup("[]");
    return dup(reinterpret_cast<isipi::Engine*>(h)->pollEventsJson());
}

// battler_index — индекс в remaining игрока; gate_field_index — индекс врат на столе
ISIPI_API int isipi_engine_deploy(IsipiEngine* h, int battler_index, int gate_field_index) {
    if (!h) return 0;
    return reinterpret_cast<isipi::Engine*>(h)->deploy(battler_index, gate_field_index) ? 1 : 0;
}

ISIPI_API int isipi_engine_winner(IsipiEngine* h) {
    if (!h) return 0;
    return static_cast<int>(reinterpret_cast<isipi::Engine*>(h)->winner());
}

ISIPI_API int isipi_engine_turn(IsipiEngine* h) {
    if (!h) return 0;
    return reinterpret_cast<isipi::Engine*>(h)->turn();
}

ISIPI_API void isipi_free_string(char* s) {
    std::free(s);
}

ISIPI_API const char* isipi_engine_version(void) {
    return "isipi-protocol/3.0.0";
}

} // extern "C"
