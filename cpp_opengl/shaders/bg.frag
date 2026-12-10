#version 330 core
// Фон камеры содержания: радиальный градиент + тревожное свечение + виньетка + зерно + сканлайны
in vec2 vUv;
out vec4 fragColor;
uniform float uTime;
uniform vec3 uTint;      // цвет угрозы (берётся из уровня Кетер)
uniform vec2 uResolution;

float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

void main() {
    vec2 uv = vUv;
    vec2 p = (uv - 0.5) * vec2(uResolution.x / uResolution.y, 1.0);

    // базовый радиальный градиент (центр темнее краёв-верха)
    float d = length(p * vec2(1.15, 1.35));
    vec3 base = mix(vec3(0.045, 0.047, 0.06), vec3(0.012, 0.012, 0.02), smoothstep(0.0, 1.05, d));

    // тревожное пульсирующее свечение снизу (аварийные лампы Зоны)
    float pulse = 0.5 + 0.5 * sin(uTime * 1.9);
    float alarm = (1.0 - smoothstep(-0.25, 0.85, uv.y)) * (0.16 + 0.20 * pulse);
    base += uTint * alarm;

    // лёгкие сканлайны
    base *= 0.92 + 0.08 * sin(uv.y * uResolution.y * 3.14159 * 0.75);

    // зерно плёнки
    float grain = hash(uv * vec2(1920.0, 1080.0) + fract(uTime) * 371.0) - 0.5;
    base += grain * 0.028;

    // виньетка
    float vig = (1.0 - smoothstep(0.35, 1.25, length(p)));
    base *= mix(0.35, 1.0, vig);

    fragColor = vec4(base, 1.0);
}
