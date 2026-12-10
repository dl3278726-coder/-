#version 330 core
// Текстурированный квад (карты, заголовок): MVP + лёгкий билбордный наклон + туман
layout(location = 0) in vec2 aPos;   // [-0.5, 0.5]
layout(location = 1) in vec2 aUv;

out vec2 vUv;
out float vViewDepth;

uniform mat4 uViewProj;
uniform mat4 uModel;

void main() {
    vUv = aUv;
    vec4 world = uModel * vec4(aPos, 0.0, 1.0);
    vec4 clip = uViewProj * world;
    vViewDepth = -clip.w;
    gl_Position = clip;
}
