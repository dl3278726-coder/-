#version 330 core
in float vLife;
out vec4 fragColor;

uniform vec3 uTint;

void main() {
    vec2 d = gl_PointCoord - 0.5;
    float r = length(d) * 2.0;
    float core = (1.0 - smoothstep(0.0, 1.0, r));
    core = pow(core, 2.1);
    float alpha = core * clamp(vLife, 0.0, 1.0);
    vec3 col = mix(uTint, vec3(1.0, 0.96, 0.85), core * 0.65);
    fragColor = vec4(col, alpha);
}
