#version 330 core
in vec2 vUv;
in float vViewDepth;
out vec4 fragColor;

uniform sampler2D uTex;
uniform vec4 uTint;       // умножающий оттенок
uniform float uGlow;      // добавочное свечение (выбранная карта)
uniform vec3 uGlowColor;
uniform float uAlpha;     // прозрачность квада (заголовок)

void main() {
    vec4 tex = texture(uTex, vUv);
    vec3 col = tex.rgb * uTint.rgb;
    col += uGlowColor * uGlow * tex.a;

    // туман подмешиваем только к непрозрачным объектам сцены
    float fog = (1.0 - smoothstep(7.0, 26.0, vViewDepth));
    col = mix(vec3(0.012, 0.012, 0.02), col, mix(1.0, fog, 0.85));

    fragColor = vec4(col, tex.a * uAlpha);
}
