#version 330 core
in vec2 vUv;
in vec3 vWorld;
in float vViewDepth;
out vec4 fragColor;

uniform sampler2D uFloorTex;
uniform vec3 uTint;       // цвет сетки (угроза)
uniform float uTime;

void main() {
    vec3 base = texture(uFloorTex, vUv).rgb;

    // техно-сетка: мировые координаты → линии каждые 1.0 и 4.0 юнита
    vec2 g1 = abs(fract(vWorld.xz * 1.0) - 0.5);
    vec2 g4 = abs(fract(vWorld.xz * 0.25) - 0.5);
    float line1 = 1.0 - smoothstep(0.0, 0.035, min(g1.x, g1.y));
    float line4 = 1.0 - smoothstep(0.0, 0.012, min(g4.x, g4.y));

    float pulse = 0.6 + 0.4 * sin(uTime * 2.3);
    vec3 gridGlow = uTint * (line1 * 0.55 + line4 * 1.15) * (0.65 + 0.35 * pulse);

    // мягкое центральное свечение (реактор содержания)
    float d = length(vWorld.xz);
    float core = exp(-d * d * 0.055) * 0.5;
    gridGlow += uTint * core;

    vec3 col = base + gridGlow;

    // туман до темноты
    float fog = (1.0 - smoothstep(7.0, 26.0, vViewDepth));
    col = mix(vec3(0.012, 0.012, 0.02), col, fog);

    fragColor = vec4(col, 1.0);
}
