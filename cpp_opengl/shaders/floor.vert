#version 330 core
// Пол камеры содержания: текстура плит + светящаяся технологическая сетка + туман
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec2 aUv;

out vec2 vUv;
out vec3 vWorld;
out float vViewDepth;

uniform mat4 uViewProj;

void main() {
    vUv = aUv;
    vWorld = aPos;
    vec4 clip = uViewProj * vec4(aPos, 1.0);
    vViewDepth = -clip.w;
    gl_Position = clip;
}
