// Тесты минимальной мат-библиотеки GL-клиента «ИСИПИ»
#include "math3d.h"
#include <cstdio>
#include <cmath>

using namespace gl3;

static int g_fail = 0;
#define CHECK(c) do { if(!(c)) { ++g_fail; std::printf("FAIL %d: %s\n", __LINE__, #c); } } while(0)

static bool near(float a, float b, float eps = 1e-4f) { return std::fabs(a - b) < eps; }

int main() {
    // identity * x == x
    Mat4 I = Mat4::identity();
    Mat4 P = Mat4::perspective(1.0f, 1.6f, 0.1f, 100.0f);
    Mat4 IP = I * P;
    for (int i = 0; i < 16; ++i) CHECK(near(IP.m[i], P.m[i]));

    // умножение матриц: T * S применяет масштаб раньше переноса
    Mat4 T = Mat4::translate({3.0f, 4.0f, 5.0f});
    Mat4 S = Mat4::scale({2.0f, 2.0f, 2.0f});
    Mat4 TS = T * S;
    // колонка 0 = масштабированный X, w-колонка = перенос
    CHECK(near(TS.m[0], 2.0f));
    CHECK(near(TS.m[5], 2.0f));
    CHECK(near(TS.m[12], 3.0f));
    CHECK(near(TS.m[13], 4.0f));
    CHECK(near(TS.m[14], 5.0f));

    // rotateY(90°) отображает +X в -Z
    Mat4 R = Mat4::rotateY(1.5707963f);
    Vec3 xAxis{R.m[0], R.m[1], R.m[2]};
    CHECK(near(xAxis.x, 0.0f, 1e-3f));
    CHECK(near(xAxis.z, -1.0f, 1e-3f));

    // lookAt: точка в центре проецируется на ось -Z (w > 0 после clip)
    Vec3 eye{0, 0, 5}, center{0, 0, 0}, up{0, 1, 0};
    Mat4 V = Mat4::lookAt(eye, center, up);
    // центр мира в видовых координатах должен быть (0,0,-5)
    float cx = V.m[0]*center.x + V.m[4]*center.y + V.m[8]*center.z + V.m[12];
    float cy = V.m[1]*center.x + V.m[5]*center.y + V.m[9]*center.z + V.m[13];
    float cz = V.m[2]*center.x + V.m[6]*center.y + V.m[10]*center.z + V.m[14];
    CHECK(near(cx, 0.0f));
    CHECK(near(cy, 0.0f));
    CHECK(near(cz, -5.0f));

    // нормализованный вектор
    Vec3 n = Vec3{3, 4, 0}.normalized();
    CHECK(near(n.length(), 1.0f));
    CHECK(near(n.x, 0.6f));
    CHECK(near(n.y, 0.8f));

    std::printf("%s (%d ошибок)\n", g_fail ? "ПРОВАЛЕНО" : "все мат-тесты пройдены", g_fail);
    return g_fail;
}
