#version 330 core
// CPU-симуляция частиц → точечные спрайты
layout(location = 0) in vec3 aPos;
layout(location = 1) in float aSize;
layout(location = 2) in float aLife;   // 0..1 (1 = только что рождена)

out float vLife;

uniform mat4 uViewProj;
uniform float uPixelScale;             // высота окна / (2*tan(fov/2))

void main() {
    vLife = aLife;
    vec4 clip = uViewProj * vec4(aPos, 1.0);
    gl_Position = clip;
    float dist = max(0.1, -clip.w);
    gl_PointSize = aSize * uPixelScale / dist;
}
